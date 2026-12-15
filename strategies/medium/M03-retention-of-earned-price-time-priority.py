"""M03. Keep an earned place in a FIFO queue only while its remaining lots pay."""

from fractions import Fraction
from functools import partial
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def ahead(view, env, ticket):
    """Upper bound on earlier lots, and depth if rejoining, at publication."""
    image = fw.delivered_account_image(view, env)
    if (image is None or not fw.current_mesh_image(image.source, view.time, env)
            or not fw._reported_number(env.effect_delay) or env.effect_delay < 0
            or not isinstance(ticket, fw.KnownOrder) or not isinstance(ticket.order, fw.Instruction)
            or not isinstance(image.own_displayed, tuple) or len(image.own_displayed) > 2
            or not isinstance(view.book_events, tuple) or len(view.orders) > 2
            or not fw._integer(ticket.identifier) or ticket.identifier <= 0
            or not fw._reported_number(ticket.submitted) or ticket.submitted < 0
            or not fw._integer(ticket.remaining) or ticket.remaining <= 0
            or ticket.status not in ("live", "maker_fill") or ticket not in view.orders):
        return None
    order = ticket.order
    if (order.kind != "post_only" or order.priority_rate or order.reduce_only
            or not fw._integer(order.side) or not fw._integer(order.limit)
            or order.expiry_clock != "time" or ticket.remaining > order.lots
            or order.good_through is not None and image.source >= order.good_through):
        return None
    side, tick, n = int(order.side), int(order.limit), int(ticket.remaining)
    partial_fill = ticket.status == "maker_fill"
    initial = env.effect_at(ticket.submitted)
    if initial > image.source or partial_fill != (n < int(order.lots)):
        return None
    for row in image.own_displayed:
        if not isinstance(row, tuple) or len(row) != 4 or not all(map(fw._integer, row)):
            return None
    matching = tuple(row for row in image.own_displayed if row[1] == side)
    if matching != ((ticket.identifier, side, tick, n),):
        return None
    levels = image.best_two_levels()
    if levels is None:
        return None
    better = 0
    for price, size in levels[0 if side == 1 else 1]:
        if price == tick:
            break
        better += size
    else:
        return None
    if n > size:
        return None
    later = 0
    if not partial_fill:
        previous = 0
        for event in view.book_events[-32:]:
            if (not isinstance(event, fw.PublicBookEvent) or not fw._reported_number(event.source)
                    or event.source < previous
                    or event.kind not in ("add", "cancel") or not fw._integer(event.lots)
                    or event.lots <= 0 or not fw._integer(event.side) or event.side not in (-1, 1)
                    or not fw._integer(event.tick)):
                return None
            previous = event.source
            if event.side == side and event.tick == tick and initial < event.source <= image.source:
                change = int(event.lots)
                later = later + change if event.kind == "add" else max(0, later-change)
    outside = size - n
    return better + (0 if partial_fill else max(0, outside-later)), better + outside


def value(env, lots, earlier, surplus):
    """Expected cash for this side of a single fair-sign ordinary request."""
    volume, informed = env.reached_lots(lots, earlier, exact=True)
    return fw._band_number(env.grid.lot)*(volume*surplus-informed*fw._band_number(env.informed_move))/2


def maker_price(env, image, expiry, side, tick):
    fee = env.trading_fee("maker")
    account = image.account
    if account.tier_eligible and fw._decimal(expiry) < fw._decimal(account.fee_until):
        fee = account.maker_fee
    base, step = env.grid._all_in_grid(side, fee)
    return base+step*tick


