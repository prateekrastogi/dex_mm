"""M02. Price the conditional mix of forced and informed executable volume."""

from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


@lru_cache(maxsize=256)
def _charge(ordinary, volume, informed, forced, forced_volume, move):
    # Cache the exact weights. A float and its binary ratio compare equal
    # even when their quoted decimals imply different reservation ticks.
    total = ordinary*volume + forced*forced_volume
    return ordinary*informed*move/total if total else None


def adverse(env, lots, ahead, forced_lots, stress_probability):
    """Per-share move on the *executed* lot under frozen queues and projected stress."""
    volume, informed = env.reached_lots(lots, ahead, exact=True)
    forced = fw._band_number(env.liquidation_rate) * fw._band_number(stress_probability)
    return _charge(fw._band_number(env.touch_rate), volume, informed, forced,
                   min(lots, max(0, forced_lots-ahead)), fw._band_number(env.informed_move))


def distance(env, mark, side, levels, contra, lots, fee, forced_lots, probability):
    """First compensated passive tick. Keep the exact floor if it maps into the band."""
    if not lots:
        return None
    base, step = env.grid._all_in_grid(side, fee)
    floor = fw._band_number(env.half_spread)/4
    ahead = 0
    for j in range(len(levels)+1):
        loss = adverse(env, lots, ahead, forced_lots, probability)
        if loss is None:
            return None
        width = floor + loss
        raw = env.grid.fee_bound(side, mark-side*width, fee)
        tick = side*min(side*raw, side*contra-1)
        if j and side*(tick-levels[j-1][0]) > 0:
            # The floor prices into an earlier band with a different customer mix.
            # Join the first queue in this band at its exact fee-adjusted price.
            tick = levels[j-1][0]
            width = side*(mark-base-tick*step)
        if j == len(levels):
            # Beyond the final occupied level the feed cannot certify priority.
            return width if tick == levels[-1][0] else None
        at, depth = levels[j]
        if side*(tick-at) > 0:
            return width
        ahead += depth
    raise ArithmeticError("unclassified FIFO price")


