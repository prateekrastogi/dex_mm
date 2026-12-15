"""E10. Spend one tick for price priority against surviving same-side depth."""

from dataclasses import dataclass, replace
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache, partial
from numbers import Real
from pathlib import Path
import math
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


@dataclass(frozen=True)
class BackstopTerms:
    """Whole lots per ticket, lots removed from the old best and net index floor in w."""
    base_lots: int = 1
    removed_lots: int = 4
    floor_ratio: float = .25

    def __post_init__(self):
        if type(self.base_lots) is not int or self.base_lots < 1:
            raise ValueError("positive whole-lot ticket required")
        if type(self.removed_lots) is not int or self.removed_lots < 0:
            raise ValueError("withdrawal stress must be a nonnegative lot count")
        if (not isinstance(self.floor_ratio, Real) or isinstance(self.floor_ratio, bool)
                or not 0 < self.floor_ratio < math.inf):
            raise ValueError("positive finite concession required")


DEFAULT_TERMS = BackstopTerms()


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """Select the funded side(s) first, then apply the common fee and order rules."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    image = fw.new_cohort_image(view, env)
    if (image is None or not fw.current_mesh_image(image.source, view.time, env)
            or image.best_two_levels() is None
            or not isinstance(image.oracle, Real) or isinstance(image.oracle, bool)
            or not math.isfinite(image.oracle) or not isinstance(view.inventory, Real)
            or isinstance(view.inventory, bool) or not math.isfinite(view.inventory)):
        return ()
    account = image.account
    grid = env.grid
    lot = Fraction(str(grid.lot))
    position = Fraction(str(view.inventory))/lot
    if position not in (-1, 0, 1) or lot > Fraction(str(env.size_benchmark)):
        return ()
    try:
        single = grid.units(1)
    except (ValueError, OverflowError):
        return ()
    position = int(position)
    slots = min(env.max_messages, env.max_orders)
    if Fraction(str(view.time)) < Fraction(str(account.message_reset)):
        slots = min(slots, account.message_slots)
    if slots < 1:
        return ()
    expiry = float(Fraction(str(env.effect_at(view.time))) + Fraction(str(env.decision)))
    maker, taker = env.trading_fee("maker"), env.trading_fee("taker")
    if account.tier_eligible and Fraction(str(expiry)) < Fraction(str(account.fee_until)):
        maker = account.maker_fee
    if (maker.fraction or taker.fraction
            or Fraction(str(taker.per_share)) < max(0, Fraction(str(maker.per_share)))):
        return ()

    book = image.touch
    width = book.ask - book.bid
    if mode == "taker" and width > 2:
        return ()
    fair = Fraction(str(image.oracle))
    floor = Fraction(str(env.half_spread))*Fraction(str(terms.floor_ratio))
    choices = []
    for side, old, depth, contra in ((1, book.bid, book.bid_lots, book.ask),
                                     (-1, book.ask, book.ask_lots, book.bid)):
        lots = min(terms.base_lots, 1-side*position, depth-terms.removed_lots)
        if lots < 1:
            continue
        # A reversal must settle to the same lot after a full fill or two partials.
        try:
            size = single if lots == 1 else grid.units(2)
        except (ValueError, OverflowError):
            lots, size = 1, single
        # One vacant tick is the only passive improvement on a two-tick spread.
        # At width one a qualifying IOC reservation backs a maker off to the old touch.
        lead = old + side*int(width > 1)
        intercept, step = grid._all_in_grid(side, maker)
        reservation = intercept + lead*step
        surplus = side*(fair-reservation)
        if surplus < floor:
            continue
        immediate = False
        if width <= 2:
            intercept, step = grid._all_in_grid(side, taker)
            crossing = intercept + contra*step
            immediate = side*(fair-crossing) >= floor
            if immediate:
                reservation = crossing
        if not immediate and (width == 1 or mode == "taker"):
            continue
        limit = contra if immediate and mode != "maker" else lead
        if grid.admits(lots, limit):
            intent = fw.QuoteIntent(side, reservation, size, good_through=expiry)
            choices.append((surplus, depth, side, intent))
    if width <= 2 or slots == 1:
        choices = [max(choices)] if choices else []
    return tuple(fw.RoutedIntent("P1", order) if routed else order for *_, order in choices)


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=1,
                              sample_interval=sample_interval)


def intervention_panel(env, mode, actual_policy):
    ceiling = fw.taker_fee_ceiling(env, DEFAULT_TERMS.floor_ratio, basis_allowance=env.half_spread)
    return fw.PerpetualInterventions(
        env, mode, actual_policy, lambda n: partial(policy, terms=replace(DEFAULT_TERMS, base_lots=n)),
        base_lots=1, ceiling=2, seed=34100000, fee_cutoff=ceiling)


def inactive_taker(env, mode):
    # From flat the eligible outside touch is never tighter than the anchor pair.
    return mode == "taker" and round(2*env.half_spread/env.grid.tick) > 2


class BackstopProfile(fw.InventoryProfile):
    """Inventory, basis and dislocation on the physical settlement calendar."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, 1)
        self.inactive = inactive_taker(env, mode)
        extra = {"Toxic flow": 10104000, "Jump-prone": 10107000}.get(env.name)
        self.balance_spot = extra is not None and not self.inactive
        self.extra_seeds = range(extra, extra+72) if self.balance_spot else ()
        if env.name == "Slow block":
            # Complete clearings give a zero-mean spot gain on earlier lots.
            # Use the same two-hour samples and constraint in all three modes.
            self.balance_spot = True
            self.extra_seeds = range(10110000, 10111512)
        if self.inactive:
            self.options.update(
                tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                          basis="outside spread always exceeds two ticks, no first IOC"),
                convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))

    def load_histories(self, env, mode, policy, physical_batch=None):
        def histories(seeds, interval):
            horizon = 2*env.funding_period
            if physical_batch is not None:
                return physical_batch(inventory_trace, env, mode, policy, horizon, seeds,
                                      sample_interval=interval)
            return [inventory_trace(env, mode, policy, horizon, s, sample_interval=interval)
                    for s in seeds]

        records = histories(range(810001, 810025), env.decision)
        if self.extra_seeds:
            # The long and short fits share every path. Only the first 24 paths
            # are observed at every decision for the physical regression.
            records.extend(histories(self.extra_seeds, 12*env.decision))
        return records

    def fitted(self, env, mode, policy, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, policy, step, s, sample_interval=step)
                   for s in range(9300000, 9300512)]
        return self.from_samples(records, opening, policy)

    def from_samples(self, records, opening, policy):
        fine = self.project(records, opening, policy, split=("basis", "dislocation"),
                            regression_seed=9600000, refine_loss=True, calibrate=self.balance_spot)
        self.options["roi_options"][30]["max_fourier_bins"] = 131072
        return fine

    def fit_pair(self, env, mode, policy, *, physical_batch=None):
        records = self.load_histories(env, mode, policy, physical_batch)
        coarse, uncertainty = fw.measured_cycles(env, records, self.capital, calibrate=self.balance_spot)
        self.bounds.update(uncertainty)
        return coarse, self.fitted(env, mode, policy, records)

    def experiment(self):
        env = self.env
        incidence = sum(p*env.informed_chance(k) for k, p in env.size_law)
        flow = 2*env.hit_intercept*math.exp(env.kappa*env.half_spread)*incidence
        v = env.sigma**2 + env.news_rate*env.news_move**2 + flow*env.informed_move**2
        unit = env.grid.lot*max(env.half_spread, math.sqrt(v*env.decision))

        def trial(horizon, seed, paths):
            scale = unit*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="flat P1 before delivery, no outstanding tickets",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")

        if self.inactive:
            return dict(kind="finite", model=fw.InactivePerpetualAccount(env.decision), states=(0,),
                        initial=0, capital=self.capital, profile_options=self.options,
                        trial=trial(12*env.decision, 9700000, 128))
        if env.name == "Slow block":
            cycle, short, hour = ((11710000, 11711000, 11712000) if self.mode == "maker" else
                                  (11910000, 11911000, 11912000))
        elif self.balance_spot:
            cycle, short, hour = 11107000, 11108000, 11109000
        else:
            cycle, short, hour = 9500000, 9400000, 840001
        return self.projection_experiment(trial(env.funding_period, cycle, 24),
                                          trial(12*env.decision, short, 128),
                                          trial(env.funding_period, hour, 24))


