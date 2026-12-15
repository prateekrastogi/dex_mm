"""E06. Size a firm quote against two displayed exit levels after one disappears."""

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
class ExitTerms:
    """Hard position and ticket limits in lots, concessions in half-spreads."""
    cap_lots: int = 2
    base_lots: int = 2
    band_ratio: float = .5
    exit_ratio: float = 5.

    def __post_init__(self):
        if any(type(k) is not int or k < 1 for k in (self.cap_lots, self.base_lots)):
            raise ValueError("position and ticket limits must be positive integers")
        if not 0 < self.band_ratio < self.exit_ratio < math.inf:
            raise ValueError("require a positive half-band and a wider finite exit allowance")


DEFAULT_TERMS = ExitTerms()


def covered_lots(levels, side, threshold):
    """Stress a validated one- or two-level prefix on the exit side."""
    if len(levels) == 1:
        return 0
    (first, a), (second, b) = levels
    # Remove the larger raw quantity, removing the better tick on a tie.
    tick, lots = (first, a) if a < b else (second, b)
    return lots if side*(tick-threshold) >= 0 else 0


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """Use the delivered P1 index, confirmed lots and an owner-free book."""
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    if not isinstance(view, fw.PathObservation):
        return ()

    def quantities(i, cap, book):
        image = book.image
        depth = image.best_two_levels()
        if depth is None:
            return 0, 0
        center = Fraction(str(image.oracle))
        allowance = Fraction(str(terms.exit_ratio)) * Fraction(str(env.half_spread))
        fee = env.trading_fee("taker")
        sizes = []
        for side, levels in zip((1, -1), depth):
            threshold = env.grid.fee_bound(-side, center - side*allowance, fee)
            cover = min(cap, covered_lots(levels, side, threshold))
            sizes.append(min(terms.base_lots, max(0, cover - side*i)))
        return sizes

    orders = fw.fixed_band_orders(view, env, mode, terms.cap_lots, terms.band_ratio,
                                  quantities, use_oracle=True)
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
        base_lots=DEFAULT_TERMS.base_lots, ceiling=2*cap, seed=34060000, fee_cutoff=cutoff)


def position_key(env, mode):
    """Pool the rare one-lot IOC endpoints with the cap of the same sign."""
    if mode != "taker":
        return float
    bound = min(DEFAULT_TERMS.cap_lots*env.grid.lot, env.size_benchmark)
    return lambda q: math.copysign(bound, q) if q else 0.