def policy(state, env, mode, *, clip=1, forced_lots=4):
    """One firm price per side. Infer customer composition before seeing any trade."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if type(clip) is not int or clip < 1 or type(forced_lots) is not int or forced_lots < 1:
        raise ValueError("use positive whole lots")
    if (env.matching != "continuous" or env.batch_interval or env.passive_priority is not None
            or len(env.size_law) > 3 or env.grid.minimum_notional or env.grid.minimum_size > env.grid.lot
            or not all(fw._reported_number(x) and x > 0 for x in
                       (env.decision, env.half_spread, env.size_benchmark, env.liquidation_rate))
            or not all(fw._reported_number(x) and x >= 0 for x in
                       (env.effect_delay, env.observation_delay, env.stress_switch_rate, env.kappa, env.sigma,
                        env.hit_intercept, env.informed_move, env.taker_fee))
            or not fw._reported_number(env.maker_fee)
            or env.size_benchmark < env.grid.lot or not env.grid.can_report_lots(2)):
        return ()
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    image = fw.current_band_image(view, env)
    if image is None or not fw._integer(image.stress) or image.stress not in (-1, 1):
        return ()
    q = fw._band_number(view.inventory)/fw._band_number(env.grid.lot)
    if q.denominator != 1 or abs(q) > 1:
        return ()
    bid, ask = min(clip, 1-int(q)), min(clip, 1+int(q))
    arrival = fw._band_number(env.effect_at(view.time))
    expiry = float(arrival + fw._band_number(env.decision))
    account = image.account
    fee = env.trading_fee("maker")
    if account.tier_eligible and fw._decimal(expiry) < fw._decimal(account.fee_until):
        fee = account.maker_fee
    if fw._band_number(fee.per_share) <= -fw._band_number(env.half_spread)/4:
        return ()
    lag = float(arrival-fw._band_number(image.source))
    flip = fw._band_number(fw.sign_transition_probability(env.stress_switch_rate, lag))
    sell = flip if int(image.stress) == 1 else 1-flip
    mark = fw._band_number(image.perp_mark)
    bids, asks = image.best_two_levels()
    b = distance(env, mark, 1, bids, image.touch.ask, bid, fee, forced_lots, sell)
    a = distance(env, mark, -1, asks, image.touch.bid, ask, fee, forced_lots, 1-sell)
    if a is None and b is None:
        return ()

    def quantities(i, cap, snapshot):
        return bid if b is not None else 0, ask if a is not None else 0

    # Encode asymmetric fee-inclusive widths in the shared two-sided router.
    left, right = b or 0, a or 0
    orders = fw.fixed_band_orders(view, env, mode, 1,
             (left+right)/(2*fw._band_number(env.half_spread)), quantities,
             center_shift=(right-left)/2)
    return tuple(fw.RoutedIntent("P1", o) for o in orders) if routed else orders


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=1,
                              public_stress=True, sample_interval=sample_interval)


def intervention_panel(env, mode, algorithm):
    return fw.PerpetualInterventions(env, mode, algorithm, lambda n: partial(policy, clip=n),
                                     base_lots=1, ceiling=2, seed=65100000, fee_cutoff=None)


class MixtureProfile(fw.InventoryProfile):
    """Holdings, basis, dislocation and the stress sign delivered to P1."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, 1)
        self.inactive = not env.reference_laws(
            catalogue_common=env.name == "Common")["use_perpetual_forced_flow"]
        if self.inactive:
            self.options.update(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no public stress or forced sweeps, no orders"),
                                convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        def samples(horizon, seeds, interval):
            args = (env, mode, algorithm, horizon)
            if physical_batch is not None:
                return physical_batch(inventory_trace, *args, seeds, sample_interval=interval)
            return [inventory_trace(*args, s, sample_interval=interval) for s in seeds]

        step = 12*env.decision
        # The 24-history maker fit failed a separate 96-hour test and its
        # 384-hour repeat. Increase the joint sample on both funding clocks.
        training = list(range(64100001, 64100025))
        if mode == "maker":
            training.extend(range(65400001, 65400169))
        return (samples(2*env.funding_period, training, env.decision),
                samples(step, range(64200001, 64200513), step))

    def fitted(self, env, mode, algorithm, histories):
        return self.project(*histories, algorithm, split=("basis", "dislocation", "inventory_flag"),
                            regression_seed=64600001, refine_loss=True)

    def fit_pair(self, env, mode, algorithm, *, physical_batch=None):
        histories = self.load_histories(env, mode, algorithm, physical_batch)
        coarse, bounds = fw.measured_cycles(env, histories[0], self.capital)
        self.bounds.update(bounds)
        return coarse, self.fitted(env, mode, algorithm, histories)

    def experiment(self):
        env = self.env

        def trial(horizon, seed, paths):
            scale = env.grid.lot*env.half_spread*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="flat P1 before delivery, no orders or prior volume",
                        horizon_seconds=horizon, paths=paths, seed=seed,
                        cash_unit="settlement currency", tilt_unit="1/settlement currency",
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)))

        if self.inactive:
            return dict(kind="finite", model=fw.InactivePerpetualAccount(env.decision),
                        states=(0,), initial=0, capital=self.capital, profile_options=self.options,
                        trial=trial(12*env.decision, 64700001, 128))
        return self.projection_experiment(trial(env.funding_period, 64300001, 24),
                                          trial(12*env.decision, 64400001, 256),
                                          trial(env.funding_period, 64500001, 24))


def resource_cells():
    return {"Time per event": "≤6 queue bands, ≤18 ordinary size terms, ≤2 tickets",
            "Memory": "1 holding, ≤2 commitments, 4 levels, 3 ordinary sizes, ≤256 cached marks",
            "Offline cost": "3 ordinary sizes, 1 forced size, 0 numerical control solves"}


