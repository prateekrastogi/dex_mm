"""E05. Reopen the outward quote only after confirmed inventory clears the release level."""

from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache, partial
from pathlib import Path
import math
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


@dataclass(frozen=True)
class ReleaseTerms:
    """Integer high boundary, fixed ticket lots and index half-band in half-spreads."""
    cap_lots: int = 2
    base_lots: int = 1
    band_ratio: float = .5

    def __post_init__(self):
        if type(self.cap_lots) is not int or self.cap_lots < 2:
            raise ValueError("the high boundary must allow two lots of recovery")
        if type(self.base_lots) is not int or self.base_lots < 1:
            raise ValueError("the firm clip must be a positive whole number of lots")
        if not math.isfinite(self.band_ratio) or self.band_ratio <= 0:
            raise ValueError("the price band must have finite positive width")


DEFAULT_TERMS = ReleaseTerms()


def blocked_side(i, cap, last_side):
    """Side latched off at the cap, released two lots inside it."""
    if abs(i) == cap:
        return 1 if i > 0 else -1
    if abs(i) <= cap - 2:
        return 0
    if abs(i) != cap - 1 or last_side not in (-1, 1):
        raise ValueError("intermediate inventory requires a confirmed fill direction")
    return -last_side if i * last_side < 0 else 0


def release_orders(state, env, mode, terms=DEFAULT_TERMS):
    def quantities(i, cap, view):
        if cap < 2:
            return 0, 0
        last_side = 0
        if abs(i) == cap - 1:
            if not isinstance(view, fw.PathObservation):
                return 0, 0
            last = fw.delivered_fill(view.last_fill, view.time, env)
            if (last is None or last.fill_lots + last.remaining > terms.base_lots
                    or abs(i - last.side * last.fill_lots) > cap
                    or abs(i + last.side * last.remaining) > cap):
                return 0, 0
            last_side = last.side
        blocked = blocked_side(i, cap, last_side)
        n = terms.base_lots
        return tuple(n if side != blocked and n <= cap - side*i else 0 for side in (1, -1))

    return fw.fixed_band_orders(state, env, mode, terms.cap_lots, terms.band_ratio,
                                quantities, use_oracle=True)


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """Observe and fund P1 only. Reservations use the delivered spot index."""
    if isinstance(state, fw.PortfolioObservation):
        book = state.decision_book("P1")
        if book is None or book.image is None or book.image.account is None:
            return ()
        return tuple(fw.RoutedIntent("P1", order) for order in release_orders(book, env, mode, terms))
    return release_orders(state, env, mode, terms)


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=DEFAULT_TERMS.cap_lots,
                              inventory_flag=blocked_side, sample_interval=sample_interval)


def intervention_panel(env, mode, actual_policy):
    cap = min(DEFAULT_TERMS.cap_lots, env.grid.lot_count(env.size_benchmark))
    cutoff = fw.taker_fee_ceiling(env, DEFAULT_TERMS.band_ratio, basis_allowance=env.half_spread)
    return fw.PerpetualInterventions(
        env, mode, actual_policy, lambda n: partial(policy, terms=replace(DEFAULT_TERMS, base_lots=n)),
        base_lots=DEFAULT_TERMS.base_lots, ceiling=cap + 1, seed=34050000,
        fee_cutoff=cutoff, inactive_at_ceiling=True)


@lru_cache(maxsize=24)
def cached_supplement(env, mode, actual_policy):
    cells = intervention_panel(env, mode, actual_policy).run()
    return supplement_limits(cells, env, mode)


