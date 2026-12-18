"""H01. Size eligible P1 orders against a recurring, dated drawdown mandate."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache
import gc
import json
import math
from pathlib import Path
import sys
from types import MappingProxyType

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


BUDGET = 9       # tick-lots, strict breach
PENALTY = 16     # shadow cost in the same units
LEVELS = 16*BUDGET


def additional_markets():
    return {name: fw.drawdown_preset(name, second=r, arrival=x, follow=p)
            for name, r, x, p in (("Persistent offers", 49/64, .75, .875),
                                  ("Thin passive follow-up", 9/16, .75, .25),
                                  ("Sparse invitations", 25/64, .375, .5))}


def _units(value):
    """Keep the inclusive last safe deficit distinct from the breach state."""
    amount = 16*value
    if int(amount) != amount:
        raise ValueError("payment outside the sixteenth tick-lot lattice")
    return int(amount)


def _index(deficit, divisions):
    if deficit > LEVELS:
        return divisions+1
    return (2*max(0, deficit)*divisions+LEVELS)//(2*LEVELS)


@lru_cache(maxsize=32)
def _solve(env, mode, clip, forecast, divisions):
    """Backward induction with a common integer denominator at each appointment."""
    law = env.customer_demand
    model = fw.DrawdownRound(law.at(3))
    states = model.states(env)
    unit = fw._band_number(env.grid.cash_unit)
    # A slot selects direction, customer activation, second lot, follow-up and news.
    mass = 4*law.arrival.denominator*forecast[0].denominator*law.follow.denominator
    scale = 1
    actions, values = {}, {}
    terminal = (0,)*(divisions+1)+(-16*PENALTY,)
    for i in (2, 1, 0):
        for s in ((0,) if i == 2 else (-1, 1)):
            for q in states:
                for owed in ((False,) if i == 2 else (True,) if i == 0 else (False, True)):
                    scores = [None]*(divisions+2)
                    chosen = [None]*(divisions+2)
                    for sizes in model.menu(i, s, q, mode, clip):
                        due = owed and not any(sizes)
                        if i == 1 and due:
                            continue
                        terms = []
                        for step in model.steps(env, mode, s, q, sizes, forecast):
                            weight = mass*step.probability
                            if weight.denominator != 1:
                                raise ArithmeticError("inconsistent slot denominator")
                            future = terminal if i == 2 else values[i+1, -s if not i else 0, step.position, due]
                            if future is None:
                                break
                            gain = _units(sum(step.cash)/unit)
                            terms.append((int(weight), gain, future))
                        else:
                            if sum(t[0] for t in terms) != mass:
                                raise ArithmeticError("missing a supported customer outcome")
                            base = scale*sum(w*y for w, y, _ in terms)
                            for k, previous in enumerate(scores):
                                score = base
                                for w, y, future in terms:
                                    # Deficit in sixteenths, multiplied by the number of intervals.
                                    raw = LEVELS*k-y*divisions
                                    if k > divisions or raw > LEVELS*divisions:
                                        nxt = divisions+1
                                    else:
                                        nxt = max(0, (2*raw+LEVELS)//(2*LEVELS))
                                    score += w*future[nxt]
                                if previous is None or score > previous:
                                    scores[k], chosen[k] = score, sizes
                    key = i, s, q, owed
                    values[key] = tuple(scores) if scores[0] is not None else None
                    actions[key] = tuple(chosen)
        scale *= mass
    return MappingProxyType(actions), MappingProxyType(values), mass


def policy(state, env, mode, *, clip=2, forecast=None, divisions=LEVELS):
    """Validate settings before cache lookup. Bind the selected table before admission."""
    if not isinstance(mode, str) or mode not in fw.MODE_NAMES or not fw._integer(clip) or clip not in (1, 2):
        raise ValueError("invalid mode or lot limit")
    if not fw._integer(divisions) or divisions not in (16, 32, LEVELS):
        raise ValueError("use the two comparison grids or the exact deficit lattice")
    law = env.customer_demand
    if not isinstance(law, fw.DrawdownSession):
        return ()
    clip, divisions = int(clip), int(divisions)
    if forecast is None:
        forecast = fw.DrawdownRound.forecast(env)
    else:
        if (not isinstance(forecast, (tuple, list)) or len(forecast) != 3
                or not all(map(fw._band_input, forecast))):
            raise ValueError("expected second-lot probability, news and adverse move")
        forecast = tuple(map(fw._band_number, forecast))
        reach, news, adverse = forecast
        if not 0 < reach <= 1 or min(news, adverse) < 0:
            raise ValueError("invalid reach or movement forecast")
        _units(news)
        _units(adverse)
    table = _solve(env, mode, clip, forecast, divisions)[0]
    return _dispatch(state, env, mode, clip=clip, forecast=forecast, divisions=divisions,
                     table=table, expected=(env, mode))


def _dispatch(state, env, mode, *, clip, forecast, divisions, table, expected):
    """A prepared plan can evaluate the same mandate without a new solve."""
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return fw.bind_policy(_dispatch, clip=clip, forecast=forecast, divisions=divisions,
                              table=table, expected=expected)
    if (not isinstance(state, fw.DrawdownWindow) or state.stopped is not False
            or type(state.pending) is not tuple or state.pending
            or not isinstance(state.earlier, tuple) or len(state.earlier) > 2):
        return ()
    # Two earlier statements require the anonymous close, where takers cannot act.
    if mode == "taker" and len(state.earlier) == 2:
        return ()
    if (not isinstance(state.served, bool) or not isinstance(state.touch, fw.Touch)
            or not fw._reported_number(state.time)
            or not all(map(fw._band_input, (state.source, state.mark, state.inventory,
                                            state.equity)))):
        return ()
    num = fw._band_number
    stamp = num(state.source)
    if stamp.denominator != 1:
        return ()
    # The appointment clock has whole seconds even for a fractional poll lag.
    source, h = stamp.numerator, law.slot
    slot, offset = divmod(source, h)
    if slot < 0 or offset:
        return ()
    i = slot % 3
    if (not law.supports_visit(source, i)
            or not law.in_window(source, fw._grid_scalar(state.time), env)):
        return ()
    if len(state.earlier) != i or (not i and state.served) or (i == 2 and not state.served):
        return ()
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    m, q = num(state.mark)/tick, num(state.inventory)/lot
    if m.denominator != 1 or q.denominator != 1 or abs(q) > 2:
        return ()
    m, q = int(m), int(q)
    side = 0 if i == 2 else (1 if state.touch.ask < m else -1)
    if state.touch != law.touch(m, side):
        return ()
    equity = num(state.equity)
    # Express previous balances relative to the current statement in sixteenths.
    # The final relative balance is zero. _index tests its deficit and clips a
    # negative peak to zero, but zero must not enter the peak at earlier dates.
    unit = tick*lot
    peak, breached = 0, False
    for j, item in enumerate(state.earlier):
        if (not isinstance(item, tuple) or len(item) != 2 or not all(map(fw._band_input, item))
                or num(item[0]) != source+(j-i)*h):
            return ()
        relative = 16*(num(item[1])-equity)/unit
        if relative.denominator != 1:
            return ()
        amount = relative.numerator
        peak = amount if j == 0 else max(peak, amount)
        breached |= peak-amount > LEVELS
    k = divisions+1 if breached else _index(peak, divisions)
    sizes = table[i, side, q, not state.served][k]
    if sizes is None or sizes == (0, 0):
        return ()
    expiry = float(source+3*h//4)
    distance = 2*tick-num(env.maker_fee)
    return tuple(fw.QuoteIntent(e, m*tick-e*distance, env.grid.units(n), good_through=expiry)
                 for e,n in zip((1, -1), sizes) if n)


def truth(env):
    """Absolute reach slope, one-appointment innovation SD and adverse response."""
    return env.kappa, env.news_move, env.informed_move


def robust_policy(env, mode, kappa, volatility, markout):
    """A fixed decision forecast. All reported balances and physical marks remain actual."""
    k, news, adverse = fw.execution_estimates((kappa, volatility, markout))
    r = fw.forecast_reach(env.customer_demand.second, env.kappa, k)
    tick = fw._band_number(env.grid.tick)
    est = r, news/tick, adverse/tick
    return policy(env.customer_demand, env, mode, forecast=est)


def _model(env):
    return fw.DrawdownRound(env.customer_demand.at(3))


def robust_profile_options(env, mode, estimates, algorithm):
    return _model(env).timing(env, mode, algorithm)


def experiment(env, mode, algorithm=policy):
    active = isinstance(env.customer_demand, fw.DrawdownSession)
    if active:
        model = _model(env)
        states = model.states(env)
        options = model.timing(env, mode, algorithm)
        start = "flat, before the first sign, first service owed, zero opening deficit"
        unit = env.grid.cash_unit
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="flat with no dated drawdown service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without the dated mandate"
        unit = 1.
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=6*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/(400*unit) for j in (-4, -3, -2, -1, 1, 2, 3, 4)),
                 paths=131072 if active else 64, seed=51011203)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def mandate(env, mode, algorithm, opening=0):
    """Expected paid gain, dated breach probability and score under the physical law."""
    model = _model(env)
    unit = fw._band_number(env.grid.cash_unit)
    gain = breach = mass = 0

    def close(view, prob, cash, steps):
        nonlocal gain, breach, mass
        earlier = tuple(balance for _, balance in view.earlier) + (view.equity,)
        for step in steps:
            weight = prob*step.probability
            terminal = sum(step.cash)
            balances = earlier + (view.equity+terminal,)
            drop = max(max(balances[:j+1])-w for j, w in enumerate(balances))
            mass += weight
            gain += weight*(sum(cash)+terminal)/unit
            breach += weight*int(drop > BUDGET*unit)

    for _ in model.visits(opening, env, mode, algorithm, close=close):
        pass
    if mass != 1:
        raise ArithmeticError("missing dated statements")
    return gain, breach, gain-PENALTY*breach


def opening_value(env, mode, opening):
    law = env.customer_demand
    _, values, mass = _solve(env, mode, 2, _model(env).forecast(env), LEVELS)
    return Fraction(sum(values[0, e, opening, True][0] for e in (-1, 1)), 32*mass**3)


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    """Recheck the stored optimality equations in exact ratios, including infeasible cells."""
    model = _model(env)
    forecast = algorithm.keywords["forecast"]
    choices, values, mass = _solve(env, mode, 2, forecast, LEVELS)
    unit = fw._band_number(env.grid.cash_unit)
    errors = 0
    for key, lookup in choices.items():
        i, s, q, owed = key
        scale = mass**(2-i)
        candidates = []
        for sizes in model.menu(i, s, q, mode, 2):
            due = owed and not any(sizes)
            if i == 1 and due:
                continue
            branches = []
            for step in model.steps(env, mode, s, q, sizes, forecast):
                dest = (i+1, -s if i == 0 else 0, step.position, due)
                if i < 2 and values[dest] is None:
                    break
                branches.append((step.probability, _units(sum(step.cash)/unit), dest))
            else:
                candidates.append((sizes, branches))
        for d, chosen in enumerate(lookup):
            best = None
            action = None
            for sizes, branches in candidates:
                total = 0
                for p, y, dest in branches:
                    nxt = LEVELS+1 if d > LEVELS else min(LEVELS+1, max(0, d-y))
                    future = (-16*PENALTY*int(nxt > LEVELS) if i == 2
                              else values[dest][nxt])
                    total += p*(scale*y+future)
                if best is None or total > best:
                    best, action = total, sizes
            stored = None if values[key] is None else Fraction(values[key][d], mass)
            errors += int(best != stored or chosen != action)
    yield "Bellman equations and least maximizing order errors", errors, 0
    for q in model.states(env):
        gap = opening_value(env, mode, q) - mandate(env, mode, algorithm, q)[2]
        error = abs(gap) if tuple(estimates) == truth(env) else max(0, -gap)
        yield f"physical value bound at {q}", error, 0
    k = fw.compile_policy(model, model.states(env), env, mode, algorithm)._reachable_kernel([0])[1]
    c = k.cumulants()
    probes = np.asarray(fw.check_cauchy_derivatives(k, (.006/unit, .008/unit)))
    yield "two contour checks of four rates", float(np.max(abs(probes-c)/abs(c))), 1.e-6


def _mean(rows):
    """Exact signed-state mean from flat, using the calculator's stationary solver."""
    i, j = np.nonzero(rows[:, :-1])
    k = fw.AdditiveKernel(len(rows), i, j, rows[i, j], rows[i, -1], block_seconds=1.)
    indices, k = k._reachable_kernel([0])
    ids, k = k.long_run_class()
    return k._block_inverse()[0] @ rows[indices[ids], -1]