def supplemental_cells(env, mode, algorithm, profile):
    if env.name == "Common":
        cells = intervention_panel(env, mode, algorithm).run()
    else:
        cells = {label+" sensitivity": "zero edge and slope, undefined elasticity without stress"
                 for label in ("Volatility", "Toxicity", "Flow", "Fee", "Interval")}
        cells["Capacity"] = "zero at every clip, undefined elasticity"
        cells["Latency class"] = "none · stress feed unavailable"
    cells.update(resource_cells())
    return cells


def prepare_jobs(jobs, pool):
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        task = partial(trace, env, mode, algorithm, horizon, **options)
        return pool.map(task, seeds, chunksize=1)

    prepared = []
    for mode, name, task in jobs:
        job = mode, name, task
        if name == "Common" and task != "interventions":
            env = fw.market_preset(name)
            case = MixtureProfile(env, mode, policy)
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = MixtureProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


@lru_cache(maxsize=512)
def visit_statistics(mode, r, x, y, cost, jump=2):
    """Two-row moment identities from §8, independent of the three-position FIFO solver."""
    r, x, y, c = map(Fraction, (r, x, y, cost))
    post = int(mode != "taker")
    take = int(mode != "maker")
    h = Fraction(1-x, 8)*(1-r)
    g, join, cross, deep = (Fraction(n, 8) for n in (7, 15, 14, 23))
    # Probability, entry, gross marked receipt, move magnitude, number of
    # flat tickets, extra inward receipt if a two-lot reversal is allowed.
    passive = x*(post-Fraction(int(mode == "mixed"), 2))
    terms = (
        ((1-x)*r, post, post*g, 0, 2*post, 0),
        (3*h, post, post*(g-3), 3, 2*post, 0),
        (3*h, 0, 0, 3, 2*post, 0),
        (h, post, post*g, 0, 2*post, post*g),
        (h, post, post*join, 0, 2*post, 0),
        (x*take/2, 1, cross, 0, 1, cross),
        (passive*y, 1, deep, 0, 1, 0),
        (passive*(1-y), 0, 0, 0, 1, 0),
        (x*(1-post)/2, 0, 0, 0, 0, 0),
    )
    F = sum(p*d for p, d, *_ in terms)
    m = sum(p*(v-c*k) for p, _, v, _, k, _ in terms)
    t = sum(p for p, *_, extra in terms if extra)
    w = sum(p*extra for p, *_, extra in terms)
    mean = 2*m/3
    reversal = m+F*(w-m)/(3*F-t)
    held = 2*F/(3*F-t)
    ten = 10*reversal-(w-m)/(3*F-t)*held*(1-(1-(3*F-t)/2)**10)

    # Integrate symmetric final news in closed form. The change in the
    # state correction telescopes and removes the conditional mean.
    M = np.zeros((5, 2, 2))
    def add(i, j, weight, cash):
        z = float(cash-mean+(i-j)*m/(3*F))
        a = j*jump**2
        M[:, i, j] += float(weight)*np.array(
            [1., z, z*z+a, z**3+3*z*a, z**4+6*z*z*a+a*a])

    for p, d, v, move, k, _ in terms:
        add(0, d, p, v-c*k)
        add(1, 1-d, p/2, v+move-c*int(k > 0))
        add(1, 1, p/2, -move-c*int(k == 2))
    pi, gap = np.array([1., 2.])/3, float(3*F/2)
    second = M[2].sum(axis=1)
    variance = pi @ second
    u2 = (second-variance)/gap
    third = M[3].sum(axis=1)+3*M[1]@u2
    skew = pi @ third
    u3 = (third-skew)/gap
    fourth = pi @ (M[4].sum(axis=1)+6*M[2]@u2+4*M[1]@u3)-3*variance**2
    return dict(mean=mean, variance=variance, third=skew, fourth=fourth,
                relaxation=-1/math.log1p(-float(F)/2), reversal=reversal, ten=ten,
                held=held, shock3=3*(pi @ M[1][:, 1])/gap, shock4=8/(9*F)-2)


