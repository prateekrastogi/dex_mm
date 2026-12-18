"""H15. Price simultaneous admissions to two spot books before selling against a shared limit."""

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
PERIOD = 3600
RISK = Fraction(1, 32)
ZERO = (0, 0)


def additional_markets():
    return {name: fw.sale_limit_preset(name, first_gap=g, second_gap=j, activity=x, contact=h,
                                      reach=r, late_a=u, extra=p, adverse=a, news=v, cost=c)
            for name, g, j, x, h, r, u, p, a, v, c in (
                ("Late B turnover", 6, 7, 3/4, 1/2, 49/64, 1/4, 1/4, 2, 2, 1/8),
                ("Early A sale", 10, 7, 15/16, 1/2, 225/256, 1/4, 3/4, 3, 4, 1/4),
                ("Expensive residue", 12, 10, 7/8, 3/4, 225/256, 1/2, 3/4, 2, 6, 1/8))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _difference(q, y):
    return q[0]-y[0], q[1]-y[1]


def _values(env, mode, estimates, clip, partition=False):
    """Align prices to the opening mark. Bill both trading fees on admission."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    c = num(env.new_cost)
    bill = a+2*num(env.maker_fee)+int(mode == "taker")
    inventory = tuple(product(range(clip+1), repeat=2))
    late, early, opening = {}, {}, {}

    def fallback(q):
        return -sum(h*n+c*bool(n) for h, n in zip(law.outside, q))

    for j in range(3):
        for q in inventory:
            for w in (0, 1):
                row = late[j, q, w] = {}
                for n in range(min(j, q[w])+1):
                    z = (0, n) if w else (n, 0)
                    row[z] = fallback(_difference(q, z))-c*bool(n)

    for b, q in product((1, 2), inventory):
        row = early[b, q] = {}
        for y in product(range(min(1, q[0])+1), range(min(1, q[1])+1)):
            j = b-sum(y)
            if j < 0:
                continue
            s = _difference(q, y)
            cost = sum(n*(h+c) for n, h in zip(y, law.early))+RISK*v*v*sum(n*n for n in s)
            # A binding split must be elected before the second turnover report.
            choices = ((i, j-i) for i in range(j+1)) if partition else ((j, j),)
            for da, db in choices:
                row[y, da, db] = (law.late_a*max(late[da, s, 0].values())
                                  +(1-law.late_a)*max(late[db, s, 1].values())-cost)

    levels = range(int(mode == "maker"), 1 if mode == "taker" else 3)
    menu = (ZERO,)+tuple(product(levels, range(1, clip+1)))
    for b in (1, 2):
        row = opening[b] = {}
        best = {q: max(early[b, q].values()) for q in inventory}
        for pair in product(menu, repeat=2):
            (i, n), (k, m) = pair
            pa = law.hit(i, r) if n else 0
            pb = law.hit(k, r) if m else 0
            gain = pa*n*(law.first_gap+i-bill)+pb*m*(law.second_gap+k-bill)
            left = (1-pb)*best[ZERO]+pb*best[0, m]
            right = (1-pb)*best[n, 0]+pb*best[n, m]
            row[pair] = gain-c*(bool(n)+bool(m))+(1-pa)*left+pa*right
    return opening, early, late


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip, partition=False):
    fw.SaleLimitRound().states(env)
    tables = _values(env, mode, estimates, clip, partition)

    def choose(rows):
        return MappingProxyType({k: max(v, key=v.get) for k, v in rows.items()})

    opening, early, late = map(choose, tables)
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          partition=partition, opening=opening, early=early, late=late)


def policy(state, env, mode, *, clip=2, estimates=None):
    law = env.customer_demand
    if (not isinstance(law, fw.SaleLimitSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _sent(pair, mask):
    """Remove whole positive instructions only. Bits 1 and 2 identify A and B."""
    if (mask & 1 and not pair[0]) or (mask & 2 and not pair[1]):
        return None
    return 0 if mask & 1 else pair[0], 0 if mask & 2 else pair[1]


def _dispatch(state, env, mode, *, expected, estimates, clip, partition, opening, early, late):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip, partition)
    if (type(state) is not fw.SaleWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending
            or type(state.source) is not int or not 0 <= state.source < 2**53-PERIOD
            or state.source % PERIOD not in law.dates or type(state.time) not in (int, float)
            or state.time != state.source+12 or type(state.budget) is not int or state.budget not in (1, 2)
            or type(state.remaining) is not int or type(state.books) is not tuple or len(state.books) != 2
            or any(type(book) is not fw.Touch for book in state.books)):
        return ()
    stage = law.dates.index(state.source % PERIOD)
    b, q, y, z = state.budget, state.purchases, state.first, state.second
    for pair in (q, y, z, state.turnover, state.marks, state.stock):
        if type(pair) is not tuple or len(pair) != 2 or any(type(n) is not int or n.bit_length() > 53 for n in pair):
            return ()
    left = _difference(q, y)
    if (_difference(left, z) != state.stock or state.remaining != b-sum(y)-sum(z)
            or b not in law.budgets()):
        return ()
    a = env.informed_move
    for i, mark in enumerate(state.marks):
        move = mark-law.par
        if (stage < 2 and move != -stage*a or stage >= 2 and abs(move+a) != env.news_move
                or state.books[i] != law.touch(stage, i, mark)):
            return ()
    # A verified local omission stops both programs. Only the independently
    # authorized outside buyers may receive orders after reconciliation.
    stop, mask = 3, 0
    if type(state.omitted) is not tuple:
        return ()
    if state.omitted:
        if (stage != 3 or len(state.omitted) != 2
                or any(type(n) is not int for n in state.omitted)):
            return ()
        stop, mask = state.omitted
        if stop not in (0, 1, 2) or mask not in (1, 2, 3):
            return ()
    bids = opening[b]
    if stop == 0:
        sent = _sent(tuple(n for _, n in bids), mask)
        if sent is None:
            return ()
        bids = tuple((i, n) for (i, _), n in zip(bids, sent))
    if (stage < 2 and state.turnover != (2*stage, 2*stage)
            or stage >= 2 and state.turnover not in law.turnovers()
            or stage == 0 and q != ZERO
            or stage and any(n not in law.fills(order) for n, order in zip(q, bids))):
        return ()
    first, da, db = early[b, q]
    if stop == 1:
        first = _sent(first, mask)
    if y != (first if stage >= 2 and stop >= 1 else ZERO):
        return ()
    second = ZERO
    if stage >= 2 and stop >= 2:
        w = law.volumes.index(state.turnover)
        second = late[(da, db)[w], left, w]
        if stop == 2:
            second = _sent(second, mask)
    if z != (second if stage == 3 else ZERO):
        return ()
    sizes = (tuple(n for _, n in bids) if stage == 0 else
             first if stage == 1 else second if stage == 2 else state.stock)
    if stage in (1, 2) and (sum(sizes) > state.remaining or any(
            n > cap for n, cap in zip(sizes, law.capacity(state.turnover)))):
        return ()
    orders = []
    for i, n in enumerate(sizes):
        if not n:
            orders.append(None)
            continue
        if stage:
            price = state.books[i].bid+int(mode != "taker")-env.maker_fee
        else:
            price = state.books[i].ask-bids[i][0]+env.maker_fee
        orders.append(fw.QuoteIntent(-1 if stage else 1, price, n, good_through=state.source+55))
    return tuple(orders)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.SaleLimitRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.SaleLimitRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _score(rows, v):
    return sum(r.weight*(sum(r.cash)-RISK*v*v*sum(j*j for j in _difference(r.purchases, r.first))) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.SaleLimitSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use complete settlement cycles")
    rows = _rows(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.SaleLimitSession)
    if active:
        model = fw.SaleLimitRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No disposal program. Unenrolled account holds only cash."),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = fw.SaleLimitSession.capital
    trial = dict(initial=0, starting_state="both spots at par, separate cash balances, zero stock" if active else "cash only",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=615103)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _kernel(env, mode, algorithm):
    model = fw.SaleLimitRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _intervene(env, mode, plan, *, activity=None, da=0, dv=0, df=0):
    law = env.customer_demand
    if activity is not None:
        law = replace(law, activity=activity)
    physical = fw.sale_limit_preset(env.name, adverse=env.informed_move+da, news=env.news_move+dv,
                                    fee=float(num(env.maker_fee)+df), cost=env.new_cost, **vars(law))
    fixed = fw.bind_policy(_dispatch, **dict(plan.keywords, expected=(physical, mode)))
    return sum(r.weight*sum(r.cash) for r in _rows(physical, mode, fixed))


def _flow(env, mode, plan):
    y0, ym, y1 = (_intervene(env, mode, plan, activity=x) for x in (0, Fraction(1, 2), 1))
    quadratic = 2*(y1+y0-2*ym)
    return y0, y1-y0-quadratic, quadratic


def _loadings(rows):
    q = sum(r.weight*sum(r.purchases) for r in rows)
    return q, 2*q


def _funded_news(env, mode, rows):
    """Largest integer innovation permitting 720 funded visits on every supported history."""
    bound = 32
    for i in (0, 1):
        pairs = [(r, *fw.SaleLimitRound.receipts(env, mode, r, i)) for r in rows]
        peak = max(h for _, h, _ in pairs)
        room = (env.customer_demand.capital//2-peak)/719
        for r, _, cash in pairs:
            if cash < -room:
                raise ArithmeticError("opening capital does not cover the stated term")
            left = r.purchases[i]-r.first[i]
            if left and r.moves[i]+env.informed_move < 0:
                bound = min(bound, env.news_move+(room+cash)//left)
    return bound


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.SaleLimitSession):
        cells = {"Time per event": "1 eligibility check, 0 orders",
                 "Memory": "0 program tables or live orders", "Offline cost": "0 program solves"}
        cells.update({k: "No sale program, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    cells = {"Time per event": "≤4 support checks, ≤3 plan lookups, ≤2 tickets",
             "Memory": "2 opening pairs, ≤18 first choices, ≤54 second choices, ≤2 pending",
             "Offline cost": "≤98 bid pairs, ≤72 first allocations, ≤162 second allocations"}
    plan = algorithm(law, env, mode)
    small = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    one = _summary(_rows(env, mode, small))[0]
    rows = _rows(env, mode, plan)
    m = _summary(rows)[0]
    if float(m/PERIOD) != profile["edge"]:
        raise ArithmeticError("program edge mismatch")
    q, w = _loadings(rows)
    f, a, x = num(env.maker_fee), env.informed_move, law.activity
    fmt = lambda z: fw.number(float(z))
    elastic = lambda z: fmt(z/m) if m else "undefined"

    def wins(slope, now, low, high, scale=1):
        grid = [k for k in range(low, high+1) if m-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    b0, b1, b2 = _flow(env, mode, plan)
    if b0+x*(b1+x*b2) != m:
        raise ArithmeticError("incorrect flow polynomial")
    if b0 == b1 == b2 == 0:
        activity = "no positive region"
    elif b0 <= 0 < b0+b1+b2 and b1 > 0:
        root = -2*float(b0)/(float(b1)+math.sqrt(float(b1*b1-4*b2*b0)))
        activity = "positive above "+fmt(root)+" through 1"
    else:
        raise ValueError("flow outside the verified single crossing domain")
    cap = _funded_news(env, mode, rows)
    cells.update({
        "Capacity": "one lot "+fmt(one/PERIOD)+"/s, E="+elastic(2*(m-one))
                    +", best limit "+("1" if one > m else "2" if m > one else "1 and 2"),
        "Volatility sensitivity": "E="+elastic(0)+", positive ticks "+(f"1–32, funded month 1–{cap}" if m > 0 else "none"),
        "Toxicity sensitivity": "E="+elastic(-a*q)+", positive ticks "+wins(q, a, 1, 32),
        "Flow sensitivity": "E="+elastic(x*(b1+2*b2*x))+", "+activity,
        "Fee sensitivity": "E="+elastic(-f*w)+", positive eighths "+wins(w, f, 0, 128, 8),
        "Interval sensitivity": ("E=0 below one hour, drops at multiples, no break"
                                 if m > 0 else "idle, undefined E"),
        "Latency class": "min, unbounded spacing with reserved service" if m > 0 else "none"})
    return cells


def _residuals(env, mode, plan):
    """Reprice each deviation from cash saved against immediate assignment to fallback."""
    law = env.customer_demand
    r, v, a = _forecast(env, plan.keywords["estimates"])
    c, f = num(env.new_cost), num(env.maker_fee)
    clip = plan.keywords["clip"]
    bids, early, late = _values(env, mode, plan.keywords["estimates"], clip)
    if plan.keywords["partition"]:
        raise ValueError("test the full option set")
    for (j, q, w), table in late.items():
        floor = -sum(law.outside[i]*q[i]+c*bool(q[i]) for i in (0, 1))
        n = min(q[w], j)
        if set(table) != {(0, i) if w else (i, 0) for i in range(n+1)}:
            raise ArithmeticError("missing second sale")
        for z, value in table.items():
            save = law.outside[w]*z[w]-c*(0 < z[w] < q[w])
            yield abs(value-floor-save)
        yield max(table.values())-table[plan.keywords["late"][j, q, w]]
    for (b, q), table in early.items():
        for y in product((0, 1), repeat=2):
            s, j = _difference(q, y), b-sum(y)
            if min(*s, j) < 0:
                continue
            score = -RISK*sum((n*v)**2 for n in s)-c*sum(y)
            for i, chance in enumerate((law.late_a, 1-law.late_a)):
                n = min(j, s[i])
                score -= y[i]*law.early[i]+s[i]*law.outside[i]+c*bool(s[i])
                score += chance*(n*law.outside[i]-c*(0 < n < s[i]))
            yield abs(table[y, j, j]-score)
        yield max(table.values())-table[plan.keywords["early"][b, q]]
    for b, table in bids.items():
        if len(table) != (1+clip*{"maker": 2, "taker": 1, "mixed": 3}[mode])**2:
            raise ArithmeticError("missing bid pair")
        for pair, value in table.items():
            val = -c*sum(bool(n) for _, n in pair)
            for hit in product((0, 1), repeat=2):
                prob, gain = 1, 0
                q = tuple(n*h for (_, n), h in zip(pair, hit))
                for i, ((d, n), g) in enumerate(zip(pair, (law.first_gap, law.second_gap))):
                    p = law.activity*(1, law.contact, law.contact*r)[d] if n else 0
                    prob *= p if hit[i] else 1-p
                    gain += q[i]*(g+d-2*f-int(mode == "taker")-a)
                val += prob*(gain+max(early[b, q].values()))
            yield abs(value-val)
        yield max(table.values())-table[plan.keywords["opening"][b]]


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    first = algorithm(law, env, mode)
    for clip in (1, 2):
        plan = first if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "sale and bid alternatives "+str(clip), max(_residuals(env, mode, plan)), 0
        rows = _rows(env, mode, plan)
        for row in rows:
            value = 0
            for i, (level, n) in enumerate(row.opening):
                g = (law.first_gap, law.second_gap)[i]
                y, z, o = row.first[i], row.second[i], row.outside[i]
                q, f = row.purchases[i], num(env.maker_fee)
                fees = num(env.new_cost)*sum(map(bool, (n, y, z, o)))
                debit = (law.par-g-level+f)*q+fees
                if (debit > law.capital//2 or q != y+z+o or y > 1
                        or z > row.turnover[i]//2 or sum(row.first+row.second) > row.budget):
                    raise ArithmeticError("unfunded or unconfirmed sale")
                par = law.par-int(mode == "taker")-f
                value += y*(par-env.informed_move-law.early[i])
                value += (z+o)*(par+row.moves[i])-o*law.outside[i]-debit
            if (value != sum(row.cash) or value != sum(
                    fw.SaleLimitRound.receipts(env, mode, row, i)[1] for i in (0, 1))):
                raise ArithmeticError("cash mismatch across spot wallets")
        if tuple(estimates) == truth(env):
            start = _values(env, mode, estimates, clip)[0]
            value = (1-law.extra)*max(start[1].values())+law.extra*max(start[2].values())
            yield "cash score "+str(clip), abs(value-_score(rows, env.news_move)), 0
    _, k = _kernel(env, mode, first)
    target = _summary(rows)
    rates = k.cumulants()
    yield "cash cumulants", max(abs(float(x/PERIOD)-y) for x, y in zip(target, rates)), 0
    if target[1]:
        size = max(float(abs(sum(r.cash))) for r in rows)
        ref = fw.check_cauchy_derivatives(k, (.16/size, .24/size))
        yield "relative two radii", float(np.max(np.abs(ref-rates)/np.abs(rates))), 1.e-6
    yield "boundary redraw", abs(k.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    plan = policy(law, env, mode)
    full, k = _kernel(env, mode, plan)
    rows = _rows(env, mode, plan)
    m = _summary(rows)[0]
    tests = {}
    finite = fw.finite_moments(full, 6*PERIOD)["cumulants"]
    for j, (c, rate, moment) in enumerate(zip(_summary(rows), k.cumulants(), finite), 1):
        tests[f"rate{j}"] = c/PERIOD, rate
        tests[f"finite{j}"] = 6*c, moment
    for clip in (1, 2):
        candidate = policy(law, env, mode, clip=clip)
        start = _values(env, mode, truth(env), clip)[0]
        value = (1-law.extra)*max(start[1].values())+law.extra*max(start[2].values())
        tests[f"score{clip}"] = value, _score(_rows(env, mode, candidate), env.news_move)
    q, w = _loadings(rows)
    t = int(mode == "taker")
    expected, held = [0]*8, [0, 0]
    for row in rows:
        for i, (d, n) in enumerate(row.opening):
            x, y, z, o = row.purchases[i], row.first[i], row.second[i], row.outside[i]
            p = row.weight
            g = (law.first_gap, law.second_gap)[i]
            parts = ((d-Fraction(3, 2)-t)*x, -x, (g+Fraction(3, 2))*x-(3+i)*y-(6+2*i)*o,
                     -env.informed_move*x, 0, 0, 0, -num(env.new_cost)*sum(map(bool, (n, y, z, o))))
            for j, term in enumerate(parts):
                expected[j] += p*term
            held[i] += p*(x*x*(1014-30*t-84-30*bool(d))+900*((x-y)**2+o*o))
    for j, label in enumerate(fw.SaleLimitRound.channels):
        tests[label] = expected[j], sum(r.weight*r.cash[j] for r in rows)
    cal = fw.SaleLimitRound().timing(env, mode, plan)["calendar_inventory"]
    for j, amount in enumerate(held):
        tests[f"residence{j}"] = amount/PERIOD, sum(p*pos[j]**2 for pos, p in cal.items())
    fit = fw.joint_convexity(k, PERIOD, "stationary")
    beta = sum(r.weight*(r.purchases[0]-r.first[0]) for r in rows)/2
    tests["slope"] = beta, fit["beta"] if beta else sum(
        r.weight*(sum(r.cash)-m)*(r.moves[0]+env.informed_move) for r in rows)
    tests["curvature"] = 0, sum(r.weight*(sum(r.cash)-m)*(r.moves[0]+env.informed_move)**2 for r in rows)
    tests["redraw"] = 0, k.relaxation()
    tests["toxicity"] = m-q, _intervene(env, mode, plan, da=1)
    tests["volatility"] = m, _intervene(env, mode, plan, dv=1)
    cap = _funded_news(env, mode, rows)
    for scale in {cap, min(32, cap+1)}:
        trial = replace(env, news_move=scale)
        fixed = fw.bind_policy(_dispatch, **dict(plan.keywords, expected=(trial, mode)))
        history = _rows(trial, mode, fixed)
        need = 0
        for i in (0, 1):
            prefix, gains = zip(*(fw.SaleLimitRound.receipts(trial, mode, r, i) for r in history))
            need = max(need, max(prefix)-719*min(0, *gains))
        if (need <= law.capital//2) != (scale <= cap):
            raise ArithmeticError("incorrect volatility limit")
    tests["fee_axis"] = m-w/8, _intervene(env, mode, plan, df=Fraction(1, 8))
    b0, b1, b2 = _flow(env, mode, plan)
    for i, x in enumerate((Fraction(1, 8), Fraction(1, 4), law.activity, Fraction(7, 8))):
        tests[f"flow{i}"] = b0+x*(b1+x*b2), _intervene(env, mode, plan, activity=x)
    return tests


def _gap(name, mode, **inputs):
    base = additional_markets()[name]
    law = replace(base.customer_demand, **inputs)
    env = replace(base, customer_demand=law)
    values = []
    for role, fixed in ((mode, False), ("mixed", True)):
        plan = _solve(env, role, truth(env), 2, fixed)
        values.append(_score(_rows(env, role, plan), env.news_move))
    return values[0]-values[1]


@lru_cache(maxsize=12)
def _preference(j):
    p = Fraction(j, 16)
    u = Fraction(63, 256)+p/256
    return {
        "rival": ((1-p)*Fraction(245581875, 1073741824)+p*Fraction(30834895, 67108864),
                  _gap("Expensive residue", "mixed", extra=p)),
        "allowance": ((91307-244329*p)/2097152, _gap("Late B turnover", "maker", extra=p)),
        "eligibility": (Fraction(727995, 131072)*(u-Fraction(11527021, 46591680)),
                        _gap("Late B turnover", "maker", late_a=u))}


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    tests = ((_verify, cases), (_preference, [dict(j=j) for j in (0, 4, 6, 8, 10, 12, 16)]))
    return {key: entry(key, fn, points) for fn, points in tests for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    base = extra["Expensive residue"]
    law = base.customer_demand
    # Each statement releases a real order at the interior probabilities.
    # Move just one physical probability to an endpoint that excludes it.
    for stage, q, y, volume, change in (
            (0, ZERO, ZERO, ZERO, dict(extra=0)),
            (1, (0, 1), ZERO, (2, 2), dict(activity=1)),
            (2, (2, 1), (1, 0), (1, 4), dict(late_a=1))):
        src = law.dates[stage]
        mark = law.par-(base.informed_move if stage else 0)+(base.news_move if stage == 2 else 0)
        books = tuple(law.touch(stage, i, mark) for i in (0, 1))
        report = fw.SaleWindow(src, src+12, 2, 2-sum(y), (mark, mark), books, volume,
                               q, y, ZERO, _difference(q, y), secured=True)
        boundary = replace(base, customer_demand=replace(law, **change))
        if not any(policy(report, base, "mixed")) or policy(report, boundary, "mixed"):
            raise ArithmeticError("incorrect support for a sale program report")
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                qty = view.stock
                faults = (view._replace(secured=False), view._replace(pending=(1,)),
                          view._replace(time=view.time+1), view._replace(stock=(qty[0]+1, qty[1])),
                          view._replace(remaining=view.remaining+1), view._replace(first=(2, 2)),
                          view._replace(purchases=(True, 0)), view._replace(books=None),
                          view._replace(turnover=(4, 4)), view._replace(marks=(0, 0)))
                for bad in faults:
                    if policy(bad, env, mode):
                        raise ArithmeticError("unreconciled two-book instruction")
                if view.source == env.customer_demand.dates[0]:
                    timing[mode].extend((bad, env) for bad in faults)
                    for invalid in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid):
                            raise ArithmeticError("invalid bid limit")
                else:
                    timing[mode].append((faults[3], env))
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    # A small precision change can move a sale across the news date.
    books = tuple(law.touch(1, i, 8190) for i in (0, 1))
    sale = fw.SaleWindow(960, 972, 2, 2, (8190, 8190), books, (2, 2),
                         (2, 1), ZERO, ZERO, (2, 1), secured=True)
    short = np.float16(9.8)
    for v, wanted in ((short, (1, 1)), (float(short), (1, 0)), (short, (1, 1))):
        plan = policy(law, base, "mixed", estimates=(base.kappa, v, 2))
        orders = plan(sale, base, "mixed")
        if fw.SaleLimitRound._orders(base, "mixed", 1, sale, orders) != wanted:
            raise ArithmeticError("incorrect sale at the inventory risk switch")
    if plan(sale._replace(omitted=(1, 2)), base, "mixed"):
        raise ArithmeticError("premature interruption receipt")
    marks = (8196, 8184)
    books = tuple(law.touch(3, i, mark) for i, mark in enumerate(marks))
    for mask, sent in ((1, (0, 1)), (2, (1, 0)), (3, ZERO)):
        left = _difference((2, 1), sent)
        report = fw.SaleWindow(2760, 2772, 2, 2-sum(sent), marks, books, (1, 4),
                               (2, 1), sent, ZERO, left, secured=True, omitted=(1, mask))
        orders = plan(report, base, "mixed")
        if fw.SaleLimitRound._orders(base, "mixed", 3, report, orders) != left:
            raise ArithmeticError("incorrect residual after interrupted first sale")
        if plan(report._replace(omitted=()), base, "mixed"):
            raise ArithmeticError("unreported partial sale")
    env = extra["Early A sale"]
    law = env.customer_demand
    marks = (8193, 8185)
    books = tuple(law.touch(3, i, mark) for i, mark in enumerate(marks))
    report = fw.SaleWindow(2760, 2772, 1, 1, marks, books, (1, 4), (2, 1),
                           ZERO, ZERO, (2, 1), secured=True, omitted=(2, 2))
    orders = policy(report, env, "mixed")
    if fw.SaleLimitRound._orders(env, "mixed", 3, report, orders) != report.stock:
        raise ArithmeticError("missing outside sale after withheld B order")
    timing["mixed"].append((report, env))
    for omission in ((), (2, 1), (2, 3), (1, 2), (0, 2), (2, True), (False, 1), (2, 2.)):
        bad = report._replace(omitted=omission)
        if policy(bad, env, "mixed"):
            raise ArithmeticError("unauthorized fallback after an inconsistent receipt")
        timing["mixed"].append((bad, env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    table = {}
    for mode in fw.MODE_NAMES:
        skew = {"maker": "Positive", "taker": "Negative except positive on Expensive residue",
                "mixed": "Positive except negative on Late B turnover"}[mode]
        kurt = ("Negative except positive on Late B turnover" if mode == "mixed" else
                "Positive except negative on Expensive residue")
        spread = "positive" if mode == "maker" else "negative"
        cap = "Zero on Early A sale, otherwise positive" if mode == "taker" else "Positive"
        beta = "Zero except positive on Expensive residue" if mode == "taker" else "Positive"
        variance = ("Positive Θ(1) on Expensive residue, +Θ(x) elsewhere as x falls to zero."
                    if mode == "taker" else "Positive Θ(x/L) for rare contact at fixed bids.")
        distribution = "Sum [zᵏ]F(z)ᴺ for k<0, take lower quantiles in 1/(8C) and split ES mass."
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew "+skew.lower()+" Θ(N⁻½), excess "
                   +kurt.lower()+" Θ(N⁻¹), outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), "
                   "−log loss +Θ(NLι).")
        table[mode] = {
            "Edge rate": ("M/L=(B₀+xB₁+x²B₂)/L.", "Positive Θ((x−x*)M′(x*)/L) above break.", "exact"),
            "Sources of edge": ("E[(U,−2fQ,H,−aQ,vξ·s,0,0,−cJ)]/L.",
                                "Spread "+spread+" Θ(x/L), fees −Θ(fx/L), basis +Θ(x/L), "
                                "adverse −Θ(ax/L), messages −Θ(c/L), others zero.", "exact"),
            "Variance rate": ("V/L.", variance, "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)M′(x*)/√(LV)) just above break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", kurt+", Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1 at positive R*.",
                                  "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Bounded news, charges and receipts.", "Extrema ±Θ(N) over N visits.", "exact"),
            "Decision-horizon convexity": ("Stationary A slope E[s_A]/2, Γ=0.",
                                            beta+" slope, Θ(1) locally when active, zero curvature.", "exact"),
            "Relaxation-horizon convexity": ("Redraw both endpoint shocks every hour.",
                                              "No positive relaxation horizon.", "exact"),
            "Inventory": ("Integrate (q,s,o) and any earlier IOC fills on the clock.",
                          "Each traded RMS +Θ(√x), bound Θ(1), unused legs and relaxation zero.", "exact"),
            "Capital": ("C=16P, half for each book.", "Positive Θ(P) at fixed cover.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M at per-book cap two.", cap+" Θ(1) locally.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0. Require each peak plus 719 losses ≤C/2.",
                                       "Flat mean, exposed loss +Θ(v) at fixed lots.", "exact"),
            "Toxicity sensitivity": ("E=−a E[Q]/M over ticks 1–32.", "Negative Θ(a E[Q]/M).", "exact"),
            "Flow sensitivity": ("E=x(B₁+2xB₂)/M, break at first positive root.",
                                 "Positive Θ(x/(x−x*)) just above break.", "exact"),
            "Fee sensitivity": ("E=−2f E[Q]/M, 8f=0,…,128.",
                                "Negative Θ(f E[Q]/M) locally.", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)) with later reservations.",
                                     "E zero between jumps, +Θ(M/Δ) at long spacing.", "exact"),
            "Latency class": ("Largest profitable spacing with same service.",
                              "Unbounded when M>0, min.", "exact"),
            "Time per event": ("Check authority, fills and turnover against physical terms, read the plan.",
                               "Positive Θ(1).", "exact"),
            "Memory": ("Two opening pairs, 2(K+1)² first and 6(K+1)² later choices.",
                       "Positive Θ(1) on the admitted grid.", "exact"),
            "Offline cost": ("Maximize late, early and simultaneous intake values in reverse order.",
                             "Positive Θ(1) for K≤2 and two books.", "exact")}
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