def _frozen_rows(model, physical, mode, bound):
    """Evaluate unchanged tickets on the authorized flow or movement intervention."""
    settings = dict(bound.keywords, expected=(physical, mode))
    return model.mean_rows(physical, mode, fw.bind_policy(_dispatch, **settings))


def _changes(env, mode, bound):
    """Recompute control for a new legal tariff or clip. Leave market forecasts fixed."""
    model = _model(env)
    def evaluate(physical, clip=2):
        decision = policy(physical.customer_demand, physical, mode, clip=clip,
                          forecast=bound.keywords["forecast"], divisions=bound.keywords["divisions"])
        return _mean(model.mean_rows(physical, mode, decision))
    def shift(**params):
        return _mean(_frozen_rows(model, replace(env, **params), mode, bound))
    # At the saturation point every nonzero holding goes to zero
    # deficit or breach after a shock of the varied kind.
    fee = fw._band_number(env.maker_fee)/fw._band_number(env.grid.tick)
    _, news, adverse = model.forecast(env)
    ceiling = (3 if mode == "maker" else 2)
    def shock_grid(key, other):
        top = 1+math.floor(BUDGET+2*(ceiling-fee)+other)
        return tuple(shift(**{key: j*env.grid.tick}) for j in range(top+2))
    volatility = shock_grid("news_move", adverse)
    toxicity = shock_grid("informed_move", news)
    fees = tuple(evaluate(replace(env, maker_fee=j*env.grid.tick/16,
                                  taker_fee=j*env.grid.tick/16)) for j in range(16*ceiling+1))
    if not (volatility[-1] == volatility[-2] and toxicity[-1] < toxicity[-2]
            and fees[-1] < 0 and fees[_units(fee)] == volatility[int(news)] == toxicity[int(adverse)]):
        raise ArithmeticError("check intervention tails or baseline")
    return evaluate(env, 1), fees, volatility, toxicity