def reach_claim():
    """Compare aggregate executed volumes against a separate sum by the lot's rank."""
    # Without forced buyers, a one-lot offer bears exactly 3/8
    # at the reported decimal. Its binary ratio is just above that tie.
    market = replace(fw.market_preset("Common"), size_law=((1, 1.),),
                     informed_by_size=(), informed_move=3.75)
    for chance in (.1, Fraction.from_float(.1), .1):
        env = replace(market, informed_probability=chance)
        loss = adverse(env, 1, 0, 1, 0)
        if loss != fw._band_number(chance)*Fraction(15, 4):
            raise ArithmeticError("conditional charge changed at the decimal fee tie")

    def summed(pt):
        env = fw.market_preset("Common")
        prob = fw.sign_transition_probability(env.stress_switch_rate, pt["lag"])
        return adverse(env, pt["clip"], pt["ahead"], 4, fw._band_number(prob))

    def ranked(pt):
        env = fw.market_preset("Common")
        # Matrix evolution of the stress sign from the opposite state.
        rate = env.stress_switch_rate
        Q = np.array([[-rate, rate], [rate, -rate]])
        flip = fw._matrix_exponential(pt["lag"]*Q)[0, 1]
        weighted = total = 0.
        for rank in range(pt["ahead"]+1, pt["ahead"]+1+pt["clip"]):
            if rank <= 4:
                total += env.liquidation_rate*flip
            for size, mass in env.size_law:
                if size >= rank:
                    freq = env.hit_intercept*math.exp(-env.kappa*env.half_spread)*mass
                    total += freq
                    weighted += freq*env.informed_chance(size)*env.informed_move
        return weighted/total
    return dict(points=[dict(lag=u, clip=n, ahead=a) for u in (.25, 1., 16.)
                        for n in (1, 2) for a in range(4)], formula=summed, reference=ranked)


def claims():
    @lru_cache(maxsize=256)
    def fifo(mode, r, x, y, cost, jump=2, clip=1):
        return fw.forced_mix_service(partial(policy, clip=clip, forced_lots=1), mode,
                                     r, x, y, cost=cost, noise=jump)

    def formula(pt):
        name = pt.pop("metric")
        stats = visit_statistics(**pt)
        if name == "loss":
            return 3*stats["mean"]**2/4
        if name == "drawdown":
            return 3*stats["mean"]
        return stats[name]

    @lru_cache(maxsize=128)
    def limits(mode, r, x, y, cost):
        rates = [fifo(mode, r, x, y, cost, n).exponents() for n in (128, 256)]
        return {name: (4*256**2*rates[1][name+"_rate"]-128**2*rates[0][name+"_rate"])/3
                for name in ("loss", "drawdown")}

    def reference(pt):
        name = pt.pop("metric")
        if name in ("loss", "drawdown"):
            return limits(**pt)[name]
        if name in ("shock3", "shock4"):
            k = 2 if name == "shock3" else 3
            a, b, d = [fifo(**pt, jump=j).cumulants()[k] for j in (0, 1, 2)]
            return b-a if k == 2 else (d-4*b+3*a)/12
        if name in ("reversal", "ten", "held"):
            chain = fifo(**pt, clip=2)
            if name == "ten":
                return chain.finite_mean(10, initial=1)
            if pt["mode"] == "taker":
                chain = chain._closed_subkernel(np.flatnonzero(chain.inventory))
            if name == "held":
                return chain.inventory_stats()["rms"]**2
            return chain.cumulants(1)[0]
        chain = fifo(**pt)
        if name == "relaxation":
            return chain.relaxation()
        return chain.cumulants()[("mean", "variance", "third", "fourth").index(name)]

    inputs = [dict(mode=m, r=r, x=x, y=y, cost=c) for m in fw.MODE_NAMES
              for r, x, y, c in ((.8, .75, .05, .25), (.8, .75, .5, .25), (.8, .75, .9, .25),
                                  (.75, .4, .25, 1/32), (.8, .5, .5, 1/16), (.9, .875, .35, 1/8))]
    tests = dict(reach=reach_claim(), preference=preference_claim())
    for label, metrics in (("frontier", ("mean", "variance", "third", "fourth", "relaxation")),
                           ("capacity", ("reversal", "ten", "held")),
                           ("shock", ("shock3", "shock4")), ("exponents", ("loss", "drawdown"))):
        group = inputs if label != "exponents" else [p for p in inputs if p["cost"] < .25]
        tests[label] = dict(formula=formula, reference=reference,
                            points=[dict(pt, metric=k) for pt in group for k in metrics])
    fees = []
    for pt in inputs:
        for metric in ("mean", "reversal"):
            gross = visit_statistics(**dict(pt, cost=0))[metric]
            net = visit_statistics(**dict(pt, cost=1))[metric]
            if gross > 0:
                zero = float(gross/(gross-net))
                fees.extend(dict(pt, metric=metric, cost=c)
                            for c in (math.nextafter(zero, 0.), zero, math.nextafter(zero, math.inf)))
    tests["tickets"] = dict(points=fees, formula=formula, reference=reference)
    return tests


