"""E08. Keep one firm price and test the expected gain of the additional lot."""

from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache, partial
from pathlib import Path
import math
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


@dataclass(frozen=True)
class LotTerms:
    cap_lots: int = 2
    base_lots: int = 2
    band_ratio: float = .5

    def __post_init__(self):
        if any(type(n) is not int or n < 1 for n in (self.cap_lots, self.base_lots)):
            raise ValueError("position and ticket limits must be positive integers")
        if not 0 < self.band_ratio < math.inf:
            raise ValueError("expected a positive finite reservation width")


DEFAULT_TERMS = LotTerms()


def extra_mark(env, lots):
    """Adverse move per EXTRA lot, weighted by actual incremental executions."""
    if lots < 2:
        raise ValueError("a marginal block starts after the first lot")
    return env.adverse_move_per_fill(lots - 1, ahead_lots=1, exact=True)


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """A firm one-lot service with an optional same-price extension."""
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    if not isinstance(view, fw.PathObservation) or not isinstance(view.image, fw.MarketImage):
        return ()
    image = view.image
    depth = image.best_two_levels()
    if depth is None:
        return ()
    bids, asks = depth

    def quantities(i, cap, book):
        return min(terms.base_lots, cap-i), min(terms.base_lots, cap+i)

    def size_at_price(order, fee):
        if order.lots == 1:
            return 1
        e = order.side
        if order.kind == "ioc":
            # Every lot within the protected limit has positive index surplus.
            levels = asks if e == 1 else bids
            available = sum(n for k, n in levels if e*(order.limit-k) >= 0)
            return min(order.lots, available)
        loss = extra_mark(env, order.lots)
        if loss is None:
            return 1
        origin, step = env.grid._all_in_grid(e, fee)
        gain = e*(Fraction(str(image.oracle)) - origin - order.limit*step)
        return order.lots if gain > loss else 1

    orders = fw.fixed_band_orders(view, env, mode, terms.cap_lots, terms.band_ratio,
                                  quantities, use_oracle=True, size_at_price=size_at_price)
    if routed:
        return tuple(fw.RoutedIntent("P1", order) for order in orders)
    return orders


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=DEFAULT_TERMS.cap_lots,
                              sample_interval=sample_interval)


def intervention_panel(env, mode, actual_policy):
    cap = min(DEFAULT_TERMS.cap_lots, env.grid.lot_count(env.size_benchmark))
    cutoff = fw.taker_fee_ceiling(env, DEFAULT_TERMS.band_ratio, basis_allowance=env.half_spread)
    return fw.PerpetualInterventions(
        env, mode, actual_policy, lambda n: partial(policy, terms=replace(DEFAULT_TERMS, base_lots=n)),
        base_lots=DEFAULT_TERMS.base_lots, ceiling=2*cap, seed=34080000, fee_cutoff=cutoff)


def position_key(env, mode):
    """Pool the rare one-lot IOC endpoints with the cap of the same sign."""
    if mode != "taker":
        return float
    bound = min(DEFAULT_TERMS.cap_lots*env.grid.lot, env.size_benchmark)
    return lambda q: math.copysign(bound, q) if q else 0.


# Conditional moments for the one-second verification contract. Actual orders
# and all market dynamics, including the simultaneous mark, live in profile.py.
PASSIVE_CAPTURE = 2 - Fraction(.03)
AGGRESSIVE_CAPTURE = 2 - Fraction(.07)