def review(view, env, image, mark, slots):
    """Keep the original ID or request withdrawal. No new exposure before the last receipt."""
    effect = env.effect_at(view.time)
    cancel = fw._band_number(env.cancel_cost)
    requests = []
    seen = set()
    for ticket in view.orders:
        if (not isinstance(ticket, fw.KnownOrder) or not isinstance(ticket.order, fw.Instruction)
                or not fw._integer(ticket.identifier) or ticket.identifier <= 0
                or ticket.identifier in seen):
            return ()
        seen.add(ticket.identifier)
        old = ticket.order
        if (ticket.status not in ("live", "maker_fill") or ticket.cancel_due is not None
                or old.kind != "post_only" or old.expiry_clock != "time"
                or old.good_through is None or effect >= old.good_through):
            continue
        ranks = ahead(view, env, ticket)
        if ranks is not None:
            e = int(old.side)
            reservation = maker_price(env, image, old.good_through, e, int(old.limit))
            if value(env, int(ticket.remaining), ranks[0], e*(mark-reservation)) >= -cancel:
                continue
        requests.append(fw.CancelIntent(int(ticket.identifier)))
    return tuple(requests[:slots])


def policy(state, env, mode, *, clip=1, turnover=Fraction(1, 2)):
    """Compare the value of joining with a protected immediate execution."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if type(clip) is not int or clip < 1 or not fw._band_input(turnover) or not 0 <= turnover <= 1:
        raise ValueError("positive whole clip and a turnover probability required")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    image = fw.delivered_account_image(view, env)
    grid = env.grid
    if (image is None or image.external_fifo is not True or env.matching != "continuous"
            or env.batch_interval or env.passive_priority is not None or len(env.size_law) > 3
            or grid.minimum_notional or grid.minimum_size > grid.lot or not grid.can_report_lots(2)
            or not fw._reported_number(env.size_benchmark) or env.size_benchmark < grid.lot
            or not fw._reported_number(env.decision) or env.decision <= 0
            or not all(fw._reported_number(x) and x >= 0 for x in (env.taker_fee, env.new_cost,
                       env.cancel_cost, env.effect_delay, env.observation_delay, env.informed_move))
            or not fw._reported_number(env.maker_fee) or env.maker_fee > env.taker_fee
            or len(view.orders) > 2 or fw.current_pricing_image(image, view, env) is None):
        return ()
    lot = fw._band_number(grid.lot)
    q = fw._band_number(view.inventory)/lot
    if q.denominator != 1 or abs(q) > 1:
        return ()
    mark = fw._band_number(image.perp_mark)
    slots = env.max_messages
    if fw._decimal(view.time) < fw._decimal(image.account.message_reset):
        slots = min(slots, image.account.message_slots)
    if not slots:
        return ()
    if view.orders:
        intents = review(view, env, image, mark, slots) if mode != "taker" else ()
    elif not isinstance(image.own_displayed, tuple) or image.own_displayed:
        return ()
    else:
        intents = opening(env, image, mode, clip, fw._band_number(turnover), mark,
                          int(q), view.time, min(slots, env.max_orders))
    return tuple(fw.RoutedIntent("P1", o) for o in intents) if routed else tuple(intents)


def opening(env, image, mode, clip, r, mark, q, now, slots):
    """The only new passive price is the occupied best, even on a wide book."""
    grid, touch = env.grid, image.touch
    cost, cancel = map(fw._band_number, (env.new_cost, env.cancel_cost))
    expiry = float(fw._band_number(env.effect_at(now))+2*fw._band_number(env.decision))
    orders = []
    for side in ((-1, 1) if q > 0 else (1, -1)):
        lots = min(clip, 1-side*q)
        if not lots or len(orders) >= slots:
            continue
        bid, ask = (touch.bid, touch.bid_lots), (touch.ask, touch.ask_lots)
        (price, depth), (contra, offered) = (bid, ask) if side == 1 else (ask, bid)
        passive = maker_price(env, image, expiry, side, int(price))
        surplus = side*(mark-passive)
        front = max(value(env, lots, 0, surplus), -cancel)
        back = max(value(env, lots, int(depth), surplus), -cancel)
        join = r*front + (1-r)*back - cost
        base, step = grid._all_in_grid(side, image.account.taker_fee)
        immediate = base + step*int(contra)
        size = min(lots, int(offered))
        take = size*fw._band_number(grid.lot)*side*(mark-immediate)-cost
        if mode != "maker" and take >= max(0, join):
            reservation = immediate
        elif mode != "taker" and join > 0:
            reservation, size = passive, lots
        else:
            continue
        orders.append(fw.QuoteIntent(side, reservation, grid.units(size), good_through=expiry))
    return orders


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=1,
                              sample_interval=sample_interval)


class RetentionProfile(fw.InventoryProfile):
    """Keep each actual funding cutoff and retain pending-order information."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, 1)
        self.inactive = fw.preset_engine(env, "perpetual") is fw.reduced_path
        if self.inactive:
            self.options.update(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="outside FIFO unavailable, no orders"),
                                convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        def samples(horizon, seeds, step):
            args = (env, mode, algorithm, horizon)
            if physical_batch is not None:
                return physical_batch(inventory_trace, *args, seeds, sample_interval=step)
            return [inventory_trace(*args, s, sample_interval=step) for s in seeds]

        short = 12*env.decision
        return (samples(2*env.funding_period, range(71100001, 71100049), env.decision),
                samples(short, range(71200001, 71200513), short))

    def fitted(self, env, mode, algorithm, histories):
        return self.project(*histories, algorithm, split=("basis", "dislocation", "report"),
                            regression_seed=71600001, refine_loss=True)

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
                        trial=trial(12*env.decision, 71700001, 128))
        return self.projection_experiment(trial(env.funding_period, 71300001, 24),
                                          trial(12*env.decision, 71400001, 256),
                                          trial(env.funding_period, 71500001, 24))


