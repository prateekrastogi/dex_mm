"""H03. Complete a paid client assignment across independent, separately funded FIFO books."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache
import gc
from itertools import product
import json
import math
from pathlib import Path
import sys
from types import MappingProxyType
from typing import NamedTuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
RISK = Fraction(1, 16)


def additional_markets():
    return {name: fw.split_preset(name, premium=d, activity=x, offer=b, lift=1, reach=r, early=h,
                                  race=w, final=k, large=l, ioc=i, news=j, adverse=a)
            for name, d, x, b, r, h, w, k, l, i, j, a in (
                ("Busy second queue", 6, .75, 1, 9/16, (1, .5), (.5, .5), (1, 1),
                 (.25, .125), (.5, .25), 4, 3),
                ("Durable bids", 6, 7/8, 7/8, .25, (.75, 1), (.25, .5), (1, .75),
                 (.25, .25), (.5, .75), 4, 3),
                ("Costly delay", 4, 15/16, 1, .25, (.5, .75), (.5, .25), (1, 1),
                 (.25, .125), (.25, .25), 3, 4))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    k, j, a = fw.execution_estimates(estimates)
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), j, a


class Plan(NamedTuple):
    score: Fraction
    opening: int
    controls: object
    values: object


def _menu(t, n, lines, mode, restriction):
    if t == 2:
        yield from product(*(range(1+int(bool(s.queue.own))) for s in lines))
        return
    free = n-sum(s.done+s.queue.own for s in lines)
    options = {"maker": (0, 1, 2), "taker": (0, -1), "mixed": (0, 1, 2, -1)}[mode]
    for pair in product(*((0,) if s.queue.own else options for s in lines)):
        if sum(map(abs, pair)) > free:
            continue
        if restriction in ("A1", "A2") and pair[int(restriction == "A1")]:
            continue
        if restriction == "single" and all(pair):
            continue
        yield pair


@lru_cache(maxsize=256)
def _solve(env, mode, forecast, clip=2, restriction=None):
    """Completion has first priority only after acceptance. Earlier costs are sunk."""
    law = env.customer_demand
    r, j, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)
    controls, values = {}, {}

    def solve(t, n, lines):
        if t == 4:
            u, v = n-lines[0].done, lines[1].done
            residual = u-v
            restore = (u+2*v)*f+((u > 0)+2*(v > 0))*c+(u+v)*(mode == "taker")
            return int(not residual), -restore-a*residual-RISK*(j*residual)**2
        key = t, n, lines
        if key not in values:
            for pair in _menu(t, n, lines, mode, restriction):
                complete = 0
                value = -c*(bool(pair[0])+2*bool(pair[1]))
                for nxt, p in law.outcomes(t, lines, pair, r):
                    success, continuation = solve(t+1, n, nxt)
                    proceeds = sum((b.done-s.done)*((act >= 0)-(i+1)*f)
                                   for i, (b, s, act) in enumerate(zip(nxt, lines, pair)))
                    complete += p*success
                    value += p*(continuation+proceeds)
                if key not in values or (complete, value) > values[key]:
                    values[key] = complete, value
                    controls[key] = pair
        return values[key]

    score, opening = Fraction(0), 0
    for n in range(1, clip+1):
        _, continuation = solve(1, n, law.fresh())
        for post in (True, False):
            if (mode == "maker" and not post) or (mode == "taker" and post):
                continue
            hit = law.activity*(law.offer if post else law.lift)
            net = hit*(continuation+n*(law.premium+post-f))-c
            if net > score:
                score, opening = net, n if post else -n
    return Plan(score, opening, MappingProxyType(controls), MappingProxyType(values))


@lru_cache(maxsize=128)
def _bind(env, mode, estimates, clip):
    fw.SplitRound(env.decision).states(env)
    plan = _solve(env, mode, _forecast(env, estimates), clip)
    return _prepare(env, mode, plan, estimates, clip)


def _prepare(env, mode, plan, estimates, clip):
    """Keep only releases consistent with the elected orders and confirmed omissions."""
    law = env.customer_demand
    n = abs(plan.opening)
    current = {law.fresh()} if n else set()
    routes = {}
    for t in (1, 2, 3):
        following = set()
        for lines in current:
            key = t, n, lines
            actions = routes[key] = plan.controls[key]
            if t == 3:
                continue  # Restoration uses actual reconciled holdings, even after a shock.
            for sent in product(*((a, 0) if a else (0,) for a in actions)):
                following.update(pair for pair, _ in law.outcomes(t, lines, sent, law.reach))
        current = following
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          plan=plan, routes=MappingProxyType(routes))


def _valid(state, law):
    if (not isinstance(state, fw.SplitWindow) or state.stopped is not False
            or not isinstance(state.pending, tuple) or state.pending
            or not all(map(fw._integer, (state.stage, state.side, state.target, state.mark)))
            or not fw._reported_number(state.source) or not fw._reported_number(state.time)
            or not isinstance(state.holdings, tuple) or len(state.holdings) != 2
            or not all(map(fw._integer, state.holdings))
            or not isinstance(state.lines, tuple) or len(state.lines) != 2
            or not isinstance(state.touches, tuple) or len(state.touches) != 2
            or any(x is not None and not isinstance(x, fw.Touch) for x in state.touches)):
        return False
    t, e, n, mark = map(int, (state.stage, state.side, state.target, state.mark))
    if t not in range(5) or e not in (-1, 1) or n not in (0, 1, 2):
        return False
    # Slot boundaries are whole seconds. Compare the reported instant with
    # the exact scheduled departure rounded once to the feed clock.
    lag = fw._bounded_lag(state.lag, 6)
    if lag is None:
        return False
    source = int(state.source)
    origin = source-t*law.slot
    if (origin < 0 or origin % (law.slot*law.slots) or source > 2**42-240
            or source != state.source or source != num(state.source)
            or float(state.time) != float(num(state.time))
            or float(state.time) != float(source+12+lag)
            or (t != 4 and mark != 100) or abs(mark-100) > 16
            or (not t and n) or (0 < t < 4 and not n)):
        return False
    for s in state.lines:
        if (not isinstance(s, fw.DisposalLine) or not isinstance(s.queue, fw.TaggedQueue)
                or not fw._integer(s.done) or not 0 <= s.done <= n):
            return False
        q = s.queue
        if (not all(type(z) is int and 0 <= z <= 3 for z in (q.ahead, q.own, q.behind))
                or (t == 3 and not q.ahead+q.behind) or (t == 4 and n and (q.ahead or q.behind or q.own))):
            return False
    left, right = state.lines
    if (sum(s.done+s.queue.own for s in state.lines) > n
            or state.holdings != (2+e*(n-int(left.done)), 2-e*int(right.done))
            or ((t < 2 or not n) and state.lines != law.fresh())):
        return False
    return state.touches == law.touches(t, e, mark, state.lines)


def policy(state, env, mode, *, clip=2, estimates=None):
    """Bind the controller offline. Live decisions require a reconciled joint release."""
    law = env.customer_demand
    if not isinstance(law, fw.SplitSession):
        return ()
    if not isinstance(mode, str) or mode not in fw.MODE_NAMES or not fw._integer(clip) or clip not in (1, 2):
        raise ValueError("invalid role or clip")
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        bound = _bind(env, mode, belief, int(clip))
    except ValueError:
        if state is law:
            raise
        return ()
    return bound if state is law else bound(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, plan, routes):
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _prepare(env, mode, plan, estimates, clip)
    if not _valid(state, law):
        return ()
    t, e, m, n = map(int, (state.stage, state.side, state.mark, state.target))
    if n and n != abs(plan.opening):
        return ()
    if not t:
        actions = (plan.opening, 0)
    elif t == 4:
        actions = tuple((1 if mode != "taker" else -1)*abs(int(q)-2) for q in state.holdings)
    else:
        actions = routes.get((t, n, state.lines), (0, 0))
    result = []
    for i, action in enumerate(actions):
        if not action:
            continue
        if t == 2:
            intent = fw.CancelIntent(1)
        else:
            side = e if not t or (t == 4 and i) else -e
            if action < 0:
                touch = state.touches[i]
                price = touch.ask if side > 0 else touch.bid
            elif not t:
                price = m-e*(law.premium+1)
            else:
                price = m if t == 4 else m+e
            through = int(state.source)+(132 if t == 1 and action > 0 else 36)
            fee = num(env.trading_fee("maker" if action > 0 else "taker", i+1).per_share)
            intent = fw.QuoteIntent(side, price+side*fee, abs(action), good_through=through)
        result.append(fw.RoutedIntent(law.books[i], intent))
    return tuple(result)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.SplitRound(env.decision).timing(env, mode, algorithm)


def _residuals(env, mode, plan, forecast):
    """Reprice each alternative using the two claimed value columns as a certificate."""
    r, j, a = forecast
    law = env.customer_demand
    fee, cost = num(env.maker_fee), num(env.new_cost)
    errors = [0, 0, 0]
    for key, choice in plan.controls.items():
        t, n, pair = key
        candidates = {}
        for actions in _menu(t, n, pair, mode, None):
            success = value = mass = 0
            for after, p in law.outcomes(t, pair, actions, r):
                amounts = [new.done-old.done for old, new in zip(pair, after)]
                improvement = sum(z for z, b in zip(amounts, actions) if b >= 0)
                debits = sum(i*(fee*z+cost*int(bool(b))) for i, (z, b) in
                             enumerate(zip(amounts, actions), 1))
                if t < 3:
                    prob, future = plan.values[t+1, n, after]
                else:
                    held = n-sum(s.done for s in after)
                    prob = int(held == 0)
                    restore = held+after[1].done, after[1].done
                    future = -sum(i*(fee*z+cost*(z > 0))+z*(mode == "taker")
                                  for i, z in enumerate(restore, 1))-held*(a+RISK*j*j*held)
                success += p*prob
                value += p*(improvement-debits+future)
                mass += p
            errors[0] = max(errors[0], abs(1-mass))
            candidates[actions] = success, value
        best = max(candidates, key=candidates.get)
        errors[1] += int(best != choice or plan.values[key] != candidates[best])
    entries = {0: Fraction(0)}
    for n in (1, 2):
        for b in (n, -n):
            if (mode == "taker" and b > 0) or (mode == "maker" and b < 0):
                continue
            chance = law.activity*(law.offer if b > 0 else law.lift)
            gross = n*(law.premium+(b > 0))
            entries[b] = chance*(gross-n*fee+plan.values[1, n, law.fresh()][1])-cost
    errors[2] = int(plan.opening != max(entries, key=entries.get) or plan.score != max(entries.values()))
    return errors


def _cumulants(law):
    mean = sum(p*y for y, p in law)
    v, k3, m4 = (sum(p*(y-mean)**j for y, p in law) for j in (2, 3, 4))
    return mean, v, k3, m4-3*v*v


def _conditional(state, env, mode, algorithm, horizon, theta):
    model = fw.SplitRound(env.decision)
    rows = model.payments(env, mode, algorithm(env.customer_demand, env, mode))
    n, rest = divmod(horizon, env.decision)
    if rest or n < 1:
        raise ValueError("compare complete visits")
    def term(terminal):
        law = [(sum(cash)-(0 if terminal else 4*x), p) for (x, cash), p in rows]
        if theta is None:
            return float(sum(y*p for y, p in law))
        return math.log(math.fsum(float(p)*math.exp(theta*y) for y, p in law))
    return (n-1)*term(False)+term(True)-4*state*(1 if theta is None else theta)


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    model = fw.SplitRound(env.decision)
    plan = algorithm.keywords["plan"]
    for label, error in zip(("branch mass", "continuations", "entry"),
                            _residuals(env, mode, plan, _forecast(env, estimates))):
        yield label, error, 0
    kernel = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    recurrent = kernel.long_run_class()[1]
    rates = recurrent.cumulants()
    contours = np.asarray(fw.check_cauchy_derivatives(recurrent, (.018, .023)))
    yield "two contours", float(np.max(abs(contours-rates)/np.where(rates == 0, 1., abs(rates)))), 1.e-6
    rows = tuple(model.visits(env, mode, algorithm))
    raw = _cumulants([(sum(r.local_cash), r.weight) for r in rows])
    yield "cash rates against wallet increments", max(abs(float(x/240)-y) for x, y in zip(raw, rates)), 0
    shifts, redraw = kernel._paid_redraw()
    yield "endpoint shifts", max(abs(x-4*state) for x, state in zip(shifts, model.states(env))), 0
    law = {}
    for row in rows:
        key = model.states(env).index(row.move), sum(row.local_cash)
        law[key] = law.get(key, 0)+row.weight
    yield "joint local cash and mark", int(law != redraw), 0
    if tuple(estimates) == truth(env):
        conditional_score = raw[0]-RISK*num(env.news_move)**2*sum(r.weight*r.residual**2 for r in rows)
        yield "net objective", abs(plan.score-conditional_score), 0


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.SplitSession)
    if active:
        model = fw.SplitRound(env.decision)
        options = model.timing(env, mode, algorithm, trace=trace)
        trial = dict(initial=0, starting_state="par, 2 shares and 250 cash on each book, no commitments",
                     horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                     tilts=tuple(k/500 for k in (-4, -3, -2, -1, 1, 2, 3, 4)),
                     paths=131072, seed=5301701)
    else:
        model = fw.InactiveSpotPair(same_asset=True)
        options = {}
        trial = model.trial(env)
    capital = 2*fw.position_capital("spot", 0, 2*env.size_benchmark, env.capital_mark,
                                    reserves=50 if active else 0)
    return dict(kind="finite", model=model, states=model.states(env), initial=0 if active else "stationary",
                capital=capital, trial=trial, conditional=_conditional if active else model.conditional,
                profile_options=options, supplement=supplement)


def _served(interval):
    u, v = (num(interval)/240).as_integer_ratio()
    return Fraction(min(u, 1+v//40), u)


def _amounts(env, mode, decision):
    model = fw.SplitRound(env.decision)
    cash = residual = volume = 0
    for row in model.visits(env, mode, decision):
        cash += row.weight*sum(row.local_cash)
        residual += row.weight*row.residual
        volume += row.weight*sum((i+1)*abs(z) for _, i, z, *_ in row.events)
    return cash, residual, volume


def supplement(env, mode, algorithm, profile):
    entries = {"Time per event": "2 account lines, ≤1 plan lookup, ≤2 tickets",
               "Memory": "≤113 stored actions per plan, ≤2 active children",
               "Offline cost": "≤113 decision states, ≤11 actions each, ≤16 joint outcomes per action"}
    if not isinstance(env.customer_demand, fw.SplitSession):
        entries.update({key: "Zero edge, undefined elasticity, no assignment"
                        for key in fw.PROFILE_METRICS[15:21]})
        entries["Latency class"] = "none"
        return entries
    law = env.customer_demand
    decision = algorithm(law, env, mode)
    estimates = decision.keywords["estimates"]
    small = policy(law, env, mode, clip=1, estimates=estimates)
    one = _amounts(env, mode, small)[0]
    m, residual, volume = _amounts(env, mode, decision)
    if float(m/240) != profile["edge"]:
        raise ArithmeticError("channel and local-account gains differ")
    fmt = lambda x: fw.number(float(x))
    if not decision.keywords["plan"].opening:
        entries.update({key: "No entry, zero edge, undefined elasticity, no break"
                        for key in fw.PROFILE_METRICS[15:21]})
        entries["Capacity"] = f"1, 2 lot clips earn {fmt(one)}, 0 per visit, undefined elasticity"
        entries["Latency class"] = "none"
        return entries
    if min(m, volume, residual) <= 0:
        raise ArithmeticError("published sensitivities require a positive operating mean and exposure")
    a, f, c = map(num, (env.informed_move, env.maker_fee, env.new_cost))
    adverse = a+m/residual
    price = f+m/volume
    level = law.activity*c/(m+c)
    best = "2" if m > one else "1" if one > m else "1 and 2"
    entries.update({
        "Capacity": (f"1, 2 lot clips earn {fmt(one)}, {fmt(m)} per visit, best {best}, "
                     f"left E={fmt(2*(m-one)/m)}, cap 2"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": (f"E={fmt(-a*residual/m)}, formal A*={fmt(adverse)}, "
                                 + ("outside support" if adverse+num(env.news_move) > 16 else
                                    f"ticks [{math.floor(adverse)}, {math.ceil(adverse)}]")),
        "Flow sensitivity": f"E={fmt((m+c)/m)}, zero x={fmt(level)}",
        "Fee sensitivity": (f"E={fmt(-f*volume/m)}, slope {fmt(-volume/240)}/s per tick, "
                            f"formal f*={fmt(price)}"+(" outside support" if price > 1 else "")),
        "Interval sensitivity": (f"Undefined E at 240 s, either limit {fmt(m/9600)}/s, "
                                 "common dispatch lag ≤6 s"),
        "Latency class": "min, through 300 s on rational timers"})
    return entries


@lru_cache(maxsize=12)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    model = fw.SplitRound(env.decision)
    bound = policy(law, env, mode)
    plan = bound.keywords["plan"]
    kernel = fw.compile_policy(model, model.states(env), env, mode, bound)
    rows = tuple(model.visits(env, mode, bound))
    rates = kernel.long_run_class()[1].cumulants()
    cash = [(sum(r.local_cash), r.weight) for r in rows]
    m, v, third, fourth = _cumulants(cash)
    tests = {f"c{i}": (y/240, x) for i, (x, y) in enumerate(zip(rates, (m, v, third, fourth)), 1)}
    j, a = num(env.news_move), num(env.informed_move)
    residual = sum(r.weight*r.residual for r in rows)
    tests["entry"] = plan.score, m-RISK*j*j*sum(r.weight*r.residual**2 for r in rows)
    tests["completion"] = (plan.values[1, abs(plan.opening), law.fresh()][0],
                           sum(r.weight for r in rows if r.target and not r.residual)
                           /sum(r.weight for r in rows if r.target))
    tests["curvature"] = (-4*a*j*j*residual/(8*a*a*j*j+4*(a*a+j*j)**2),
                          fw.joint_convexity(kernel.long_run_class()[1], 240, initial="stationary")["gamma"])
    tests["slope"] = 4, fw.joint_convexity(kernel.long_run_class()[1], 240, initial="stationary")["beta"]
    end = _cumulants([(y+4*r.move, p) for (y, p), r in zip(cash, rows)])
    for k, (start, rate) in enumerate(zip(end, (m, v, third, fourth)), 1):
        tests[f"finite{k}"] = start+5*rate, fw.finite_moments(kernel, 1440)["cumulants"][k-1]
    spread = basis = volume = clock = 0
    for row in rows:
        n = row.target
        q = 4
        clock += row.weight*16*240
        basis += row.weight*(n*(law.premium+1)+Fraction(n-row.residual, 2))
        spread -= row.weight*n*(plan.opening < 0)
        for t, i, z, price, *_ in row.events:
            volume += row.weight*(i+1)*abs(z)
            if law.slot <= t < 4*law.slot:
                spread += row.weight*abs(z)*(1 if price != 100 else -1)/2
            if t >= 4*law.slot and mode == "taker":
                spread -= row.weight*abs(z)
            clock += row.weight*((q+z)**2-q*q)*(240-t)
            q += z
    timing = model.timing(env, mode, bound)["calendar_inventory"]
    tests["inventory"] = clock/240, sum(total**2*p for (_, _, total), p in timing.items())
    fees = -volume*num(env.maker_fee)
    mark = -residual*a
    payments = (spread, fees, basis, 0, mark, 0, 0, m-spread-basis-fees-mark)
    for k, key in enumerate(model.channels):
        tests[key] = payments[k], sum(row.weight*row.cash[k] for row in rows)

    def changed(physical):
        frozen = _prepare(physical, mode, plan, truth(env), 2)
        return _amounts(physical, mode, frozen)[0]

    tests["fees-up"] = m-volume/16, changed(replace(env, maker_fee=3/16, taker_fee=3/16))
    tests["tox-up"] = m-residual, changed(replace(env, informed_move=env.informed_move+1))
    tests["news-up"] = m, changed(replace(env, news_move=env.news_move+1))
    c = num(env.new_cost)
    for i in (1, 3):
        x = Fraction(i, 4)
        tests[f"flow-{i}"] = (m+c)*x/law.activity-c, changed(replace(env, customer_demand=replace(law, activity=x)))
    small = policy(law, env, mode, clip=1)
    one = tuple(model.visits(env, mode, small))
    tests["capacity"] = (small.keywords["plan"].score+RISK*j*j*sum(r.weight*r.residual**2 for r in one),
                         sum(r.weight*sum(r.cash) for r in one))
    return tests


@lru_cache(maxsize=8)
def _comparison(name, restriction):
    env = additional_markets()[name]
    law = env.customer_demand
    model = fw.SplitRound(env.decision)
    plan = _solve(env, "mixed", _forecast(env, truth(env)), restriction=restriction)
    # Grant every comparator the same paid two-lot passive acquisition.
    dealer = _prepare(env, "mixed", plan._replace(opening=2), truth(env), 2)
    result = sum(r.weight for r in model.visits(env, "mixed", dealer) if r.target and not r.residual)
    return plan.values[1, 2, law.fresh()][0], result/(law.activity*law.offer)


def _idle_rates(env):
    shared = env.name == "Common"
    scale = 2*env.size_benchmark
    rate = env.touch_rate if shared else env.hit_intercept*math.exp(env.kappa*env.half_spread)
    flow = (3 if shared else 2)*rate*env.informed_move**2/2
    news = env.news_rate*env.news_move**2
    variance = env.sigma**2*(17/16 if shared else 1)+flow+news
    fourth = flow*env.informed_move**2+news*env.news_move**2
    if shared:
        variance += env.drift_amplitude**2/env.signal_rate
        fourth += (.75*(env.sigma**4+flow**2)/env.signal_rate
                   -3*env.drift_amplitude**4/env.signal_rate**3)
    return scale**2*variance, scale**4*fourth


@lru_cache(maxsize=8)
def _idle(name):
    env = fw.market_preset(name)
    model = fw.InactiveSpotPair(same_asset=True)
    k = fw.compile_policy(model, model.states(env), env, "mixed", policy)
    return _idle_rates(env), k.cumulants()[1::2]


def claims():
    points = [dict(name=name, mode=mode) for name in additional_markets() for mode in fw.MODE_NAMES]
    def claim(key):
        return dict(points=points, formula=lambda p: _verify(**p)[key][0],
                    reference=lambda p: _verify(**p)[key][1])
    result = {key: claim(key) for key in (
        "c1", "c2", "c3", "c4", "finite1", "finite2", "finite3", "finite4", "entry", "completion",
        "curvature", "slope", "inventory", *fw.SplitRound.channels, "capacity", "fees-up", "tox-up",
        "news-up", "flow-1", "flow-3")}
    for restriction in (None, "single", "A1", "A2"):
        result["routes-"+str(restriction or "both").lower()] = dict(
            points=[dict(name=n, restriction=restriction) for n in additional_markets()],
            formula=lambda p: _comparison(**p)[0], reference=lambda p: _comparison(**p)[1])
    for i in range(2):
        result[f"endowment{2*i+2}"] = dict(
            points=[dict(name=n) for n in fw.PRESET_ROWS],
            formula=lambda p, i=i: _idle(**p)[0][i], reference=lambda p, i=i: _idle(**p)[1][i])

    def counted(p):
        period = num(p["period"])
        n = (period/240).numerator
        return Fraction(sum((-240*k) % period <= 6 for k in range(n)), n)
    result["calendar"] = dict(points=[dict(period=t) for t in (.001, 6, 12, 47, 48, 120, 239, 240, 241, 300)],
                              formula=lambda p: _served(p["period"]), reference=counted)
    return result


def _check_admission(env):
    law = env.customer_demand
    book = law.fresh()
    lag = Fraction(np.int8(1), np.int8(30))
    view = fw.SplitWindow(0, float(Fraction(361, 30)), lag, 0, 1, 100, 0,
                          book, law.touches(0, 1, 100, book), (2, 2))
    prepared = policy(law, env, "mixed", estimates=(env.kappa, 0, 0))
    orders = prepared(view, env, "mixed")
    if not orders or orders != prepared(view._replace(lag=Fraction(1, 30)), env, "mixed"):
        raise ArithmeticError("equivalent lags changed the intake")
    if (policy(view, env, "mixed", estimates=(env.kappa, False, 0))
            or prepared(view, env, np.array(["mixed"]))):
        raise ArithmeticError("invalid role or forecast reused the intake plan")


def verification_cases():
    extra = additional_markets()
    _check_admission(extra["Busy second queue"])
    evaluations = {mode: {} for mode in fw.MODE_NAMES}
    timing = {mode: [] for mode in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, actions):
                for v in (view, view._replace(pending=(1,)), view._replace(stopped=True),
                          view._replace(time=view.time+6, lag=6), view._replace(time=view.time+6.001)):
                    timing[mode].append((v, env))
                if any(actions):
                    lines = tuple(fw.DisposalLine(fw.TaggedQueue(np.uint64(q.ahead), q.own,
                                                                np.int64(q.behind)), done)
                                  for q, done in view.lines)
                    if policy(view._replace(lines=lines), env, mode) != policy(view, env, mode):
                        raise ArithmeticError("queue integer type changed dispatch")

            case = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((case["model"].observe(case["states"][0], env), env))
    # Busy mixed posts both lots on A1. Even a confirmed omission cannot leave an A2 child.
    env = extra["Busy second queue"]
    lines = (fw.DisposalLine(fw.TaggedQueue(2, 0, 0), 0), fw.DisposalLine(fw.TaggedQueue(2, 1, 1), 0))
    for t in (2, 3):
        touches = env.customer_demand.touches(t, 1, 100, lines)
        bad = fw.SplitWindow(t*48, t*48+12, 0, t, 1, 100, 2, lines, touches, (4, 2))
        if policy(bad, env, "mixed"):
            raise ArithmeticError("instruction against an unsubmitted child")
        timing["mixed"].append((bad, env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={}, prepare=gc.collect,
                evaluations=evaluations, timing=timing, claims=claims())


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        spread = dict(maker="Positive", taker="Negative",
                      mixed="Negative on Durable, positive elsewhere")[mode]
        third = "Positive on Durable, negative elsewhere" if mode == "maker" else "Negative"
        fourth = "Positive on Durable, negative elsewhere" if mode == "taker" else "Negative"
        capacity = "Zero on Costly, elsewhere positive" if mode == "taker" else "Positive"
        roi = ("N−1 draws of G plus one of G+4X, divided by C/U. Lower quantiles, strict loss, "
               "fractional ES. Idle Y=QΔS.")
        size = ("Mean +Θ(NmU/C), SD +Θ(√(NV)U/C), skew and excess with signs of T₃,T₄ "
                "and orders Θ(N⁻½), Θ(N⁻¹). Outer gaps ±Θ(SD), median gap o(SD), ES gap "
                "−Θ(SD), −log loss +Θ(NLι). Idle symmetric, SD +Θ(√T Q√v₀/C).")
        result[mode] = {
            "Edge rate": ("mU/L, m=xH−c for a live plan.", "Positive Θ((x−x*)HU/L), idle zero.", "exact"),
            "Sources of edge": ("U/L times E[(B−I)/2−nT−b_T(u+v), −fF, n(D+1)+(B+I)/2, "
                                "0, −AR, 0, 0, −cK].",
                                spread+" spread Θ(x), fees −Θ(fx), basis +Θ(Dx), "
                                "mark −Θ(A E[R]), tickets −Θ(c) in U/L. Others and idle zero.", "exact"),
            "Variance rate": ("VU²/L, V=Var(G). Idle Q²v₀.", "Positive Θ(xU²/L) at rare intake. "
                              "Idle +Θ(Q²v₀).", "exact"),
            "Sharpe rate": ("m/√(LV).", "Positive Θ((x−x*)H/√(LV)), idle zero.", "exact"),
            "Signed skew time": ("L sign(k₃) k₃²/V³.", third+" Θ(L) locally, idle zero.", "exact"),
            "Kurtosis time": ("L k₄/V².", fourth+" Θ(L) locally. Idle sign of fourth rate.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tG)/L, t≤0.", "Positive Θ(m²/(LV)) near "
                                       "regular break, idle zero.", "numeric"),
            "Drawdown exponent": ("E exp(−R*UG)=1, R*>0.", "Positive Θ(m/(UV)) near break, idle zero.", "numeric"),
            "Tail class": ("Finite actions and marks. Idle diffusion and bounded compound jumps.",
                           "Extrema ±Θ(NU) on trading visits. Idle unbounded with all exponential moments.", "exact"),
            "Decision-horizon convexity": ("β=4z₀, Γ=−4AJ²E[R]z₀/(d(8A²J²+4(A²+J²)²)).",
                                            "β +Θ(z₀), Γ −Θ(AJ²E[R]z₀/(d(A²+J²)²)). Idle Q, 0.", "exact"),
            "Relaxation-horizon convexity": ("No positive redraw horizon. Common β=Q, Γ=0.",
                                              "Common +Θ(Q), zero. Undefined elsewhere.", "exact"),
            "Inventory": ("Pr(q)=expected seconds at q / L, RMS √E[q²], maxima on events. "
                          "Zero renewal memory. Common relaxation 1/(2r_Y).",
                          "RMS and bounds +Θ(z₀), Common time +Θ(1/r_Y), idle stock fixed.", "exact"),
            "Capital": ("Service 2(4P₀z₀+50U). Idle 4qP₀, q shares per site.",
                        "Positive Θ(P₀z₀) with reserve fraction fixed.", "exact"),
            "One-day ROI": (roi, size, "numeric"),
            "Thirty-day ROI": (roi, size, "numeric"),
            "Capacity": ("Reoptimize at clips 1,2. E₂⁻=2(m₂−m₁)/m₂.",
                         capacity+" Θ(1) locally, boundary two lots, idle undefined.", "exact"),
            "Volatility sensitivity": ("∂m/∂J=E[jR]=0 at fixed plan.", "Zero, no break. Idle undefined.", "exact"),
            "Toxicity sensitivity": ("E=−A E[R]/m, A*=A+m/E[R].",
                                     "Negative Θ(A E[R]/m), idle undefined.", "exact"),
            "Flow sensitivity": ("E=xH/m, x*=c/H.", "Positive Θ(x/(x−x*)), idle undefined.", "exact"),
            "Fee sensitivity": ("Both roles f per share on A1 and 2f on A2. E=−f E[F]/m, f*=f+m/E[F].",
                                "Negative Θ(fx/m), idle undefined.", "exact"),
            "Interval sensitivity": ("Δ/L=p/q reduced. Fraction min(p,1+⌊q/40⌋)/p.",
                                     "Discontinuous, loss Θ(mU/L) off alignment. Idle undefined.", "exact"),
            "Latency class": ("Supremum over rational intervals giving positive mean.",
                              "Minutes, +Θ(L) on the declared range, idle none.", "exact"),
            "Time per event": ("Validate both lines and select the stored ticket pair.",
                               "Θ(1) on two bounded books.", "exact"),
            "Memory": ("Value and choice for each reached state, two live instructions.",
                       "Θ(S) plan words, idle Θ(1).", "exact"),
            "Offline cost": ("One comparison per admissible state and action, summing joint outcomes.",
                             "Θ(M) terms across all state-action-successor triples, idle Θ(1).", "exact")}
    return result


def calculate(env, mode, estimates=None, *, common=False):
    algorithm = policy if estimates is None else robust_policy(env, mode, *estimates)
    case = experiment(env, mode, algorithm)
    k = fw.compile_policy(case["model"], case["states"], env, mode, algorithm)
    out = fw.policy_profile(k, env.decision, case["capital"], initial=case["initial"],
                            catalogue_only=common, **case["profile_options"])
    if common:
        return out
    return {**fw.core_cells(k, out), **supplement(env, mode, algorithm, out)}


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