def visit_moments(mode, h, x, y, J=2, c=.001, r=.1, n=2):
    h, x, y, c, r = map(Fraction, (h, x, y, c, r))
    u = int(mode != "taker")
    v = y if mode == "maker" else 1
    G = PASSIVE_CAPTURE+1 if mode == "maker" else AGGRESSIVE_CAPTURE
    F = (1-x)*u+x*v
    second = (1-r)*h/4 if n > 1 else 0
    b = ((1-x)*u*second+x*v*(n > 1)/2)/F
    D = 5+2*b-4*b*b
    mass = (1/D, 2*(1-b*b)/D, 2*(1+b-b*b)/D)
    Q = mass[1]+4*mass[2]
    rho = (1-b+math.hypot(1-b, 2))/4
    tau = -1/math.log1p(-F*(1-rho))
    A = (1-x)*u*(PASSIVE_CAPTURE-3*(1-r)/4)+x*v*G-c*(2 if u else x)
    extra = (1-x)*u*(PASSIVE_CAPTURE-Fraction(3, 4))*second+x*v*G*(n > 1)/2
    mean = (1-mass[2]/2)*A+(1+mass[0])*extra/2
    # Anchor both Poisson corrections at zero.
    w = (0, ((2*b-1)*A-2*extra)/(F*D), ((3*b-4)*A+(2*b-3)*extra)/(F*D))
    a = (0, 2*(5-6*b)/(F*D), 2*(15-11*b)/(F*D))
    V, A3, A4 = 0, 0, -2*(mass[1]+16*mass[2])
    # Opportunity mass, informed submass, available lots and concession.
    rows = (((1-x)*(1-second), (1-x)*(1-r-second)/4, u, PASSIVE_CAPTURE),
            ((1-x)*second, (1-x)*second/4, 2*u, PASSIVE_CAPTURE),
            (x*(1-v), 0, 0, G), (x*v/2, 0, 1, G), (x*v/2, 0, min(n, 2), G))
    for i, weight in enumerate(mass):
        for e in (-1, 1):
            for prob, informed, size, g in rows:
                lots = min(size, 2-e*i)
                j = i+e*lots
                tickets = 2-int(i == 2) if u else int(lots > 0)
                z = g*lots-c*tickets-mean+w[abs(j)]-w[i]
                mark = -3*e*j
                B = i*i-Q+a[abs(j)]-a[i]
                V += weight/2*(prob*z*z+informed*mark*(2*z+mark))
                A3 += 3*weight/2*B*(prob*z+informed*mark)
                A4 += 3*weight/2*prob*B*B
    return mean, V+Q*J*J, math.sqrt(Q), tau, A3, A4


@lru_cache(maxsize=8)
def service(mode, h, x, y, J=2, c=.001, r=.1, n=2):
    quote = partial(policy, terms=replace(DEFAULT_TERMS, base_lots=n))
    return fw.marginal_lot_service(quote, mode, h, x, y, noise=J, cost=c, forced=r)


def frontier_claims():
    def formula(point):
        k = point.pop("metric")
        return visit_moments(**point)[k]

    @lru_cache(None)
    def measure(**inputs):
        k = service(**inputs)
        # At the break-even tests all branch weights and single-visit
        # payments are binary fractions. Sum before rounding the gain.
        kernel = fw.AdditiveKernel(k.n, k.source, k.destination, tuple(map(Fraction, k.weight)),
                                   k.reward, k.move, labels=k.labels, block_seconds=k.block_seconds,
                                   inventory=k.inventory, endpoint_only=True)
        gain, variance = kernel.cumulants(2)
        stats = kernel.inventory_stats()
        return gain, variance, stats["rms"], stats["relaxation_seconds"]

    def reference(point):
        k = point.pop("metric")
        return measure(**point)[k]

    inputs = ((.5, .3, .9, 2, .001, .1), (.5, .3, .1, 2, .001, .1),
              (.5, .995, .1, 2, .03, .1), (.2, .6, .75, 0, .15, .25),
              (.85, .9, 1., 5, .07, .2), (.75, .2, 0., 1, 0., .05))
    tests = [dict(mode=m, h=h, x=x, y=y, J=J, c=c, r=r, n=n, metric=k)
             for h,x,y,J,c,r in inputs for m in fw.MODE_NAMES
             for n in (1, 2, 3, 4) for k in range(4)]
    for x, y in ((.125, 0.), (.5, .5), (.875, 1.)):
        for mode in fw.MODE_NAMES:
            for n in (1, 2):
                case = dict(mode=mode, h=.5, x=x, y=y, J=2, r=.25, n=n)
                gross = visit_moments(**case, c=0)[0]
                cut = float(gross / (gross - visit_moments(**case, c=1)[0]))
                for c in (math.nextafter(cut, 0.), cut, math.nextafter(cut, math.inf)):
                    tests.append(dict(case, c=c, metric=0))
    return {"lot-frontier": dict(formula=formula, reference=reference, points=tests)}