def preference_claim():
    """One-visit exponential loss. Evaluate attainable policies on actual FIFO fills."""
    def formula(pt):
        r, x, y, c, gamma = (pt[k] for k in ("r", "x", "y", "cost", "gamma"))
        b = math.exp(-.875*gamma)
        a = .75*math.exp(2.125*gamma)+.25*b
        h = .75+.25*math.exp(-1.875*gamma)
        normal = r*b+(1-r)*(a+h)/2
        A = r*(1-b)-(1-r)*(a-h)/2
        B = (1-r)*(1-h)/2
        D = math.exp(c*gamma)*(1-y+y*math.exp(-2.875*gamma))
        if pt["plan"] == "own":
            return (1-x)*math.exp(2*c*gamma)*normal+x*D
        if pt["plan"] == "join":
            return normal+A
        if pt["plan"] == "skip":
            return normal+B
        return min(math.exp(-1.75*gamma), 1-y+y*math.exp(-5.875*gamma))

    def reference(pt):
        def rival(view, market, mode):
            touch = view.image.touch
            if touch.bid == 98:
                if pt["plan"] == "join":
                    return (fw.QuoteIntent(1, 98.125, 1), fw.QuoteIntent(-1, 101.875, 1))
                sign = -view.image.stress
                return (fw.QuoteIntent(sign, 100-sign*.875, 1),)
            sign = 1 if touch.ask == 98 else -1
            delta = 1.75 if mode == "taker" else 5.875
            return (fw.QuoteIntent(sign, 100-sign*delta, 1),)

        def risk(rule, role, x, cost):
            chain = fw.forced_mix_service(rule, role, pt["r"], x, pt["y"], noise=0, cost=cost)
            return chain.finite(1, -pt["gamma"], initial=1)
        if pt["plan"] == "own":
            return risk(partial(policy, forced_lots=1), "maker", pt["x"], pt["cost"])
        if pt["plan"] == "displaced":
            return min(risk(rival, m, 1, 0) for m in ("maker", "taker"))
        return risk(rival, "maker", 0, 0)

    return dict(points=[dict(r=r, x=x, y=y, cost=c, gamma=g, plan=plan)
                        for r, x, y, c, g in ((.8, .001, .5, 1/1024, .1), (.75, .002, .25, 1/2048, .08),
                                              (.85, .0005, .75, 1/512, .12), (5/7, .001, .4, 1/1024, .1))
                        for plan in ("own", "join", "skip", "displaced")],
                formula=formula, reference=reference)


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}
    for mode in cases:
        def record(view, env, role):
            cases[role].append((view, env))
            return policy(view, env, role, forced_lots=1 if env.name == "Forced flow mixture" else 4)
        for name in fw.PRESET_ROWS:
            env = fw.market_preset(name)
            fw.perpetual_path_call(env, mode, record, (120 if name == "Common" else 3)*env.decision,
                                   64900001)
        fw.forced_mix_service(record, mode, .8, .75, .5)
    return cases


