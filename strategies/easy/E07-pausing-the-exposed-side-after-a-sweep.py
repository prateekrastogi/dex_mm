"""E07. Suspend new exposure on the side of the last outside queue sweep."""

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
class PauseTerms:
    """Time from the sweep in seconds, concession in half-spreads, ticket in lots."""
    pause_seconds: float = 7.
    band_ratio: float = .5
    base_lots: int = 1

    def __post_init__(self):
        if not 0 < self.pause_seconds < math.inf or not 0 < self.band_ratio < math.inf:
            raise ValueError("pause and band must be finite and positive")
        if type(self.base_lots) is not int or self.base_lots < 1:
            raise ValueError("a ticket needs a positive whole number of lots")


DEFAULT_TERMS = PauseTerms()


def valid_ticket(ticket, now):
    """A pending cancellation may be past due while its receipt travels."""
    return (isinstance(ticket, fw.KnownOrder) and isinstance(ticket.order, fw.Instruction)
            and fw._integer(ticket.identifier) and ticket.identifier > 0
            and fw._integer(ticket.order.side) and fw._integer(ticket.remaining)
            and 0 < ticket.remaining <= ticket.order.lots
            and fw._reported_number(ticket.submitted) and 0 <= ticket.submitted <= now
            and (ticket.cancel_due is None or
                 (fw._reported_number(ticket.cancel_due) and ticket.cancel_due >= ticket.submitted))
            and isinstance(ticket.status, str))


def pause_orders(view, env, mode, terms):
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if (fw.delivered_account_image(view, env) is None or len(view.orders) > 2
            or not fw._reported_number(view.inventory)
            or view.inventory not in (-env.grid.lot, 0, env.grid.lot)):
        return ()
    event = view.last_depletion
    exposed = 0
    if event is not None:
        sign = fw.delivered_depletion_side(event, view.time, env)
        if sign is None:
            return ()
        if Fraction(str(view.time)) < Fraction(str(event.source)) + Fraction(str(terms.pause_seconds)):
            exposed = -sign

    if view.orders:
        # Keep the opposite order and retain every reservation pending a report.
        if exposed and mode != "taker":
            if not all(valid_ticket(order, view.time) for order in view.orders):
                return ()
            if len(view.orders) == 2 and view.orders[0].identifier == view.orders[1].identifier:
                return ()
            i = 0 if not view.inventory else (1 if view.inventory > 0 else -1)
            effect = env.effect_at(view.time)
            for ticket in view.orders:
                old = ticket.order
                if (ticket.cancel_due is None
                        and ticket.status in ("pending", "live", "maker_fill")
                        and old.side == exposed and old.kind == "post_only"
                        and old.expiry_clock == "time" and old.good_through is not None
                        and effect > env.effect_at(ticket.submitted)
                        and exposed*i + int(ticket.remaining) > 0
                        and (effect < old.good_through or
                             (env.batch_interval and view.time < effect == old.good_through))):
                    return (fw.CancelIntent(int(ticket.identifier)),)
        return ()

    def quantities(i, cap, book):
        # In the size experiment a two-lot reversal can include a new opening.
        return tuple(min(terms.base_lots, max(0, -e*i) if e == exposed else cap-e*i)
                     for e in (1, -1))

    return fw.fixed_band_orders(view, env, mode, 1, terms.band_ratio, quantities,
                                use_oracle=True, lifetime_steps=2)


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """Use only the delivered P1 observation, including its own order ledger."""
    if isinstance(state, fw.PortfolioObservation):
        orders = pause_orders(state.decision_book("P1"), env, mode, terms)
        return tuple(fw.RoutedIntent("P1", order) for order in orders)
    return pause_orders(state, env, mode, terms)


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=1,
                              sample_interval=sample_interval)