def _flow(env, mode, bound):
    """Interpolate the cubic conditional rows exactly, then solve stationary balance in odds."""
    model = _model(env)
    def rows(x):
        physical = replace(env, customer_demand=replace(env.customer_demand, arrival=x))
        return _frozen_rows(model, physical, mode, bound)
    a, z, middle, last = rows(0), rows(1), rows(Fraction(1, 2)), rows(Fraction(2, 3))
    s = 8*middle-a-z
    c = (27*last-a-8*z)/Fraction(2)-s
    # P(t) and G(t), divided by (1+t)^3. Opposite signs have identical
    # total gains and identical transition probabilities to each absolute size.
    poly = np.stack((a, s-c, c, z), axis=-1)
    if (poly[:, :-1] < 0).any():
        raise ArithmeticError("negative conditional path mass")
    ids = [0, 1, 2]
    if any(middle[i, j] for i in ids for j in (3, 4)):
        ids += [3, 4]
    pair = [0, 2, 1, 4, 3, 5]
    if not all(np.array_equal(poly[i], poly[pair[i], pair]) for i in ids):
        raise ArithmeticError("signed flux needs separate treatment")
    states = sorted({abs(model.states(env)[i]) for i in ids})
    src = (0, 2, 4)
    d = {(i, j): sum(poly[src[i], l, 1:] for l in ids if abs(model.states(env)[l]) == j)
         for i in states for j in states if i != j}
    mul = np.convolve
    if len(states) == 2:
        weights = (d[1, 0], d[0, 1])
    else:
        weights = []
        for i in states:
            j, k = (a for a in states if a != i)
            weights.append(mul(d[j, i], d[k, i])+mul(d[j, k], d[k, i])+mul(d[k, j], d[j, i]))
    n = sum(mul(w, poly[src[i], -1]) for i, w in enumerate(weights))
    den = mul(sum(weights), [1, 3, 3, 1])
    def derivative(p):
        return [j*v for j, v in enumerate(p) if j]
    slope = mul(derivative(n), den)-mul(n, derivative(den))
    if not (n[0] < 0 and min(n[1:]) > 0 and min(den) > 0 and min(slope[:-1]) > 0
            and slope[-1] == 0):
        raise ArithmeticError("unproved global flow sign")
    def at(p, x):
        return sum(v*x**j*(1-x)**(len(p)-1-j) for j, v in enumerate(p))
    x = env.customer_demand.arrival
    mu = at(n, x)/at(den, x)
    elasticity = x*at(slope[:-1], x)/(at(den, x)*at(n, x))
    lo, hi = Fraction(0), Fraction(1)
    for _ in range(46):
        mid = (lo+hi)/2
        if at(n, mid) > 0:
            hi = mid
        else:
            lo = mid
    return mu, elasticity, lo, hi, a[0, -1], n[0]/den[0], _mean(z)


