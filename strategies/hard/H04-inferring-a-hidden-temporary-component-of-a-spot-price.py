"""H04. Infer a temporary spot displacement from rounded prices and public prints."""

import argparse
from collections import defaultdict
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
from typing import NamedTuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
BASE = Fraction(127, 128)
SIGNS = (-1, 1)
REPORTS = (-1, 0, 1)


def additional_markets():
    return {name: fw.local_price_preset(name, gap=d, news=j, adverse=2, maker=f,
                                        activity=x, survival=s, reach=.25, accuracy=p)
            for name, d, j, f, x, s, p in (
                ("Thin immediate depth", 11, 4, .125, .75, .25, .75),
                ("Costly resting orders", 11, 2, .875, .5, .875, .9375),
                ("Strong public signal", 7, 2, .125, .5, .875, .96875))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _estimates(env, values):
    k, j, a = fw.execution_estimates(values)
    if j % 1 or a % 1 or j+a+env.customer_demand.gap > 24:
        raise ValueError("invalid forecast on the funded tick grid")
    return k, int(j), int(a)


def _forecast(env, estimates):
    k, j, a = _estimates(env, estimates)
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), j, a


def _sign(x):
    return (x > 0)-(x < 0)


@lru_cache(maxsize=1024)
def _loss(cash):
    units = 8*cash
    if units % 1:
        raise ValueError("cash outside the eighth-tick grid")
    return BASE**int(units)


def _menu(mode, clip, w, o, v=0, q=0):
    yield 0
    base = q or o or v or w or 1
    roles = (2, 1) if mode == "maker" else (3,) if mode == "taker" else (2, 1, 3)
    for side in (-base, base):
        if abs(q+side) <= clip:
            for role in roles:
                yield side*role


class Plan(NamedTuple):
    score: Fraction
    first: object
    second: object
    values: object


