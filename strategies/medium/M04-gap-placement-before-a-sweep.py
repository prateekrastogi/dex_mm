"""M04. Place one lot in a gap before a sweep and work the resulting inventory."""

from fractions import Fraction
from functools import partial
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def reach(env, ahead, refill, cleared=False):
    """One competitor can win admission. The marginal lot needs strictly more than ahead."""
    if cleared:
        # After a dated cancellation, forecast a request for the touch plus a single lot.
        news = fw._band_number(env.informed_chance(ahead + 1))
        return 1-refill, (1-refill)*news, news
    first, first_news = env.reached_lots(1, ahead, exact=True)
    second, second_news = env.reached_lots(1, ahead+1, exact=True)
    total_news = env.reached_lots(1, 0, exact=True)[1]
    return (first+refill*(second-first), first_news+refill*(second_news-first_news), total_news)


def exit_value(env, resale):
    """Common lower forecast for the three legal reductions, per share at the next book."""
    tick, lot, maker, taker, cost = map(fw._band_number, (
        env.grid.tick, env.grid.lot, env.maker_fee, env.taker_fee, env.new_cost))
    paid = cost/lot
    rest = resale*(3*tick-maker)-paid if 3*tick > maker else 0
    cross = max(0, tick-taker-paid)
    return min(rest, cross)


def opening_scores(view, env, side, depth, passive, immediate, refill, resale):
    """Expected paid margin per offered share conditional on a request on this side."""
    image = view.image
    event = image.removal
    cleared = (isinstance(event, fw.InsideRemoval) and fw._reported_number(event.source)
               and event.source == image.source and event.cause == "cancel"
               and all(map(fw._integer, (event.side, event.tick, event.contra)))
               and int(event.side) == side and int(image.touch.ask)-int(image.touch.bid) > 1
               and int(event.tick) == int(image.touch.bid if side == 1 else image.touch.ask)+side
               and int(event.contra) == int(image.touch.ask if side == 1 else image.touch.bid))
    last = view.last_depletion
    source = fw._band_number(image.source)
    if (fw.delivered_depletion_side(last, view.time, env) == -side
            and source-fw._band_number(env.decision) < fw._band_number(last.source) <= source):
        refill = (1+refill)/2
    hit, joint, news = reach(env, depth, refill, cleared)
    move, mark, cost, lot = map(fw._band_number, (
        env.informed_move, image.perp_mark, env.new_cost, env.grid.lot))
    exit_margin = exit_value(env, resale)
    wait = hit*(side*(mark-passive)+exit_margin) - joint*move - cost/lot
    take = side*(mark-immediate)+exit_margin - news*move - cost/lot
    return wait, take