def shock_claims():
    def formula(point):
        k = point.pop("metric")
        mean, _, rms, _, cubic, quartic = visit_moments(**point)
        return (cubic, quartic, mean**2/(2*rms**2), 2*mean/rms**2)[k]

    @lru_cache(None)
    def measure(mode, h, x, y):
        k1, k2, k3 = (service(mode, h, x, y, J=j).cumulants(4) for j in (1, 2, 3))
        cubic = (k2[2]-k1[2])/3
        quartic = ((k3[3]-k2[3])/5-(k2[3]-k1[3])/3)/8

        def scaled(J):
            result = service(mode, h, x, y, J=J).exponents()
            return J*J*np.array((result["loss_rate"], result["drawdown_rate"]))
        return (cubic, quartic, *((4*scaled(256)-scaled(128))/3))

    def reference(point):
        k = point.pop("metric")
        return measure(**point)[k]

    tests = [dict(mode=m, h=h, x=x, y=y, metric=i) for m in fw.MODE_NAMES
             for h,x,y in ((.5,.3,.9), (.3,.7,.2), (.7,.8,.5)) for i in range(4)]
    return {"lot-shocks": dict(formula=formula, reference=reference, points=tests)}


def preference_claims():
    def formula(point):
        h, r, c, x, y, t = (point[k] for k in ("h", "r", "c", "x", "y", "gamma"))
        b, d = math.exp(-1.97*t), math.exp(1.03*t)
        one = .75*b+.25*d
        low = .75*one+.25*(.75*b*b+.25*d*d)
        high = .75*b+.25*d*d
        if not (low < one < high < 1 and math.exp(t)*low > one):
            raise ArithmeticError("outside the fixed-clip comparison region")
        bound = (1-r)*min(one, h*low+(1-h)*high)+r*b
        normal = (1-r)*(h*low+(1-h)*one)+r*b
        multiple = math.exp(2*t*c)
        G, v = (2.97, y) if point["mode"] == "maker" else (1.93, 1.)
        displaced = 1-v+v*(math.exp(-G*t)+math.exp(-2*G*t))/2
        gain = (1-x)*((1-r)*1.22*(1+.25*h)+r*1.97)+x*v*1.5*G-2*c
        risk = multiple*((1-x)*normal+x*displaced)
        if not risk < (1-x)*bound:
            raise ArithmeticError("insufficient sizing advantage")
        return (gain, risk, bound)[point["metric"]]

    @lru_cache(None)
    def measure(mode, h, r, c, x, y, gamma):
        paid = service(mode, h, x, y, 0, c, r)
        def fixed(k):
            def submit(view, market, role):
                return fw.fixed_band_orders(view, market, role, 2, .5,
                    lambda i, cap, book: (min(k, cap-i), min(k, cap+i)), use_oracle=True)
            kernel = fw.marginal_lot_service(submit, mode, h, 0., y,
                                              noise=0, cost=0., forced=r)
            return kernel.finite(1, -gamma, initial=2)
        return paid.finite_mean(1, initial=2), paid.finite(1, -gamma, initial=2), min(fixed(1), fixed(2))

    def reference(point):
        k = point.pop("metric")
        return measure(**point)[k]

    tests = [dict(mode=m, h=h, r=r, c=c, x=x, y=y, gamma=t, metric=j)
             for h,r,y,c,t,x in ((.5,.1,.5,.001,.1,.001), (.3,.07,.25,.002,.08,.002),
                                  (.8,.15,.8,.003,.12,.003))
             for m in ("maker", "mixed") for j in range(3)]
    return {"lot-preference": dict(formula=formula, reference=reference, points=tests)}


