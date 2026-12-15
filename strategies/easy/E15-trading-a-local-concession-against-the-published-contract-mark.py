"""E15. Require local executable displacement on both legs of a P1 trade."""

from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


BAND = Fraction(3, 8)
ENTRY = Fraction(1, 4)


_ratio = fw._band_number


def policy(state, env, mode, *, band=BAND, entry=ENTRY, clip=1):
    """Act on at most one side. A pending fill or a stale publication blocks both."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if (not fw._band_input(band) or not fw._band_input(entry) or min(band, entry) <= 0
            or type(clip) is not int or clip < 1):
        raise ValueError("positive finite band, displacement and integer clip required")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    image = fw.current_band_image(view, env)
    if image is None:
        return ()
    touch = image.touch

    def quantities(q, cap, snapshot):
        grid = env.grid
        relative = (_ratio(image.perp_mark) - _ratio(grid.price_origin)) / _ratio(grid.tick)
        gap = _ratio(entry) * (touch.ask - touch.bid) if not q else 0
        lots = min(clip, cap)
        return (lots if q <= 0 and relative >= touch.ask + gap else 0,
                lots if q >= 0 and relative <= touch.bid - gap else 0)

    orders = fw.fixed_band_orders(view, env, mode, 1, band, quantities)
    if view.inventory:
        orders = tuple(replace(order, reduce_only=True) for order in orders)
    return tuple(fw.RoutedIntent("P1", order) for order in orders) if routed else orders


def inventory_trace(env, mode, algorithm, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, algorithm, horizon, seed, cap_lots=1,
                              sample_interval=sample_interval)


def intervention_panel(env, mode, algorithm):
    return fw.PerpetualInterventions(env, mode, algorithm, lambda n: partial(policy, clip=n),
                                     base_lots=1, ceiling=1, seed=34150000,
                                     fee_cutoff=fw.taker_fee_ceiling(env, float(BAND)))


class ConcessionProfile(fw.InventoryProfile):
    """Fresh account, then signed lots and the two physical price offsets."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, 1)
        self.balance_spot = env.name in ("Toxic flow", "Jump-prone")
        self.extended = (env.name, mode) == ("Toxic flow", "maker")

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        def histories(seeds, interval):
            args = (env, mode, algorithm, 2*env.funding_period)
            if physical_batch is not None:
                return physical_batch(inventory_trace, *args, seeds, sample_interval=interval)
            return [inventory_trace(*args, seed, sample_interval=interval) for seed in seeds]

        rows = histories(range(815001, 815025), env.decision)
        if self.extended:
            # Both fitted clocks and residence use all histories. Only the
            # original records sample every decision for the local regression.
            rows.extend(histories(range(10155000, 10155208), 12*env.decision))
        return rows

    def fitted(self, env, mode, algorithm, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, algorithm, step, seed, sample_interval=step)
                   for seed in range(9350000, 9350512)]
        return self.from_samples(records, opening, algorithm)

    def from_samples(self, records, opening, algorithm):
        fine = self.project(records, opening, algorithm, split=("basis", "dislocation"),
                            regression_seed=9650000, calibrate=self.balance_spot)
        # Resolve the interior loss probability at both dates. The other
        # laws use the finite log bounds for a remote tail.
        bins = 131072 if (self.env.name, self.mode) == ("Toxic flow", "maker") else 8192
        for options in self.options["roi_options"].values():
            options["max_fourier_bins"] = bins
        return fine

    def fit_pair(self, env, mode, algorithm, *, physical_batch=None):
        records = self.load_histories(env, mode, algorithm, physical_batch)
        coarse, errors = fw.measured_cycles(env, records, self.capital, calibrate=self.balance_spot)
        self.bounds.update(errors)
        return coarse, self.fitted(env, mode, algorithm, records)

    def experiment(self):
        env = self.env
        incidence = sum(p*env.informed_chance(k) for k, p in env.size_law)
        flow = 2*env.hit_intercept*math.exp(env.kappa*env.half_spread)*incidence
        v = env.sigma**2 + env.news_rate*env.news_move**2 + flow*env.informed_move**2
        unit = env.grid.lot*max(env.half_spread, math.sqrt(v*env.decision))

        def trial(horizon, seed, paths):
            scale = unit*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="flat P1 before first image, no orders",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")

        cycle, short, hour = ((11157000, 11158000, 11159000) if self.extended else
                              (9550000, 9450000, 845001))
        return self.projection_experiment(trial(env.funding_period, cycle, 24),
                                          trial(12*env.decision, short, 128),
                                          trial(env.funding_period, hour, 24))