def policy(state, env, mode, *, refill=Fraction(1, 2), resale=Fraction(1, 2)):
    """Never replace a pending order. Open only on a gap, reduce only against actual stock."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if not all(fw._band_input(x) and 0 <= x <= 1 for x in (refill, resale)):
        raise ValueError("expected refill and resale probabilities")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    image = fw.current_band_image(view, env)
    grid = env.grid
    if (image is None or image.external_fifo is not True or env.matching != "continuous"
            or env.batch_interval or env.passive_priority is not None or len(env.size_law) > 3
            or grid.minimum_notional or grid.minimum_size > grid.lot or not grid.can_report_lots(1)
            or not fw._reported_number(env.size_benchmark) or env.size_benchmark < grid.lot
            or not fw._reported_number(env.decision) or env.decision < .001
            or not all(fw._reported_number(x) and x >= 0 for x in (
                env.taker_fee, env.effect_delay, env.observation_delay, env.informed_move))
            or not fw._band_input(env.new_cost) or env.new_cost < 0
            or not fw._reported_number(env.maker_fee) or env.maker_fee > env.taker_fee
            or not env.max_orders or not env.max_messages):
        return ()
    account = image.account
    if not account.message_slots and fw._decimal(view.time) < fw._decimal(account.message_reset):
        return ()
    lot = fw._band_number(grid.lot)
    q = fw._band_number(view.inventory)/lot
    if q not in (-1, 0, 1):
        return ()
    expiry = float(fw._band_number(env.effect_at(view.time))+fw._band_number(env.decision))
    law = env.customer_demand
    if isinstance(law, fw.RecoverySession):
        # The last appointment has only a disposal mandate.
        slot = fw._band_number(law.slot)
        phase = 3 if q else 1
        if (fw._band_number(image.source) % (law.slots*slot) != phase*slot
                or not law.supports_visit(image.source, phase=phase)):
            return ()
        expiry = float(fw._band_number(image.source)+slot)
    elif env.vacancy_session is not None:
        expiry = min(expiry, float(fw._band_number(image.source)+3*fw._band_number(env.decision)/4))
    if env.effect_at(view.time) > expiry:
        return ()
    maker = env.trading_fee("maker")
    if account.tier_eligible and fw._decimal(expiry) < fw._decimal(account.fee_until):
        maker = account.maker_fee
    mark = fw._band_number(image.perp_mark)
    best = None
    for side, levels in zip((1, -1), image.best_two_levels()):
        if q:
            if side*q >= 0:
                continue
            price = levels[0][0]
        else:
            if len(levels) < 2 or side*(levels[0][0]-levels[1][0]) < 2:
                continue
            price = levels[1][0]+side
        contra = image.touch.ask if side == 1 else image.touch.bid
        base, step = grid._all_in_grid(side, maker)
        passive = base+step*price
        base, step = grid._all_in_grid(side, account.taker_fee)
        immediate = base+step*int(contra)
        if q:
            # Secure an offset covering the ticket whenever allowed. Otherwise work the touch.
            if mode != "maker" and lot*side*(mark-immediate) >= fw._band_number(env.new_cost):
                chosen = immediate
            elif mode != "taker" and side*(mark-passive) > 0:
                chosen = passive
            else:
                continue
            best = (0, side, chosen)
        else:
            wait, take = opening_scores(view, env, side, levels[0][1], passive, immediate,
                                        fw._band_number(refill), fw._band_number(resale))
            if mode != "maker" and take > 0 and take >= wait:
                candidate = (take, side, immediate)
            elif mode != "taker" and wait > 0:
                candidate = (wait, side, passive)
            else:
                continue
            if best is None or candidate > best:
                best = candidate
    if best is None:
        return ()
    _, side, reservation = best
    order = fw.QuoteIntent(side, reservation, grid.units(1), good_through=expiry, reduce_only=bool(q))
    return (fw.RoutedIntent("P1", order) if routed else order,)


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=1,
                              sample_interval=sample_interval)


class GapProfile(fw.InventoryProfile):
    """Fit the signed holding and two public-market factors on the settlement calendar."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, 1)
        self.inactive = fw.preset_engine(env, "perpetual") is fw.reduced_path
        if self.inactive:
            self.options.update(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no outside price queues, no gap order"),
                                convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        def samples(horizon, seeds, step):
            args = (env, mode, algorithm, horizon)
            if physical_batch is not None:
                return physical_batch(inventory_trace, *args, seeds, sample_interval=step)
            return [inventory_trace(*args, s, sample_interval=step) for s in seeds]

        short = 12*env.decision
        return (samples(2*env.funding_period, range(73100001, 73100049), env.decision),
                samples(short, range(73200001, 73200513), short))

    def fitted(self, env, mode, algorithm, histories):
        return self.project(*histories, algorithm, split=("basis", "dislocation"),
                            regression_seed=73600001, refine_loss=True)

    def fit_pair(self, env, mode, algorithm, *, physical_batch=None):
        histories = self.load_histories(env, mode, algorithm, physical_batch)
        coarse, bounds = fw.measured_cycles(env, histories[0], self.capital)
        self.bounds.update(bounds)
        return coarse, self.fitted(env, mode, algorithm, histories)

    def experiment(self):
        env = self.env

        def trial(horizon, seed, count):
            scale = env.grid.lot*env.half_spread*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="flat P1 before delivery, empty queue commitments",
                        horizon_seconds=horizon, paths=count, seed=seed,
                        cash_unit="settlement currency", tilt_unit="1/settlement currency",
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)))

        if self.inactive:
            return dict(kind="finite", model=fw.InactivePerpetualAccount(env.decision),
                        states=(0,), initial=0, capital=self.capital, profile_options=self.options,
                        trial=trial(12*env.decision, 73700001, 128))
        return self.projection_experiment(trial(env.funding_period, 73300001, 24),
                                          trial(12*env.decision, 73400001, 256),
                                          trial(env.funding_period, 73500001, 24))