def delivered(env, i, bid, ask, depth=1):
    now = 20*env.decision
    source = now-env.observation_delay
    account = fw.PrivateAccountImage(source, 500., False, False, 0, 0., 0.,
                                     env.trading_fee("maker"), env.trading_fee("taker"),
                                     None, env.max_messages, now+env.message_window)
    image = fw.MarketImage(source, fw.Touch(bid, ask, depth, depth), None, 1, 100., 100.,
                           ((bid, depth), (bid-1, 2)), ((ask, depth), (ask+1, 2)), (), account=account)
    return fw.PathObservation(now, image, i*env.grid.lot, (), (), (), ())


def size_claims():
    # Compute cash on each executed lot independently of the conditional
    # average. Use exact decimal inputs even for adjacent floating values.
    def formula(point):
        cap = min(point["clip"], 2-point["e"]*point["i"])
        if cap < 2:
            return cap
        if point["ioc"]:
            return min(cap, point["depth"]+2*int(point["back"] > 1))
        gain = Fraction(197, 100)+point["back"]
        move = Fraction(str(point["move"]))
        mass = Fraction(str(point["p"]))
        cash = sum(prob*(gain-move*chance) for size, prob, chance in
                   ((2, mass, 1), (4, Fraction(str(point["large"])), 0))
                   for rank in range(2, cap+1) if size >= rank)
        return cap if cash > 0 else 1

    def reference(point):
        p, large = point["p"], point["large"]
        env = replace(fw._inventory_service_market(), size_benchmark=2.,
                      size_law=((1, 1-p-large), (2, p), (4, large)),
                      informed_move=point["move"], informed_probability=0.,
                      informed_by_size=((2, 1.),))
        e, back = point["e"], point["back"]
        bid, ask = (93, 99-back) if e == 1 else (101+back, 107)
        view = delivered(env, point["i"], bid, ask, point["depth"])
        mode = "mixed" if point["ioc"] else "maker"
        orders = policy(view, env, mode, terms=LotTerms(base_lots=point["clip"]))
        return sum(env.grid.lot_count(order.size) for order in orders if order.side == e)

    tests = [dict(i=i, e=e, clip=n, back=b, ioc=cross, depth=k, p=p, large=l, move=j)
             for i in range(-2, 3) for e in (-1, 1) for n in (2, 3, 4)
             for b,cross,k in ((0,False,1), (1,False,2), (1,True,1), (2,True,1), (1,True,2))
             for p,l,j in ((.01,0.,1.97), (.01,0.,math.nextafter(1.97,0.)),
                           (.01,0.,math.nextafter(1.97,2.)), (.5,.25,3.), (0.,0.,3.))]
    return {"lot-size": dict(formula=formula, reference=reference, points=tests)}


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    env = replace(fw._inventory_service_market(), size_benchmark=2., informed_move=1.97,
                  size_law=((1,.99),(2,.01)), informed_by_size=((1,0.),(2,1.)))
    for mode in fw.MODE_NAMES:
        for i in range(-2,3):
            for bid, ask in ((96,104), (93,98), (102,107), (93,97), (103,107)):
                cases[mode].append((delivered(env, i, bid, ask), env))
        view = delivered(env, 0, 96, 104)
        acct = view.image.account
        blocked = view._replace(orders=(fw.KnownOrder(1, view.time-1, None, 1, "pending"),))
        cases[mode].append((blocked, env))
        for account in (None, acct._replace(stopped=True), acct._replace(message_slots=0),
                        acct._replace(message_slots=1)):
            cases[mode].append((view._replace(image=view.image._replace(account=account)), env))

        def observe(state, market, role):
            cases[role].append((state, market))
            return policy(state, market, role)
        for name in fw.PRESET_ROWS:
            market = fw.market_preset(name)
            fw.perpetual_path_call(market, mode, observe, 24*market.decision, 5182000)
    return cases