@lru_cache(maxsize=128)
def _solve(env, mode, forecast, clip=2, feed="both"):
    """Backward induction with public-history masses. No posterior interpolation."""
    law = env.customer_demand
    if feed not in ("both", "prints", "price", "neither"):
        raise ValueError("unknown information set")
    reach, news, adverse = forecast
    f, t, c = map(num, (env.maker_fee, env.taker_fee, env.new_cost))
    gains = (0, -f, 1-f, -1-t)
    close = 1+t if mode == "taker" else f

    @lru_cache(None)
    def terminal(w, y, b, n):
        h = law.high(w, y)
        # Integrate the within-cell threshold and independent innovation separately.
        base = n*(y*(law.gap//2)-adverse*b)-abs(n)*close-c*bool(n)
        return _loss(base)*(1-h+h*_loss(n*y))*(_loss(news*n)+_loss(-news*n))/2

    @lru_cache(None)
    def second_cost(w, y, busy, q, code):
        result = 0
        for b in SIGNS:
            p = law.fill(code, reach, busy, b)
            result += ((1-p)*terminal(w, y, b, q)
                       +p*_loss(gains[abs(code)])*terminal(w, y, b, q+_sign(code)))
        return _loss(-c*bool(code))*result/2

    def visible(w, o, v):
        return (w if feed in ("both", "price") else 0,
                o if feed in ("both", "prints") else 0,
                v if feed in ("both", "prints") else 0)

    groups = defaultdict(list)
    for w, o, v, y, busy, mass in law.evidence():
        groups[visible(w, o, v)].append((w, y, busy, mass))
    first, second, values = {}, {}, {}
    continuation = defaultdict(int)
    for history, terms in groups.items():
        for q in REPORTS:
            key = (*history, q)
            costs = {code: sum(m*second_cost(w, y, busy, q, code) for w, y, busy, m in terms)
                     for code in _menu(mode, clip, *key)}
            best = second[key] = min(costs, key=costs.get)
            values[key] = costs[best]
            continuation[history[:2], q] += costs[best]
    for history, q in continuation:
        if q:
            continue
        costs = {}
        for code in _menu(mode, clip, *history):
            p = law.fill(code, reach)
            costs[code] = _loss(-c*bool(code))*(
                (1-p)*continuation[history, 0]+p*_loss(gains[abs(code)])*continuation[history, _sign(code)])
        best = first[history] = min(costs, key=costs.get)
        values[history] = costs[best]
    score = sum(values[h] for h in first)
    if feed != "both":
        first = {(w, o): first[visible(w, o, 0)[:2]] for w, o in product(REPORTS, repeat=2)}
        second = {(w, o, v, q): second[(*visible(w, o, v), q)]
                  for w, o, v, q in product(REPORTS, repeat=4)}
    return Plan(score, MappingProxyType(first), MappingProxyType(second), MappingProxyType(values))


@lru_cache(maxsize=128)
def _bind(env, mode, estimates, clip, feed, lots):
    fw.LocalPriceRound(env.decision).states(env)
    plan = _solve(env, mode, _forecast(env, estimates), clip, feed)
    return fw.bind_policy(_dispatch, clip=clip, estimates=estimates, plan=plan,
                          expected=(env, mode), feed=feed, lots=lots)


def _valid(state):
    if (type(state) is not fw.LocalWindow or state.stopped is not False
            or type(state.pending) is not tuple or state.pending
            or type(state.reports) is not tuple or not 1 <= len(state.reports) <= 4
            or type(state.touch) is not fw.Touch or type(state.time) not in (int, float)
            or type(state.lag) not in (int, float, Fraction)):
        return False
    lag = fw._bounded_lag(state.lag, 6)
    if lag is None:
        return False
    for i, r in enumerate(state.reports):
        if (type(r) is not fw.LocalReport or type(r.source) is not int or type(r.center) is not int
                or type(r.trade) is not int or type(r.shares) is not int):
            return False
        if not i:
            origin = int(r.source)
            if (not 0 <= origin <= 2**42-240 or origin % 240 or r.trade or r.shares != 2
                    or r.center not in (99, 100, 101)):
                return False
        if r.source != origin+60*i or r.trade not in REPORTS:
            return False
        if i in (1, 2) and (r.center != 100 or abs(int(r.shares)-2) >= i):
            return False
        if i == 3 and (r.trade or not 0 <= r.shares <= 4 or not 76 <= r.center <= 124):
            return False
    m = int(r.center)
    depth = 2 if i == 3 else 1
    # Integer release times are exact. For fractional lag round once on the feed clock.
    release = r.source+12
    if lag:
        release = float(release+lag)
    book = state.touch
    return (state.time == release and book.bid == m-1 and book.ask == m+1
            and book.bid_lots == depth and book.ask_lots == depth)


def policy(state, env, mode, *, estimates=None, clip=2, feed="both", lots=1):
    """Bind the decision table to the current feed, market, role and inventory limits."""
    law = env.customer_demand
    if not isinstance(law, fw.LocalPriceSession):
        return ()
    if not isinstance(mode, str) or mode not in fw.MODE_NAMES or not fw._integer(clip) or clip not in (1, 2):
        raise ValueError("invalid trading role or inventory band")
    if not fw._integer(lots) or lots not in (1, 2):
        raise ValueError("scale opening tickets to one or two lots")
    try:
        if not isinstance(feed, str):
            raise ValueError("expected an information set")
        belief = _estimates(env, truth(env) if estimates is None else estimates)
        bound = _bind(env, mode, belief, int(clip), feed, int(lots))
    except ValueError:
        if state is law:
            raise
        return ()
    return bound if state is law else bound(state, env, mode)


def _dispatch(state, env, mode, *, plan, expected, estimates=None, clip=2, feed="both", lots=1):
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    if state is env.customer_demand:
        return _bind(env, mode, estimates, clip, feed, lots)
    if not _valid(state) or len(state.reports) == 1:
        return ()
    rows = state.reports
    w, o = int(rows[0].center)-100, int(rows[1].trade)
    code = plan.first[w, o]
    if len(rows) >= 3:
        q = int(rows[2].shares)-2
        if q and q != _sign(code):
            return ()
        code = plan.second[w, o, int(rows[2].trade), q]
        if len(rows) == 4:
            n = int(rows[3].shares)-2
            if n not in (q, q+_sign(code)) or abs(n) > clip:
                return ()
            code = -_sign(n)*(3 if mode == "taker" else 1)
            size = abs(n)
    if not code:
        return ()
    if len(rows) < 4:
        size = min(lots, clip-_sign(code)*(rows[-1].shares-2))
        if size <= 0:
            return ()
    side = _sign(code)
    role = abs(code)
    price = int(rows[-1].center)+side*((role == 3)-(role == 2))
    # Eighth-tick fees and integral prices in the funded band add exactly in binary64.
    fee = env.taker_fee if role == 3 else env.maker_fee
    return (fw.QuoteIntent(side, price+side*fee, size, good_through=rows[-1].source+45),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.LocalPriceRound(env.decision).timing(env, mode, algorithm)


def _residuals(env, mode, plan, forecast):
    """Revalue the competing continuations from explicit executable levels."""
    law = env.customer_demand
    r, j, a = forecast
    f, t, c = map(num, (env.maker_fee, env.taker_fee, env.new_cost))

    def execution(k):
        return {-1: -t-1, 0: -f, 1: 1-f}[int(abs(k) == 2)-int(abs(k) == 3)] if k else 0

    @lru_cache(None)
    def payoff(w, y, b, n, gain):
        debit = abs(n)*(1+t if mode == "taker" else f)+c*bool(n)
        return sum(p*_loss(gain+n*level-debit)
                   for level, _, _, p in law.closing_levels(w, y, b, j, a))

    @lru_cache(None)
    def second(w, y, busy, q, k):
        score = 0
        for b in SIGNS:
            p = law.fill(k, r, busy, b)
            ticket = c*bool(k)
            score += (1-p)*payoff(w, y, b, q, -ticket)
            score += p*payoff(w, y, b, q+_sign(k), execution(k)-ticket)
        return score/2

    mass = defaultdict(list)
    for w, o, v, y, busy, p in law.evidence():
        mass[w, o, v].append((y, busy, p))
    errors = [abs(sum(p for terms in mass.values() for _, _, p in terms)-1), 0, 0]
    score = 0
    for w, o in product(REPORTS, repeat=2):
        for v, q in product(REPORTS, repeat=2):
            h = w, o, v, q
            costs = {k: sum(p*second(w, y, g, q, k) for y, g, p in mass[w, o, v])
                     for k in _menu(mode, 2, *h)}
            best = min(costs, key=costs.get)
            errors[1] += int(plan.second[h] != best or plan.values[h] != costs[best])
        entries = {}
        for k in _menu(mode, 2, w, o):
            p = law.fill(k, r)
            entries[k] = sum(z*plan.values[w, o, v, q]*_loss(gain-c*bool(k))
                             for v in REPORTS for z, q, gain in ((1-p, 0, 0), (p, _sign(k), execution(k))))
        best = min(entries, key=entries.get)
        score += entries[best]
        errors[2] += int(plan.first[w, o] != best or plan.values[w, o] != entries[best])
    errors[2] += int(score != plan.score)
    return errors


def _cumulants(law):
    mean = sum(p*y for y, p in law)
    v, k3, m4 = (sum(p*(y-mean)**j for y, p in law) for j in (2, 3, 4))
    return mean, v, k3, m4-3*v*v


def _conditional(state, env, mode, algorithm, horizon, theta):
    model = fw.LocalPriceRound(env.decision)
    rows = model.payments(env, mode, algorithm(env.customer_demand, env, mode))
    n, rest = divmod(horizon, env.decision)
    if rest or n < 1:
        raise ValueError("compare complete visits")

    def term(terminal):
        law = [(sum(cash)-(0 if terminal else 2*x), p) for (x, cash), p in rows]
        if theta is None:
            return float(sum(y*p for y, p in law))
        return math.log(math.fsum(float(p)*math.exp(theta*y) for y, p in law))
    return (n-1)*term(False)+term(True)-2*state*(1 if theta is None else theta)


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    model = fw.LocalPriceRound(env.decision)
    plan = algorithm.keywords["plan"]
    for label, error in zip(("branch mass", "second decisions", "first decisions"),
                            _residuals(env, mode, plan, _forecast(env, estimates))):
        yield label, error, 0
    states = model.states(env)
    kernel = fw.compile_policy(model, states, env, mode, algorithm)
    recurrent = kernel.long_run_class()[1]
    rates = recurrent.cumulants()
    contours = np.asarray(fw.check_cauchy_derivatives(recurrent, (.018, .023)))
    yield "two contours", float(np.max(abs(contours-rates)/np.where(rates == 0, 1., abs(rates)))), 1.e-6
    rows = model.paths(env, mode, algorithm)
    law = defaultdict(int)
    for row in rows:
        law[states.index(row.move), row.gain] += row.weight
    raw = _cumulants([(g, p) for (_, g), p in law.items()])
    yield "cash versus kernel", max(abs(float(x/240)-y) for x, y in zip(raw, rates)), 0
    shifts, redraw = kernel._paid_redraw()
    yield "endpoint shifts", max(abs(x-2*state) for x, state in zip(shifts, states)), 0
    yield "joint paid law", int(law != redraw), 0
    if tuple(estimates) == truth(env):
        yield "loss from settlement", abs(plan.score-sum(p*_loss(g) for (_, g), p in law.items())), 0


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.LocalPriceSession)
    if active:
        model = fw.LocalPriceRound(env.decision)
        options = model.timing(env, mode, algorithm, trace=trace)
        trial = dict(initial=0, starting_state="par, two shares and 250 cash, no outstanding orders",
                     horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                     tilts=tuple(k/500 for k in (-4, -3, -2, -1, 1, 2, 3, 4)),
                     paths=131072, seed=5401701)
    else:
        model = fw.InactiveSpotPair(single_site=True)
        options = {}
        trial = model.trial(env)
    capital = fw.position_capital("spot", 0, 2*env.size_benchmark, env.capital_mark,
                                  reserves=50 if active else 0)
    return dict(kind="finite", model=model, states=model.states(env), initial=0 if active else "stationary",
                capital=capital, trial=trial, conditional=_conditional if active else model.conditional,
                profile_options=options, supplement=supplement)


def _served(interval):
    u, v = (num(interval)/240).as_integer_ratio()
    return Fraction(min(u, 1+v//40), u)


def _mean(env, mode, plan, *, lots=1):
    dealer = partial(_dispatch, plan=plan, expected=(env, mode), lots=lots)
    rows = fw.LocalPriceRound(env.decision).visits(env, mode, dealer)
    return sum(r.weight*r.gain for r in rows)


def _flow(env, mode, plan, mean):
    law = env.customer_demand
    x = law.activity
    left, right = (_mean(replace(env, customer_demand=replace(law, activity=z)), mode, plan)
                   for z in (0, 1))
    curve = (left+x*(right-left)-mean)/(x*(1-x))
    return left, right-left-curve, curve


def _break_flow(a, b, d):
    if min(b, b+2*d) < 0:
        raise ValueError("outside the monotone activity branch")
    if a > 0:
        return "no break"
    lo, hi = 0, 1
    for _ in range(48):
        mid = Fraction(lo+hi, 2)
        if a+mid*(b+mid*d) <= 0:
            lo = mid
        else:
            hi = mid
    return "zero x≈"+fw.number(float(hi))


def supplement(env, mode, algorithm, profile):
    entries = {"Time per event": "≤4 reports, ≤2 lookups, ≤1 ticket",
               "Memory": "90 actions, one local prefix of ≤4 groups",
               "Offline cost": "90 decision cells, ≤7 actions, ≤4 hidden sign/activity pairs"}
    if not isinstance(env.customer_demand, fw.LocalPriceSession):
        entries.update({key: "Zero edge, undefined elasticity, no scheduled trade"
                        for key in fw.PROFILE_METRICS[15:21]})
        entries["Latency class"] = "none"
        return entries
    law = env.customer_demand
    decision = algorithm(law, env, mode)
    plan = decision.keywords["plan"]
    small = policy(law, env, mode, clip=1, estimates=decision.keywords["estimates"])
    model = fw.LocalPriceRound(env.decision)
    one = sum(r.weight*r.gain for r in model.paths(env, mode, small))
    rows = model.paths(env, mode, decision)
    m = sum(r.weight*r.gain for r in rows)
    if float(m/240) != profile["edge"] or _mean(env, mode, plan, lots=2) != m:
        raise ArithmeticError("failed local cash or two-lot capacity check")
    if not m:
        if one or any(any(r.codes) for r in rows):
            raise ValueError("zero edge with active orders needs separate slope calculation")
        entries.update({key: "No order, zero slope, undefined elasticity, no break"
                        for key in fw.PROFILE_METRICS[15:21]})
        entries["Latency class"] = "none"
        return entries
    fmt = lambda x: fw.number(float(x))
    x = law.activity
    a, f, t = map(num, (env.informed_move, env.maker_fee, env.taker_fee))
    volume = sum(r.weight*sum(abs(z) for _, z, _ in r.events) for r in rows)
    hit = sum(r.weight*r.position*r.side for r in rows)
    risk = "E=0, no break"
    if hit:
        level = a+m/hit
        risk = (f"E={fmt(-a*hit/m)}, formal A*={fmt(level)}, "+
                ("outside support" if level+env.news_move+law.gap > 24 else
                 f"ticks [{math.floor(level)}, {math.ceil(level)}]"))
    lower, slope, curve = _flow(env, mode, plan, m)
    fee = t+m/volume
    entries.update({
        "Capacity": (f"1→2 lots E=0, both earn {fmt(m)} per visit. Band 1 earns {fmt(one)}, "
                     f"band E={fmt(2*(m-one)/m)}"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": risk,
        "Flow sensitivity": (f"E={fmt(x*(slope+2*curve*x)/m)}, "+_break_flow(lower, slope, curve)),
        "Fee sensitivity": (f"E={fmt(-t*volume/m)}, slope {fmt(-volume/240)}/s per tick, "
                            f"formal t*={fmt(fee)}, "+("outside support" if fee+max(0, f-t) > 1 else
                            f"eighths [{math.floor(8*fee)}, {math.ceil(8*fee)}]")),
        "Interval sensitivity": (f"Undefined E at 240 s, either limit {fmt(m/9600)}/s, "
                                 "reserved dispatch lag ≤6 s"),
        "Latency class": "min, through 300 s on rational timers"})
    return entries


@lru_cache(maxsize=12)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    model = fw.LocalPriceRound(env.decision)
    bound = policy(law, env, mode)
    plan = bound.keywords["plan"]
    kernel = fw.compile_policy(model, model.states(env), env, mode, bound)
    rows = model.paths(env, mode, bound)
    recurrent = kernel.long_run_class()[1]
    rates = recurrent.cumulants()
    cash = [(r.gain, r.weight) for r in rows]
    m, v, third, fourth = _cumulants(cash)
    tests = {f"c{i}": (y/240, x) for i, (x, y) in enumerate(zip(rates, (m, v, third, fourth)), 1)}
    end = _cumulants([(r.gain+2*r.move, r.weight) for r in rows])
    moments = fw.finite_moments(kernel, 1440)["cumulants"]
    for i, (first, rate) in enumerate(zip(end, (m, v, third, fourth)), 1):
        tests[f"finite{i}"] = first+5*rate, moments[i-1]
    v2, v4 = (sum(r.weight*r.move**j for r in rows) for j in (2, 4))
    cross = sum(r.weight*(r.gain-m)*r.move**2 for r in rows)
    regression = fw.joint_convexity(recurrent, 240, initial="stationary")
    tests["curvature"] = cross/(v4+v2**2), regression["gamma"]
    tests["slope"] = 2, regression["beta"]

    spread = basis = fees = volume = hit = tickets = clock = 0
    for row in rows:
        p = row.weight
        q = 2
        clock += p*4*240
        basis += p*row.position*row.recovery
        tickets += p*sum(map(bool, row.codes))
        for t, z, take in row.events:
            stage = int(t//60)
            volume += p*abs(z)
            spread += p*abs(z)*(int(abs(row.codes[stage-1]) == 2)-take)
            fees -= p*abs(z)*num(env.taker_fee if take else env.maker_fee)
            hit += p*(stage == 2 and not take)
            clock += p*((q+z)**2-q*q)*(240-t)
            q += z
    timing = model.timing(env, mode, bound)["calendar_inventory"]
    tests["inventory"] = clock/240, sum(q*q*p for q, p in timing.items())
    payments = (spread, fees, basis, 0, -hit*num(env.informed_move), 0, 0, -tickets*num(env.new_cost))
    for k, key in enumerate(model.channels):
        tests[key] = payments[k], sum(row.weight*row.cash[k] for row in rows)

    tests["capacity"] = m, _mean(env, mode, plan, lots=2)
    tests["fees-up"] = m-volume/8, _mean(replace(env, maker_fee=env.maker_fee+.125,
                                                taker_fee=env.taker_fee+.125), mode, plan)
    tests["tox-up"] = m-hit, _mean(replace(env, informed_move=env.informed_move+1), mode, plan)
    tests["news-up"] = m, _mean(replace(env, news_move=env.news_move+1), mode, plan)
    a, b, d = _flow(env, mode, plan, m)
    for i in (1, 3, 7):
        x = Fraction(i, 8)
        tests[f"flow-{i}"] = a+x*(b+d*x), _mean(replace(env, customer_demand=replace(law, activity=x)),
                                                mode, plan)
    for feed in ("both", "price", "prints", "neither"):
        dealer = policy(law, env, mode, feed=feed)
        score = sum(r.weight*_loss(r.gain) for r in model.paths(env, mode, dealer))
        tests["feed-"+feed] = dealer.keywords["plan"].score, score
    return tests


def _idle_rates(env):
    shared = env.name == "Common"
    scale = env.size_benchmark
    rate = env.touch_rate if shared else env.hit_intercept*math.exp(env.kappa*env.half_spread)
    flow = (3 if shared else 1)*rate*env.informed_move**2/2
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
    model = fw.InactiveSpotPair(single_site=True)
    k = fw.compile_policy(model, model.states(env), env, "mixed", policy)
    return _idle_rates(env), k.cumulants()[1::2]


def claims():
    points = [dict(name=name, mode=mode) for name in additional_markets() for mode in fw.MODE_NAMES]

    def claim(key):
        return dict(points=points, formula=lambda p: _verify(**p)[key][0],
                    reference=lambda p: _verify(**p)[key][1])

    result = {key: claim(key) for key in (
        "c1", "c2", "c3", "c4", "finite1", "finite2", "finite3", "finite4", "curvature", "slope",
        "inventory", *fw.LocalPriceRound.channels, "capacity", "fees-up", "tox-up", "news-up",
        "flow-1", "flow-3", "flow-7", "feed-both", "feed-price", "feed-prints", "feed-neither")}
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
    reports = (fw.LocalReport(0, 99, 0, 2), fw.LocalReport(60, 100, -1, 2))
    lag = Fraction(np.int8(1), np.int8(30))
    view = fw.LocalWindow(float(Fraction(2161, 30)), lag, reports, fw.Touch(99, 101, 1, 1))
    maker = policy(law, env, "maker")
    if not maker(view, env, "maker") or policy(view, env, "maker", feed="neither"):
        raise ArithmeticError("the first order used the wrong feed or release time")
    limited = policy(law, env, "maker", clip=1)
    second = view._replace(time=132, lag=0, reports=reports+(fw.LocalReport(120, 100, -1, 1),))
    if limited(second, env, "maker"):
        raise ArithmeticError("second sale exceeded the one-lot band")
    policy(law, env, "maker", estimates=(env.kappa, env.news_move, 1))
    if (policy(view, env, "maker", estimates=(env.kappa, env.news_move, True))
            or maker(view, env, np.array(["maker"]))):
        raise ArithmeticError("invalid input reused the first order")


def verification_cases():
    extra = additional_markets()
    _check_admission(extra["Costly resting orders"])
    evaluations = {mode: {} for mode in fw.MODE_NAMES}
    timing = {mode: [] for mode in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, code):
                timing[mode].append((view, env))
                if len(view.reports) < 4:
                    for v in (view._replace(pending=(1,)), view._replace(stopped=True),
                              view._replace(time=view.time+6, lag=6), view._replace(time=view.time+6.001)):
                        timing[mode].append((v, env))

            case = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((case["model"].observe(case["states"][0], env), env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={}, prepare=gc.collect,
                evaluations=evaluations, timing=timing, claims=claims())


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        third = "Negative on Costly, positive elsewhere" if mode == "maker" else "Positive"
        spread = "zero" if mode == "maker" else "−Θ(E[I])"
        mark = "−Θ(Ah)" if mode == "maker" else "zero"
        band = "Thin and Strong" if mode == "taker" else "Thin"
        flow = dict(maker="Positive Θ(x m′/m)", taker="Zero",
                    mixed="Zero on Costly, positive Θ(x m′/m) elsewhere")[mode]
        roi = ("N−1 draws of G and one of G+2X, times U/C. Strict loss and lower quantiles, "
               "fractional signed ES. Idle QΔS/C.")
        scaling = ("Mean +Θ(NmU/C), SD +Θ(√(NV)U/C). Skew and excess eventually have signs of k₃,k₄ "
                   "and orders Θ(N⁻½), Θ(N⁻¹). Outer quantile gaps ±Θ(SD), median gap o(SD), ES gap "
                   "−Θ(SD), −log loss +Θ(NLι). Idle symmetric, SD +Θ(√T Q√v₀/C).")
        result[mode] = {
            "Edge rate": ("mU/L, m=a₀+a₁x+a₂x².", "Positive Θ(mU/L), linear at a simple zero, idle zero.", "exact"),
            "Sources of edge": ("U/L times E[B−I, −fF−tI, nD, 0, −Ah, 0, 0, −cK].",
                                "Spread "+spread+", fees −Θ(f E[F]+t E[I]), basis +Θ(d E[ny]), "
                                "mark "+mark+", messages −Θ(c E[K]) in U/L. Others and idle zero.", "exact"),
            "Variance rate": ("VU²/L, V=Var(G). Idle Q²v₀.",
                              "Positive Θ(VU²/L), quadratic in J for fixed orders with exposure. Idle +Θ(Q²v₀).", "exact"),
            "Sharpe rate": ("m/√(LV).", "Positive Θ(m/√(LV)), idle zero.", "exact"),
            "Signed skew time": ("L sign(k₃) k₃²/V³.", third+" Θ(L) locally, idle zero.", "exact"),
            "Kurtosis time": ("L k₄/V².", "Positive Θ(L) locally, idle sign of fourth rate.", "exact"),
            "Terminal loss exponent": ("−min log E exp(uG)/L, u≤0.",
                                       "Positive Θ(m²/(LV)) near regular break, idle zero.", "numeric"),
            "Drawdown exponent": ("E exp(−R*UG)=1, R*>0.",
                                  "Positive Θ(m/(UV)) near regular break, idle zero.", "numeric"),
            "Tail class": ("Finite prices and tickets. Idle diffusion and bounded compound jumps.",
                           "Extrema ±Θ(NU) over N visits. Idle unbounded with all exponential moments.", "exact"),
            "Decision-horizon convexity": ("β=2z₀, Γ=z₀ Cov(G,X²)/(τ(v₄+v₂²)).",
                                            "β +Θ(z₀), Γ +Θ(z₀/τ) locally. Idle Q, 0.", "exact"),
            "Relaxation-horizon convexity": ("No positive redraw horizon. Common β=Q, Γ=0.",
                                              "Common +Θ(Q), zero. Undefined elsewhere.", "exact"),
            "Inventory": ("Mass from expected seconds divided by L, RMS √E[q²], path maximum. "
                          "Zero redraw memory. Common relaxation 1/(2r_Y).",
                          "RMS and bound +Θ(z₀), Common time +Θ(1/r_Y), idle stock fixed.", "exact"),
            "Capital": ("4P₀z₀+50U, idle 2QP₀.", "Positive Θ(P₀z₀) at fixed reserve ratio.", "exact"),
            "One-day ROI": (roi, scaling, "numeric"),
            "Thirty-day ROI": (roi, scaling, "numeric"),
            "Capacity": ("Opening lots 1→2, E=0. Reoptimize bands 1,2, E₂⁻=2(m₂−m₁)/m₂.",
                         f"Saturated at one. Band effect zero on {band}, +Θ(1) elsewhere, idle undefined.", "exact"),
            "Volatility sensitivity": ("∂m/∂J=E[nj]=0.", "Zero, no break. Idle undefined.", "exact"),
            "Toxicity sensitivity": ("E=−Ah/m, A*=A+m/h when h>0.",
                                     ("Negative Θ(Ah/m)" if mode == "maker" else "Zero, no break")+
                                     ", idle undefined.", "exact"),
            "Flow sensitivity": ("E=x(a₁+2a₂x)/m, solve m=0 on [0,1].",
                                 flow+", idle undefined.", "numeric"),
            "Fee sensitivity": ("Parallel shift keeping f−t fixed. E=−tE[F+I]/m, t*=t+m/E[F+I].",
                                "Negative Θ(t E[F+I]/m), idle undefined.", "exact"),
            "Interval sensitivity": ("Δ/L=p/q reduced. Fraction min(p,1+⌊q/40⌋)/p.",
                                     "Discontinuous, loss Θ(mU/L) off alignment. Idle undefined.", "exact"),
            "Latency class": ("Upper admissible rational interval with positive mean.",
                              "Minutes, +Θ(L) on the declared range, idle none.", "exact"),
            "Time per event": ("Validate prefix and apply stored decisions.",
                               "Θ(1) with bounded releases and order menu.", "exact"),
            "Memory": ("Two decision tables plus dated prefix.", "Θ(S) table entries, idle Θ(1).", "exact"),
            "Offline cost": ("Contract hidden branches for each eligible action and inventory state.",
                             "Θ(SAH) weighted terms for S cells, A actions and H hidden branches, idle Θ(1).", "exact")}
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