def _attend(period, slot):
    """First timer at delivery, then one poll per period. Exact clock arithmetic."""
    ratio = fw._band_number(period)/slot
    return (Fraction(1, 1000) <= period <= 300
            and 4*(ratio.numerator-1) <= ratio.denominator)


def _grid_report(series, index, scale, name):
    """Adjacent elasticities and every sign boundary on an integer physical grid."""
    value = series[index]
    left = index*(value-series[index-1])/value
    right = index*(series[index+1]-value)/value
    changes = []
    for j, y in enumerate(series):
        if y == 0:
            changes.append(f"zero {j}/{scale}")
        elif j and series[j-1]*y < 0:
            action = "loss" if y < 0 else "profit"
            changes.append(f"{action} from {j}/{scale}")
    boundary = ", ".join(changes) or "no break"
    return (f"left {fw.number(float(left))}, right {fw.number(float(right))}, "
            f"{name} in ticks, {boundary}")


def supplement(env, mode, algorithm, profile):
    out = {"Time per event": "≤3 statements, 1 lookup, ≤2 tickets",
           "Memory": "5,110 actions and 5,110 scores per active mode in preparation",
           "Offline cost": "≤5,110 cells × 9 size pairs × 12 outcomes per active mode"}
    if not isinstance(env.customer_demand, fw.DrawdownSession):
        out.update({k: "0 edge, elasticity undefined, no service or break"
                    for k in fw.PROFILE_METRICS[15:21]})
        out["Latency class"] = "none"
        return out
    bound = algorithm(env.customer_demand, env, mode)
    one, fees, vol, tox = _changes(env, mode, bound)
    mean, elasticity, lo, hi, zero, limit, last = _flow(env, mode, bound)
    unit = env.grid.cash_unit
    h = env.customer_demand.slot
    if (mean != fees[_units(env.maker_fee/env.grid.tick)] or mean <= 0
            or not math.isclose(float(mean)/(3*h), profile["edge"], rel_tol=1.e-12)
            or not _attend(env.decision, h) or last <= 0 or min(vol) <= 0 or tox[-1] >= 0):
        raise ArithmeticError("profile and physical sensitivities disagree")
    def cash(x):
        return fw.number(float(x)/unit)
    n = fw.number
    best = "2" if mean > one else "1" if one > mean else "1 and 2"
    out.update({
        "Capacity": (f"1, 2 lots earn {cash(one)}, {cash(mean)} per window, best {best}, "
                     f"left {n(float(2*(mean-one)/mean))}, right 0 at 2"),
        "Volatility sensitivity": _grid_report(vol, int(env.news_move/env.grid.tick), 1, "J"),
        "Toxicity sensitivity": _grid_report(tox, int(env.informed_move/env.grid.tick), 1, "A"),
        "Flow sensitivity": (f"E {n(float(elasticity))}, x* {n(float((lo+hi)/2))}, "
                             f"m(0), m(0+), m(1) {cash(zero)}, {cash(limit)}, {cash(last)}"),
        "Fee sensitivity": (_grid_report(fees, _units(env.maker_fee/env.grid.tick), 16, "f")
                            +f", slope at 0 {n(float(16*(fees[1]-fees[0]))/(3*h))} per s per tick"),
        "Interval sensitivity": (f"E undefined at isolated {h} s, equal edge on admissible clocks, "
                                 f"extra lag ≤{h/4:g} s"),
        "Latency class": f"min, maximum {h} s"})
    return out


