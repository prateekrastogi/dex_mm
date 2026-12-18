"""H16. Quote the opening through the option to reverse two nonconvertible spots."""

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
RISK = Fraction(1, 16)
ZERO = (0, 0)


def additional_markets():
    return {name: fw.residual_preset(name, distance=d, buy=g, sell=b, early=e, late=l,
                                     activity=x, contact=h, reach=r, passive=u, immediate=t,
                                     persistence=rho, adverse=a, news=v)
            for name, d, g, b, e, l, x, h, r, u, t, rho, a, v in (
                ("Costly deadline", 10, 2, 4, 1, 3, 15/16, 3/4, 225/256, 1/2, 1/2, 1/4, 2, 5),
                ("Responsive pair", 8, 2, 2, 1, 1, 7/8, 3/4, 49/64, 7/8, 7/8, 1/2, 1, 6),
                ("Fleeting exits", 13, 2, 2, 1, 5, 15/16, 3/8, 49/64, 1/8, 15/16, 0, 2, 3))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _values(env, mode, estimates, clip):
    """Price the remaining common risk and both restorations before accepting either side."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    u, t = law.exit_chance(mode), int(mode == "taker")
    levels = range(int(mode == "maker"), 1 if t else 3)
    last, exercise, held, complete, start = {}, {}, {}, {}, {}
    positions = tuple(product(range(clip+1), repeat=2))
    for w in law.levels:
        for n, k in positions:
            drift = law.distance*(law.signed-1)*w
            last[w, n, k] = ((drift-law.late-t-f)*(n+k)-c*(bool(n)+bool(k))
                              -RISK*v*v*(n-k)**2)
        for n, k in positions:
            if k > n or not n:
                continue
            row = exercise[w, n, k] = {}
            for y, j in product(range(n+1), range(k+1)):
                left = (1-u)*last[w, n, k]+u*last[w, n, k-j]
                right = (1-u)*last[w, n-y, k]+u*last[w, n-y, k-j]
                row[y, j] = ((1-u)*left+u*right-u*(y+j)*(law.early+t+f)
                             -c*(bool(y)+bool(j)))

    def offer(limit, cost, wait, continuation):
        values = {ZERO: wait}
        for i, n in product(levels, range(1, limit+1)):
            surplus = continuation[n]-wait+n*(i-cost-f)
            values[i, n] = wait-c+law.hit(i, r)*surplus
        return values

    for date in (1, 0):
        for z in law.levels:
            states = tuple(zip(law.levels, law.transition(z)))
            wait = 0 if date else sum(p*max(start[1, w].values()) for w, p in states)
            for n in range(1, clip+1):
                for k in range(n+1):
                    if date:
                        value = last[z, n, k]
                    else:
                        value = sum(p*(law.distance*(w-z)*(n+k)+max(exercise[w, n, k].values()))
                                    for w, p in states)
                    held[date, z, n, k] = value
                tail = [held[date, z, n, k] for k in range(n+1)]
                complete[date, z, n] = offer(n, law.sell, tail[0], tail)
            ends = {n: max(complete[date, z, n].values()) for n in range(1, clip+1)}
            start[date, z] = offer(clip, law.buy+a, wait, ends)
    return start, complete, exercise, held, last


def _bind(env, mode, **plan):
    """Attach the physical receipt sets to a new or frozen plan before dispatch."""
    law = env.customer_demand
    tickets = (ZERO, *product(range(3), (1, 2)))
    entries = MappingProxyType({ticket: tuple(law.fills(ticket)) for ticket in tickets})
    u = law.exit_chance(mode)
    reversals = tuple(tuple(law.whole_fills(n, u)) for n in range(3))
    plan.update(expected=(env, mode), receipts=(entries, reversals))
    return fw.bind_policy(_dispatch, **plan)


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    fw.ResidualRound().states(env)
    tables = _values(env, mode, estimates, clip)
    opening, sale, early = (MappingProxyType({k: max(row, key=row.get) for k, row in table.items()})
                            for table in tables[:3])
    return _bind(env, mode, estimates=estimates, clip=clip, opening=opening, sale=sale, early=early)


def policy(state, env, mode, *, clip=2, estimates=None):
    law = env.customer_demand
    if (not isinstance(law, fw.ResidualSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, opening, sale, early, receipts):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip)
    if (type(state) is not fw.ResidualWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending
            or type(state.source) is not int or not 0 <= state.source < 2**53-PERIOD
            or state.source % PERIOD not in law.dates or type(state.time) not in (int, float)
            or state.time != state.source+12 or type(state.books) is not tuple or len(state.books) != 2
            or any(type(book) is not fw.Touch for book in state.books)):
        return ()
    stage = law.dates.index(state.source % PERIOD)
    n, m, k = state.first, state.later, state.sale
    if (type(state.levels) is not tuple or len(state.levels) != 1+stage//2
            or any(type(z) is not int or z not in law.levels for z in state.levels)
            or any(type(x) is not int or not 0 <= x <= clip for x in (n, m, k))):
        return ()
    for pair in (state.marks, state.stock, state.reversed):
        if type(pair) is not tuple or len(pair) != 2 or any(type(x) is not int or x.bit_length() > 53 for x in pair):
            return ()
    z, w = state.levels[0], state.levels[min(1, stage//2)]
    if (n and m or stage == 0 and n or stage == 1 and not n or stage < 3 and m
            or stage == 3 and not m or k > n+m or k and stage < (2 if n else 4)):
        return ()
    q = n+m
    y, j = state.reversed
    if state.stock != (2+q-y, 2-k+j):
        return ()
    shift = state.marks[0]-law.par-law.distance*state.levels[-1]
    if (state.marks != law.marks(state.levels[-1], shift)
            or abs(shift+env.informed_move*bool(q)) != (env.news_move if stage == 4 else 0)
            or state.books != law.touches(stage, state.marks, n)):
        return ()

    confirmed, reductions = receipts
    if (stage and n not in confirmed[opening[0, z]]
            or stage >= 3 and not n and m not in confirmed[opening[1, w]]):
        return ()
    stop, mask = 0, 0
    if type(state.omitted) is not tuple:
        return ()
    if state.omitted:
        if (stage != 4 or not q or len(state.omitted) != 2
                or any(type(x) is not int for x in state.omitted)):
            return ()
        stop, mask = state.omitted
        if stop not in (1, 2, 3) or mask not in (1, 2, 3) or stop == 2 and not n:
            return ()
    if q and stage >= (2 if n else 4):
        ticket = sale[int(not n), z if n else w, q]
        if stop in (1, 3):
            # No discretionary trades followed the verified unsent B sale.
            if stop != (1 if n else 3) or mask != 2 or not ticket[1] or k or state.reversed != ZERO:
                return ()
        elif k not in confirmed[ticket]:
            return ()
    if stage == 4 and n and stop != 1:
        for i, (done, size) in enumerate(zip(state.reversed, early[w, n, k])):
            if mask & (1 << i):
                if not size or done:
                    return ()
            elif done not in reductions[size]:
                return ()
    elif state.reversed != ZERO:
        return ()

    closing = stage == 4 or stage == 2 and n > 0
    if closing:
        sizes = (q-y, k-j) if stage == 4 else early[w, n, k]
        level = int(mode != "taker")
    elif stage % 2:
        level, size = sale[stage//2, state.levels[-1], q]
        sizes = 0, size
    else:
        level, size = opening[stage//2, state.levels[-1]]
        sizes = size, 0
    orders = []
    for i, size in enumerate(sizes):
        if not size:
            orders.append(None)
            continue
        side = (1-2*i)*(-1 if closing else 1)
        book = state.books[i]
        price = (book.ask if side == 1 else book.bid)+side*(env.maker_fee-level)
        orders.append(fw.QuoteIntent(side, price, size, good_through=state.source+55))
    return tuple(orders)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ResidualRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.ResidualRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _score(rows, v):
    return sum(r.weight*(sum(r.cash)-RISK*v*v*(r.final[0]-r.final[1])**2) for r in rows)


def _objective(env, start):
    law = env.customer_demand
    return sum(p*max(start[0, z].values()) for z, p in zip(law.levels, law.initial))


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ResidualSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use complete settlement cycles")
    rows = _rows(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.ResidualSession)
    if active:
        model = fw.ResidualRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No pair service. Unenrolled account holds only cash."),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = fw.ResidualSession.capital
    trial = dict(initial=0, starting_state="both marks at par, two shares each and committed cash before first opening" if active else "cash only",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=616103)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _kernel(env, mode, algorithm):
    model = fw.ResidualRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _intervene(env, mode, plan, *, activity=None, da=0, dv=0, df=0):
    law = env.customer_demand
    if activity is not None:
        law = replace(law, activity=activity)
    trial = fw.residual_preset(env.name, adverse=env.informed_move+da, news=env.news_move+dv,
                               fee=float(num(env.maker_fee)+df), cost=env.new_cost, **vars(law))
    fixed = _bind(trial, mode, **plan.keywords)
    return sum(r.weight*sum(r.cash) for r in _rows(trial, mode, fixed))


def _flow(law, rows):
    """Replace each attempted entry hit or miss factor, leaving the continuation plan fixed."""
    coef = [0]*4
    x = law.activity
    if not 0 < x < 1:
        raise ValueError("require interior reference contact")
    for row in rows:
        q, k = row.opened
        poly = [row.weight*sum(row.cash)]
        for (i, n), fill in ((row.first, q and not row.later[1]), (row.later, q), (row.sale, k)):
            if not n:
                continue
            hit = law.hit(i, law.reach)
            if fill:
                poly = [0]+[v/x for v in poly]
            else:
                poly = [(p-hit*b/x)/(1-hit) for p, b in zip(poly+[0], [0]+poly)]
        for i, amount in enumerate(poly):
            coef[i] += amount
    return tuple(coef)


def _loadings(rows):
    return (sum(r.weight*r.opened[0] for r in rows),
            sum(2*r.weight*sum(r.opened) for r in rows))


def _breakpoint(coef):
    b0, b1, b2, b3 = coef
    if not (b0 < 0 < sum(coef) and min(b1, b1+b2, b1+2*b2+3*b3) > 0):
        raise ValueError("outside the verified increasing activity range")
    lo, hi = Fraction(0), Fraction(1)
    for _ in range(64):
        x = (lo+hi)/2
        if b0+x*(b1+x*(b2+x*b3)) > 0:
            hi = x
        else:
            lo = x
    return (lo+hi)/2


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.ResidualSession):
        cells = {"Time per event": "1 eligibility check, 0 orders",
                 "Memory": "0 pair tables or live orders", "Offline cost": "0 pair solves"}
        cells.update({k: "No pair service, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    cells = {"Time per event": "≤4 plan and 5 receipt lookups, ≤2 tickets",
             "Memory": "6 opening, 12 completion, 15 exercise, 10 receipt sets, ≤2 pending",
             "Offline cost": "10 receipt sets, ≤42 opening, 66 completion and 72 exercise alternatives"}
    plan = algorithm(law, env, mode)
    small = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    one = _summary(_rows(env, mode, small))[0]
    rows = _rows(env, mode, plan)
    m = sum(r.weight*sum(r.cash) for r in rows)
    if float(m/PERIOD) != profile["edge"]:
        raise ArithmeticError("pair edge mismatch")
    q, w = _loadings(rows)
    f, a, x = num(env.maker_fee), env.informed_move, law.activity
    fmt = lambda z: fw.number(float(z))
    elastic = lambda z: fmt(z/m) if m else "undefined"

    def wins(slope, now, low, high, scale=1):
        grid = [k for k in range(low, high+1) if m-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    coef = _flow(law, rows)
    b0, b1, b2, b3 = coef
    if b0+x*(b1+x*(b2+x*b3)) != m:
        raise ArithmeticError("incorrect contact polynomial")
    cells.update({
        "Capacity": "one lot "+fmt(one/PERIOD)+"/s, E="+elastic(2*(m-one))
                    +", best limit "+("1" if one > m else "2" if m > one else "1 and 2"),
        "Volatility sensitivity": "E="+elastic(0)+", positive ticks "+("1–32" if m > 0 else "none"),
        "Toxicity sensitivity": "E="+elastic(-a*q)+", positive ticks "+wins(q, a, 1, 32),
        "Flow sensitivity": "E="+elastic(x*(b1+x*(2*b2+3*b3*x)))+", positive above "
                            +fmt(_breakpoint(coef))+" through 1",
        "Fee sensitivity": "E="+elastic(-f*w)+", positive eighths "+wins(w, f, 0, 128, 8),
        "Interval sensitivity": "E=0 between hourly boundaries, no break" if m > 0 else "none",
        "Latency class": "min, unbounded spacing with reserved visits" if m > 0 else "none"})
    return cells


def _residuals(env, mode, plan):
    """Price each feasible action again using delivered amounts and absolute trade prices."""
    law = env.customer_demand
    clip = plan.keywords["clip"]
    estimates = plan.keywords["estimates"]
    entry, other, close, held, last = _values(env, mode, estimates, clip)
    r, v, a = _forecast(env, estimates)
    c, f = num(env.new_cost), num(env.maker_fee)
    t, u = int(mode == "taker"), law.exit_chance(mode)

    def outcomes(amount):
        return ((amount, u), (0, 1-u)) if amount else ((0, 1),)

    for (w, n, k), value in last.items():
        today = law.marks(w, 0)
        wealth = 0
        for z, p in zip(law.levels, law.transition(w)):
            ma, mb = law.marks(z, 0)
            price = law.late+t+f
            wealth += p*(n*(ma-price-today[0])+k*(today[1]-mb-price))
        yield abs(value-wealth+c*(bool(n)+bool(k))+RISK*(v*(n-k))**2)
    for (w, n, k), table in close.items():
        if len(table) != (n+1)*(k+1):
            raise ArithmeticError("missing exercise alternative")
        for (y, j), value in table.items():
            score = -c*(bool(y)+bool(j))
            for i, p in outcomes(y):
                for s, g in outcomes(j):
                    score += p*g*(last[w, n-i, k-s]-(i+s)*(law.early+t+f))
            yield abs(value-score)
        yield max(table.values())-table[plan.keywords["early"][w, n, k]]
    for (date, z, n, k), value in held.items():
        if date:
            yield abs(value-last[z, n, k])
        else:
            mark = law.distance*(law.signed-1)*z*(n+k)
            options = sum(p*max(close[w, n, k].values()) for w, p in zip(law.levels, law.transition(z)))
            yield abs(value-mark-options)

    prices = {"maker": (1, 2), "taker": (0,), "mixed": (0, 1, 2)}[mode]
    for key, rows in (("opening", entry), ("sale", other)):
        for node, table in rows.items():
            date, z = node[:2]
            buying = key == "opening"
            limit = clip if buying else node[2]
            if set(table) != {ZERO}.union(product(prices, range(1, limit+1))):
                raise ArithmeticError("entry menu incomplete")
            if buying:
                wait = 0 if date else sum(p*max(entry[1, w].values())
                                          for w, p in zip(law.levels, law.transition(z)))
            else:
                wait = held[date, z, limit, 0]
            yield abs(table[ZERO]-wait)
            for (level, n), value in table.items():
                if not n:
                    continue
                p = law.activity*(1, law.contact, law.contact*r)[level]
                if buying:
                    next_value = max(other[date, z, n].values())
                    gain = n*(level-law.buy-f-a)
                else:
                    next_value = held[date, z, limit, n]
                    gain = n*(level-law.sell-f)
                yield abs(value+c-(1-p)*wait-p*(next_value+gain))
            yield max(table.values())-table[plan.keywords[key][node]]


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    first = algorithm(law, env, mode)
    for clip in (1, 2):
        plan = first if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "spread order alternatives "+str(clip), max(_residuals(env, mode, plan)), 0
        rows = _rows(env, mode, plan)
        peak, loss = 0, 0
        for row in rows:
            reserve, gain = fw.ResidualRound.receipts(env, mode, row)
            if gain != sum(row.cash):
                raise ArithmeticError("cash on four executed sides does not reconcile")
            peak = max(peak, reserve)
            loss = max(loss, -gain)
        yield "unfunded cash "+str(clip), max(0, peak+719*loss+4*law.par-law.capital), 0
        if tuple(estimates) == truth(env):
            values = _values(env, mode, estimates, clip)
            yield "decision objective "+str(clip), abs(_objective(env, values[0])-_score(rows, env.news_move)), 0
    _, k = _kernel(env, mode, first)
    target = _summary(rows)
    rates = k.cumulants()
    yield "cash cumulants", max(abs(float(x/PERIOD)-y) for x, y in zip(target, rates)), 0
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
        tests[f"score{clip}"] = _objective(env, start), _score(_rows(env, mode, candidate), env.news_move)
    q, w = _loadings(rows)
    t = int(mode == "taker")
    expected = [0]*8
    calendar = [4*PERIOD, 4*PERIOD]
    for row in rows:
        n, s = row.opened
        y, j = row.reversed
        i = int(bool(row.later[1]))
        z, b, end = row.levels
        buy = row.later if i else row.first
        tickets = sum(map(bool, (row.first[1], row.later[1], row.sale[1], *row.attempts, *row.final)))
        edge = n*(buy[0]-Fraction(3, 2)-t)+s*(row.sale[0]-Fraction(3, 2)-t)
        discount = (n*(Fraction(3, 2)-law.buy)+s*(Fraction(3, 2)-law.sell)
                    -law.early*(y+j)-law.late*(n+s-y-j))
        news = law.distance*((end-(b if i else z))*(n+s)+(b-end)*(y+j))
        parts = (edge, -2*num(env.maker_fee)*(n+s), discount, -n*env.informed_move,
                 news, 0, 0, -tickets*num(env.new_cost))
        for pos, amount in enumerate(parts):
            expected[pos] += row.weight*amount
        for leg, (lots, level, left) in enumerate(zip(row.opened, (buy[0], row.sale[0]), row.final)):
            sign = 1-2*leg
            active = 1200-120*leg-30*t+30*(not level)
            change = active*((2+sign*lots)**2-4)
            if not i:
                change += 1200*((2+sign*left)**2-4)
            calendar[leg] += row.weight*change
    for j, label in enumerate(fw.ResidualRound.channels):
        tests[label] = expected[j], sum(r.weight*r.cash[j] for r in rows)
    options = fw.ResidualRound().timing(env, mode, plan)
    for j, amount in enumerate(calendar):
        tests[f"residence{j}"] = amount/PERIOD, sum(p*pos[j]**2 for pos, p in options["calendar_inventory"].items())
    fit = fw.joint_convexity(k, PERIOD, "stationary")
    for label in ("beta", "gamma"):
        tests[label] = options["convexity_at"](PERIOD)[label], fit[label]
    tests["redraw"] = 0, k.relaxation()
    tests["toxicity"] = m-q, _intervene(env, mode, plan, da=1)
    tests["volatility"] = m, _intervene(env, mode, plan, dv=1)
    tests["fee_axis"] = m-w/8, _intervene(env, mode, plan, df=Fraction(1, 8))
    coef = _flow(law, rows)
    b0, b1, b2, b3 = coef
    for j, x in enumerate((0, Fraction(1, 4), law.activity, Fraction(7, 8), 1)):
        tests[f"flow{j}"] = b0+x*(b1+x*(b2+x*b3)), _intervene(env, mode, plan, activity=x)
    root = _breakpoint(coef)
    tests["boundary"] = -b0, root*(b1+root*(b2+root*b3))
    return tests


def _rival(env, *, simultaneous=False):
    """Sequential entry with one exit committed, or simultaneous entry with both exits free."""
    law = env.customer_demand
    if law.immediate != law.passive:
        raise ValueError("bound needs identical reversal reach")
    f, c = num(env.maker_fee), num(env.new_cost)
    last = _values(env, "mixed", truth(env), 2)[-1]

    def fill(n):
        if not n:
            return ((0, 1, 0),)
        return ((0, 1-law.passive, -c), (n, law.passive, -c-n*(law.early+f)))

    def adapt(w, sizes, fixed, flip):
        a, b = sizes
        def value(i, j):
            x, y = a-i, b-j
            return last[w, y, x] if flip else last[w, x, y]
        return sum(p*(paid+max(sum(q*(cost+value(i, j)) for j, q, cost in fill(order))
                               for order in range(b+1))) for i, p, paid in fill(fixed))

    def one(cost, after):
        best = after[0]
        for level, n in product(range(3), (1, 2)):
            hit = law.hit(level, law.reach)
            gain = after[n]-n*(cost+f-level)
            best = max(best, hit*gain+(1-hit)*after[0]-c)
        return best

    def intake(table):
        a, b = law.buy+env.informed_move, law.sell
        if simultaneous:
            # Both levels and quantities are fixed before either receipt.
            orders = (ZERO, *product(range(3), (1, 2)))
            def pair(bid, ask):
                paid = c*(bool(bid[1])+bool(ask[1]))
                return sum(p*q*(table[n, k]-n*(a+f-bid[0])-k*(b+f-ask[0]))
                           for n, p in law.fills(bid).items()
                           for k, q in law.fills(ask).items())-paid
            return max(pair(bid, ask) for bid, ask in product(orders, repeat=2))
        first = one(a, [one(b, [table[n, k] for k in range(3)]) for n in range(3)])
        other = one(b, [one(a, [table[n, k] for n in range(3)]) for k in range(3)])
        return max(first, other)

    # In either case the second reduction may even use the first receipt.
    # The first reduction can use w only with simultaneous entry.
    def reductions(n, k, states):
        choices = [(size, fixed, flip) for flip, size in enumerate(((n, k), (k, n)))
                   for fixed in range(size[0]+1)]
        if simultaneous:
            return sum(p*max(adapt(w, *choice) for choice in choices) for w, p in states)
        return max(sum(p*adapt(w, *choice) for w, p in states) for choice in choices)

    amounts = tuple(product(range(3), repeat=2))
    delayed = {w: intake({s: last[(w,)+s] for s in amounts}) for w in law.levels}
    score = 0
    for z, mass in zip(law.levels, law.initial):
        states = tuple(zip(law.levels, law.transition(z)))
        table = {ZERO: sum(p*delayed[w] for w, p in states)}
        for n, k in amounts[1:]:
            drift = law.distance*(law.signed-1)*z*(n+k)
            table[n, k] = drift+reductions(n, k, states)
        score += mass*intake(table)
    return score


@lru_cache(maxsize=12)
def _preference(j):
    rho = Fraction(j, 4)
    source = additional_markets()["Responsive pair"]
    tests = {}
    for b in (2, 5):
        law = replace(source.customer_demand, persistence=rho, sell=b)
        env = replace(source, customer_demand=law)
        origin = replace(env, customer_demand=replace(law, persistence=0))
        template = policy(origin.customer_demand, origin, "mixed")
        fixed = _bind(env, "mixed", **template.keywords)
        live = policy(law, env, "mixed")
        scores = _values(env, "mixed", truth(env), 2)
        tests[f"value{b}"] = _objective(env, scores[0]), _score(_rows(env, "mixed", live), env.news_move)
        gap = _score(_rows(env, "mixed", fixed), env.news_move)-_rival(env)
        start, end = ((Fraction(3458748779509, 17592186044416), Fraction(27531523662815, 35184372088832))
                      if b == 2 else
                      (Fraction(1248875557049, 17592186044416), Fraction(17884499563051, 35184372088832)))
        tests[f"gap{b}"] = start+(end-start)*j/3, gap
        # Independent branch ledger, H16 §8. Simultaneous entry may change
        # its preferred price within the interval, so test each margin directly.
        margins = ((Fraction(3242359, 33554432), Fraction(5388651, 67108864),
                    Fraction(536573, 8388608), Fraction(3196517, 67108864))
                   if b == 2 else
                   (Fraction(8751270399, 68719476736), Fraction(20892594003, 137438953472),
                    Fraction(642086111, 4294967296), Fraction(4597386327, 34359738368)))
        actual = tests[f"value{b}"][1]-_rival(env, simultaneous=True)
        tests[f"parallel{b}"] = margins[j], actual
        if b == 5:
            held = scores[3]
            tests["crossing"] = (Fraction(2983, 512)+rho*Fraction(1013, 256),
                                 held[0, -1, 2, 2]-held[0, -1, 2, 0]-2*(b+num(env.maker_fee)))
        for z in law.levels:
            joint = [(end, p*q) for w, p in zip(law.levels, law.transition(z))
                     for end, q in zip(law.levels, law.transition(w))]
            tests["signed"+str(z+1)] = z*law.signed**2, sum(end*p for end, p in joint)
            tests["absolute"+str(z+1)] = (1+rho*rho*(2*z*z-1))/2, sum(p*end*end for end, p in joint)
    return tests


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    tests = ((_verify, cases), (_preference, [dict(j=j) for j in range(4)]))
    return {key: entry(key, fn, points) for fn, points in tests for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                if view.source == env.customer_demand.dates[0] and action[1]:
                    ticket, _ = policy(view, env, mode)
                    for rate in (False, 0., None):
                        bad = (replace(ticket, priority_rate=rate), None)
                        try:
                            fw.ResidualRound._orders(env, mode, 0, view, bad)
                        except ValueError:
                            continue
                        raise ArithmeticError("noninteger priority on a pair ticket")
                qty = view.stock
                faults = (view._replace(secured=False), view._replace(pending=(1,)),
                          view._replace(time=view.time+1), view._replace(stock=(qty[0]+1, qty[1])),
                          view._replace(first=True), view._replace(later=3), view._replace(sale=3),
                          view._replace(reversed=(3, 3)), view._replace(books=None),
                          view._replace(levels=(2,)), view._replace(marks=(0, 0)))
                for bad in faults:
                    if policy(bad, env, mode):
                        raise ArithmeticError("unreconciled spot or exercise history")
                if view.source == env.customer_demand.dates[0]:
                    timing[mode].extend((bad, env) for bad in faults)
                    for invalid in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid):
                            raise ArithmeticError("invalid entry limit")
                else:
                    timing[mode].append((faults[3], env))
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    base = extra["Responsive pair"]
    law = base.customer_demand
    marks = law.marks(-1, -1)
    early = fw.ResidualWindow(1260, 1272, (-1, -1), marks, law.touches(2, marks, 2),
                              2, 0, 0, ZERO, (4, 2), secured=True)
    short = np.float32(5.7238016)
    for mode in fw.MODE_NAMES:
        for v, size in ((short, 0), (float(short), 1), (short, 0)):
            orders = policy(early, base, mode, estimates=(base.kappa, v, 1))
            if fw.ResidualRound._orders(base, mode, 2, early, orders) != (size, 0):
                raise ArithmeticError("wrong reversal at the common risk switch")
    # At certainty a confirmed unsent order cannot be treated as an ordinary miss.
    certain = replace(law, activity=1, passive=1)
    env = replace(base, customer_demand=certain)
    marks = certain.marks(0, 5)
    for label, k, done, need in (((1, 2), 0, ZERO, (2, 0)),
                                ((2, 1), 2, (0, 2), (2, 0)),
                                ((2, 2), 2, (2, 0), (0, 2)),
                                ((2, 3), 2, ZERO, (2, 2))):
        view = fw.ResidualWindow(2460, 2472, (-1, 1, 0), marks, certain.touches(4, marks, 2),
                                 2, 0, k, done, (2+need[0], 2-need[1]), secured=True, omitted=label)
        dispatch = policy(certain, env, "mixed")
        for count in (1, 2):
            if (dispatch(view, env, np.array(["mixed"]*count))
                    or dispatch(view, np.array([env]*count, dtype=object), "mixed")):
                raise ArithmeticError("nonscalar dispatch context")
        result = dispatch(view, env, "mixed")
        timing["mixed"].append((view, env))
        if fw.ResidualRound._orders(env, "mixed", 4, view, result) != need:
            raise ArithmeticError("unrestored pair after a local omission")
        for bad in (view._replace(omitted=()), view._replace(omitted=(2, True)),
                    view._replace(omitted=(3, 2)), view._replace(pending=(1,)),
                    view._replace(secured=False)):
            if policy(bad, env, "mixed"):
                raise ArithmeticError("unconfirmed restoration history")
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    table = {}
    for mode in fw.MODE_NAMES:
        spread = "Positive on Costly deadline, negative elsewhere" if mode == "maker" else "Negative"
        distribution = "Use [zᵏ]F(z)ᴺ for k<0, quantiles in 1/(8C), split ES at Q05."
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew +Θ(N⁻½), excess +Θ(N⁻¹), "
                   "outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
        table[mode] = {
            "Edge rate": ("M(x)/L=Σ Bⱼ xʲ/L for j=0,…,3.", "Positive Θ((x−x*)M′(x*)/L) just above break.", "exact"),
            "Sources of edge": ("E[(U,−2fQ,H,−an,D,0,0,−cJ)]/L.",
                                spread+" spread, Θ(1/L) locally. Basis −Θ(1/L), fees −Θ(f/L), "
                                "adverse −Θ(a/L), marks +Θ(d/L), tickets −Θ(c/L) locally. Others zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(1/L) as x→0 at fixed conditional entry plan.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)M′(x*)/√(LV)) just above break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Positive Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Positive Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1 at positive R*.",
                                  "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Bounded price difference, common news, gross trades and charges.",
                           "Extrema ±Θ(N) over N visits.", "exact"),
            "Decision-horizon convexity": ("β=E[Y Z₂]/d, Γ=4E[Y(Z₂²−½)]/(3d²).",
                                            "β positive Θ(1), Γ positive on Responsive pair, "
                                            "negative elsewhere, Θ(1/d) at fixed normalized inputs.", "exact"),
            "Relaxation-horizon convexity": ("Independent boundary redraw every hour.",
                                              "No positive relaxation horizon.", "exact"),
            "Inventory": ("Time-weight (2+n−y,2−k+j) at each receipt.",
                          "Gross RMS and bounds positive Θ(1), deviations RMS +Θ(√x) on A, +Θ(x) on B, gap time zero.", "exact"),
            "Capital": ("C=4P+229376 at par P=8192.", "Positive Θ(P) with fixed cover ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M at entry cap two.", "Positive Θ(1) locally.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 at fixed plans.",
                                       "Mean flat. Unmatched shock variance +Θ(v²).", "exact"),
            "Toxicity sensitivity": ("E=−a E[n]/M over ticks 1–32.", "Negative Θ(a E[n]/M).", "exact"),
            "Flow sensitivity": ("E=xM′/M, break is unique M(x*)=0 on [0,1].",
                                 "Positive Θ(x/(x−x*)) just above break.", "exact"),
            "Fee sensitivity": ("E=−2f E[Q]/M, 8f=0,…,128.",
                                "Negative Θ(f E[Q]/M) locally.", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)) with reserved internal callbacks.",
                                     "Zero elasticity between jumps, positive rate Θ(M/Δ) at long spacing.", "exact"),
            "Latency class": ("Largest profitable spacing preserving the reserved visit.",
                              "Unbounded when M>0, min.", "exact"),
            "Time per event": ("Validate the receipts, look up the current orders.", "Positive Θ(1).", "exact"),
            "Memory": ("6 opening choices, 6K completions, 3K(K+3)/2 exercise choices.",
                       "Positive Θ(1) on the admitted grid.", "exact"),
            "Offline cost": ("Maximize exercise, completion and entry in reverse order.",
                             "Positive Θ(1) for K≤2 and two spots.", "exact")}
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
