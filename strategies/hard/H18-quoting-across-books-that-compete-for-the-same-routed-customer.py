"""H18. Quote two separately funded bids for one routed seller."""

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

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
RISK = Fraction(1, 32)
PAR = 8192
PERIOD = 3600


def additional_markets():
    return {name: fw.parent_preset(name, gap=g, activity=x, survival=s, wide_a=p, contact=h,
                                    reach=r, costly=u, adverse=a, news=v, cost=c)
            for name, g, x, s, p, h, r, u, a, v, c in (
                ("Costly split", 8, 15/16, 3/4, 1/2, 3/4, 49/64, 3/4, 1, 8, 1/2),
                ("Durable limits", 12, 7/8, 15/16, 3/4, 7/8, 225/256, 1/2, 1, 2, 1/8),
                ("Fleeting limits", 5, 7/8, 3/4, 3/4, 5/8, 49/64, 1/2, 1, 2, 1/8))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _menu(mode, clip):
    actions = [(-1, 0)]
    if mode != "maker":
        actions.append((0, 1))
    if mode != "taker":
        actions.extend(product((1, 2), range(1, clip+1)))
    return tuple(product(actions, repeat=2))


def _tables(env, mode, estimates, clip):
    """Price each pair against its own routing response."""
    law = env.customer_demand
    reach, v, a = _forecast(env, estimates)
    d = law.gap-a-2*num(env.maker_fee)-int(mode == "taker")
    c = num(env.new_cost)

    def score(pair, toll):
        cost = c*sum(n > 0 for i, n in pair)
        total = -cost
        for _, stock, weight in law.fills(pair, toll, reach):
            lots = sum(stock)
            gross = sum(i*y for (i, n), y in zip(pair, stock))
            total += weight*(lots*d+gross-c*sum(y > 0 for y in stock)-RISK*(v*lots)**2)
        return total

    menu = _menu(mode, clip)
    return MappingProxyType({k: MappingProxyType({ab: score(ab, k) for ab in menu}) for k in (0, 2)})


def _bind(env, mode, estimates, clip, chosen):
    law = env.customer_demand
    f8, c8 = int(8*env.maker_fee), int(8*env.new_cost)
    chosen = {k: chosen[k] for k, _ in law.tolls()}
    receipts = set()
    for k, pair in chosen.items():
        # Removing a bid can redirect the customer. Reprice the actual pair.
        for mask in range(4):
            if any(mask & (1 << i) and not n for i, (_, n) in enumerate(pair)):
                continue
            sent = tuple((-1, 0) if mask & (1 << i) else order for i, order in enumerate(pair))
            for z, q, _ in law.fills(sent, k, law.reach):
                debit = law.debit8(sent, q, f8, c8)
                for news in (-env.news_move, env.news_move):
                    receipts.add((k, mask, q, debit, law.par+news-z*env.informed_move))
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          opening=MappingProxyType(chosen), receipts=frozenset(receipts))


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    fw.ParentRound().states(env)
    table = _tables(env, mode, estimates, clip)
    return _bind(env, mode, estimates, clip,
                 {k: max(row, key=row.get) for k, row in table.items()})


