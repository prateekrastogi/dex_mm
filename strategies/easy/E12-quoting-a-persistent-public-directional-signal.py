"""E12. Shift a fixed concession by the directional return remaining after order effect."""

from fractions import Fraction
from functools import lru_cache, partial
import math
from numbers import Integral, Real
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _finite(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


def policy(state, env, mode, *, horizon=2., clip=1):
    """P1 only. A stale flag can predict less even if the underlying sign never changed."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if type(clip) is not int or clip < 1 or not _finite(horizon) or horizon <= 0:
        raise ValueError("positive whole-lot clip and finite positive horizon required")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.books.get("P1") if routed else state
    if view is None or view.orders or view.image is None:
        return ()
    image = view.image
    account, book, sign = image.account, image.touch, image.direction
    if (not isinstance(sign, Integral) or isinstance(sign, bool) or sign not in (-1, 1)
            or not isinstance(book, fw.Touch) or image.own_displayed
            or any(not isinstance(p, Integral) or isinstance(p, bool) for p in (book.bid, book.ask))
            or not isinstance(account, fw.PrivateAccountImage) or account.stopped
            or not all(map(_finite, (image.source, view.time, image.perp_mark, view.inventory,
                                     account.source, account.message_reset, env.signal_rate,
                                     env.drift_amplitude, env.kappa, env.half_spread)))
            or account.source != image.source or not 0 <= image.source <= view.time
            or account.message_reset <= image.source
            or (account.tier_eligible and (not isinstance(account.maker_fee, fw.Fee)
                or not _finite(account.fee_until) or account.fee_until <= image.source))
            or not isinstance(account.message_slots, Integral) or isinstance(account.message_slots, bool)
            or not 0 <= account.message_slots <= env.max_messages
            or min(env.signal_rate, env.drift_amplitude, env.kappa, env.half_spread) <= 0
            or not image.bids or image.bids[0] != (book.bid, book.bid_lots)
            or not image.asks or image.asks[0] != (book.ask, book.ask_lots)):
        return ()
    delay = float(Fraction(str(env.effect_at(view.time))) - Fraction(str(image.source)))
    shift = math.exp(-2*env.signal_rate*delay)*fw.expected_signal_move(
        sign, env.drift_amplitude, env.signal_rate, horizon)
    ratio = 1/(Fraction(str(env.kappa))*Fraction(str(env.half_spread)))

    def quantities(q, cap, snapshot):
        return min(clip, cap-q), min(clip, cap+q)

    orders = fw.fixed_band_orders(view, env, mode, 1, ratio, quantities, center_shift=shift)
    if routed:
        return tuple(fw.RoutedIntent("P1", order) for order in orders)
    return orders


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=1,
                              sample_interval=sample_interval, public_direction=True)


def intervention_panel(env, mode, actual_policy):
    return fw.PerpetualInterventions(env, mode, actual_policy, lambda n: partial(policy, clip=n),
                                     base_lots=1, ceiling=2, seed=34120000, fee_cutoff=None)


class DirectionProfile(fw.InventoryProfile):
    """Carry the sign observable at the projected boundary, not a latent or local depth sign."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, 1)
        self.inactive = not env.reference_laws(catalogue_common=env.name == "Common")["use_public_drift"]
        if self.inactive:
            self.options.update(
                tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                          basis="the public direction feed is absent"),
                convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        args = (env, mode, algorithm, 2*env.funding_period)
        seeds = range(812001, 812025)
        if physical_batch is not None:
            return physical_batch(inventory_trace, *args, seeds, sample_interval=env.decision)
        return [inventory_trace(*args, s) for s in seeds]

    def fitted(self, env, mode, algorithm, records):
        step = 12*env.decision
        opening = [inventory_trace(env, mode, algorithm, step, s, sample_interval=step)
                   for s in range(9320000, 9320512)]
        return self.from_samples(records, opening, algorithm)

    def from_samples(self, records, opening, algorithm):
        fine = self.project(records, opening, algorithm, split=("basis", "dislocation", "inventory_flag"),
                            regression_seed=9620000, refine_loss=True)
        self.options["roi_options"][30]["max_fourier_bins"] = 131072
        return fine

    def fit_pair(self, env, mode, algorithm, *, physical_batch=None):
        records = self.load_histories(env, mode, algorithm, physical_batch)
        coarse, uncertainty = fw.measured_cycles(env, records, self.capital)
        self.bounds.update(uncertainty)
        return coarse, self.fitted(env, mode, algorithm, records)

    def experiment(self):
        env = self.env

        def trial(horizon, seed, paths):
            scale = env.grid.lot*env.half_spread*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="flat P1 before delivery, no commitments",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)),
                        cash_unit="settlement currency", tilt_unit="1/settlement currency")

        if self.inactive:
            return dict(kind="finite", model=fw.InactivePerpetualAccount(env.decision), states=(0,),
                        initial=0, capital=self.capital, profile_options=self.options,
                        trial=trial(12*env.decision, 9720000, 128))
        return self.projection_experiment(trial(env.funding_period, 9520000, 24),
                                          trial(12*env.decision, 9420000, 128),
                                          trial(env.funding_period, 842001, 24))