def profile_definitions():
    tables = {}
    for mode in fw.MODE_NAMES:
        normal = "0" if mode == "taker" else "r+5(1−r)/8"
        disp, extra, tickets = {
            "maker": ("y", "(1−x)(1−r)/8", "2−x"),
            "taker": ("1/2", "x/2", "x/2"),
            "mixed": ("(1+y)/2", "(1−x)(1−r)/8+x/2", "2−x"),
        }[mode]
        rows = {
            "Edge rate": ("μ=Λ′(0). In §6, μ=2m/3 with E K="+tickets+" submissions from flat.",
                          "At fixed visit probabilities, μ=2(E K)(c*−c)/3. Positive below c*, "
                          "negative above, magnitude Θ(|c*−c|).", "numeric"),
            "Sources of edge": (
                "A signed fill z at P contributes z(mid−P)+z(S−mid)−|z|f. Add zΔS on a joint move, "
                "q₋ΔS on all old holdings, dated funding, rewards and ticket debits.",
                "Fees −Θ(f × shares/s) for a charge, reversed for rebates. Tickets −Θ(c E K) in §6. "
                "Signed funding Θ(|q| P₀ |F(b)|) per held cutoff. "+
                ("No informed joint debit or pool score on IOC." if mode == "taker" else
                 "Informed new shares lose Θ(j_I × informed shares/s). Pool income +Θ(earned share) at fixed pool."), "numeric"),
            "Variance rate": ("c₂=Λ″(0). In §8, V=πM₂1 includes repeated exposure.",
                              "V=V(0)+2J²/3, +Θ(J²) for large final shocks at fixed reach.", "numeric"),
            "Sharpe rate": ("μ/√c₂ where c₂>0. Visit score 2m/(3√V).",
                            "Sign m, magnitude Θ(|m|/J) as J increases. Undefined on constant wealth.", "numeric"),
            "Signed skew time": ("c₃|c₃|/c₂³ with c₃=Λ‴(0). Visit J² coefficient 2πM₁I/F.",
                                 "−Θ(J⁻²) at positive visit edge. If the coefficient vanishes use "
                                 "sign c₃(0) and Θ(J⁻⁶) or zero.", "numeric"),
            "Kurtosis time": ("T₄=c₄/c₂² with c₄=Λ⁽⁴⁾(0). Visit J⁴ coefficient 8/(9F)−2.",
                              "Limit 2/F−9/2 seconds, signed Θ(1) off F=4/9. At equality take the sign "
                              "of the first surviving J² or constant term with Θ(J⁻²) or Θ(J⁻⁴), or zero.", "numeric"),
            "Terminal loss exponent": ("ι=−min_{θ≤0}Λ(θ) at regular accessible strict loss.",
                                       "Positive visit edge gives ι ~ 3μ²/(4J²), +Θ(J⁻²). "
                                       "Zero for negative edge, infinite if idle.", "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 at the regular root for a buffer breach, measured at fitted endpoints.",
                                  "Positive visit edge gives R* ~ 3μ/J², +Θ(J⁻²). "
                                  "Zero for negative edge, infinite if idle.", "numeric"),
            "Tail class": ("Support and transform domain of physical fixed-date wealth.",
                           "Common, either sign at T=1 or 30 days, −log Pr(±Y_T>u w z₀)=+Θ_T(u log u). "
                           "Bounded on all idle accounts and fixed-length FIFO visits.", "exact"),
            "Inventory": ("RMS √E q² and time at each holding. Fitted relaxation −H_F/log|r₂|. "
                          "Visit F=(1−x)("+normal+")+x("+disp+").",
                          "Signed bound z₀, visit endpoint RMS √(2/3)z₀, +Θ(z₀). "
                          "Relaxation −1/log(1−F/2), +Θ(1/F) visits. No decaying mode when idle.", "numeric"),
            "Capital": ("C=m_init P₀ z₀ for one funded lot plus operating credit.",
                        "+Θ(m_init P₀ z₀) even on an idle account.", "exact"),
            "Capacity": ("Left and right clip elasticities 1 and (μ₂−μ₁)/μ₁ if μ₁≠0. Visit reversal mass t="+extra+".",
                         "In §8, μ₂−μ₁=(3Fv−tm)/(3(3F−t)). Sign of 3Fv−tm, "
                         "Θ(|3Fv−tm|/F) off equality. Zero marginal above two.", "numeric"),
            "Latency class": ("Supremum of Δ with positive paid edge. The tested grid supplies lower bounds.",
                              "Pressure bias decays as Θ(exp(−2r_L u)) with image age u at effect. "
                              "A finite last profitable interval scales as +Θ(k) under common clock dilation k.", "numeric"),
            "Time per event": ("Two sides, at most three priority bands per side, two fixed-fee order tests.",
                               "+Θ(1) work at fixed precision and the declared three-size support.", "exact"),
            "Memory": ("Retain inventory, outstanding receipts, two levels per side and a bounded charge cache.",
                       "+Θ(1) words independent of elapsed time.", "exact"),
            "Offline cost": ("Read the customer size and impact parameters and one public sign law.",
                             "+Θ(1) setup for the declared support, no offline optimization.", "exact"),
        }
        for label, clock in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                f"For h={clock}, Y=ΔW, X=ΔS residualize X and X² on the remaining regressors in (1,X,X²). "
                "β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "With fixed regular standardized shape, signs follow residual correlations ρⱼ. "
                "Magnitudes Θ(|ρ₁| SD(Y)/SD(X)) and Θ(|ρ₂| SD(Y)/Var(X)). Zero when idle and identified.", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Invert e₀ᵀ∏Mⱼ(θ/C)1 from flat for strict loss, five lower quantiles "
                "and signed bottom 5% mean, splitting atoms. Differentiate its logarithm for cumulants.",
                "On regular long visits, mean sign μ and Θ(|μ|T/C), SD +Θ(√(c₂T)/C), "
                "skew ~sgn(T₃)√(|T₃|/T), excess ~T₄/T for nonzero coefficients. "
                "Q01,Q05,ES05 below and Q95,Q99 above mean by Θ(SD), Q50 within o(SD). "
                "Loss exp(−ιT+o(T)) for positive edge, tends to one for negative edge.", "numeric")
        deadline = {
            "maker": "Passive expiry is scheduled Δ after effect.",
            "taker": "IOC residuals cancel at effect. The next decision is Δ after submission.",
            "mixed": "Passive expiry is scheduled Δ after effect. IOC residuals cancel at effect.",
        }[mode]
        for key, axis, scale in (
                ("Volatility", "Brownian σ", "Predictable diffusion exposure gives zero mean and +Θ(σ² E q²) variance."),
                ("Toxicity", "informed move j_I", "At fixed prefix the charge rises as +Θ(j_I) for positive informed weight."),
                ("Flow", "ordinary arrival intercept", "At fixed prefix the charge increases towards its ordinary limit "
                 "with Θ(1/intercept) shortfall when both marked and forced volume reach."),
                ("Fee", "both tariffs by (s−1)f_T", "Direct slope −f_T times paid shares/s on fixed executions."),
                ("Interval", "decision spacing Δ", deadline+" Scaling every clock gives edge elasticity −1.")):
            rows[key+" sensitivity"] = (
                "Change "+axis+". Estimate a∂ₐμ/μ with paired ±⅛ and ±¼ secants and test sign brackets.",
                scale+" Changing activity or the paid tick can reverse total slopes. At a smooth simple zero "
                "a*>0 elasticity ~a/(a−a*), magnitude Θ(a*/|a−a*|).", "numeric")
        tables[mode] = rows
    return tables


def verification_cases():
    evaluations = {m: {name: dict(MixtureProfile(env, m, policy).experiment(), supplement=supplemental_cells)
                       for name, env in fw.profile_markets().items()} for m in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
