"""Two marginal concessions on one funded perpetual book.

The live rule uses the delivered contract mark, outside touch, confirmed
position and unresolved commitments. LadderTerms declares the four parameters
for concession, clip and position limit. The shared FIFO, flow, price, dislocation, fee,
order-delay and perpetual settlement modules own executions and wealth.
Partition declares the evaluation grid used to price the resulting paths.
"""
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache
from math import isfinite
import math
import numpy as np
from pathlib import Path
import sys

# Support direct execution from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.framework import profile as fw


@dataclass(frozen=True)
class LadderTerms:
    """Concessions in half-spreads, tranche size and position cap in lots."""
    first_ratio: float = .5
    extra_ratio: float = .5
    tranche_lots: int = 1
    cap_lots: int = 2

    def __post_init__(self):
        if (not isfinite(self.first_ratio) or self.first_ratio <= 0
                or not isfinite(self.extra_ratio) or self.extra_ratio < 0):
            raise ValueError("invalid marginal concession")
        if any(type(n) is not int or n < 1 for n in (self.tranche_lots, self.cap_lots)):
            raise ValueError("tranche size and position cap must be positive whole lots")


DEFAULT_TERMS = LadderTerms()


def ladder_orders(state, env, mode, terms=DEFAULT_TERMS):
    """Translate one dated P1 snapshot into zero to four protected instructions."""
    if mode not in ("maker", "taker", "mixed"):
        raise ValueError("unknown mode")
    grid = env.grid
    maker_fee = env.trading_fee("maker")
    taker_fee = env.trading_fee("taker")
    if isinstance(state, fw.BookObservation):
        mark, touch, expiry = state.reference, state.outside, None
    else:
        image = fw.new_cohort_image(state, env)
        if image is None or image.perp_mark is None or not isfinite(image.perp_mark):
            return ()
        account = image.account
        mark, touch = image.perp_mark, image.touch
        arrival = env.effect_at(state.time)
        expiry = float(Fraction(str(arrival)) + Fraction(str(env.decision)))
        if (account.tier_eligible and account.fee_until is not None
                and expiry < account.fee_until):
            maker_fee = account.maker_fee
    # Exact ratios preserve decimal inputs through the final fee-inclusive tick test.
    reference = Fraction(str(mark))
    half_spread = Fraction(str(env.half_spread))
    tick = Fraction(str(grid.tick))
    lot = Fraction(str(grid.lot))
    first = Fraction(str(terms.first_ratio)) * half_spread
    outer = first + max(tick, Fraction(str(terms.extra_ratio)) * half_spread)
    cap = min(terms.cap_lots * lot, Fraction(str(env.size_benchmark)))
    inventory = Fraction(str(state.inventory))
    intents = []
    for side in (1, -1):
        remaining = max(0, (cap - side * inventory) // lot)
        inner_passive = None
        for concession in (first, outer):
            lots = min(terms.tranche_lots, remaining)
            if not lots:
                break
            size = grid.units(lots)
            reservation = reference - side * concession
            order = fw.mode_order(mode, side, reservation, size, touch, grid, maker_fee, taker_fee)
            if order is None:
                # Offer the marginal second tranche only behind a legal first tranche.
                break
            if order.kind == "post_only":
                if inner_passive is not None and side * (order.limit - inner_passive) >= 0:
                    # Both raw limits clamp to the same passive tick. Encode a tighter
                    # ceiling/floor inside the fee-rounding cell for the next outer tick.
                    half_index = Fraction(2*inner_passive - side, 2)
                    inside_cell = Fraction(str(grid.price_origin)) + half_index * tick
                    fee = Fraction(str(maker_fee.per_share)) + Fraction(str(maker_fee.fraction)) * inside_cell
                    bound = inside_cell + side * fee
                    reservation = side * min(side * reservation, side * bound)
                    order = fw.mode_order(mode, side, reservation, size, touch, grid, maker_fee, taker_fee)
                    if order is None or side * (order.limit - inner_passive) >= 0:
                        continue
                inner_passive = order.limit
            intents.append(fw.QuoteIntent(side, reservation, size, good_through=expiry))
            remaining -= lots
    return tuple(intents)


def policy(state, env, mode):
    """Shared entry point for single-book, portfolio and one-visit evaluation."""
    if isinstance(state, fw.PortfolioObservation):
        primary = state.decision_book("P1")
        if primary is None:
            return ()
        return tuple(fw.RoutedIntent("P1", order) for order in ladder_orders(primary, env, mode))
    return ladder_orders(state, env, mode)


def service_claims():
    """Numerical checks of cash formulas against the shared chronological FIFO executor."""
    points=[]
    for tick,lot,dt,p,h,gamma,fee,charge in (
            (1.,1.,1.,.125,.05,.10,.03,.005),
            (.25,2.,.5,.08,.40,.12,.02,.003),
            (2.,.5,2.,.18,.9999,.09,.05,.007)):
        points.append(dict(tick=tick,lot=lot,dt=dt,p=p,h=h,gamma=gamma,fee=fee,charge=charge))
    def environment(d,cost=None):
        return fw.paired_depth_preset(tick=d["tick"],lot=d["lot"],decision=d["dt"],
                                      maker_ratio=d["fee"],message_ratio=d["charge"] if cost is None else cost)
    def decimal_tranche_cash(d):
        # The older book is four ticks from the mark. A two-lot customer can
        # therefore spend its first and second lots on the two closer quotes.
        grid = fw.Grid(d["tick"], d["lot"], d["origin"], minimum_size=d["lot"])
        mark = grid.price(d["mark_tick"])
        env = replace(fw.paired_depth_preset(), grid=grid, half_spread=2*grid.tick,
                      maker_fee=0., capital_mark=mark, size_benchmark=grid.units(3))
        touch = fw.Touch(d["mark_tick"]-4, d["mark_tick"]+4, 1, 1)
        side = d["side"]
        state = fw.BookObservation(side*grid.lot, touch, mark, env.decision)
        if "reset" in d:
            # A sweep at the reset is still eligible to trade, at the base fee.
            period = d["reset"]/2
            env = replace(env, decision=.1, observation_delay=.1, effect_delay=.1, snapshot_interval=.1,
                          reward_period=period, tier_period=period, message_window=2.)
            source = d["source"]
            clock = fw.IncentiveClock(env, False, True, previous_volume=16*grid.lot, epoch=1)
            account = fw.PrivateAccountImage(source, None, False, True, clock.epoch, 0.,
                clock.previous_volume, clock.fee("maker"), clock.fee("taker"), d["reset"],
                env.max_messages, env.message_window)
            image = fw.MarketImage(source, touch, None, None, mark, mark,
                                   ((touch.bid,1),), ((touch.ask,1),), (), account=account)
            state = fw.PathObservation(d["timer"], image, state.inventory, (), (), (), ())
        book = fw._PathQueueBook(touch, 3, 64)
        intents = ladder_orders(state, env, "maker", LadderTerms(cap_lots=3))
        if any(order.good_through != d.get("reset") for order in intents):
            raise ArithmeticError("incorrect inclusive tranche deadline")
        fees = env.trading_fee("maker"), env.trading_fee("taker")
        if "reset" in d:
            clock.advance(d["reset"])
            if clock.fee("maker") != fees[0] or account.maker_fee == fees[0]:
                raise ArithmeticError("expected a change to the base fee on the last eligible sweep")
        for owner, intent in enumerate(intents, 1):
            order = fw.mode_order("maker", intent.side, intent.reservation, intent.size, touch, grid, *fees)
            book.join(order.side, order.limit, owner, order.lots)
        earned = []
        def record(owner, tick, lots):
            if owner:
                earned.append(side*(d["mark_tick"]-tick)*lots*d["tick"]*d["lot"])
        book.sweep(-side, 2, None, False, record, lambda owner, count: count)
        return math.fsum(earned)

    def protected_pair_gain(d):
        # At k=3 the older best supplies one lot, then the next tick is two
        # ticks from the mark. The two windows have opposite directions.
        fee = d["taker_ratio"]
        second = fee <= .1
        gross = 10 if second else 6
        messages = 4 if d["mode"] == "taker" else (6 if second else 7)
        return d["tick"]*d["lot"]*(gross - (4 if second else 2)*fee - .005*messages)

    def executed_pair_gain(d):
        env = fw.paired_depth_preset(tick=d["tick"], lot=d["lot"], price=d["price"],
                                     taker_ratio=d["taker_ratio"])
        run = fw.paired_depth_service(env, d["mode"], policy, .125, 1.)
        gains = [math.fsum(r["cash"]) for r in run["rows"] if r["size"] == 3]
        if len(gains) != 2 or not run["regenerates_inventory"] or gains[0] != gains[1]:
            raise ArithmeticError("dislocated pair must finish flat and agree under reflection")
        return gains[0]

    def service_value(d, visits):
        U=d["tick"]*d["lot"]
        A=U*(1-d["fee"])
        B=U*(2-d["fee"])
        return (visits*A - 4*U*d["charge"]
                - math.log1p(d["p"]*math.expm1(-visits*d["gamma"]*B))/d["gamma"])

    def ce(d):
        return service_value(d, 2)

    def first_visit_value(d):
        return service_value(d, 1)

    def exposed_first_visit(d):
        unit = d["tick"] * d["lot"]
        small_cash = unit * (1 - d["fee"] - 4*d["charge"])
        extra_cash = unit * (2 - d["fee"])
        variance = (unit * d["move_in_ticks"])**2
        gamma = d["gamma"]
        small_ce = small_cash - .5*gamma*variance
        large_ce = small_cash + extra_cash - 2*gamma*variance
        return -np.logaddexp(math.log1p(-d["p"]) - gamma*small_ce,
                             math.log(d["p"]) - gamma*large_ce) / gamma

    def reference_first_visit(d, outcomes=None):
        env = environment(d)
        if outcomes is None:
            outcomes = fw.paired_depth_service(env, "maker", policy, d["p"], 0., 1)
        # Integrate terminal marked wealth conditional on the actual unmatched
        # shares. No second customer has traded in this stress experiment.
        nodes, weights = np.polynomial.hermite.hermgauss(24)
        moves = nodes * math.sqrt(2.) * d.get("move_in_ticks", 0.) * env.grid.tick
        discounted = []
        for row in outcomes["rows"]:
            cash = -row["messages"] * env.new_cost
            inventory = 0.
            for _, role, signed, tick, _ in row["fills"]:
                if signed * row["first"] > 0:
                    break  # The customer's direction has reversed at the second visit.
                price = env.grid.price(tick)
                cash += signed*(env.capital_mark-price) - abs(signed)*env.trading_fee(role).at(price)
                inventory += signed
            losses = np.exp(-d["gamma"] * (cash + inventory*moves))
            discounted.append(row["probability"] * (weights @ losses) / math.sqrt(math.pi))
        return -math.log(math.fsum(discounted)) / d["gamma"]
    def reference_ce(d):
        result=fw.paired_depth_service(environment(d),"maker",policy,d["p"],0.,1)
        return -result["kernel"].finite(d["dt"],-d["gamma"],log=True)/d["gamma"]

    def late_whole_customer_value(d):
        unit = d["tick"] * d["lot"]
        # The older lot at tick two executes between our two tranches.
        paid_on_arrival = unit * (3 - 2*d["fee"])
        return (ce(d) - 4*unit*d["charge"]
                - math.log1p(d["eta"] * math.expm1(-d["gamma"]*paid_on_arrival)) / d["gamma"])

    def reference_late_whole_customer(d):
        env = environment(d)
        first = fw.paired_depth_service(env, "maker", policy, d["p"], 0., 1)
        if not first["regenerates_inventory"]:
            raise ArithmeticError("service cohort must return flat before the refreshed book")
        # With one older lot at tick two, two actual dealer fills on the first
        # three-lot sweep establish full execution inside the protected limit.
        late = fw.paired_depth_service(env, "maker", policy, 1., 0., 1)
        terms = fw.WholeOrderCustomer(env.decision, 3, d["side"], 3*env.grid.tick,
                                      d["eta"]/2, 1.5*d["eta"])
        row, = (r for r in late["rows"] if r["first"] == terms.side)
        initial_fills = [f for f in row["fills"] if f[2]*terms.side < 0]
        if (sum(abs(f[2]) for f in initial_fills) != 2*env.grid.lot
                or any(terms.side * (env.grid.price(f[3])-env.capital_mark)
                       > terms.signed_limit_offset for f in initial_fills)):
            raise ArithmeticError("late protected order lacks its funded executable depth")
        no_arrival = -row["messages"] * env.new_cost
        with_arrival = no_arrival + math.fsum(
            signed*(env.capital_mark-env.grid.price(tick))
            - abs(signed)*env.trading_fee(role).at(env.grid.price(tick))
            for _, role, signed, tick, _ in initial_fills)
        moment = math.fsum(
            .5 * r["probability"] * mass * math.exp(-d["gamma"]*(sum(r["cash"])+cash))
            for r in first["rows"]
            for chance in (terms.low_probability, terms.high_probability)
            for mass, cash in ((chance, with_arrival), (1-chance, no_arrival)))
        return -math.log(moment)/d["gamma"]

    def upper(d):
        return 2*d["tick"]*d["lot"]*max((1+d["p"])*(1-d["fee"]),2*d["p"]*(3-d["fee"]))
    def single_price_mean(d, gross_ticks):
        # Grant the rival free messages and the whole two-lot headroom.
        def single(obs, env, mode):
            concession = gross_ticks * env.grid.tick - env.maker_fee
            return tuple(fw.QuoteIntent(side, obs.reference - side * concession,
                                        2 * env.grid.lot) for side in (1, -1))

        result = fw.paired_depth_service(environment(d, cost=0.), "maker", single, d["p"], 0., 1)
        return result["kernel"].finite_mean(d["dt"])

    def reference_upper(d):
        return max(single_price_mean(d, ticks) for ticks in range(1, 6))

    def missed_offset_advantage(d):
        u, gamma = d["miss_probability"], d["gamma"]
        both = ce(d)
        ratio = math.expm1(gamma*(both-exposed_first_visit(d)))
        return both - math.log1p(u*ratio)/gamma - (1-u/2)*upper(d)

    def reference_missed_offset(d):
        u, gamma = d["miss_probability"], d["gamma"]
        rows = fw.paired_depth_service(environment(d), "maker", policy, d["p"], 0., 1)
        completed = rows["kernel"].finite(d["dt"], -gamma)
        missed = math.exp(-gamma*reference_first_visit(d, rows))
        return -math.log((1-u)*completed + u*missed)/gamma - (1-u/2)*reference_upper(d)

    def opposite_ioc_gain(d):
        env = environment(d)
        lots = d["outer_lots"]
        gained = (1 + d["p"]*(lots-1)) * (3*env.grid.tick-env.maker_fee)
        return env.grid.lot*(gained-2*env.grid.tick-env.taker_fee) - 2*env.new_cost

    def reference_opposite_ioc(d):
        def at_two_then_three(book, env, mode):
            tick, lot = env.grid.tick, env.grid.lot
            buy = fw.QuoteIntent(1, book.reference + 2*tick + env.taker_fee, lot)
            sell = fw.QuoteIntent(-1, book.reference + 3*tick - env.maker_fee,
                                  d["outer_lots"]*lot)
            return buy, sell

        result = fw.paired_depth_service(environment(d), "mixed", at_two_then_three,
                                         d["p"], 0., 1)
        return result["kernel"].finite_mean(d["dt"])

    def gap_cohort_value(d):
        env = environment(d)
        unit = env.grid.tick * env.grid.lot
        small = 2*(unit - env.grid.lot*(env.maker_fee + env.taker_fee)) - 4*env.new_cost
        extra = 2*(d["gap_lots"]-1)*env.grid.lot*(3*env.grid.tick-env.maker_fee)
        return small - math.log1p(d["p"]*math.expm1(-d["gamma"]*extra))/d["gamma"]

    def reference_gap_cohort(d):
        env = environment(d)
        tick, lot = env.grid.tick, env.grid.lot
        def clear_then_rest(book, market, mode):
            mark = book.reference
            sizes = market.grid.units(d["gap_lots"])
            return (fw.QuoteIntent(1, mark+2*tick+market.taker_fee, lot),
                    fw.QuoteIntent(-1, mark-2*tick-market.taker_fee, lot),
                    fw.QuoteIntent(1, mark-3*tick+market.maker_fee, sizes),
                    fw.QuoteIntent(-1, mark+3*tick-market.maker_fee, sizes))

        result = fw.paired_depth_service(env, "mixed", clear_then_rest, d["p"], 0., 1)
        mid = env.grid.price_index(env.capital_mark, "nearest")
        for row in result["rows"]:
            first = row["first"]
            size = env.grid.units(min(row["size"], d["gap_lots"]))
            expected = ((0, "taker", lot, mid+2, lot), (0, "taker", -lot, mid-2, 0.),
                        (0, "maker", -first*size, mid+3*first, -first*size),
                        (0, "maker", first*size, mid-3*first, 0.))
            if (row["fills"] != expected or row["messages"] != 4
                    or row["cash"][2] != -4*env.new_cost):
                raise ArithmeticError("four-ticket gap cohort failed its funded fill or cost check")
        return -result["kernel"].finite(env.decision, -d["gamma"], log=True)/d["gamma"]

    def switch_probability(d):
        if d["rival_ticks"] == 1:
            return 2 * d["charge"]
        return (1 - d["fee"] - 2 * d["charge"]) / (4 - d["fee"])

    def reference_switch_probability(d):
        # The size mixture is affine in p. Recover its zero from two FIFO ledgers.
        differences = []
        for p in (0., 1.):
            result = fw.paired_depth_service(environment(d), "maker", policy, p, 0., 1)
            rival = single_price_mean(dict(d, p=p), d["rival_ticks"])
            differences.append(result["kernel"].finite_mean(d["dt"]) - rival)
        small, large = differences
        return small / (small - large)
    def cycle_law(d):
        fee, charge = d["fee"], d["charge"]
        p, h = d["p"], d["h"]
        probabilities = np.array([(1-h)*(1-p), (1-h)*p, h/2, h/2])
        mode = d["mode"]
        ordinary = np.zeros(2)
        if mode != "taker":
            ordinary = np.array([2*(1-fee), 2*(1-fee)+2*(2-fee)]) - 8*charge
        if mode == "maker":
            dislocated = np.full(2, -8*charge)
        else:
            tickets = 6 if mode == "mixed" else 4
            dislocated = np.array([10., 14.]) - 4*.05 - tickets*charge
        return probabilities, d["tick"]*d["lot"]*np.r_[ordinary, dislocated]

    def closed_cumulant(d):
        probabilities, cash = cycle_law(d)
        mean = probabilities @ cash
        centered = cash-mean
        variance = probabilities @ centered**2
        order = d["degree"]
        cumulants = (mean, variance, probabilities @ centered**3,
                     probabilities @ centered**4 - 3*variance**2)
        return float(cumulants[order-1])/(2*d["dt"])

    def reference_cumulant(d):
        result = fw.paired_depth_service(environment(d), d["mode"], policy, d["p"], d["h"], 2)
        return result["kernel"].cumulants(4)[d["degree"]-1]

    def frontier(d):
        return closed_cumulant(dict(d,degree=1))/math.sqrt(closed_cumulant(dict(d,degree=2)))
    def reference_frontier(d):
        result=fw.paired_depth_service(environment(d),d["mode"],policy,d["p"],d["h"],2)
        c1,c2=result["kernel"].cumulants(2)
        return c1/math.sqrt(c2)
    def capacity(d):
        U=d["tick"]*d["lot"]
        return 2*U*(d["charge"]-d["p"])
    def reference_capacity(d):
        def larger(obs,env,mode):return ladder_orders(obs,env,mode,replace(DEFAULT_TERMS,tranche_lots=2))
        env=environment(d)
        means=[fw.paired_depth_service(env,"maker",rule,d["p"],0.,1)["kernel"].finite_mean(d["dt"])
               for rule in (policy,larger)]
        return means[1]-means[0]
    def predictable_spot_identity(sp):
        # Mark q until the first signed Poisson jump. That jump fills the
        # opposite dealer lot. Remaining jumps see the new inventory.
        rate, horizon, jump, lot = sp.symbols("rate T j lot", positive=True)
        q, scale = sp.symbols("q scale", real=True)
        hit = 1-sp.exp(-rate*horizon)
        before = hit/rate  # E[min(first event, horizon)]
        after = horizon-before
        variance_rate = rate*jump**2
        total = 0
        for sign in (-1, 1):
            fill = -sign*lot
            marks = fw.fill_attribution(q,fill,0,0,0,sign*jump,0)
            first = marks["inventory_mark"]
            total += hit*(first+marks["fill_mark"]+scale*first**2)/2
            total += scale*variance_rate*(q+fill)**2*after/2
        # The free coefficient checks both the mean including the adverse
        # fill, and the second moment of predictable spot exposure alone.
        bracket = variance_rate*(q**2*before+(q**2+lot**2)*after)
        return total, -lot*jump*hit+scale*bracket

    def balanced_fill_mark(d):
        # The destination selects the shock sign. At fixed sign masses 1/2,
        # zero mean makes both conditional large-shock shares equal, and
        # variance 1.75(qj)² then makes each large-shock share 1/4.
        shocks = np.array([-2.,-2.,-1.,-1.,1.,1.,1.,2.])
        unit = d["q"]*d["tick"]
        spot_gain = unit*shocks
        bracket = 1.75*unit**2
        controls = np.column_stack((spot_gain,spot_gain**2-bracket))
        weights, _ = balance_exposure(controls, shocks > 0.)
        fill_mark = -2*d["lot"]*d["tick"]*(shocks==2.)
        return np.dot(weights,fill_mark)/len(weights)

    return {
       "decimal-tranches":dict(points=[dict(tick=tick, lot=lot, origin=origin, mark_tick=k, side=side)
                                      for tick, lot, origin, k in ((.1,.1,0.,12),(.03,.07,.01,15),(.125,.125,-.0125,17))
                                      for side in (1,-1)] + [
                                   dict(tick=1., lot=1., origin=0., mark_tick=100, side=side,
                                        source=source, timer=timer, reset=reset)
                                   for source,timer,reset in ((.5,.6,.8), (.9,1.,1.2), (.7,.8,1.))
                                   for side in (1,-1)],
                               formula=lambda d:3*d["tick"]*d["lot"], reference=decimal_tranche_cash),
       "protected-pair":dict(points=[dict(tick=tick, lot=lot, price=price, taker_ratio=fee, mode=mode)
                                    for tick, lot, price in ((.01,.1,1.), (.07,.3,7.), (.1,1.,10.))
                                    for fee in (.099999999,.1,.100000001) for mode in ("taker","mixed")],
                             formula=protected_pair_gain, reference=executed_pair_gain),
       "predictable-spot-exposure":dict(symbolic=predictable_spot_identity),
       "exposure-destination-weights":dict(points=[dict(d,q=q) for d,q in zip(points,(1.,-.5,2.))],
                                           formula=lambda d:-.25*d["lot"]*d["tick"], reference=balanced_fill_mark),
       "service-ce":dict(points=points,formula=ce,reference=reference_ce),
       "late-whole-customer":dict(points=[dict(d, eta=eta, side=side)
                                          for d,eta in zip(points,(.01,.005,.01)) for side in (1,-1)],
                                  formula=late_whole_customer_value, reference=reference_late_whole_customer),
       "first-visit-ce":dict(points=points,formula=first_visit_value,reference=reference_first_visit),
       "unhedged-first-visit":dict(points=[dict(d, move_in_ticks=v) for d in points for v in (.25, 1., 2.)],
                                   formula=exposed_first_visit, reference=reference_first_visit),
       "missed-offset-mixture":dict(points=[dict(d, move_in_ticks=1., miss_probability=u)
                                            for d in points for u in (0., .5, 1.)],
                                    formula=missed_offset_advantage, reference=reference_missed_offset),
       "service-bound":dict(points=points,formula=upper,reference=reference_upper),
       "opposite-ioc":dict(points=[dict(d, outer_lots=n) for d in points for n in (1, 2, 3)],
                           formula=opposite_ioc_gain, reference=reference_opposite_ioc),
       "cleared-gap-cohort":dict(points=[dict(d, gap_lots=n) for d in points for n in (1, 2)],
                                 formula=gap_cohort_value, reference=reference_gap_cohort),
       "preference-window":dict(points=[dict(d, rival_ticks=k) for d in points for k in (1, 3)],
                                formula=switch_probability, reference=reference_switch_probability),
       "service-cumulants":dict(points=[dict(d, mode=m, degree=k) for d in points
                                        for m in fw.MODE_NAMES for k in (1, 2, 3, 4)],
                                formula=closed_cumulant, reference=reference_cumulant),
       "service-frontier":dict(points=[dict(d,mode=m) for d in points for m in fw.MODE_NAMES],
                               formula=frontier,reference=reference_frontier),
       "flat-size-marginal":dict(points=points,formula=capacity,reference=reference_capacity)}


AXES = ("volatility","toxicity","flow","fee","interval")
METRIC = {"volatility":"Volatility sensitivity","toxicity":"Toxicity sensitivity",
          "flow":"Flow sensitivity","fee":"Fee sensitivity","interval":"Interval sensitivity"}
COMMON_SCALES=(0.,.75,.875,1.,1.125,1.25,2.,4.)
EDGE_SEED=2300000


def intervention_environment(base, axis, scale):
    """Under a decision-rate change, keep mesh, fees, volume, funding and message clocks fixed."""
    if axis=="size":
        return base
    if axis=="volatility":
        return replace(base,sigma=scale*base.sigma)
    if axis=="toxicity":
        return replace(base,informed_move=scale*base.informed_move)
    if axis=="flow":
        return replace(base,hit_intercept=scale*base.hit_intercept)
    if axis=="fee":
        shift=(scale-1.)*base.taker_fee
        return replace(base,maker_fee=base.maker_fee+shift,taker_fee=scale*base.taker_fee)
    if axis=="interval":
        return replace(base,decision=base.decision*scale)
    if axis=="base":return base
    raise ValueError(axis)


def sized_policy(policy, requested):
    if requested==1:
        return policy
    if requested==0:
        return lambda observation,env,mode: ()
    terms=replace(DEFAULT_TERMS,tranche_lots=requested)
    def decide(observation,env,mode):
        primary=observation.books["P1"]
        if primary is None:
            return ()
        return tuple(fw.RoutedIntent("P1",intent)
                     for intent in ladder_orders(primary,env,mode,terms))
    return decide


def intervention_options(name):
    return dict(books=tuple(fw.PORTFOLIO_BOOKS) if name=="Common" else ("P1",),
                funded_books=("P1",),observed_books=("P1",),
                book_law="preset",wallet=False,depth_levels=2,path_cap=100000000)



def scales(env,axis):
    if axis=="size":return (0,1,2,3,4)
    if axis=="interval":
        return tuple(sorted(set((.5,.75,.875,1.,1.125,1.25,2.,4.,16./env.decision))))
    if axis=="fee":return COMMON_SCALES+(8.,)
    return COMMON_SCALES


def scenarios(env):
    jobs=[("base",1)]
    for axis in (*AXES,"size"):
        jobs.extend((axis,x) for x in scales(env,axis) if x!=1)
    return jobs


def physical_edges(env,mode,policy,seed,paths,minwindow,axis,scale):
    if axis=="size" and scale==0:
        return [[0.,0.,0.] for _ in range(paths)]
    market=intervention_environment(env,axis,scale)
    if axis == "interval":
        # Keep both the baseline physical duration and its decision count at the tested spacing.
        minwindow = max(minwindow, (minwindow / env.decision) * market.decision)
    test=sized_policy(policy,int(scale)) if axis=="size" else policy
    return [fw.perpetual_edge_windows(market,mode,test,seed+j,minwindow,intervention_options(env.name)) for j in range(paths)]


def case_key(axis,scale):
    return "base=1" if scale==1 else f"{axis}={scale:g}"



def mean_se(draws):
    samples=np.asarray(draws,dtype=float)
    if len(samples)<2 or not np.isfinite(samples).all():
        raise ValueError("two or more finite independent seed outcomes required")
    return float(samples.mean()),float(samples.std(ddof=1)/math.sqrt(len(samples)))


def fmt(x):
    return f"{float(x):.3g}"


def tested_value(x):
    return str(float(x)).removesuffix(".0")


def estimate(draws):
    center,se=mean_se(draws)
    return f"{fmt(center)}±{fmt(3*se)}"


def supported_sign(draws):
    center,se=mean_se(draws)
    return 1 if center>3*se else -1 if center< -3*se else 0


def rates(d):
    # One row per independent physical seed. Columns: initialization, earlier and later period.
    a=np.asarray(d,dtype=float)
    if a.ndim!=2 or a.shape[1]!=3:
        raise ValueError("expected three equal, complete physical windows per seed")
    return (a[:,1]+a[:,2])/2.


def stationary_evidence(draws):
    a=np.asarray(draws)
    return supported_sign(a[:,2]-a[:,1])==0


def supported_pairs(grid, groups):
    """Opposite reliably estimated signs, even when an intermediate sign is unknown."""
    eligible = []
    for scale, group in zip(grid, groups):
        sign = supported_sign(rates(group)) if stationary_evidence(group) else 0
        if sign:
            eligible.append((scale, sign))
    return [(left, right) for (left, s), (right, t) in zip(eligible, eligible[1:]) if s != t]


def refinement_points(env, original):
    """Retest window discrepancies and possible sign changes on independent longer histories."""
    keys = {case_key(axis, x): (axis, x) for axis, x in scenarios(env)}
    selected = {keys[key] for key, rows in original.items() if not stationary_evidence(rows)}
    for axis in AXES:
        grid = scales(env, axis)
        groups = [original[case_key(axis, x)] for x in grid]
        for left, right in supported_pairs(grid, groups):
            # Retain intervening points whose short-path sign was uncertain.
            selected.update((axis, x) for x in grid if left <= x <= right)
            selected.add((axis, (left + right) / 2))
    if ('base', 1) in selected:
        selected.update((axis, 1) for axis in AXES)
        selected.add(('size', 1))
    # Every local difference and its denominator must use the same seed cohort.
    local = (.75, .875, 1., 1.125, 1.25)
    for axis in AXES:
        if any((axis, x) in selected for x in local):
            selected.update((axis, x) for x in local)
    if any(axis == 'size' for axis, _ in selected):
        selected.update(('size', x) for x in scales(env, 'size'))
    return sorted({('base', 1) if x == 1 else (axis, x) for axis, x in selected})


def interval_report(grid, groups, factor):
    signs = [supported_sign(rates(group)) if stationary_evidence(group) else 0 for group in groups]
    crossings = supported_pairs(grid, groups)
    if crossings:
        limits = ', '.join(f"[{tested_value(left*factor)}, {tested_value(right*factor)}]" for left, right in crossings)
        message = "opposite edge signs in " + limits
    else:
        message = f"no opposite signs resolved over [{tested_value(grid[0]*factor)}, {tested_value(grid[-1]*factor)}]"
    return message, signs


def paired_ratio(numerator, denominator):
    """Invert the three-SE test for the residual numerator - ratio * denominator."""
    a = np.asarray(numerator, dtype=float)
    b = np.asarray(denominator, dtype=float)
    if a.shape != b.shape or a.ndim != 1 or len(a) < 2:
        raise ValueError("matched seed panels are required")
    mean_b, se_b = mean_se(b)
    curvature = mean_b**2 - 9*se_b**2
    if curvature <= 0:
        return None
    estimate = float(a.mean()) / mean_b
    residual = a - estimate*b
    # In d = ratio - estimate the inverted inequality is
    # curvature*d^2 + 18*Cov(mean(residual),mean(b))*d - 9*Var(mean(residual)) <= 0.
    variance = float(np.var(residual, ddof=1)) / len(residual)
    cov = float(np.cov(residual, b, ddof=1)[0, 1]) / len(residual)
    offset = -9*cov / curvature
    radius = math.sqrt(offset**2 + 9*variance / curvature)
    center = estimate + offset
    return f"{fmt(estimate)} [{fmt(center-radius)}, {fmt(center+radius)}]"


def taker_fee_limit_scale(env, mode):
    if mode != "taker" or env.name == "Common" or env.batch_interval or env.taker_fee <= 0:
        return None
    # With no own orders the reduced continuous refresh gives the current projected book.
    # Either side can cross only if the most favourable rounding permits the first tranche.
    maximum = abs(env.dislocation) + env.grid.tick/2 - env.half_spread*(1+DEFAULT_TERMS.first_ratio)
    return maximum / env.taker_fee


def taker_fee_bound_report(data, limit):
    """An observed positive fee scale and the no-first-order upper bound bound the supremum."""
    positive = []
    for key, group in data.items():
        if key == "base=1" or key.startswith("fee="):
            if stationary_evidence(group) and supported_sign(rates(group)) > 0:
                positive.append(float(key.split("=")[1]))
    report = f"exact zero for s>s_I, s_I≈{limit:.8g}"
    if positive:
        lower = tested_value(max(positive))
        return report + f"; largest 3-SE positive tested scale {lower}, profitable-scale supremum in [{lower}, s_I]"
    return report + "; any profitable scale is ≤s_I, existence unresolved"


def inactive_taker_cells(env,mode,data):
    # At a no-order continuous reduced mesh the refreshed external bids are <= B
    # and asks >= A. Completing the width A-B with empty own queues gives (B,A).
    # A flat pure taker then remains flat if even the most favourable half-tick
    # rounding cannot put the first protected order through that delivered book.
    necessary_scale=taker_fee_limit_scale(env,mode)
    if necessary_scale is None or necessary_scale >= 1. - 1.e-10:
        return None
    for key,rows in data.items():
        if (not key.startswith("fee=") or float(key.split("=")[1])>necessary_scale+1.e-10):
            if np.any(np.asarray(rows)!=0):
                raise ArithmeticError("physical cash contradicts the flat-start IOC gate proof")
    exact="slope 0, E undefined at zero edge; edge is 0 throughout the nonnegative scale domain"
    result={METRIC[x]:exact for x in ("volatility","toxicity","flow")}
    result["Interval sensitivity"]="slope 0, E undefined; edge is 0 for all admissible intervals ≥0.001 s"
    result["Capacity"]="all feasible tranches tie at zero edge; every marginal is 0. E undefined at zero edge"
    result["Latency class"]="none; first IOC cannot cross from flat at any admissible decision interval"
    zero_fee=estimate(rates(data["fee=0"]))
    result["Fee sensitivity"]=(f"slope 0, E undefined at baseline; edge at s=0 {zero_fee} currency/s; "
                               + taker_fee_bound_report(data, necessary_scale))
    return result


def candidate_size_maximizers(rates_by_size, reliable):
    """Use all ten paired size contrasts; an uncertain comparison retains both possibilities."""
    # Bonferroni over ten two-sided contrasts and two possible seed panels in this cell.
    # Round t_(1-.05/40, n-1) upward using the least df per supported cohort.
    count = len(rates_by_size[0])
    critical = 3.291 if count >= 32 else 4.595 if count >= 8 else math.inf
    candidates = set(range(len(rates_by_size)))
    for i, row in enumerate(rates_by_size):
        for j in range(i):
            if not (reliable[i] and reliable[j]) or not math.isfinite(critical):
                continue
            difference, se = mean_se(row - rates_by_size[j])
            if difference > critical * se:
                candidates.discard(j)
            elif difference < -critical * se:
                candidates.discard(i)
    return sorted(candidates)


def cells_from_evidence(env, mode, data, refined=None):
    refined = {} if refined is None else refined
    expected = {case_key(axis, x) for axis, x in scenarios(env)}
    if set(data) != expected:
        raise ValueError("incomplete original edge experiment")
    fee_limit = taker_fee_limit_scale(env, mode)
    effective = dict(data, **refined)
    if fee_limit is not None:
        for key, group in effective.items():
            if key.startswith("fee=") and float(key[4:]) > fee_limit+1.e-10 and np.any(np.asarray(group)!=0):
                raise ArithmeticError("physical ledger contradicts the proved no-order fee region")
    inactive = inactive_taker_cells(env, mode, effective)
    if inactive is not None:
        return inactive
    unit = env.half_spread*env.grid.lot/env.decision
    output = {}
    for axis in AXES:
        local = (.75, .875, 1., 1.125, 1.25)
        # Use a single complete independent cohort for each ratio and slope comparison.
        source = refined if all(case_key(axis, x) in refined for x in local) else data
        def local_rates(x):
            return rates(source[case_key(axis, x)])
        def secant(left, right):
            return (local_rates(right)-local_rates(left))/(right-left)
        baseline = local_rates(1.)
        fine, wide = secant(.875, 1.125), secant(.75, 1.25)
        left, right = secant(.875, 1.), secant(1., 1.125)
        ratio = paired_ratio(fine, baseline)
        value = f"E {ratio}" if ratio is not None else f"E unresolved, slope/g₀ {estimate(fine/unit)}"
        if supported_sign(fine-wide) or supported_sign(right-left):
            value += ", slope depends on step or side"
        if any(not stationary_evidence(source[case_key(axis, x)]) for x in local):
            value += ", operating rate unresolved across windows"
        value += f"; coarse/g₀ {estimate(wide/unit)}, L/R {estimate(left/unit)}/{estimate(right/unit)}"
        extra = {float(key.split('=')[1]) for key in refined if key.startswith(axis+'=')}
        grid = sorted(set(scales(env,axis)) | extra)
        factor = env.decision if axis=="interval" else 1.
        groups = [effective[case_key(axis,x)] for x in grid]
        bracket, signs = interval_report(grid, groups, factor)
        output[METRIC[axis]] = value+"; "+bracket+(" s" if axis=="interval" else " ×")
        if axis=="fee" and fee_limit is not None:
            output[METRIC[axis]] += "; " + taker_fee_bound_report(effective, fee_limit)
        if axis=="interval":
            positive = [scale*factor for scale, sign in zip(grid,signs) if sign>0]
            if positive:
                end=max(positive)
                bucket = "ms" if end < .1 else "s" if end <= 10 else "min"
                output["Latency class"]=f"at least {tested_value(end)} s ({bucket}), upper boundary unresolved"
            else:
                output["Latency class"]=(f"no positive interval resolved at {len(grid)} tested points "
                                         f"from {tested_value(grid[0]*factor)} to {tested_value(grid[-1]*factor)} s")
    lots = scales(env, "size")
    source = refined if all(case_key("size", n) in refined for n in lots) else data
    panels = [source[case_key("size", n)] for n in lots]
    rates_by_size = [rates(panel) for panel in panels]
    cap = fw.lot_capacity(lambda n: float(rates_by_size[n].mean()), lots, env.grid.lot)
    changes = [b-a for a,b in zip(rates_by_size, rates_by_size[1:])]
    np.testing.assert_allclose(cap["marginal"], [d.mean()/env.grid.lot for d in changes])
    ratio = paired_ratio(changes[1], rates_by_size[1])
    elasticity = "right E "+ratio if ratio is not None else "right E unresolved"
    reliable = [stationary_evidence(panel) for panel in panels]
    signed = [supported_sign(d) if reliable[i] and reliable[i+1] else 0
              for i,d in enumerate(changes)]
    peaks = [str(i) for i in range(1, len(signed)) if signed[i-1]>0 and signed[i]<0]
    if signed[-1]>0:
        peaks.append("4 (plateau)")
    peak = "pointwise 3-SE local maximum at "+", ".join(peaks)+" lots" if peaks else "earlier maximum unresolved"
    marginals = "/".join(estimate(d/unit) for d in changes)
    candidates = ", ".join(map(str, candidate_size_maximizers(rates_by_size, reliable)))
    output["Capacity"]=(f"{elasticity}; marginal/g₀ from 0→1 to 3→4 lots {marginals}; "
                        f"{peak}; candidate maximizing lots {{{candidates}}} "
                        "(nominal simultaneous 95%, paired-seed t approximation); "
                        "zero marginal from 4 lots onward by the position cap")
    return output


@lru_cache(maxsize=24)
def intervention_cells(env, mode, policy):
    seed = EDGE_SEED+list(fw.PRESET_ROWS).index(env.name)*10000
    values = {case_key(axis,x): physical_edges(env,mode,policy,seed,8,60*env.decision,axis,x)
              for axis,x in scenarios(env)}
    refined = {case_key(axis,x): physical_edges(env,mode,policy,seed+100,32,120*env.decision,axis,x)
               for axis,x in refinement_points(env,values)}
    return cells_from_evidence(env,mode,values,refined)


def profile_definitions():
    """Economic expressions use the paid schedule; S denotes the paired-depth service law at h=p=ε↓0 (§8)."""
    rows = {}
    for mode in fw.MODE_NAMES:
        taker = mode == "taker"
        maker = mode == "maker"
        roi = (
            "For n fixed full service cycles, mean nU m/C, SD Θ(U√(nε)/C), "
            "skew sgn(b₃)Θ(1/√(nε)) when b₃≠0, excess +Θ(1/(nε)). "
            "For nε small all five Q equal nUx₀/C. "
            + ("ES equals zero; strict loss impossible." if taker else
               "ES is nUx₀/C−Θ(nεU/C); P(loss)=Θ(εᵏ), k=⌊nx₀/(x₀+8a)⌋+1."
               if maker else "ES equals nUx₀/C in the positive-increment cell; strict loss impossible.")
        )
        channels = (
            "In S, signed fee and message burden scale as filled units and tickets. "
            + ("All three nonzero channels are Θ(εU/L) when tariffs are positive."
               if taker else "Ordinary capture is +Θ(U/L), fees and tickets −Θ(U/L) at positive fixed tariffs.")
            + " Funding and mark channels vanish in S. See physical channel signs in §8."
        )
        inventory = (
            "Policy bound 2z₀, attained in the active service law; reachable bound can be zero. In a delayed two-leg service cycle held a fixed fraction "
            + ("of rare active cycles, RMS +Θ(z₀√ε)." if taker else
               "of ordinary cycles, RMS +Θ(z₀).")
            + " Regenerative boundary has no decaying mode. On a slow two-state boundary gap g, τ=+Θ(B/g)."
        )
        definitions = {
            "Edge rate": ("μ=Σμᵣ, μᵣ=H⁻¹Σⱼπⱼgⱼᵣ. S gives U m/L.",
                 "S: +Θ(εU/L), m=εb₁>0." if taker else
                 "S: +Θ(U/L) at x₀>0; correction (U/L)[εb₁+O(ε²)]. "
                 "At a zero of m the first nonvanishing term sets the sign.", "numeric"),
            "Sources of edge": ("For signed v mark spread v(m−P), basis v(S−m), fee −|v|f, and simultaneous vΔS. "
                 "mark old q at each move, debit actual messages, add dated funding and reward.", channels, "numeric"),
            "Variance rate": ("c₂=∂²Λ(0); S: U² Var(X)/L.",
                 "S: +Θ(U² εb₂/L), b₂>0. Slow inventory can add serial covariance in a live book.", "numeric"),
            "Sharpe rate": ("μ/√c₂; S: m/√(L Var X).",
                 "+Θ(√(ε/L)) at b₁>0." if taker else
                 "+Θ(1/√(Lε)) at x₀>0, with sign(m) on the other side of a break.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³; S: L κ₃(X)|κ₃(X)|/Var(X)³.",
                 "S: sgn(b₃)Θ(L/ε) if b₃≠0. On b₃=0 the next cumulant term is required.", "numeric"),
            "Kurtosis time": ("c₄/c₂²; S: L κ₄(X)/Var(X)².",
                 "S: +Θ(L/ε), since b₄>0. A nonrare mixture can have negative excess.", "numeric"),
            "Terminal loss exponent": ("−min(t≤0)Λ(t) for regular positive edge with attainable strict losses; "
                 "otherwise use the actual support and sign.",
                 "S: ιL=[x₀/(x₀+8a)]log(1/ε)+O(1), positive for a>0." if maker else
                 "S: +∞ at full cycles under the stated nonnegative support; on the actual grid apply the signed-law test.",
                 "numeric"),
            "Drawdown exponent": ("Solve Λ(−R)=0 on the fitted 4Δ endpoint clock with positive drift and "
                 "attainable downside. This prices initial-buffer breach and stationary current endpoint drawdown.",
                 "S: +Θ(log(1/ε)/(8aU)) for a>0; finite within-cycle excursions preserve the log rate." if maker else
                 "S: +∞; complete cycles gain nonnegative cash and within-cycle losses have a fixed bound. "
                 "In a regular near-break physical law R~2μ/c₂ as μ↓0 with finite nonzero c₂.",
                 "numeric"),
            "Tail class": ("Use support and E exp(tY) on each side at finite T. Label physical law and phase grid separately.",
                 "Fixed T: finite-atom endpoint grid is bounded. Physical baseline has finite exponential "
                 "moments of every real order under the bounded-clock/turnover hypotheses in §8. "
                 "At each fixed tilt t>0 the Chernoff bound is O(exp(−t l)) in cash loss l.", "numeric"),
            "Decision-horizon convexity": ("At h=Δ fit Y on (1,x,x²), x=ΔS; Γ=2 Cov(Y,v)/Var(v) "
                 "after residualizing x² on (1,x), β=Cov(Y,x)/Var(x)−Γ Cov(x²,x)/(2 Var(x)).",
                 "A joint law invariant under (x,Y)→(−x,Y) gives β=0. For two symmetric magnitude bands, Γ=2(g₂−g₁)/(s₂²−s₁²); "
                 "adverse outer-band differential −Θ(wz₀) at separated Θ(w) moves gives −Θ(z₀/w). "
                 "With q held and no fill, β=q, Γ=0.", "numeric"),
            "Relaxation-horizon convexity": ("Evaluate the same joint regression at the actual τ=−H/log r; "
                 "use real intra-step cash and mark at nonintegral τ.",
                 "At two separated symmetric magnitude bands with s₂²−s₁²=Θ(σ²τ), a signed "
                 "Θ(wz₀) change of conditional mean gives that sign and Θ(wz₀/(σ²τ)) curvature. "
                 "Sign-reflection symmetry gives β=0. Constant marks identify neither slope nor curvature.", "numeric"),
            "Inventory": ("p(q)=H⁻¹E∫₀ᴴ1{q(t)=q}dt in a stationary operating cycle; "
                 "RMS=√Σq²p(q), bound over actual event states, τ=−H/log r.", inventory, "numeric"),
            "Capital": ("C=m₀P₀Q* plus declared cash reserves on the comparison account. "
                 "Required worst-side margin m₀P₀ min(Qz₀,Q*), plus applicable reserves; disclose excess.",
                 "Deployed C=+Θ(m₀P₀Q*) at fixed reserve/margin ratio; changing Q alone leaves C fixed. Additional "
                 "lots beyond that cap add zero required margin.", "exact"),
            "One-day ROI": ("From flat kⱼ=∂ʲ log G_T(0), T=86400; ROI cumulants kⱼ/Cʲ; "
                 "strict loss, generalized inverse Q and fractional lower ES from full ordered law.", roi, "numeric"),
            "Thirty-day ROI": ("Same fixed-start calculation at T=2592000, retaining all dated cash events.", roi, "numeric"),
            "Capacity": ("At fixed cap compare μ(l+1)−μ(l) on whole lots per tranche. Report right "
                 "elasticity l[μ(l+1)−μ(l)]/μ(l) and first resolved nonpositive marginal.",
                 "A marginal passive lot requiring k positive-rate bounded-size sweeps during one life "
                 "contributes gross +Θ(wz₀νᵏ/Δ) inside a fixed paid cell. An IOC marginal lot needs "
                 "a second eligible external unit. All size increments from 2Q=4 lots onward have zero effect.", "numeric"),
            "Volatility sensitivity": ("Eσ=(σ/μ)∂σμ from full refit, holding physical times fixed; solve μ(σ*)=0.",
                 "At a single stale Gaussian price barrier at distance d>0 and age u, s=σ√u, "
                 "the log-scale change in its crossing probability is +Θ((d/s)exp(−d²/(2s²))); "
                 "multiply by its signed cash differential. Revaluation on a constant q has zero mean derivative.", "numeric"),
            "Toxicity sensitivity": ("Vary informed jump j at fixed marked sweep sizes and p_inf; "
                 "Eⱼ=(j/μ)∂ⱼμ. Compare all later orders on the moved mark and bracket μ=0.",
                 ("Taker's synchronous own-fill charge is zero; earlier inventory and later thresholds "
                  "can change the sign." if taker else
                  "At fixed passive filled lots the direct charge is −Θ(wz₀uₐ times passive fill frequency); "
                  "the other channels can reverse the total sign."), "numeric"),
            "Flow sensitivity": ("Scale ordinary arrival intensity at fixed marks, reach, and other physical "
                 "inputs. Eλ=(λ/μ)∂λμ, including price and queue changes; solve μ(λ*)=0.",
                 "An order requiring k marked sweeps before expiry has hit elasticity →k as ν↓0. "
                 + ("An IOC needs no organic sweep if executable depth already crosses; arrival derivative "
                    "then enters through later book/mark changes." if taker else
                    "The local gross passive derivative to log λ is +Θ(k wz₀νᵏ/Δ); "
                    "the signed net derivative also includes adverse revaluation and fee incidence."), "numeric"),
            "Fee sensitivity": ("Shift both fee schedules by (s−1)f_T, preserving the maker/taker difference. "
                 "Report Eₛ at s=1, and left/right changes on admission and rounding boundaries.",
                 "Within an invariant order/tier cell the fee-cash slope per unit s is −f_T × mean "
                 "filled shares/s. S magnitude "
                 + ("Θ(ε z₀f_T/L)." if taker else "Θ(z₀f_T/L) at small ε.") +
                 " At a tick or role change, compare the two full executions.", "numeric"),
            "Interval sensitivity": ("EΔ=(Δ/μ)∂Δμ with feed, matching, flow, funding and tariff clocks "
                 "fixed. Expiry moves with Δ. Compare one-sided differences and μ=0 brackets.",
                 "For one independent exposed spell, k required sweeps give duration elasticity k"
                 " at small λΔ; a quote sent per Δ contributes −c/Δ, with positive log-Δ slope c/Δ. "
                 "When these terms compete the total sign changes.", "numeric"),
            "Latency class": ("Class of sup{Δ≥1 ms: μ(Δ)>0}; use a lower bound at the last profitable tested Δ.",
                 "In the dilute one-sweep service region with net margin g and b charged requests per cohort, "
                 "the lower break of λzgΔ≈bc scales as +Θ(bc/(λzg)). The upper boundary depends on staleness, "
                 "role changes and missed depth. A grid cannot certify a global boundary.", "numeric"),
            "Time per event": ("At most four marginal limits and up to one further pass per side "
                 "to keep two passive prices distinct; fixed-depth top and delayed P1 record.",
                 "Θ(1) per decision for fixed lot/tick arithmetic. The number of limit evaluations stays bounded "
                 "even with an arbitrarily long public tape supplied by the evaluator.", "exact"),
            "Memory": ("Four parameters, two side headrooms and at most four instructions. "
                 "Use the freshest dated public/private snapshot.",
                 "Θ(1) live policy words in every mode; no inventory grid or tree stored by the trader.", "exact"),
            "Offline cost": ("Construct fixed parameters; no policy optimization. Retrospective numeric profile "
                 "costs are separate: K marked groups, J phases, n_f frequencies, m calendar runs.",
                 "Θ(1) policy initialization. For one Fourier batch of b frequencies the phase matrices "
                 "and grouped marks use O(b(J²+K)) work space; dense chronological products cost "
                 "O(n_f[(m+log n)J³+K]) for n complete cycles at fixed run lengths.", "exact"),
        }
        if set(definitions) != set(fw.PROFILE_METRICS):
            raise RuntimeError("incomplete E01 symbolic profile")
        rows[mode] = definitions
    return rows


def timing_cases():
    """Exercise delivered P1 states, active tiers, partial fills, expired and live cohorts."""
    cases = {name: [] for name in fw.MODE_NAMES}
    for mode in fw.MODE_NAMES:
        for name in ("Common", "Slow block", "Rebate venue"):
            env = fw.market_preset(name)
            def capture(view, market, role):
                cases[role].append((view, market))
                return policy(view, market, role)
            fw.portfolio_path(env, mode, capture, 13*env.decision, 52,
                              **intervention_options(name))

        private_view, market = next((v, e) for v,e in cases[mode] if v.books['P1'] is not None
                                    and v.books['P1'].image.account is not None)
        primary = private_view.books['P1']
        stopped = primary.image.account._replace(stopped=True)
        stopped_view = primary._replace(image=primary.image._replace(account=stopped),orders=())
        cases[mode].append((private_view._replace(books={'P1':stopped_view}),market))

        # Explicit snapshots cover both headroom boundaries, a repeated passive
        # tick, and a second protected IOC admitted on the original public image.
        env = fw.paired_depth_preset()
        center = env.grid.price_index(env.capital_mark, "nearest")
        account = fw.PrivateAccountImage(0., None, False, False, 0, 0., 0.,
                                         env.trading_fee("maker"), env.trading_fee("taker"),
                                         None, env.max_messages, env.message_window)
        for shift in (-5, 0, 5):
            bid, ask = center+shift-2, center+shift+2
            touch = fw.Touch(bid, ask, 1, 1)
            image = fw.MarketImage(0., touch, None, None, env.capital_mark, env.capital_mark,
                                   ((bid,1), (bid-1,3)), ((ask,1), (ask+1,3)), (), account=account)
            for lots in (-2, -1, 0, 1, 2):
                primary = fw.PathObservation(env.observation_delay, image, lots*env.grid.lot, (), (), (), ())
                view = fw.PortfolioObservation(primary.time, {"P1": primary}, (), (), None)
                cases[mode].append((view, env))
    return cases


def resource_cells(env, mode):
    """Deterministic live-work bounds, separately timed by the independent verifier."""
    max_calls = 4 if mode == "taker" else 6
    return {"Time per event": f"≤{max_calls} mode-order evaluations, ≤4 instructions per decision",
            "Memory": "4 policy parameters, ≤3 inventory/commitment totals, ≤4 outgoing instructions",
            "Offline cost": "0 optimization steps, 0 fitted live coefficients, 1 fixed parameter record"}


CHANNELS=("spread","fees","fair_value_basis","fill_mark","inventory_mark","funding","rewards",
          "messages","liquidation_penalty","transfer_cost","transit_mark")
INVENTORY, MARK, INT_Q2, GAIN, COMMIT_B, COMMIT_A, PRIVATE, DISLOC, BASIS, TIER, REWARD, HEADROOM, STOP = range(13)
COLS=13
def physical(env,mode,policy,horizon,seed,**options):
    return fw.portfolio_path(env,mode,policy,horizon,seed,**intervention_options(env.name),**options)
def phase_vector(view,e):
    b=view["books"]["P1"]
    holds=b["holds"]
    buy=sum(row[2] for row in holds if row[1].side==1)
    ask=sum(row[2] for row in holds if row[1].side==-1)
    q=b["q"]
    mark=b["mark"]
    # Counting delivered own IDs distinguishes live reservations from delayed reports.
    private=len(b["private_known_orders"])
    # Technical wallet headroom against E01's signed cap. Exact acceptance and actual
    # escrow still belong to the market driver. This is a projection coordinate only.
    headroom=(b["equity"]-2*e.grid.lot*abs(mark)*e.initial_margin)/(e.capital_mark*e.initial_margin)
    return (q,mark,b["integrated_q2"],view["gain"],buy,ask,private,b["sign"]["dislocation"],
            b["sign"]["basis"],b["previous_volume"],b["maker_volume"],headroom,b["stopped"])
def row_vector(view):
    return tuple(float(view["channels"].get(name,0.)) for name in CHANNELS)
def funding_coordinates(view,t):
    row=view["funding_eligibility"]["P1"]
    if t==0. and row is None:
        return (0.,0.,0.,0.)
    if row is None or not math.isclose(row[0],t,abs_tol=1e-9):
        raise ValueError(("missing left-limit funding state",t,row))
    return row

def collect_projection_path(e, mode, policy, horizon, seed):
    interval = e.decision
    name = e.name
    points=round(horizon/interval)
    if not math.isclose(points*interval,horizon):raise ValueError("complete observation intervals required")
    positions = e.grid.lot * np.arange(-2, 3)
    values=np.empty((points+1,RESIDENCE_START+len(positions)))
    nobs=0
    basis_mark = [] if uses_spot_exposure(e,mode) else None
    projection_stride = round(projection_step(e)/interval)
    def record(t,view):
        nonlocal nobs
        assert math.isclose(t,nobs*interval,abs_tol=1e-9)
        values[nobs,:COLS]=phase_vector(view,e)
        values[nobs,COLS:COLS+len(CHANNELS)]=row_vector(view)
        values[nobs,COLS+len(CHANNELS):RESIDENCE_START]=funding_coordinates(view,t)
        values[nobs,RESIDENCE_START:]=residence_vector(view["inventory_seconds"]["P1"], positions)
        if basis_mark is not None and nobs % projection_stride == 0:
            basis_mark.append(view["books"]["P1"]["inventory_basis_mark"])
        nobs+=1
    x=physical(e,mode,policy,horizon,seed,evaluator=record,sample_interval=interval,
               sample_fields=("gain","channels","books","funding_eligibility","inventory_seconds"))
    result=x["books"]["P1"]
    err=abs(x["gain"]-math.fsum(x["channels"].values()))
    limit=512*np.finfo(float).eps*max(abs(x["initial_nav"]),abs(x["final_nav"]),
                                      sum(abs(v) for v in x["channels"].values()),1.)
    if nobs!=points+1 or err>limit or x["capital_by_book"]!={"P1":x["capital"]}:
        raise ArithmeticError("unreconciled physical E01 trajectory")
    if result["min_inventory"] < -2*e.grid.lot or result["max_inventory"] > 2*e.grid.lot:
        raise ArithmeticError("physical E01 position cap violated")
    meta=dict(name=name,mode=mode,seed=seed,horizon=horizon,interval=interval,
              maker=result["maker_lots"],taker=result["taker_lots"],
              inventory_seconds=dict(result["inventory_seconds"]))
    if basis_mark is not None:
        meta["basis_inventory_mark"] = np.asarray(basis_mark)
    return meta, values

OPEN=("empty opening",)
FUND=CHANNELS.index("funding")
@dataclass(frozen=True)
class Partition:
    e: object
    mode: str
    resolution: str="full"
    def coordinates(self, row):
        q=float(row[INVENTORY])
        if self.e.name=="Calm small-tick" and self.mode=="taker":
            return (q,)
        if self.mode=="taker":
            busy=int(row[PRIVATE]>0)
        else:
            busy=int(row[COMMIT_B]+row[COMMIT_A]>0)
        tier=int(row[TIER]>=16*self.e.grid.lot) if self.mode!="taker" and self.e.name=="Common" else 0
        if self.resolution=="inventory":return (q,)
        if self.resolution=="full":
            # Basis marks telescope across successive steps on unchanged inventory.
            return (q,busy,int(row[DISLOC]),tier,int(row[BASIS]))
        raise ValueError("unknown E01 phase refinement")
    def view_state(self,view):
        return self.coordinates(phase_vector(view,self.e))
def projection_step(e):
    return 4*e.decision
def phase_keys(e,B):
    n=round(e.funding_period/B)
    reward=round(e.reward_period/B)
    if (not math.isclose(n*B,e.funding_period,rel_tol=0.,abs_tol=1e-9)
        or not math.isclose(reward*B,e.reward_period,rel_tol=0.,abs_tol=1e-9) or n%reward):
        raise ValueError("calendar grids must close exactly")
    return n,reward
def new_grid(states,delta,e,B):
    return fw.SampledPolicyGrid(states,[0 if s==OPEN else s[0] for s in states],CHANNELS,B,
                  cash_bin=delta*e.half_spread*e.grid.lot,price_bin=delta*e.half_spread,max_groups=400000)
def uses_spot_exposure(env, mode):
    """Two non-Common continuous-book fits with high variance from held spot risk."""
    return env.name == "Toxic flow" and mode in ("maker", "taker")


def balance_exposure(controls, destinations):
    """Positive mark weights with fixed destination counts and two source martingale moments."""
    scale = np.sqrt(np.mean(controls**2, axis=0))
    if not np.all(np.isfinite(scale)):
        raise ArithmeticError("nonfinite predictable-exposure controls")
    active = scale > 0.
    if not active.any():
        return np.ones(len(controls)), 0.
    x = controls[:,active] / scale[active]
    _, dest = np.unique(destinations, return_inverse=True)
    counts = np.bincount(dest)

    def statistics(parameters):
        score = np.einsum("ij,j->i", x, parameters)
        maxima = np.full(len(counts), -np.inf)
        np.maximum.at(maxima, dest, score)
        relative = np.exp(score-maxima[dest])
        totals = np.bincount(dest, relative)
        weights = relative * (counts / totals)[dest]
        group_means = np.column_stack([np.bincount(dest, weights*column)/counts for column in x.T])
        centered = x-group_means[dest]
        residual = np.einsum("i,ij->j", weights, x)/len(x)
        hessian = np.einsum("ij,i,ik->jk",centered,weights,centered)/len(x)
        return weights, residual, hessian

    parameters = np.zeros(x.shape[1])
    for _ in range(40):
        weights, residual, hessian = statistics(parameters)
        error = float(np.max(abs(residual)))
        if error < 1.e-10:
            if (np.any(weights <= 0.) or not np.all(np.isfinite(weights)) or
                    not np.allclose(np.bincount(dest,weights),counts,rtol=3.e-13,atol=1.e-12)):
                raise ArithmeticError("calibrated marks lost positivity or destination mass")
            return weights, error
        direction = np.linalg.lstsq(hessian, residual, rcond=1.e-12)[0]
        for backtrack in range(30):
            candidate = parameters - (2.**-backtrack)*direction
            if np.linalg.norm(statistics(candidate)[1]) < np.linalg.norm(residual):
                parameters = candidate
                break
        else:
            break
    raise ArithmeticError("the physical source row cannot balance both predictable-exposure moments")


def calibrated_marks(env, records, rows, states):
    """Reweight realized marks within each observed source/destination pair."""
    if (env.batch_interval or any((env.customer_demand, env.trade_sign_response,
                                    env.hedge_depth_recovery, env.displayed_supply))):
        raise ValueError("spot exposure controls need the symmetric continuous opportunity law")
    informed = sum(mass*env.informed_chance(size) for size,mass in env.size_law)
    opportunity_rate = env.hit_intercept * math.exp(env.kappa*env.half_spread)
    variance_rate = (env.sigma**2 + env.news_rate*env.news_move**2
                     + 2*opportunity_rate*informed*env.informed_move**2)
    basis_channel = CHANNELS.index("inventory_mark") + COLS
    phase_ids = {state:i for i,state in enumerate(states)}
    src, dst, controls, lengths = [], [], [], []
    for (meta,_), (observed, phases) in zip(records, rows):
        basis_mark = np.asarray(meta["basis_inventory_mark"])
        if basis_mark.shape != (len(phases),):
            raise ValueError("a funding-free spot exposure needs every dated basis revaluation")
        gain = np.diff(observed[:,basis_channel]-basis_mark)
        bracket = variance_rate*np.diff(observed[:,INT_Q2])
        controls.append(np.column_stack((gain, gain**2-bracket)))
        src.extend(phase_ids[key] for key in phases[:-1])
        dst.extend(phase_ids[key] for key in phases[1:])
        lengths.append(len(gain))
    moments = np.vstack(controls)
    src, dst = np.asarray(src), np.asarray(dst)
    weights = np.ones(len(src))
    diagnostics = []
    for i,state in enumerate(states):
        use = src == i
        if state == OPEN:
            continue
        fitted, error = balance_exposure(moments[use], dst[use])
        weights[use] = fitted
        diagnostics.append(dict(state=state, observations=len(fitted),
            effective_samples=float(fitted.sum()**2/np.dot(fitted,fitted)),
            minimum_weight=float(fitted.min()),maximum_weight=float(fitted.max()),
            scaled_moment_residual=error))
    return np.split(weights,np.cumsum(lengths)[:-1]), diagnostics


def build_fine(records,e,mode,*,width=.5,resolution="full",opening=()):
    """Fit from sequences (metadata, exact state/wealth arrays) produced by physical_run."""
    B=projection_step(e)
    n,reward=phase_keys(e,B)
    part=Partition(e,mode,resolution)
    rows=[]
    observed=set()
    for item,v in records:
        dt=item["interval"]
        step=round(B/dt)
        if step<1 or not math.isclose(B,dt*step):raise ValueError("wrong sampling interval")
        vv=v[::step]
        ids=[OPEN]+[part.coordinates(row) for row in vv[1:]]
        observed.update(ids)
        rows.append((vv,ids))
    states=(OPEN,*sorted(observed-{OPEN}))
    grids={k:new_grid(states,width,e,B) for k in ("ordinary","reward","funding")}
    shadow_residual=0.
    nonhour=[]
    shared=[]
    weights, calibration = (calibrated_marks(e,records,rows,states) if uses_spot_exposure(e,mode)
                            else (None, []))
    for row_index,(vv,ids) in enumerate(rows):
        cc=np.diff(vv[:,COLS:COLS+len(CHANNELS)],axis=0)
        dx=np.diff(vv[:,MARK])
        for m,(src,dest,inc,px) in enumerate(zip(ids,ids[1:],cc,dx),start=1):
            weight = 1. if weights is None else weights[row_index][m-1]
            pays=m%reward==0
            if e.name == "Common" and not pays:
                grids["ordinary"].add(src,dest,inc,px)
                continue
            base=inc.copy()
            base[FUND]=0.
            if e.name == "Common":
                grids["reward"].add(src,dest,base,px)
            else:
                # Without a volume tier or paid pool the only active calendar
                # is funding. Every pre-decision mesh has the same holding law.
                grids["ordinary"].add(src,dest,base,px,weight=weight)
            boundary=vv[m]
            left_limit=boundary[COLS+len(CHANNELS):COLS+len(CHANNELS)+4]
            if len(left_limit)!=4 or not np.isfinite(left_limit).all():
                # Existing trajectories may predate the left-limit evaluator.
                # They still supply fully observed ordinary and reward intervals.
                continue
            t,q,basis,stopped=left_limit
            if not math.isclose(t,B*m,abs_tol=1e-11):raise ValueError("noncontemporaneous funding eligibility")
            cash=0. if stopped else e.funding_cash(q,basis)
            if m%n==0:
                shadow_residual=max(shadow_residual,abs(cash-inc[FUND]))
                shared.append((cash,inc[FUND]))
            else:
                nonhour.append(inc[FUND])
            settled=base.copy()
            settled[FUND]=cash
            grids["funding"].add(src,dest,settled,px,weight=weight)
    # A long training trajectory supplies only one freshly initialized row.
    # Independent short paths resolve the start conditional on no delivered
    # orders, a mark at the initial lattice point and randomly drawn signs.
    for _, values in opening:
        first, last = values[0], values[-1]
        dest = part.coordinates(last)
        if dest not in grids["ordinary"].ids:
            raise ArithmeticError(("newly observed reachable opening phase", dest))
        cash = last[COLS:COLS+len(CHANNELS)] - first[COLS:COLS+len(CHANNELS)]
        grids["ordinary"].add(OPEN, dest, cash, last[MARK]-first[MARK])
    # The dealer has an empty start at t=0 only. No incoming edge goes to that
    # phase at any later time. On later calendar phases its mathematically
    # unreachable row can be completed by an arbitrary probability row.
    for key in ("reward","funding"):
        if key=="reward" and e.name!="Common":continue
        grids[key].add(OPEN,states[1],np.zeros(len(CHANNELS)),0.)
    out={}
    diag={}
    for label,grid in grids.items():
        if label=="reward" and e.name!="Common":continue
        missing=[s for s,c in zip(states,grid.counts) if c==0]
        if missing:raise ValueError((label,"no observations at reachable candidates",missing))
        out[label],diag[label]=grid.compile()
    sched=[]
    count=n//reward
    for i in range(count):
        if reward>1:sched.append(("ordinary",reward-1))
        sched.append(("funding" if i==count-1 else "reward",1))
    if e.name!="Common":sched=[("ordinary",n-1),("funding",1)]
    if not shared or max(map(abs,nonhour),default=0.)>1e-11 or shadow_residual>1e-12:
        raise AssertionError(("mismatched funding clock",len(shared),shadow_residual))
    return fw.PeriodicKernel(out,sched),dict(diagnostics=diag,states=states,partition=part,
        from_initial=0,matched_settlements=len(shared),settlement_residual=shadow_residual,
        weights=weights,calibration=calibration)

RESIDENCE_START = COLS + len(CHANNELS) + 4


def residence_vector(holding_seconds, positions):
    """Calendar seconds at each permitted position, including unvisited positions."""
    seconds = np.zeros(len(positions))
    for raw_q, duration in holding_seconds.items():
        q = float(raw_q)
        idx = int(np.searchsorted(positions, q))
        if idx == len(positions) or positions[idx] != q or duration < 0.:
            raise ValueError("physical residence has an invalid position or duration")
        seconds[idx] = duration
    return seconds


def residence_rewards(records, env, report):
    """Conditional expected holding seconds and independent integrated q² per projection step."""
    B = projection_step(env)
    _, reward = phase_keys(env, B)
    part = report["partition"]
    ids = {state:i for i,state in enumerate(report["states"])}
    positions = env.grid.lot * np.arange(-2, 3)
    q2 = positions**2
    names = ("ordinary", "reward", "funding") if env.name == "Common" else ("ordinary", "funding")
    totals = {key: np.zeros((len(ids), len(q2)+1)) for key in names}
    counts = {key: np.zeros(len(ids), dtype=float) for key in names}
    for row_index,(meta,values) in enumerate(records):
        stride = round(B/meta["interval"])
        vv = values[::stride]
        if (values.shape[1] != RESIDENCE_START+len(positions) or
                not math.isclose(stride*meta["interval"], B) or
                not math.isclose((len(vv)-1)*B, meta["horizon"])):
            raise ValueError("complete physical intervals and holding coordinates required")
        cumulative = vv[:,RESIDENCE_START:]
        exact_end = residence_vector(meta["inventory_seconds"], positions)
        # Subtractions of two cumulative counters can expose their roundoff.
        tol = 512*np.finfo(float).eps*max(1., meta["horizon"])
        elapsed = np.diff(cumulative, axis=0)
        integrated = np.diff(vv[:,INT_Q2])
        if (not np.isfinite(cumulative).all() or np.any(cumulative[0] != 0.)
                or not np.allclose(cumulative[-1], exact_end, rtol=0., atol=tol)
                or np.any(elapsed < -tol)
                or not np.allclose(elapsed.sum(axis=1), B, rtol=0., atol=tol)
                or not np.allclose(np.einsum("ij,j->i",elapsed,q2), integrated,
                                   rtol=0., atol=tol*max(1.,q2.max()))):
            raise ArithmeticError("inconsistent per-position holding time or integrated inventory")
        observations = np.column_stack((elapsed, integrated))
        sources = np.array([ids[OPEN]]+[ids[part.coordinates(row)] for row in vv[1:-1]])
        cut = np.arange(1, len(vv)) % reward == 0
        all_steps = np.ones(len(cut), dtype=bool)
        groups = ({"ordinary":~cut, "reward":cut, "funding":cut} if env.name == "Common"
                  else {"ordinary":all_steps, "funding":all_steps})
        for key, steps in groups.items():
            # A fresh account has no recurrent probability and its extra short
            # entry paths do not describe any operating interval.
            use = steps & (sources != ids[OPEN])
            if report["weights"] is None:
                np.add.at(totals[key], sources[use], observations[use])
                np.add.at(counts[key], sources[use], 1)
            else:
                weights = report["weights"][row_index][use]
                np.add.at(totals[key], sources[use], observations[use]*weights[:,None])
                np.add.at(counts[key], sources[use], weights)
    for key in names:
        observed = counts[key] > 0
        if not np.all(observed[np.arange(len(ids)) != ids[OPEN]]):
            raise ValueError(("missing recurrent candidate holding observations", key))
        totals[key][observed] /= counts[key][observed,None]
    return positions, totals


def cycle_reward_rate(fine, boundary, rewards):
    """Average expected physical rewards per second over the recurrent E01 cycle."""
    if fine.start_step != 0:
        raise ValueError("E01 residence is fitted at the opening calendar offset")
    start = np.asarray(boundary, dtype=float)
    if (start.shape != (fine.n,) or not np.isfinite(start).all() or np.any(start < 0.)
            or not math.isclose(float(start.sum()), 1., abs_tol=1.e-10, rel_tol=0.)):
        raise ValueError("invalid cycle boundary law")
    current = start.copy()
    result = np.zeros(next(iter(rewards.values())).shape[1])
    transitions = {key:kernel.matrix() for key,kernel in fine.kernels.items()}
    for key, run in fine.runs:
        for _ in range(run):
            result += np.einsum("i,ij->j", current, rewards[key], optimize=False)
            current = np.einsum("i,ij->j", current, transitions[key], optimize=False)
    if not np.allclose(start, current, rtol=0., atol=1.e-10):
        raise ArithmeticError("boundary law is not stationary for the calendar cycle")
    return result/(fine.period*fine.block_seconds)


def time_law(records, env, fine, report, stationary):
    """Continuous-time inventory marginal of the fitted periodic operating law."""
    positions, rewards = residence_rewards(records, env, report)
    boundary = stationary["boundary_stationary"]
    if boundary[report["states"].index(OPEN)] != 0.:
        raise ArithmeticError("the empty entry state has recurrent probability")
    result = cycle_reward_rate(fine, boundary, rewards)
    mass, expected_q2 = result[:-1], result[-1]
    if (np.any(mass < 0.) or not math.isclose(float(mass.sum()), 1., abs_tol=1.e-10, rel_tol=0.)
            or not math.isclose(float(np.dot(mass, positions**2)), expected_q2,
                                abs_tol=1.e-10*max(1.,max(positions**2)), rel_tol=1.e-10)):
        raise ArithmeticError("periodic calendar inventory law failed its mass or RMS check")
    mass = mass / mass.sum()
    return {float(q):float(p) for q,p in zip(positions, mass) if p > 0.}


def convexity(records,h,e):
    """Use jointly observed endpoints; independent clusters give regression covariance."""
    rows=[]
    for m,v in records:
        i=round(h/m["interval"])
        if i<1 or i>=len(v) or not math.isclose(i*m["interval"],h,rel_tol=2e-12,abs_tol=1e-11):
            raise ValueError("need actual time-aligned terminal marked observations")
        x=(v[i:,MARK]-v[:-i,MARK])/e.half_spread
        y=v[i:,GAIN]-v[:-i,GAIN]
        a=np.column_stack((np.ones(len(x)),x,x*x))
        rows.append((a,y))
    return regress(rows,e.half_spread)
def regress(rows,scale):
    design=np.concatenate([r[0] for r in rows])
    y=np.concatenate([r[1] for r in rows])
    x=design[:,1]*scale
    fit=fw.fit_convexity(fw.PathSample(y,x,None))
    if fit['status']!='identified':
        return {"status":"unidentified","reason":"insufficient actual joint price support"}
    b=np.asarray((fit['intercept'],fit['beta']*scale,fit['gamma']*scale**2/2.))
    # Physical path clusters keep within-path overlap and shared latent states.
    gram_inv=np.linalg.inv(np.einsum("ji,jk->ik",design,design,optimize=False))
    scores=np.array([np.einsum("ji,j->i",a,z-np.einsum("ij,j->i",a,b,optimize=False),optimize=False) for a,z in rows])
    n=len(scores)
    if n<3:raise ValueError("insufficient independent paths for clustered covariance")
    cov=np.einsum("ij,kj,kl,ln->in",gram_inv,scores,scores,gram_inv,optimize=False)*n/(n-1)
    se=np.sqrt(np.maximum(np.diag(cov),0.))
    return dict(intercept=fit["intercept"],beta=fit["beta"],gamma=fit["gamma"],
                standard_error=dict(intercept=float(se[0]),beta=float(se[1]/scale),gamma=float(2*se[2]/scale**2)),
                status="numeric",paths=n,observations=len(y),horizon_alignment="actual physical endpoints")

def endpoint_sample(e,mode,policy,seed,phase,h,*,warm_periods=2):
    # Sample a uniformly rotating decision phase of a settled fee/reward epoch.
    # Funding calendars separated by a whole reward period leave the control,
    # orders, inventory, fills and other ledger entries unchanged in this
    # operating account. Integrate exactly over the location of the hourly
    # funding cutoff among identical surrounding reward epochs.
    step=e.decision
    period=e.reward_period
    orbit=round(e.funding_period/period)
    assert math.isclose(orbit*period,e.funding_period)
    begin=warm_periods*period+phase*step
    end=begin+h
    edges={}
    funding=[]
    def tap(t,view):
        if t==begin or t==end:
            edges[t]=(view["gain"]-view["channels"]["funding"],view["marks"]["P1"])
        if begin<t<=end and math.isclose(t/period,round(t/period),abs_tol=1e-12,rel_tol=0.):
            when,q,basis,stopped=funding_coordinates(view,t)
            funding.append((round(when/period)%orbit,0. if stopped else e.funding_cash(q,basis)))
    x=physical(e,mode,policy,end,seed,evaluator=tap,sample_interval=step,
               sample_fields=("gain","channels","marks","funding_eligibility"))
    if set(edges)!={begin,end}:
        raise ArithmeticError(("actual horizon endpoints missing",begin,end,tuple(edges)))
    first,mark=edges[begin]
    gain=edges[end][0]-first
    px=edges[end][1]-mark
    # LS linear coefficient vector depends only on E[Z Y] when design Z is
    # identical for every calendar alignment. Averaging the possible funding
    # payments is equivalent to including every equally weighted alignment.
    gain+=math.fsum(cash for _,cash in funding)/orbit
    if x["books"]["P1"]["stopped"]:raise ArithmeticError("unexpected terminal state in operating path")
    return px,gain,len(funding)

def gap_regression(e,mode,policy,h,seed,*,epochs=3,warm_periods=2,report=False):
    period=round(e.reward_period/e.decision)
    if period<1 or not math.isclose(period*e.decision,e.reward_period):raise ValueError("incompatible decision clock")
    # Rotate through every phase exactly once per epoch. Each row is a fresh
    # independent physical trajectory at the exact requested holding horizon.
    rows=[]
    cutoffs=0
    for i in range(period*epochs):
        dx,dy,branches=endpoint_sample(e,mode,policy,seed+i,i%period,h,warm_periods=warm_periods)
        x=dx/e.half_spread
        rows.append((np.asarray([[1.,x,x*x]]),np.array([dy])))
        cutoffs+=branches
    out=regress(rows,e.half_spread)
    out.update(horizon=h,calendar_marginal="equal-weight decision phases; left-limit funding orbit",
               observed_cutoffs=cutoffs,warmup_seconds=warm_periods*e.reward_period)
    return out

def e01_whole_cycles(records, env):
    """Fit opening and settled full-hour laws; the finer projection resolves inventory."""
    period = env.funding_period
    labels = ("fresh flat account", "settled account")
    grid = fw.SampledPolicyGrid(labels, (0., 0.), CHANNELS, period,
                                cash_bin=.05*env.half_spread*env.grid.lot, price_bin=.05*env.half_spread)
    samples = []
    for meta, values in records:
        steps = round(period/meta["interval"])
        if not math.isclose(steps*meta["interval"],period) or len(values)!=2*steps+1:
            raise ArithmeticError("expected a fresh path through two entire funding cycles")
        ends=values[::steps]
        cash = np.diff(ends[:,COLS:COLS+len(CHANNELS)],axis=0)
        for i, (ch, dx) in enumerate(zip(cash,np.diff(ends[:,MARK]))):
            grid.add(labels[i],labels[1],ch,dx)
        samples.append(cash.sum(axis=1))
    return grid.compile()[0], np.asarray(samples)


def e01_bridge_precision(samples, env, capital):
    """Sampling resolution of first and recurrent whole-hour cumulants in ROI units."""
    def cumulant_se(x):
        z=x-np.mean(x)
        m2=np.mean(z*z)
        m3=np.mean(z**3)
        # Influence functions for the first four cumulants, up to constants.
        influence=np.column_stack((z,z*z,z**3-3*m2*z,z**4-6*m2*z*z-4*m3*z))
        # Second order in the sample moments matters for small or nearly
        # symmetric samples; protect against vanishing plug-in skew scores.
        n=len(x)
        return (np.std(influence,axis=0,ddof=1)+np.array([0.,m2,3*m2**1.5,9*m2*m2])/np.sqrt(n))/np.sqrt(n)
    first, settled=(cumulant_se(x) for x in samples.T)
    powers=capital**np.arange(1,5)
    return {day:6*(first+(round(day*86400./env.funding_period)-1)*settled)/powers
            for day in (1,30)}


class E01PhysicalCase:
    """Collect E01's actual P1 observations and fit two stated pricing clocks."""
    def __init__(self, env, mode, policy):
        self.env, self.mode, self.policy = env, mode, policy
        self.capital = fw.preset_account(env,"A","perpetual",check_wallet=False).equity(env.capital_mark)
        self._built = None
        self._profile = None
        self._options = {}
        self._bounds = {}
        self.diagnostics = {}

    def _records(self, env, mode, policy):
        index=list(fw.PRESET_ROWS).index(env.name)
        mode_index=fw.MODE_NAMES.index(mode)
        if env.name=="Common":
            starts=(51000+10000*mode_index,)
            n=24
        else:
            # Calm's first IOC is unreachable. Both passive policies replay the same
            # two independent seed cohorts, always exercising the requested mode.
            cohorts = ("maker","mixed") if env.name=="Calm small-tick" and mode!="taker" else (mode,)
            starts=tuple(200000+5000*index+1000*fw.MODE_NAMES.index(m) for m in cohorts)
            n={("Large-tick","maker"):32,("Toxic flow","maker"):64,("Toxic flow","taker"):64}.get((env.name,mode),8)
        return [collect_projection_path(env,mode,policy,2*env.funding_period,seed)
                for first in starts for seed in range(first,first+n)]

    def _coarse_fit(self, env, mode, policy):
        records = self._records(env,mode,policy)
        kernel, samples = e01_whole_cycles(records,env)
        self._bounds.update(e01_bridge_precision(samples,env,self.capital))
        return kernel

    def _opening(self, env, mode, policy):
        if env.name=="Calm small-tick" and mode=="taker":
            return ()
        base=9_000_000+10000*list(fw.PRESET_ROWS).index(env.name)
        cohorts=("maker","mixed") if env.name=="Calm small-tick" else (mode,)
        starts=(base+3000*fw.MODE_NAMES.index(m) for m in cohorts)
        return (collect_projection_path(env,mode,policy,projection_step(env),seed)
                for first in starts for seed in range(first,first+2048))

    def _fine_from_records(self, records, env, mode, policy, *, opening=None):
        if opening is None:
            opening=self._opening(env,mode,policy)
        fine, report = build_fine(records,env,mode,opening=opening)
        stationary = fine.operating_statistics(0)
        cumulative=stationary["cumulants"]
        stable_variance=cumulative[1]
        if stable_variance>0.:
            # Centered cycle transforms have a contour set by step noise and
            # the ordinary active-chain gap, as well as the full cycle.
            # The basis-conditioned Calm law has a small fourth cumulant.
            # A wider contour resolves that coefficient above rounding noise.
            scale=1. if env.name=="Calm small-tick" and mode!="taker" else .55
            radius=scale/math.sqrt(stable_variance*env.funding_period)
            contour=fw.check_cauchy_derivatives(fine,(radius,1.4*radius),nodes=32)
            self.diagnostics['cauchy_relative_error']=float(np.max(
                abs(np.array(contour)-cumulative)/np.maximum(abs(cumulative),1.e-300)))
        inactive=env.name=="Calm small-tick" and mode=="taker"
        if inactive and any(x[0]['maker'] or x[0]['taker'] for x in records):
            raise ArithmeticError("flat-account no-cross invariant failed")
        if inactive:
            tail=dict(lower="bounded at zero",upper="bounded at zero",constant_wealth_path=True,
                      basis="from flat the two eligible IOC inequalities fail at every publication")
        else:
            tail=dict(lower="exponential (all finite tilts)",upper="exponential (all finite tilts)",
                      basis="bounded exposed size and turnover at fixed horizon; Gaussian and bounded compound-Poisson shocks")
        h = stationary["inventory"]["relaxation_seconds"]
        cache={env.decision:convexity(records,env.decision,env)}
        mode_index=fw.MODE_NAMES.index(mode)
        seed=1400000+50000*list(fw.PRESET_ROWS).index(env.name)+10000*mode_index
        def compute_convexity(seconds):
            if seconds not in cache:
                cache[seconds]=gap_regression(env,mode,policy,seconds,seed,epochs=3)
            return cache[seconds]
        self._options.update(roi_options={day:dict(max_fourier_bins=2048) for day in (1,30)},
                             inventory_extrema=0. if inactive else 2*env.grid.lot,
                             calendar_inventory=time_law(records,env,fine,report,stationary),tail=tail,convexity_at=compute_convexity)
        self.diagnostics.update(phase=report, convexity=cache, relaxation=h)
        return fine

    def fit_pair(self, env, mode, policy):
        records = self._records(env,mode,policy)
        coarse, samples = e01_whole_cycles(records,env)
        self._bounds.update(e01_bridge_precision(samples,env,self.capital))
        fine = self._fine_from_records(records,env,mode,policy)
        return coarse, fine

    def _fine_fit(self, env, mode, policy):
        return self._fine_from_records(self._records(env,mode,policy),env,mode,policy)

    def primary(self):
        if self._built is None:
            self._built=self._fine_fit(self.env,self.mode,self.policy)
        return self._built,self._options

    def profile(self):
        if self._profile is None:
            model,options=self.primary()
            self._profile=fw.policy_profile(model,self.env.decision,self.capital,initial=0,**options)
        return self._profile

    def experiment(self):
        env=self.env
        seed_offset=15000*list(fw.PRESET_ROWS).index(env.name)+4000*fw.MODE_NAMES.index(self.mode)
        def initial_phase(view):
            account=view['books']['P1']
            if account['q'] or account['holds'] or view['gain']:
                raise ValueError('a date-zero verifier requires the fresh, flat P1 account')
            return 0
        def trial(seconds, offset):
            scale=env.half_spread*env.grid.lot*math.sqrt(seconds/env.decision)
            return dict(initial=0,starting_state='fresh flat P1, empty orders and no delivered book',
                        horizon_seconds=seconds,cash_unit='settlement unit',tilt_unit='1/settlement unit',
                        tilts=tuple(t/scale for t in (-.15,-.075,.075,.15)),paths=16,
                        seed=(4_500_000 if offset else 4_000_000)+seed_offset+offset)
        short=projection_step(env)
        def fine_trial(seconds, offset):
            return dict(trial(seconds,offset),start_seconds=0.,start_step=0,phase_source='evaluator',
                        phase=initial_phase,initial_states=[0])
        cutoffs=('reward_period','tier_period','funding_period') if env.name=='Common' else ('funding_period',)
        return dict(kind='projection',initial=0,capital=self.capital,fit=self._coarse_fit,fit_pair=self.fit_pair,
                    trial=trial(env.funding_period,0),
                    physical=dict(engine='portfolio',product='perpetual',options=intervention_options(env.name),
                                  initial_phase=initial_phase),
                    profile_clock='periodic',profile_options=self._options,
                    periodic=dict(fit=self._fine_fit,initial=0,initial_phase=initial_phase,
                                  clock_fields=cutoffs,roi_cumulant_bounds=self._bounds,
                                  relation='Complete initial and settled funding-cycle cash versus chronological four-decision phase kernels.',
                                  intracycle_evidence='Exact holding seconds, signed extrema, joint decision/relaxation physical windows and direct left-limit funding values.',
                                  trials=[fine_trial(short,2000),fine_trial(env.funding_period,1000)]))


def supplemental_cells(env, mode, actual_policy, profile):
    """The numerical table uses the same policy for every physical intervention."""
    if not math.isfinite(profile["capital"]) or profile["capital"] <= 0:
        raise ValueError("E01 requires a funded P1 account")
    return {**intervention_cells(env, mode, actual_policy), **resource_cells(env, mode)}


def verification_cases():
    evaluations = {}
    for mode in fw.MODE_NAMES:
        evaluations[mode] = {}
        for name, env in fw.profile_markets().items():
            experiment = E01PhysicalCase(env, mode, policy).experiment()
            evaluations[mode][name] = {**experiment, "supplement": supplemental_cells}
    return dict(definitions=profile_definitions(), unavailable={}, evaluations=evaluations,
                timing=timing_cases(), claims=service_claims())


def placement_charge_coefficients(kernel):
    """Price the same Common orders at three placement tariffs on the fitted calendar."""
    rates = []
    for scale in (0., 1., 2.):
        steps = {}
        for name, step in kernel.kernels.items():
            cash = step.reward.copy()
            cash[:, step.labels.index("messages")] *= scale
            steps[name] = fw.AdditiveKernel(
                step.n, step.source, step.destination, step.weight, cash, step.move,
                block_seconds=step.block_seconds, labels=step.labels, inventory=step.inventory,
                endpoint_only=True,
            )
        priced = fw.PeriodicKernel(steps, kernel.runs, start_step=kernel.start_step)
        rates.append(priced.operating_statistics(0)["cumulants"][:2])
    (a, c), (mean_one, var_one), (_, var_two) = rates
    quadratic = (var_two - 2*var_one + c) / 2
    return {"edge": [float(a), float(mean_one-a)],
            "variance": [float(c), float(var_one-c-quadratic), float(quadratic)]}


def evaluate_table_cell(task):
    mode, name, output = task
    env = fw.market_preset(name)
    case = E01PhysicalCase(env, mode, policy)
    kernel, options = case.primary()
    if output == "placement":
        return mode, name, placement_charge_coefficients(kernel)
    if output == "common":
        headline = fw.policy_profile(kernel, env.decision, case.capital, initial=0,
                                     catalogue_only=True, **options)
        return mode, name, headline
    profile = fw.policy_profile(kernel, env.decision, case.capital, initial=0, **options)
    values = {**fw.core_cells(kernel, profile), **supplemental_cells(env, mode, policy, profile)}
    return mode, name, values


def main():
    import argparse
    import json
    import multiprocessing
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--profile", action="store_const", dest="output", const="profile",
                         help="print the three full profile tables")
    command.add_argument("--common", action="store_const", dest="output", const="common",
                         help="print the three common-market headlines")
    command.add_argument("--placement-rates", action="store_const", dest="output", const="placement",
                         help="print Common edge and variance coefficients in ascending powers of the placement charge ratio")
    checker_workers = min(8, max(1, int(os.environ.get("DEX_CHECK_WORKERS", "4"))))
    parser.add_argument("--workers", type=int, default=checker_workers, choices=range(1, 9),
                        help="independent evaluation processes, one to eight")
    args = parser.parse_args()
    names = tuple(fw.profile_markets()) if args.output == "profile" else ("Common",)
    tasks = [(mode, name, args.output) for mode in fw.MODE_NAMES for name in names]
    workers = min(len(tasks), args.workers)
    if workers == 1:
        rows = [evaluate_table_cell(task) for task in tasks]
    else:
        # Each independent path/phase calculation owns one BLAS worker.
        for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS",
                         "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS"):
            os.environ[variable] = "1"
        with multiprocessing.get_context("spawn").Pool(workers) as pool:
            rows = pool.map(evaluate_table_cell, tasks, chunksize=1)
    if args.output != "profile":
        print(json.dumps({mode: result for mode, _, result in rows}, allow_nan=False))
    else:
        evaluations = {mode: {} for mode in fw.MODE_NAMES}
        for mode, name, cells in rows:
            evaluations[mode][name] = cells
        print(fw.render_profiles(profile_definitions(), evaluations, {}))


if __name__ == "__main__":
    main()