def policy(state, env, mode, *, clip=2, estimates=None):
    if not isinstance(env, fw.Market):
        return ()
    law = env.customer_demand
    if (not isinstance(law, fw.ParentSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        # Physical moves are already whole ticks on the market. Normalize outside forecasts.
        belief = truth(env) if estimates is None else fw.execution_estimates(estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, opening, receipts):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip)
    if (type(state) is not fw.ParentWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending
            or type(state.source) is not int or not 0 <= state.source < 2**53-PERIOD
            or type(state.time) is not int or state.time != state.source+12
            or type(state.toll) is not int or state.toll not in opening
            or type(state.mark) is not int or state.mark.bit_length() > 53
            or type(state.books) is not tuple or len(state.books) != 2):
        return ()
    when = state.source % PERIOD
    if when not in law.dates:
        return ()
    final = when == law.dates[1]
    if type(state.omitted) is not int or not 0 <= state.omitted <= 3 or state.omitted and not final:
        return ()
    for pair in (state.stock, state.debit8):
        if type(pair) is not tuple or len(pair) != 2:
            return ()
        for n in pair:
            if type(n) is not int or not 0 <= n <= 8*law.wallet:
                return ()
    if final:
        if (state.toll, state.omitted, state.stock, state.debit8, state.mark) not in receipts:
            return ()
    elif state.stock != (0, 0) or state.debit8 != (0, 0) or state.mark != PAR:
        return ()
    touch = law.touch(final, state.mark)
    for book in state.books:
        if type(book) is not fw.Touch or book != touch:
            return ()
    expiry = state.source+55
    if final:
        net = state.mark-int(mode == "taker")-env.maker_fee
        return tuple(fw.QuoteIntent(-1, net, q, good_through=expiry) if q else None for q in state.stock)
    return tuple(fw.QuoteIntent(1, touch.ask-i+env.maker_fee, n, good_through=expiry) if n else None
                 for i, n in opening[state.toll])


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ParentRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.ParentRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _score(rows, v):
    return sum(r.weight*(sum(r.cash)-RISK*(v*sum(r.stock))**2) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ParentSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use complete settlement cycles")
    rows = _rows(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.ParentSession)
    if active:
        model = fw.ParentRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No routed customer. Unenrolled account holds only cash."),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = fw.ParentSession.capital
    trial = dict(initial=0, starting_state="both books at par, separate cash balances, zero stock" if active else "cash only",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=618073)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _kernel(env, mode, algorithm):
    model = fw.ParentRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _loadings(rows):
    lots = sum(r.weight*sum(r.stock) for r in rows)
    sends = sum(r.weight*sum(n > 0 for i, n in r.opening) for r in rows)
    return lots, sends


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.ParentSession):
        cells = {"Time per event": "1 eligibility check, 0 orders",
                 "Memory": "0 route tables or live orders", "Offline cost": "0 route solves"}
        cells.update({k: "No parent service, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    pairs = {"maker": 25, "taker": 4, "mixed": 36}[mode]
    receipt_limit = 52 if mode == "taker" else 60
    cells = {"Time per event": "2 books, 1 table lookup, ≤2 orders",
             "Memory": f"≤2 joint openings, ≤{receipt_limit} closing receipts, ≤2 pending",
             "Offline cost": f"2 tolls × {pairs} pairs × ≤25 customer outcomes, bind ≤8 sent pairs"}
    plan = algorithm(law, env, mode)
    one = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    small = _summary(_rows(env, mode, one))[0]
    rows = _rows(env, mode, plan)
    mean = _summary(rows)[0]
    lots, sent = _loadings(rows)
    fee, a, x = num(env.maker_fee), env.informed_move, law.activity
    charge = sent*num(env.new_cost)
    if float(mean/PERIOD) != profile["edge"]:
        raise ArithmeticError("routed edge mismatch")
    if mean <= 0 or not x or not charge:
        raise ValueError("use the active funded forecast panel for this comparison")
    fmt = lambda z: fw.number(float(z))

    def wins(slope, now, low, high, scale=1):
        grid = [k for k in range(low, high+1) if mean-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    cells.update({
        "Capacity": "one lot per book "+fmt(small/PERIOD)+"/s, E="+fmt(2*(mean-small)/mean)
                    +", best limit "+("1" if small > mean else "2" if mean > small else "1 and 2"),
        "Volatility sensitivity": "E=0, positive ticks 1–32",
        "Toxicity sensitivity": "E="+fmt(-a*lots/mean)+", positive ticks "+wins(lots, a, 1, 32),
        "Flow sensitivity": "E="+fmt(1+charge/mean)+", positive above "+fmt(x*charge/(mean+charge))+" through 1",
        "Fee sensitivity": "E="+fmt(-2*fee*lots/mean)+", positive eighths "+wins(2*lots, fee, 0, 128, 8),
        "Interval sensitivity": "E=0 inside hourly steps, negative jumps, no finite break",
        "Latency class": "min, unbounded spacing with both local closes reserved"})
    return cells


def _best(law, table):
    return (1-law.costly)*max(table[0].values())+law.costly*max(table[2].values())


def _residuals(env, mode, estimates, clip, chosen):
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    f8, c8 = int(8*env.maker_fee), int(8*env.new_cost)
    table = _tables(env, mode, estimates, clip)
    possible = {k for k, p in ((0, 1-law.costly), (2, law.costly)) if p}
    if set(chosen) != possible:
        raise ArithmeticError("opening plan contradicts the split charge distribution")
    for k, scores in table.items():
        if len(scores) != ((1+int(mode != "maker")+2*clip*int(mode != "taker"))**2):
            raise ArithmeticError("incomplete menu")
        for pair, score in scores.items():
            value = 0
            for z, stock, w in law.fills(pair, k, r):
                paid = sum(law.debit8(pair, stock, f8, c8))
                charge = c8*sum(y > 0 for y in stock)
                q = sum(stock)
                outcomes = tuple((PAR-a*z+j*v-int(mode == "taker"))*q
                                 -Fraction(paid+f8*q+charge, 8) for j in (-1, 1))
                value += w*(sum(outcomes)/2-RISK*((outcomes[1]-outcomes[0])/2)**2)
            yield abs(value-score)
        if k not in chosen:
            continue
        optimum = min(scores, key=lambda pair: (-scores[pair], pair))
        if optimum != chosen[k]:
            raise ArithmeticError("wrong pair or tie order")
        yield max(scores.values())-scores[chosen[k]]


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    plan = algorithm(law, env, mode)
    f, c = num(env.maker_fee), num(env.new_cost)
    for clip in (1, 2):
        current = plan if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "joint optimum "+str(clip), max(_residuals(env, mode, estimates, clip,
                                                         current.keywords["opening"])), 0
        rows = _rows(env, mode, current)
        for row in rows:
            sale = PAR+row.move-int(mode == "taker")
            gain = 0
            for (i, n), q in zip(row.opening, row.stock):
                if not 0 <= q <= n <= clip or sum(row.stock) > 2*row.active:
                    raise ArithmeticError("unfunded display or double-counted child")
                debit = q*(PAR-law.gap-i+f)+c*bool(n)
                reserve = n*(PAR-law.gap-i+2*f)+2*c*bool(n)
                paid = (sale-f)*q-c*bool(q)-debit
                if reserve+719*190 > law.wallet or paid < -190:
                    raise ArithmeticError("unfunded renewal")
                gain += paid
            if gain != sum(row.cash):
                raise ArithmeticError("two-site cash mismatch")
        yield "local funding "+str(clip), max(0, 719*190+16446-law.wallet), 0
        if tuple(estimates) == truth(env):
            target = _best(law, _tables(env, mode, estimates, clip))
            yield "paid optimum "+str(clip), abs(target-_score(rows, env.news_move)), 0
    _, k = _kernel(env, mode, plan)
    rates = k.cumulants()
    target = _summary(rows)
    yield "cash cumulants", max(abs(float(x/PERIOD)-y) for x, y in zip(target, rates)), 0
    size = max(float(abs(sum(r.cash))) for r in rows)
    if size:
        ref = fw.check_cauchy_derivatives(k, (.16/size, .24/size))
        yield "relative two radii", float(np.max(np.abs(ref-rates)/np.abs(rates))), 1.e-6
    else:
        # The joint forecast can suppress both orders at both tolls.
        yield "constant cash", max(abs(rates)), 0
    yield "boundary redraw", abs(k.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    a, v, x = env.informed_move, env.news_move, law.activity
    f, c = num(env.maker_fee), num(env.new_cost)
    plan = policy(law, env, mode)
    full, k = _kernel(env, mode, plan)
    rows = _rows(env, mode, plan)
    mean = _summary(rows)[0]
    tests = {}
    finite = fw.finite_moments(full, 6*PERIOD)["cumulants"]
    for j, (r, rate, moment) in enumerate(zip(_summary(rows), k.cumulants(), finite), 1):
        tests[f"rate{j}"] = r/PERIOD, rate
        tests[f"finite{j}"] = 6*r, moment
    for clip in (1, 2):
        current = policy(law, env, mode, clip=clip)
        tests[f"score{clip}"] = (_best(law, _tables(env, mode, truth(env), clip)),
                                _score(_rows(env, mode, current), v))
    lots, sent = _loadings(rows)
    charges = c*sent
    closes = sum(r.weight*sum(y > 0 for y in r.stock) for r in rows)
    basis = (law.gap+Fraction(5, 2))*lots
    messages = -charges-c*closes
    spread = mean-basis+(a+2*f)*lots-messages
    expected = (spread, -2*f*lots, basis, -a*lots, 0, 0, 0, messages)
    for i, key in enumerate(fw.ParentRound.channels):
        tests[key] = expected[i], sum(r.weight*r.cash[i] for r in rows)
    clock = fw.ParentRound().timing(env, mode, plan)
    end = 2724 if mode == "taker" else 2754
    total = 0
    for r in rows:
        first, second = (624 if i == 0 else 654 for i, _ in r.opening)
        y, z = r.stock
        total += r.weight*((end-first)*y*y+(end-second)*z*z+2*y*z*(end-max(first, second)))
    tests["residence"] = total/PERIOD, sum(p*q*q for q, p in clock["calendar_inventory"].items())
    tests["redraw"] = 0, k.relaxation()
    # Derive from customer activity and innovation alone, then compare the full regression.
    b = x*(1-x)
    gain = (mean+charges)/x
    second = v*v+a*a*b
    fourth = v**4+6*v*v*a*a*b+a**4*b*(1-3*b)
    beta = (v*v*lots-a*b*gain)/(2*second)
    gamma = (a*a*b*(1-2*x)*gain-2*a*v*v*(1-x)*lots)/(fourth+second*second)
    ref = fw.joint_convexity(k, PERIOD, "stationary")
    tests["slope"] = beta, ref["beta"]
    tests["curvature"] = gamma, ref["gamma"]

    def changed(da=0, dv=0, df=0, activity=x):
        other = fw.parent_preset(name, news=v+dv, adverse=a+da, fee=float(f+df), cost=float(c),
                                 **vars(replace(law, activity=activity)))
        fixed = _bind(other, mode, truth(env), 2, plan.keywords["opening"])
        return _summary(_rows(other, mode, fixed))[0]

    tests["toxicity"] = mean-lots, changed(da=1)
    tests["volatility"] = mean, changed(dv=1)
    tests["fee_axis"] = mean-lots/4, changed(df=Fraction(1, 8))
    tests["activity"] = gain/2-charges, changed(activity=Fraction(1, 2))
    tests["break_even"] = 0, changed(activity=charges/gain)
    return tests


@lru_cache(maxsize=12)
def _interaction(name, reverse, index):
    env = additional_markets()[name]
    law = env.customer_demand
    x, s = law.activity, law.survival
    b = law.wide_a if reverse else 1-law.wide_a
    w = law.contact*(law.reach if index == 2 else 1)
    d = law.gap-env.informed_move-2*num(env.maker_fee)
    c = num(env.new_cost)
    risk = RISK*env.news_move**2
    primary = ((0, 1), (index, 2))
    alone = ((-1, 0), (index, 2))
    if reverse:
        primary, alone = primary[::-1], alone[::-1]
    def run(pair):
        return _rows(env, "mixed", _bind(env, "mixed", truth(env), 2, {0: pair, 2: pair}))
    rows = run(primary)
    i = int(reverse)
    first, last = (sum(r.weight*r.stock[j] for r in rows) for j in (i, 1-i))
    joint = sum(r.weight*r.stock[0]*r.stock[1] for r in rows)
    diff = _score(rows, env.news_move)-_score(run(alone), env.news_move)
    delta = -c+x*s*((1-w*b)*d-index*w*b-c-risk*(1-w+3*w*(1-b)))
    return {"first": (x*s, first), "residual": (x*w*(1+b*(1-s)), last),
            "joint": (x*s*w, joint), "increment": (delta, diff),
            "cross": (x*s*w*(1-x*(1+b*(1-s))), joint-first*last)}


def _comparison_market(activity, wide, costly):
    base = additional_markets()["Durable limits"]
    x, p, u = Fraction(activity, 8), Fraction(wide, 8), Fraction(costly, 4)
    law = replace(base.customer_demand, activity=x, wide_a=p, costly=u)
    return replace(base, customer_demand=law, informed_probability=float(x))


@lru_cache(maxsize=12)
def _preference(activity, wide, costly):
    env = _comparison_market(activity, wide, costly)
    law = env.customer_demand
    x, p, u = law.activity, law.wide_a, law.costly
    table = _tables(env, "mixed", truth(env), 2)
    a, b = ((1, 2), (0, 1)), ((2, 2), (1, 2))
    if any(max(table[k], key=table[k].get) != t for k, t in ((0, a), (2, b))):
        raise ArithmeticError("lost the price response")
    def paid(first, second):
        plan = _bind(env, "mixed", truth(env), 2, {0: first, 2: second})
        return _score(_rows(env, "mixed", plan), env.news_move)
    def capped(limit):
        return sum(prob*max(y for pair, y in table[k].items() if sum(n for _, n in pair) <= limit)
                   for k, prob in ((0, 1-u), (2, u)))
    blind = max((1-u)*table[0][pair]+u*table[2][pair] for pair in table[0])
    one = sum(prob*max(y for pair, y in table[k].items() if min(n for _, n in pair) == 0)
              for k, prob in ((0, 1-u), (2, u)))
    target = paid(a, b)
    first = x*(20174+637*p)/1024-Fraction(1, 4)
    second = x*(327936+5453*p)/16384-Fraction(1, 4)
    info = x*min(u*(5152-4739*p), (1-u)*(18914*p-5152))/16384
    return {"informed": ((1-u)*first+u*second, target),
            "blind": (info, target-blind), "three": (first, capped(3)),
            "two": (x*((1-u)*Fraction(637, 32)+u*Fraction(10087, 512))-Fraction(1, 4), capped(2)),
            "one": (x*(644+637*p)/64-Fraction(1, 8), one)}


def _omission(activity, wide, costly, numerator, denominator):
    """Compare planned sizes when B may be withheld before submission."""
    env = _comparison_market(activity, wide, costly)
    law = env.customer_demand
    x, p, u = law.activity, law.wide_a, law.costly
    e = Fraction(numerator, denominator)
    extra = (1-e)*(5152-4739*p)-e*(7364+7147*p)
    formula = u*x*max(0, extra, (1-e)*(10605-15645*p))/16384
    gap = 0
    for k, row in _tables(env, "mixed", truth(env), 2).items():
        # The surviving order sees the seller's new response to A alone.
        scores = {ab: (1-e)*value+e*row[ab[0], (-1, 0)] for ab, value in row.items()}
        restricted = max(v for (a, b), v in scores.items() if a[1]+b[1] <= 3)
        gap += (u if k else 1-u)*(max(scores.values())-restricted)
    return {"omission": (formula, gap)}


@lru_cache(maxsize=32)
def _frontier(name, numerator):
    """Price an arbitrary toll mixture both by conditioning and by a new solve."""
    env = additional_markets()[name]
    law = env.customer_demand
    u = Fraction(numerator, 10**8)
    other = replace(env, customer_demand=replace(law, costly=u))
    moments = {}
    for mode in fw.MODE_NAMES:
        rows = _rows(env, mode, policy(law, env, mode))
        def mix(k):
            return sum(row.weight*sum(row.cash)**k*(u/law.costly if row.toll else
                       (1-u)/(1-law.costly)) for row in rows)
        mean, var = _summary(_rows(other, mode, policy(other.customer_demand, other, mode)))[:2]
        if min(mean, var) <= 0:
            raise ArithmeticError("Sharpe comparison requires positive mean and variance")
        moments[mode] = mix(1), mix(2), mean, var
    def compare(first, second):
        m, a, x, v = moments[first]
        n, b, y, w = moments[second]
        return m*m*b-n*n*a, x*x*w-y*y*v
    return {"maker_mixed": compare("maker", "mixed"), "maker_taker": compare("maker", "taker"),
            "taker_mixed": compare("taker", "mixed")}


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    pairs = [dict(name=n, reverse=d, index=j)
             for n, d, j in product(additional_markets(), (0, 1), (1, 2))]
    box = [dict(activity=x, wide=p, costly=u) for x, p, u in product((6, 8), (5, 7), (1, 3))]
    box.append(dict(activity=7, wide=6, costly=2))
    frontiers = [dict(name=name, numerator=d) for name in additional_markets()
                 for d in (0, 999767, 999768, 5758141, 5758142, 39797372, 39797373, 10**8)]
    misses = [dict(point, numerator=n, denominator=d) for point in box
              for n, d in ((0, 1), (1149, 16712), (1, 10), (83, 744), (1, 2), (1, 1))]
    checks = ((_verify, cases), (_interaction, pairs), (_preference, box), (_frontier, frontiers),
              (_omission, misses))
    return {k: entry(k, fn, points) for fn, points in checks for k in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    for market in extra.values():
        for u in (0, 1):
            law = replace(market.customer_demand, costly=u)
            trial = replace(market, customer_demand=law)
            keys = policy(law, trial, "mixed").keywords
            if (set(keys["opening"]) != {2*u} or not keys["receipts"]
                    or any(row[0] != 2*u for row in keys["receipts"])):
                raise ArithmeticError("unreachable split charge in the live plan")
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                invalid = (dict(secured=False), dict(pending=(1,)), dict(time=view.time+1),
                           dict(toll=1), dict(mark=0), dict(stock=(2, 1)), dict(debit8=(-1, 0)),
                           dict(books=(view.books[0],)), dict(stock=(True, 0)),
                           dict(debit8=(view.debit8[0], view.debit8[1]+1)))
                for damage in invalid:
                    bad = view._replace(**damage)
                    if policy(bad, env, mode):
                        raise ArithmeticError("accepted conflicting route evidence")
                    timing[mode].append((bad, env))
                if view.source == env.customer_demand.dates[0]:
                    for invalid_clip in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid_clip):
                            raise ArithmeticError("invalid local clip")
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    # Removing B changes the seller response. The one-share receipt on A is new.
    market = extra["Durable limits"]
    law = market.customer_demand
    for k, n, debit in ((0, 2, 130867), (2, 1, 65426)):
        view = fw.ParentWindow(2700, 2712, k, 8189, (law.touch(True, 8189),)*2,
                               (n, 0), (debit, 0), secured=True, omitted=2)
        timing["mixed"].append((view, market))
        tickets = policy(view, market, "mixed")
        if fw.ParentRound._orders(market, "mixed", True, view, tickets) != ((0, n), (-1, 0)):
            raise ArithmeticError("missing sale of an actual routed purchase")
        for flag in (0, 1, 3, False, 2.):
            if policy(view._replace(omitted=flag), market, "mixed"):
                raise ArithmeticError("unsupported omitted bid")
    market = extra["Costly split"]
    law = market.customer_demand
    a = np.float32(.9894366)
    for value, pair in ((a, ((1, 2), (1, 2))), (float(a), ((0, 1), (2, 2)))):
        plan = robust_policy(market, "mixed", market.kappa, 8, value)
        if plan.keywords["opening"][0] != pair:
            raise ArithmeticError("incorrect routing at the markout switch")
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    distribution = "Mass at k/(8C) is [zᵏ]F(z)ᴺ. Strict loss k<0, first CDF crossing, fractional ES atom."
    horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew negative only on Durable limits Θ(N⁻½), "
               "excess −Θ(N⁻¹), outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
    table = {}
    for mode in fw.MODE_NAMES:
        cap = "Zero since each ask has one lot." if mode == "taker" else "Positive Θ(1) locally."
        table[mode] = {
            "Edge rate": ("M/L=(xG−H)/L.", "Positive Θ((x−x*)G/L) above break.", "exact"),
            "Sources of edge": ("E[(Σ(i−2.5)y−tq,−2fq,(g+2.5)q,−aq,vξq,0,0,−cJ)]/L.",
                                "Spread −Θ(x/L), basis +Θ(gx/L), fees −Θ(fx/L), response −Θ(ax/L), "
                                "messages −Θ(c/L), other means zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(x/L) at small x.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)G/√(LV)) near break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Negative only on Durable limits, Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Negative Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.", "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1, R*>0.", "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Finite price and gain support.", "Endpoints ±Θ(N) with paid orders.", "exact"),
            "Decision-horizon convexity": ("β=B₁/(2D₂), Γ=B₂/(D₄+D₂²).",
                                            "Locally β positive Θ(x), Γ negative Θ(x(1−x)).", "exact"),
            "Relaxation-horizon convexity": ("Independent endpoint redraw.", "No positive decay horizon.", "exact"),
            "Inventory": ("Sum the two local holdings, weight by residence seconds/L.",
                          "RMS +Θ(√x), bound Θ(1), zero boundary relaxation.", "exact"),
            "Capital": ("C=40P, half per venue.", "Positive Θ(P) at fixed cash ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M on changing the cap per site.", cap, "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 at fixed orders on v=1,…,32.", "Zero throughout.", "exact"),
            "Toxicity sensitivity": ("E=−aE[q]/M on a=1,…,32.", "Negative Θ(ax/M).", "exact"),
            "Flow sensitivity": ("E=xG/M, x*=H/G.", "Positive Θ(x/(x−x*)) near break.", "exact"),
            "Fee sensitivity": ("E=−2f E[q]/M on 8f=0,…,128.", "Negative Θ(fx/M).", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), protect both closes.", "Zero inside steps, +Θ(M/Δ) at large Δ.", "exact"),
            "Latency class": ("Supremum of profitable enrollment intervals.", "Unbounded on active schedules, min.", "exact"),
            "Time per event": ("One pair decision or confirmed local sales.", "Positive Θ(1).", "exact"),
            "Memory": ("Two opening pairs and permitted close records.", "Positive Θ(1).", "exact"),
            "Offline cost": ("Enumerate each joint menu and price the residual.", "Positive Θ(1) on bounded grids.", "exact")}
    return table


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