def supplement_limits(cells, env, mode):
    if mode == "taker" and env.name != "Common" and not env.batch_interval:
        terminal = release_taker_bound(replace(env, decision=600.))
        floor = release_gain_floor(env)
        if floor > 0:
            cells["Latency class"] = (f"min, no finite upper break on mesh · lower bound ≈{fw.number(floor)} "
                                      "currency per decision from baseline · "
                                      f"edge lower bound ≈{fw.number(terminal)} currency/s at 600 s")
    cells.update({"Time per event": "≤2 mode-order evaluations, ≤2 submitted tickets",
                  "Memory": "1 confirmed balance, 1 last-fill sign, ≤2 outstanding tickets",
                  "Offline cost": "3 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return cached_supplement(env, mode, actual_policy)


# Retain the actual per-share fee until the ticket has also been paid.
AGGRESSIVE_CAPTURE = 2 - Fraction(.07)


def visit_moments(mode, p, r, c):
    """Conditional fill mass, net mean per two-sided visit, second fill moment, ticket debit."""
    p, r, c = map(Fraction, (p, r, c))
    d = 0 if mode == "taker" else c
    if mode == "maker":
        hits = ((1-p, Fraction(15, 8)), (p*r, Fraction(23, 8)))
    elif mode == "taker":
        hits = ((p, AGGRESSIVE_CAPTURE-c),)
    else:
        hits = ((1-p, Fraction(15, 8)), (p, AGGRESSIVE_CAPTURE))
    f = sum(w for w,_ in hits)
    a = sum(w*z for w,z in hits)
    b = sum(w*z*z for w,z in hits)
    return f, a-2*d, b, d


def release_frontier_claim():
    """Check fee-inclusive Sharpe and occupation against full FIFO visits."""
    def formula(point):
        mode, p, r, j, c = (point[k] for k in ("mode","dislocation","followup","jump","cost"))
        f, a, b, d = map(float, visit_moments(mode, p, r, c))
        mean = .75*a
        variance = .75*b - 9*(a+2*d)**2/16 - d*d/4 + 5*a*a/(32*f) + 1.5*j*j
        roots = np.roots((4., 0., -1., 1.))
        radius = max(1-f/2, max(abs(1-f+f*roots)))
        return (mean, variance, mean/math.sqrt(variance), math.sqrt(1.5), -1/math.log(radius))[point["metric"]]

    @lru_cache(None)
    def measured(mode, dislocation, followup, jump, cost):
        # Reprice exactly countable FIFO tickets. Under operating credit their
        # price cannot change an order. Subtracting two rounded running bills
        # at the test tariff would lose the sign near a break-even price.
        base = .125
        k = fw.inventory_release_service(policy, mode, dislocation, followup, jump, base)
        messages = k.labels.index("messages")
        paid = k.reward.astype(object)
        for row in paid:
            count = -row[messages] / base
            if count not in (0, 1, 2):
                raise ArithmeticError("unexpected FIFO ticket count")
            row[messages] = -int(count) * Fraction(cost)
        kernel = fw.AdditiveKernel(k.n, k.source, k.destination, tuple(map(Fraction, k.weight)),
                                   paid, k.move, labels=k.labels, block_seconds=k.block_seconds,
                                   inventory=k.inventory, endpoint_only=True)
        mean, variance = kernel.cumulants(2)
        inventory = kernel.inventory_stats()
        return mean, variance, mean/math.sqrt(variance), inventory["rms"], inventory["relaxation_seconds"]

    def reference(point):
        metric = point.pop("metric")
        return measured(**point)[metric]

    points = [dict(mode=m, dislocation=p, followup=r, jump=j, cost=c, metric=k)
              for p,r,j,c in ((.5,.9,2,.125), (.99,.1,2,.125), (.5,.25,2,.125),
                              (.9,0.,1,.25), (.8,1.,3,.0625))
              for m in fw.MODE_NAMES for k in range(5)]
    for p, r in ((.125, 0.), (.5, .5), (.875, 1.)):
        for m in fw.MODE_NAMES:
            gross = visit_moments(m, p, r, 0)[1]
            cut = float(gross / (Fraction(p) if m == "taker" else 2))
            for c in (math.nextafter(cut, 0.), cut, math.nextafter(cut, math.inf)):
                points.append(dict(mode=m, dislocation=p, followup=r, jump=2, cost=c, metric=0))
    return {"inventory-release-frontier": dict(formula=formula, reference=reference, points=points)}


def release_capacity_claim():
    """Signed change in rate on switching from a firm one-lot clip to two."""
    def formula(point):
        mode, p, r, c = (point[k] for k in ("mode", "dislocation", "followup", "cost"))
        p, c = Fraction(p), Fraction(c)
        _, a, _, _ = visit_moments(mode, p, r, c)
        if mode == "maker":
            return -a/12
        if mode == "taker":
            return p*(7*AGGRESSIVE_CAPTURE+c)/12
        return (8*p*(1+p)*AGGRESSIVE_CAPTURE-(1+4*p)*a)/(4*(3+4*p))

    def reference(point):
        def edge(clip):
            candidate = partial(policy, terms=ReleaseTerms(base_lots=clip))
            kernel = fw.inventory_release_service(candidate, clip_lots=clip, **point)
            return sum(kernel.mean_channels().values())
        return edge(2)-edge(1)

    points = [dict(mode=mode, dislocation=p, followup=r, cost=c)
              for p,r,c in ((.03,.9,.125), (.5,.25,.125), (.99,.1,.125), (.9,0.,.25))
              for mode in fw.MODE_NAMES]
    return {"release-capacity": dict(formula=formula, reference=reference, points=points)}


def release_shock_claim():
    """Check the large-shock coefficients from separate physical kernels."""
    def formula(point):
        f, a, _, d = visit_moments(point["mode"], point["dislocation"], point["followup"], .125)
        mu = .75*a
        return (-3*(5*a+4*f*d)/(8*f), 9*(13-14*f)/(8*f), mu**2/3, 4*mu/3)[point["metric"]]

    @lru_cache(None)
    def measured(mode, dislocation, followup):
        def service(j):
            return fw.inventory_release_service(policy, mode, dislocation, followup, jump=j)
        k1, k2, k3 = (service(j).cumulants(4) for j in (1, 2, 3))
        # First and second divided differences in the squared move.
        cubic = (k2[2]-k1[2])/3
        quartic = ((k3[3]-k2[3])/5-(k2[3]-k1[3])/3)/8

        def exponents(j):
            result = service(j).exponents()
            return j*j*np.array([result["loss_rate"], result["drawdown_rate"]])

        # Eliminate the leading inverse-square error in the scaled exponents.
        return (cubic, quartic, *((4*exponents(256)-exponents(128))/3))

    def reference(point):
        metric = point.pop("metric")
        return measured(**point)[metric]

    points = [dict(mode=mode, dislocation=p, followup=r, metric=i)
              for p, r in ((.5,.9), (.99,.1), (.5,.25)) for mode in fw.MODE_NAMES for i in range(4)]
    return {"release-shock": dict(formula=formula, reference=reference, points=points)}


def release_risk_claim():
    def formula(point):
        a, b, gamma = point["first"], point["second"], point["gamma"]
        t = math.exp(-gamma)
        def C(x):
            return math.cosh(gamma*x)
        h, k = point["high"], point["low"]
        r, s, u = a*t**3*C(h), b*t**4, (1-a-b)*t**4*C(2*k)
        d = math.expm1(gamma/1.875)
        gaps = (0., a*t**4*C(2*h)-r, u*d, (r+s)*d, b*(t**3*C(k)-t**4))
        return r+s+u+gaps[point["case"]]

    measured = lru_cache(None)(fw.inventory_release_risk)

    def reference(point):
        case = point.pop("case")
        return measured(policy, **point)[case]

    points = [dict(gamma=l, high=h, low=k, first=a, second=b, mode=mode, case=case)
              for h,k,a,b,l in ((1.5,.125,.25,.375,.5), (1.75,.25,1/3,1/3,.5),
                                (2.,.5,.5,.375,.5), (1.75,.25,.25,.1,.5),
                                (2.,.60,.05,.12,.60)) for mode in ("maker","mixed")
              for case in range(5)]
    return {"inventory-release-risk": dict(formula=formula, reference=reference, points=points)}


class ReleaseProfile(fw.InventoryProfile):
    """A fresh account and 7 signed inventory states split by basis and dislocation."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, DEFAULT_TERMS.cap_lots)

    @staticmethod
    def histories(env, mode, policy, seeds, interval, physical_batch):
        horizon = 2*env.funding_period
        if physical_batch is not None:
            return physical_batch(inventory_trace, env, mode, policy, horizon, seeds,
                                  sample_interval=interval)
        return [inventory_trace(env, mode, policy, horizon, s, sample_interval=interval) for s in seeds]

    def load_histories(self, env, mode, policy, physical_batch=None):
        records = self.histories(env, mode, policy, range(805001, 805025), env.decision, physical_batch)
        if self.extended_fit():
            # Use the same two-hour paths on both clocks. The original
            # 24 histories retain each decision for the short regression.
            records.extend(self.histories(env, mode, policy, range(10055000, 10055128),
                                          12*env.decision, physical_batch))
        return records

    def extended_fit(self):
        return self.env.name == "Common" and self.mode == "mixed"

    def fitted(self, env, mode, policy, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, policy, step, s, sample_interval=step)
                   for s in range(9250000, 9250512)]
        return self.project(records, opening, policy, split=("inventory_flag", "basis", "dislocation"),
                            regression_seed=9550000, refine_loss=mode == "maker" and
                            env.name in ("Jump-prone", "Slow block"))

    def fit_pair(self, env, mode, policy, *, physical_batch=None):
        records = self.load_histories(env, mode, policy, physical_batch)
        coarse, uncertainty = fw.measured_cycles(env, records, self.capital)
        self.bounds.update(uncertainty)
        return coarse, self.fitted(env, mode, policy, records)

    def experiment(self):
        env = self.env
        # A one-book variance scale selects the test arguments only. The paths
        # keep the actual book count, price, batch and settlement clocks.
        incidence = sum(p*env.informed_chance(k) for k, p in env.size_law)
        flow = 2*env.hit_intercept*math.exp(env.kappa*env.half_spread)*incidence
        v = env.sigma**2 + env.news_rate*env.news_move**2 + flow*env.informed_move**2
        unit = env.grid.lot * max(env.half_spread, math.sqrt(v*env.decision))

        def trial(horizon, seed, paths):
            scale = unit*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="empty flat P1 account, both sides open, no reports",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")
        hourly_seed = 9650000 if self.extended_fit() else 9450000
        return self.projection_experiment(trial(env.funding_period, hourly_seed, 24),
                                          trial(12*env.decision, 9350000, 128),
                                          trial(env.funding_period, 835001, 24))


def release_taker_components(env):
    """Lower trading gain per decision and upper funding debit per second in §8."""
    mesh, dt = env.snapshot_interval, env.decision
    h = env.observation_delay + env.effect_delay
    w, lot = env.half_spread, env.grid.lot
    if DEFAULT_TERMS != ReleaseTerms(2, 1, .5) or env.grid.lot_count(env.size_benchmark) < 2:
        raise ValueError("requires the two-lot release policy with a one-lot ticket")
    margin = fw.isolated_index_margin(env)
    probability = (-math.expm1(-env.reversion*(dt-h))/2)**2
    spread = env.funding_rate(w)-env.funding_rate(-w)
    return lot*w*probability*margin, lot*env.capital_mark*spread/env.funding_period


def release_taker_bound(env):
    """Lower rate in settlement currency per second at this decision interval."""
    gain, debit = release_taker_components(env)
    return gain/env.decision - debit


def release_gain_floor(env):
    """Lower gain per decision for all mesh spacings at least this long."""
    gain, debit = release_taker_components(env)
    mesh = env.snapshot_interval
    if Decimal(str(env.funding_period)) % Decimal(str(mesh)):
        raise ValueError("the settlement calendar must use whole mesh steps")
    return gain - debit*mesh/(-math.expm1(-env.reversion*mesh))


def release_taker_claim():
    def market(point):
        e = fw.market_preset(point["preset"])
        return replace(e, decision=point["interval"])

    def reference(point):
        e = market(point)
        step, w, lot = e.snapshot_interval, e.half_spread, e.grid.lot
        # Sum each sign's Poisson count on one mesh interval. Compose the
        # transition matrix separately to the source and then to effect.
        rate = e.reference_laws()["basis_flip"]*step
        counts = [math.exp(-rate)*rate**i/math.factorial(i) for i in range(24)]
        even, odd = math.fsum(counts[::2]), math.fsum(counts[1::2])
        transition = np.array([[even, odd], [odd, even]])
        chance = np.linalg.matrix_power(transition, round(e.decision/step)-2)[0, 1]**2
        stay = (transition @ transition)[0]
        v = e.sigma**2 + e.news_rate*e.news_move**2
        for size, mass in e.size_law:
            hazard = e.hit_intercept*math.exp(e.kappa*w)*mass*e.informed_chance(size)
            v += 2*hazard*e.informed_move**2
        v *= 2*step
        downside = v/(2*(math.hypot(w/2, math.sqrt(v))+w/2))
        capture = (abs(e.dislocation)-e.grid.tick/2-e.taker_fee)/2
        payment = math.fsum(p*q*(capture if i == j == 0 else -downside)
                            for i,p in enumerate(stay) for j,q in enumerate(stay))
        funding = (e.funding_cash(2*lot,w)+e.funding_cash(-2*lot,-w))/2
        gain = chance*(lot*payment-e.new_cost)
        if point["uniform"]:
            return gain + funding*(step/e.funding_period)/(2*odd)
        return gain/e.decision + funding/e.funding_period

    return {"release-taker-bound": dict(
        formula=lambda point: (release_gain_floor if point["uniform"] else release_taker_bound)(market(point)),
        reference=reference,
        points=[dict(preset=name, interval=dt, uniform=uniform) for name,e in fw.profile_markets().items()
                if name != "Common" and not e.batch_interval for dt in (e.decision, 16., 600.)
                for uniform in (False, True)])}


def release_observation(env, i, side, direction=1):
    """A reconciled snapshot for testing the price, size and release decisions."""
    now = 20*env.decision
    source = now-env.observation_delay
    spot = env.capital_mark
    mark = spot+env.half_spread
    touch = env.outside_book(mark, direction*env.dislocation, 1)
    account = fw.PrivateAccountImage(source, 10*spot, False, False, 0, 0., 0.,
                                     env.trading_fee("maker"), env.trading_fee("taker"),
                                     None, env.max_messages, now+env.message_window)
    image = fw.MarketImage(source, touch, None, None, spot, mark, ((touch.bid, touch.bid_lots),),
                           ((touch.ask, touch.ask_lots),), (), account=account)
    notice = (fw.OrderNotice(source-env.decision, 1, "maker_fill", side,
                             touch.bid if side == 1 else touch.ask, 1, 0) if side else None)
    return fw.PathObservation(now, image, i*env.grid.lot, (), (), (), (), last_fill=notice)


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    for name in ("Common", "Slow block", "Rebate venue"):
        env = fw.market_preset(name)
        tests = [release_observation(env, i, s, d)
                 for i, s in ((0,0), (1,1), (1,-1), (2,1), (-1,-1), (-1,1), (-2,-1))
                 for d in (-1, 0, 1)]
        view = release_observation(env, 1, 1)
        image = view.image
        acct = image.account
        due = env.effect_at(view.time)+env.decision
        cheap = fw.Fee(env.maker_fee-env.half_spread/8)
        for account in (acct._replace(stopped=True), acct._replace(message_slots=0),
                        acct._replace(message_slots=1),
                        acct._replace(tier_eligible=True, maker_fee=cheap, fee_until=due),
                        acct._replace(tier_eligible=True, maker_fee=cheap, fee_until=due+env.decision)):
            tests.append(view._replace(image=image._replace(account=account)))
        tests.extend((view._replace(last_fill=None),
                      view._replace(last_fill=view.last_fill._replace(source=view.time)),
                      view._replace(orders=(fw.KnownOrder(2, view.time-env.decision, None, 1, "pending"),)),
                      view._replace(image=image._replace(own_displayed=((2, 1, image.touch.bid, 1),))),
                      view._replace(image=image._replace(oracle=None)), None))
        for mode in cases:
            cases[mode].extend((fw.PortfolioObservation(view.time, {"P1":x}, (), (), None), env)
                               for x in tests)
            def observe(state, market, role):
                cases[role].append((state, market))
                return policy(state, market, role)
            fw.perpetual_path_call(env, mode, observe, 24*env.decision, 5152000)
    return cases


def release_order_claims():
    # Advance a two-threshold automaton one unit at a time, then compare
    # against the policy's reconstruction from the most recent receipt alone.
    def step(point):
        i, blocked, h = point["prior"], point["blocked"], point["cap"]
        for _ in range(point["lots"]):
            i += point["side"]
            if abs(i) == h:
                blocked = 1 if i > 0 else -1
            elif abs(i) <= h-2:
                blocked = 0
        return blocked

    def decoded(point):
        i = point["prior"] + point["side"]*point["lots"]
        return blocked_side(i, point["cap"], point["side"])

    def expected(point):
        q, h, n = point["i"], point["cap"], point["clip"]
        side = point["side"]
        return n if side != point["block"] and abs(q+side*n) <= h else 0

    def observed(point):
        h, n = point["cap"], point["clip"]
        env = fw.market_preset("Common")
        env = replace(env, size_benchmark=env.grid.units(h))
        view = release_observation(env, point["i"], point["last"])
        orders = policy(view, env, "maker", terms=ReleaseTerms(h,n))
        return sum(env.grid.lot_count(o.size) for o in orders if o.side == point["side"])

    transitions, clips = [], []
    for h in range(2, 10):
        for q in range(-h, h+1):
            sign = 1 if q > 0 else -1
            possible = (sign,) if abs(q)==h else (0,sign) if abs(q)==h-1 else (0,)
            for blocked in possible:
                for side in (-1,1):
                    for n in range(1,h-side*q+1):
                        transitions.append(dict(prior=q, blocked=blocked, cap=h, side=side, lots=n))
                last = -sign if abs(q)==h-1 and blocked else sign if q else 0
                for n in range(1,h+2):
                    for side in (-1, 1):
                        clips.append(dict(i=q, last=last, block=blocked, cap=h, clip=n, side=side))
    return {"release-receipt":dict(formula=decoded, reference=step, points=transitions),
            "release-clip":dict(formula=expected, reference=observed, points=clips)}


def profile_definitions():
    """Signed orders in the executable visit law, values on the eight physical markets."""
    result = {}
    for mode in fw.MODE_NAMES:
        terms = {
            "maker": "F=1−p+pr, a=1.875(1−p)+2.875pr−2c.",
            "taker": "F=p, a=p(1.93−c).",
            "mixed": "F=1, a=1.875(1−p)+1.93p−2c."
        }[mode]
        capacity = {
            "maker": "In §8, the second lot changes rate by −a/12, losing 1/9 of positive edge.",
            "taker": "In §8, its increment p(7×1.93+c)/12 is +Θ(p) at fixed c.",
            "mixed": "In §8, the increment has the sign and order Θ(|8p(1+p)×1.93−(1+4p)a|) of the numerator."
        }[mode]
        rows = {
            "Edge rate": ("μ=Λ′(0) from paid channels. Per one-second visit μ=3a/4. "+terms,
                          "Sign a. Near the ticket-cost break c*, edge is Θ(|c−c*|) with F fixed, positive below the break.",
                          "numeric"),
            "Sources of edge": ("A signed fill x at P earns x(m−P)+x(S−m) before fees. Add −|x|f, "
                                "xΔS on a simultaneous move, q₋ΔS on old shares, funding, rewards and ticket charges.",
                                "In §6, fills run at 3F/4 per second. Gross concession +Θ(F), fee −Θ(F f) at positive fee f, "
                                "old and new mark means zero. "+
                                ("Ticket cost −3pc/4, no rewards." if mode=="taker" else
                                 "Ticket cost −3c/2. A rebate reverses the fee sign.")+
                                " A held lot pays signed funding of order Θ(z₀ P₀ |F(b)|) per cutoff. "
                                "Common maker rewards scale with score share. Transfers and liquidation are absent.","numeric"),
            "Variance rate": ("c₂=Λ″(0) with serial dependence. Visit variance V=3m₂/4−9m₁²/16−d²/4+5a²/(32F)+3J²/2.",
                              "+Θ(J²) as J grows at fixed F>0. Exposure after the match supplies the coefficient 3/2.","numeric"),
            "Sharpe rate": ("μ/√c₂, or 3a/(4√V) per square-root second on the visit clock.",
                            "Sign a, Θ(|a|/J) for large J."+(" At fixed J and c<1.93, +Θ(p) as p↓0." if mode=="taker" else ""),"numeric"),
            "Signed skew time": ("T₃=sgn(c₃)c₃²/c₂³, c₃=Λ‴(0). Large-J coefficient of J² in c₃ is −3(5a+4Fd)/(8F).",
                                 "For a>0, −Θ(J⁻²) seconds. In fact J²T₃ tends to −(5a+4Fd)²/(24F²).","numeric"),
            "Kurtosis time": ("T₄=c₄/c₂² with c₄=Λ⁽⁴⁾(0). Its large-J limit is (13−14F)/(2F) seconds.",
                              "At fixed F≠13/14, sign(13−14F) Θ(|13−14F|/F). At equality the J⁴ term of c₄ vanishes.","numeric"),
            "Terminal loss exponent": ("ι=−min_{θ≤0}Λ(θ) for accessible losses and an interior minimum.",
                                        "Positive μ gives +Θ(μ²/J²) at large J, with coefficient 1/3. Typical loss at negative drift gives zero.","numeric"),
            "Drawdown exponent": ("Positive root Λ(−R*)=0 for fixed-buffer breach and regular stationary current drawdown. "
                                  "The fitted law monitors step endpoints.",
                                  "For positive μ, +Θ(μ/J²) with coefficient 4/3 at large J. Negative operating drift gives zero.","numeric"),
            "Tail class": ("At fixed T, both physical tails have all finite exponential moments and unbounded support. "
                           "The finite FIFO visit experiment has bounded increments.",
                           "For either sign, −log Pr(±Y_T>xwz₀)=+Θ_T(x log x) as x→∞ under the active preset laws.","exact"),
            "Inventory": ("π_q from residence seconds in the second hour, RMS=√Σ q²π_q, |q|≤Hz₀. "
                          "Relaxation −H_F/log|r₂| on the fitted funding cycle.",
                          "In the visit law RMS=√(3/2) z₀, hence +Θ(z₀). Relaxation +Θ(1/F) seconds as F↓0. "
                          "A taker at p=0 stays flat from inception.","numeric"),
            "Capital": ("C=m_init P₀ H z₀ of initial margin, on the operating-credit law.",
                        "+Θ(m_init P₀ H z₀). The credit facility bears additional variation risk.","exact"),
            "Capacity": ("Rerun at n=0,1,2,3. Show increments μₙ−μₙ₋₁ and base L/R elasticities 1 and (μ₂−μ₁)/μ₁ if μ₁≠0.",
                         capacity+" Opening capacity is H lots. At H+1 the rate falls to zero if previously positive. It stays zero beyond H.","numeric"),
            "Latency class": ("Supremum of positive-edge decision intervals with feed, transit and venue clocks held fixed. "
                              "Grid positives are lower bounds.",
                              "At a finite last crossing Δ*, the scale is +Θ(Δ*). "+
                              ("On the six isolated continuous books §8 gives positive edge of order Θ(1/Δ) along the mesh at fixed delays." if mode=="taker"
                               else "A longer order lifetime also changes stale exposure."),"numeric"),
            "Time per event": ("Reconcile a receipt or compare two sides and their tick and fee bounds.",
                               "+Θ(1) operations with bounded precision and a fixed number of orders.","exact"),
            "Memory": ("Signed lots, last fill direction and one pair of unresolved orders.",
                       "+Θ(1) words of policy state with fixed-size tickets.","exact"),
            "Offline cost": ("Load H, n and the band ratio. No optimization or parameter fit is required for trading.",
                             "+Θ(1) initialization. Simulation and profile fitting are separate verification work.","exact")
        }
        for metric, h in (("Decision-horizon convexity","Δ"), ("Relaxation-horizon convexity","τ_rel")):
            rows[metric] = ("At h="+h+", regress the actual paired y=ΔW on 1,x=ΔS,x². "
                            "β=Cov(y,r₁)/Var(r₁), Γ=2Cov(y,r₂)/Var(r₂), residualizing each power on the other columns.",
                            "Signs follow residual correlations ρᵢ. At fixed nondegenerate standardized price shape, "
                            "|β|=Θ(|ρ₁| SD(y)/SD(x)), |Γ|=Θ(|ρ₂| SD(y)/Var(x)). A constant held position gives β=q and Γ=0.","numeric")
        for metric, days in (("One-day ROI",1), ("Thirty-day ROI",30)):
            rows[metric] = (f"At T={days}×86400 s, invert e₀ᵀ∏ Mⱼ(θ/C)1 from the fresh account. "
                            "Use finite log derivatives, strict loss, five lower quantiles and the signed bottom 5% mean.",
                            "For T≫τ_rel at positive visit edge, mean +Θ(aT/C), SD +Θ(√(VT)/C), "
                            "skew ~sgn(T₃)√(|T₃|/T), excess ~T₄/T for nonzero leading terms. "
                            "Relative to mean, Q01, Q05 and ES05 are −Θ(SD), Q95 and Q99 +Θ(SD), Q50 o(SD). "
                            "Loss exp(−ιT+o(T)) under regular downside, approaching one instead for negative drift.","numeric")
        interventions = {
            "Volatility": ("Brownian σ, jumps unchanged", "Direct expected predictable revaluation is zero. Its variance contribution is +Θ(σ² E q²)."),
            "Toxicity": ("informed move magnitude j, size and incidence fixed", "At fixed executions the direct new-share loss is −Θ(j times informed shares/s)."),
            "Flow": ("arrival intercept, fixed size and reach laws", "A marginal executed lot at positive concession g pays +Θ(g z₀) before selection costs."),
            "Fee": ("factor s, shifting both fees by (s−1)f_T", ("The grid misses the loss intervals before inactivity on Toxic flow and Rebate venue (§8). "
                     if mode == "taker" else "") +
                    "Inside an unchanged tick and eligibility region the signed slope is −f_T times paid shares/s."),
            "Interval": ("Δ only, expiry at effect plus Δ", "Dilation of all visit clocks gives μ∝1/Δ and elasticity −1. Changing Δ alone changes eligibility.")
        }
        for key, (axis, order) in interventions.items():
            rows[key+" sensitivity"] = ("Scale "+axis+". Measure x∂ₓμ/μ by paired differences at ±⅛ and ±¼, "
                                        "reporting supported sign brackets and one-sided changes at detected steps.",
                                        order+" Total responses can reverse through fills and occupancy. At a smooth simple zero x*≠0, "
                                        "elasticity ~x/(x−x*), with magnitude Θ(|x*|/|x−x*|).","numeric")
        result[mode] = rows
    return result


def verification_cases():
    evaluations = {mode: {
        name: dict(ReleaseProfile(env, mode, policy).experiment(), supplement=supplemental_cells)
        for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    claims = {**release_order_claims(), **release_capacity_claim(), **release_frontier_claim(), **release_shock_claim(),
              **release_taker_claim(), **release_risk_claim()}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims)


def prepare_jobs(jobs, pool):
    """Split the extended fit across workers in seed order, once per invocation."""
    def batch(trace, env, mode, policy, horizon, seeds, **options):
        sample = partial(trace, env, mode, policy, horizon, **options)
        return pool.map(sample, seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        env = fw.market_preset(name)
        case = ReleaseProfile(env, mode, policy)
        if task != "interventions" and case.extended_fit():
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, cached_supplement(env, mode, policy)
    case = ReleaseProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