def intervention_panel(env, mode, actual_policy):
    cutoff = fw.taker_fee_ceiling(env, DEFAULT_TERMS.band_ratio, basis_allowance=env.half_spread)
    return fw.PerpetualInterventions(
        env, mode, actual_policy, lambda n: partial(policy, terms=replace(DEFAULT_TERMS, base_lots=n)),
        base_lots=1, ceiling=2, seed=34070000, fee_cutoff=cutoff)


class PauseProfile(fw.InventoryProfile):
    """Fit paid P1 cash in 12-decision steps. Pool live timers within each phase."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, 1)
        self.balance_spot = env.name == "Jump-prone" and mode == "maker"
        if self.balance_spot:
            self.extra_seeds = range(10077000, 10077360)
        elif env.name == "Calm small-tick" and mode == "mixed":
            self.extra_seeds = range(10075000, 10075096)
        else:
            self.extra_seeds = ()

    def load_histories(self, env, mode, policy, physical_batch=None):
        def histories(seeds, step):
            horizon = 2*env.funding_period
            if physical_batch is not None:
                return physical_batch(inventory_trace, env, mode, policy, horizon, seeds,
                                      sample_interval=step)
            return [inventory_trace(env, mode, policy, horizon, s, sample_interval=step)
                    for s in seeds]

        records = histories(range(807001,807025), env.decision)
        if self.extra_seeds:
            # Both clocks use every extra history. Only the original paths
            # sample every decision for the short-horizon regression.
            records.extend(histories(self.extra_seeds, 12*env.decision))
        return records

    def fitted(self, env, mode, policy, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, policy, step, s, sample_interval=step)
                   for s in range(9270000, 9270512)]
        return self.from_samples(records, opening, policy)

    def from_samples(self, records, opening, policy):
        refine = self.env.name in ("Jump-prone", "Slow block") and self.mode != "taker"
        fine = self.project(records, opening, policy, split=("basis", "dislocation"),
                            regression_seed=9570000, refine_loss=refine, calibrate=self.balance_spot)
        if self.balance_spot:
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
            return dict(initial=0, starting_state="flat P1 before any image or depletion report",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")
        if self.balance_spot:
            cycle, short, hour = 11077000, 11078000, 11079000
        else:
            cycle = 9670000 if self.extra_seeds else 9470000
            short, hour = 9370000, 837001
        return self.projection_experiment(trial(env.funding_period, cycle, 24),
                                          trial(12*env.decision, short, 128),
                                          trial(env.funding_period, hour, 24))


def pause_gain_floor(env):
    """Lower gain per decision at fixed delays for the isolated taker (§8)."""
    mesh, w = env.snapshot_interval, env.half_spread
    if (DEFAULT_TERMS.base_lots != 1 or DEFAULT_TERMS.band_ratio != .5
            or Fraction(str(env.funding_period)) % Fraction(str(mesh))):
        raise ValueError("requires a one-lot half-band and mesh-aligned funding")
    margin = fw.isolated_index_margin(env)
    quiet = math.exp(-2*mesh*env.hit_intercept*math.exp(-env.kappa*w))
    chance = quiet*(-math.expm1(-2*mesh*env.reversion)/2)**2
    variation = env.capital_mark*(env.funding_rate(w)-env.funding_rate(-w))/2
    funding = variation*mesh/(env.funding_period*(-math.expm1(-env.reversion*mesh)))
    return env.grid.lot*(w*margin*chance - funding)


def supplement_limits(cells, env, mode):
    if mode == "taker" and env.name != "Common" and not env.batch_interval:
        floor = pause_gain_floor(env)
        if floor > 0:
            cells["Latency class"] = (f"min, no finite upper break on mesh · lower bound ≈{fw.number(floor)} "
                                      "currency per decision at fixed delays (§8)")
    cells.update({"Time per event": "1 age comparison, ≤2 ticket checks or mode decisions",
                  "Memory": "1 signed position, 1 dated sweep, ≤2 unresolved orders",
                  "Offline cost": "3 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return supplement_limits(intervention_panel(env, mode, actual_policy).run(), env, mode)


def prepare_jobs(jobs, pool):
    """Share the existing CLI pool with the long training run."""
    def batch(trace, env, mode, policy, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, policy, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        env = fw.market_preset(name)
        case = PauseProfile(env, mode, policy)
        if task == "core" and case.extra_seeds:
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = PauseProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


# Conditional cash identities for the illustrative 16-second service.
# Only the framework constructs or simulates the customer and execution laws.
AGGRESSIVE_CAPTURE = 2 - Fraction(.07)


def visit_statistics(mode, h, x, y, J=2, c=.03, p=.65, r=.1):
    h, x, y, c, p, r = map(Fraction, (h, x, y, c, p, r))
    u, w = int(mode != "taker"), y if mode == "maker" else 1
    g, G = Fraction(15, 8), Fraction(23, 8) if mode == "maker" else AGGRESSIVE_CAPTURE
    F = (1-x)*u+x*w
    d, b = F/2, u*(1-x)*(1-h*(p+r/2))+x*w
    if b <= 0 or d <= 0:
        raise ValueError("stationary service requires both an opening and an exit")
    D = b+d
    held = b/D
    a0 = (b-x*w)*g+x*w*G-c*(u*(1-x)*(2-h)+x*(1+u))
    a1 = ((1-x)*u*(g-3*h*p)+x*w*G)/2-c*(u+x*(1-u)/2)
    gain = a0+held*(a1-a0)
    v = (a1-a0)/D
    # Entry and exit cash, weighted by transition probability within each row.
    good = 1-p-r/2
    enter = u*(1-x)*((1-h)*(g-2*c)+h*good*(g-c))+x*w*(G-(1+u)*c)
    leave = (u*(1-x)*(g-c)+x*w*(G-c))/2
    K = (1-held)*enter-held*leave
    # Uncentered cash squares before the independent sign.
    m0 = (u*(1-x)*((1-h)*(g-2*c)**2+h*(good*(g-c)**2+(1-good)*c*c))
          + x*(w*(G-(1+u)*c)**2+(1-w)*((1+u)*c)**2))
    normal = ((g-c)**2+h*p*(3+c)**2+(1-h*p)*c*c)/2 if u else 9*h*p
    m1 = (1-x)*normal+x*(w*(G-c)**2/2+(1-w/2)*u*c*c)
    variance = (1-held)*m0+held*m1-gain**2+2*v*(K+held*d*v)+held*J**2
    cubic = 3*(K+2*held*d*v)/D
    quartic = 3*held*(1-held)*(2-D)/D-2*held
    relaxation = -16/math.log(max(1-d, abs(1-D)))
    return gain, variance, held, relaxation, cubic, quartic, v, a0, b, d


def frontier_claims():
    def formula(point):
        k = point.pop("metric")
        gain, variance, held, tau = visit_statistics(**point)[:4]
        return (gain/16, variance/16, math.sqrt(held), tau, gain/(4*math.sqrt(variance)))[k]

    @lru_cache(None)
    def measure(mode, h, x, y, J, c, p, r):
        k = fw.sweep_pause_service(policy, mode, h, x, y, noise=J, cost=c, repeat=p, forced=r)
        # Keep the separate payments through the stationary sum. All branch
        # masses at the break-even tests are exact binary fractions.
        kernel = fw.AdditiveKernel(k.n, k.source, k.destination, tuple(map(Fraction, k.weight)),
                                   k.reward, k.move, labels=k.labels, block_seconds=k.block_seconds,
                                   inventory=k.inventory, endpoint_only=True)
        gain, variance = kernel.cumulants(2)
        stats = kernel.inventory_stats()
        return gain, variance, stats["rms"], stats["relaxation_seconds"], gain/math.sqrt(variance)

    def reference(point):
        k = point.pop("metric")
        return measure(**point)[k]

    inputs = ((.5,.3,.7,2,.03,.65,.1), (.2,.7,.95,3,.03,.65,.1), (.8,.997,.1,2,.03,.65,.1),
              (.9,.25,.1,3,.03,.65,.1), (.3,.5,.2,0,.15,.35,.2), (.8,.1,.6,5,.07,.7,.2))
    checks = [dict(mode=m, h=h, x=x, y=y, J=J, c=c, p=p, r=r, metric=i)
              for h,x,y,J,c,p,r in inputs for m in fw.MODE_NAMES for i in range(5)]
    for x, y in ((.125, 0.), (.5, .5), (.875, 1.)):
        for mode in fw.MODE_NAMES:
            case = dict(mode=mode, h=.5, x=x, y=y, J=2, p=.5, r=.25)
            gross = visit_statistics(**case, c=0)[0]
            cut = float(gross / (gross - visit_statistics(**case, c=1)[0]))
            for c in (math.nextafter(cut, 0.), cut, math.nextafter(cut, math.inf)):
                checks.append(dict(case, c=c, metric=0))
    return {"pause-frontier": dict(formula=formula, reference=reference, points=checks)}


def capacity_claims():
    def formula(point):
        m, n, N = point["mode"], point["clip"], point["visits"]
        x = point["x"]
        result = visit_statistics(m, point["h"], x, point["y"], c=point["c"])
        mean = result[0]
        v, a0, b, d = result[6:]
        s = Fraction(x)/2 if m != "maker" and n > 1 else 0
        mean += b*s*(AGGRESSIVE_CAPTURE+v)/(b+d-s)
        return N*mean+(a0-mean)*(1-float(1-b-d+s)**N)/(b+d-s)

    @lru_cache(None)
    def service(mode, h, x, y, c, clip):
        quote = partial(policy, terms=replace(DEFAULT_TERMS, base_lots=clip))
        return fw.sweep_pause_service(quote, mode, h, x, y, cost=c)

    def reference(point):
        N = point.pop("visits")
        return service(**point).finite_mean(16*N, initial=1)

    tests = [dict(mode=m, h=h, x=x, y=y, c=c, clip=n, visits=N)
             for h,x,y,c in ((.5,.3,.7,.03), (.7,.1,.8,.03), (.25,.8,.25,.07))
             for m in fw.MODE_NAMES for n in (1,2,3) for N in (1,2,63,5400,162000)]
    return {"pause-capacity": dict(formula=formula, reference=reference, points=tests)}


def shock_claims():
    def formula(point):
        k = point.pop("metric")
        mean, _, held, _, cubic, quartic = visit_statistics(**point)[:6]
        return (cubic, quartic, mean**2/(2*held), 2*mean/held)[k]

    @lru_cache(None)
    def measure(mode, h, x, y):
        def service(J):
            return fw.sweep_pause_service(policy, mode, h, x, y, noise=J)
        k1, k2, k3 = (16*service(j).cumulants(4) for j in (1,2,3))
        cubic = (k2[2]-k1[2])/3
        quartic = ((k3[3]-k2[3])/5-(k2[3]-k1[3])/3)/8

        def scaled(J):
            result = service(J).exponents()
            return J*J*np.array((16*result["loss_rate"], result["drawdown_rate"]))
        return (cubic, quartic, *((4*scaled(256)-scaled(128))/3))

    def reference(point):
        k = point.pop("metric")
        return measure(**point)[k]

    tests = [dict(mode=m, h=h, x=x, y=y, metric=i) for m in fw.MODE_NAMES
             for h,x,y in ((.5,.3,.7), (.75,.55,.3), (.25,.75,.95)) for i in range(4)]
    return {"pause-shocks": dict(formula=formula, reference=reference, points=tests)}


def preference_claims():
    def formula(point):
        h, z, gamma, c = (point[k] for k in ("h","z","gamma","c"))
        p, r, g = .65, .1, 1.875
        u, q = (1-r)/2, 1-p-r
        C, B = -math.expm1(-gamma), math.expm1(gamma*(3/g-1))
        t = math.exp(gamma*c/g)
        alpha = C*u+p*B+(t-1)*p*(B+C)
        beta = C*(u+r*z)-(t-1)*math.exp(-gamma)
        assert C*min(u,q) > (1-1/t)*(1+p*B) and 0 < beta < alpha
        risk = (1-h)*t*t*math.exp(-gamma)+h*t*(1-C*(q+r*(1-z)))
        x, y = point["x"], point["y"]
        if point["aware"]:
            displaced = t*t*(1-y+y*math.exp(-gamma*2.875/g))
            return (1-x)*risk+x*displaced
        return (1-x)*(risk+t*min(h*(alpha-beta), (1-h)*beta))

    @lru_cache(None)
    def measure(h, z, gamma, c, x, y):
        def risk(quote, displacement=0.):
            kernel = fw.sweep_pause_service(quote, "maker", h, displacement, y, noise=0, cost=c,
                                            stress_match=bool(z))
            return kernel.finite(16., -gamma/1.875, initial=1)

        def both(view, env, mode):
            return policy(view._replace(last_depletion=None), env, mode)

        def only(side):
            def quote(view, env, mode):
                permitted = side*view.last_depletion.taker_side
                return tuple(o for o in both(view, env, mode) if o.side == permitted)
            return quote
        # Give the rival zero exponential loss on every displaced visit.
        return risk(policy, x), (1-x)*min(1., risk(both), risk(only(1)), risk(only(-1)))

    def reference(point):
        aware = point.pop("aware")
        return measure(**point)[0 if aware else 1]

    tests = [dict(h=h, z=z, gamma=gamma, c=c, aware=a, x=x, y=y)
             for x,y in ((0.,0.), (.05,.7), (.01,.2))
             for gamma,c in ((.5,.03), (.4,.015), (.6,.04)) for h in (.2,.5,.8)
             for z in (0,1) for a in (True,False)]
    return {"pause-preference": dict(formula=formula, reference=reference, points=tests)}


def test_book(i, sign, age, cross=0):
    env = replace(fw._inventory_service_market(maker=.125, decision=16.),
                  half_spread=3., size_benchmark=1.)
    now, source = 40., 36.
    account = fw.PrivateAccountImage(source, 500., False, False, 0, 0., 0.,
                                     env.trading_fee("maker"), env.trading_fee("taker"),
                                     None, env.max_messages, 48.)
    bid, ask = {0: (97,103), 1: (93,98), -1: (102,107)}[cross]
    image = fw.MarketImage(source, fw.Touch(bid,ask,6,6), None, None, 100., 100.,
                           ((bid,6),), ((ask,6),), (), account=account)
    event = fw.TouchDepletion(now-age, sign)
    return fw.PathObservation(now, image, i, (), (), (), (), last_depletion=event), env


def trigger_claims():
    def legal(point):
        e, i, sign, age = (point[k] for k in ("side","i","sign","age"))
        if point["mode"] == "taker" and e != point["cross"]:
            return 0
        # Check all possible partial-fill prefixes of each candidate ticket.
        def allowed(n):
            for j in range(1,n+1):
                if abs(i+e*j) > 1 or (age < 7 and e == -sign and e*(i+e*j) > 0):
                    return False
            return True
        return max(n for n in range(point["clip"]+1) if allowed(n))

    def actual(point):
        state, env = test_book(point["i"], point["sign"], point["age"], point["cross"])
        intents = policy(state, env, point["mode"], terms=PauseTerms(base_lots=point["clip"]))
        return sum(o.size for o in intents if o.side == point["side"])

    tests = [dict(i=i, side=e, sign=a, age=t, cross=x, mode=m, clip=n)
             for i in (-1,0,1) for e in (-1,1) for a in (-1,1) for t in (4,6.999,7,8)
             for x in (-1,0,1) for m in fw.MODE_NAMES for n in (1,2)]
    def cancel_possible(point):
        # A post from two decisions ago expires at the new effect time.
        # Only a cancel already queued for a later clearing gets priority then.
        return point["steps"] == 1 or (point["batch"] and point["delay"] > 0)

    def requested(point):
        view, env = test_book(0, np.uint8(1), 6)
        env = replace(env, decision=5., effect_delay=point["delay"],
                      batch_interval=5. if point["batch"] else 0.,
                      matching="sequential batch" if point["batch"] else "continuous")
        submitted = view.time - point["steps"] * env.decision
        expiry = env.effect_at(submitted) + 2 * env.decision
        post = fw.Instruction(-1, "post_only", 102, 1, good_through=expiry)
        ticket = fw.KnownOrder(1, submitted, post, 1, "pending")
        return policy(view._replace(orders=(ticket,)), env, point["mode"]) == (fw.CancelIntent(1),)

    boundaries = [dict(steps=k, batch=b, delay=d, mode=m)
                  for k in (1, 2) for b in (False, True) for d in (0., 1.25)
                  for m in ("maker", "mixed")]
    return {"pause-trigger": dict(formula=legal, reference=actual, points=tests),
            "pause-cancel": dict(formula=cancel_possible, reference=requested, points=boundaries)}


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    for mode, pairs in cases.items():
        for i in (-1,0,1):
            for side in (-1,1):
                for age in (4,6,7,8):
                    for cross in (-1,0,1):
                        pairs.append(test_book(i,side,age,cross))
        view, env = test_book(0,1,6)
        old = fw.Instruction(-1,"post_only",102,1,good_through=60.)
        ticket = fw.KnownOrder(1, 24., old, 1, "live")
        for due in (None,44.):
            pending = view._replace(orders=(ticket._replace(cancel_due=due),))
            pairs.append((pending,env))
            pairs.append((fw.PortfolioObservation(view.time, {"P1": pending}, (), (), None),env))

        def observe(state, market, role):
            cases[role].append((state, market))
            return policy(state, market, role)
        for name in fw.PRESET_ROWS:
            market = fw.market_preset(name)
            fw.perpetual_path_call(market, mode, observe, 24*market.decision, 5172000)
    return cases


def profile_definitions():
    """Shared ledger and timing conventions with signs and orders on the sweep law."""
    definitions = {}
    for mode in fw.MODE_NAMES:
        setup = {"maker": "u=1, w_D=y, G=2.875", "taker": "u=0, w_D=1, G=1.93",
                 "mixed": "u=1, w_D=1, G=1.93"}[mode]
        capacity = {"maker": "No increment on one-lot demand.",
                    "taker": "The second increment is x(2U+c)/96, +Θ(x) per second.",
                    "mixed": "The second increment is +Θ(xb) per second as x↓0 at fixed h,p,r,c. For h=p=1 this is +Θ(x²)."}[mode]
        rows = {
            "Edge rate": ("Λ′(0). In §6, m/16=[(1−P)a₀+Pa₁]/16 with "+setup+".",
                          "At fixed positive turnover and other inputs, +Θ(c*−c) below the ticket break "
                          "and −Θ(c−c*) above it.", "numeric"),
            "Sources of edge": ("Signed fill z at L earns z(mid−L)+z(S−mid)−|z|f. Add zΔS on a joint mark, "
                                "q₋ΔS on held shares, funding, rewards and messages.",
                                "In §6 concession +Θ((1−P)b+Pd) per visit at fixed net prices, ticket cost −Θ(c E N). "
                                "Repeat revaluation −3(1−x)uPhp/2 net. On P1 fees −Θ(f times volume) for a charge, "
                                "positive for rebates. Signed carry Θ(z₀P₀|F(basis)|) per held lot at settlement. "
                                "Common reward grows with maker pool share. No transfers.", "numeric"),
            "Variance rate": ("Λ″(0). V/16 in §6, V=E[(Z−m+Δv)²]+PJ².",
                              "At fixed arrival law and P>0, +Θ(PJ²) for a large independent move J.", "numeric"),
            "Sharpe rate": ("Λ′(0)/√Λ″(0). In §6 use m/(4√V).",
                            "Sign m and Θ(|m|/(J√P)) as J grows away from zero edge.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³. The J² coefficient of 16c₃ is A₃ in §8.",
                                 "For A₃≠0, sign A₃ and Θ(16A₃²/(P³J²)) at large J.", "numeric"),
            "Kurtosis time": ("c₄/c₂². The J⁴ coefficient of 16c₄ is A₄=3P(1−P)(2−D)/D−2P.",
                              "For A₄≠0 the large-J limit is 16A₄/P², sign A₄ and Θ(|A₄|/P²).", "numeric"),
            "Terminal loss exponent": ("−min_{θ≤0} Λ(θ) for regular strict loss.",
                                       "For m>0, ι∼m²/(32PJ²), +Θ(J⁻²) at fixed demand. Zero for typical loss.", "numeric"),
            "Drawdown exponent": ("Root Λ(−R*)=0 for buffer breach and stationary current drawdown "
                                  "on the fitted observation grid.",
                                  "For m>0, R*∼2m/(PJ²), +Θ(J⁻²). Zero at negative drift.", "numeric"),
            "Tail class": ("Both fixed-date physical tails have unbounded support and all finite exponential moments. "
                           "The §6 visit has bounded gains.",
                           "At either ROI date under operating credit −log Pr(±Y_T>awz₀)=+Θ_T(a log a) as a grows.", "exact"),
            "Inventory": ("Second-hour residence law, RMS=√E q², |q|≤z₀. Relaxation −H_F/log|r₂| on the cycle.",
                          "Service boundary RMS +Θ(z₀√P). At small F, relaxation +Θ(16/F) s. "
                          "A flat start with no entry stays flat.", "numeric"),
            "Capital": ("C=m_init P₀ z₀ with operating credit for variation.",
                        "+Θ(m_init P₀ z₀), equal for the three modes.", "exact"),
            "Capacity": ("Let dₙ=μₙ−μₙ₋₁, μ₀=0. Base left and right elasticities 1 and d₂/μ₁ if μ₁≠0.",
                         "Right sign follows d₂/μ₁ and order Θ(|d₂/μ₁|) off zeros. No marginal gain above "
                         "two lots. In §6, "+capacity, "numeric"),
            "Latency class": ("Supremum of profitable decision intervals Δ at fixed market and message clocks.",
                              ("On the six continuous isolated books μ is +Θ(wz₀/Δ) along the mesh from baseline. "
                               if mode == "taker" else "") +
                              "Positive of order Θ(Δ*) for a finite upper break Δ*. Largest verified positive point "
                              "is a lower bound.", "numeric"),
            "Time per event": ("Update the last sweep or one order. At decision check age and at most two sides.",
                               "+Θ(1) per delivered event at fixed precision.", "exact"),
            "Memory": ("Signed inventory, sweep sign and source time, two order records in the venue snapshot.",
                       "+Θ(1) words independently of the number of older sweeps.", "exact"),
            "Offline cost": ("Set the cooldown, concession and lot count.",
                             "+Θ(1) initialization. No policy solver. Verification is separate.", "exact"),
        }
        for label, horizon in (("Decision","Δ"), ("Relaxation","τ_rel")):
            rows[label+"-horizon convexity"] = (
                "Over "+horizon+" regress y=ΔW on 1,x=ΔS,x². Residualize each power against the other columns. "
                "β=Cov(y,r₁)/Var(r₁), Γ=2Cov(y,r₂)/Var(r₂).",
                "For regular standardized moments, signs follow residual correlations ρⱼ. "
                "|β|=Θ(|ρ₁| SD(y)/SD(x)), |Γ|=Θ(|ρ₂| SD(y)/Var(x)).", "numeric")
        for label, days in (("One-day",1), ("Thirty-day",30)):
            rows[label+" ROI"] = (
                f"At T={days}×86400 s use e₀ᵀ∏Mⱼ(θ/C)1 for finite cumulants and inversion. "
                "Strict loss, lower quantiles and signed worst 5% with fractional atoms.",
                "At long T and regular positive drift, mean +Θ(μT/C), SD +Θ(√(c₂T)/C), "
                "skew ∼sgn(T₃)√(|T₃|/T), excess ∼T₄/T off zeros. From mean, Q01,Q05,ES05 "
                "−Θ(SD), Q95,Q99 +Θ(SD), Q50 o(SD). Loss exp(−ιT+o(T)), tending to one at negative drift.", "numeric")
        for label, axis, direct in (
                ("Volatility","diffusion σ with jumps fixed","Held diffusion gain has zero mean and variance rate +Θ(σ² E q²)."),
                ("Toxicity","adverse move at fixed arrival and size law","New-lot markout −Θ(move times informed shares/s) at fixed fills."),
                ("Flow","arrival intercept with reach fixed","An extra lot at positive net concession g adds +Θ(g z₀) before selection."),
                ("Fee","both fees shifted by (s−1)f_T","On a fixed execution cell the slope is −f_T times shares/s."),
                ("Interval","Δ with expiry at effect plus 2Δ","At delivered age equal to the pause, permitted opening size can jump by +Θ(z₀).")):
            rows[label+" sensitivity"] = (
                "Vary "+axis+". Use paired ±⅛ and ±¼ changes to estimate x∂ₓμ/μ and bracket opposite signs.",
                direct+(" The grid misses narrow pre-inactivity losses on Toxic flow and Rebate venue (§8)."
                        if mode == "taker" and label == "Fee" else "") +
                " Repricing, sweeps and holdings can reverse the total sign. At a smooth simple zero x*≠0 "
                "elasticity ∼x/(x−x*) of order Θ(|x*|/|x−x*|).", "numeric")
        definitions[mode] = rows
    return definitions


def pause_gain_claims():
    def reference(point):
        env = fw.market_preset(point["market"])
        step, w, lot = env.snapshot_interval, env.half_spread, env.grid.lot

        def counts(rate):
            return [math.exp(-rate)*rate**n/math.factorial(n) for n in range(40)]

        # Count opportunities with no reach and independently compose sign flips.
        flow = env.hit_intercept*math.exp(env.kappa*w)
        miss = 1-math.exp(-2*env.kappa*w)
        silent = math.fsum(p*miss**n for n,p in enumerate(counts(flow*step)))
        probabilities = counts(step*env.reference_laws()["basis_flip"])
        even, odd = math.fsum(probabilities[::2]), math.fsum(probabilities[1::2])
        change = 2*even*odd
        both = (even*even + odd*odd)**2
        v = env.sigma**2 + env.news_rate*env.news_move**2
        for k, mass in env.size_law:
            v += 2*flow*mass*env.informed_chance(k)*env.informed_move**2
        cost = v*step/(math.hypot(w/2, math.sqrt(2*step*v))+w/2)
        capture = abs(env.dislocation)-env.taker_fee-env.grid.tick/2
        paid = lot*(both*capture/2 - (1-both)*cost) - env.new_cost
        debit = (env.funding_cash(-lot,w)+env.funding_cash(lot,-w))/2
        return (silent*change)**2*paid - debit*step/(env.funding_period*2*odd)

    return {"pause-income": dict(formula=lambda p: pause_gain_floor(fw.market_preset(p["market"])),
                                 reference=reference,
                                 points=[dict(market=name) for name,e in fw.profile_markets().items()
                                         if name != "Common" and not e.batch_interval])}


def verification_cases():
    evaluations = {mode: {
        name: dict(PauseProfile(env, mode, policy).experiment(), supplement=supplemental_cells)
        for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    claims = {**trigger_claims(), **frontier_claims(), **capacity_claims(),
              **shock_claims(), **preference_claims(), **pause_gain_claims()}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims)


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)

