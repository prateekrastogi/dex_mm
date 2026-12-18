"""H13. Price a customer block and one early reduction on a traded premium."""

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
PERIOD = 7200


def additional_markets():
    return {name: fw.premium_preset(name, thin=u, activity=x, contact=h, reach=r,
                                   gap=g, exit_gap=b, adverse=a, news=v, buyer=w, cost=c)
            for name, u, x, h, r, g, b, a, v, w, c in (
                ("Thin sample", .5, 7/8, .5, 49/64, 5, 5, 1, 2, .25, .125),
                ("Early buyer", .5, 7/8, .5, 25/64, 6, 3, 3, 6, .5, .125),
                ("Wide concession", .25, 13/16, 7/8, 9/16, 8, 8, 1, 7, .25, .75))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _continuation(env, mode, forecast, key, j):
    """Score once the complete first sample and signed position are known."""
    _, v, a = forecast
    law = env.customer_demand
    volume, amount, y = key
    cost = num(env.new_cost)
    hit = law.reduction(j)
    score = -cost*(j >= 0)
    for e, prob in ((0, 1-hit), (1, hit)):
        if not prob:
            continue
        q = y-e
        price = law.exit_gap+j
        bill = law.bill(env, ((amount, volume), (-price*e, e)))
        score -= prob*(price*e+q*(bill+a+(mode == "taker"))+RISK*(q*v)**2+cost*bool(q))
    return score


def _report(law, n, i, y):
    return n+y, 96*n-(law.gap+i)*y, y


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    fw.PremiumRound().states(env)
    law = env.customer_demand
    forecast = _forecast(env, estimates)
    opening, early = {}, {}
    for n in (1, 8):
        options = {(0, 0): Fraction(0)}
        for i, y in law.opening(mode, clip)[1:]:
            key = _report(law, n, i, y)
            values = {j: _continuation(env, mode, forecast, key, j) for j in law.reductions(mode)}
            early[key] = max(values, key=values.get)
            gross = (law.gap+i-2*num(env.maker_fee))*y
            options[i, y] = law.admission(i, forecast[0])*(gross+values[early[key]])-num(env.new_cost)
        opening[n] = max(options, key=options.get)
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          opening=MappingProxyType(opening), early=MappingProxyType(early))