def supplement_limits(cells):
    cells.update({"Time per event": "≤2 gap tests, ≤1 order and role decision",
                  "Memory": "1 signed lot balance, ≤1 pending order, 1 dated touch and mark",
                  "Offline cost": "3 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def fixed_maker_ticks(env, mode):
    """The six refreshed, isolated books support the fixed-order fee calculation."""
    return mode == "maker" and env.name != "Common" and not env.batch_interval


def maker_fee_cell(env, profile):
    """Local fee sensitivity using executed volume on the full fitted clock."""
    w, tick = env.half_spread, env.grid.tick
    gap = max(0., abs(env.dislocation) - w - tick/2)
    stop = 1 + (gap + tick - float(BAND)*w - env.maker_fee)/env.taker_fee
    if stop <= 1 or not env.maker_fee:
        raise ValueError("baseline must be inside the one-tick retreat range with identifiable volume")
    volume = -profile["channels"]["fees"]/env.maker_fee
    slope = -env.taker_fee*volume
    edge = profile["edge"]
    if slope >= 0:
        raise ArithmeticError("expected positive passive volume on the fitted book")
    root = 1 - edge/slope
    elasticity = fw.number(slope/edge) if edge else "undefined"
    limit = f"0 ≤ s < s_max, s_max ≈ {fw.number(stop)}"
    crossing = f"break at s ≈ {fw.number(root)}" if 0 <= root < stop else "no break in range"
    return (f"full fit E {elasticity}, slope {fw.number(slope)} currency/s per scale unit, "
            f"{crossing} for {limit} (§8)")


def supplemental_cells(env, mode, algorithm, profile):
    cells = supplement_limits(intervention_panel(env, mode, algorithm).run())
    if fixed_maker_ticks(env, mode):
        cells["Fee sensitivity"] = maker_fee_cell(env, profile) + " · matched windows " + cells["Fee sensitivity"]
    return cells


def prepare_jobs(jobs, pool):
    """Run the extended fit's physical paths in seed order on the existing pool."""
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, algorithm, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        if task == "core":
            env = fw.market_preset(name)
            case = ConcessionProfile(env, mode, policy)
            if case.extended:
                job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    together = fixed_maker_ticks(env, mode)
    if task == "interventions":
        # A fee calculation using full-clock volume belongs to the core fit.
        return mode, name, {} if together else supplemental_cells(env, mode, policy, None)
    case = ConcessionProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        extra = supplemental_cells(env, mode, policy, value) if together else {}
        value = {**fw.core_cells(case.kernel, value), **extra}
    return mode, name, value


def visit_statistics(mode, deep, at_mark, followup, jump=3, cost=.125):
    """Closed-form rewards conditional on a flat or occupied departure."""
    gaps, followup, cost = fw.concession_terms(mode, deep, at_mark, followup, jump, cost)
    # Use the actual ledger charge, retaining exact arithmetic through centering.
    cost = Fraction(cost)
    # For each row total changes, expected net receipts, second moment,
    # net receipts on fills alone and ticket count before a mark shock.
    def row(held):
        change = cash = square = filled = messages = 0
        for gap, mass in gaps:
            if not held and not gap:
                continue
            if held:
                mass /= 2
            if gap == 4 and mode != "maker":
                f, a = 1, Fraction(29, 8)
            elif mode != "taker":
                f, a = followup, gap+Fraction(7, 8)
            else:
                continue
            messages += mass
            change += mass*f
            cash += mass*(f*a-cost)
            square += mass*(f*(a-cost)**2+(1-f)*cost**2)
            filled += mass*f*(a-cost)
        return change, cash, square, filled, messages

    u, g0, s0, l0, n0 = row(False)
    v, g1, s1, l1, n1 = row(True)
    d = u+v
    h = u/d
    m = (1-h)*g0+h*g1
    z = (g0-g1)/d
    variance = ((1-h)*s0+h*s1-m*m + z*z*2*h*v
                - 2*z*((1-h)*l0-h*l1) + h*jump**2)
    cross = (1-h)*(l0-(m+z)*u) - h*(l1-(m-z)*v)
    # For the cross-cumulant use the occupied destination. In the
    # held row its centered expectation equals minus that on exits.
    third = 3*cross/d
    fourth = 3*h*(1-h)*(2-d)/d-2*h
    return dict(mean=float(m), variance=float(variance),
                sharpe=float(m)/math.sqrt(variance) if variance else None,
                rms=math.sqrt(h), relaxation=-1/math.log1p(-v),
                tickets=float((1-h)*n0+h*n1), third=float(third), fourth=float(fourth),
                loss=float(m*m/(2*h)), breach=float(2*m/h))


def claims():
    @lru_cache(None)
    def kernel(mode, deep, at_mark, followup, jump, cost, clip=1):
        return fw.concession_service(partial(policy, clip=clip), mode, deep, at_mark,
                                     followup, jump=jump, cost=cost)

    def formula(point):
        name = point.pop("metric")
        return visit_statistics(**point)[name]

    @lru_cache(None)
    def shock_coefficients(base):
        # Joint long-run covariance of pre-shock cash and ending occupancy
        # on all three signed states. Center before converting to floats.
        P, A = base._paid_series(1)
        solve = base._block_inverse(P)
        pi = solve[0]
        held = np.array([int(q != 0) for q in base.inventory], dtype=object)
        cash = A.sum(axis=1)
        m, h = pi @ cash, pi @ held
        u = solve @ (cash - m)
        v = solve @ (P @ held - h)
        # A already includes transition mass. Occupancy is fixed given j.
        gain = A + P * (u - u[:, None] - m)
        exposure = held - h + v - v[:, None]
        cross = pi @ (gain * exposure).sum(axis=1)
        risk = pi @ (P * exposure**2).sum(axis=1)
        return {"third": float(3*cross), "fourth": float(3*risk - 2*h)}

    def reference(point):
        name = point.pop("metric")
        if name == "tickets":
            # The message charge never controls admission in this experiment.
            return -kernel(**dict(point, cost=1)).mean_channels()["messages"]
        if name in ("third", "fourth"):
            return shock_coefficients(kernel(**dict(point, jump=0)))[name]
        law = kernel(**point)
        if name == "rms":
            return law.inventory_stats()["rms"]
        if name == "relaxation":
            return law.relaxation()
        if name in ("loss", "breach"):
            key = "loss_rate" if name == "loss" else "drawdown_rate"
            def scaled(j):
                return j*j*kernel(**dict(point, jump=j)).exponents()[key]
            return (4*scaled(512)-scaled(256))/3
        mu, var = law.cumulants(2)
        if name == "sharpe":
            return mu/math.sqrt(var) if var else None
        return mu if name == "mean" else var

    inputs = [dict(mode=m, deep=x, at_mark=y, followup=p, jump=j, cost=c)
              for m in fw.MODE_NAMES for x, y, p, j, c in
              ((.5, .2, .01, 3, .125), (.5, .2, .5, 3, .125), (.5, .2, .95, 3, .125),
               (.25, .125, .15, 1, .03125), (.6, .25, .75, 5, .125), (.375, .5, .8, 2, .25))]
    checks = {}
    for label, metrics in (("frontier", ("mean", "variance", "sharpe", "rms", "relaxation", "tickets")),
                           ("shocks", ("third", "fourth")), ("tails", ("loss", "breach"))):
        points = [dict(a, metric=k) for a in inputs for k in metrics
                  if label != "tails" or visit_statistics(**a)["mean"] > 0]
        checks[label] = dict(formula=formula, reference=reference, points=points)
    checks["frontier"]["points"].extend(dict(a, metric="tickets", cost=0) for a in inputs)
    # The maker mean and cubic term cancel at 10/277. The fourth-power
    # term cancels at 300/533. Both roots lie between representable inputs.
    for root in (10/277, 300/533):
        for p in (math.nextafter(root, 0.), root, math.nextafter(root, 1.)):
            test = dict(mode="maker", deep=.5, at_mark=.2, followup=p, jump=3, cost=.125)
            checks["frontier"]["points"].extend(dict(test, metric=k) for k in ("mean", "sharpe"))
            checks["shocks"]["points"].extend(dict(test, metric=k) for k in ("third", "fourth"))
    checks["capacity"] = dict(points=inputs,
                              formula=lambda pt: visit_statistics(**pt)["mean"],
                              reference=lambda pt: kernel(**pt, clip=2).cumulants(1)[0])

    def gap_mass(point):
        x, y, p = (Fraction(str(point[key])) for key in ("deep", "at_mark", "followup"))
        return float((1-x-y)*p)

    def paid_mass(point):
        law = kernel(**point)
        basis = law.reward[:, law.labels.index("fair_value_basis")]
        return math.fsum(law.weight[(law.source == 1) & (basis == 3)])

    checks["gap-mass"] = dict(formula=gap_mass, reference=paid_mass, points=[
        dict(mode=m, deep=x, at_mark=y, followup=p, jump=3, cost=.125)
        for m in ("maker", "mixed") for x, y, p in
        ((.7, .3, .5), (.8, .2, 1.), (.9, .1, .4), (.5, .2, .55),
         (math.nextafter(.7, 0.), .3, .5), (.9, math.nextafter(.1, 0.), .7))])
    checks["break-even"] = dict(formula=formula, reference=reference, points=[
        dict(mode="taker", deep=x, at_mark=0., followup=.5, jump=j, cost=c, metric=k)
        for x in (.125, .5, .9) for c in (3.625, math.nextafter(3.625, 0.),
                                          math.nextafter(3.625, math.inf))
        for j in (0, 1, 3, 7, 13) for k in ("mean", "variance", "sharpe")
        if k != "sharpe" or j or c != 3.625])

    def risk(point):
        c = .5 if point["mode"] == "maker" else 2.75
        return math.exp(c/8)*(1-point["p"]+point["p"]*math.exp(-point["D"]/4))

    def replay(point):
        def terminal(side, reversal):
            out = fw.displaced_pair(policy, point["mode"], side, point["D"], reversal)
            if out["position"] or len(out["fills"]) != 2:
                raise ArithmeticError("a distinct opening and replacement are required")
            return math.exp(-out["gain"]/8)
        return math.fsum(w*terminal(e, r)/2 for e in (-1, 1)
                         for r, w in ((True, 1-point["p"]), (False, point["p"])))

    checks["preference"] = dict(formula=risk, reference=replay, points=[
        dict(mode=m, D=d, p=p) for m in fw.MODE_NAMES for d in (6, 7, 8) for p in (.87, .88, .90)])
    return checks


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    def record(state, env, mode):
        cases[mode].append((state, env))
        return policy(state, env, mode)

    for m in fw.MODE_NAMES:
        for env in fw.profile_markets().values():
            fw.perpetual_path_call(env, m, record, 32*env.decision, 5150000)
        fw.concession_service(record, m, .5, .2, .5)
        fw.displaced_pair(record, m, 1, 6, True)
    return cases


def profile_definitions():
    definitions = {}
    for mode in fw.MODE_NAMES:
        cadence = {"maker": "u=(1−y)p, v=p/2",
                   "taker": "u=x, v=x/2",
                   "mixed": "u=x+(1−x−y)p, v=[x+(1−x)p]/2"}[mode]
        rows = {
            "Edge rate": ("μ=Λ′(0). On §6 visits m=(vg₀+ug₁)/(u+v), "+cadence+".",
                          "At fixed opportunities, positive below ticket break c*, negative above, "
                          "Θ(|c*−c|) around it.", "numeric"),
            "Sources of edge": ("Signed trade z pays z(mid−P)+z(S−mid)−|z|f. Add fill markout zΔS, "
                                "old position q₋ΔS, actual funding and rewards, subtract messages.",
                                "Visits earn +Θ(hv) from each leg at fixed prices and −Θ(cN) from tickets. "
                                "Preset concessions have signed Θ(volume × mean signed gap). Pay −Θ(f × volume) "
                                "for positive fees, reverse for rebates. Adverse jumps −Θ(informed filled volume "
                                "× jump), carry signed Θ(z₀P₀|F|) per held cutoff, rewards +Θ(pool share) at "
                                "fixed pool. Old mark exposure has either sign. Zero transfers.", "numeric"),
            "Variance rate": ("Λ″(0). Visit V=E[R²]+hJ².",
                              "At fixed positive occupancy, +Θ(J²) as terminal shock J increases.", "numeric"),
            "Sharpe rate": ("μ/√c₂. Visit m/√V.", "Sign m, Θ(|m|/J) as J grows for nonzero m.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³. Visit c₃=c₃(0)+B₃J².",
                                 "Sign B₃ and Θ(J⁻²) for B₃≠0. Otherwise sign c₃(0), Θ(J⁻⁶) or zero.", "numeric"),
            "Kurtosis time": ("c₄/c₂². Visit B₄=3h(1−h)(2−d)/d−2h multiplies J⁴ in c₄.",
                              "Limit B₄/h², signed Θ(1) off zero. Otherwise first nonzero J² or constant "
                              "term gives sign and Θ(J⁻²) or Θ(J⁻⁴), or identically zero.", "numeric"),
            "Terminal loss exponent": ("−min over θ≤0 of Λ(θ) in a regular loss regime.",
                                       "Positive m gives ι∼m²/(2hJ²), +Θ(J⁻²). Zero for negative m.", "numeric"),
            "Drawdown exponent": ("Positive R* with Λ(−R*)=0 for regular ruin from the initial level.",
                                  "Positive m gives R*∼2m/(hJ²), +Θ(J⁻²). Zero for negative m.", "numeric"),
            "Tail class": ("Physical P1 gain has every finite tilt. See the reachable terminal lot in §8.",
                           "Each sign at fixed day or month T has −log Pr(±Y_T>bz₀w)=+Θ_T(b log b) as b grows.",
                           "exact"),
            "Inventory": ("Physical residence law, RMS √E q², bound z₀, cycle relaxation −H_F/log|r₂|. "
                          "Visit endpoints have masses h/2,1−h,h/2.",
                          "Endpoint RMS +Θ(z₀√h), bound +Θ(z₀). Visit relaxation −1/log(1−v)=+Θ(1/v) "
                          "seconds for v↓0.", "numeric"),
            "Capital": ("C=m_init P₀z₀ on P1 under operating credit.", "+Θ(m_init P₀z₀) at one lot.", "exact"),
            "Capacity": ("μ₀=0, μₙ=μ₁ for all n≥1. Left/right elasticities 1/0 for μ₁≠0.",
                         "First marginal signed Θ(|μ₁|) off zero. Every further lot has exactly zero marginal.",
                         "numeric"),
            "Latency class": ("Supremum of Δ with positive net μ at fixed publication, flow and effect clocks.",
                              "Positive Θ(Δ*) at a finite last break Δ*. Per-second order count O(1/Δ), "
                              "+Θ(1/Δ) for nonvanishing acceptance per decision.", "numeric"),
            "Time per event": ("Test the two opposing distances and one protected order.",
                               "+Θ(1) for fixed-precision inputs.", "exact"),
            "Memory": ("Confirmed lots and one order besides the snapshot.",
                       "+Θ(1) words for arbitrary trading duration.", "exact"),
            "Offline cost": ("Choose entry fraction, net band and clip.",
                             "+Θ(1) scalar setup, no control solve.", "exact"),
        }
        for label, horizon in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                "Over "+horizon+" write Y=ΔW, X=ΔS and rⱼ for Xʲ residualized against the remaining "
                "columns of (1,X,X²). β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "For regular standardized moments, signs follow ρⱼ=Corr(Y,rⱼ), |β|=Θ(|ρ₁| SD(Y)/SD(X)), "
                "|Γ|=Θ(|ρ₂| SD(Y)/Var(X)) away from zero.", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Invert e₀ᵀ∏Mⱼ(θ/C)1 starting flat. Strict loss, lower quantiles, "
                "signed bottom 5% with fractional mass at the cutoff.",
                "Along regular long horizons mean ∼μT/C, SD +Θ(√(c₂T)/C), skew ∼sgn(T₃)√(|T₃|/T), "
                "excess ∼T₄/T off zeros. Q01,Q05 and ES05 differ from mean by −Θ(SD), Q95,Q99 by "
                "+Θ(SD), median by o(SD). Loss exp(−ιT+o(T)) at positive edge, tends to one at negative edge.",
                "numeric")
        for label, axis, effect in (
                ("Volatility", "diffusion σ", "Carried diffusion variance +Θ(σ² E q²), zero direct drift."),
                ("Toxicity", "informed jump", "Fresh markout −Θ(jump × informed filled volume/s)."),
                ("Flow", "arrival intensity", "At fixed positive net gap g, +Θ(gz₀) per extra fill."),
                ("Fee", "both charges by (s−1)f_T", "Fixed-execution slope −f_T × volume/s."),
                ("Interval", "decision time step", "Requested post lifetime +Θ(Δ) from effect.")):
            rows[label+" sensitivity"] = (
                "Vary "+axis+". Estimate x∂ₓμ/μ by paired ±⅛ and ±¼ moves. Bracket opposing edge signs.",
                effect+" Total response includes changes of execution and can have either sign. At a simple "
                "smooth break x*>0 elasticity ∼x/(x−x*), magnitude Θ(x*/|x−x*|).", "numeric")
        definitions[mode] = rows
    return definitions


def verification_cases():
    evaluations = {m: {name: dict(ConcessionProfile(env, m, policy).experiment(), supplement=supplemental_cells)
                       for name, env in fw.profile_markets().items()} for m in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
