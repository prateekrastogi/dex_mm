"""E16. Size a P1 order by the cash risk of the remaining position at a fixed price."""

from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


CAP = 2
CLIP = 2
BAND = Fraction(3, 8)
BUDGET = Fraction(3, 4)


def allowance(marks, width, budget):
    """Largest whole position up to CAP satisfying the one-publication RMS budget."""
    if (not fw._band_input(width) or not fw._band_input(budget) or min(width, budget) <= 0
            or not isinstance(marks, (tuple, list)) or len(marks) != 3
            or not all(map(fw._band_input, marks))):
        raise ValueError("require three finite marks, positive half-spread and positive budget")
    a, b, c = map(fw._band_number, marks)
    twice_moment = (b-a)**2 + (c-b)**2
    threshold = 2*(fw._band_number(width)*fw._band_number(budget))**2
    return 2 if 4*twice_moment <= threshold else int(twice_moment <= threshold)


def policy(state, env, mode, *, clip=CLIP, band=BAND, budget=BUDGET):
    """Reconcile old orders first. An inherited excess may only move toward flat."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if (type(clip) is not int or clip < 1 or not fw._band_input(band) or not fw._band_input(budget)
            or min(band, budget) <= 0):
        raise ValueError("require a positive integer clip, positive band and risk budget")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    image = fw.current_band_image(view, env, history=2)
    if (image is None or not isinstance(view.prior_marks, tuple)
            or len(view.prior_marks) != 2 or not all(map(fw._band_input, view.prior_marks))):
        return ()
    k = allowance((*view.prior_marks, image.perp_mark), env.half_spread, budget)

    def quantities(i, cap, snapshot):
        limit = min(cap, k)
        if abs(i) > limit:
            limit = 0
        return tuple(min(clip, max(0, limit-e*i)) for e in (1, -1))

    orders = fw.fixed_band_orders(view, env, mode, CAP, band, quantities)
    if orders and abs(fw._band_number(view.inventory)) > k*fw._band_number(env.grid.lot):
        orders = tuple(replace(order, reduce_only=True) for order in orders)
    return tuple(fw.RoutedIntent("P1", order) for order in orders) if routed else orders


def inventory_trace(env, mode, algorithm, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, algorithm, horizon, seed, cap_lots=CAP,
                              sample_interval=sample_interval)


def intervention_panel(env, mode, algorithm):
    return fw.PerpetualInterventions(env, mode, algorithm, lambda n: partial(policy, clip=n),
                                     base_lots=CLIP, ceiling=2*CAP, seed=34160000,
                                     fee_cutoff=fw.taker_fee_ceiling(env, float(BAND)))


def pair_cumulants(mode, x, p, cost):
    """Cash rates for the two-visit service. Each conditional pair has two equal masses."""
    x, p, cost = fw.variance_terms(mode, x, p, cost)
    unit = Fraction(15, 8)
    q = cost/unit
    w, a, s, b, t = {
        "maker": (x*(1-p), 3-3*q, 1, -4*q, 0),
        "taker": (x, 0, 0, 1-2*q, Fraction(1, 3)),
        "mixed": (x, 3-3*q, 1, 1-3*q, Fraction(1, 3))}[mode]
    d, h, u = b-a, t*t-s*s, w*(1-w)
    rates = (unit*(a+w*d)/2,
            unit**2*(s*s+w*h+u*d*d)/2,
            unit**3*u*d*((1-2*w)*d*d+3*h)/2,
            unit**4*(u*((1-6*u)*d**4+6*(1-2*w)*d*d*h+3*h*h)-2*((1-w)*s**4+w*t**4))/2)
    return tuple(map(float, rates))


def size_claims():
    def diffusion(point):
        z = (float(BUDGET)/point["sd"])**2
        return (math.exp(-z), math.exp(-z/4)-math.exp(-z), -math.expm1(-z/4))[point["lots"]]

    def integrated(point):
        env = fw.market_preset("Large-tick")
        env = replace(env, hit_intercept=0., news_rate=0., reversion=0.,
                      sigma=point["sd"]*env.half_spread/math.sqrt(env.snapshot_interval))
        return fw.variance_window_law(env, BUDGET)[point["lots"]]

    def prescribed(point):
        i, a = point["i"], point["a"]
        def feasible(n):
            after = i+point["side"]*n
            if abs(i)*a > 3:
                return min(i, 0) <= after <= max(i, 0)
            return abs(after) <= 2 and abs(after)*a <= 3
        return max(n for n in range(point["clip"]+1) if feasible(n))

    def decided(point):
        i, side, clip = (point[k] for k in ("i", "side", "clip"))
        sizes = []
        def capture(view, env, mode):
            view = view._replace(inventory=env.grid.units(abs(i))*(1 if i >= 0 else -1))
            orders = policy(view, env, mode, clip=clip)
            sizes.append(sum(env.grid.lot_count(o.size) for o in orders if o.side == side))
            # Only the decision is checked here. Do not send against a different account.
            return ()
        fw.variance_customer(capture, "maker", point["a"], 1, 0.)
        return sizes[0]

    return {"diffusion": dict(formula=diffusion, reference=integrated, points=[
        dict(sd=s, lots=k) for s in (.05, .075, .125, .15, .25, .5, .75, 1.) for k in (0, 1, 2)]),
            "allowance": dict(formula=prescribed, reference=decided, points=[
        dict(i=i, side=side, clip=n, a=a) for i in range(-2, 3) for side in (-1, 1)
        for n in (1, 2, 3, 4, 5) for a in (0., 1., 1.5, 1.50001, 3., 3.00001)])}


def pair_claims():
    @lru_cache(None)
    def replay(mode, x, p, cost):
        return fw.variance_service(policy, mode, x, p, cost=cost)

    def formula(point):
        order = point.pop("order")
        return pair_cumulants(**point)[order-1]

    def reference(point):
        order = point.pop("order")
        return replay(**point).cumulants(4)[order-1]

    def limits(point):
        x, p, cost = point["x"], point["p"], point["cost"]
        a, d = 15/4-3*cost, 4*cost
        H = -math.log(x*(1-p))
        if point["key"] == "drawdown_rate":
            return H/d
        t = math.log(a/(2*d))/(a+d)
        return (H*a/(a+d)-math.log(math.exp(d*t)+.5*math.exp(-a*t)))/2

    def tilted(point):
        key = point.pop("key")
        return replay("maker", **point).exponents()[key]

    points = [dict(mode=m, x=x, p=p, cost=c, order=n) for m in fw.MODE_NAMES for n in range(1, 5)
              for x, p, c in ((.1, .6, .125), (.6, .6, .125), (.85, .6, .125),
                              (.375, .597, .375), (.3, .75, .25), (.9, .125, .5))]
    rare = [(1.e-8, p, c) for c in (.125, .25, .375) for p in (.3, .6, .9)]
    rare.extend(((1., 1.e-18, .125), (math.nextafter(1., 0.), .5, .125)))
    points.extend(dict(mode=m, x=x, p=p, cost=c, order=n) for m in fw.MODE_NAMES
                  for x, p, c in rare for n in range(1, 5))
    for mode, x, p, c, order in (("mixed", .75, .9, .9375, 1), ("maker", .5, .9, 1.7520491803278688, 1),
                                  ("taker", .75, .9, .9375, 1), ("mixed", 1/6, .25, .125, 3)):
        for value in (c, math.nextafter(c, 0.), math.nextafter(c, math.inf)):
            points.append(dict(mode=mode, x=x, p=p, cost=value, order=order))
    return {"pairs": dict(formula=formula, reference=reference, points=points),
            "rare-miss": dict(formula=limits, reference=tilted, points=[
                dict(x=1.e-8, p=p, cost=c, key=k) for c in (.125, .25, .375)
                for p in (.3, .6, .9) for k in ("loss_rate", "drawdown_rate")])}


def preference_claims():
    def closed(point):
        g, gamma, p = 2-point["maker"], point["gamma"], point["quiet"]
        def loss(n, j):
            return math.exp(-gamma*n*g)*math.cosh(gamma*n*j)
        if point["mode"] == "fixed":
            return min(p*min(1., loss(n, 1))+(1-p)*min(1., loss(n, 3)) for n in (1, 2))
        return math.exp(2*gamma*point["cost"])*(p*loss(2, 1)+(1-p)*loss(1, 3))

    @lru_cache(None)
    def risk(maker, gamma, cost, a, mode, lots):
        def orders(view, env, role):
            if mode != "fixed":
                return policy(view, env, role)
            return tuple(fw.QuoteIntent(e, 100-1.5*e, lots) for e in (-1, 1)) if lots else ()
        branch = "maker" if mode == "fixed" else mode
        gains = [fw.variance_customer(orders, branch, s*a, t, j*a, cost=cost, maker=maker)["gain"]
                 for s in (-1, 1) for t in (-1, 1) for j in (-1, 1)]
        return math.fsum(math.exp(-gamma*y) for y in gains)/len(gains)

    def replay(point):
        mode = point["mode"]
        def outcome(n, a):
            return risk(point["maker"], point["gamma"], 0. if mode == "fixed" else point["cost"],
                        a, mode, n)
        weights = ((1, point["quiet"]), (3, 1-point["quiet"]))
        if mode == "fixed":
            return min(sum(w*min(outcome(0, a), outcome(n, a)) for a, w in weights) for n in (1, 2))
        return sum(w*outcome(None, a) for a, w in weights)

    return {"preference": dict(formula=closed, reference=replay, points=[
        dict(quiet=p, gamma=g, maker=m, cost=c, mode=role) for role in ("maker", "mixed", "fixed")
        for p in (.25, .5, .75) for g, m, c in ((3/8, 1/8, 1/64), (11/32, 1/16, 0.), (13/32, 3/16, 1/32))])}


def claims():
    return {**size_claims(), **pair_claims(), **preference_claims()}


class VarianceProfile(fw.InventoryProfile):
    """Signed positions, basis and dislocation on the shared perpetual calendar."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, CAP)
        self.calibrate = env.name in ("Toxic flow", "Jump-prone")
        self.extra_cycles = (env.name, mode) == ("Slow block", "taker")
        self.extended = (env.name, mode) == ("Jump-prone", "maker")
        # Sparse one-lot IOC states cannot support separate moment constraints
        # by basis sign. Keep the actual basis gain and cutoff in every path.
        self.split = (("dislocation",) if (env.name, mode) == ("Jump-prone", "taker")
                      else ("basis", "dislocation"))
        # A wider contour resolves the near-zero fourth cumulant in Calm.
        self.contour_scale = 1. if env.name == "Calm small-tick" else .55

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        def histories(seeds, interval):
            args = (env, mode, algorithm, 2*env.funding_period)
            if physical_batch is not None:
                return physical_batch(inventory_trace, *args, seeds, sample_interval=interval)
            return [inventory_trace(*args, seed, sample_interval=interval) for seed in seeds]

        count = 192 if self.extra_cycles else 24
        rows = histories(range(816001, 816001+count), env.decision)
        if self.extended:
            # Extra histories retain both projection clocks and residence.
            # The one-decision regression uses only the fully sampled paths.
            rows.extend(histories(range(10165000, 10165744), 12*env.decision))
        return rows

    def fitted(self, env, mode, algorithm, records):
        step = 12*env.decision
        openings = [inventory_trace(env, mode, algorithm, step, seed, sample_interval=step)
                    for seed in range(9360000, 9360512)]
        return self.from_samples(records, openings, algorithm)

    def from_samples(self, records, openings, algorithm):
        kernel = self.project(records, openings, algorithm, split=self.split,
                              regression_seed=9660000, calibrate=self.calibrate,
                              contour_scale=self.contour_scale)
        for options in self.options["roi_options"].values():
            options["max_fourier_bins"] = 8192
        if self.mode != "taker" and self.env.name in ("Slow block", "Jump-prone"):
            self.options["roi_options"][1]["max_fourier_bins"] = 65536
        return kernel

    def fit_pair(self, env, mode, algorithm, *, physical_batch=None):
        histories = self.load_histories(env, mode, algorithm, physical_batch)
        cycles = histories
        rebate_maker = (env.name, mode) == ("Rebate venue", "maker")
        if rebate_maker or (mode == "mixed" and env.name in ("Calm small-tick", "Jump-prone")):
            # Only the independent hourly check needs more whole cycles.
            # The published 12-step fit and its opening paths stay fixed.
            period = env.funding_period
            cycles = histories + [
                inventory_trace(env, mode, algorithm, 2*period, seed, sample_interval=period)
                for seed in range(816025, 816193)]
        coarse, errors = fw.measured_cycles(env, cycles, self.capital,
                                           calibrate=self.calibrate or rebate_maker)
        self.bounds.update(errors)
        return coarse, self.fitted(env, mode, algorithm, histories)

    def experiment(self):
        env = self.env
        incidence = sum(p*env.informed_chance(k) for k, p in env.size_law)
        rate = 2*env.hit_intercept*math.exp(env.kappa*env.half_spread)*incidence
        variance = env.sigma**2 + env.news_rate*env.news_move**2 + rate*env.informed_move**2
        scale = self.cap_lots*env.grid.lot*max(env.half_spread, math.sqrt(variance*env.decision))

        def trial(seconds, seed, paths):
            unit = scale*math.sqrt(seconds/env.decision)
            return dict(initial=0, starting_state="flat P1, no tickets, no delivered mark history",
                        horizon_seconds=seconds, paths=paths, seed=seed,
                        tilts=tuple(x/unit for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")

        # All three validation cohorts change after a revision of the fitted law.
        if self.extended:
            short, cycle, full = 11661000, 11662000, 11663000
        elif (env.name, self.mode) == ("Rebate venue", "maker"):
            short, cycle, full = 11861000, 11862000, 11863000
        elif (env.name, self.mode) == ("Calm small-tick", "mixed"):
            short, cycle, full = 11961000, 11962000, 11963000
        elif (env.name, self.mode) == ("Jump-prone", "mixed"):
            short, cycle, full = 12061000, 12062000, 12063000
        elif self.extra_cycles:
            short, cycle, full = 11461000, 11462000, 11463000
        else:
            short, cycle, full = 9460000, 9560000, 846001
        return self.projection_experiment(trial(env.funding_period, cycle, 24),
                                          trial(12*env.decision, short, 128),
                                          trial(env.funding_period, full, 24))


def supplemental_cells(env, mode, algorithm, profile):
    values = intervention_panel(env, mode, algorithm).run()
    values.update({"Time per event": "2 squared changes, ≤2 role decisions and ≤2 orders",
                   "Memory": "2 previous marks and 1 lot balance, ≤2 outstanding tickets",
                   "Offline cost": "4 parameters, 0 fitted coefficients and 0 control solves"})
    return values


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    def record(state, env, mode):
        cases[mode].append((state, env))
        return policy(state, env, mode)

    for mode in fw.MODE_NAMES:
        for env in fw.profile_markets().values():
            fw.perpetual_path_call(env, mode, record, 48*env.decision, 5150000)
        fw.variance_service(record, mode, .5, .6)
        for a in (0., 1.5, 3., 3.125):
            fw.variance_customer(record, mode, a, 1, a)
    return cases


def prepare_jobs(jobs, pool):
    """Share the existing pool across the extended fit's independent histories."""
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, algorithm, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        if task == "core":
            env = fw.market_preset(name)
            case = VarianceProfile(env, mode, policy)
            if case.extended:
                job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = VarianceProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    return mode, name, fw.core_cells(case.kernel, value) if task == "core" else value


def profile_definitions():
    """Scale on the two-visit market at rare displacement. Evaluate the eight physical presets."""
    result = {}
    for mode in fw.MODE_NAMES:
        taking = mode == "taker"
        m, v, active = {
            "maker": ("(3+r)y−4r", "y[1+(1−y)(3+r)²]", "y"),
            "taker": ("x(1−2r)", "x/9+x(1−x)(1−2r)²", "x"),
            "mixed": ("3−2x−3r", "1−8x/9+4x(1−x)", "1")}[mode]
        rows = {
            "Edge rate": ("μ=Λ′(0). In §6 μ=bM/2, M="+m+".",
                          "+Θ(bx) as x↓0." if taking else "+Θ(b) as x↓0.", "numeric"),
            "Sources of edge": ("Signed z earns z(mid−P)+z(S−mid)−|z|f plus simultaneous zΔS. "
                                "Add q₋ΔS on old lots, funding and rewards, subtract ticket charges.",
                                "On active pairs +Θ(b) gross per lot after both fills and mark, −Θ(c) per ticket. "
                                "On P1 signed concession Θ(volume × mean signed gap), −Θ(f × volume) for fees "
                                "with reversed rebate sign, −Θ(adverse jump × informed filled volume), either "
                                "sign on old holdings, signed Θ(z₀P₀|F|) funding per eligible lot and "
                                "+Θ(score share) at fixed pool. No transfers.", "numeric"),
            "Variance rate": ("c₂=Λ″(0). Pair rate b²V/2, V="+v+".",
                              "+Θ(b²x) as x↓0." if taking else "+Θ(b²) as x↓0.", "numeric"),
            "Sharpe rate": ("μ/√c₂. Pair M/√(2V) when V>0.",
                            "+Θ(√x) as x↓0." if taking else "+Θ(1) as x↓0.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³ with c₃ from §8.",
                                 "+Θ(1/x) as x↓0." if taking else "−Θ(x²) as x↓0.", "numeric"),
            "Kurtosis time": ("c₄/c₂² with c₄ from §8.",
                              "+Θ(1/x) as x↓0." if taking else "−Θ(1), tends to −4 s as x↓0.", "numeric"),
            "Terminal loss exponent": ("−min over θ≤0 of Λ(θ) for regular downside.",
                                       "Zero at negative drift. "+("Pair ι∼aH/[2(a+d)], +Θ(log(1/x))."
                                       if mode == "maker" else "Strict loss impossible at complete pair boundaries "
                                       "in §8. At regular P1 weak positive drift, +Θ(μ²/c₂)."), "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 for regular capital breach at monitoring endpoints.",
                                  "Zero at negative drift. "+("Pair R*∼H/d, +Θ(log(1/x)/d)."
                                  if mode == "maker" else "No pair-end drawdown in §8. At regular P1 weak "
                                  "positive drift, +Θ(μ/c₂)."), "numeric"),
            "Tail class": ("P1 has unbounded gain on both sides and all finite exponential moments.",
                           "At either ROI horizon −log Pr(±Y_T>u w z₀)=+Θ_T(u log u) as u grows.", "exact"),
            "Inventory": ("Physical residence law, RMS=√E q², bound 2z₀ and phase relaxation −H_F/log|r₂|. "
                          "Pair calendar RMS z₀√(5A/4), A="+active+".",
                          ("Pair RMS +Θ(z₀√x)." if taking else "Pair RMS +Θ(z₀).") +
                          " At fixed cycle length, relaxation +Θ(H_F/(1−|r₂|)) as |r₂|↑1.", "numeric"),
            "Capital": ("C=2m_init P₀z₀ on P1 with operating credit.", "+Θ(m_init P₀z₀).", "exact"),
            "Capacity": ("dₙ=μₙ−μₙ₋₁ from μ₀=0 at clip zero. Left/right elasticities 2d₂/μ₂, 2d₃/μ₂.",
                         "Signed Θ(|dₙ/μ₂|) where nonzero. Increasing clip cannot change orders after four "
                         "lots, so dₙ=0 for n≥5.", "numeric"),
            "Latency class": ("Supremum of profitable Δ with publication and effect clocks fixed.",
                              "A positive observation bounds Δ* below. Ticket rate +Θ(1/Δ) at a fixed "
                              "positive submission probability, ≤2/Δ throughout.", "numeric"),
            "Time per event": ("Two differences and two integer allowance tests, ≤2 protected orders.",
                               "+Θ(1) at fixed input precision.", "exact"),
            "Memory": ("One signed balance and two lagged marks besides the current image and live tickets.",
                       "+Θ(1) words over arbitrary duration.", "exact"),
            "Offline cost": ("Initialize cap, clip, band and risk allowance.",
                             "+Θ(1) scalar setup with no policy solve.", "exact"),
        }
        for label, h in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                "At "+h+" let Y=ΔW, X=ΔS, rⱼ the residual of Xʲ on the other columns of (1,X,X²). "
                "β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "Signs of ρⱼ=Corr(Y,rⱼ). With nonsingular stable standardized moments and nonzero correlations, "
                "|β|=Θ(|ρ₁| SD(Y)/SD(X)), |Γ|=Θ(|ρ₂| SD(Y)/Var(X)).", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Invert e₀ᵀ∏Mⱼ(θ/C)1 from flat. Use finite log derivatives, strict loss, "
                "lower quantiles and the signed worst 5% with fractional cutoff mass.",
                "Over long horizons mean ∼μT/C, SD +Θ(√(c₂T)/C), skew ∼sgn(T₃)√(|T₃|/T), "
                "excess ∼T₄/T off zeros. Relative to mean Q01,Q05,ES05 are −Θ(SD), Q95,Q99 +Θ(SD), "
                "median o(SD). Loss exp(−ιT+o(T)) at regular positive drift, tends to one at negative drift.",
                "numeric")
        for label, axis, direct in (
                ("Volatility", "diffusion σ", "At fixed exposure diffusion risk +Θ(σ² E q²). "
                 "A proportional move of the two increments can remove a whole lot at a budget boundary."),
                ("Toxicity", "informed jump", "Fresh adverse mark −Θ(jump × informed volume/s)."),
                ("Flow", "arrival intercept", "At fixed positive net gap g an extra filled lot pays +Θ(gz₀)."),
                ("Fee", "both fees by (s−1)f_T", "Slope −f_T × volume/s while ticks and executions stay fixed."),
                ("Interval", "decision spacing Δ", "Requested live time +Θ(Δ), variance window stays two publications.")):
            rows[label+" sensitivity"] = (
                "Vary "+axis+". Estimate s∂ₛμ/μ by paired ±⅛ and ±¼ changes. Bracket supported changes of sign.",
                direct+" Repricing and changed exposure allow either total sign. At a smooth simple break s*>0, "
                "elasticity ∼s/(s−s*) with magnitude Θ(s*/|s−s*|).", "numeric")
        result[mode] = rows
    return result


def verification_cases():
    evaluations = {m: {name: dict(VarianceProfile(env, m, policy).experiment(), supplement=supplemental_cells)
                       for name, env in fw.profile_markets().items()} for m in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