def service_limits(cells, env, mode):
    """Separate the fee experiment from the physical execution bounds in §8."""
    large = env.name == "Large-tick" and mode in ("mixed", "taker")
    rebate = env.name == "Rebate venue" and mode == "taker"
    if large or rebate:
        cells["Latency class"] = "min · no finite upper break at whole meshes with fixed delays (§8)"
        region = ("positive through 14.8145, negative on [14.9475,275/18), idle from 275/18"
                  if large else "positive through 4.9968, negative on [5.049,5.625), idle from 5.625")
        cells["Fee sensitivity"] = "paired test " + cells["Fee sensitivity"] + " · §8 " + region
    elif env.name == "Rebate venue" and mode == "mixed":
        cells["Fee sensitivity"] += " · follows maker from 5.625 (§8)"
    elif env.name == "Slow block":
        cells["Fee sensitivity"] += " · trading possible at any finite fee factor (§8)"
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    if inactive_taker(env, mode):
        cells = {label+" sensitivity": "zero edge throughout, zero slope, undefined elasticity"
                 for label in ("Volatility", "Toxicity", "Flow", "Fee", "Interval")}
        cells["Capacity"] = "zero marginal at every size, no attainable trade, undefined elasticity"
        cells["Latency class"] = "none · no first IOC at any decision interval"
    else:
        cells = intervention_panel(env, mode, actual_policy).run()
    cells.update({"Time per event": "≤2 depth tests, ≤4 price comparisons, ≤2 tickets",
                  "Memory": "1 position, ≤2 unreconciled orders, 2 visible best levels",
                  "Offline cost": "3 policy parameters, 0 fitted coefficients, 0 control solves"})
    return service_limits(cells, env, mode)