def intervention_panel(env, mode, algorithm):
    return fw.PerpetualInterventions(env, mode, algorithm, lambda n: partial(policy, clip=n),
                                     base_lots=1, ceiling=2, seed=72100000, fee_cutoff=None)


def supplemental_cells(env, mode, algorithm, profile):
    if fw.preset_engine(env, "perpetual") is fw.reduced_path:
        cells = {label+" sensitivity": "zero edge and slope, undefined elasticity without FIFO"
                 for label in ("Volatility", "Toxicity", "Flow", "Fee", "Interval")}
        cells["Capacity"] = "no orders, zero marginal, undefined elasticity"
        cells["Latency class"] = "none · independent reach"
    else:
        cells = intervention_panel(env, mode, algorithm).run()
    cells.update({"Time per event": "≤2 sides, ≤32 events per review per side, ≤12 size terms",
                  "Memory": "1 holding, ≤2 commitments, 4 levels, 32 latest updates",
                  "Offline cost": "3 size classes at most, 1 turnover probability, 0 numerical solves"})
    return cells


def prepare_jobs(jobs, pool):
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, algorithm, horizon, **options), seeds, chunksize=1)

    prepared = []
    for job in jobs:
        mode, name, task = job
        if name == "Common" and task != "interventions":
            env = fw.market_preset(name)
            case = RetentionProfile(env, mode, policy)
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return prepared


def evaluate_inventory_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = RetentionProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


def visit_rates(mode, r, p, x, cost, cancel, move, noise):
    """Independent Taylor coefficients of the two-by-two wealth transform in §8."""
    def exponential(y):
        return np.array([y**i/math.factorial(i) for i in range(5)])

    def product(a, b):
        return np.convolve(a, b)[:5]

    one = exponential(0.)
    debit = exponential(-cost)
    removed = exponential(-cost-cancel)
    bill = r*debit + (1-r)*removed
    adverse = (1-p)*one + p*exponential(-move)
    favorable = (1-p)*one + p*exponential(move)
    earned = exponential(3/8-cost)
    if mode == "taker":
        a, b, c, d = one, 0*one, 0*one, (adverse+favorable)/2
    else:
        a = (1-r)*product(removed, bill)
        b = r*product(product(earned, adverse), bill)
        c = r*earned/2
        d = ((1-r)*product(removed, favorable) + product(bill, adverse))/2
    if mode == "maker":
        shifted = (debit, 0*one, 0*one, (one+debit)/2)
    else:
        buy = exponential(5/4-cost)
        exit_cost = cost if mode == "mixed" else 0
        shifted = (0*one, buy, exponential(5/4-cost-exit_cost)/2, one/2)
    a, b, c, d = ((1-x)*u+x*v for u, v in zip((a, b, c, d), shifted))
    shock = (exponential(noise)+exponential(-noise))/2
    b, d = product(b, shock), product(d, shock)
    trace, det = a+d, product(a, d)-product(b, c)
    root, log_root = one.copy(), 0*one
    for n in range(1, 5):
        # Coefficient n in root² − trace × root + determinant = 0.
        root[n] = (product(trace-root, root)[n]-det[n])/(2-trace[0])
        log_root[n] = root[n]-sum(i*log_root[i]*root[n-i] for i in range(1, n))/n
    return tuple(math.factorial(i)*log_root[i]/2 for i in range(1, 5))