def supplemental_cells(env, mode, actual_policy, profile):
    if env.name == "Common":
        cells = intervention_panel(env, mode, actual_policy).run()
    else:
        cells = {label+" sensitivity": "zero edge throughout, zero slope, undefined elasticity"
                 for label in ("Volatility", "Toxicity", "Flow", "Fee", "Interval")}
        cells["Capacity"] = "no eligible signal at any size, zero marginal, undefined elasticity"
        cells["Latency class"] = "none · no public signal at any interval"
    cells.update({"Time per event": "≤1 drift integral, ≤2 fee and grid tests per side, ≤2 tickets",
                  "Memory": "1 signed holding, ≤2 pending records, 1 dated flag in snapshot",
                  "Offline cost": "2 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def prepare_jobs(jobs, pool):
    """Spread the Common path histories across the CLI's single pool."""
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, algorithm, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        if name == "Common" and task != "interventions":
            env = fw.market_preset(name)
            case = DirectionProfile(env, mode, policy)
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = DirectionProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


def service_statistics(mode, near, followup, forecast, cost, jump=5):
    """Closed forms for the comparison in §6. Cash and time units are ticks and visits."""
    d, c = forecast, cost
    h = int(mode != "taker")
    F = k = second = 0.
    weighted = []
    for b, w in ((1, near), (4, 1-near)):
        if b == 1 and mode != "maker":
            f, a = 1., -1.25
        elif mode == "taker":
            f, a = 0., 0.
        else:
            f, a = followup, .875-b
        n = 2 if h else int(b == 1)
        j = n-h
        weighted.append((w, f, a, n, j))
        F += w*f
        k += w*(f*(a+d)-c*n)
        second += w*(2*jump**2+c*c*(n*n+h*h+j*j)+2*c*d*(j-h)
                     + 2*f*(a+d)*(a-c*(n+j)))/3
    mean = 2*k/3
    v = -k/(3*F)
    variance = second - mean**2 - 2*k*(d-c*h)/9 + 2*k*k/(27*F)
    ioc = near if mode != "maker" else 0.
    reversal = ioc*(3*F*(d-1.25)-k)/(3*(3*F-ioc))

    # The coefficient of J² in the third cumulant uses the corrected
    # increment times the terminal holding indicator.
    ri = 0.
    g = .1
    u = 1.25 if mode == "maker" else 1.15
    t = math.exp(g*c)
    phi = math.cosh(g*jump)
    skew = d/jump*math.sinh(g*jump)
    flat = held = 0.
    for w, f, a, n, j in weighted:
        ri += w*(f*(a+d-c*n+v-mean) + d-c*h-mean + (1-f)*(-d-c*j-mean))/3
        trade = math.exp(-g*a)
        flat += w*t**n*(1-f+f*trade*(phi-skew)*u)
        held += w*(t**h*(phi-skew)+t**j*((1-f)*(phi+skew)+f*trade/u))/2
    return dict(mean=mean, variance=variance, reversal=mean+reversal, bound=max(flat, held),
                relaxation=-4/math.log1p(-F/2), third=2*ri/F-4*F*d/3, fourth=8/(9*F)-2)


def claims():
    def increment(pt):
        m = fw.expected_signal_move(pt["sign"], pt["d"], pt["r"], pt["H"])
        return m*math.exp(-2*pt["r"]*pt["u"])

    def integrated(pt):
        r, d, u = pt["r"], pt["d"], pt["u"]
        chain = fw.AdditiveKernel(2, [0, 1], [1, 0], [r, r], [0., 0.], drift=[-d, d])
        i = int(pt["sign"] == 1)
        return chain.finite_mean(u+pt["H"], initial=i)-chain.finite_mean(u, initial=i)

    @lru_cache(None)
    def fifo(mode, near, followup, forecast, cost, jump=5, clip=1):
        return fw.directional_service(partial(policy, clip=clip), mode, near, followup,
                                      forecast=forecast, cost=cost, jump=jump)

    def formula(pt):
        metric = pt.pop("metric")
        return service_statistics(**pt)[metric]

    def reference(pt):
        metric = pt.pop("metric")
        k = fifo(**pt)
        if metric == "bound":
            factor = 1.25 if pt["mode"] == "maker" else 1.15
            vector = np.array([factor, 1., factor])
            return max((k.matrix(-.1) @ vector)/vector)
        if metric == "reversal":
            double = fifo(**pt, clip=2)
            if pt["mode"] == "taker":
                # Positive near probability. After a geometric first wait
                # each fill reverses, so only ±1 contribute to mean rate.
                double = double._closed_subkernel(np.flatnonzero(double.inventory))
            return 4*double.cumulants(1)[0]
        if metric == "relaxation":
            return k.relaxation()
        if metric in ("mean", "variance"):
            return 4*k.cumulants(2)[int(metric == "variance")]
        z = np.array([25., 49., 121.])
        j = 2 if metric == "third" else 3
        data = [4*fifo(**pt, jump=J).cumulants(4)[j] for J in (5, 7, 11)]
        return np.polynomial.polynomial.polyfit(z, data, j-1)[-1]

    inputs = [dict(mode=m, near=x, followup=p, forecast=d, cost=c) for m in fw.MODE_NAMES
              for x, p, d, c in ((.75, .01, 4.65, .01), (.75, .5, 4.65, .01),
                                  (.75, .9, 4.65, .01), (.6, .3, 4.25, .05), (.4, .8, 4.8, .1))]
    vertices = [dict(mode=m, near=x, followup=p, forecast=4.65, cost=.01)
                for m in fw.MODE_NAMES for x in (.75, 1.) for p in (.45, .65)]
    checks = {"signal": dict(points=[dict(sign=y, d=d, r=r, u=u, H=h) for y in (-1, 1)
                                     for d, r, u, h in ((.25, .25, .5, 2.), (1., .003, 2., 2.),
                                                        (.8, .25, .5, 3.), (.5, .5, 2., .5))],
                             formula=increment, reference=integrated)}
    for label, metrics in (("frontier", ("mean", "variance", "relaxation")),
                           ("capacity", ("reversal",)), ("shocks", ("third", "fourth")),
                           ("preference", ("bound",))):
        group = inputs+vertices if label == "preference" else inputs
        checks[label] = dict(points=[dict(pt, metric=k) for pt in group for k in metrics],
                             formula=formula, reference=reference)
    return checks


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    for mode in fw.MODE_NAMES:
        def observe(state, env, role):
            cases[role].append((state, env))
            return policy(state, env, role)
        for name in fw.PRESET_ROWS:
            env = fw.market_preset(name)
            fw.perpetual_path_call(env, mode, observe, (120 if name == "Common" else 3)*env.decision,
                                   5120000)
        for x in (0., 1.):
            fw.directional_service(observe, mode, x, .5)
    return cases


def profile_definitions():
    definitions = {}
    for mode in fw.MODE_NAMES:
        turnover = {"maker": "p", "taker": "x", "mixed": "x+(1−x)p"}[mode]
        crossing = "0" if mode == "maker" else "x"
        rows = {
            "Edge rate": ("Λ′(0). In §6, m/4=k/6 with F="+turnover+".",
                          "At fixed positive ticket count, sign c*−c and Θ(|c*−c|) near the message break.", "numeric"),
            "Sources of edge": ("Fill z at P earns z(mid−P)+z(S−mid)−|z|f. Add zΔS on a joint shock, "
                                "q₋ΔS on old holdings, funding, rewards and messages.",
                                "Directional service +Θ(FD) marked income, −Θ(F) execution cost at fixed prices, "
                                "−Θ(c E n) tickets. Physical fees −Θ(charge × volume), positive for rebates. "
                                "Funding signed Θ(z₀P₀|F(basis)|) at a held cutoff, rewards +Θ(pool share) "
                                "at fixed pool. No transfers.", "numeric"),
            "Variance rate": ("Λ″(0). Service V/4=E[R²]/4.",
                              "At fixed forecast D and F>0, +Θ(J²) with leading coefficient 1/6.", "numeric"),
            "Sharpe rate": ("Λ′(0)/√Λ″(0). Service m/(2√V).",
                            "Sign m and Θ(|m|/J) as J increases, undefined when idle.", "numeric"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³. Per visit J² coefficient B₃=2E[RI′]/F−4FD/3.",
                                 "Sign B₃ and Θ(J⁻²) for B₃≠0, otherwise Θ(J⁻⁶) with sign of the "
                                 "remaining third cumulant or identically zero.", "numeric"),
            "Kurtosis time": ("c₄/c₂². Per visit J⁴ coefficient 8/(9F)−2.",
                              "Limit 4(2/F−9/2) s. Signed Θ(1) away from F=4/9. At equality use the "
                              "first nonzero J² or constant coefficient, giving its sign and Θ(J⁻²) or "
                              "Θ(J⁻⁴), or zero.", "numeric"),
            "Terminal loss exponent": ("−min_{θ≤0} Λ(θ) for a regular strict loss.",
                                       "At m>0, ι∼3m²/(16J²), +Θ(J⁻²). Zero at negative edge, infinite if idle.", "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 on the operating endpoint law for a regular breach.",
                                  "At m>0, R*∼3m/J², +Θ(J⁻²). Zero at negative edge, infinite if idle.", "numeric"),
            "Tail class": ("Both physical sides admit every finite tilt. Bounded for an idle account.",
                           "Common at either ROI horizon under operating credit has −log Pr(±Y_T>uz₀w) "
                           "= +Θ_T(u log u) as u grows.", "exact"),
            "Inventory": ("Time-weighted P1 lots, RMS √E q², bound z₀, period relaxation −H_F/log|r₂|.",
                          "Service visit boundaries RMS √(2/3)z₀, +Θ(z₀). Relaxation +Θ(1/F) s as F↓0. "
                          "Idle inventory is zero with no decaying mode.", "numeric"),
            "Capital": ("C=m_init P₀z₀ with operating credit.", "+Θ(m_init P₀z₀) in every mode.", "exact"),
            "Capacity": ("dᵢ=μᵢ−μᵢ₋₁ with μ₀=0. Elasticities 1 and d₂/μ₁ if μ₁≠0. In §6 a="+crossing+".",
                         "At positive μ₁ and fixed F, d₂=a[3F(D−1.25)−k]/[12(3F−a)] is zero at a=0 "
                         "or +Θ(a) where the bracket stays strictly positive. Zero marginal above two lots.", "numeric"),
            "Latency class": ("Supremum of Δ with positive paid edge at fixed physical clocks.",
                              "A finite break Δ* gives +Θ(Δ*). Surviving shift +Θ(exp(−2r_Y u)) "
                              "at fixed H,d₀,r_Y. No viable interval without the signal.", "numeric"),
            "Time per event": ("Test delivery, integrate one decaying sign, route each admissible side.",
                               "+Θ(1) at fixed precision regardless of venue depth.", "exact"),
            "Memory": ("Confirmed position and unresolved orders.", "+Θ(1) words regardless of history.", "exact"),
            "Offline cost": ("Fix the horizon and clip.", "+Θ(1) setup. No numerical policy solver.", "exact"),
        }
        for label, h in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                "At "+h+" regress Y=ΔW on 1,X=ΔS,X². With rⱼ the residual of Xʲ on the other columns, "
                "β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "With regular standardized moments signs follow residual correlations ρⱼ. "
                "|β|=Θ(|ρ₁| SD(Y)/SD(X)), |Γ|=Θ(|ρ₂| SD(Y)/Var(X)). Zero on a constant account "
                "when identified.", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"At T={days}×86400 s invert e₀ᵀ∏Mⱼ(θ/C)1 from flat. Strict loss, lower quantiles and signed "
                "bottom 5% including fractional atoms.",
                "Regular long T, mean sign μ and Θ(|μ|T/C), SD +Θ(√(c₂T)/C), skew ∼sgn(T₃)√(|T₃|/T), "
                "excess ∼T₄/T off zeros. Relative to mean, Q01,Q05,ES05 −Θ(SD), Q95,Q99 +Θ(SD), "
                "Q50 o(SD). Loss exp(−ιT+o(T)) at positive edge, tends to one at negative edge.", "numeric")
        for label, axis, effect in (
                ("Volatility", "diffusion σ", "Diffusion contributes +Θ(σ² E q²) variance, zero direct mean."),
                ("Toxicity", "joint adverse move", "New-lot adverse selection −Θ(move × informed volume/s)."),
                ("Flow", "arrival intercept", "At fixed reach and positive concession g an extra fill adds +Θ(gz₀)."),
                ("Fee", "both fees by (s−1)f_T", "At fixed executions the slope is −f_T times volume/s."),
                ("Interval", "decision spacing", "Resting lifetime +Θ(Δ), with phase-dependent exposure.")):
            rows[label+" sensitivity"] = (
                "Change "+axis+". Paired ±⅛ and ±¼ changes estimate x∂ₓμ/μ and bracket opposite signs.",
                effect+" Execution responses can reverse the sign. Near a smooth simple zero x*≠0 the "
                "elasticity is asymptotic to x/(x−x*), magnitude Θ(|x*|/|x−x*|).", "numeric")
        definitions[mode] = rows
    return definitions


def verification_cases():
    evaluations = {m: {name: dict(DirectionProfile(env, m, policy).experiment(), supplement=supplemental_cells)
                       for name, env in fw.profile_markets().items()} for m in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