def policy(state, env, mode, *, clip=2, estimates=None):
    law = env.customer_demand
    if (not isinstance(law, fw.PremiumSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        plan = _solve(env, mode, belief, clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, opening, early):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip)
    if (type(state) is not fw.PremiumWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending or type(state.touch) is not fw.Touch
            or any(type(k) is not int or k.bit_length() > 53 for k in
                   (state.source, state.side, state.position, state.volume, state.amount, state.mark))
            or not 0 <= state.source < 2**53-PERIOD or state.side not in (-1, 1)
            or type(state.time) not in (float, int) or state.time != state.source+12
            or state.source % PERIOD not in law.dates):
        return ()
    stage = law.dates.index(state.source % PERIOD)
    d, volume, amount = state.side, state.volume, state.amount
    lots = d*state.position
    if (not 0 <= lots <= clip or stage != 2 and state.mark != PAR
            or type(state.settlement) is not tuple or stage != 2 and state.settlement
            or state.touch != law.touch(stage, d, state.mark)):
        return ()
    if stage == 2:
        if (not lots or volume or amount or abs(state.mark-PAR+d*env.informed_move) != env.news_move
                or len(state.settlement) != 3
                or any(type(k) is not int or k.bit_length() > 8 for k in state.settlement)):
            return ()
        n, j, unit32 = state.settlement
    else:
        n = volume-lots
    if n not in (1, 8) or law.thin == (0 if n == 1 else 1):
        return ()
    i, z = opening.get(n, (0, 0))
    if stage == 0:
        if lots or amount != 96*n:
            return ()
        side, qty, limit = d, z, PAR-d*(law.gap+i)
    elif not z or not law.activity or (i and not law.contact):
        return ()
    elif stage == 1:
        if (volume, amount, lots) != _report(law, n, i, z):
            return ()
        j = early.get((volume, amount, lots), -1)
        if j < 0:
            return ()
        side, qty, limit = -d, 1, PAR-d*(law.exit_gap+j)
    else:
        # A positive residual proves the all-or-none opening filled. A verified
        # local omission leaves every lot exposed and the second sample empty.
        e = z-lots
        if e not in (0, 1) or j not in (-1, early.get(_report(law, n, i, z), -1)):
            return ()
        if law.reduction(j) == 1-e or unit32 != 32*law.bill(env, law.sample(n, i, z, j, e)):
            return ()
        side, qty, limit = -d, lots, state.mark-d*int(mode == "taker")
    if not qty:
        return ()
    return (fw.QuoteIntent(side, limit+side*env.maker_fee, qty, reduce_only=bool(stage),
                           good_through=state.source+55),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.PremiumRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.PremiumRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _score(rows, v):
    return sum(r.weight*(sum(r.cash)-RISK*((r.filled-r.reduced)*v)**2) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.PremiumSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use whole pairs of funding periods")
    d = algorithm(env.customer_demand, env, mode)
    rows = fw.PremiumRound().visits(env, mode, d)
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.PremiumSession)
    if active:
        model = fw.PremiumRound()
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
    trial = dict(initial=0, starting_state="flat at par before the first traded premium report" if active else "flat, idle",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/960 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=613051)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _loadings(rows):
    # Expected opening orders, traded lots, exposed lots and submitted tickets.
    return tuple(sum(r.weight*value(r) for r in rows) for value in
                 (lambda r: bool(r.first[1]), lambda r: 2*r.filled,
                  lambda r: r.filled-r.reduced, lambda r: bool(r.first[1])+(r.early >= 0)
                  +int(r.filled > r.reduced)))


def supplement(env, mode, algorithm, profile):
    cells = {}
    law = env.customer_demand
    if not isinstance(law, fw.PremiumSession):
        cells.update({k: "No premium service, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells.update({"Latency class": "none", "Time per event": "1 eligibility check, 0 orders",
                      "Memory": "0 premium tables or live orders", "Offline cost": "0 premium solves"})
        return cells
    plan = algorithm(law, env, mode)
    cells.update({"Time per event": "≤2 decision lookups, ≤1 unit bill, ≤1 order",
                  "Memory": f"2 openings, {len(plan.keywords['early'])} reductions, 1 settlement receipt",
                  "Offline cost": "≤12 filled openings × ≤3 reductions × ≤2 outcomes"})
    small = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    one = _summary(_rows(env, mode, small))[0]
    rows = _rows(env, mode, plan)
    m = _summary(rows)[0]
    if float(m/PERIOD) != profile["edge"]:
        raise ArithmeticError("traded premium edge mismatch")
    B, Q, R, _ = _loadings(rows)
    f, a, x, c = num(env.maker_fee), env.informed_move, law.activity, num(env.new_cost)
    fmt = lambda z: fw.number(float(z))
    elastic = lambda z: fmt(z/m) if m else "undefined"

    def wins(slope, now, low, high, scale=1):
        grid = [k for k in range(low, high+1) if m-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    H = (m+c*B)/x if x else 0
    activity = "positive above "+fmt(c*B/H)+" through 1" if H > c*B else "no positive region"
    cells.update({
        "Capacity": "one lot "+fmt(one/PERIOD)+"/s, E="+elastic(2*(m-one))
                    +", best limit "+("1" if one > m else "2" if m > one else "1 and 2"),
        "Volatility sensitivity": "E="+elastic(0)+", positive ticks "+("1–32" if m > 0 else "none"),
        "Toxicity sensitivity": "E="+elastic(-a*R)+", positive ticks "+wins(R, a, 1, 32),
        "Flow sensitivity": "E="+elastic(m+c*B)+", "+activity,
        "Fee sensitivity": "E="+elastic(-f*Q)+", positive eighths "+wins(Q, f, 0, 128, 8),
        "Interval sensitivity": ("E=0 below two hours, drops at multiples, no break"
                                 if m > 0 else "idle, undefined E"),
        "Latency class": "min, unbounded spacing with reserved reductions" if m > 0 else "none"})
    return cells


def _values(env, mode, estimates, clip):
    """Check each reduction as an increment over waiting, after reserving both execution fees."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    loss = a+int(mode == "taker")
    openings, early = {}, {}
    for n in (1, 8):
        values = {(0, 0): Fraction(0)}
        for i, y in law.opening(mode, clip)[1:]:
            key = _report(law, n, i, y)
            W = Fraction(96*n-y*(law.gap+i), n+y)
            F0 = min(num(3), Fraction(round(32*W/24), 32))
            wait = -y*(loss+F0)-c-RISK*(y*v)**2
            steps = {-1: wait}
            for j in law.reductions(mode)[1:]:
                b = law.exit_gap+j
                F1 = Fraction(round(32*(W-b)/48), 32)
                save = loss+F0-b+(y-1)*(F0-F1)+RISK*v*v*(2*y-1)+c*(y == 1)
                steps[j] = wait-c+(law.buyer if j == 0 else 1)*save
            early[key] = steps
            hit = law.activity*(law.contact*r**(i-1) if i else 1)
            values[i, y] = hit*(y*(law.gap+i-2*f)+max(steps.values()))-c
        openings[n] = values
    return openings, early


def _kernel(env, mode, algorithm):
    model = fw.PremiumRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    plan = algorithm(env.customer_demand, env, mode)
    law = env.customer_demand
    forecast = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    for clip in (1, 2):
        choice = policy(law, env, mode, clip=clip, estimates=estimates) if clip == 1 else plan
        openings, early = _values(env, mode, estimates, clip)
        for name, states in (("opening", openings), ("early", early)):
            predicted = {s: max(scores, key=scores.get) for s, scores in states.items()}
            yield name+" decisions "+str(clip), int(predicted != choice.keywords[name]), 0
        yield "increment check "+str(clip), max(
            abs(val-_continuation(env, mode, forecast, key, j))
            for key, table in early.items() for j, val in table.items()), 0
        # A possible alternative opening cannot certify a release for the chosen plan.
        rejected = 0
        for (volume, amount, y), steps in early.items():
            n = volume-y
            i, committed = choice.keywords["opening"][n]
            if y == committed and amount == 96*n-(law.gap+i)*y:
                continue
            for d in (-1, 1):
                view = fw.PremiumWindow(2340, 2352, d, PAR, law.touch(1, d, PAR),
                                        d*y, volume, amount, secured=True)
                rejected += bool(choice(view, env, mode))
        yield "inconsistent histories "+str(clip), rejected, 0
        rows = _rows(env, mode, choice)
        for r in rows:
            i, size = r.first
            y, e, j, d = r.filled, r.reduced, r.early, r.side
            q = y-e
            price = PAR-d*(law.gap+i)
            early_price = PAR-d*(law.exit_gap+j)
            finish = PAR+r.move-d*int(mode == "taker")
            w = Fraction(r.volume*(PAR+d*96)+price*y, r.volume+y)
            vw = (w+early_price)/2 if e else w
            rate = min(3, max(-3, (vw-PAR)/24))
            signed_bill = d*Fraction(round(32*rate), 32)
            cash = (d*(e*early_price+q*finish-y*price)-signed_bill*q-2*f*y
                    -c*(bool(size)+(j >= 0)+bool(q)))
            if r.bill != signed_bill or sum(r.cash) != cash or not 0 <= e <= y <= size <= clip:
                raise ArithmeticError("signed cash or premium did not reconcile")
        if tuple(estimates) == truth(env):
            expected = law.thin*max(openings[1].values())+(1-law.thin)*max(openings[8].values())
            yield "score "+str(clip), abs(expected-_score(rows, env.news_move)), 0
    _, k = _kernel(env, mode, plan)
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
        opening, _ = _values(env, mode, truth(env), clip)
        optimum = law.thin*max(opening[1].values())+(1-law.thin)*max(opening[8].values())
        tests[f"score{clip}"] = optimum, _score(_rows(env, mode, candidate), v)
    f, c = map(num, (env.maker_fee, env.new_cost))
    t = int(mode == "taker")
    B, Q, R, J = _loadings(rows)
    expected = [0]*8
    seconds = 0
    for n, mass in ((1, law.thin), (8, 1-law.thin)):
        i, y = plan.keywords["opening"][n]
        if not y:
            continue
        j = plan.keywords["early"][_report(law, n, i, y)]
        hit = mass*law.admission(i, law.reach)
        e = law.reduction(j)
        W = Fraction(96*n-y*(law.gap+i), n+y)
        unit0 = min(96, round(32*W/24))
        unit1 = round(32*(W-law.exit_gap-j)/48)
        funding = ((1-e)*unit0*y+e*unit1*(y-1))/32
        parts = ((i-Fraction(3, 2))*y-j*e-t*(y-e), -2*f*y,
                 (law.gap+Fraction(3, 2))*y-law.exit_gap*e, -a*(y-e), 0, -funding, 0,
                 -c*((j >= 0)+1-e*(y == 1)))
        for index, term in enumerate(parts):
            expected[index] += hit*term
        expected[-1] -= mass*c
        start = 1164 if not i else 1194
        end = 3684 if t else 3714
        reduction = 2364 if j == 1 else 2394
        seconds += hit*(y*y*(end-start)-e*(2*y-1)*(end-reduction))
    for index, key in enumerate(fw.PremiumRound.channels):
        tests[key] = expected[index], sum(r.weight*r.cash[index] for r in rows)
    tests["messages"] = -J*c, expected[-1]
    cal = fw.PremiumRound().timing(env, mode, plan)["calendar_inventory"]
    tests["residence"] = seconds/PERIOD, sum(p*q*q for q, p in cal.items())
    tests["redraw"] = 0, k.relaxation()
    tests["slope"] = 0, sum(r.weight*r.move*sum(r.cash) for r in rows)/(2*(a*a+v*v))
    fit = fw.joint_convexity(k, PERIOD, "stationary")
    if R:
        tests["curvature"] = -2*a*v*v*R/(2*(a*a+v*v)**2+4*a*a*v*v), fit["gamma"]
    else:
        tests["curvature"] = 0, sum(r.weight*sum(r.cash)*(r.move**2-a*a-v*v) for r in rows)

    def changed(da=0, dv=0, df=0, x=law.activity):
        other = fw.premium_preset(name, news=v+dv, adverse=a+da, fee=float(f+df), cost=float(c),
                                  **vars(replace(law, activity=x)))
        rule = fw.bind_policy(_dispatch, **dict(plan.keywords, expected=(other, mode)))
        return _summary(_rows(other, mode, rule))[0]

    tests["toxicity"] = m-R, changed(da=1)
    tests["volatility"] = m, changed(dv=1)
    tests["fee_axis"] = m-Q/8, changed(df=Fraction(1, 8))
    H = (m+c*B)/law.activity
    for i, x in enumerate((0, Fraction(1, 2), 1, c*B/H)):
        tests[f"activity{i}"] = x*H-c*B, changed(x=x)
    return tests


@lru_cache(maxsize=66)
def _preference(u, x, h, r, w, clip):
    env = additional_markets()["Thin sample"]
    law = replace(env.customer_demand, thin=Fraction(u, 4), activity=Fraction(x, 8),
                  contact=Fraction(h, 32), reach=Fraction(r, 64), buyer=Fraction(w, 8))
    env = replace(env, customer_demand=law, kappa=-math.log(float(law.reach)))
    plan = policy(law, env, "mixed", clip=clip)
    openings, _ = _values(env, "mixed", truth(env), clip)
    if (dict(plan.keywords["opening"]) != {1: (0, clip), 8: (2, clip)}
            or plan.keywords["early"][_report(law, 1, 0, clip)] != -1
            or plan.keywords["early"][_report(law, 8, 2, clip)] != (0 if clip == 2 else -1)):
        raise ArithmeticError("volume or reduction decision changed")
    own = _score(_rows(env, "mixed", plan), env.news_move)
    best = law.thin*max(openings[1].values())+(1-law.thin)*max(openings[8].values())
    pooled = {}
    for action in openings[1]:
        rival = fw.bind_policy(_dispatch, **dict(plan.keywords, opening={1: action, 8: action}))
        pooled[action] = _score(_rows(env, "mixed", rival), env.news_move)
    loss = min(law.thin*(max(openings[1].values())-openings[1][key])
               +(1-law.thin)*(max(openings[8].values())-openings[8][key]) for key in pooled)
    if min(loss, own) <= 0:
        raise ArithmeticError("no strict advantage over pooled decisions")
    return {"informed": (best, own), "gap": (loss, own-max(pooled.values()))}


@lru_cache(maxsize=3)
def _missing(offset):
    e = additional_markets()["Thin sample"]
    bill = e.customer_demand.bill
    empty = (0, 0)
    trade = (offset*3, 3)
    unit = Fraction(round(32*Fraction(offset, 24)), 32)
    return {"lateonly": (unit, bill(e, (empty, trade))),
            "earlyonly": (unit, bill(e, (trade, empty))),
            "empty": (0, bill(e, (empty, empty))),
            "cap": (3, bill(e, ((96*offset, offset), empty)))}


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    box = [dict(u=u, x=x, h=h, r=r, w=w, clip=clip) for u, x, h, r, w, clip in
           product((1, 3), (6, 8), (15, 17), (46, 50), (2, 3), (1, 2))]
    box.extend(dict(u=2, x=7, h=16, r=49, w=2, clip=c) for c in (1, 2))
    tests = ((_verify, cases), (_preference, box), (_missing, [dict(offset=k) for k in (1, 8, 37)]))
    return {key: entry(key, fn, points) for fn, points in tests for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                for bad in (view._replace(secured=False), view._replace(pending=(1,)),
                            view._replace(time=view.time+1), view._replace(position=3),
                            view._replace(volume=-1), view._replace(amount=1001),
                            view._replace(mark=view.mark+1), view._replace(touch=None)):
                    if policy(bad, env, mode):
                        raise ArithmeticError("unauthorized customer instruction")
                    timing[mode].append((bad, env))
                if view.source == env.customer_demand.dates[0]:
                    for invalid in (True, 1., 0, 3):
                        if policy(view, env, mode, clip=invalid):
                            raise ArithmeticError("invalid customer limit")
                if view.settlement:
                    n, j, unit32 = view.settlement
                    for receipt in ((), (n, j, unit32+1), (n, True, unit32), (n, j, float(unit32))):
                        bad = view._replace(settlement=receipt)
                        if policy(bad, env, mode):
                            raise ArithmeticError("unauthorized funding receipt")
                        timing[mode].append((bad, env))
                    if name == "Early buyer" and mode == "taker":
                        # Both openings take one. A submitted early IOC leaves nothing.
                        law = env.customer_demand
                        charge = int(32*law.bill(env, law.sample(n, 0, 1, -1, 0)))
                        omitted = view._replace(position=view.side, settlement=(n, -1, charge))
                        if not policy(omitted, env, mode):
                            raise ArithmeticError("missed early send needs a final close")
                        impossible = omitted._replace(settlement=(n, 1, charge))
                        if policy(impossible, env, mode):
                            raise ArithmeticError("residual after certain full reduction")
                        timing[mode].extend(((omitted, env), (impossible, env)))
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    env = extra["Wide concession"]
    law = env.customer_demand
    # A near two-lot fill gives an immediate-versus-wait threshold of 3v²=221.
    view = fw.PremiumWindow(2340, 2352, 1, PAR, law.touch(1, 1, PAR), 2, 3, 78, secured=True)
    mark = PAR+6
    close = fw.PremiumWindow(3660, 3672, 1, mark, law.touch(2, 1, mark),
                             1, 0, 0, secured=True, settlement=(1, 1, 11))
    omitted = close._replace(position=2, settlement=(1, -1, 35))
    short = np.float32(8.582929)
    for v, code in ((short, 1), (float(short), -1), (short, 1)):
        bound = policy(law, env, "mixed", estimates=(env.kappa, v, 1))
        if (fw.PremiumRound._order(env, "mixed", 1, view, bound(view, env, "mixed")) != code
                or bool(bound(close, env, "mixed")) != (code == 1)
                or fw.PremiumRound._order(env, "mixed", 2, omitted, bound(omitted, env, "mixed")) != 0):
            raise ArithmeticError("forecast changed a premium ticket or authorized a stale receipt")
    for step in (-1, 0, 1):
        a = Fraction(61, 32)+Fraction(step, 1024)
        action = policy(view, env, "mixed", estimates=(env.kappa, 8, a))
        if fw.PremiumRound._order(env, "mixed", 1, view, action) != (1 if step > 0 else -1):
            raise ArithmeticError("incorrect premium decision at an exact tie")
    for invalid in (True, 0, -1, math.inf, "7", None):
        if policy(law, env, "mixed", estimates=(env.kappa, invalid, 1)):
            raise ArithmeticError("invalid forecast admitted")
    for field in ("news_move", "informed_move"):
        for invalid in (True, float(getattr(env, field)), 0, 33):
            try:
                replace(env, **{field: invalid})
            except ValueError:
                continue
            raise ArithmeticError("invalid premium movement admitted")
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    distribution = ("Mass at k/(32C) is [zᵏ]F(z)ᴺ. Use k<0, first CDF crossings and a split ES atom.")
    table = {}
    for mode in fw.MODE_NAMES:
        t = mode == "taker"
        skew = "Negative only on Early buyer, positive elsewhere" if t else "Positive"
        kurt = {"maker": "Negative only on Wide concession", "taker": "Negative only on Thin sample",
                "mixed": "Positive only on Wide concession"}[mode]
        exposure = "Negative except zero on Early buyer" if t else "Negative"
        spread = "positive on Thin sample, negative elsewhere" if mode == "maker" else "negative"
        variance = ("Positive Θ(1/L) as x→0 on Thin sample and Wide concession, Θ(x/L) on Early buyer."
                    if t else "Positive Θ(x/L) as x→0.")
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew "+skew.lower()+" Θ(N⁻½), excess "
                   +kurt.lower()+" Θ(N⁻¹), outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), "
                   "−log loss +Θ(NLι).")
        table[mode] = {
            "Edge rate": ("M/L=(xH−cB)/L.", "Positive Θ(H(x−x*)/L) above break.", "exact"),
            "Sources of edge": ("E[((i−3/2)y−je−tq,−2fy,(g+3/2)y−be,−aq,vξq,−Fₑq,0,−cJ)]/L.",
                                "Spread "+spread+" Θ(x/L), basis +Θ(x/L), fees −Θ(fx/L), "
                                "selection and funding "+exposure.lower()+" Θ(x/L), "
                                "messages −Θ(c(B+x)/L), rest zero.", "exact"),
            "Variance rate": ("V/L.", variance, "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ(H(x−x*)/√(LV)) above break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", kurt+", Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L for 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/32))=1, R*>0.",
                                  "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Finite cash and price support.", "Endpoints ±Θ(N) with active paid orders.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2av²R/(2(a²+v²)²+4a²v²).",
                                            "Zero slope, curvature "+exposure.lower()+" Θ(x).", "exact"),
            "Relaxation-horizon convexity": ("Independent terminal redraw.",
                                              "No positive decay horizon.", "exact"),
            "Inventory": ("Weight each position by its residence seconds divided by L.",
                          "Positive RMS Θ(√x), bound Θ(1), zero boundary relaxation.", "exact"),
            "Capital": ("C=9P in service. Idle P1 reserves initial margin on two lots.",
                        "Positive Θ(P) at fixed reserve ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M after re-solving with a one-lot limit.",
                         ("Zero on Early buyer, otherwise " if t else "")+"positive Θ(1).", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 on frozen tables, v=1,…,32.", "Zero across the grid.", "exact"),
            "Toxicity sensitivity": ("E=−aR/M on a=1,…,32.", exposure+" Θ(aR/M).", "exact"),
            "Flow sensitivity": ("E=xH/M, x*=cB/H when H>0.", "Positive Θ(x/(x−x*)) above break.", "exact"),
            "Fee sensitivity": ("E=−fQ/M on 8f=0,…,128.", "Negative Θ(fQ/M).", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), reserve later orders.",
                                     "E zero between jumps, rate +Θ(M/Δ) for large Δ.", "exact"),
            "Latency class": ("Supremum of opening intervals with positive cash rate.",
                              "Unbounded for profitable plans, min.", "exact"),
            "Time per event": ("Check the report and any unit debit against the selected orders.", "Positive Θ(1).", "exact"),
            "Memory": ("Opening and continuation decisions, settlement and one pending ticket.", "Positive Θ(1).", "exact"),
            "Offline cost": ("Compare every opening and feasible reduction.",
                             "Positive Θ(1) on bounded input grids.", "exact")}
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