class LotProfile(fw.InventoryProfile):
    """Opening account, then signed position, basis and dislocation on the venue clock."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, DEFAULT_TERMS.cap_lots)
        self.balance_spot = env.name == "Jump-prone" and mode == "maker"

    def load_histories(self, env, mode, policy, physical_batch=None):
        def histories(seeds, step):
            horizon = 2*env.funding_period
            if physical_batch is not None:
                return physical_batch(inventory_trace, env, mode, policy, horizon, seeds,
                                      sample_interval=step)
            return [inventory_trace(env, mode, policy, horizon, s, sample_interval=step)
                    for s in seeds]

        records = histories(range(808001, 808025), env.decision)
        if self.balance_spot:
            # Add histories on the projection clock for both fits. Only
            # the decision-clock histories enter the short regression.
            records.extend(histories(range(10087000, 10087360), 12*env.decision))
        return records

    def fitted(self, env, mode, policy, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, policy, step, s, sample_interval=step)
                   for s in range(9280000, 9280512)]
        return self.from_samples(records, opening, policy)

    def from_samples(self, records, opening, policy):
        refine = self.env.name in ("Jump-prone", "Slow block") and self.mode != "taker"
        fine = self.project(records, opening, policy, split=("basis", "dislocation"),
                            regression_seed=9580000, position_key=position_key(self.env, self.mode),
                            refine_loss=refine, calibrate=self.balance_spot)
        if refine and self.mode == "maker":
            self.options["roi_options"][30]["max_fourier_bins"] = 131072
        return fine

    def fit_pair(self, env, mode, policy, *, physical_batch=None):
        records = self.load_histories(env, mode, policy, physical_batch)
        coarse, uncertainty = fw.measured_cycles(env, records, self.capital,
                                                 calibrate=self.balance_spot)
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
            return dict(initial=0, starting_state="flat P1 before the first image, no working order",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")

        if self.balance_spot:
            cycle, short, hour = 11087000, 11088000, 11089000
        else:
            cycle, short, hour = 9480000, 9380000, 838001
        return self.projection_experiment(trial(env.funding_period, cycle, 24),
                                          trial(12*env.decision, short, 128),
                                          trial(env.funding_period, hour, 24))


def sign_floor(env):
    """Probability floor for the two price signs to align with available headroom."""
    return (-math.expm1(-2*env.reversion*env.snapshot_interval)/2)**2


def supplement_limits(cells, env, mode):
    if mode == "taker" and env.name != "Common" and not env.batch_interval:
        cells["Latency class"] = ("min, no finite upper break on mesh at fixed delays"
                                  f" · baseline submission probability ≥ {sign_floor(env):.6f} (§8)")
        cells["Fee sensitivity"] += (
            " · positive through 7, negative on [7.47,7.5), idle from 7.5 (§8)"
            if env.name == "Toxic flow" else " · positive on [0,sᵢ), idle from sᵢ (§8)")
    cells.update({"Time per event": "≤2 mode decisions, ≤2 marginal comparisons or two-level depth sums",
                  "Memory": "1 balance, ≤2 unresolved tickets, 2 levels per side, one bounded size law",
                  "Offline cost": "3 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return supplement_limits(intervention_panel(env, mode, actual_policy).run(), env, mode)


def prepare_jobs(jobs, pool):
    """Distribute the enlarged Jump-prone sample across the existing workers."""
    def batch(trace, env, mode, policy, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, policy, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        env = fw.market_preset(name)
        case = LotProfile(env, mode, policy)
        if task == "core" and case.balance_spot:
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = LotProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


def calendar_claims():
    """Mixed calendar occupation under the shared verification contract."""
    def formula(p):
        x = p["x"]
        b = (1-x)*.225*p["h"]+x/2
        D = 5+2*b-4*b*b
        step = x*(1-2*b)/32
        return ((1+b*step)/D, (2*(1-b*b)-(1+b)*step)/D,
                (2*(1+b-b*b)+step)/D, step*(3-b)/D)[p["metric"]]

    @lru_cache(None)
    def reference_row(h, x):
        def law(d):
            return service("mixed", h, d, .5, J=0)
        pi = law(x).stationary()
        delta = (1-x)*7/16*(pi@law(0.).matrix()-pi)+x/2*(pi@law(1.).matrix()-pi)
        cal = pi+delta
        return cal[2], cal[1]+cal[3], cal[0]+cal[4], delta @ np.array((4, 1, 0, 1, 4))

    points = [dict(h=h,x=x,metric=k) for h,x in
              ((20/27,.25),(5/9,1/3),(10/27,.4),(.5,.3),(.5,.995)) for k in range(4)]
    return {"lot-calendar":dict(formula=formula, points=points,
                reference=lambda p: reference_row(p["h"],p["x"])[p["metric"]])}


def crossing_claims():
    """Compare the closed-form lines against signed FIFO pricing at crossings."""
    @lru_cache(None)
    def measured(mode,x,y,J):
        k = fw.marginal_lot_service(policy,mode,.5,x,y,noise=J,cost=.03,forced=.1)
        mu,V = k.cumulants(2)
        return mu,V,mu/math.sqrt(V),k.inventory_stats()["rms"]

    def evaluate(point,rates):
        x,y = point["x"],point["y"]
        if "mode" in point:
            return rates(point["mode"],x,y,2)[2]
        m,v,_,q = rates("maker",x,y,0)
        n,w,_,s = rates("mixed",x,y,0)
        return (n*n*v-m*m*w)/(m*m*s*s-n*n*q*q)

    def formula(point):
        def rates(mode, x, y, J):
            m, v, rms = visit_moments(mode, .5, x, y, J, .03)[:3]
            return m, v, m/math.sqrt(v), rms
        return evaluate(point, rates)

    tests = [dict(x=.5,y=y) for y in (.65,.7,.75)]
    for d in (-1e-6,0.,1e-6):
        for x,y,modes in ((.5,.713153286089809+d,("maker","mixed")),
                          (.99,.7519602917208171+d,("maker","taker")),
                          (.9810725297232419+d,.1,("taker","mixed"))):
            tests.extend(dict(x=x,y=y,mode=m) for m in modes)
    return {"lot-crossings":dict(formula=formula,reference=lambda point: evaluate(point,measured),
                                 points=tests)}


def cancellation_claims():
    def formula(point):
        c,p,g = point["c"],point["p"],1.93
        if point["k"] == 2:
            return 63*(20*c-27*g)/500
        return 9*(13843*g*g-20360*g*c+7075*c*c+203050*p)/12500

    @lru_cache(None)
    def measured(c,p):
        def coefficients(j):
            return fw.marginal_lot_service(policy,"taker",.5,8754/12815,.5,
                                           noise=j,cost=c,forced=1-4*p).cumulants(4)
        return (np.array(coefficients(3))-coefficients(1))/8

    tests = [dict(c=c,p=p,k=k) for k in (2,3) for c,p in ((.01,.1),(.03,.225),(.07,.2))]
    return {"lot-cancellation":dict(formula=formula,reference=lambda d: measured(d["c"],d["p"])[d["k"]],
                                    points=tests)}


def profile_definitions():
    """One-second selection experiment for scaling, eight P1 markets for values."""
    result = {}
    for mode in fw.MODE_NAMES:
        terms = {"maker": "u=1, v=y, G=2.97", "taker": "u=0, v=1, G=1.93",
                 "mixed": "u=1, v=1, G=1.93"}[mode]
        rows = {
            "Edge rate": ("Λ′(0). In §6, μ=(1−π₂/2)A+(1+π₀)B/2 with "+terms+".",
                          "At fixed active demand, +Θ(c*−c) below the message break and −Θ(c−c*) above.", "numeric"),
            "Sources of edge": ("Signed fill z earns z(mid−price)+z(S−mid)−|z|f. Add zΔS on a joint move, "
                                "q₋ΔS on old inventory, actual funding, rewards and message charges.",
                                "Service concession +Θ(F), new-share mark −Θ((1−x)u(1−r)) when active, "
                                "mean old mark zero, tickets −Θ(c E N). P1 charges −Θ(f times volume), rebates positive. "
                                "Signed funding Θ(z₀P₀|F(basis)|) per held lot, Common reward proportional to score share.", "numeric"),
            "Variance rate": ("Λ″(0). Service V=E[(Z−μ+Δw)²]+QJ².",
                              "For large independent move J, +Θ(QJ²) at fixed positive opportunity probability.", "numeric"),
            "Sharpe rate": ("μ/√c₂. On the service use μ/√V.",
                            "Sign μ and Θ(|μ|/(J√Q)) as J grows for nonzero edge.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³. In §8, A₃ is the J² coefficient of c₃.",
                                 "For A₃≠0, sign A₃ and Θ(A₃²/(Q³J²)) as J grows. "
                                 "If A₃=0, sign c₃(0) and Θ(J⁻⁶) for nonzero c₃(0), else zero.", "numeric"),
            "Kurtosis time": ("c₄/c₂². In §8, A₄ is the J⁴ coefficient of c₄.",
                              "For A₄≠0, sign A₄ and Θ(|A₄|/Q²) at large J."+
                              (" At x=8754/12815 and c=.03, +Θ(J⁻²)." if mode == "taker" else ""), "numeric"),
            "Terminal loss exponent": ("−min_{θ≤0} Λ(θ) at regular downside.",
                                       "For μ>0, ι∼μ²/(2QJ²) and +Θ(J⁻²). Zero for typical loss.", "numeric"),
            "Drawdown exponent": ("Positive root Λ(−R*)=0 for starting capital breach and regular stationary "
                                  "current drawdown, monitored at projection endpoints.",
                                  "For μ>0, R*∼2μ/(QJ²) and +Θ(J⁻²). Zero at negative drift.", "numeric"),
            "Tail class": ("P1 gain has both signs unbounded at a fixed ROI date with all finite exponential moments. "
                           "The one-second service has bounded increments.",
                           "With operating credit −log Pr(±Y_T>awz₀)=+Θ_T(a log a) as a grows.", "exact"),
            "Inventory": ("Second-hour holding law from elapsed time, RMS=√E q², |q|≤Hz₀. Fitted relaxation −H_F/log|r₂|.",
                          "Service boundary RMS z₀√Q=+Θ(z₀). Relaxation +Θ(1/F) s as F decreases to zero.", "numeric"),
            "Capital": ("C=m_init P₀ H z₀ with operating credit.",
                        "+Θ(m_init P₀ H z₀) in every mode.", "exact"),
            "Capacity": ("dₙ=μₙ−μₙ₋₁ from μ₀=0. Base elasticities 2d₂/μ₂ and 2d₃/μ₂ for μ₂≠0.",
                         "Signs follow d/μ₂ with magnitude Θ(|d/μ₂|) off zero. At positive edge the service "
                         "gains +Θ(Fb) on lot two when b>0 and zero thereafter. Physical orders saturate by 2H.", "numeric"),
            "Latency class": ("Supremum of profitable decision intervals Δ at fixed venue and market clocks.",
                              ("On the six isolated continuous books μ is +Θ(wz₀/Δ) along the mesh from baseline. "
                               if mode == "taker" else "") +
                              "At a finite last crossing Δ*, +Θ(Δ*). A supported point gives a lower bound.", "numeric"),
            "Time per event": ("Reconcile one notice or test two priced tickets and two displayed levels per side.",
                               "+Θ(1) for fixed precision and bounded size support.", "exact"),
            "Memory": ("Signed lots, two tickets, two outside levels per side and a bounded size law.",
                       "+Θ(1) words with fixed support.", "exact"),
            "Offline cost": ("Load the size law, two limits and band ratio.",
                             "+Θ(1) for fixed support. No policy solver. Verification is separate.", "exact"),
        }
        for label, horizon in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                "Over "+horizon+", y=ΔW and x=ΔS. Residualize x and x² on the other columns of (1,x,x²). "
                "β=Cov(y,r₁)/Var(r₁), Γ=2Cov(y,r₂)/Var(r₂).",
                "With stable nonsingular standardized moments, signs follow correlations ρⱼ with each residual. "
                "|β|=Θ(|ρ₁| SD(y)/SD(x)), |Γ|=Θ(|ρ₂| SD(y)/Var(x)).","numeric")
        for label, days in (("One-day",1), ("Thirty-day",30)):
            rows[label+" ROI"] = (
                f"At T={days}×86400 s invert e₀ᵀ∏Mⱼ(θ/C)1. Use finite log derivatives, strict loss, "
                "lower quantiles and fractional bottom-5% mean.",
                "For long T, μ>0 and a regular downside, mean +Θ(μT/C), SD +Θ(√(c₂T)/C), "
                "skew ∼sgn(T₃)√(|T₃|/T) and excess ∼T₄/T for nonzero leading terms. "
                "Displacements from mean are −Θ(SD) for Q01,Q05,ES05, +Θ(SD) for Q95,Q99 and o(SD) for Q50. "
                "Loss exp(−ιT+o(T)), tending to one at negative drift.","numeric")
        for label, axis, direct in (
                ("Volatility","diffusion σ with jumps fixed","Predictable diffusion gain has mean zero and variance rate +Θ(σ² E q²)."),
                ("Toxicity","adverse amplitude j at fixed incidence and size law","At fixed fills new-share markout is −Θ(j times informed shares/s)."),
                ("Flow","arrival intercept at fixed size and reach","One extra executed lot at positive concession g adds +Θ(g z₀) before selection."),
                ("Fee","s shifting both tariffs by (s−1)f_T","On unchanged execution cells slope equals −f_T times executed shares/s. Rounding and the extra lot introduce steps."),
                ("Interval","Δ, keeping good-through at effect plus Δ","Dilation of all service clocks gives μ∝1/Δ. Varying Δ alone changes eligibility.")):
            rows[label+" sensitivity"] = (
                "Scale "+axis+". Estimate x∂ₓμ/μ with paired ±⅛ and ±¼ differences, bracketing supported sign changes.",
                direct+(" Just below sᵢ the isolated continuous taker has |μ| of order Θ(wz₀(sᵢ−s)u_fT/(2u_g Δ)), negative only on Toxic flow."
                        if mode == "taker" and label == "Fee" else "")+
                " Inventory and orders can reverse total signs. At a smooth simple zero x*≠0 the signed "
                "elasticity is asymptotic to x/(x−x*) of order Θ(|x*|/|x−x*|).","numeric")
        result[mode] = rows
    return result


def spacing_claims():
    markets = {name: e for name, e in fw.profile_markets().items()
               if name != "Common" and not e.batch_interval}

    def reference(point):
        env = markets[point["market"]]
        rates = env.reference_laws()
        # Odd counts of basis and dislocation switches in two meshes.
        def odd(rate):
            t = rate*2*env.snapshot_interval
            return math.exp(-t)*math.fsum(t**n/math.factorial(n) for n in range(1, 32, 2))
        return odd(rates["basis_flip"])*odd(rates["dislocation_flip"])

    return {"lot-spacing": dict(formula=lambda p: sign_floor(markets[p["market"]]),
                                reference=reference, points=[dict(market=n) for n in markets])}


def skew_claims():
    G = 1.93

    def formula(point):
        x, p = point["x"], (1-point["r"])/4
        return 9*G*x*(G*G*(15*x*x-3179*x+12128)-331200*p*(1-x))/1280000

    def reference(point):
        kernel = service("taker", .5, point["x"], .5, point["J"], 27*G/20, point["r"])
        return kernel.cumulants(3)[2]

    points = [dict(x=x, r=r, J=j) for x in (.125, .5, .8, 1.) for r in (.1, .5, 1.)
              for j in (0, 1, 4)]
    return {"lot-skew": dict(formula=formula, reference=reference, points=points)}


def verification_cases():
    evaluations = {mode: {
        name: dict(LotProfile(env, mode, policy).experiment(), supplement=supplemental_cells)
        for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    claims = {**size_claims(), **frontier_claims(), **calendar_claims(),
              **crossing_claims(), **cancellation_claims(),
              **shock_claims(), **preference_claims(), **spacing_claims(), **skew_claims()}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims)


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
