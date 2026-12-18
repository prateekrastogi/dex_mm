"""H02. Decide whether to pay for a one-lot observation of price-sensitive demand."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import gc
from itertools import product
import json
import math
from pathlib import Path
import sys
from types import MappingProxyType

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
IDLE = (-1, 0)
RISK = Fraction(1, 32)


def additional_markets():
    return {name: fw.probe_preset(name, distance=d, activity=x, early=r, survival=t,
                                  late=p, adverse=a, move=j, reach=reach)
            for name, d, x, r, t, p, a, j, reach in (
                ("Selective demand", 0, 15/16, 1, 1, 3/4, 12, 3, 9/64),
                ("Occasional contact", 2, 3/4, 1/2, 15/16, 1/2, 4, 3, 9/64),
                ("Deep concession", 6, 15/16, 1, 1, 7/8, 1, 2, 1/4))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    k, j, a = fw.execution_estimates(estimates)
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), j, a


def _prices(mode):
    return {"maker": (1, 2), "taker": (0,), "mixed": (0, 1, 2)}[mode]


def _continuations(mode, q, clip):
    yield IDLE
    for n in range(1, 1+min(2-q, clip)):
        for index in _prices(mode):
            yield index, n


def _rows(env, mode, forecast, clip, grid=None):
    """Posterior expected proceeds conditional on each possible private response."""
    law = env.customer_demand
    reach, j, adverse = forecast
    risk = RISK*j*j
    c = num(env.new_cost)
    friction = 2*num(env.maker_fee)+int(mode == "taker")
    for d in (0, *(1+a for a in _prices(mode))):
        rows = {}
        for label, (bad, good) in law.responses(d, reach).items():
            if not bad+good:
                continue
            posterior = num(bad)/(bad+good)
            b = posterior if grid is None else Fraction(round(grid*posterior), grid)
            q = int(label == "hit")
            charge = friction+(2*b-1)*adverse
            base = q*(d-charge-risk)-c*((d != 0)+q)
            actions = {IDLE: base}
            for a, n in _continuations(mode, q, clip):
                if n:
                    _, one, two = law.available(a, reach)
                    m = one+n*two
                    square = one+n*n*two
                    actions[a, n] = (base-c+(law.distance+a-charge-2*risk*q)*m
                                     -risk*square-c*(one+two)*(1-q))
            rows[label] = (num(bad+good)/2, posterior, actions)
        yield d, rows


@lru_cache(maxsize=512)
def _solve(env, mode, forecast, clip=2, grid=None):
    best = None
    for d, rows in _rows(env, mode, forecast, clip, grid):
        follow = {label: max(scores, key=scores.get) for label, (_, _, scores) in rows.items()}
        value = sum(w*scores[follow[label]] for label, (w, _, scores) in rows.items())
        if best is None or value > best[0]:
            best = value, d, MappingProxyType(follow)
    return best


def _response(record, env, side, opening, source, distance, size, stage, lag):
    """No update from an unverified report. A delivered print is part of the same trial."""
    if not size:
        return ("idle", 0) if record is None else None
    law = env.customer_demand
    if not isinstance(record, fw.ProbeReport) or not isinstance(record.order, fw.Instruction):
        return None
    t = float(num(source)+law.slot//4+lag)
    effect, cutoff = env.effect_at(t), source+3*law.slot/4
    o = record.order
    post = distance > (law.distance if stage else 1)
    tick = opening-side*distance
    if (not isinstance(o.kind, str) or not isinstance(o.expiry_clock, str)
            or type(record.denied) is not bool or not all(map(fw._reported_number,
            (record.submitted, record.final, record.fee, o.good_through)))
            or not all(map(fw._integer, (o.side, o.limit, o.lots, o.priority_rate)))
            or o.reduce_only is not False or num(record.submitted) != num(t)
            or num(o.good_through) != num(cutoff)
            or o != fw.Instruction(side, "post_only" if post else "ioc", tick, size, False, cutoff)):
        return None
    if record.denied:
        if stage or record.live is not None or num(record.final) != num(effect) or record.trade is not None or record.fee:
            return None
        return "denied", 0
    final = cutoff if post else effect
    if num(record.final) != num(final) or (post and (not fw._reported_number(record.live) or num(record.live) != num(effect))
                                or not post and record.live is not None):
        return None
    if record.trade is None:
        return ("miss", 0) if not record.fee else None
    if not isinstance(record.trade, fw.PublicTrade) or not fw._integer(record.trade.lots):
        return None
    n = int(record.trade.lots)
    expected = fw.PublicTrade(final, -side if post else side, tick, n)
    if not 1 <= n <= size or not fw._same_receipt(record.trade, expected) or num(record.fee) != n*num(env.maker_fee):
        return None
    return "hit", n


def policy(state, env, mode, *, clip=2, estimates=None):
    """Bind one admission plan to the actual contract, role, clip and forecasts."""
    if not isinstance(mode, str) or mode not in fw.MODE_NAMES or not fw._integer(clip) or clip not in (1, 2):
        raise ValueError("invalid order role or clip")
    if not isinstance(env.customer_demand, fw.ProbeSession):
        return ()
    clip = int(clip)
    est = fw.execution_estimates(truth(env) if estimates is None else estimates)
    chosen = _solve(env, mode, _forecast(env, est), clip)
    return _dispatch(state, env, mode, estimates=est, plan=chosen, clip=clip, expected=(env, mode))


def _dispatch(state, env, mode, *, plan, expected, clip=2, estimates=None):
    """Only the private comparison runs may hold a different plan fixed."""
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return fw.bind_policy(_dispatch, estimates=estimates, plan=plan, clip=clip, expected=expected)
    if (not isinstance(state, fw.ProbeWindow) or state.stopped is not False
            or not isinstance(state.pending, tuple) or state.pending or not fw._band_input(state.lag)
            or not isinstance(state.history, tuple) or len(state.history) > 2
            or not isinstance(state.touch, fw.Touch) or not fw._reported_number(state.time)
            or not fw._reported_number(state.source)
            or not all(map(fw._integer, (state.side, state.opening, state.mark, state.inventory)))
            or state.side not in (-1, 1)):
        return ()
    i, h = len(state.history), law.slot
    source = fw._grid_scalar(state.source)
    start, lag = source-i*h, num(state.lag)
    e, m, initial = int(state.side), int(state.mark), int(state.opening)
    if (not 0 <= lag <= h//4 or start % (3*h) or not law.supports_visit(start)
            or num(state.time) != num(float(num(source)+h//4+lag))
            or not law.in_window(source, fw._grid_scalar(state.time), env)
            or state.touch != law.touch(i, m, e) or (i != 2 and m != initial)):
        return ()
    _, d, follow = plan
    distance, size = d, int(d > 0)
    q = 0
    for j, record in enumerate(state.history):
        result = _response(record, env, e, initial, start+j*h, distance, size, j, lag)
        if result is None:
            return ()
        label, fill = result
        q += fill
        if not j:
            if label not in follow:
                return ()
            a, size = follow[label]
            distance = law.distance+a
    if int(state.inventory) != e*q or q > 2:
        return ()
    if i == 2:
        distance, size, e = -int(mode == "taker"), q, -e
    elif size > min(clip, 2-q):
        return ()
    if not size:
        return ()
    if mode == "maker" and i != 2 and distance <= (law.distance if i else 1):
        raise ValueError("maker plan must improve on its own side")
    if mode == "taker" and i != 2 and distance != (law.distance if i else 1):
        raise ValueError("taker plan lacks an executable contra price")
    limit = m-e*distance
    return (fw.QuoteIntent(e, limit+e*num(env.maker_fee), size, good_through=source+3*h/4,
                           reduce_only=i == 2),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ProbeRound(env.decision).timing(env, mode, algorithm)


def experiment(env, mode, algorithm=policy):
    active = isinstance(env.customer_demand, fw.ProbeSession)
    if active:
        model = fw.ProbeRound(env.decision)
        states = model.states(env)
        options = model.timing(env, mode, algorithm)
        start = "flat, before the independent nomination, hidden sign and admission"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="flat without the price-sensitive appointments"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no diagnostic service"
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=6*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/800 for j in (-4, -3, -2, -1, 1, 2, 3, 4)),
                 paths=131072 if active else 64, seed=52011203)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _paid(env, mode, forecast, d, label, action):
    """Independent score check by summing actual filled quantities and marked unit gains."""
    law = env.customer_demand
    reach, j, adverse = forecast
    a, n = action
    q = int(label == "hit")
    fee = 2*num(env.maker_fee)+int(mode == "taker")
    weights = law.responses(d, reach)[label]
    for depth, prob in enumerate(law.available(a, reach)):
        k = min(n, depth)
        total = q+k
        cost = ((d > 0)+(n > 0)+(total > 0))*num(env.new_cost)
        base = d*q+(law.distance+a)*k-fee*total-cost
        for sign, w in zip((1, -1), weights):
            if w and prob:
                for innovation in (-j, j):
                    gain = base+total*(innovation-sign*adverse)
                    yield Fraction(w*prob, 4), gain, total, sign, k


def _audit_menu(env, mode, forecast):
    """Enumerate every deterministic offer and report-contingent extension, including the rivals."""
    best, count = {}, 0
    for d, rows in _rows(env, mode, forecast, 2):
        table = {}
        for label, (weight, _, actions) in rows.items():
            table[label] = {}
            for action, score in actions.items():
                value = sum(p*(gain-RISK*forecast[1]**2*held**2)
                            for p, gain, held, _, _ in _paid(env, mode, forecast, d, label, action))
                if value != weight*score:
                    raise ArithmeticError("inconsistent conditional size or continuation charge")
                table[label][action] = value
        for actions in product(*table.values()):
            count += 1
            follow = dict(zip(table, actions))
            value = sum(table[key][action] for key, action in follow.items())
            rejected = follow.get("denied", IDLE)
            missed = follow.get("miss", IDLE)
            allow = {"full": True, "pooled": rejected == missed,
                     "one": all(n+int(label == "hit") <= 1 for label, (_, n) in follow.items()),
                     "veto": not (rejected[1] and missed[1]) or rejected[1] == missed[1],
                     "skip": d == 0}
            for key, ok in allow.items():
                if ok and (key not in best or value > best[key][0]):
                    best[key] = value, d, follow
    return count, best


def _distribution(env, mode, plan):
    _, d, follow = plan
    forecast = _forecast(env, truth(env))
    for label, action in follow.items():
        yield from _paid(env, mode, forecast, d, label, action)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ProbeSession):
        return 0.
    plan = algorithm(env.customer_demand, env, mode).keywords["plan"]
    rows = _distribution(env, mode, plan)
    n, remainder = divmod(horizon, env.decision)
    if state or remainder:
        raise ValueError("conditional check starts flat at a complete visit boundary")
    if theta is None:
        return n*float(sum(p*y for p, y, *_ in rows))
    return n*math.log(math.fsum(float(p)*math.exp(theta*float(y)) for p, y, *_ in rows))


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    model = fw.ProbeRound(env.decision)
    forecast = _forecast(env, estimates)
    count, plans = _audit_menu(env, mode, forecast)
    expected = {"maker": 155, "taker": 21, "mixed": 595}
    yield "complete plan count error", abs(count-expected[mode]), 0
    plan = algorithm.keywords["plan"]
    yield "optimal report-contingent plan mismatch", int(plan != plans["full"]), 0
    actual = tuple(model.visits(env, mode, algorithm))
    physical = sum(row.weight*(sum(row.cash)-RISK*num(env.news_move)**2*row.exposure**2)
                   for row in actual)
    optimal = _solve(env, mode, _forecast(env, truth(env)))[0]
    error = abs(optimal-physical) if tuple(estimates) == truth(env) else max(0, physical-optimal)
    yield "physical score above optimum or control mismatch", error, 0
    target = {}
    for p, y, held, *_ in _distribution(env, mode, plan):
        target[y, held] = target.get((y, held), 0)+p
    for row in actual:
        key = sum(row.cash), abs(row.exposure)
        target[key] = target.get(key, 0)-row.weight
    yield "joint payment and exposure mass residual", sum(map(abs, target.values())), 0
    kernel = fw.compile_policy(model, (0,), env, mode, algorithm)
    rates = kernel.cumulants()
    contours = np.array(fw.check_cauchy_derivatives(kernel, (.012, .016)))
    scale = np.where(rates == 0, 1., abs(rates))
    yield "two contours through order four", float(np.max(abs(contours-rates)/scale)), 1.e-6


def _flow(env, mode, plan):
    """Quadratic in the shared activity probability with the original plan held fixed."""
    def mean(x):
        law = replace(env.customer_demand, activity=x)
        physical = replace(env, customer_demand=law)
        return sum(p*y for p, y, *_ in _distribution(physical, mode, plan))
    lo, hi = Fraction(0), Fraction(1)
    a, end, mid = mean(lo), mean(hi), mean(Fraction(1, 2))
    c = 2*(end+a-2*mid)
    b = end-a-c
    def at(x):
        return a+x*(b+x*c)
    if not a < 0 < end:
        raise ArithmeticError("activity boundary needs a separate sign analysis")
    x = env.customer_demand.activity
    if not c:
        lo = hi = -a/b
    else:
        for _ in range(48):
            middle = (lo+hi)/2
            if at(middle) > 0:
                hi = middle
            else:
                lo = middle
    return at(x), x*(b+2*c*x), (lo+hi)/2, (a, b, c)


def _served(period, cycle):
    ratio = num(period)/cycle
    a, b = ratio.numerator, ratio.denominator
    return Fraction(min(a, b//12+1), a)


def supplement(env, mode, algorithm, profile):
    result = {"Time per event": "≤2 reports, 1 table read, ≤1 ticket",
              "Memory": "≤3 follow-ups and 2 prior reports, 1 active order",
              "Offline cost": "≤4 first actions, ≤10 responses, ≤7 options per response"}
    if not isinstance(env.customer_demand, fw.ProbeSession):
        result.update({key: "0 edge, undefined elasticity, no service or break"
                       for key in fw.PROFILE_METRICS[15:21]})
        result["Latency class"] = "none"
        return result
    bound = algorithm(env.customer_demand, env, mode)
    plan = bound.keywords["plan"]
    forecast = _forecast(env, bound.keywords["estimates"])
    small = _solve(env, mode, forecast, 1)
    one = sum(p*y for p, y, *_ in _distribution(env, mode, small))
    data = tuple(_distribution(env, mode, plan))
    total = sum(p*n for p, _, n, _, _ in data)
    mean = sum(p*y for p, y, *_ in data)
    change = -sum(p*n*z for p, _, n, z, _ in data)
    if not math.isclose(float(mean)/env.decision, profile["edge"], rel_tol=1.e-12):
        raise ArithmeticError("physical and conditional paid means differ")
    fmt = lambda x: fw.number(float(x))
    if not total:
        if mean:
            raise ArithmeticError("a costly unsuccessful test needs its own elasticities")
        result.update({key: "0 edge, flat plan, undefined elasticity, no break"
                       for key in fw.PROFILE_METRICS[15:21]})
        result["Capacity"] = f"1, 2 lots earn {fmt(one)}, 0, undefined elasticity at 2"
        result["Latency class"] = "none"
        return result
    revenue, slope, zero, _ = _flow(env, mode, plan)
    if mean != revenue or mean <= 0:
        raise ArithmeticError("verify the operating region and roots")
    adverse, fee = num(env.informed_move), num(env.maker_fee)
    critical = adverse-mean/change if change else -1
    boundary = (f"zero A={fmt(critical)}, ticks [{math.floor(critical)}, {math.ceil(critical)}]"
                if critical >= 0 else "no nonnegative break")
    optimum = "2" if mean > one else "1" if one > mean else "1 and 2"
    result.update({
        "Capacity": (f"1, 2 lots earn {fmt(one)}, {fmt(mean)} per visit, best {optimum}, "
                     f"left {fmt(2*(mean-one)/mean)}, plateau beyond 2"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": f"E={fmt(adverse*change/mean)}, {boundary}",
        "Flow sensitivity": f"E={fmt(slope/mean)}, zero x={fmt(zero)}",
        "Fee sensitivity": (f"E={fmt(-2*fee*total/mean)}, zero f={fmt(fee+mean/(2*total))}, "
                            f"slope {fmt(-2*total/env.decision)} per s per tick"),
        "Interval sensitivity": (f"E undefined at {env.decision:g} s, either limit "
                                 f"{fmt(mean/(12*num(env.decision)))}/s, extra lag ≤20 s"),
        "Latency class": "min, through 300 s on rational timers"})
    return result


def definitions():
    out = {}
    for mode in fw.MODE_NAMES:
        fourth = ("Negative" if mode == "taker" else
                  "Negative on Selective and Deep, positive on Occasional")
        size = "Zero on Occasional, positive elsewhere" if mode == "taker" else "Positive"
        roi = "Mass [uᵏ]G(u)ⁿ at kU/(8C), strict k<0, CDF inverse and fractional 5% atom."
        order = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), positive skew Θ(n⁻½), signed excess as T₄ "
                 "Θ(n⁻¹). Outer quantile gaps ±Θ(SD), median o(SD), ES gap −Θ(SD), "
                 "−log loss +Θ(nLι). Flat zero, shape undefined.")
        out[mode] = {
            "Edge rate": ("mU/L, m=E[Y] from the two conditional order sizes.",
                          "Positive Θ((B−H)U/L) at baseline, idle zero.", "exact"),
            "Sources of edge": ("U/L times E[(d−5/2)q+(a−3/2)k−bQ, −2fQ, "
                                "5q/2+(D+3/2)k, 0, −AzQ, 0, 0, −cK].",
                                "Spread −Θ(F), fees −Θ(fF), basis +Θ(F), "
                                "mark +Θ(A abs(E[zQ])) on Selective and zero elsewhere, "
                                "tickets −Θ(c E[K]) in U/L. Other and idle channels zero.", "exact"),
            "Variance rate": ("VU²/L, V=Var(Y).",
                              "Positive Θ(J²E[Q²]U²/L) as J grows at fixed choices, idle zero.", "exact"),
            "Sharpe rate": ("m/√(LV).", "Positive Θ(m/(J√(L E[Q²]))) in this limit. Idle undefined.", "exact"),
            "Signed skew time": ("L sign(k₃)k₃²/V³.", "Positive Θ(L) locally, idle undefined.", "exact"),
            "Kurtosis time": ("L k₄/V².", fourth+" Θ(L) locally, idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(uY)/L for u≤0.",
                                       "Positive Θ(m²/(VL)) near regular zero from above, idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R* solving E exp(−R*UY)=1.",
                                  "Positive Θ(m/(UV)) at that break, idle infinite.", "numeric"),
            "Tail class": ("Two lots through one bounded shock, ≤3 tickets, ≤4 executed lots.",
                           "Bounded, extremes ±Θ(nU) over n visits. Flat constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−E[zQ]z₀/(Aτ).",
                                            "Positive Θ(z₀/(Aτ)) on Selective, zero otherwise.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive relaxation horizon.",
                                              "Undefined at zero renewal memory, including idle.", "exact"),
            "Inventory": ("Quarter-slot weights wᵢ in §8, RMS z₀√Σi²wᵢ, bound z₀ max abs(i), relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), idle zero.", "exact"),
            "Capital": ("2m_init P₀z₀ before credit draws.", "Positive Θ(m_init P₀z₀) even when idle.", "exact"),
            "One-day ROI": (roi, order, "numeric"),
            "Thirty-day ROI": (roi, order, "numeric"),
            "Capacity": ("Resolve for clip 1 or 2, E₂⁻=2(m₂−m₁)/m₂. Right zero.",
                         size+" Θ(1) where nonzero, cap 2, idle undefined.", "exact"),
            "Volatility sensitivity": ("∂m/∂J=E[jQ]=0 at fixed plan.", "Zero, no break. Idle undefined.", "exact"),
            "Toxicity sensitivity": ("E=−A E[zQ]/m, formal A*=A+m/E[zQ] if E[zQ]≠0.",
                                     "Positive Θ(A abs(E[zQ])/m) on Selective, zero elsewhere. Idle undefined.", "exact"),
            "Flow sensitivity": ("m=u₀+u₁x+u₂x², E=x(u₁+2u₂x)/m, bracket the sign change.",
                                 "Positive Θ(x/(x−x*)) at a simple break, idle undefined.", "numeric"),
            "Fee sensitivity": ("Both fees f. E=−2fF/m, f*=f+m/(2F).",
                                "Negative Θ(fF/m), break at positive Θ(1) ticks, idle undefined.", "exact"),
            "Interval sensitivity": ("Δ/L=u/v reduced. Serve min(u,1+⌊v/12⌋)/u visits.",
                                     "Isolated aligned maximum, loss Θ(mU/L) on detuning. Idle undefined.", "exact"),
            "Latency class": ("Supremum of allowed timers with positive mean.",
                              "Minutes, positive through 300 s on active cases, idle none.", "exact"),
            "Time per event": ("Check two records and apply the maximizing entry.",
                               "Θ(1) for the bounded receipt alphabet.", "exact"),
            "Memory": ("Store the chosen probe and one decision per possible report.",
                       "Θ(Bᵣ) live plan words for Bᵣ reports. Idle Θ(1).", "exact"),
            "Offline cost": ("First menu B₀ times reports Bᵣ times late menu B₁.",
                             "Θ(B₀BᵣB₁) arithmetic with fixed denominator widths, idle Θ(1).", "exact")}
    return out

@lru_cache(maxsize=12)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    model = fw.ProbeRound(env.decision)
    bound = policy(law, env, mode)
    plan = bound.keywords["plan"]
    value, d, follow = plan
    kernel = fw.compile_policy(model, (0,), env, mode, bound)
    physical = tuple(model.visits(env, mode, bound))
    data = tuple(_distribution(env, mode, plan))
    m = sum(p*y for p, y, *_ in data)
    v, k3, raw = [sum(p*(y-m)**r for p, y, *_ in data) for r in (2, 3, 4)]
    checks = {f"c{i}": (result, rate*env.decision)
              for i, (result, rate) in enumerate(zip((m, v, k3, raw-3*v*v), kernel.cumulants()), 1)}
    checks["optimal"] = (value, sum(t.weight*(sum(t.cash)-RISK*num(env.news_move)**2*t.exposure**2)
                                    for t in physical))
    charge = num(env.new_cost)
    spread = basis = tickets = total = adverse = integrated = 0
    for label, action in follow.items():
        a, n = action
        q = int(label == "hit")
        t0, t1, t2 = 2+int(d > 1), 6+int(a > 0), 10+int(mode != "taker")
        for p, y, held, z, k in _paid(env, mode, _forecast(env, truth(env)), d, label, action):
            spread += p*((d-Fraction(5, 2))*q+(a-Fraction(3, 2))*k-(mode == "taker")*held)
            basis += p*(5*q+(2*law.distance+3)*k)/2
            tickets += p*((d > 0)+(n > 0)+(held > 0))
            total += p*held
            adverse += p*z*held
            integrated += p*((t1-t0)*q+(t2-t1)*held*held)/12
    checks["inventory"] = (integrated, sum(t.weight*sum(q*q*h for q, h in t.quarters)/12
                                             for t in physical))
    checks["curvature"] = (-adverse/num(env.informed_move),
                           fw.joint_convexity(kernel, env.decision)["gamma"])
    targets = (spread, -2*num(env.maker_fee)*total, basis, 0, -num(env.informed_move)*adverse,
               0, 0, -charge*tickets)
    for i, key in enumerate(model.channels):
        checks[key] = targets[i], sum(t.weight*t.cash[i] for t in physical)

    def changed(market, chosen=plan):
        frozen = partial(_dispatch, plan=chosen, expected=(market, mode))
        return sum(row.weight*sum(row.cash) for row in model.visits(market, mode, frozen))

    checks["capacity"] = (sum(p*y for p, y, *_ in _distribution(
        env, mode, _solve(env, mode, _forecast(env, truth(env)), 1))),
        changed(env, policy(law, env, mode, clip=1).keywords["plan"]))
    checks["fees-up"] = m-total/8, changed(replace(env, maker_fee=3/16, taker_fee=3/16))
    checks["tox-up"] = m-adverse, changed(replace(env, informed_move=env.informed_move+1))
    checks["news-up"] = m, changed(replace(env, news_move=env.news_move+1))
    _, _, _, (u, v, w) = _flow(env, mode, plan)
    for i in (1, 3):
        x = Fraction(i, 4)
        checks[f"flow-{i}"] = u+v*x+w*x*x, changed(replace(env, customer_demand=replace(law, activity=x)))
    return checks


@lru_cache(maxsize=3)
def _preference(p):
    base = additional_markets()["Selective demand"]
    env = replace(base, customer_demand=replace(base.customer_demand, late=p))
    mode = "mixed"
    _, best = _audit_menu(env, mode, _forecast(env, truth(env)))
    checks = {}
    for key, plan in best.items():
        actual = fw.ProbeRound(env.decision).visits(env, mode, partial(_dispatch, plan=plan, expected=(env, mode)))
        checks["score-"+key] = (plan[0], sum(t.weight*(sum(t.cash)-RISK*9*t.exposure**2) for t in actual))
    checks["veto-gap"] = (Fraction(7275, 524288)*num(p), best["full"][0]-best["veto"][0])
    return checks


def claims():
    points = [dict(name=name, mode=mode) for name in additional_markets() for mode in fw.MODE_NAMES]
    def test(fn, inputs, key):
        return dict(points=inputs, formula=lambda p: fn(**p)[key][0], reference=lambda p: fn(**p)[key][1])
    result = {key: test(_verify, points, key) for key in (
        "c1", "c2", "c3", "c4", "optimal", "inventory", "curvature", *fw.ProbeRound.channels,
        "capacity", "fees-up", "tox-up", "news-up", "flow-1", "flow-3")}
    for key in ("score-full", "score-pooled", "score-one", "score-veto", "score-skip", "veto-gap"):
        result[key] = test(_preference, [dict(p=p) for p in (.5, .75, .875)], key)
    periods = [dict(period=t) for t in (.001, 10, 20, 30, 48, 81, 99, 180, 239, 240, 241, 300)]
    def counted(p):
        period = num(p["period"])
        n = (period/240).numerator
        return Fraction(sum((-i*240) % period <= 20 for i in range(n)), n)
    result["calendar"] = dict(points=periods, formula=lambda p: _served(p["period"], 240), reference=counted)
    return result


def _check_clip(env):
    """A reconciled nonfill can warrant two new lots only under the larger clip."""
    law = env.customer_demand
    role = "mixed"
    plan = policy(law, env, role)
    start = fw.ProbeWindow(20, 0, 1, 100, 100, law.touch(0, 100, 1), 0, ())
    order, _ = fw.ProbeRound._order(start, env, role, plan(start, env, role))
    miss, _, _ = fw.ProbeRound._match(start, env, order, False, 0)
    late = fw.ProbeWindow(100, 80, 1, 100, 100, law.touch(1, 100, 1), 0, (miss,))
    large, = plan(late, env, role)
    if large.size != 2 or policy(late, env, role, clip=1):
        raise ArithmeticError("opening clip or first price ignored on a reported miss")
    for field in ("kind", "expiry_clock"):
        bad = replace(order, **{field: np.array([getattr(order, field)])})
        if plan(late._replace(history=(miss._replace(order=bad),)), env, role):
            raise ArithmeticError("unverified order admitted a second opening")


def verification_cases():
    extra = additional_markets()
    _check_clip(extra["Selective demand"])
    evaluations = {mode: {} for mode in fw.MODE_NAMES}
    timing = {mode: {} for mode in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env, mode)
            model = case["model"]
            if name not in extra:
                timing[mode][name] = model.observe(0, env), env
                continue

            def record(view, order):
                key = name, view.source, view.side, view.history
                timing[mode][key] = view, env
                timing[mode][key, "stopped"] = view._replace(stopped=True), env
                timing[mode][key, "pending"] = view._replace(pending=(1,)), env
                timing[mode][key, "late"] = view._replace(time=view.time+20.001), env
                history = []
                for r in view.history:
                    if r and r.order.kind == "ioc":
                        trade = r.trade._replace(source=r.trade.source+20) if r.trade else None
                        r = r._replace(submitted=r.submitted+20, final=r.final+20, trade=trade)
                    elif r:
                        r = r._replace(submitted=r.submitted+20, live=None if r.denied else r.live+20,
                                       final=r.final+20 if r.denied else r.final)
                    history.append(r)
                timing[mode][key, "last"] = view._replace(history=tuple(history), time=view.time+20, lag=20), env

            bound = policy(env.customer_demand, env, mode)
            for _ in model.visits(env, mode, bound, trace=record):
                pass
    return dict(definitions=definitions(), additional_markets=extra, unavailable={}, prepare=gc.collect,
                evaluations=evaluations, timing={k: tuple(v.values()) for k, v in timing.items()},
                claims=claims())


def calculate(env, mode, estimates=None, *, common=False):
    algorithm = policy if estimates is None else robust_policy(env, mode, *estimates)
    case = experiment(env, mode, algorithm)
    kernel = fw.compile_policy(case["model"], case["states"], env, mode, algorithm)
    profile = fw.policy_profile(kernel, env.decision, case["capital"], initial=0,
                                catalogue_only=common, **case["profile_options"])
    if common:
        return profile
    return {**fw.core_cells(kernel, profile), **supplement(env, mode, algorithm, profile)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--common", action="store_true")
    command.add_argument("--profile", action="store_true")
    command.add_argument("--robustness", action="store_true")
    args = parser.parse_args()
    if args.common:
        env = fw.market_preset("Common")
        print(json.dumps({mode: calculate(env, mode, common=True) for mode in fw.MODE_NAMES},
                         allow_nan=False))
        return
    extra = additional_markets()
    if args.robustness:
        print(fw.render_robustness(extra, truth, calculate))
        return
    markets = fw.profile_markets(extra)
    values = {mode: {name: calculate(env, mode) for name, env in markets.items()}
              for mode in fw.MODE_NAMES}
    print(fw.render_profiles(definitions(), values, {}, additional_markets=extra))


if __name__ == "__main__":
    main()