def intervention_panel(env, mode, algorithm):
    return fw.PerpetualInterventions(env, mode, algorithm, lambda n: algorithm,
                                     base_lots=1, ceiling=1, seed=74100000, fee_cutoff=None)


def supplemental_cells(env, mode, algorithm, profile):
    if fw.preset_engine(env, "perpetual") is fw.reduced_path:
        cells = {label+" sensitivity": "zero edge and slope, undefined elasticity without FIFO"
                 for label in ("Volatility", "Toxicity", "Flow", "Fee", "Interval")}
        cells["Capacity"] = "no orders, zero marginal, undefined elasticity"
        cells["Latency class"] = "none · independent reach"
    else:
        cells = intervention_panel(env, mode, algorithm).run()
    cells.update({"Time per event": "≤2 gaps, 3 depths × 3 sizes per side, 1 reduction if held",
                  "Memory": "1 holding, 1 commitment, 4 levels, last depletion and removal",
                  "Offline cost": "≤3 size classes, 2 probabilities, 0 numerical solves"})
    return cells


def prepare_jobs(jobs, pool):
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, algorithm, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        if name == "Common" and task != "interventions":
            env = fw.market_preset(name)
            case = GapProfile(env, mode, policy)
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = GapProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


def visit_statistics(mode, refill, sweep, displaced, move, noise, cost):
    """Central moments of the paid visit in the full-offset cell, in tick-lots."""
    a = 0 if mode == "taker" else 1-displaced
    b = 0 if mode == "maker" else displaced
    h = (1-refill)*sweep
    earned = (27/4 if mode == "maker" else 37/8) - move - 2*cost
    immediate = 5/2-2*cost
    k = a*h+b
    # Weight, gain before symmetric news, exposure indicator.
    terms = ((1-a-b, 0, 0), (a*(1-h), -cost, 0), (a*h, earned, 1),
             (b*(1-sweep), immediate, 1), (b*sweep, immediate-move, 1))
    m = math.fsum(p*y for p, y, _ in terms)
    def central(n, exposed=False):
        return math.fsum(p*(y-m)**n for p, y, i in terms if i or not exposed)
    v = central(2)
    second = v+k*noise**2
    third = central(3)+3*central(1, True)*noise**2
    fourth = (central(4)-3*v**2 + 6*(central(2, True)-k*v)*noise**2
              + k*(1-3*k)*noise**4)
    return m/2, second/2, third/2, fourth/2, k