def prepare_jobs(jobs, pool):
    """Use the CLI pool for the longer two-hour training cohorts."""
    def batch(trace, env, mode, policy, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, policy, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        if task == "core":
            env = fw.market_preset(name)
            case = BackstopProfile(env, mode, policy)
            if case.extra_seeds:
                job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = BackstopProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


# The following identities are for the one-second FIFO verification market.
# Executions, simulated paths and the fitted preset profiles all belong to fw.
def visit_terms(mode, h, x, y, c):
    """Ordinary and displaced opportunities before the clip binds."""
    h, x, y, c = map(Fraction, (h, x, y, c))
    b = 0 if mode == "taker" else (1-x)*h
    d = x*y if mode == "maker" else x
    F, r = b+d, (1-x)*(1-h)
    if not F:
        raise ValueError("an active visit is required")
    g, G = Fraction(63,32), Fraction(95,32) if mode == "maker" else Fraction(31,16)
    a = b*(g-2*c) + d*G - x*c
    p, w = b*h*c, (b+x-d)*c
    return b, d, F, r, g, G, a, p, w


def visit_statistics(mode, h, x, y, c=1/256, J=1):
    """Mean, variance, opportunity probability and shock coefficients from §8."""
    h, x, c = map(Fraction, (h, x, c))
    b, d, F, r, g, G, a, p, w = visit_terms(mode, h, x, y, c)
    second = 2*(b*(g*g-(2+h)*c*(g-c)+3*(1-h)*c)
                + d*G*(G-2*c) + x*c*c + 9*r + J*J)/3
    variance = second + 2*a*p/(9*F) + a*a*(2-12*F)/(27*F)
    Q = (F*(18*r+6*b*(1-h)*c+p*(g+c/2)-c*w)
         + 2*a*a/3-w*w+a*p+3*w*p-2*p*p-b*d*(g-G)**2)
    return 2*a/3, variance, F, -(4*a+6*p)/(9*F), 8*Q/(9*F*F), 8/(9*F)-2


def ticket_breaks(clip, visits=None):
    """Select probes using the mean occupied fraction at the start of each visit."""
    for h,x,y,z,J in ((.5,.5,.75,0.,1), (.25,.25,.125,.25,2), (.75,.875,.5,.5,1)):
        for mode in fw.MODE_NAMES:
            b, d, F, _, g, G, *_ = visit_terms(mode, h, x, y, 0)
            s = Fraction(x)/2 if clip >= 2 and mode != "maker" else 0
            D = 3*F/2-s
            held = F/D
            if visits is not None:
                # This only locates test prices. Both methods below check the transient.
                last = (1-D)**visits if visits <= 512 else 0
                held *= 1-(1-last)/(visits*D)
            cut = float((b*g+d*G+held*s*Fraction(31,16)/(1-held/2))/(2*b+Fraction(x)))
            for c in (math.nextafter(cut, 0.), cut, math.nextafter(cut, math.inf)):
                point = dict(mode=mode, h=h, x=x, y=y, c=c)
                if visits is None:
                    yield dict(point, J=J, vacancy=z, metric=0)
                else:
                    yield dict(point, clip=clip, visits=visits)


def frontier_claims():
    def formula(point):
        k = point.pop("metric")
        z = Fraction(point.pop("vacancy"))
        m, V, F = visit_statistics(**point)[:3]
        rate = (1-z)*m
        variance = (1-z)*(V+z*m*m)+2*z*point["J"]**2/3
        tau = -1/math.log1p(-(1-z)*F/2)
        return (rate, variance, math.sqrt(2/3), tau, rate/math.sqrt(variance))[k]

    @lru_cache(None)
    def measured(mode, h, x, y, c, J, vacancy):
        h, x, y, vacancy = map(Fraction, (h, x, y, vacancy))
        law = fw.backstop_service(policy, mode, h, x, y, cost=c, noise=J, vacancy=vacancy)
        m, V = law.cumulants(2)
        stats = law.inventory_stats()
        return m, V, stats["rms"], stats["relaxation_seconds"], m/math.sqrt(V)

    def reference(point):
        k = point.pop("metric")
        return measured(**point)[k]

    slice_costs = [1/256, .5, 1.25]
    for boundary in (.27773809708, .89110645594, 1.06845227572):
        slice_costs.extend((boundary-1.e-6, boundary, boundary+1.e-6))
    inputs = [(.5, .5, .75, c, 1, 0.) for c in slice_costs]
    inputs += [(.25, .15, .55, .001, 0, .3), (.75, .65, .35, .01, 2, .01),
               (.9, .75, .3, .2, 3, .85)]
    points = [dict(mode=m, h=h, x=x, y=y, c=c, J=j, vacancy=z, metric=i)
              for h,x,y,c,j,z in inputs for m in fw.MODE_NAMES for i in range(5)]
    points.extend(ticket_breaks(1))
    return {"backstop-frontier": dict(formula=formula, reference=reference, points=points)}


def capacity_claims():
    def formula(point):
        n, N = point.pop("clip"), point.pop("visits")
        s = Fraction(point["x"])/2 if n >= 2 and point["mode"] != "maker" else 0
        _, _, F, _, _, _, a, _, _ = visit_terms(**point)
        D = 3*F/2-s
        operating = a+F*(s*Fraction(31,16)-a/2)/D
        offset = (a-operating)/D
        base = N*operating+offset
        if N <= 512:
            return base-offset*(1-D)**N
        # Since |1-D| < 1, bound the entire omitted power before rounding.
        bound = abs(offset*(1-D)**512)
        if float(base-bound) != float(base+bound):
            raise ArithmeticError("finite visit correction unresolved")
        return float(base)

    @lru_cache(None)
    def measured(mode, h, x, y, c, clip):
        quote = partial(policy, terms=replace(DEFAULT_TERMS, base_lots=clip))
        return fw.backstop_service(quote, mode, Fraction(h), Fraction(x), Fraction(y),
                                   cost=c, vacancy=0)

    def reference(point):
        N = point.pop("visits")
        law = measured(**point)
        if N <= 512:
            return law.finite_mean(N, initial=1)
        # Keep all three signed states, including flat for a two-lot taker.
        transition, cash = law._paid_series(1)
        matrix = np.eye(4, dtype=object)
        matrix[:3,:3], matrix[:3,3] = transition, cash.sum(axis=1)
        with localcontext() as ctx:
            ctx.prec = 80
            for k, v in np.ndenumerate(matrix):
                matrix[k] = Decimal(v.numerator)/v.denominator
            return float(fw._repeat_product(matrix, N, np.matmul)[1,3])

    horizons = (1,2,63,86400,2592000)
    points = [dict(mode=m, h=h, x=x, y=y, c=c, clip=n, visits=N)
              for h,x,y,c in ((.5,.5,.75,1/256), (.75,.2,.15,.03), (.15,.85,.5,.25))
              for m in fw.MODE_NAMES for n in (1,2,3) for N in horizons]
    for n in (1,2,3):
        for N in horizons:
            points.extend(ticket_breaks(n, N))
    return {"backstop-capacity": dict(formula=formula, reference=reference, points=points)}


def reversal_claims():
    """Stationary clip-two moments, including the charge on a missed service."""
    def formula(point):
        k, J, z = (point.pop(key) for key in ("metric", "J", "vacancy"))
        z = Fraction(z)
        b, d, F, r, g, G, a, p, w = visit_terms(**point)
        h, c, U = Fraction(point["h"]), Fraction(point["c"]), Fraction(31,16)
        s = 0 if point["mode"] == "maker" else Fraction(point["x"])/2
        D = 3*F/2-s
        held = F/D
        mean = a+held*(s*U-a/2)
        flat_gain = (1-held)*(p-w)+held*((a+w)/2-s*(U-c))
        L = b*(g-c)**2+d*(G-c)**2
        flat_second = L+c*(w-p)-p*(2*g-3*c)
        held_second = L/2+9*r+3*b*(1-h)*c+c*w/2+s*U*(3*U-2*c)
        second = (1-held)*flat_second+held*(held_second+J*J)
        variance = second-mean**2+2*(a/2-s*U)*(flat_gain-(1-held)*mean)/D
        return ((1-z)*mean, (1-z)*(variance+z*mean**2)+z*held*J*J, held)[k]

    @lru_cache(None)
    def measured(mode, h, x, y, c, J, vacancy):
        h, x, y, vacancy = map(Fraction, (h, x, y, vacancy))
        quote = partial(policy, terms=replace(DEFAULT_TERMS, base_lots=2))
        law = fw.backstop_service(quote, mode, h, x, y, cost=c, noise=J, vacancy=vacancy)
        if mode == "taker":
            # A reversal keeps the account invested. Only stationary moments are tested.
            law = law._closed_subkernel([0, 2])
        return (*law.cumulants(2), law.inventory_stats()["rms"]**2)

    def reference(point):
        k = point.pop("metric")
        return measured(**point)[k]

    inputs = [(.5, .5, .75, c, j, 0.) for j in (0, 1) for c in (1/256, .5, 1.25)]
    for j, root in ((0, .02703022889), (0, .88273597007), (1, .90976591000)):
        inputs.extend((.5, .5, .75, root+dc, j, 0.) for dc in (-1e-7, 0., 1e-7))
    inputs.extend(((.25, .15, .55, .001, 0, .3), (.75, .65, .35, .01, 2, .01),
                   (.9, .75, .3, .2, 3, .85)))
    points = [dict(mode=m, h=h, x=x, y=y, c=c, J=j, vacancy=z, metric=k)
              for h,x,y,c,j,z in inputs for m in fw.MODE_NAMES for k in range(3)]
    points.extend(ticket_breaks(2))
    return {"backstop-reversal": dict(formula=formula, reference=reference, points=points)}


def shock_claims():
    def formula(point):
        k = point.pop("metric")
        m, _, _, cubic, quadratic, quartic = visit_statistics(**point)
        return (cubic, quadratic, quartic, .75*m*m, 3*m)[k]

    @lru_cache(None)
    def measured(mode, h, x, y, c):
        def service(J):
            return fw.backstop_service(policy, mode, h, x, y, noise=J, cost=c)
        k1, k2, k3 = (service(j).cumulants(4) for j in (1,2,3))
        cubic = (k2[2]-k1[2])/3
        first = (k2[3]-k1[3])/3
        quartic = ((k3[3]-k2[3])/5-first)/8

        def scaled(J):
            result = service(J).exponents()
            return J*J*np.array((result["loss_rate"], result["drawdown_rate"]))
        return cubic, first-5*quartic, quartic, *((4*scaled(256)-scaled(128))/3)

    def reference(point):
        k = point.pop("metric")
        return measured(**point)[k]

    points = [dict(mode=m, h=h, x=x, y=y, c=1/256, metric=i) for m in fw.MODE_NAMES
              for h,x,y in ((.5,.5,.75), (.75,.55,.3), (.25,.75,.95)) for i in range(5)]
    # At F=4/9 the quartic coefficient vanishes identically. Check the surviving power.
    points.extend(dict(mode="maker", h=.5, x=7/8, y=55/126, c=c, metric=1)
                  for c in (.25,1.,1.25))
    return {"backstop-shocks": dict(formula=formula, reference=reference, points=points)}


def preference_claims():
    """Repeated visits with earned priority or a visible cancellation, starting flat."""
    def formula(point):
        h, z, gamma = (point[k] for k in ("h", "vacancy", "gamma"))
        n, offset = point["visits"], point["offset"]
        if offset:
            return 1-z+z*math.exp(-gamma*(offset-1/32-1/256))
        b, t = math.exp(-gamma*63/32), math.exp(gamma/256)
        A = (1-h)**2+h*(1-h)*t
        B = h*t*b*(1-h+h*t)
        C = h*t*b/2
        D = ((1-h)*math.exp(-3*gamma)+(1-h+h*t)*(h+(1-h)*math.exp(3*gamma)))/2
        root = math.sqrt((A-D)**2+4*B*C)
        u, v = (z+(1-z)*(A+D+sign*root)/2 for sign in (1,-1))
        weight = (z+(1-z)*(A+B)-v)/(u-v)
        return weight*u**n + (1-weight)*v**n

    @lru_cache(None)
    def measured(h, vacancy, offset, mode):
        def canceled(view, env, role):
            if not view.book_events or view.inventory:
                return ()
            e = view.book_events[-1].side
            price = view.image.oracle - e*offset
            return (fw.QuoteIntent(e, price+e*env.maker_fee, 1., good_through=11/16),)
        quote = canceled if offset else policy
        return fw.backstop_service(quote, mode, h, 0., 0., noise=0, vacancy=vacancy)

    def reference(point):
        n, gamma = point.pop("visits"), point.pop("gamma")
        return measured(**point).finite(n, -gamma, initial=1)

    points = [dict(mode=m, h=h, vacancy=z, gamma=g, offset=k, visits=n)
              for h,g in ((.47,.19),(.5,.2),(.53,.21)) for z in (.01,.05,.07)
              for m in ("maker","mixed") for k in (0,2,3,4)
              for n in ((1,2,64,2000) if k == 0 else (1,))]
    return {"backstop-preference": dict(formula=formula, reference=reference, points=points)}


def test_book(i, width, depth, oracle, slots=2):
    env = replace(fw._inventory_service_market(maker=1/32, taker=1/16, message=1/256),
                  half_spread=3., size_benchmark=1., max_messages=2, max_orders=2)
    account = fw.PrivateAccountImage(0., 500., False, False, 0, 0., 0.,
                                     env.trading_fee("maker"), env.trading_fee("taker"),
                                     None, slots, 1.)
    ask = 97+width
    image = fw.MarketImage(0., fw.Touch(97,ask,depth,7), None, None, oracle, oracle,
                           ((97,depth),), ((ask,7),), (), account=account)
    return fw.PathObservation(.25, image, i, (), (), (), ()), env


def protection_claims():
    def feasible(point):
        # Exhaust both side choices and all admissible fill prefixes. The
        # selected objective concerns submitted service under the stress.
        i, width, depth, S, clip, mode = (point[k] for k in
                                         ("i","width","depth","oracle","clip","mode"))
        S = Fraction(str(S))
        ranked = []
        for side, old, size, opposite in ((1,97,depth,97+width),(-1,97+width,7,97)):
            passive = old+side if width > 1 else old
            residual = side*(S-passive)-Fraction(1,32)
            immediate = width <= 2 and side*(S-opposite)-Fraction(1,16) >= Fraction(3,4)
            if not immediate and (width == 1 or mode == "taker" or residual < Fraction(3,4)):
                continue
            for n in range(1, clip+1):
                if not all(abs(i+side*l) <= 1 and l <= size-4 for l in range(1,n+1)):
                    break
                code = 10+n if immediate and mode != "maker" else n
                ranked.append((residual, size, side, code))
        selected = max(ranked, default=None)
        if not selected or selected[2] != point["side"]:
            return 0
        return selected[3]

    def actual(point):
        view, env = test_book(point["i"], point["width"], point["depth"], point["oracle"], 1)
        mode = point["mode"]
        orders = policy(view, env, mode, terms=BackstopTerms(base_lots=point["clip"]))
        if not orders or orders[0].side != point["side"]:
            return 0
        intent, = orders
        order = fw.mode_order(mode, intent.side, intent.reservation, intent.size, view.image.touch,
                              env.grid, env.trading_fee("maker"), env.trading_fee("taker"))
        return 10*int(order.kind == "ioc")+order.lots

    points = [dict(i=i, width=w, depth=d, oracle=S, clip=n, side=e, mode=m)
              for w in (1,2,3,6) for d in (4,5,7) for i in (-1,0,1)
              for S in (96., 97+w/2, 97+w+.8125, 100.25) for n in (1,2)
              for e in (-1,1) for m in fw.MODE_NAMES]
    return {"backstop-protection": dict(formula=feasible, reference=actual, points=points)}


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    for mode, pairs in cases.items():
        for i in (-1,0,1):
            for width in (1,2,3,6):
                for depth in (4,5,7):
                    for oracle in (96., 97+width/2, 100., 105.):
                        pairs.append(test_book(i, width, depth, oracle))
        for slots in (0,1):
            pairs.append(test_book(0, 6, 7, 100., slots))

        def observe(state, env, role):
            cases[role].append((state, env))
            return policy(state, env, role)
        for name in fw.PRESET_ROWS:
            env = fw.market_preset(name)
            fw.perpetual_path_call(env, mode, observe, 24*env.decision, 5175000)
    return cases


def profile_definitions():
    """P1 measurements and signed orders for the occupied-price FIFO service."""
    definitions = {}
    for mode in fw.MODE_NAMES:
        fills = {"maker": "b=(1−x)h, d=xy, G=95/32", "mixed": "b=(1−x)h, d=x, G=31/16",
                 "taker": "b=0, d=x, G=31/16"}[mode]
        capacity = ("The one-lot customer leaves d₂=0." if mode == "maker" else
                    "In §6 d₂=x(3FU−a)/[3(3F−x)] is +Θ(x) at profitable service prices.")
        tails = ("Both active physical tails admit every finite exponential tilt. "
                 "The fixed-visit comparison is bounded.")
        if mode == "taker":
            tails += " No trade at outside widths above two ticks gives constant wealth."
        physical = ("Large-tick and Rebate venue" if mode == "taker" else
                    "Large-tick" if mode == "mixed" else "")
        rows = {
            "Edge rate": ("Λ′(0). In §6, μ=2a/3 with "+fills+".",
                          "At fixed turnover, +Θ((2b+x)(c*−c)) below the ticket break, "
                          "−Θ((2b+x)(c−c*)) above.", "numeric"),
            "Sources of edge": ("A signed fill z at P earns z(mid−P)+z(S−mid)−|z|f. Add zΔS at a joint mark, "
                                "q₋ΔS on earlier holdings, signed funding, rewards and ticket payments.",
                                "In §6 net concessions +Θ(bg+dG), ticket costs −Θ((2b+x)c). "
                                "Weak-side moves have zero mean on held lots. Fees −Θ(f times volume) for a "
                                "charge, positive for rebates. Signed funding Θ(z₀P₀|F(basis)|) per held lot at settlement. "
                                "Common rewards proportional to pool share. No transfers.", "numeric"),
            "Variance rate": ("Λ″(0). In §6 V=E[(Y−μ+Δu)²] with the holding correction u.",
                              "At fixed F>0, +Θ(J²) with leading coefficient 2/3 as the final move grows.", "numeric"),
            "Sharpe rate": ("Λ′(0)/√Λ″(0). In §6 μ/√V.",
                            "Sign μ, Θ(|μ|/J) for large J off zero. Undefined at constant wealth.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³. Coefficient of J² in c₃ is −(4a+6bhc)/(9F).",
                                 "At positive service edge, −Θ(J⁻²) as J grows.", "numeric"),
            "Kurtosis time": ("c₄/c₂². Coefficients of J⁴ and J² in c₄ are 8/(9F)−2 and 8Q/(9F²).",
                              "As J grows, limit 2/F−9/2, order Θ(1) off zero. At F=4/9 sign Q and "
                              "Θ(J⁻²) if Q≠0. When Q=0 too, sign c₄(0) and Θ(J⁻⁴) unless identically zero.", "numeric"),
            "Terminal loss exponent": ("−min_{θ≤0} Λ(θ) for regular strict loss.",
                                       "For μ>0, ι∼3μ²/(4J²), +Θ(J⁻²). Zero for typical loss, infinite if idle.", "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 for regular buffer breach and current drawdown on fitted endpoints.",
                                  "At positive edge R*∼3μ/J², +Θ(J⁻²). Zero for negative drift, infinite if idle.", "numeric"),
            "Tail class": (tails, "Under operating credit at either ROI date on active books, "
                           "−log Pr(±Y_T>zwz₀)=+Θ_T(z log z) as z grows.", "exact"),
            "Inventory": ("Physical second-hour residence, RMS=√E q², |q|≤z₀, cycle relaxation −H_F/log|r₂|.",
                          "§6 RMS √(2/3)z₀, +Θ(z₀). Relaxation +Θ(1/F) s as F falls to zero. "
                          "An idle account stays flat and has no decaying mode.", "numeric"),
            "Capital": ("C=m_init P₀z₀. Operating credit covers variation.",
                        "+Θ(m_init P₀z₀) committed in each mode.", "exact"),
            "Capacity": ("dₙ=μₙ−μₙ₋₁ with μ₀=0. Left and right lot elasticities 1 and d₂/μ₁ for μ₁≠0.",
                         "Right sign follows d₂/μ₁, Θ(|d₂/μ₁|) off zeros. Zero marginal above two lots. "+capacity, "numeric"),
            "Latency class": ("Supremum of Δ with positive edge at fixed physical clocks.",
                              (f"On {physical} at baseline fees and fixed delays, μ is +Θ(wz₀/Δ) on the mesh from baseline. "
                               if physical else "") +
                              "At a finite upper break Δ* the scale is +Θ(Δ*). A verified profitable point "
                              "sets a lower bound. None without an eligible order.", "numeric"),
            "Time per event": ("Handle a report or inspect both old touches and rank at most two choices.",
                               "+Θ(1) at fixed precision, independent of queue length.", "exact"),
            "Memory": ("One signed holding and the two ticket records in the account snapshot.",
                       "+Θ(1) words regardless of trading history.", "exact"),
            "Offline cost": ("Set the lot clip, withdrawal size and minimum concession.",
                             "+Θ(1) initialization. No control solver. Verification is separate.", "exact"),
        }
        for label, horizon in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                "For h="+horizon+" regress y=ΔW on 1,x=ΔS,x². With rⱼ the residual of power j on the other "
                "columns, β=Cov(y,r₁)/Var(r₁), Γ=2Cov(y,r₂)/Var(r₂).",
                "With regular standardized moments, signs follow residual correlations ρⱼ. "
                "|β|=Θ(|ρ₁| SD(y)/SD(x)), |Γ|=Θ(|ρ₂| SD(y)/Var(x)). Zero for constant wealth "
                "at identified horizons.", "numeric")
        for label, days in (("One-day",1), ("Thirty-day",30)):
            rows[label+" ROI"] = (
                f"For T={days}×86400 s invert e₀ᵀ∏Mⱼ(θ/C)1 from flat. Strict loss, lower quantiles, "
                "signed worst 5% with fractional atoms.",
                "At long T, regular nonzero drift, mean sign μ and Θ(|μ|T/C), SD +Θ(√(c₂T)/C), "
                "skew ∼sgn(T₃)√(|T₃|/T), excess ∼T₄/T off zeros. Relative to mean Q01,Q05,ES05 "
                "−Θ(SD), Q95,Q99 +Θ(SD), Q50 o(SD). Loss exp(−ιT+o(T)) at positive edge, "
                "approaches one at negative edge.", "numeric")
        for label, axis, effect in (
                ("Volatility", "diffusion σ", "Held diffusion variance rate +Θ(σ² E q²), mean zero."),
                ("Toxicity", "joint mark size at fixed incidence", "On informed fills the new-lot term is "
                 "−Θ(move times executed shares/s)."),
                ("Flow", "arrival intercept with reach fixed", "One extra lot earning positive concession g "
                 "adds +Θ(gz₀) before selection."),
                ("Fee", "both tariffs by (s−1)f_T", "At unchanged orders and fills, slope −f_T times volume/s."),
                ("Interval", "Δ with expiry one Δ after effect", "Continuous passive lifetime +Θ(Δ). "
                 "An unresolved ticket can suppress Θ(z₀) submitted shares.")):
            rows[label+" sensitivity"] = (
                "Vary "+axis+". Paired ±⅛ and ±¼ changes estimate x∂ₓμ/μ and bracket opposite signs.",
                effect+(f" On {physical}, just below inactivity, μ is −Θ(wz₀(s*−s)u_fT/(2u_g Δ))."
                        if physical and label == "Fee" else "")+
                " Changed eligibility and fills can reverse the total sign. Near a smooth simple zero x*≠0 "
                "elasticity ∼x/(x−x*) of order Θ(|x*|/|x−x*|).", "numeric")
        definitions[mode] = rows
    return definitions


def verification_cases():
    evaluations = {mode: {
        name: dict(BackstopProfile(env, mode, policy).experiment(), supplement=supplemental_cells)
        for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    claims = {**protection_claims(), **frontier_claims(), **capacity_claims(),
              **reversal_claims(), **shock_claims(), **preference_claims()}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims)


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