def preference_claim():
    def formula(pt):
        r, p, j, c, d, g = (pt[k] for k in ("r", "p", "move", "cost", "cancel", "g"))
        q = 1-(1-p)*math.exp(-3*g/8)-p*math.exp(g*(j-3/8))
        h = p*math.expm1(g*(j-3/8))
        w = r+(1-r)*math.exp(g*d)
        if pt["test"] == "gain":
            return r*(3/8-p*j)-2*((1-r)*d+c)
        if pt["test"] == "fixed":
            return math.exp(2*g*c)*(1-r*q+(1-r)*h)
        return math.exp(2*g*c)*w*(w-r*q)

    def reference(pt):
        def hold(view, env, mode):
            return () if view.orders else policy(view, env, mode)
        k = fw.retention_service(hold if pt["test"] == "fixed" else policy, pt["mode"],
                                 pt["r"], pt["p"], move=pt["move"], cost=pt["cost"],
                                 cancel=pt["cancel"])
        if pt["test"] == "gain":
            return k.finite_mean(2, initial=1)
        return k.finite(2, -pt["g"], initial=1)

    return dict(formula=formula, reference=reference, points=[
        dict(mode=m, r=r, p=p, move=j, cost=c, cancel=d, g=g, test=t)
        for m in ("maker", "mixed") for g in (.005, .01, .02) for t in ("gain", "fixed", "review")
        for r, p, j, c, d in ((.5, 1/8, 1, 1/256, 1/256), (.25, 1/16, 2, 1/256, 1/512),
                               (.75, 1/4, 1, 1/128, 1/256))])


def claims():
    def executed(pt):
        env = fw.market_preset("Common")
        return value(env, pt["lots"], pt["ahead"], Fraction(str(pt["surplus"])))

    def by_lot(pt):
        env = fw.market_preset("Common")
        return sum(weight*(pt["surplus"]-env.informed_chance(size)*env.informed_move)*env.grid.lot/2
                   for i in range(1, 1+pt["lots"]) for size, weight in env.size_law
                   if size >= pt["ahead"]+i)

    tests = {"reach": dict(formula=executed, reference=by_lot,
                           points=[dict(lots=n, ahead=h, surplus=s) for n in (1, 2)
                                   for h in range(6) for s in (-.0001, .00002, .0001)]),
             "preference": preference_claim()}
    kernels = {}

    def fifo(mode, r, p, x, cost, cancel, move, noise):
        key = mode, r, p, x, cost, cancel, move, noise
        if key not in kernels:
            kernels[key] = fw.retention_service(policy, mode, r, p, x,
                                  cost=cost, cancel=cancel, move=move, noise=noise)
        return kernels[key]

    def formula(pt):
        key = pt.pop("key")
        if key == "relaxation":
            x = pt["x"]
            k = (pt["mode"] != "taker")*(1-x)*pt["r"] + (pt["mode"] != "maker")*x
            return -2/math.log1p(-k/2)
        rates = visit_rates(**pt)
        if key == "loss":
            return 1.5*rates[0]**2
        if key == "drawdown":
            return 6*rates[0]
        return rates[key]

    def reference(pt):
        key = pt.pop("key")
        if key in ("loss", "drawdown"):
            lo, hi = (j*j*fifo(**dict(pt, noise=j)).exponents()[key+"_rate"] for j in (128, 256))
            return (4*hi-lo)/3
        kernel = fifo(**pt)
        return kernel.relaxation() if key == "relaxation" else kernel.cumulants()[key]

    points = [dict(mode=m, r=7/8, p=1/64, x=x, cost=1/32, cancel=1/256, move=1, noise=j)
              for m in fw.MODE_NAMES for x in (1/16, 1/2, 63/64) for j in (0, 1)]
    tests["frontier"] = dict(formula=formula, reference=reference,
                             points=[dict(pt, key=k) for pt in points for k in (0, 1, 2, 3, "relaxation")])
    tests["exponents"] = dict(formula=formula, reference=reference, points=[
        dict(pt, key=k) for pt in points if pt["noise"] == 0 and pt["x"] < .8
        for k in ("loss", "drawdown")])
    return tests