def claims():
    def reached(pt):
        return reach(fw.market_preset("Common"), pt["ahead"], Fraction(str(pt["r"])))[pt["which"]]

    def weighted(pt):
        env = fw.market_preset("Common")
        return math.fsum(prob*p*(env.informed_chance(n) if pt["which"] else 1)
                         for n, prob in env.size_law
                         for extra, p in ((0, 1-pt["r"]), (1, pt["r"])) if n > pt["ahead"]+extra)

    result = {"residual": dict(formula=reached, reference=weighted, points=[
        dict(ahead=b, r=r, which=w) for b in range(1, 6) for r in (0, .25, .5, .75, 1)
        for w in (0, 1)])}

    def entry_boundary(pt):
        p = Fraction(pt["sixteenths"], 16)
        cost = Fraction(29, 8)*p/(2+p)+Fraction(pt["offset"], 10**22)
        return p, cost

    def charge_formula(pt):
        p, cost = entry_boundary(pt)
        if pt["offset"] >= 0:
            return 0
        # Ordinary book only, a quarter of competing lots arrive first.
        return (3*p/4)*(Fraction(23, 4)-cost)-cost

    def charge_reference(pt):
        p, cost = entry_boundary(pt)
        return fw.gap_service(policy, "maker", .25, p, 0, cost=cost).finite_mean(2)

    result["charge"] = dict(formula=charge_formula, reference=charge_reference,
                            points=[dict(sixteenths=n, offset=s) for n in (2, 3, 5, 6)
                                    for s in (-1, 0, 1)])

    def risk(pt):
        z, g, c = pt["vacancy"], pt["g"], pt["cost"]
        return 1-z+z*math.exp(-g*(4-1/32-c))

    def book(pt):
        kernel = fw.backstop_service(policy, pt["mode"], pt["strength"], 0, 0, noise=0,
                                     vacancy=pt["vacancy"], cost=pt["cost"])
        return kernel.finite(1, -pt["g"], initial=1)

    result["preference"] = dict(formula=risk, reference=book, points=[
        dict(mode=m, strength=h, g=g, cost=c, vacancy=z)
        for m in ("maker", "mixed") for z in (.01, .5, 1)
        for h, g, c in ((.47, .19, 1/128), (.5, .2, 1/256), (.53, .21, 1/512))])
    cache = {}

    def paid(pt):
        key = tuple(sorted(pt.items()))
        if key not in cache:
            cache[key] = fw.gap_service(policy, **pt)
        return cache[key]

    def formula(pt):
        key = pt.pop("key")
        *rates, k = visit_statistics(**pt)
        if key == "loss":
            return rates[0]**2/k
        if key == "drawdown":
            return 4*rates[0]/k
        return rates[key]

    def reference(pt):
        key = pt.pop("key")
        if key in ("loss", "drawdown"):
            a, b = (z*z*paid(dict(pt, noise=z)).exponents()[key+"_rate"] for z in (256, 512))
            return (4*b-a)/3
        return paid(pt).cumulants()[key]

    points = [dict(mode=m, refill=r, sweep=p, displaced=x, move=j, noise=n, cost=c)
              for m in fw.MODE_NAMES for n in (0, 1, 3)
              for r, p, x, j, c in ((.25, .25, 1/64, 1, 1/32), (.25, .25, .25, 1, 1/32),
                                      (15/16, .25, .25, 1, 1/32), (.5, .5, .50, 2, 1/64),
                                      (.25, .75, .25, 1, 1/32))]
    result["moments"] = dict(formula=formula, reference=reference,
                              points=[dict(pt, key=i) for pt in points for i in range(4)])
    result["exponents"] = dict(formula=formula, reference=reference, points=[
        dict(pt, key=k) for pt in points if pt["noise"] == 0 and 1/8 < pt["displaced"]
        and pt["refill"] <= .5 for k in ("loss", "drawdown")])

    def carry(pt):
        r, p, x, j, c, y = (pt[k] for k in ("refill", "sweep", "displaced", "move", "cost", "resale"))
        d, g = (1-x)*p, 3-1/8
        opened = d*(1-r)
        a, b = opened*(1-y), (d+y)/2
        flat = -(1-x)*c+opened*(4-1/8-j+y*g-c)
        held = ((d+y)*g-d*j-(3-x)*c)/2
        return (b*flat+a*held)/(2*(a+b))

    result["carry"] = dict(formula=carry, reference=lambda pt: paid(pt).cumulants()[0],
                           points=[dict(pt, resale=y) for pt in points if pt["mode"] == "maker"
                                   and pt["noise"] == 1 for y in (0, .25, .5, .75, 1)])
    return result


