"""H20. Price successive participation sales as gross and net flow diverge."""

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
PAR = fw.ParticipationSession.par
BASE = Fraction(127, 128)


def additional_markets():
    return {name: fw.participation_preset(name, first=g, second=j, disposal=d, reach=r,
                                          transfers=u, adverse=a, news=v)
            for name, g, j, d, r, u, a, v in (
                ("Deep passive reach", 1, 9, 1, 961/1024, 3/8, 1, 9),
                ("Costly disposal", 10, 12, 6, 121/256, 5/8, 2, 5),
                ("Balanced transfers", 1, 5, 1, 225/256, 1/2, 1, 3))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    r = fw.forecast_reach(env.customer_demand.reach, env.kappa, slope)
    if v not in (env.news_move/2, env.news_move, 1.5*env.news_move) or a not in (
            env.informed_move/2, env.informed_move, 1.5*env.informed_move):
        raise ValueError("unsupported price forecast")
    return r, v, a


def _menu(mode, cap):
    yield 0, 0
    levels = {"maker": (1, 2), "taker": (0,), "mixed": (0, 1, 2)}
    yield from product(levels[mode], range(1, cap+1))


@lru_cache(maxsize=2048)
def _loss(y):
    power = 8*y
    if power != int(power):
        raise ValueError("gain off the settlement lattice")
    return BASE**int(power)


def _tables(env, mode, estimates, clip, *, single=False, blind=False):
    """Work backward. The last two switches give enlarged peer menus for §11."""
    law = env.customer_demand
    reach, v, a = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    t = int(mode == "taker")
    tables = {}

    def price(key, tickets, gain):
        table = {}
        for i, n in tickets:
            p = reach**i
            table[i, n] = _loss(-c*bool(n))*(p*gain(i, n)+(1-p)*gain(i, 0))
        tables[key] = MappingProxyType(table)
        return min(table.values())

    def late(i, k):
        q = opening-sold+k
        y = k*(law.second+i-2*f)-q*(a*pressure+t)-c*bool(q)
        return (_loss(y-q*v)+_loss(y+q*v))/2

    def sale(i, n):
        return _loss(n*(i-law.disposal))*tail[n]

    mid = {}
    for opening in range(clip+1):
        scores = {}
        for burst, _ in law.transfers_law:
            tail = {}
            for sold in range(opening+1):
                due = law.due(burst, sold)
                pressure = law.pressure(burst, sold)
                cap = 0 if single and opening else min(due, clip-opening+sold)
                tail[sold] = price((opening, burst, sold), _menu(mode, cap), late)
            allowed = ((i, n) for i, n in _menu(mode, opening)
                       if single or blind or not n or n*(a*(2+burst)+t-law.disposal+i) >= c)
            scores[burst] = price((opening, burst), allowed, sale)
        if blind:
            table = {o: sum(w*tables[opening, b][o] for b, w in law.transfers_law)
                     for o in _menu(mode, opening)}
            mid[opening] = min(table.values())
            tables[opening,] = MappingProxyType(table)
        else:
            mid[opening] = sum(w*scores[b] for b, w in law.transfers_law)

    price((), _menu(mode, clip), lambda i, n: _loss(n*(law.first+i-2*f))*mid[n])
    return MappingProxyType(tables)


def _choose(tables):
    actions = {key: min(table, key=table.get) for key, table in tables.items()}
    for key in tuple(actions):
        if len(key) == 1:
            common = actions.pop(key)
            for b in (0, 1):
                actions[key+(b,)] = common
    return MappingProxyType(actions)


def _bind(env, mode, estimates, clip, actions):
    """Compile just the paid histories supported by these decisions under truth."""
    law = env.customer_demand
    receipts = {}

    def select(view, env, mode):
        step = law.dates.index(view.source)
        burst = (view.gross-5-view.sold)//2
        if step == 3:
            n = view.stock
            level = view.mark-int(mode == "taker")
        else:
            key = ((), (view.opening, burst), (view.opening, burst, view.sold))[step]
            i, n = actions[key]
            level = view.touch.bid+i if step == 1 else view.touch.ask-i
        side = -1 if step % 2 else 1
        price = level+side*env.maker_fee
        receipts[view] = (side, price, n)
        return (fw.QuoteIntent(side, price, n, good_through=view.source+55),) if n else ()

    fw.ParticipationRound().visits(env, mode, select)
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          actions=actions, receipts=MappingProxyType(receipts))


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    return _bind(env, mode, estimates, clip, _choose(_tables(env, mode, estimates, clip)))