@lru_cache(maxsize=4)
def _atoms(env, mode, forecast):
    """Conditional distribution for checking a two-window transform without a matrix power."""
    model = _model(env)
    call = policy(env.customer_demand, env, mode, forecast=forecast)
    return {q: tuple((w, sum(cash), r) for r, w, cash, _ in model.visits(q, env, mode, call))
            for q in model.states(env)}


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.DrawdownSession):
        return 0.
    if horizon != 2*_model(env).block_seconds:
        raise ValueError("conditional check requires two windows")
    bound = algorithm(env.customer_demand, env, mode)
    atoms = _atoms(env, mode, bound.keywords["forecast"])
    if theta is None:
        after = {q: sum(w*y for w, y, _ in row) for q, row in atoms.items()}
        return sum(w*(y+after[r]) for w, y, r in atoms[state])
    after = {q: math.fsum(float(w)*math.exp(theta*float(y)) for w, y, _ in row)
             for q, row in atoms.items()}
    return math.log(math.fsum(float(w)*math.exp(theta*float(y))*after[r]
                              for w, y, r in atoms[state]))


@lru_cache(maxsize=9)
def _verify(name, mode):
    """Independent reward, variance, residence and sensitivity identities on the original grid."""
    env = additional_markets()[name]
    model = _model(env)
    states = model.states(env)
    call = policy(env.customer_demand, env, mode)
    ids, kernel = fw.compile_policy(model, states, env, mode, policy)._reachable_kernel([0])
    pi = kernel._block_inverse()[0]
    law = env.customer_demand
    a = fw._band_number(env.informed_move)
    f = fw._band_number(env.maker_fee)
    expected = [0, 0, 0]
    tickets = 0
    holdings = {}
    def trace(view, sizes, p):
        nonlocal tickets
        i = len(view.earlier)
        side = sum(int(n > 0)+law.second*int(n == 2) for n in sizes)
        reach = Fraction(1, 2) if i == 2 else law.follow if mode == "maker" else 1
        expected[i] += mass*p*side*reach*law.arrival
        tickets += mass*p*sum(n > 0 for n in sizes)
        key = i, int(view.inventory)
        holdings[key] = holdings.get(key, 0)+mass*p
    for row, mass in zip(ids, pi):
        for _ in model.visits(states[row], env, mode, call, trace=trace):
            pass
    q0, q1, q2 = expected
    gross = 3 if mode == "maker" else 2
    flow = (gross-f-a)*(q0+q1)+(2-f-a)*q2+a*law.arrival*q0-fw._band_number(env.new_cost)*tickets
    values = _flow(env, mode, call)
    if values[0] != flow:
        raise ArithmeticError("conditional and stationary reward identities disagree")
    rates = kernel.cumulants()
    duration = model.block_seconds
    channels = kernel.mean_channels()
    comparison = {
        "mandate": (opening_value(env, mode, 0), mandate(env, mode, call)[2]),
        "edge": (flow, duration*rates[0]),
        "basis": (3*(q0+q1), duration*channels["fair_value_basis"]),
        "spread": ((gross-3)*(q0+q1)+2*q2, duration*channels["spread"]),
        "fees": (-f*sum(expected), duration*channels["fees"]),
        "messages": (-fw._band_number(env.new_cost)*tickets, duration*channels["messages"]),
        "new-lot": (-a*sum(expected), duration*channels["fill_mark"]),
        "old-lot": (a*law.arrival*q0, duration*channels["inventory_mark"])}
    P = kernel.matrix()
    mean = np.bincount(kernel.source, weights=kernel.gain*kernel.weight, minlength=kernel.n)
    bias = np.linalg.solve(np.eye(kernel.n)-P+np.asarray(pi, float), mean-float(flow))
    innovations = kernel.gain-float(flow)+bias[kernel.destination]-bias[kernel.source]
    comparison["variance"] = (np.dot(np.asarray(pi, float)[kernel.source]*kernel.weight,
                                     innovations**2), duration*rates[1])
    cauchy = fw.check_cauchy_derivatives(kernel, (.006, .008))
    for j, row in enumerate(cauchy):
        for i, value in enumerate(row):
            comparison[f"c{i+1}-{j+1}"] = (value.real, rates[i])
    # Integrate independent position marginals at every possible change time.
    rms2 = 0
    for row, mass in zip(ids, pi):
        for part in (0, 1, 2):
            start = part*law.slot
            before = Fraction(3, 4) if part == 2 or mode == "maker" else Fraction(1, 2)
            rms2 += before*mass*sum(w*q*q for q, w, _, _ in model.visits(
                states[row], env, mode, call, until=start+law.slot/4))/3
            rms2 += (1-before)*mass*sum(w*q*q for q, w, _, _ in model.visits(
                states[row], env, mode, call, until=start+3*law.slot/4))/3
    timing = model.timing(env, mode, policy)
    comparison["calendar"] = (rms2, sum(q*q*w for q, w in timing["calendar_inventory"].items()))
    x = law.arrival
    for i in (14, 15):
        h = Fraction(1, 2**i)
        def physical(t):
            market = replace(env, customer_demand=replace(law, arrival=t))
            return _mean(_frozen_rows(model, market, mode, call))
        comparison[f"flow-{i}"] = (values[1], x*(physical(x+h)-physical(x-h))/(2*h*flow))
    return comparison