def timing_cases():
    cases = {mode: [] for mode in fw.MODE_NAMES}

    def record(view, env, mode):
        cases[mode].append((view, env))
        return policy(view, env, mode)

    for mode in cases:
        for name in fw.PRESET_ROWS:
            env = fw.market_preset(name)
            fw.perpetual_path_call(env, mode, record, (240 if name == "Common" else 3)*env.decision,
                                   73900001)
        fw.gap_service(record, mode, .5, .25, .25, resale=.5)
        fw.backstop_service(record, mode, .5, 0, 0, noise=0, vacancy=1)
    return cases


def profile_definitions():
    tables = {}
    for mode, exposure, tickets, source in (
            ("maker", "(1−x)h", "(1−x)(1+h)/2", "Both legs rest."),
            ("taker", "x", "x", "No passive fills, new-lot markout or rewards."),
            ("mixed", "(1−x)h+x", "(1−x)(1+h)/2+x", "The offset crosses in §6.")):
        rows = {
            "Edge rate": ("μ=Λ′(0), m/2 in §6. Ticket rate λc="+tickets+".",
                          "With the orders fixed, slope −λc in c. About the extended zero c*, "
                          "sign c*−c and magnitude Θ(λc|c*−c|).", "numeric"),
            "Sources of edge": (
                "Fill z at P earns z(mid−P)+z(S−mid)−|z|f and zΔS on the joint move. "
                "Add q₋ΔS on existing stock and dated transfers, subtract every ticket. "+source,
                "Spread ±Θ(distance × volume), sign of z(mid−P). "
                "Basis and old mark signed by position. Fees −Θ(f × volume), reversed on rebates. "
                "Tickets −Θ(cλc). Funding signed Θ(|q|P₀|F(basis)|) per nonzero cutoff."+
                ("" if mode == "taker" else " New-lot loss −Θ(j_I × informed volume). "
                 "Pool +Θ(score share) at fixed pot."), "numeric"),
            "Variance rate": ("c₂=Λ″(0), (v+kN²)/2 in §8 with k="+exposure+".",
                              "At fixed k>0, +Θ(kN²) for large N.", "numeric"),
            "Sharpe rate": ("μ/√c₂, or m/√(2(v+kN²)) on visits.",
                            "Sign μ, magnitude Θ(|μ|/(N√k)) for large N. Undefined if idle.", "numeric"),
            "Signed skew time": ("T₃=c₃|c₃|/c₂³. Twice c₃ is α+βN² in §8.",
                                 "Sign β and Θ(N⁻²) for β≠0. Otherwise sign α and Θ(N⁻⁶), "
                                 "or identically zero.", "numeric"),
            "Kurtosis time": ("T₄=c₄/c₂². Twice c₄ has quartic coefficient k(1−3k).",
                              "Limit 2/k−6 seconds, signed Θ(1) unless k=1/3. Then the quadratic "
                              "or constant term fixes sign and Θ(N⁻²) or Θ(N⁻⁴), else zero.", "numeric"),
            "Terminal loss exponent": ("ι=−min_{θ≤0}Λ(θ) on the regular loss branch.",
                                       "At fixed positive μ on visits, ι ~ μ²/(kN²), +Θ(N⁻²). "
                                       "Zero for negative edge, infinite if idle.", "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 at the positive root for the endpoint buffer.",
                                  "At fixed positive μ on visits, R* ~ 4μ/(kN²), +Θ(N⁻²). "
                                  "Zero for negative edge, infinite if idle.", "numeric"),
            "Tail class": ("Physical fixed-date support and transform domain.",
                           "Common day and month, either sign, −log Pr(±Y_T>u w z₀)=+Θ_T(u log u). "
                           "Bounded if idle or over finitely many service visits.", "exact"),
            "Inventory": ("Calendar law, RMS √E q², bound z₀. Fitted relaxation −H_F/log|r₂|.",
                          "Visit RMS +Θ(z₀√k) at full resale. No boundary stock there. "
                          "For a slow fitted mode relaxation +Θ(H_F/(1−|r₂|)).", "numeric"),
            "Capital": ("C=m_init P₀ z₀ with operating credit.",
                        "+Θ(m_init P₀ z₀) including an idle account.", "exact"),
            "Capacity": ("μ₀=0, μₙ=μ₁ for whole n≥1 by the signed cap and reduction rule.",
                         "First increment signed Θ(|μ₁|), all further increments zero. "
                         "Left and right elasticities 1 and 0 at nonzero edge.", "numeric"),
            "Latency class": ("Supremum of spacings Δ with μ>0. Report evidence on the tested grid.",
                              "A prepositioned lot needs admission by its sweep. Under common "
                              "time dilation l, finite positive latency scales as +Θ(l).", "numeric"),
            "Time per event": ("Compare up to two gaps, or test one offset.",
                               "+Θ(1) with bounded sizes, ladder and precision.", "exact"),
            "Memory": ("Keep a single lot, its ticket, delivered prices and two event reports.",
                       "+Θ(1) words independent of market age.", "exact"),
            "Offline cost": ("Load size-mark probabilities and two forecasts.",
                             "+Θ(1) setup for at most three sizes.", "exact"),
        }
        for label, clock in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                f"For h={clock}, Y=ΔW, X=ΔS. Residualize X and X² separately on the other columns "
                "of (1,X,X²). β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "Regular standardized shape, signs of residual correlations ρᵢ. Magnitudes "
                "Θ(|ρ₁| SD(Y)/SD(X)) and Θ(|ρ₂| SD(Y)/Var(X)). Zero if idle and identified.", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Invert e₀ᵀ∏Mⱼ(θ/C)1 for strict loss, lower quantiles and "
                "signed bottom 5% mean splitting atoms. Differentiate its log for cumulants.",
                "Regular long horizons give mean sign μ and Θ(|μ|T/C), SD +Θ(√(c₂T)/C), "
                "skew ~sgn(T₃)√(|T₃|/T), excess ~T₄/T for nonzero rates. Q01,Q05,ES05 below "
                "and Q95,Q99 above mean by Θ(SD), Q50 within o(SD). Strict loss exp(−ιT+o(T)) "
                "at positive edge, tending to one at negative edge.", "numeric")
        for label, axis, scale in (
                ("Volatility", "Brownian σ", "Direct mean zero, diffusion variance +Θ(σ² E q²)."),
                ("Toxicity", "informed move j_I", "In §6 slope −(ah+bp)/2 per adverse tick."),
                ("Flow", "ordinary flow intercept", "At fixed visit law, edge scales linearly "
                 "with visits per second, sign m."),
                ("Fee", "both fees by (s−1)f_T", "Direct slope −f_T times paid volume per second."),
                ("Interval", "decision interval Δ", "Ordinary post lifetime Δ from effect. "
                 "Scaling all clocks together gives elasticity −1.")):
            rows[label+" sensitivity"] = (
                "Vary "+axis+". Paired ±⅛ and ±¼ secants for a∂ₐμ/μ, sign brackets for zeros.",
                scale+" Selection may reverse a slope. Near a smooth positive simple zero a*, "
                "elasticity ~a/(a−a*), magnitude Θ(a*/|a−a*|).", "numeric")
        tables[mode] = rows
    return tables


def verification_cases():
    evaluations = {m: {name: dict(GapProfile(env, m, policy).experiment(), supplement=supplemental_cells)
                       for name, env in fw.profile_markets().items()} for m in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