def policy(state, env, mode, *, clip=2, estimates=None):
    if not isinstance(env, fw.Market):
        return ()
    law = env.customer_demand
    if (not isinstance(law, fw.ParticipationSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        # Physical moves are already whole ticks on the market. Normalize outside forecasts.
        belief = truth(env) if estimates is None else fw.execution_estimates(estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, actions, receipts):
    if expected != (env, mode):
        return ()
    if state is env.customer_demand:
        return _solve(env, mode, estimates, clip)
    if (type(state) is not fw.ParticipationWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending
            or type(state.touch) is not fw.Touch
            or type(state.source) is not int or not 0 <= state.source < 2**53-PERIOD
            or type(state.time) is not int or state.time != state.source+12
            or type(state.opening) is not int or not 0 <= state.opening <= clip
            or type(state.sold) is not int or not 0 <= state.sold <= state.opening
            or type(state.stock) is not int or not 0 <= state.stock <= clip
            or type(state.gross) is not int or not 5 <= state.gross <= 9
            or type(state.omitted) is not int or not 0 <= state.omitted <= 2
            or type(state.due) is not int or not 0 <= state.due <= 2
            or type(state.debit8) is not int or abs(state.debit8) > 8*env.customer_demand.capital
            or type(state.mark) is not int or not 0 < state.mark < 2*PAR):
        return ()
    when = state.source % PERIOD
    key = state if when == state.source else state._replace(source=when, time=when+12)
    if state.omitted:
        # Only a fresh, certified final sale is allowed after a confirmed failure.
        key = env.customer_demand.before_omission(key, env)
    ticket = receipts.get(key)
    if not ticket or not ticket[2]:
        return ()
    if state.omitted:
        side, price, n = -1, state.mark-int(mode == "taker")-env.maker_fee, state.stock
    else:
        side, price, n = ticket
    return (fw.QuoteIntent(side, price, n, good_through=state.source+55),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ParticipationRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.ParticipationRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _risk(rows):
    return sum(r.weight*_loss(sum(r.cash)) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ParticipationSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use complete settlement cycles")
    rows = _rows(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.ParticipationSession)
    if active:
        model = fw.ParticipationRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No participation mandate. Unenrolled account holds only cash."),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = fw.ParticipationSession.capital
    trial = dict(initial=0, starting_state="one book at par, funded cash balance, zero stock" if active else "cash only",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=620071)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _kernel(env, mode, algorithm):
    model = fw.ParticipationRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _loadings(rows, support):
    bought = sum(r.weight*(r.opening+r.later) for r in rows)
    adverse = sum(r.weight*r.stock*(2+r.burst-(r.sold == 2)) for r in rows)
    conditional = []
    for b in (0, 1):
        group = [r for r in support if r.burst == b]
        conditional.append(sum(r.weight*sum(r.cash) for r in group)/sum(r.weight for r in group))
    return bought, adverse, tuple(conditional)


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.ParticipationSession):
        cells = {"Time per event": "1 eligibility check, 0 orders",
                 "Memory": "0 participation tables or live orders", "Offline cost": "0 participation solves"}
        cells.update({k: "No mandate, zero edge, undefined elasticity" for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    limit = {"maker": 5, "taker": 3, "mixed": 7}[mode]
    cells = {"Time per event": "1 receipt lookup, ≤1 order",
             "Memory": "19 controls, ≤31 receipt keys, 1 pending",
             "Offline cost": f"19 decisions × ≤{limit} tickets, ≤20 paid paths"}
    plan = algorithm(law, env, mode)
    one = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    small = _summary(_rows(env, mode, one))[0]
    rows = _rows(env, mode, plan)
    mean = _summary(rows)[0]
    fee, a, u = num(env.maker_fee), env.informed_move, law.transfers
    support = rows
    if u in (0, 1):
        both = replace(env, customer_demand=replace(law, transfers=Fraction(1, 2)))
        alt = _bind(both, mode, plan.keywords["estimates"], 2, plan.keywords["actions"])
        support = _rows(both, mode, alt)
    lots, bad, (low, high) = _loadings(rows, support)
    if float(mean/PERIOD) != profile["edge"] or (1-u)*low+u*high != mean:
        raise ArithmeticError("participation edge mismatch")
    fmt = lambda z: fw.number(float(z))
    elastic = lambda y: fmt(y/mean) if mean else "undefined"
    best = max(0, small, mean)
    limits = ",".join(str(j) for j, y in enumerate((0, small, mean)) if y == best)

    def wins(slope, now, start, end, scale=1):
        grid = [k for k in range(start, end+1) if mean-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    if min(low, high) > 0:
        flow = "all [0,1]"
    elif max(low, high) <= 0:
        flow = "none"
    else:
        root = fmt(low/(low-high))
        flow = "("+root+",1]" if high > low else "[0,"+root+")"
    active = mean > 0
    cells.update({
        "Capacity": "one lot "+fmt(small/PERIOD)+"/s, E="+elastic(2*(mean-small))+", best limit "+limits,
        "Volatility sensitivity": "E="+elastic(0)+", positive ticks "+("1–16" if active else "none"),
        "Toxicity sensitivity": "E="+elastic(-a*bad)+", positive ticks "+wins(bad, a, 1, 16),
        "Flow sensitivity": "E="+elastic(u*(high-low))+", positive "+flow,
        "Fee sensitivity": "E="+elastic(-2*fee*lots)+", positive eighths "+wins(2*lots, fee, 0, 64, 8),
        "Interval sensitivity": "E="+elastic(0)+" inside hourly steps, "+
                                ("positive all steps" if active else "no profitable step"),
        "Latency class": "min, unbounded spacing with later orders protected" if active else "none"})
    return cells


def _residuals(env, mode, estimates, clip, actions):
    """Check each decision by charging the actual remaining buys, sales and tickets."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    scores = _tables(env, mode, estimates, clip)
    t = int(mode == "taker")

    @lru_cache(None)
    def replay(key, order):
        i, n = order
        total = 0
        for k, w in law.fills(order, r):
            if not key:
                future = sum(p*replay((k, b), actions[k, b]) for b, p in law.transfers_law)
                gain = k*(law.first+i-2*f)
            elif len(key) == 2:
                dest = key+(k,)
                future = replay(dest, actions[dest])
                gain = k*(i-law.disposal)
            else:
                first, burst, sold = key
                pressure = 2+burst-int(sold == 2)
                left = first-sold
                q = left+k
                buy = k*(PAR-law.second-i+f)
                base = left*(PAR-f)
                future = sum(_loss(q*(PAR+z-a*pressure-t-f)-c*bool(q)-buy-base) for z in (-v, v))/2
                gain = 0
            total += w*future*_loss(gain-c*bool(n))
        return total

    if len(scores) != 1+(clip+1)*(clip+4) or set(actions) != set(scores):
        raise ArithmeticError("missing decision nodes")
    for key, table in scores.items():
        cap = clip
        guard = None
        if len(key) == 2:
            cap, b = key
            guard = a*(2+b)+t
        if len(key) == 3:
            first, b, sold = key
            cap = min(b+int(sold > 0), clip-first+sold)
        allowed = {(0, 0)}
        for n, i in product(range(1, cap+1), range(3)):
            if (i and mode == "taker") or (not i and mode == "maker"):
                continue
            if guard is None or law.disposal-i+c/n <= guard:
                allowed.add((i, n))
        if allowed != set(table) or actions[key] != min(allowed, key=lambda o: (table[o], o)):
            raise ArithmeticError("incomplete menu or incorrect optimum")
        for order, score in table.items():
            yield abs(replay(key, order)-score)


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    plan = algorithm(law, env, mode)
    for clip in (1, 2):
        current = plan if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "optimality "+str(clip), max(_residuals(env, mode, estimates, clip,
                                                      current.keywords["actions"])), 0
        rows = _rows(env, mode, current)
        for row in rows:
            if (not 0 <= row.sold <= row.opening <= clip or not 0 <= row.stock <= clip
                    or row.later > row.burst+(row.sold > 0) or sum(row.cash) < -262):
                raise ArithmeticError("invalid sale, admission or funding")
        yield "cash reserve "+str(clip), max(0, 719*262+32836-law.capital), 0
        if tuple(estimates) == truth(env):
            target = min(_tables(env, mode, tuple(estimates), clip)[()].values())
            yield "physical loss "+str(clip), abs(target-_risk(rows)), 0
    _, kernel = _kernel(env, mode, plan)
    rates = kernel.cumulants()
    target = _summary(rows)
    yield "cash cumulants", max(abs(float(x/PERIOD)-y) for x, y in zip(target, rates)), 0
    size = max(float(abs(sum(r.cash))) for r in rows)
    if size:
        ref = fw.check_cauchy_derivatives(kernel, (.16/size, .24/size))
        scale = np.where(rates == 0, 1., np.abs(rates))
        yield "relative two radii", float(np.max(np.abs(ref-rates)/scale)), 1.e-6
    else:
        yield "constant cash", max(abs(rates)), 0
    yield "independent endpoints", abs(kernel.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    a, v, u = env.informed_move, env.news_move, law.transfers
    f, c = num(env.maker_fee), num(env.new_cost)
    plan = policy(law, env, mode)
    full, kernel = _kernel(env, mode, plan)
    rows = _rows(env, mode, plan)
    mean = _summary(rows)[0]
    tests = {}
    finite = fw.finite_moments(full, 6*PERIOD)["cumulants"]
    for j, (r, rate, moment) in enumerate(zip(_summary(rows), kernel.cumulants(), finite), 1):
        tests[f"rate{j}"] = r/PERIOD, rate
        tests[f"finite{j}"] = 6*r, moment
    for clip in (1, 2):
        current = policy(law, env, mode, clip=clip)
        tests[f"score{clip}"] = (min(_tables(env, mode, truth(env), clip)[()].values()),
                                  _risk(_rows(env, mode, current)))
    lots, bad, (low, high) = _loadings(rows, rows)
    receipt = trade = execution = time = 0
    for r in rows:
        x, y, z = (o[0] for o in r.orders)
        q, b, n = r.opening, r.sold, r.later
        receipt += r.weight*(q*(law.first+x)+n*(law.second+z)+b*(y-law.disposal)-r.stock*(mode == "taker"))
        trade += r.weight*((law.first+3)*q+(law.second+3)*n+(3-law.disposal)*b)
        execution += r.weight*(sum(o != (0, 0) for o in r.orders)+bool(r.stock))
        close = 2880+(24 if mode == "taker" else 54)
        time += r.weight*(q*(close-624-30*bool(x))-b*(close-1344-30*bool(y))
                          +n*(close-2064-30*bool(z)))
    expected = (receipt-trade, -2*f*lots, trade, -a*bad, 0, 0, 0, -c*execution)
    for i, key in enumerate(fw.ParticipationRound.channels):
        tests[key] = expected[i], sum(r.weight*r.cash[i] for r in rows)
    tests["wealth"] = sum(expected), mean
    clock = fw.ParticipationRound().timing(env, mode, plan)
    tests["residence"] = time/PERIOD, sum(p*q for q, p in clock["calendar_inventory"].items())
    tests["redraw"] = 0, kernel.relaxation()
    center = sum(r.weight*r.move for r in rows)
    def moment(n):
        return sum(r.weight*(r.move-center)**n for r in rows)
    def cross(n):
        return sum(r.weight*(sum(r.cash)-mean)*(r.move-center)**n for r in rows)
    ref = fw.joint_convexity(kernel, PERIOD, "stationary")
    tests["slope"] = cross(1)/(2*moment(2)), ref["beta"]
    # The difference of two independent endpoint reports has a symmetric
    # law. Form the quadratic normal equation directly, retaining zeroes.
    square = fourth = mixed = 0
    for old, new in product(rows, repeat=2):
        x2 = (new.move-old.move)**2
        mass = old.weight*new.weight
        square += mass*x2
        fourth += mass*x2*x2
        mixed += mass*x2*(sum(new.cash)-mean)
    gamma = 2*mixed/(fourth-square**2)
    tests["curvature"] = cross(2)/(moment(4)+moment(2)**2), gamma
    tests["fitted_curvature"] = gamma, clock["convexity_at"](PERIOD)["gamma"]

    def changed(da=0, dv=0, df=0, transfers=u):
        other = fw.participation_preset(name, news=v+dv, adverse=a+da, fee=float(f+df), cost=float(c),
                                        **vars(replace(law, transfers=transfers)))
        fixed = _bind(other, mode, truth(env), 2, plan.keywords["actions"])
        return _summary(_rows(other, mode, fixed))[0]

    tests["toxicity"] = mean-bad, changed(da=1)
    tests["volatility"] = mean, changed(dv=1)
    tests["fee_axis"] = mean-lots/4, changed(df=Fraction(1, 8))
    tests["quiet"] = low, changed(transfers=0)
    tests["burst"] = high, changed(transfers=1)
    return tests


def _pressure(opening, burst, sold):
    law = fw.ParticipationSession
    due = law.due(burst, sold)
    stock = opening-sold
    others = 2-opening+due
    return {"release": (burst+int(sold > 0), due),
            "pressure": (2+burst-int(sold == 2), stock+others),
            "conservation": (4, stock+others+sold+2-due)}


def _standalone(name, opening, burst, i, n, t):
    env = additional_markets()[name]
    law = env.customer_demand
    a, c = env.informed_move, num(env.new_cost)
    margin = a*(2+burst)+t-law.disposal+i
    wait = -opening*(a*(2+burst)+t)-c
    total = 0
    for sold, p in law.fills((i, n), law.reach):
        d = 2-sold+law.due(burst, sold)
        left = opening-sold
        total += p*(sold*(i-law.disposal)-left*(a*d+t)-c*(1+bool(left)))
    return {"standalone": (law.reach**i*(n*margin+c*(opening == n))-c, total-wait)}


@lru_cache(maxsize=9)
def _preference(u4, r256):
    env = additional_markets()["Balanced transfers"]
    law = replace(env.customer_demand, transfers=Fraction(u4, 4), reach=Fraction(r256, 256))
    env = fw.participation_preset(env.name, news=3, adverse=1, **vars(law))
    mode = "mixed"
    best = policy(env.customer_demand, env, mode)
    rows = _rows(env, mode, best)
    paid = _risk(rows)
    if _summary(rows)[0] <= 0 or paid >= 1:
        raise ArithmeticError("lost profitable participation service")
    result = {}
    for key in ("single", "blind"):
        other = replace(env, new_cost=0.) if key == "single" else env
        tables = _tables(other, mode, truth(other), 2, **{key: True})
        plan = _bind(other, mode, truth(other), 2, _choose(tables))
        rivals = _rows(other, mode, plan)
        if key == "single" and any(r.opening*r.later for r in rivals):
            raise ArithmeticError("second successful purchase")
        if key == "blind" and any(len({r.orders[1] for r in rivals if r.opening == q}) > 1 for q in range(3)):
            raise ArithmeticError("sale conditioned on hidden transfer")
        if _risk(rivals) <= paid:
            raise ArithmeticError("lost strict peer preference")
        result[key] = min(tables[()].values())-paid, _risk(rivals)-paid
    return result


@lru_cache(maxsize=144)
def _disposal_access(name, mode, clip, i, n, available):
    """Price a fixed opening with the disposal slot available or confirmed unused."""
    env = additional_markets()[name]
    law = env.customer_demand
    tables = _tables(env, mode, truth(env), clip)
    choices = dict(_choose(tables))
    choices[()] = (i, n)
    if not available:
        for key in choices:
            if len(key) == 2:
                choices[key] = (0, 0)

    def future(q):
        return sum(w*tables[q, b][choices[q, b]] for b, w in law.transfers_law)

    p = law.reach**i
    hit = _loss(n*(law.first+i-2*num(env.maker_fee)))*future(n)
    loss = _loss(-num(env.new_cost)*bool(n))*((1-p)*future(0)+p*hit)
    fixed = _bind(env, mode, truth(env), clip, choices)
    rows = _rows(env, mode, fixed)
    if not available and any(r.sold or r.orders[1][1] for r in rows):
        raise ArithmeticError("a disabled sale cannot contribute turnover or a ticket")
    return {"disposal_access": (loss, _risk(rows))}


@lru_cache(maxsize=32)
def _frontier(name, numerator):
    """Change only transfer frequency. Compare frozen conditional moments to a fresh solve."""
    env = additional_markets()[name]
    law = env.customer_demand
    u = Fraction(numerator, 10**8)
    other = replace(env, customer_demand=replace(law, transfers=u))
    moments = {}
    for mode in fw.MODE_NAMES:
        rows = _rows(env, mode, policy(law, env, mode))
        def mix(k):
            return sum(r.weight*sum(r.cash)**k*(u/law.transfers if r.burst else
                       (1-u)/(1-law.transfers)) for r in rows)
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
    markets = additional_markets()
    cases = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]
    reports = [dict(opening=q, burst=b, sold=s) for q in range(3) for b in range(2) for s in range(q+1)]
    sales = [dict(name=name, opening=q, burst=b, i=i, n=n, t=t)
             for name, q, b, t in product(markets, (1, 2), range(2), range(2))
             for i, n in _menu("taker" if t else "mixed", q) if n]
    box = [dict(u4=u, r256=r) for u, r in product((1, 2, 3), (223, 225, 227))]
    access = [dict(name=name, mode=mode, clip=c, i=i, n=n, available=on)
              for name, mode, c, on in product(markets, fw.MODE_NAMES, (1, 2), (False, True))
              for i, n in _menu(mode, c)]
    frontiers = [dict(name=name, numerator=d) for name in markets
                 for d in (0, 15566069, 15566070, 28562214, 28562215, 50000000, 83332452, 83332453, 10**8)]
    checks = ((_verify, cases), (_pressure, reports), (_standalone, sales),
              (_preference, box), (_disposal_access, access), (_frontier, frontiers))
    return {k: entry(k, fn, points) for fn, points in checks for k in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                if action[1]:
                    step = env.customer_demand.dates.index(view.source)
                    ticket, = policy(view, env, mode)
                    for change in (15, 1/16, -1/16):
                        price = ticket.reservation+ticket.side*change
                        altered = replace(ticket, reservation=price)
                        try:
                            fw.ParticipationRound._order(env, mode, step, view, (altered,))
                        except ValueError:
                            continue
                        raise ArithmeticError("accepted a clipped or rounded participation price")
                invalid = (dict(secured=False), dict(pending=(1,)), dict(time=view.time+1),
                           dict(gross=float(view.gross)), dict(mark=0), dict(stock=-1),
                           dict(debit8=-1), dict(touch=None), dict(stock=True), dict(source=-1),
                           dict(sold=3), dict(opening=-1), dict(due=4), dict(debit8=True))
                for damage in invalid:
                    bad = view._replace(**damage)
                    if policy(bad, env, mode):
                        raise ArithmeticError("accepted inconsistent appointment")
                    timing[mode].append((bad, env))
                if view.source == env.customer_demand.dates[0]:
                    for invalid_clip in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid_clip):
                            raise ArithmeticError("invalid opening clip")
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    distribution = "Mass [zᵏ]F(z)ᴺ at k/(8C), k<0 loss, first CDF crossing, fractional ES atom."
    horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew sign as T₃ Θ(N⁻½), excess sign as T₄ Θ(N⁻¹), "
               "outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
    table = {}
    for mode in fw.MODE_NAMES:
        skew = "Negative except on Balanced transfers" if mode == "taker" else "Positive"
        excess = "Positive only on Costly disposal" if mode == "maker" else "Negative"
        flow = "Negative only on Deep passive reach" if mode == "taker" else "Positive"
        gamma = "zero on Costly disposal, negative elsewhere" if mode == "taker" else "negative"
        table[mode] = {
            "Edge rate": ("M/L=(M₀+uΔM)/L.", "Positive Θ(A/L) locally, linear in remaining fee room.", "exact"),
            "Sources of edge": ("E[(J,−2fH,G,−aDq,vξq,0,0,−cT)]/L.",
                                "Spread −Θ(A/L), basis +Θ(A/L), fees −Θ(f/L), mark −Θ(a/L), "
                                "tickets −Θ(c/L), other means zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ((V₀+uV₁+uΔM²)/L) for u≤¾.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ(M/√(LV)), linear in net fee room near break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", excess+", Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.", "Positive Θ(M²/(LV)) near regular break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1, R*>0.", "Positive Θ(M/V) near regular break.", "numeric"),
            "Tail class": ("Finite tickets, transfer and news support.", "Endpoints ±Θ(NA) at baseline.", "exact"),
            "Decision-horizon convexity": ("β=B₁/(2D₂), Γ=B₂/(D₄+D₂²).",
                                            "Locally β positive Θ(1), Γ "+gamma+", Θ(1/A) where nonzero.", "exact"),
            "Relaxation-horizon convexity": ("Independent endpoint draws.", "No positive decay horizon.", "exact"),
            "Inventory": ("Weight Q,Q−R,q by holding seconds over L.",
                          "RMS and bound +Θ(1) locally, zero endpoint relaxation.", "exact"),
            "Capital": ("C=40P, one spot wallet.", "Positive Θ(P) at fixed reserve ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁ₗ)/M, cap holdings at each trade.", "Positive Θ(1) locally.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 at fixed orders, v=1,…,16.", "Zero throughout.", "exact"),
            "Toxicity sensitivity": ("E=−aE[Dq]/M, a=1,…,16.", "Negative Θ(a/M).", "exact"),
            "Flow sensitivity": ("E=uΔM/M, M₀+uΔM>0.", flow+", Θ(u) near zero.", "exact"),
            "Fee sensitivity": ("E=−2f E[H]/M, 8f=0,…,64.", "Negative Θ(f/M).", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), later orders protected.", "Zero inside steps, +Θ(M/Δ) at large Δ.", "exact"),
            "Latency class": ("Supremum of profitable enrolment intervals.", "Unbounded at baseline, min.", "exact"),
            "Time per event": ("One validated receipt lookup.", "Positive Θ(1).", "exact"),
            "Memory": ("Decision and receipt maps, one pending order.", "Positive Θ(1).", "exact"),
            "Offline cost": ("Backward induction over fill histories.", "Positive Θ(1) on the bounded grid.", "exact")}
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