def _comparison(point, waived):
    x, r, f, c, p = (point[k] for k in ("x", "r", "f", "c", "p"))
    env = fw.drawdown_preset("Closing mandate", arrival=x, second=r, follow=1,
                             adverse=0, fee=0. if waived else f, message=0. if waived else c)
    def score(choose):
        return sum(Fraction(prob)*weight*(gain-PENALTY*int(drop > BUDGET))
                   for prob, first in ((p, -1), (1-p, 1))
                   for weight, _, gain, drop in fw.ordered_service_close(env, point["mode"], choose, first))
    if not waived:
        return score(policy)
    def fixed(buy, sell):
        return lambda view, market, mode: tuple(
            fw.QuoteIntent(e, 100-e*2, n, good_through=660.)
            for e, n in ((1, buy), (-1, sell)) if n)
    return max(score(fixed(i, j)) for i in range(3) for j in range(3))


def claims():
    points = [dict(name=name, mode=mode) for name in additional_markets() for mode in fw.MODE_NAMES]
    def comparison(key):
        return dict(points=points, formula=lambda p: _verify(**p)[key][0],
                    reference=lambda p: _verify(**p)[key][1])
    result = {key: comparison(key) for key in (
        "mandate", "edge", "basis", "spread", "fees", "messages", "new-lot", "old-lot",
        "variance", "calendar", "flow-14", "flow-15",
        *(f"c{i}-{j}" for i in range(1, 5) for j in (1, 2)))}
    cases = [dict(x=x, r=r, f=f, c=1/16, p=p, mode=mode) for mode in ("maker", "mixed")
             for x,r,f,p in ((7/8,7/8,1/8,1/2),(15/16,29/32,1/16,13/16),(1,1,1/8,1/2))]
    result["closing"] = dict(points=cases, reference=lambda p: _comparison(p, False),
                             formula=lambda p: (2-p["f"])*(2+p["x"]*(1+p["p"]*p["r"]))-4*p["c"])
    result["waiver"] = dict(points=cases, reference=lambda p: _comparison(p, True),
                            formula=lambda p: 4+p["x"]*(2+p["r"]*max(0, 8*p["p"]-6)))
    timers = [dict(n=n) for n in (1, 59999, 60000, 60001, 63750, 63800, 80000, 120000, 240000, 300000)]
    result["timer"] = dict(points=timers, formula=lambda p: int(_attend(Fraction(p["n"], 1000), 240)),
        reference=lambda p: int(all((-j*240000) % p["n"] <= 60000 for j in range(p["n"]))))
    return result


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = ("Negative on Persistent, positive on Thin and Sparse" if mode == "taker"
                else "Negative")
        spread = {"maker": "positive", "taker": "negative",
                  "mixed": "negative on Persistent, positive on Thin and Sparse"}[mode]
        volatility = {"maker": "left +,−,+ and right −,+,+ in market order",
                      "taker": "left negative, right zero",
                      "mixed": "left negative, right positive"}[mode]
        roi = ("From flat use [zᵏ] e₀ H(z)ⁿ 1 at kU/(16C). Sum k<0, invert, split Q05 atom for ES.")
        scale = (f"Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew {skew.lower()} Θ(n⁻½), excess +Θ(1/n) "
                 "for large n. Outer gaps ±Θ(SD), median o(SD), ES gap −Θ(SD), −log loss +Θ(nLι). "
                 "Idle zero, shape undefined.")
        result[mode] = {
            "Edge rate": ("Um/L, m=πG, equation in §8.",
                          "Signed Θ(U(F−D)/L), positive here. Idle zero.", "exact"),
            "Sources of edge": ("(U/L)[(b−3)Nₑ+2N₂, −fN, 3Nₑ, −AN, AxN₀, 0, 0, −cK].",
                                f"Spread {spread} Θ(abs((b−3)Nₑ+2N₂)), "
                                "fees −Θ(fN), basis +Θ(Nₑ), new mark −Θ(AN), old +Θ(AxN₀), "
                                "tickets −Θ(cK), in U/L. Others and idle zero.", "exact"),
            "Variance rate": ("U²V/L with V=Eπ[(Y−m+h(q′)−h(q))²].",
                              "Positive Θ(U²J²/L) at large J, idle zero.", "exact"),
            "Sharpe rate": ("m/√(LV).", "Signed Θ(m/(J√L)) at large J, idle undefined.", "exact"),
            "Signed skew time": ("L sign(k₃) k₃²/V³.", skew+" Θ(L) locally, idle undefined.", "exact"),
            "Kurtosis time": ("L k₄/V².", "Positive Θ(L) locally, idle undefined.", "exact"),
            "Terminal loss exponent": ("−min ℓ(u)/L for u≤0.",
                                       "Positive Θ(m²/(LV)) as m↓0 at a regular flow break. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R solving ℓ(−UR)=0.",
                                  "Positive Θ(m/(UV)) at that break from above, idle infinite.", "numeric"),
            "Tail class": ("At most four charged tickets, three fills and three bounded moves per window.",
                           "Bounded on both sides, extrema ±Θ(nU) over n windows, idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=(2z₀/τ) Cov(Yₕ,Xₕ²)/Var(Xₕ²), h=L/3.",
                                            "Negative Θ(z₀/τ) locally, idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Same joint formula at h=−L/log r₂ using the paid prefix.",
                                              "Negative Θ(z₀/τ) locally, idle undefined.", "exact"),
            "Inventory": ("Time mixture in §8, RMS z₀√E[q²], relaxation −L/log r₂.",
                          "RMS and bound +Θ(z₀) locally, time +Θ(L/(1−r₂)). Idle zero.", "exact"),
            "Capital": ("2 m_init P₀ z₀ at opening under operating credit.",
                        "Positive Θ(m_init P₀ z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("Reoptimize with clip 1 or 2. E⁻=2(m₂−m₁)/m₂, E⁺=0.",
                         "Left +Θ(1) locally, then flat with cap fixed. Idle undefined.", "exact"),
            "Volatility sensitivity": ("Vary J by a tick, use E± in §8 and the saturation bound.",
                                       f"Θ(1) where nonzero, {volatility}. No break, idle undefined.", "exact"),
            "Toxicity sensitivity": ("Vary A by a tick, E± and loss boundary in §8.",
                                     "Both −Θ(1) locally, last profitable A of order Θ(1) tick. Idle undefined.", "exact"),
            "Flow sensitivity": ("t=x/(1−x), E=t(1+t)(N′/N−D′/D) for the flow polynomials.",
                                 "Positive Θ(x/(x−x*)) as x↓x*, single positive break. Idle undefined.", "numeric"),
            "Fee sensitivity": ("Replan at every sixteenth, E± and all switches through f=b.",
                                "Both −Θ(1) locally, first loss +Θ(1) tick. Idle undefined.", "exact"),
            "Interval sensitivity": ("Δ/(L/3)=a/d reduced. Require 4(a−1)≤d.",
                                     "Zero edge change where feasible. Timing slack +Θ(L), idle zero edge.", "exact"),
            "Latency class": ("Supremum L/3 at positive m.", "Minutes, +Θ(L). Idle none.", "exact"),
            "Time per event": ("One validated statement, table access and legal order conversion.",
                               "Θ(1) bounded event work.", "exact"),
            "Memory": ("Store choices and backward values on Q inventories, D₀ safe levels and breach.",
                       "Θ(QD₀) words for fixed calendar and denominator widths.", "exact"),
            "Offline cost": ("At each state compare at most (z+1)² pairs over bounded conditional support.",
                             "Θ(QD₀(z+1)²) maker and mixed, Θ(QD₀(z+1)) taker.", "exact")}
    return result