def timing_cases():
    cases = {m: [] for m in fw.MODE_NAMES}

    def record(view, env, mode):
        cases[mode].append((view, env))
        return policy(view, env, mode)

    for mode in cases:
        for name in fw.PRESET_ROWS:
            env = fw.market_preset(name)
            fw.perpetual_path_call(env, mode, record, (120 if name == "Common" else 3)*env.decision,
                                   71900001)
        fw.retention_service(record, mode, .5, .125, .25)
    return cases


def profile_definitions():
    tables = {}
    for mode, k, mean, ticket, income in (
            ("maker", "(1−x)r", "[2(1−x)G−xc]/3", "[2(1−x)+x]/3", "No immediate fills."),
            ("taker", "x", "xB/3", "x/3", "No passive scores, cancellations or joint information moves."),
            ("mixed", "(1−x)r+x", "[2(1−x)G+x(B−c/2)]/3", "[2(1−x)+1.5x]/3",
             "Include the extra post after an immediate reduction.")):
        rows = {
            "Edge rate": ("μ=Λ′(0). In §6 μ="+mean+" with placement rate b="+ticket+".",
                          "Within that cell ∂μ/∂c=−b. Around the extended zero c*, sign c*−c, "
                          "magnitude Θ(b|c*−c|).", "numeric"),
            "Sources of edge": (
                "Fill z at P earns z(mid−P)+z(S−mid)−|z|f plus zΔS on joint moves. "
                "Include q₋ΔS on old holdings, dated transfers and all submissions. "+income,
                "Charges −Θ(f × shares/s), reversed for rebates. Placement −Θ(cb). "
                "Funding signed Θ(|q| P₀ |F(basis)|) per nonzero cutoff."+
                ("" if mode == "taker" else " Withdrawal −Θ(d × cancels/s), new-lot shock "
                 "−Θ(j_I × informed fill volume/s), fixed pool +Θ(score share)."), "numeric"),
            "Variance rate": ("c₂=Λ″(0). In §8 v/2 includes covariance across visits.",
                              "At fixed k="+k+" independent closing noise adds N²/3, +Θ(N²).", "numeric"),
            "Sharpe rate": ("μ/√c₂ for c₂>0, m/√(2v) in §8.",
                            "Sign μ, magnitude Θ(|μ|/N) for large N. Undefined when idle.", "numeric"),
            "Signed skew time": ("T₃=c₃|c₃|/c₂³. On visits c₃=α+βN² from §8.",
                                 "Sign β, Θ(N⁻²) if β≠0. Else sign α and Θ(N⁻⁶) or zero.", "numeric"),
            "Kurtosis time": ("T₄=c₄/c₂². On visits c₄ has N⁴ coefficient 4/(9k)−1.",
                              "Limit 4/k−9 seconds, signed Θ(1) for k≠4/9. At equality the N² "
                              "or constant term gives its sign and Θ(N⁻²) or Θ(N⁻⁴), else zero.", "numeric"),
            "Terminal loss exponent": ("ι=−min_{θ≤0}Λ(θ) for regular accessible strict loss.",
                                       "For μ>0 on visits ι ~ 3μ²/(2N²), +Θ(N⁻²). Zero at negative "
                                       "edge, infinite if idle.", "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 at the regular positive root for the fitted endpoint buffer.",
                                  "For μ>0 on visits R* ~ 6μ/N², +Θ(N⁻²). Zero at negative "
                                  "edge, infinite if idle.", "numeric"),
            "Tail class": ("Physical fixed-date support and tilt domain.",
                           "Common day and month, either sign, −log Pr(±Y_T>u w z₀)=+Θ_T(u log u). "
                           "Bounded on idle paths and finitely many visits.", "exact"),
            "Inventory": ("Time law, RMS √E q², fitted relaxation −H_F/log|r₂|. In §6 k="+k+".",
                          "Visit limit z₀, RMS √(2/3)z₀, +Θ(z₀). Relaxation −2/log(1−k/2) s, "
                          "+Θ(1/k). No decaying mode if idle.", "numeric"),
            "Capital": ("C=m_init P₀ z₀ with operating credit.",
                        "+Θ(m_init P₀ z₀), also on idle accounts.", "exact"),
            "Capacity": ("At clip one and nonzero μ, left elasticity 1, right (μ₂−μ₁)/μ₁.",
                         "Fixed V: extra lot contribution Θ(z₀ × |conditional net surplus| × reach), "
                         "sign of that surplus. Total marginal may reverse, zero above two.", "numeric"),
            "Latency class": ("Supremum of Δ with positive paid edge, lower bound on tested grid.",
                              "An earlier decision releases a rear only if its effect precedes demand. "
                              "Under common time dilation l, finite positive latency scales as +Θ(l).", "numeric"),
            "Time per event": ("Scan two sides and at most 32 tape events per reviewed order.",
                               "+Θ(1) operations at the stated support and precision.", "exact"),
            "Memory": ("Bounded event suffix and ladder, one position and two orders.",
                       "+Θ(1) words independent of the account age.", "exact"),
            "Offline cost": ("Read size-specific loss and turnover assumptions.",
                             "+Θ(1) setup for one to three sizes.", "exact"),
        }
        for label, clock in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                f"For h={clock}, Y=ΔW, X=ΔS. Residualize each of X,X² on the remaining columns of "
                "(1,X,X²). β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "At fixed regular standardized shape, signs of residual correlations ρᵢ. "
                "Magnitudes Θ(|ρ₁| SD(Y)/SD(X)) and Θ(|ρ₂| SD(Y)/Var(X)). "
                "Zero on flat paths where identified.", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Invert e₀ᵀ∏Mⱼ(θ/C)1 from empty for strict loss, lower quantiles "
                "and signed bottom 5% mean splitting atoms. Differentiate log for cumulants.",
                "Regular long horizons: mean sign μ and Θ(|μ|T/C), SD +Θ(√(c₂T)/C), "
                "skew ~sgn(T₃)√(|T₃|/T), excess ~T₄/T at nonzero rates. Q01,Q05,ES05 below and "
                "Q95,Q99 above mean by Θ(SD), Q50 within o(SD). Strict loss exp(−ιT+o(T)) for "
                "positive edge, tends to one at negative edge.", "numeric")
        for label, axis, scale in (
                ("Volatility", "Brownian σ", "Old diffusion variance +Θ(σ² E q²), zero direct mean."),
                ("Toxicity", "informed move j_I", "Frozen passive debit −Θ(j_I × informed volume)."),
                ("Flow", "ordinary arrival intercept", "The value per ordinary opportunity has no direct "
                 "rate dependence. Scaling the entire visit frequency scales edge linearly."),
                ("Fee", "both fees by (s−1)f_T", "Direct slope −f_T times paid volume per second."),
                ("Interval", "decision interval Δ", "Time to passive expiry 2Δ from effect. "
                 "Dilating all clocks gives elasticity −1.")):
            rows[label+" sensitivity"] = (
                "Vary "+axis+". Paired ±⅛ and ±¼ secants for a∂ₐμ/μ, sign brackets for zeros.",
                scale+" Orders and selection can change total slopes. Near a smooth positive simple "
                "zero a*, elasticity ~a/(a−a*), magnitude Θ(a*/|a−a*|).", "numeric")
        tables[mode] = rows
    return tables


def verification_cases():
    evaluations = {m: {name: dict(RetentionProfile(env, m, policy).experiment(), supplement=supplemental_cells)
                       for name, env in fw.profile_markets().items()} for m in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions, prepare_jobs=prepare_jobs)