class ExitProfile(fw.InventoryProfile):
    """A distinct opening phase, then inventory, basis and dislocation sign."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, DEFAULT_TERMS.cap_lots)

    def load_histories(self, env, mode, policy):
        return [inventory_trace(env, mode, policy, 2*env.funding_period, s)
                for s in range(806001, 806025)]

    def fitted(self, env, mode, policy, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, policy, step, s, sample_interval=step)
                   for s in range(9260000, 9260512)]
        return self.from_samples(records, opening, policy)

    def from_samples(self, records, opening, policy):
        # Refine both dates where the loss falls within the inversion range.
        both_dates = self.mode == "maker" and self.env.name in ("Jump-prone", "Slow block")
        first_day = both_dates or (self.mode == "mixed" and self.env.name == "Slow block")
        fine = self.project(records, opening, policy, split=("basis", "dislocation"),
                            regression_seed=9560000, position_key=position_key(self.env, self.mode),
                            refine_loss=first_day)
        if both_dates:
            self.options["roi_options"][30]["max_fourier_bins"] = 131072
        return fine

    def balance_hours(self):
        # The raw hourly resampling law failed both Toxic mixed holdouts.
        # Retain the physical cash and match the two predictable exposure moments.
        return self.env.name == "Toxic flow" and self.mode == "mixed"

    def fit_pair(self, env, mode, policy):
        records = self.load_histories(env, mode, policy)
        coarse, uncertainty = fw.measured_cycles(env, records, self.capital,
                                                 calibrate=self.balance_hours())
        self.bounds.update(uncertainty)
        return coarse, self.fitted(env, mode, policy, records)

    def experiment(self):
        env = self.env
        # A one-book scale defines test arguments even for Common and Slow.
        incidence = sum(p*env.informed_chance(k) for k, p in env.size_law)
        flow = 2*env.hit_intercept*math.exp(env.kappa*env.half_spread)*incidence
        v = env.sigma**2 + env.news_rate*env.news_move**2 + flow*env.informed_move**2
        unit = env.grid.lot * max(env.half_spread, math.sqrt(v*env.decision))

        def trial(horizon, seed, paths):
            scale = unit*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="empty flat P1 account before first delivered book",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")
        cycle_seed = 9660000 if self.balance_hours() else 9460000
        return self.projection_experiment(trial(env.funding_period, cycle_seed, 24),
                                          trial(12*env.decision, 9360000, 128),
                                          trial(env.funding_period, 836001, 24))


def opening_fee_scale(env):
    """Last possible taker opening, accounting for both price tests (§8)."""
    w = env.half_spread
    lo = 1 + DEFAULT_TERMS.band_ratio
    hi = DEFAULT_TERMS.exit_ratio - 1
    mid = (lo + hi)/2
    gap = min(abs(abs(env.dislocation)/w + b - mid) for b in (-1, 1))
    return ((hi - lo)/2 - max(0., gap - env.grid.tick/(2*w))) * w/env.taker_fee


def supplement_limits(cells, env, mode):
    if mode == "taker" and env.name != "Common" and not env.batch_interval:
        cutoff = opening_fee_scale(env)
        cells["Fee sensitivity"] += (f" · joint entry and exit s_open≈{fw.number(cutoff)}"
                                     " · positive for 0≤s<s_open, idle for s≥s_open (§8)")
        cells["Latency class"] = "min, no finite upper break on mesh at fixed delays (§8)"
    cells.update({"Time per event": "≤2 surviving-price tests, ≤2 mode-order evaluations",
                  "Memory": "1 signed balance, ≤2 unresolved tickets, 2 levels per side",
                  "Offline cost": "4 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return supplement_limits(intervention_panel(env, mode, actual_policy).run(), env, mode)


def evaluate_inventory_case(job):
    mode, name, task = job
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = ExitProfile(env, mode, policy)
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value



PASSIVE_CAPTURE = 2 - Fraction(.03)
AGGRESSIVE_CAPTURE = 2 - Fraction(.07)


def visit_terms(mode, p, r):
    """Success mass F, conditional per-lot concession mean g and variance S."""
    p, r = Fraction(p), Fraction(r)
    if mode == "maker":
        F = 1-p+p*r
        t = p*r/F
        return F, PASSIVE_CAPTURE+t, t*(1-t)
    if mode == "taker":
        return p, AGGRESSIVE_CAPTURE, 0
    difference = PASSIVE_CAPTURE-AGGRESSIVE_CAPTURE
    return Fraction(1), PASSIVE_CAPTURE-difference*p, difference**2*p*(1-p)


def visit_rates(mode, p, r, J, c):
    """Closed forms at equal weights on both depth shapes."""
    F, g, S = visit_terms(mode, p, r)
    c = Fraction(c)
    if mode == "taker":
        mu = F*(12*g-7*c)/10
        residual = F*(1168*g*g-1296*c*g+378*c*c)/500 - mu*mu
    else:
        mu = (6*F*g-7*c)/5
        residual = (F*((292-180*F)*g*g+275*S-10*c*g)-48*c*g+(28/F-10)*c*c)/125
    return mu, residual+2*J*J


def frontier_claims():
    @lru_cache(None)
    def measured(mode, h, p, r, J, c):
        # Rational branch masses retain each fee and ticket until the final sum.
        kernel = fw.exit_depth_service(policy, mode, Fraction(h), Fraction(p), Fraction(r), J, c)
        mu, v = kernel.cumulants(2)
        stats = kernel.inventory_stats()
        return mu, stats["rms"], stats["relaxation_seconds"], v, mu/math.sqrt(v)

    def formula(point):
        mode = point["mode"]
        h, p, r, c = (Fraction(point[k]) for k in ("h", "p", "r", "c"))
        F, g, _ = visit_terms(mode, p, r)
        live = (2-h*h)/(3-h)
        mu = (4-2*h)/(3-h)*F*g - (p if mode == "taker" else 2)*live*c
        values = [mu, math.sqrt((8-6*h)/(3-h)), -1/math.log1p(-F/2)]
        if h == .5:
            net, v = visit_rates(mode, p, r, point["J"], c)
            values.extend((v, net/math.sqrt(v)))
        return values[point["metric"]]

    def reference(point):
        metric = point.pop("metric")
        return measured(**point)[metric]

    checks = [dict(mode=mode, h=h, p=p, r=r, J=J, c=c, metric=k)
              for h,p,r,J,c in ((.5,.5,.99,3,.03), (.5,.5,.1,3,.03), (.5,.999,.1,3,.03),
                                (.5,.75,.5,2,.1), (.5,.99,0.,1,.07), (.5,.875,1.,6,0.),
                                (.125,.2,0.,2,.15), (.4,.75,.5,1,.03), (.9,.9,1.,4,.12))
              for mode in fw.MODE_NAMES for k in range(5 if h == .5 else 3)]
    for p, r in ((.125, 0.), (.5, .5), (.875, 1.)):
        for mode in fw.MODE_NAMES:
            F, g, _ = visit_terms(mode, p, r)
            cut = float(12*F*g/(7*F if mode == "taker" else 14))
            for c in (math.nextafter(cut, 0.), cut, math.nextafter(cut, math.inf)):
                checks.append(dict(mode=mode, h=.5, p=p, r=r, J=3, c=c, metric=0))
    return {"exit-frontier": dict(formula=formula, reference=reference, points=checks)}


def capacity_claims():
    def formula(point):
        mode, p, n, c = (point[k] for k in ("mode", "p", "n", "c"))
        p, c = Fraction(p), Fraction(c)
        F, g, _ = visit_terms(mode, p, point["r"])
        A = F*g
        if mode == "taker":
            first = 3*p*(g-c)/4
            third = p*(4*g+c)/55
        else:
            first = 3*(A-2*c)/4
            third = 0 if mode == "maker" else p*(AGGRESSIVE_CAPTURE+(2*c-A)/5)/(10+p)
        if n == 1:
            return first
        second = visit_rates(mode, p, point["r"], 3, c)[0]
        return second if n == 2 else second+third

    def reference(point):
        alternative = partial(policy, terms=replace(DEFAULT_TERMS, base_lots=point["n"]))
        kernel = fw.exit_depth_service(alternative, point["mode"], .5, point["p"], point["r"],
                                       cost=point["c"])
        return kernel.cumulants(1)[0]

    tests = [dict(mode=m, p=p, r=r, c=c, n=n)
             for p,r,c in ((.5,.5,.03), (.125,0.,.07), (.75,.8,.03), (.99,.003,.03), (.995,1.,.01))
             for m in fw.MODE_NAMES for n in range(1,5)]
    return {"exit-capacity": dict(formula=formula, reference=reference, points=tests)}


def shock_claims():
    def formula(point):
        mode, p, r = point["mode"], point["p"], point["r"]
        F, g, S = visit_terms(mode, p, r)
        c = .03
        mu, _ = visit_rates(mode, p, r, 1, c)
        cubic = -12*(mu+(0. if mode == "taker" else F*c))/(5*F)
        quartic = 2*(48-55*F)/(5*F)
        if mode == "taker":
            lower = 12*(608*g*g-776*c*g+243*c*c)/625
        else:
            lower = (87552*g*g-100560*c*g+7475*c*c-79200*S)/7500
        return (cubic, quartic, mu*mu/4, mu, lower)[point["metric"]]

    @lru_cache(None)
    def measured(mode, p, r, critical):
        def service(J):
            return fw.exit_depth_service(policy, mode, .5, p, r, J)
        k1, k2, k3 = (service(j).cumulants(4) for j in (1, 2, 3))
        if critical:
            return {4: (k3[3]-k1[3])/8}
        cubic = (k2[2]-k1[2])/3
        quartic = ((k3[3]-k2[3])/5-(k2[3]-k1[3])/3)/8

        def scaled(J):
            exps = service(J).exponents()
            return J*J*np.array((exps["loss_rate"], exps["drawdown_rate"]))
        return (cubic, quartic, *((4*scaled(256)-scaled(128))/3))

    def reference(point):
        k = point["metric"]
        return measured(point["mode"], point["p"], point["r"], k == 4)[k]

    tests = [dict(mode=m, p=p, r=r, metric=i) for m in fw.MODE_NAMES
             for p,r in ((.5,.99), (.75,.2), (.875,.5)) for i in range(4)]
    tests.extend(dict(mode=m, p=48/55 if m == "taker" else 7/(55*(1-r)), r=r, metric=4)
                 for m in ("maker", "taker") for r in (.125, .5, .75))
    return {"exit-shocks": dict(formula=formula, reference=reference, points=tests)}


def preference_claims():
    def formula(point):
        h, c, gamma = point["concentration"], point["cost"], point["gamma"]
        def risk(r, n):
            return math.exp(-gamma*n)*(1+(math.cosh(gamma*n*r)-1)/r**2)
        if point["metric"] == 0:
            return math.exp(2*gamma*c/1.97)*((1-h)*risk(1,2)+h*risk(4,1))
        return min((1-h)*min(1.,risk(1,n))+h*min(1.,risk(4,n)) for n in range(3))

    measured = lru_cache(None)(fw.exit_depth_risk)
    def reference(point):
        k = point.pop("metric")
        return measured(policy, **point)[k]

    tests = [dict(mode=m, concentration=h, gamma=gamma, cost=c, metric=i)
             for m in ("maker","mixed") for h in (.1,.5,.9)
             for gamma,c in ((.6,.001), (.5,.01), (.65,0.)) for i in (0, 1)]
    return {"exit-preference": dict(formula=formula, reference=reference, points=tests)}



def exit_observation(env, i, bid, ask, center=100.):
    """Synthetic delivered depth in execution order, no owner commitment."""
    now = 20*env.decision
    source = now-env.observation_delay
    account = fw.PrivateAccountImage(source, 500., False, False, 0, 0., 0.,
                                     env.trading_fee("maker"), env.trading_fee("taker"),
                                     None, env.max_messages, now+env.message_window)
    touch = fw.Touch(bid[0][0], ask[0][0], bid[0][1], ask[0][1])
    image = fw.MarketImage(source, touch, None, None, center, center, bid, ask, (), account=account)
    return fw.PathObservation(now, image, i*env.grid.lot, (), (), (), ())


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    env = replace(fw._inventory_service_market(), size_benchmark=2.)
    for i in range(-2,3):
        for bid, ask in ((96,104), (93,98), (102,107)):
            for a,b in ((3,1), (2,2), (1,3)):
                view = exit_observation(env, i, ((bid,a), (bid-1,b)), ((ask,a), (ask+1,b)))
                for mode in fw.MODE_NAMES:
                    cases[mode].append((view, env))
    for mode in fw.MODE_NAMES:
        acc = view.image.account
        tests = [view._replace(orders=(fw.KnownOrder(1, view.time-1, None, 1, "pending"),)),
                 view._replace(image=view.image._replace(own_displayed=((2, 1, bid, 1),)))]
        for account in (None, acc._replace(stopped=True), acc._replace(message_slots=0),
                        acc._replace(message_slots=1)):
            tests.append(view._replace(image=view.image._replace(account=account)))
        cases[mode].extend((fw.PortfolioObservation(view.time, {"P1": x}, (), (), None), env)
                           for x in tests)
        def observe(state, market, role):
            cases[role].append((state, market))
            return policy(state, market, role)
        for name in fw.PRESET_ROWS:
            market = fw.market_preset(name)
            fw.perpetual_path_call(market, mode, observe, 24*market.decision, 5162000)
    return cases


def size_claims():
    """Enumerate feasible tickets and every partial fill independently of the clipping rule."""
    env = replace(fw._inventory_service_market(), size_benchmark=2.)

    def maximum(point):
        i, side, n = point["i"], point["side"], point["n"]
        a, b = point["depth"]
        # Express the two exit prices as adverse distances from the index.
        d = point["distance"]
        cover = 0
        for lots, level, rank in ((a,d,0), (b,d+1,1)):
            removed = 0 if a >= b else 1
            if rank != removed and level+.07 <= 10:
                cover += lots
        bound = max(i*side, min(cover, 2))
        return max(x for x in range(n+1) if all(side*i+y <= bound for y in range(x+1)))

    def actual(point):
        a, b = point["depth"]
        d = point["distance"]
        # Published levels may use unsigned feed integers. The sell-side
        # tick difference is negative even when both ticks are positive.
        tick = np.uint8 if point["unsigned"] else int
        view = exit_observation(env, point["i"], ((tick(100-d),a), (tick(99-d),b)),
                                ((tick(100+d),a), (tick(101+d),b)))
        orders = policy(view, env, "maker", terms=ExitTerms(base_lots=point["n"]))
        return sum(env.grid.lot_count(o.size) for o in orders if o.side == point["side"])

    tests = [dict(i=q, side=e, n=n, distance=d, depth=depth, unsigned=unsigned)
             for q in range(-2,3) for e in (-1,1) for n in range(1,6)
             for d in (4,8,9,10) for depth in ((2,2), (3,1), (1,3), (3,3))
             for unsigned in (False, True)]
    return {"exit-size": dict(formula=maximum, reference=actual, points=tests)}



def profile_definitions():
    """Expressions and orders on the service law, evaluated cells on the physical markets."""
    results = {}
    for mode in fw.MODE_NAMES:
        taker = mode == "taker"
        terms = {"maker": "F=1−p+pr, g=1.97+pr/F.",
                 "taker": "F=p, g=1.93.",
                 "mixed": "F=1, g=1.97−.04p."}[mode]
        edge = "(12Fg−7pc)/10" if taker else "(6Fg−7c)/5"
        debit = "−.7pc" if taker else "−1.4c"
        skew = "μ" if taker else "μ+Fc"
        rows = {
            "Edge rate": ("μ=Λ′(0) on the paid ledger. At h=.5 in §6, μ="+edge+". "+terms,
                          "At fixed F>0 the signed rate is Θ(|c*−c|), positive below the message break c*.",
                          "numeric"),
            "Sources of edge": ("Signed shares x at P earn x(m−P) spread and x(S−m) basis, less |x|f. "
                                "Add xΔS on a joint move, q₋ΔS on old holdings, funding, rewards and messages.",
                                "In §6, 1.2F lots/s. Concession +Θ(F), positive fees −Θ(F f), rebates reverse the sign. "
                                "Mean shock zero and tickets "+debit+" per visit. On P1 carry is signed Θ(z₀P₀|F(b)|) "
                                "per held lot at settlement. Common pays in proportion to maker score share. No transfers.","numeric"),
            "Variance rate": ("c₂=Λ″(0). In §6, V=E[(Z−μ+Δv)²]+2J².",
                              "+Θ(J²) as J grows at fixed F>0. The post-fill second moment supplies the factor 2.","numeric"),
            "Sharpe rate": ("μ/√c₂, equal to μ/√V on the service.",
                            "Sign μ and Θ(|μ|/J) at large J."+
                            (" At fixed J≥1 and 12g>7c, +Θ(p) as p↓0." if taker else ""),"numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³ with c₃=Λ‴(0). The J² coefficient in c₃ is −12("+skew+")/(5F).",
                                 "For positive μ, −Θ(J⁻²). J²T₃ tends to −18("+skew+")²/(25F²).","numeric"),
            "Kurtosis time": ("c₄/c₂² with c₄=Λ⁽⁴⁾(0). At large J the limit is (48−55F)/(10F).",
                              "Sign(48−55F) and Θ(|48−55F|/F) at fixed F≠48/55. "+
                              ("Mixed always has F=1." if mode == "mixed" else
                               "At equality with c=.03 the order is +Θ(J⁻²)."),"numeric"),
            "Terminal loss exponent": ("ι=−min_{θ≤0}Λ(θ) for regular downside.",
                                        "At positive μ, ι∼μ²/(4J²), hence +Θ(J⁻²). Zero for typical loss at negative drift.","numeric"),
            "Drawdown exponent": ("Positive root Λ(−R*)=0 for starting-buffer breach and regular stationary current drawdown. "
                                  "Fitted laws monitor projection endpoints.",
                                  "For μ>0, R*∼μ/J², hence +Θ(J⁻²). Zero at negative operating drift.","numeric"),
            "Tail class": ("Fixed-date P1 gain has unbounded support in both directions and all exponential moments. "
                           "The finite visit law has bounded increments.",
                           "Under operating credit, −log Pr(±Y_T>xwz₀)=+Θ_T(x log x) for either physical tail as x grows.","exact"),
            "Inventory": ("Time law from second-hour residence, RMS=√E q², |q|≤Hz₀. Relaxation −H_F/log|r₂| on the fitted cycle.",
                          "Service RMS=z₀√[(8−6h)/(3−h)]=+Θ(z₀). Relaxation −1/log(1−F/2)=+Θ(1/F) s. "
                          "At F=0 a flat start stays flat.","numeric"),
            "Capital": ("C=m_init P₀ H z₀ initial margin. Operating credit covers variation.",
                        "+Θ(m_init P₀ H z₀) on either side.","exact"),
            "Capacity": ("Let dₙ=μₙ−μₙ₋₁ for requested lots n=1…4. Base elasticities are 2d₂/μ₂ and 2d₃/μ₂ if μ₂≠0.",
                         "One-sided sign follows d/μ₂, magnitude Θ(|d/μ₂|). The largest possible ticket is 2H lots, "
                         "so the marginal gain vanishes above 2H even with ample incoming demand. "+
                         ("In §6 gain plateaus at two lots." if mode == "maker" else
                          "In §6 the third-lot gain is +Θ(p) and larger clips add zero."),"numeric"),
            "Latency class": ("Supremum of profitable decision intervals holding the other clocks fixed. "
                              "A supported grid point gives a lower bound.",
                              ("On the six continuous isolated markets μ is +Θ(wz₀/Δ) along the mesh from baseline. "
                               if taker else "") + "At a finite last crossing Δ*, +Θ(Δ*). The grid gives a lower bound.","numeric"),
            "Time per event": ("Inspect the first two levels per side and reconcile the outstanding pair.",
                               "+Θ(1) with fixed precision and ticket count.","exact"),
            "Memory": ("Confirmed quantity, unresolved pair and fixed snapshot prefix.",
                       "+Θ(1) words, independent of displayed lot counts.","exact"),
            "Offline cost": ("Read the two size limits and two band ratios.",
                             "+Θ(1) initialization, no optimization. Profile verification is separate.","exact"),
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
                ("Fee","s shifting both tariffs by (s−1)f_T","On unchanged execution cells slope equals −f_T times executed shares/s. The exit test adds steps."),
                ("Interval","Δ, keeping good-through at effect plus Δ","Dilation of all service clocks gives μ∝1/Δ. Varying Δ alone changes eligibility.")):
            rows[label+" sensitivity"] = (
                "Scale "+axis+". Estimate x∂ₓμ/μ with paired ±⅛ and ±¼ differences, bracketing supported sign changes.",
                direct+(" On the six continuous isolated books the joint fee ceiling gives a linear approach to zero from below in s."
                        if taker and label == "Fee" else "")+
                " Inventory and orders can reverse total signs. At a smooth simple zero x*≠0 the signed "
                "elasticity is asymptotic to x/(x−x*) of order Θ(|x*|/|x−x*|).","numeric")
        results[mode] = rows
    return results


def opening_claims():
    markets = {name: env for name, env in fw.profile_markets().items()
               if name != "Common" and not env.batch_interval}

    def reference(point):
        # Search for positive length in currency units, at both basis signs.
        env = markets[point["market"]]
        w = env.half_spread
        tick = env.grid.tick
        low, high = 0., DEFAULT_TERMS.exit_ratio*w
        for _ in range(60):
            fee = (low + high)/2
            entry = (1 + DEFAULT_TERMS.band_ratio)*w + fee
            exit_limit = (DEFAULT_TERMS.exit_ratio - 1)*w - fee
            if any(max(entry, center - tick/2) < min(exit_limit, center + tick/2)
                   for center in (abs(env.dislocation) - w, abs(env.dislocation) + w)):
                low = fee
            else:
                high = fee
        return low/env.taker_fee

    return {"exit-opening": dict(formula=lambda p: opening_fee_scale(markets[p["market"]]),
                                 reference=reference, points=[dict(market=n) for n in markets])}


def verification_cases():
    evaluations = {mode: {
        name: dict(ExitProfile(env, mode, policy).experiment(), supplement=supplemental_cells)
        for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    claims = {**size_claims(), **frontier_claims(), **capacity_claims(),
              **shock_claims(), **preference_claims(), **opening_claims()}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims)


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions)