def _check_preparation(env):
    """A warm table must preserve the same input checks as a new solve."""
    law = env.customer_demand
    plan = policy(law, env, "maker", divisions=np.int16(LEVELS), clip=np.uint8(2),
                  forecast=(float(law.second), 4., 1.))
    view = fw.DrawdownWindow(60, 0, 100, 0, Fraction(500), law.touch(100, 1), (), False)
    # The narrow clock below rounds to a time before the 35,340 s delivery.
    early = view._replace(source=35280, time=np.float16(35328))
    if (type(plan.keywords["divisions"]) is not int or not plan(view, env, "maker")
            or plan(view._replace(pending=np.array([1])), env, "maker")
            or plan(early, env, "maker")):
        raise ArithmeticError("invalid grid, pending report or early delivery")
    try:
        policy(law, env, "maker", forecast=(law.second, 4, True))
    except ValueError:
        return
    raise ArithmeticError("a Boolean forecast reused the numeric table")


def verification_cases():
    extra = additional_markets()
    _check_preparation(extra["Persistent offers"])
    evaluations = {mode: {} for mode in fw.MODE_NAMES}
    timing = {mode: {} for mode in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env, mode)
            model = case["model"]
            if name not in extra:
                timing[mode][name] = model.observe(0, env), env
                continue
            # Exercise each signed holding, stage, mandate and submission pattern
            # both on delivery and at the last possible submission time.
            def record(view, sizes, mass):
                key = name, view.source, view.inventory, view.served, sizes
                timing[mode][key] = view, env
                timing[mode][key, "cutoff"] = view._replace(time=view.source+env.decision/2), env
                timing[mode][key, "late"] = view._replace(time=view.source+env.decision/2+.001), env
                timing[mode][key, "pending"] = view._replace(pending=(1,)), env
                timing[mode][key, "stopped"] = view._replace(stopped=True), env
            bound = policy(env.customer_demand, env, mode)
            for q in case["states"]:
                for _ in model.visits(q, env, mode, bound, trace=record):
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
