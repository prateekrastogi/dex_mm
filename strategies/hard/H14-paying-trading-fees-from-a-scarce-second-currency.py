"""H14. Price two spot bids and a replenishment order in the fee currency."""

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
SKIP = (0, 0, 0)


def additional_markets():
    return {name: fw.fee_wallet_preset(name, first_gap=g, last_gap=j, activity=x, contact=h,
                                      reach=r, cheap=u, refill=b, adverse=a, news=v, cost=c)
            for name, g, j, x, h, r, u, b, a, v, c in (
                ("Balanced fees", 9, 9, 5/8, 5/8, 25/64, 1/4, 3/4, 2, 2, 1/8),
                ("Costly second fee", 14, 9, 15/16, 7/8, 225/256, 1/2, 3/4, 3, 2, 1/8),
                ("Scarce refill", 11, 13, 15/16, 1/2, 49/64, 3/4, 3/4, 3, 4, 1/4))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _menu(mode, clip, d):
    levels = range(int(mode == "maker"), 1 if mode == "taker" else 3)
    for i, n in product(levels, range(1, clip+1)):
        yield i, n, 0
        if n <= d:
            yield i, n, 1


def _values(env, mode, estimates, clip, *, blind=False):
    """Cash-equivalent score in excess of the current A mark. D is carried at cost on restoration."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    c = num(env.new_cost)
    t = int(mode == "taker")

    def finish(q, d):
        return -q*(a+t)-RISK*(q*v)**2-(4+t)*(2-d)-c*(bool(q)+(d < 2))

    def bids(stage, q, d, continuation):
        gap = law.first_gap if stage == 0 else law.last_gap
        base = continuation(q, d)
        values = {SKIP: base}
        for i, n, k in _menu(mode, clip, d):
            net = gap+i-(0 if k else law.charge(env, stage, False))
            marginal = n*net+continuation(q+n, d-k*n)-base
            values[i, n, k] = base+law.hit(i, r)*marginal-c
        return values

    last, mid, after = {}, {}, {}
    for q, d in product(range(clip+1), range(3)):
        last[q, d] = bids(2, q, d, finish)
    for q, d in last:
        base = max(last[q, d].values())
        for low in (2, 5):
            price = 5-3*law.cheap if blind else low
            row = mid[q, d, low] = {0: base}
            if d < 2:
                gain = max(last[q, d+1].values())-base-price
                if mode != "taker":
                    row[1] = base+law.refill*gain-c
                if mode != "maker":
                    row[2] = base+gain-1-c
        after[q, d] = law.cheap*max(mid[q, d, 2].values())+(1-law.cheap)*max(mid[q, d, 5].values())
    return bids(0, 0, 2, lambda q, d: after[q, d]), mid, last


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip, blind=False):
    fw.FeeWalletRound().states(env)
    start, mid, last = _values(env, mode, estimates, clip, blind=blind)

    def choose(rows):
        return MappingProxyType({k: max(v, key=v.get) for k, v in rows.items()})

    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip, blind=blind,
                          opening=max(start, key=start.get), mid=choose(mid), last=choose(last))


def policy(state, env, mode, *, clip=2, estimates=None):
    law = env.customer_demand
    if (not isinstance(law, fw.FeeWalletSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, blind, opening, mid, last):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip, blind)
    if (type(state) is not fw.WalletWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending or type(state.touch) is not fw.Touch
            or any(type(k) is not int or k.bit_length() > 53 for k in
                   (state.source, state.mark, state.stock, state.tokens, state.first,
                    state.low, state.bought, state.last))
            or not 0 <= state.source < 2**53-PERIOD or state.source % PERIOD not in law.dates
            or type(state.time) not in (float, int) or state.time != state.source+12):
        return ()
    stage = law.dates.index(state.source % PERIOD)
    y, low, e, z = state.first, state.low, state.bought, state.last
    if (stage == 0 and (y or low) or stage > 0 and low not in (2, 5)
            or stage < 2 and e or stage < 3 and z
            or state.stock != (0 if stage == 4 else y+z)
            or stage < 3 and state.mark != law.par
            or stage >= 3 and abs(state.mark-law.par+env.informed_move) != env.news_move):
        return ()
    omitted = state.omitted
    if type(omitted) is not str or omitted not in ("", "conversion", "second_bid"):
        return ()
    if omitted and (stage < 3 or not y or z):
        return ()
    if stage and (y not in law.fills(opening) or law.cheap == (0 if low == 2 else 1)):
        return ()
    d = 2-opening[2]*y
    role = mid[y, d, low] if stage else 0
    if omitted == "conversion":
        if not role or e:
            return ()
    elif stage >= 2 and (e not in (0, 1) or law.conversion(role) == 1-e):
        return ()
    later = last[y, d+e]
    if omitted:
        # After a proved local omission the second bid never reached the venue.
        if omitted == "second_bid" and not later[1]:
            return ()
        later = SKIP
    if (state.tokens != d+e-later[2]*z or stage >= 3 and z not in law.fills(later)
            or state.touch != law.touch(stage, low, state.mark)):
        return ()
    token = False
    side = -1 if stage == 3 else 1
    if stage in (0, 2):
        i, size, k = later if stage else opening
        token = bool(k)
        limit = state.touch.ask-i
    elif stage == 1:
        size, limit = int(bool(role)), low+role-1
    elif stage == 3:
        size, limit = state.stock, state.mark-int(mode == "taker")
    else:
        size, limit = 2-state.tokens, 4+int(mode == "taker")
    if not size:
        return ()
    price = limit+law.charge(env, stage, token)
    ticket = fw.QuoteIntent(side, price, size, good_through=state.source+55)
    return (fw.WalletOrder(token, ticket),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.FeeWalletRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.FeeWalletRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _score(rows, v):
    return sum(r.weight*(sum(r.cash)-RISK*((r.first+r.last)*v)**2) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.FeeWalletSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use complete settlement cycles")
    rows = _rows(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.FeeWalletSession)
    if active:
        model = fw.FeeWalletRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No fee-token service. Unenrolled account holds only cash."),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = fw.FeeWalletSession.capital
    trial = dict(initial=0, starting_state="at par, zero stock, two fee units" if active else "cash only",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=614051)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _kernel(env, mode, algorithm):
    model = fw.FeeWalletRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _intervene(env, mode, plan, *, activity=None, da=0, dv=0, df=0):
    law = env.customer_demand
    if activity is not None:
        law = replace(law, activity=activity)
    physical = fw.fee_wallet_preset(env.name, adverse=env.informed_move+da, news=env.news_move+dv,
                                    fee=float(num(env.maker_fee)+df), cost=env.new_cost, **vars(law))
    fixed = fw.bind_policy(_dispatch, **dict(plan.keywords, expected=(physical, mode)))
    return sum(r.weight*sum(r.cash) for r in _rows(physical, mode, fixed))


def _flow(env, mode, plan):
    y0, ym, y1 = (_intervene(env, mode, plan, activity=x) for x in (0, Fraction(1, 2), 1))
    quadratic = 2*(y1+y0-2*ym)
    return y0, y1-y0-quadratic, quadratic


def _loadings(rows):
    q = sum(r.weight*(r.first+r.last) for r in rows)
    f = sum(r.weight*(r.first*(1-r.opening[2])+Fraction(3, 2)*r.last*(1-r.closing[2]))
            for r in rows)
    return q, f


def supplement(env, mode, algorithm, profile):
    cells = {"Time per event": "1 eligibility check, 0 orders",
             "Memory": "0 wallet tables or live orders", "Offline cost": "0 wallet solves"}
    law = env.customer_demand
    if not isinstance(law, fw.FeeWalletSession):
        cells.update({k: "No wallet service, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    plan = algorithm(law, env, mode)
    cells.update({"Time per event": "≤2 customer fill checks, ≤2 decision lookups, ≤1 ticket",
                  "Memory": "one opening, 18 conversions, 9 late bids, one pending ticket",
                  "Offline cost": "≤10 bid tables × 13 actions and ≤18 conversions × 3 actions"})
    small = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    one = _summary(_rows(env, mode, small))[0]
    rows = _rows(env, mode, plan)
    m = _summary(rows)[0]
    if float(m/PERIOD) != profile["edge"]:
        raise ArithmeticError("wallet edge mismatch")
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
    cells.update({
        "Capacity": "one lot "+fmt(one/PERIOD)+"/s, E="+elastic(2*(m-one))
                    +", best limit "+("1" if one > m else "2" if m > one else "1 and 2"),
        "Volatility sensitivity": "E="+elastic(0)+", positive ticks "+("1–32" if m > 0 else "none"),
        "Toxicity sensitivity": "E="+elastic(-a*q)+", positive ticks "+wins(q, a, 1, 32),
        "Flow sensitivity": "E="+elastic(x*(b1+2*b2*x))+", "+activity,
        "Fee sensitivity": "E="+elastic(-f*w)+", positive eighths "+wins(w, f, 0, 128, 8),
        "Interval sensitivity": ("E=0 below one hour, drops at multiples, no break"
                                 if m > 0 else "idle, undefined E"),
        "Latency class": "min, unbounded spacing with reserved service" if m > 0 else "none"})
    return cells


def _residuals(env, mode, plan):
    """Price every deviation in wealth marked at four per D instead of terminal replacement cash."""
    law = env.customer_demand
    r, v, a = _forecast(env, plan.keywords["estimates"])
    c = num(env.new_cost)
    t = int(mode == "taker")
    clip = plan.keywords["clip"]
    opening, mid, last = _values(env, mode, plan.keywords["estimates"], clip)

    def final(q, d):
        return -a*q-t*(q+2-d)-c*(bool(q)+(d < 2))-RISK*(q*v)**2

    def deviations(stage, q, d, table, future):
        gap = law.first_gap if stage == 0 else law.last_gap
        assert len(table) == 1+(2 if mode == "maker" else 1 if t else 3)*(clip+min(clip, d))
        for (i, n, k), value in table.items():
            p = (1, law.contact, law.contact*r)[i]*law.activity if n else 0
            proceeds = n*(gap+i-law.charge(env, stage, k))
            alt = (1-p)*future(q, d)+p*(proceeds+future(q+n, d-k*n))-c*bool(n)
            yield abs(alt-(value+4*(2-d)))

    for (q, d), table in last.items():
        yield from deviations(2, q, d, table, final)
        yield max(table.values())-table[plan.keywords["last"][q, d]]

    def later(q, d):
        return max(last[q, d].values())+4*(2-d)

    for (q, d, low), table in mid.items():
        for role, value in table.items():
            prob = law.conversion(role)
            if role:
                gain = later(q, d+1)+4-low-(role == 2)
                alt = prob*gain+(1-prob)*later(q, d)-c
            else:
                alt = later(q, d)
            yield abs(alt-(value+4*(2-d)))
        yield max(table.values())-table[plan.keywords["mid"][q, d, low]]

    def before(q, d):
        return sum(p*max(mid[q, d, l].values()) for l, p in ((2, law.cheap), (5, 1-law.cheap)))+4*(2-d)

    yield from deviations(0, 0, 2, opening, before)
    yield max(opening.values())-opening[plan.keywords["opening"]]


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    first = algorithm(law, env, mode)
    for clip in (1, 2):
        plan = first if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "marked alternatives "+str(clip), max(_residuals(env, mode, plan)), 0
        rows = _rows(env, mode, plan)
        for row in rows:
            i, n, k = row.opening
            j, m, s = row.closing
            y, z, e = row.first, row.last, row.bought
            f = num(env.maker_fee)
            initial = law.capital-8
            t = int(mode == "taker")
            wallet = initial-y*(law.par-law.first_gap-i+(1-k)*f)
            wallet -= e*(row.low+int(row.role == 2))
            wallet -= z*(law.par-law.last_gap-j+(1-s)*3*f/2)
            if wallet < 5*env.new_cost+10 or not 0 <= k*y-e <= 2-s*z:
                raise ArithmeticError("unfunded ticket")
            wallet += (y+z)*(law.par+row.move-t)
            wallet -= (k*y+s*z-e)*(4+t)
            wallet -= num(env.new_cost)*(bool(n)+bool(row.role)+bool(m)+bool(y+z)+bool(row.missing))
            if wallet-initial != sum(row.cash) or row.missing != k*y+s*z-e:
                raise ArithmeticError("receipt ledger discrepancy")
        if tuple(estimates) == truth(env):
            start = _values(env, mode, estimates, clip)[0]
            yield "cash score "+str(clip), abs(max(start.values())-_score(rows, env.news_move)), 0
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
        tests[f"score{clip}"] = max(start.values()), _score(_rows(env, mode, candidate), env.news_move)
    q, w = _loadings(rows)
    t = int(mode == "taker")
    expected = [0]*8
    stock, tokens = 0, 4*PERIOD
    for row in rows:
        i, n, a = row.opening
        j, b, s = row.closing
        y, z, e, u = row.first, row.last, row.bought, row.missing
        p = row.weight
        parts = ((i-Fraction(3, 2))*y+(j-Fraction(3, 2))*z-e*(row.role == 2)-t*(y+z+u),
                 -4*(u+e)-5*(y*(1-a)+Fraction(3, 2)*z*(1-s)),
                 y*(law.first_gap+Fraction(3, 2))+z*(law.last_gap+Fraction(3, 2))+e*(4-row.low),
                 -(y+z)*env.informed_move, 0, 0, 0,
                 -num(env.new_cost)*(bool(n)+bool(b)+bool(row.role)+bool(y+z)+bool(u)))
        for index, term in enumerate(parts):
            expected[index] += p*term
        t1, tr, t2 = 84+30*bool(i), 684+30*(row.role != 2), 1284+30*bool(j)
        sale, restore = 1914-30*t, 2514-30*t
        stock += p*(y*y*(t2-t1)+(y+z)**2*(sale-t2))
        tokens -= p*((4-(2-a*y)**2)*(tr-t1)+(4-(2-a*y+e)**2)*(t2-tr)
                     +(4-(2-u)**2)*(restore-t2))
    for j, label in enumerate(fw.FeeWalletRound.channels):
        tests[label] = expected[j], sum(r.weight*r.cash[j] for r in rows)
    cal = fw.FeeWalletRound().timing(env, mode, plan)["calendar_inventory"]
    for j, amount in enumerate((stock, tokens)):
        tests[f"residence{j}"] = amount/PERIOD, sum(p*pos[j]**2 for pos, p in cal.items())
    fit = fw.joint_convexity(k, PERIOD, "stationary")
    tests["slope"] = q/2, fit["beta"]
    # Opposite signs of the same shock cancel the even projection exactly.
    tests["curvature"] = 0, sum(r.weight*(sum(r.cash)-m)*(r.move+env.informed_move)**2 for r in rows)
    tests["redraw"] = 0, k.relaxation()
    tests["toxicity"] = m-q, _intervene(env, mode, plan, da=1)
    tests["volatility"] = m, _intervene(env, mode, plan, dv=1)
    tests["fee_axis"] = m-w/8, _intervene(env, mode, plan, df=Fraction(1, 8))
    b0, b1, b2 = _flow(env, mode, plan)
    for i, x in enumerate((Fraction(1, 8), Fraction(1, 4), law.activity, Fraction(7, 8))):
        tests[f"flow{i}"] = b0+x*(b1+x*b2), _intervene(env, mode, plan, activity=x)
    return tests


@lru_cache(maxsize=16)
def _preference(u, b):
    base = additional_markets()["Scarce refill"]
    law = replace(base.customer_demand, cheap=Fraction(u, 64), refill=Fraction(b, 32))
    env = replace(base, customer_demand=law)
    results = {}
    for blind in (False, True):
        name = "prior" if blind else "adaptive"
        plan = _solve(env, "mixed", truth(env), 2, blind)
        rows = _rows(env, "mixed", plan)
        results[name] = (max(_values(env, "mixed", truth(env), 2, blind=blind)[0].values()),
                         _score(rows, env.news_move))
    results["gap"] = tuple(x-y for x, y in zip(results["adaptive"], results["prior"]))
    if min(results["gap"]) <= 0:
        raise ArithmeticError("fee replenishment preference lost")
    return results


@lru_cache(maxsize=8)
def _switch(u):
    base = additional_markets()["Balanced fees"]
    law = replace(base.customer_demand, cheap=Fraction(u, 8192))
    env = replace(base, customer_demand=law)
    plan = policy(law, env, "mixed")
    results = {}
    for k in (0, 1):
        fixed = fw.bind_policy(_dispatch, **dict(plan.keywords, opening=(1, 2, k)))
        rows = _rows(env, "mixed", fixed)
        advantage = Fraction(225, 256)*(law.cheap-Fraction(2053, 8192))
        target = Fraction(20141, 4096)+k*advantage
        results["switch"+str(k)] = target, _score(rows, env.news_move)
    results["best"] = max(x[0] for x in results.values()), _score(_rows(env, "mixed", plan), env.news_move)
    return results


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    box = [dict(u=u, b=b) for u, b in product((47, 48, 56), (23, 24, 25))]
    thresholds = [dict(u=u) for u in (1792, 2048, 2053, 2056, 2304)]
    tests = ((_verify, cases), (_preference, box), (_switch, thresholds))
    return {key: entry(key, fn, points) for fn, points in tests for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    # Under ordinary Scarce refill each receipt can trigger a trade. Changing
    # one probability to certainty rules it out without changing the balances.
    base = extra["Scarce refill"]
    for field, stage, low, y, e in (("activity", 2, 2, 0, 0), ("cheap", 2, 5, 0, 0),
                                   ("refill", 2, 5, 1, 0), ("activity", 3, 2, 1, 1)):
        law = replace(base.customer_demand, **{field: 1})
        certain = replace(base, customer_demand=law)
        src = law.dates[stage]
        mark = law.par+(base.news_move-base.informed_move if stage == 3 else 0)
        report = fw.WalletWindow(src, src+12, mark, law.touch(stage, low, mark),
                                 y, 2-y+e, y, low, e, 0, secured=True)
        if not policy(report, base, "mixed") or policy(report, certain, "mixed"):
            raise ArithmeticError("incorrect support for a fee wallet receipt")
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                for bad in (view._replace(secured=False), view._replace(pending=(1,)),
                            view._replace(time=view.time+1), view._replace(stock=view.stock+1),
                            view._replace(tokens=view.tokens+1), view._replace(first=3),
                            view._replace(bought=1-view.bought), view._replace(touch=None),
                            view._replace(mark=view.mark+1)):
                    if policy(bad, env, mode):
                        raise ArithmeticError("unreconciled wallet instruction")
                    timing[mode].append((bad, env))
                if view.source == env.customer_demand.dates[0]:
                    for invalid in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid):
                            raise ArithmeticError("invalid stock limit")
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    # A near two-lot order at the same price can reserve either cash or D.
    env = extra["Balanced fees"]
    law = env.customer_demand
    start = fw.WalletWindow(60, 72, law.par, law.touch(0, 0, law.par), 0, 2, 0, 0, 0, 0, secured=True)
    short = np.float32(2.001948)
    for a, k in ((short, 0), (float(short), 1), (Fraction(3083, 1540), 0), (short, 0)):
        orders = policy(start, env, "mixed", estimates=(env.kappa, 2, a))
        if fw.FeeWalletRound._order(env, "mixed", 0, start, orders) != (1, 2, k):
            raise ArithmeticError("wrong fee asset at the markout switch")
    if policy(start, env, "mixed", estimates=(env.kappa, True, 2)):
        raise ArithmeticError("Boolean news forecast")
    # A withheld order cannot be recorded as a miss of a certain fill.
    for env, low, omission in ((base, 2, "conversion"),
                               (replace(base, customer_demand=replace(base.customer_demand, activity=1)),
                                5, "second_bid")):
        law = env.customer_demand
        mark = law.par+1
        for stage in (3, 4):
            src = law.dates[stage]
            view = fw.WalletWindow(src, src+12, mark, law.touch(stage, low, mark), int(stage == 3),
                                   1, 1, low, 0, 0, secured=True, omitted=omission)
            orders = policy(view, env, "mixed")
            if fw.FeeWalletRound._order(env, "mixed", stage, view, orders) != 1:
                raise ArithmeticError("missing wallet restoration")
            for bad in (view._replace(omitted=""), view._replace(omitted=True),
                        view._replace(last=1), view._replace(pending=(1,)),
                        view._replace(tokens=2), view._replace(secured=False)):
                if policy(bad, env, "mixed"):
                    raise ArithmeticError("unconfirmed wallet restoration")
                timing["mixed"].append((bad, env))
            timing["mixed"].append((view, env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    table = {}
    for mode in fw.MODE_NAMES:
        skew = "Negative on Costly second fee, positive elsewhere" if mode == "taker" else "Positive"
        spread = {"maker": "negative on Balanced fees, positive elsewhere",
                  "taker": "negative", "mixed": "positive only on Costly second fee"}[mode]
        incidence = {"maker": "Negative", "taker": "Zero", "mixed": "Zero on Scarce refill, negative elsewhere"}[mode]
        distribution = "At k/(8C) take [zᵏ]F(z)ᴺ. Sum k<0, invert CDF and split ES mass."
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew "+skew.lower()+" Θ(N⁻½), "
                   "excess −Θ(N⁻¹), outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), "
                   "−log loss +Θ(NLι).")
        table[mode] = {
            "Edge rate": ("M/L=(B₀+xB₁+x²B₂)/L.", "Positive Θ((x−x*)M′(x*)/L) just above break.", "exact"),
            "Sources of edge": ("E[(U,−Dₚ,H,−aq,vξq,0,0,−cJ)]/L.",
                                "Spread "+spread+" Θ(x/L) locally, fee −Θ(x/L), basis +Θ(x/L), "
                                "adverse −Θ(ax/L), messages −Θ(c/L), others zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(x/L) for rare contact at fixed bills.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)M′(x*)/√(LV)) just above break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Negative Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1 at positive R*.",
                                  "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Finite tickets and bounded revisions.", "Extrema ±Θ(N) over active visits.", "exact"),
            "Decision-horizon convexity": ("β=Q/2, Γ=0 on stationary endpoints.",
                                            "Slope +Θ(x), curvature zero.", "exact"),
            "Relaxation-horizon convexity": ("Independent hourly endpoints.",
                                              "No positive relaxation horizon.", "exact"),
            "Inventory": ("Time between successive fills in (A,D), weighted by probability over L.",
                          "A RMS +Θ(√x), D RMS +Θ(1), bounds Θ(1), boundary relaxation zero.", "exact"),
            "Capital": ("C=8P, including two fee units when enrolled.", "Positive Θ(P) at fixed cover.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M after solving for K=1.", "Positive Θ(1), two lots best.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 for fixed decisions, v=1,…,32.", "Zero across grid.", "exact"),
            "Toxicity sensitivity": ("E=−aQ/M for a=1,…,32.", "Negative Θ(aQ/M).", "exact"),
            "Flow sensitivity": ("E=x(B₁+2xB₂)/M, break at first positive root.",
                                 "Positive Θ(x/(x−x*)) just above break.", "exact"),
            "Fee sensitivity": ("E=−fW/M when 8f=0,…,128. Token bill fixed.",
                                incidence+" with magnitude fW/M.", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)) with booked follow-ups.",
                                     "E zero between jumps, +Θ(M/Δ) at long spacing.", "exact"),
            "Latency class": ("Supremum of profitable opening intervals.",
                              "Unbounded where M>0, min.", "exact"),
            "Time per event": ("Check physical fill and conversion support and read the bound plan.", "Positive Θ(1).", "exact"),
            "Memory": ("One opening, 3(K+1) bids and 6(K+1) refill choices.", "Positive Θ(1).", "exact"),
            "Offline cost": ("Test the eligible bids and conversion roles by backward induction.",
                             "Positive Θ(1) at the fixed caps.", "exact")}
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
