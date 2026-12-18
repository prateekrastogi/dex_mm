"""H17. Reserve the right to admit a second customer after an interest update."""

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
    return {name: fw.interest_preset(name, gap=g, later_gap=b, activity=x, contact=h,
                                      reach=r, create=w, same=p, adverse=a, news=v, cost=c)
            for name, g, b, x, h, r, w, p, a, v, c in (
                ("Rising margin", 4, 11, 7/8, 3/4, 49/64, 3/4, 3/4, 1, 3, .125),
                ("Reliable contact", 5, 13, 15/16, 15/16, 225/256, 7/8, 3/4, 1, 2, .25),
                ("Volatile close", 3, 11, 15/16, 15/16, 49/64, 7/8, 1/2, 1, 7, .125))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _tables(env, mode, estimates, clip):
    """Score both menus including the value of no first order."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    fee, cost = num(env.maker_fee), num(env.new_cost)
    f8, c8 = int(8*fee), int(8*cost)
    opening, later = {}, {}

    def terminal(q):
        return -a*q-abs(q)*(fee+(mode == "taker"))-cost*bool(q)-RISK*(q*v)**2

    def value(y, stock, wallet, e):
        key = y, stock, wallet, e
        if key not in later:
            wait = terminal(y)
            scores = {-1: wait}
            if law.permits(stock, wallet, y, e, f8, c8, clip):
                for j in law.levels(mode):
                    delta = law.later_gap+j-fee+terminal(y+e)-wait
                    scores[j] = wait-cost+law.hit(j, r)*delta
            later[key] = scores
        return max(later[key].values())

    for start in (8, 10):
        actions = [(-1, 0)]
        actions.extend((i, n) for i in law.levels(mode) for n in range(1, clip+1)
                       if law.permits(start, 8*law.wallet, 0, n, f8, c8, clip))
        opening[start] = {}
        for action in actions:
            score = 0
            for y, stock, wallet, mass in law.receipts(start, action, f8, c8, r):
                follow = (law.same*value(y, stock, wallet, 1)
                          +(1-law.same)*value(y, stock, wallet, -1))
                score += mass*(Fraction(wallet, 8)-law.wallet+follow)
            opening[start][action] = score
    return opening, later


def _bind(env, mode, estimates, clip, opening, later):
    """Index only reports consistent with actual dispatch and the physical market."""
    law = env.customer_demand
    f8, c8 = int(8*env.maker_fee), int(8*env.new_cost)
    opening = {start: opening[start] for start, _ in law.openings()}
    second, final = {}, set()
    for start, action in opening.items():
        for y, stock, wallet, mass in law.receipts(start, action, f8, c8, law.reach):
            if not mass:
                continue
            for e, _ in law.directions():
                j = later[y, stock, wallet, e]
                second[start, stock, y, wallet, e] = j
                for _, left, q, paid, _ in law.settled(stock, y, wallet, e, j, f8, c8):
                    final.add((start, left, q, paid, e))
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          opening=MappingProxyType(opening), second=MappingProxyType(second),
                          final=frozenset(final))


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    fw.InterestRound().states(env)
    opening, later = _tables(env, mode, estimates, clip)
    return _bind(env, mode, estimates, clip,
                 {z: max(row, key=row.get) for z, row in opening.items()},
                 {key: max(row, key=row.get) for key, row in later.items()})


def policy(state, env, mode, *, clip=2, estimates=None):
    if not isinstance(env, fw.Market):
        return ()
    law = env.customer_demand
    if (not isinstance(law, fw.InterestSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        # Physical moves are already whole ticks on the market. Normalize outside forecasts.
        belief = truth(env) if estimates is None else fw.execution_estimates(estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, opening, second, final):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip)
    if (type(state) is not fw.InterestWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending or type(state.touch) is not fw.Touch
            or type(state.contracts) is not int or not 7 <= state.contracts <= 12
            or type(state.position) is not int or not -clip <= state.position <= clip):
        return ()
    for field in state[:10]:
        if type(field) is not int or field.bit_length() > 53:
            return ()
    if (not 0 <= state.source < 2**53-PERIOD
            or state.source % PERIOD not in law.dates or state.time != state.source+12
            or state.side not in (-1, 1) or state.relative not in (-1, 1)):
        return ()
    stage = law.dates.index(state.source % PERIOD)
    if type(state.omitted) is not bool or state.omitted and stage != 2:
        return ()
    d, e, start = state.side, state.relative, state.opening
    z, q, wallet = state.contracts, d*state.position, state.equity8
    if (state.effective != state.source-law.dates[stage]+law.dates[min(1, stage)]
            or stage != 2 and state.mark != PAR):
        return ()
    side = d*e
    if stage == 0:
        if z != start or start not in opening or q or wallet != 8*law.wallet or e != 1:
            return ()
        i, size = opening[start]
        limit = PAR-side*(law.gap+i)
    elif stage == 1:
        j = second.get((start, z, q, wallet, e), -1)
        if j < 0:
            return ()
        size = 1
        limit = PAR-side*(law.later_gap+j)
    else:
        move = state.mark-PAR
        if not q or abs(d*move+env.informed_move) != env.news_move:
            return ()
        receipt = start, z, q, wallet-8*d*q*move, e
        if state.omitted:
            # No second fee, fill or count change. Match the funded first receipt.
            if second.get(receipt, -1) < 0:
                return ()
        elif receipt not in final:
            return ()
        side = -1 if state.position > 0 else 1
        size = abs(q)
        limit = state.mark+side*int(mode == "taker")
    if not size or state.touch != law.touch(stage, d*e, state.mark):
        return ()
    return (fw.QuoteIntent(side, limit+side*env.maker_fee, size, reduce_only=side*state.position < 0,
                           good_through=state.source+55),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.InterestRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.InterestRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _score(rows, v):
    return sum(r.weight*(sum(r.cash)-RISK*(r.residual*v)**2) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.InterestSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use whole interest calendars")
    d = algorithm(env.customer_demand, env, mode)
    rows = fw.InterestRound().visits(env, mode, d)
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.InterestSession)
    if active:
        model = fw.InterestRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No enrollment or outstanding orders, flat throughout"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        cap = env.grid.units(2)
        capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state="flat at par before the first aggregate interest report" if active else "flat, idle",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/960 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=617051)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _flow(law, rows):
    """Factor out the two independent appearance trials, retaining reach on a hit."""
    b0 = b1 = b2 = 0
    for row in rows:
        w = row.weight*sum(row.cash)
        a, b = 1, 0
        for level, size in ((row.first[0], row.filled), (row.second, row.served)):
            t = law.hit(level, law.reach)
            x, y = (0, 1/law.activity) if size else (1/(1-t), -t/law.activity/(1-t))
            b2 += w*b*y
            a, b = a*x, a*y+b*x
        b0 += w*a
        b1 += w*b
    return b0, b1, b2


def _loadings(rows):
    return tuple(sum(row.weight*measure(row) for row in rows) for measure in
                 (lambda r: r.residual, lambda r: r.filled+r.served+abs(r.residual),
                  lambda r: bool(r.first[1])+(r.second >= 0)+bool(r.residual)))


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.InterestSession):
        cells = {"Time per event": "1 eligibility check, 0 orders",
                 "Memory": "0 interest tables or live orders", "Offline cost": "0 interest solves"}
        cells.update({k: "No dated margin service, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    cells = {"Time per event": "1 dated report, ≤1 order",
             "Memory": "≤2 opening, ≤12 continuation and ≤24 final keys",
             "Offline cost": "≤14 openings × 3 receipts × 2 sides × ≤4 choices, bind supported reports"}
    plan = algorithm(law, env, mode)
    one = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    small = _summary(_rows(env, mode, one))[0]
    rows = _rows(env, mode, plan)
    m = _summary(rows)[0]
    R, Q, _ = _loadings(rows)
    f, a, x = num(env.maker_fee), env.informed_move, law.activity
    b0, b1, b2 = _flow(law, rows)
    if float(m/PERIOD) != profile["edge"] or m != b0+x*(b1+x*b2):
        raise ArithmeticError("customer edge mismatch")
    if not b0 < 0 < b0+b1+b2 or min(b1, b1+2*b2) <= 0:
        raise ArithmeticError("need separate contact intervals for this law")
    threshold = -2*b0/(b1+math.sqrt(b1*b1-4*b0*b2))
    fmt = lambda z: fw.number(float(z))
    elastic = lambda z: fmt(z/m) if m else "undefined"

    def wins(slope, now, low, high, scale=1):
        grid = [k for k in range(low, high+1) if m-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    cells.update({
        "Capacity": "one lot "+fmt(small/PERIOD)+"/s, E="+elastic(2*(m-small))
                    +", best limit "+("1" if small > m else "2" if m > small else "1 and 2"),
        "Volatility sensitivity": "E=0, positive ticks 1–32",
        "Toxicity sensitivity": "E="+elastic(-a*R)+", positive ticks "+wins(R, a, 1, 32),
        "Flow sensitivity": "E="+elastic(x*(b1+2*b2*x))+", positive above "+fmt(threshold)+" through 1",
        "Fee sensitivity": "E="+elastic(-f*Q)+", positive eighths "+wins(Q, f, 0, 128, 8),
        "Interval sensitivity": "E=0 inside hourly steps, negative jumps, no finite break",
        "Latency class": "min, unbounded spacing with both callbacks reserved"})
    return cells


def _kernel(env, mode, algorithm):
    model = fw.InterestRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _residuals(env, mode, estimates, clip, plan):
    """Rebuild action values from final cash and the three possible initial fractions."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    fee, c = num(env.maker_fee), num(env.new_cost)
    first, later = _tables(env, mode, estimates, clip)
    levels = {"maker": (1, 2), "mixed": (0, 1, 2), "taker": (0,)}[mode]
    hit = {-1: 0, 0: law.activity, 1: law.activity*law.contact, 2: law.activity*law.contact*r}

    def end(u):
        absolute = abs(u)
        gross = sum((v*sign-a)*u for sign in (-1, 1))/2
        return gross-absolute*(fee+int(mode == "taker"))-c*bool(u)-RISK*u*u*v*v

    for (y, stock, wallet, e), scores in later.items():
        cap = min(clip, 1 if stock > 10 else 2)
        if set(scores) != ({-1, *levels} if abs(y+e) <= cap else {-1}):
            raise ArithmeticError("incorrect set of funded continuations")
        for j, val in scores.items():
            expected = (1-hit[j])*end(y)+hit[j]*(law.later_gap+j-fee+end(y+e))-c*(j >= 0)
            yield abs(expected-val)
    choices = plan.keywords["opening"]
    possible = {z for z, p in ((8, 1-law.high), (10, law.high)) if p}
    if set(choices) != possible:
        raise ArithmeticError("opening plan contradicts the prior")
    for start, scores in first.items():
        if set(scores) != {(-1, 0)}.union(product(levels, range(1, clip+1))):
            raise ArithmeticError("incomplete first menu")
        if start in choices:
            yield max(scores.values())-scores[choices[start]]
        for (i, n), val in scores.items():
            total = -c*bool(n)
            for y, z, p in ((0, start, 1-hit[i]), (n, start, hit[i]*(1-law.create)),
                            (n, start+n, hit[i]*law.create)):
                gain = y*(law.gap+i-fee)
                wallet = 8*(law.wallet+gain-c*bool(n))
                for e, mass in ((1, law.same), (-1, 1-law.same)):
                    node = later[y, z, wallet, e]
                    total += p*mass*(gain+max(node.values()))
                    if (i, n) == choices.get(start) and p and mass:
                        order = plan.keywords["second"][start, z, y, wallet, e]
                        yield max(node.values())-node[order]
            yield abs(val-total)


def _best(law, first):
    return (1-law.high)*max(first[8].values())+law.high*max(first[10].values())


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    plan = algorithm(law, env, mode)
    fee, c = num(env.maker_fee), num(env.new_cost)
    for clip in (1, 2):
        current = plan if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "every admission "+str(clip), max(_residuals(env, mode, estimates, clip, current)), 0
        rows = _rows(env, mode, current)
        for row in rows:
            i, n = row.first
            y, j, k, q, d = row.filled, row.second, row.served, row.residual, row.side
            early = PAR-d*(law.gap+i)
            late = PAR-d*row.relative*(law.later_gap+j)
            total = -d*y*early-d*row.relative*k*late+d*q*(PAR+row.move)
            total -= fee*(y+k+abs(q))+abs(q)*(mode == "taker")
            total -= c*(bool(n)+(j >= 0)+bool(q))
            if total != sum(row.cash) or abs(q) > clip or y > clip:
                raise ArithmeticError("execution or margin settlement disagreement")
        yield "reserve "+str(clip), max(0, 720*Fraction(777, 4)+law.wallet-law.capital), 0
        if tuple(estimates) == truth(env):
            optimum = _best(law, _tables(env, mode, estimates, clip)[0])
            yield "admission optimum "+str(clip), abs(optimum-_score(rows, env.news_move)), 0
    _, k = _kernel(env, mode, plan)
    rates = k.cumulants()
    target = _summary(rows)
    yield "cash cumulants", max(abs(float(x/PERIOD)-y) for x, y in zip(target, rates)), 0
    size = max(float(abs(sum(r.cash))) for r in rows)
    ref = fw.check_cauchy_derivatives(k, (.16/size, .24/size))
    yield "relative two radii", float(np.max(np.abs(ref-rates)/np.abs(rates))), 1.e-6
    yield "boundary redraw", abs(k.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    a, v = env.informed_move, env.news_move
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
        optimum = _best(law, _tables(env, mode, truth(env), clip)[0])
        tests[f"score{clip}"] = optimum, _score(_rows(env, mode, candidate), v)
    R, Q, J = _loadings(rows)
    f, c = num(env.maker_fee), num(env.new_cost)
    volume = sum(row.weight*(row.filled+row.served) for row in rows)
    basis = sum(row.weight*((law.gap-law.later_gap)*row.filled) for row in rows)
    basis += (law.later_gap+Fraction(3, 2))*volume
    expected = (m-basis+Q*f+a*R+c*J, -Q*f, basis, -a*R, 0, 0, 0, -c*J)
    for i, key in enumerate(fw.InterestRound.channels):
        tests[key] = expected[i], sum(r.weight*r.cash[i] for r in rows)
    times = fw.InterestRound().timing(env, mode, plan)["calendar_inventory"]
    end = 2724 if mode == "taker" else 2754
    total = 0
    for row in rows:
        start = 624 if row.first[0] == 0 else 654
        later = 1584 if row.second == 0 else 1614
        total += row.weight*((end-start)*row.filled**2
                             +(end-later)*row.served*(1+2*row.relative*row.filled))
    tests["residence"] = total/PERIOD, sum(p*q*q for q, p in times.items())
    tests["redraw"] = 0, k.relaxation()
    tests["slope"] = 0, sum(r.weight*r.move*sum(r.cash) for r in rows)/(2*(a*a+v*v))
    tests["curvature"] = (-2*a*v*v*R/(2*(a*a+v*v)**2+4*a*a*v*v),
                          fw.joint_convexity(k, PERIOD, "stationary")["gamma"])

    def changed(da=0, dv=0, df=0, x=law.activity):
        other = fw.interest_preset(name, news=v+dv, adverse=a+da, fee=float(f+df), cost=float(c),
                                   **vars(replace(law, activity=x)))
        second = {(y, z, wallet-8*y*df, e): j
                  for (_, z, y, wallet, e), j in plan.keywords["second"].items()}
        fixed = _bind(other, mode, truth(env), 2, dict(plan.keywords["opening"]), second)
        return _summary(_rows(other, mode, fixed))[0]

    tests["toxicity"] = m-R, changed(da=1)
    tests["volatility"] = m, changed(dv=1)
    tests["fee_axis"] = m-Q/8, changed(df=Fraction(1, 8))
    b0, b1, b2 = _flow(law, rows)
    for i, x in enumerate((0, Fraction(1, 2), 1, law.activity)):
        tests[f"activity{i}"] = b0+x*(b1+x*b2), changed(x=x)
    return tests



@lru_cache(maxsize=9)
def _preference(high, create, same):
    base = additional_markets()["Rising margin"]
    law = replace(base.customer_demand, high=Fraction(high, 4),
                  create=Fraction(create, 8), same=Fraction(same, 8))
    env = replace(base, customer_demand=law)
    est = truth(env)
    first, later = _tables(env, "mixed", est, 2)
    follow = {key: max(row, key=row.get) for key, row in later.items()}

    def paid(early):
        plan = _bind(env, "mixed", est, 2, early, follow)
        return _score(_rows(env, "mixed", plan), env.news_move)

    fixed = paid({8: (1, 1), 10: (2, 2)})
    blind = {a: paid({8: a, 10: a}) for a in first[8]}
    if fixed <= max(0, *blind.values()):
        raise ArithmeticError("lost the strict information advantage")
    pooled = max((1-law.high)*first[8][a]+law.high*first[10][a] for a in first[8])
    known = (1-law.high)*first[8][1, 1]+law.high*first[10][2, 2]
    wallet = 8*(law.wallet+law.gap+1)-int(8*(env.new_cost+env.maker_fee))
    option = later[1, 9, wallet, 1]
    extra = max(option.values())-option[-1]
    loss = max(abs(first[8][i, n]-first[10][i, n]-
                   (law.hit(i, law.reach)*law.create*law.same*extra if n == 1 else 0))
               for i, n in first[8])
    return {"informed": (known, fixed), "advantage": (known-pooled, fixed-max(blind.values())),
            "lostoption": (0, loss)}


def _margin(stock):
    law = additional_markets()["Rising margin"].customer_demand
    rate = Fraction(3+2*min(6, max(0, stock-10)), 15)
    minimum = math.ceil(16*PAR*rate)+2
    return {"schedule": (rate, law.initial(stock, PAR)),
            "admitted": (1, int(law.permits(stock, minimum, 1, 1, 1, 1, 2))),
            "rejected": (0, int(law.permits(stock, minimum-1, 1, 1, 1, 1, 2)))}


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    box = [dict(high=u, create=w, same=p) for u, w, p in product((1, 3), (5, 7), (5, 7))]
    box.append(dict(high=2, create=6, same=6))
    tests = ((_verify, cases), (_preference, box), (_margin, [dict(stock=z) for z in range(8, 18)]))
    return {key: entry(key, fn, points) for fn, points in tests for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    # Conditional values exist for both directions and counts even at the
    # endpoints. Only positive-probability histories can authorize a ticket.
    for market in extra.values():
        for high, same in product((0, 1), repeat=2):
            law = replace(market.customer_demand, high=high, same=same)
            trial = replace(market, customer_demand=law)
            keys = policy(law, trial, "mixed").keywords
            if (set(keys["opening"]) != {8+2*high}
                    or any(k[0] != 8+2*high or k[-1] != 2*same-1
                           for stage in ("second", "final") for k in keys[stage])):
                raise ArithmeticError("unreachable interest or direction in the live plan")
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                for bad in (view._replace(secured=False), view._replace(pending=(1,)),
                            view._replace(time=view.time+1), view._replace(position=3),
                            view._replace(effective=view.effective-1), view._replace(equity8=-1),
                            view._replace(contracts=17), view._replace(touch=None)):
                    if policy(bad, env, mode):
                        raise ArithmeticError("unauthorized customer instruction")
                    timing[mode].append((bad, env))
                if view.source == env.customer_demand.dates[0]:
                    for invalid in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid):
                            raise ArithmeticError("invalid admission limit")
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    market = extra["Reliable contact"]
    law = market.customer_demand
    plan = robust_policy(market, "mixed", market.kappa/2, 2, 1)
    terminal = fw.InterestWindow(2700, 2712, 1560, 8, 9, 1, 1, 1, 32797, 8189,
                                 law.touch(2, 1, 8189), secured=True, omitted=True)
    # The sent miss paid two eighths. Both histories still require one sale.
    miss = terminal._replace(equity8=32795, omitted=False)
    for case in (terminal, miss):
        timing["mixed"].append((case, market))
        sale = plan(case, market, "mixed")
        if fw.InterestRound._order(market, "mixed", 2, case, sale) != (0, 1):
            raise ArithmeticError("failed to close one lot on the reconciled account")
        if plan(case._replace(omitted=not case.omitted), market, "mixed"):
            raise ArithmeticError("unreconciled second charge")
    if plan(terminal._replace(omitted=1), market, "mixed"):
        raise ArithmeticError("unconfirmed local omission")

    market = extra["Volatile close"]
    law = market.customer_demand
    sale = fw.InterestWindow(1560, 1572, 1560, 10, 11, 1, -1, 1, 32806, PAR,
                             law.touch(1, -1, PAR), secured=True)
    v, a = np.float32(9.591663), np.float32(1.0219433)
    for value, level in ((v, 1), (float(v), 0), (v, 1)):
        result = policy(sale, market, "mixed", estimates=(market.kappa, value, 1))
        if fw.InterestRound._order(market, "mixed", 1, sale, result) != (level, 1):
            raise ArithmeticError("wrong reduction at the volatility switch")
    for value, expected in ((a, (2, 2)), (float(a), (-1, 0)), (a, (2, 2))):
        plan = robust_policy(market, "mixed", market.kappa, 7, value)
        if plan.keywords["opening"][10] != expected:
            raise ArithmeticError("wrong opening at the markdown switch")
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)



def definitions():
    distribution = "Mass at k/(8C) is [zᵏ]F(z)ᴺ. Use k<0, first CDF crossings and a split ES atom."
    table = {}
    for mode in fw.MODE_NAMES:
        skew = {"maker": "Negative only on Reliable contact", "taker": "Negative",
                "mixed": "Positive only on Rising margin"}[mode]
        kurt = "Positive only on Reliable contact" if mode == "taker" else "Negative"
        spread = {"taker": "negative", "maker": "positive only on Reliable contact",
                  "mixed": "positive on Reliable contact and on Volatile close below x=304/441, negative elsewhere except at the zero"}[mode]
        variance = {"maker": "Θ(1/L) on Volatile close, Θ(x/L) elsewhere",
                    "mixed": "Θ(x/L)", "taker": "Θ(1/L)"}[mode]
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew "+skew.lower()+" Θ(N⁻½), excess "
                   +kurt.lower()+" Θ(N⁻¹), outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), "
                   "−log loss +Θ(NLι).")
        table[mode] = {
            "Edge rate": ("M/L=(b₀+b₁x+b₂x²)/L.", "Positive Θ((x−x*)M′(x*)/L) near break.", "exact"),
            "Sources of edge": ("E[((i−1.5)y+(j−1.5)k−t|q|,−fD,(g+1.5)y+(b+1.5)k,−aq,vξq,0,0,−cJ)]/L.",
                                "Spread "+spread+" Θ(x/L), basis +Θ(x/L), fees −Θ(fx/L), "
                                "response −Θ(ax/L), messages −Θ(c/L), rest zero.", "exact"),
            "Variance rate": ("V/L.", "Positive "+variance+" as x→0.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)M′(x*)/√(LV)) near break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", kurt+", Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1, R*>0.", "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Finite gain and mark support.", "Endpoints ±Θ(N) with paid orders.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2av²R/(2(a²+v²)²+4a²v²).",
                                            "Zero slope, negative curvature Θ(x).", "exact"),
            "Relaxation-horizon convexity": ("Independent terminal redraw.",
                                              "No positive decay horizon.", "exact"),
            "Inventory": ("Residence seconds at each position divided by L.",
                          "Positive RMS Θ(√x), bound Θ(1), zero boundary relaxation.", "exact"),
            "Capital": ("C=20P in service including P/2 active. Idle reserve covers two initial lots.",
                        "Positive Θ(P) at fixed reserve ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M on changing the absolute cap.", "Positive Θ(1) locally.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 for fixed choices at v=1,…,32.", "Zero across the grid.", "exact"),
            "Toxicity sensitivity": ("E=−aR/M on a=1,…,32.", "Negative Θ(aR/M).", "exact"),
            "Flow sensitivity": ("E=x(b₁+2xb₂)/M, x*=−2b₀/(b₁+√(b₁²−4b₀b₂)).",
                                 "Positive Θ(x/(x−x*)) near break.", "exact"),
            "Fee sensitivity": ("E=−f E[D]/M on 8f=0,…,128.", "Negative Θ(f E[D]/M).", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), protect both later callbacks.",
                                     "Zero between jumps, rate +Θ(M/Δ) for large Δ.", "exact"),
            "Latency class": ("Supremum of opening intervals with positive cash rate.",
                              "Unbounded for profitable plans, min.", "exact"),
            "Time per event": ("Match a dated receipt and send at most one order.", "Positive Θ(1).", "exact"),
            "Memory": ("Tables of first and second orders and funded closes.", "Positive Θ(1).", "exact"),
            "Offline cost": ("Compare every opening and feasible second ticket.",
                             "Positive Θ(1) on bounded grids.", "exact")}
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
