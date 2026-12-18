"""H09. Learn the cost of a second disposal lot even on dates without an opening."""

import argparse
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import lru_cache
import gc
from itertools import product
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
CODES = {"maker": (1, 2), "taker": (0,), "mixed": (0, 1, 2)}
MOMENTS = ((0, 0), (1, 1), (Fraction(7, 4), Fraction(13, 4)))


def additional_markets():
    return {name: fw.exit_score_preset(name, gap=g, retreat=loss, passive=p/16, immediate=t/16,
                                       activity=.75, reach=225/256, news=v, adverse=a)
            for name,g,a,v,loss,p,t in (
                ("Shallow retreat", 6,1,4,8,10,15),
                ("Noisy disposal", 5,2,5,14,9,15),
                ("Costly second lot", 8,3,2,14,10,14))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def forecast(env, estimates):
    k, v, a = fw.execution_estimates(estimates)
    if min(k, v, a) <= 0:
        raise ValueError("positive slope, news scale and selection move required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), v, a


def prediction(history, cue):
    """Unnormalized integer path weights. No entry, fill or private report enters a score."""
    low = high = thin = variation = 1
    for record in history:
        b, y = divmod(record, 2)
        low *= 1 if y else 7
        high *= 7 if y else 1
        thin *= 7 if b == y else 1
        variation *= 1 if b == y else 7
        total = low + high + thin + variation
        low, high = total + 12*low, total + 12*high
        thin, variation = total + 12*thin, total + 12*variation
    active = high + (thin if cue else variation)
    total = low + high + thin + variation
    return Fraction(total + 6*active, 8*total)


def menu(env, mode, estimates, clip):
    """Each feasible ticket gives an affine function of the shortfall probability."""
    r, v, a = forecast(env, estimates)
    law = env.customer_demand
    f, c = num(env.maker_fee), num(env.new_cost)
    lines = {(-1,0): (0,0)}
    for i in CODES[mode]:
        hit = law.activity*(law.immediate if i == 0 else law.passive*r**(i-1))
        margin = law.gap+i-a-2*f-c-int(mode == "taker")
        for n in range(1,clip+1):
            b, b2 = MOMENTS[n]
            lines[i,n] = (hit*(b*margin-b2*v*v/64)-c, hit*(b-1)*law.retreat)
    return lines


@dataclass(frozen=True)
class Schedule:
    env: object
    mode: str
    estimates: tuple
    clip: int
    lines: tuple = field(init=False)

    def __post_init__(self):
        if not isinstance(self.mode, str) or self.mode not in CODES:
            raise ValueError("invalid execution role")
        fw.ExitScoreRound(clip=self.clip).states(self.env)
        if not self.env.customer_demand.activity:
            raise ValueError("enrollment requires positive customer activity")
        estimates = fw.execution_estimates(self.estimates)
        lines = menu(self.env, self.mode, estimates, self.clip)
        unit = math.lcm(*(x.denominator for row in lines.values() for x in row))
        scores = tuple((key, int(a*unit), int(b*unit)) for key,(a,b) in lines.items())
        object.__setattr__(self, "estimates", estimates)
        object.__setattr__(self, "lines", scores)

    def select(self, q):
        return max(self.lines, key=lambda row: row[1]*q.denominator-row[2]*q.numerator)[0]

    def __call__(self, state, env, mode):
        return policy(state, env, mode, prepared=self)


_prepare = lru_cache(maxsize=128)(Schedule)


def _phase(view, env, clip):
    if (type(view) is not fw.ExitScoreWindow or type(view.touch) is not fw.Touch
            or view.secured is not True or type(view.pending) is not tuple or view.pending
            or type(view.history) is not tuple or len(view.history) > 3
            or any(type(x) is not int or x.bit_length() > 53 for x in (
                *view[:4], view.touch.bid, view.touch.ask, view.touch.bid_lots, view.touch.ask_lots,
                view.position, *view.history, view.cue, view.bad))
            or not 0 <= view.source < 2**53-3600 or view.time != view.source+12
            or view.direction not in (-1,1)):
        return None
    slot, lag = divmod(view.source % 3600, 360)
    if slot >= 8 or lag not in (0,60,120):
        return None
    phase = lag//60
    if not phase:
        ok = (not view.position and view.mark == env.capital_mark and view.bad == -1
              and len(view.history) == slot//2 and all(0 <= x <= 3 for x in view.history)
              and view.cue in (0,1))
    else:
        ok = (slot >= 4 and not view.history and view.cue == -1 and view.bad in (0,1)
              and 0 <= view.position*view.direction <= clip+1-phase
              and abs(view.mark-env.capital_mark) <= 128)
    if ok and view.touch == env.customer_demand.touch(view.mark, view.direction, phase, view.bad):
        return phase
    return None


def policy(state, env, mode, *, estimates=None, clip=None, prepared=None):
    """A bounded recomputation from the completed dated records in this stream only."""
    law = env.customer_demand
    if not isinstance(law, fw.ExitScoreSession) or not isinstance(mode, str) or mode not in CODES:
        return ()
    if clip is not None and (type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        belief = None if estimates is None else fw.execution_estimates(estimates)
        if prepared is None:
            if belief is None:
                belief = fw.execution_estimates(truth(env))
            prepared = _prepare(env, mode, belief, 2 if clip is None else clip)
        elif (type(prepared) is not Schedule or prepared.env != env or prepared.mode != mode
              or clip is not None and clip != prepared.clip
              or belief is not None and belief != prepared.estimates):
            return ()
    except ValueError:
        return ()
    if state is law:
        return prepared
    return _orders(state, env, mode, prepared=prepared)


def _orders(state, env, mode, *, prepared):
    law = env.customer_demand
    phase = _phase(state, env, prepared.clip)
    if phase is None:
        return ()
    if not phase:
        q = prediction(state.history, state.cue)
        if len(state.history) < 2:
            return ()
        i, n = prepared.select(q)
        if not n:
            return ()
        side = state.direction
        limit = state.mark-side*(law.gap+i)
    else:
        if not state.position:
            return ()
        side, n = -state.direction, 1
        limit = (state.touch.bid+state.touch.ask)//2+side*int(mode == "taker")
    return (fw.QuoteIntent(side, limit+side*env.maker_fee, n, good_through=state.source+42,
                           reduce_only=bool(phase)),)


def robust_policy(env, mode, kappa, volatility, markout):
    plan = policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))
    gc.collect()
    return plan


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ExitScoreRound().timing(env, mode, algorithm)


def _pairs(env, mode, plan):
    return fw.ExitScoreRound(clip=plan.clip).instructions(env, mode, plan)


def _terms(env, mode, plan):
    """Hourly signed expectations by summing the two local dates of one stream twice."""
    law = env.customer_demand
    lots = amount = lost = sends = second = seconds = end = Fraction(0)
    for pair, p in _pairs(env, mode, plan):
        for t, (i,n,y) in enumerate(pair):
            if not n:
                continue
            reach = law.immediate if not i else law.passive*law.reach**(i-1)
            w = 2*p*law.activity*reach
            b,b2 = MOMENTS[n]
            lots += w*b
            amount += w*b*i
            lost += w*(b-1)*y
            sends += 2*p
            second += w*b2
            dt = (84 if mode == "taker" else 90)-(30 if i else 24)
            seconds += w*(b2*dt+60*(b-1))
            if t:
                end += w*b/2
    cash = (amount-(2+int(mode=="taker"))*lots, -2*num(env.maker_fee)*lots,
            (law.gap+2)*lots-law.retreat*lost, -env.informed_move*lots,
            0, 0, 0, -num(env.new_cost)*(lots+sends))
    return cash, lots, lost, sends, second, seconds, end


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ExitScoreSession):
        return 0.
    steps, rest = divmod(horizon, 3600)
    if rest or steps < 1:
        raise ValueError("use whole hours")
    plan = algorithm(env.customer_demand, env, mode)
    if theta is None:
        return steps*float(sum(_terms(env, mode, plan)[0]))
    law = env.customer_demand
    def factor(step):
        i,n,y = step
        margin = law.gap+i-env.informed_move-2*env.maker_fee-env.new_cost-int(mode=="taker")
        return math.fsum(float(p)*math.exp(theta*(b*margin-law.retreat*y*(b==2)
                               -env.new_cost*(n>0)))*math.cosh(theta*env.news_move*b)
                         for b,p in enumerate(law.fills(i,n)))
    return 2*steps*math.log(math.fsum(float(w)*factor(first)*factor(last)
                                      for (first,last),w in _pairs(env, mode, plan)))


def experiment(env, mode, algorithm=policy):
    active = isinstance(env.customer_demand, fw.ExitScoreSession)
    if active:
        model = fw.ExitScoreRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No scoring mandate or outstanding orders, flat throughout"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        cap = env.grid.units(2)
        capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state="flat before the first public score" if active else "flat, idle",
                 horizon_seconds=4*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=5902103)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.ExitScoreSession):
        cells = {k: "Zero edge, undefined elasticity, no break" for k in fw.PROFILE_METRICS[15:21]}
        cells.update({"Latency class": "none", "Time per event": "1 service check, 0 orders",
                      "Memory": "0 score lines, 0 pending orders", "Offline cost": "0 tickets priced"})
        return cells
    lines = 1+2*len(CODES[mode])
    cells = {"Time per event": f"≤3 updates of 4 weights, {lines} lines, ≤1 ticket",
             "Memory": f"2 streams of 4 records and {lines} score lines, ≤1 live order",
             "Offline cost": f"{lines-1} affirmative scores plus withdrawal"}
    plan = algorithm(law, env, mode)
    smaller = policy(law, env, mode, estimates=plan.estimates, clip=1)
    one = sum(_terms(env, mode, smaller)[0])
    cash, z, lost, sends, risk, _, _ = _terms(env, mode, plan)
    m = sum(cash)
    if not (m > 0 and z > 0 and sends > 0 and math.isclose(float(m/3600), profile["edge"], rel_tol=1.e-12)):
        raise ArithmeticError("check the active reservation menu")
    f, a, x, bill = num(env.maker_fee), env.informed_move, law.activity, num(env.new_cost)*sends
    a0, fee0 = a+m/z, f+m/(2*z)
    best = "1" if one > m else "2" if one < m else "both"
    fmt = lambda y: fw.number(float(y))
    cells.update({
        "Capacity": (f"1, 2 lots earn {fmt(one)}, {fmt(m)} per hour, best {best}, left E={fmt(2*(m-one)/m)}. "
                     f"Physical score {fmt(m-env.news_move**2*risk/64)}, expected retreat cost {fmt(law.retreat*lost)}"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": (f"E={fmt(-a*z/m)}, break {fmt(a0)}, "
                                 f"first nonpositive tick {math.ceil(a0)}"),
        "Flow sensitivity": f"E={fmt((m+bill)/m)}, activity break {fmt(x*bill/(m+bill))}",
        "Fee sensitivity": (f"E={fmt(-2*f*z/m)}, slope {fmt(-2*z/3600)}/s per tick, "
                            f"break {fmt(fee0)}, first nonpositive eighth {math.ceil(8*fee0)}/8"),
        "Interval sensitivity": f"Left E=0 at 3600 s, right limit {fmt(m/7200)}/s, no break",
        "Latency class": "min, unbounded admission spacing by skipping whole hours"})
    return cells


@lru_cache(None)
def _probabilities():
    """Conditional forecasts from the calculator's full distribution of public records."""
    totals = {}
    for word, w in fw.ExitScoreSession.records():
        for j,r in enumerate(word):
            key = (word[:j],r//2)
            a,b = totals.get(key,(0,0))
            totals[key] = (a+w*(r%2), b+w)
    return {key:a/b for key,(a,b) in totals.items()}


def _check_lines(env, mode, plan):
    """Reprice the eligible fills, including a miss, at both certain disposal costs."""
    r,v,a = forecast(env, plan.estimates)
    law = replace(env.customer_demand, reach=r)
    f,c = num(env.maker_fee), num(env.new_cost)
    table = {(-1,0): (0,0)}
    for i in CODES[mode]:
        for n in range(1,plan.clip+1):
            scores = []
            for y in (0,1):
                total = -c
                for b,p in enumerate(law.fills(i,n)):
                    total += p*(b*(law.gap+i-a-2*f-int(mode=="taker")-c)
                                -law.retreat*y*(b==2)-v*v*b*b/64)
                scores.append(total)
            table[i,n] = scores[0],scores[0]-scores[1]
    if table != menu(env, mode, plan.estimates, plan.clip):
        raise ArithmeticError("score-line mismatch")
    for q in set(_probabilities().values()):
        if plan.select(q) != max(table, key=lambda key: table[key][0]-q*table[key][1]):
            raise ArithmeticError("incorrect choice at a reachable probability")
    return len(table)


def _summary(rows):
    m = sum(p*sum(cash) for p,cash,k in rows)
    v,t,f = (sum(p*(sum(cash)-m)**n for p,cash,k in rows) for n in (2,3,4))
    return m,v,t,f-3*v*v


def _channels(rows):
    return tuple(sum(p*cash[i] for p,cash,k in rows) for i in range(8))


def _hour(env, mode, plan):
    return fw.ExitScoreRound(clip=plan.clip).hour(env, mode, _pairs(env,mode,plan))


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    yield "dated score", max(abs(prediction(*key)-q) for key,q in _probabilities().items()), 0
    for n in (1,2):
        plan = (policy(law, env, mode, estimates=tuple(estimates), clip=n) if n == 1 else
                algorithm(law, env, mode))
        lines = _check_lines(env, mode, plan)
        yield f"all legal prices and sizes {n}", abs(lines-1-n*len(CODES[mode])), 0
        rows = _hour(env, mode, plan)
        yield f"exact mass {n}", abs(sum(p for p,c,k in rows)-1), 0
        cash,z,lost,sends,risk,seconds,end = _terms(env, mode, plan)
        yield f"gross and net receipts {n}", max(abs(a-b) for a,b in zip(cash,_channels(rows))), 0
        record = fw.ExitScoreRound(clip=n).timing(env,mode,plan)
        yield f"calendar second moment {n}", abs(sum(p*q*q for q,p in
            record["calendar_inventory"].items())-seconds/3600), 0
    model = fw.ExitScoreRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    _, k = full.long_run_class()
    rates = k.cumulants()
    ref = np.asarray(fw.check_cauchy_derivatives(k, (.004, .006)))
    yield "central moments", max(abs(float(x/3600)-y) for x,y in zip(_summary(rows), rates)), 0
    # A forecast can suppress every order. At zero only absolute error is defined.
    scale = np.where(rates == 0, 1., np.abs(rates))
    yield "two radii", float(np.max(abs(ref-rates)/scale)), 1.e-6
    yield "renewal", abs(k.relaxation()), 0


@lru_cache(None)
def _track(n):
    """Path likelihood maxima from direct products, independently of the updating recursion."""
    peak = [0]*n
    for word in product(range(4), repeat=n):
        mix = 1
        for j,r in enumerate(word):
            p = prediction(word[:j], r//2)
            mix *= p if r%2 else 1-p
        mass = 0
        for path in product(range(4), repeat=n):
            switches = sum(a != b for a,b in zip(path,path[1:]))
            hits = sum((0,1,r//2,1-r//2)[i] == r%2 for r,i in zip(word,path))
            like = Fraction(7**hits,8**n)
            peak[switches] = max(peak[switches], like/mix)
            mass += 13**(n-1-switches)*like
        if mass != 4*16**(n-1)*mix:
            raise ArithmeticError("incorrect switching mixture")
    return tuple(peak)


def _tracking(n):
    bound = max(p*13**(n-1-j)/(4*16**(n-1)) for j,p in enumerate(_track(n)))
    direct = {(h,c):q for (h,c),q in _probabilities().items() if len(h)==n-1}
    return dict(path_bound=(int(bound<=1),1),
                public_update=(max(abs(prediction(*key)-q) for key,q in direct.items()),0),
                worst_label=(min(direct.values()),(Fraction(1,2),Fraction(37,128),
                                                   Fraction(25,104),Fraction(589,2528))[n-1]))


@lru_cache(None)
def _comparison(level):
    """First funded date. Reveal every previous cue and only the second label to the rival."""
    env = next(iter(additional_markets().values()))
    law = replace(env.customer_demand, activity=Fraction(level,8))
    env = replace(env,customer_demand=law)
    mode = "mixed"
    plan = policy(law,env,mode)
    table = menu(env,mode,truth(env),2)
    result = {}
    for keep in (True,False):
        groups = {}
        for word,p in law.records():
            r,s,t,_ = word
            key = (r if keep else r//2,s,t//2)
            mass,bad = groups.get(key,(0,0))
            groups[key] = mass+p,bad+p*(t%2)
        value = sum(max(a*w-b*y for a,b in table.values()) for w,y in groups.values())
        selected = {key:plan.select(y/w) for key,(w,y) in groups.items()}
        realized = 0
        for word,p in law.records():
            r,s,t,_ = word
            i,n = selected[r if keep else r//2,s,t//2]
            for b,f in enumerate(law.fills(i,n)):
                realized += p*f*(b*(law.gap+i-env.informed_move-Fraction(3,8))
                                 -law.retreat*(t%2)*(b==2)-Fraction(n>0,8)
                                 -Fraction((env.news_move*b)**2,64))
        result["earlier_label" if keep else "restricted"] = value, realized
    if result["earlier_label"][0] <= result["restricted"][0]:
        raise ArithmeticError("missing strict comparison")
    return result


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    model = fw.ExitScoreRound()
    plan = policy(env.customer_demand, env, mode)
    rows = _hour(env, mode, plan)
    full = fw.compile_policy(model, model.states(env), env, mode, policy)
    _, k = full.long_run_class()
    tests = {}
    finite = fw.finite_moments(full, 14400)["cumulants"]
    for i,(x,y,z) in enumerate(zip(_summary(rows), k.cumulants(), finite),1):
        tests[f"c{i}"] = x/3600, y
        tests[f"finite{i}"] = 4*x, z
    cash, z, lost, sends, risk, seconds, end = _terms(env, mode, plan)
    m = sum(cash)
    for label,x,y in zip(model.channels,cash,_channels(rows)):
        tests[label] = x,y
    tests["reset"] = 0, k.relaxation()
    results = model.timing(env,mode,plan)
    mass = results["calendar_inventory"]
    tests["residence"] = seconds/3600, sum(p*q*q for q,p in mass.items())
    v, a = env.news_move, env.informed_move
    w = a*a+v*v
    tests["slope"] = 0, sum(wt*sum(cash)*x*d for wt,cash,x in rows for d in (-1,1))
    tests["curvature"] = -a*v*v*end/(w*w+2*a*a*v*v), fw.joint_convexity(k,3600,"stationary")["gamma"]
    tests["fit"] = results["convexity_at"](3600)["gamma"], tests["curvature"][0]
    tests["lines"] = 1+2*len(CODES[mode]), _check_lines(env,mode,plan)
    lines = menu(env,mode,truth(env),2)
    tests["score"] = m-v*v*risk/64, 2*sum(
        p*sum(max(u-b*prediction(word[:j],word[j]//2) for u,b in lines.values()) for j in (2,3))
        for word,p in env.customer_demand.records())
    small = policy(env.customer_demand, env, mode, clip=1)
    tests["clip"] = sum(_terms(env, mode, small)[0]), _summary(_hour(env,mode,small))[0]

    def gain(**changes):
        other = replace(env, **changes)
        # Reprice the elected lines without treating the counterfactual
        # service (possibly zero activity) as a new live enrollment.
        decision = fw.bind_policy(_orders, prepared=plan)
        match = fw.ExitScoreRound(clip=plan.clip)
        pairs = match.instructions(other, mode, decision)
        return sum(_channels(match.hour(other, mode, pairs)))

    tests["fee"] = m-z/4, gain(maker_fee=.25,taker_fee=.25)
    tests["adverse"] = m-z, gain(informed_move=a+1)
    tests["volatility"] = m, gain(news_move=v+1)
    bill = sends*num(env.new_cost)
    law = env.customer_demand
    for j,x in enumerate((0, Fraction(1,2), 1, law.activity*bill/(m+bill))):
        tests[f"activity{j}"] = (m+bill)*x/law.activity-bill, gain(customer_demand=replace(law,activity=x))
    return tests


def claims():
    def checked(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0], reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    levels = [dict(level=i) for i in (5,6,7)]
    lengths = [dict(n=n) for n in range(1,5)]
    return {key:checked(key,fn,points) for fn,points in (
        (_verify,cases),(_comparison,levels),(_tracking,lengths)) for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m:{} for m in fw.MODE_NAMES}
    timing = {m:[] for m in fw.MODE_NAMES}
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            obj = evaluations[mode][name] = experiment(env, mode)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
                continue
            plan = policy(env.customer_demand, env, mode)
            bad = {}
            def record(view, orders):
                timing[mode].append((view,env))
                bad[view.source] = view
            obj["model"].instructions(env, mode, plan, record)
            for view in bad.values():
                for x in (view._replace(time=view.time+1),view._replace(pending=(1,)),
                          view._replace(secured=False),view._replace(position=3),
                          view._replace(history=(4,)),view._replace(mark=0)):
                    if policy(x,env,mode):
                        raise ArithmeticError("unsafe release")
                    timing[mode].append((x,env))
    env = extra["Noisy disposal"]
    law = env.customer_demand
    view = fw.ExitScoreWindow(1440, 1452, -1, 8192, law.touch(8192,-1,0,0), 0, (0,3), 1, secured=True)
    for cap in (1, 2):
        inputs = (env.kappa, env.news_move, 1)
        bound = policy(law, env, "maker", clip=cap, estimates=inputs)
        if not bound(view, env, "maker"):
            raise ArithmeticError("missing signed appointment")
        for prior in (None, bound):
            for bad in (True, float(cap), np.int64(cap)):
                if policy(view, env, "maker", prepared=prior, clip=bad, estimates=inputs):
                    raise ArithmeticError("noninteger or unapproved limit type")
            if policy(view, env, "maker", prepared=prior, clip=cap, estimates=(*inputs[:2],True)):
                raise ArithmeticError("Boolean forecast matched an earlier estimate")
    env = extra["Shallow retreat"]
    law = env.customer_demand
    view = fw.ExitScoreWindow(1440, 1452, 1, 8192, law.touch(8192, 1, 0, 0), 0, (1, 0), 0, secured=True)
    short = np.float32(2.7509212)
    for v, n in ((short, 2), (float(short), 1), (short, 2)):
        ticket, = policy(view, env, "taker", estimates=(env.kappa, v, 1))
        if ticket.size != n:
            raise ArithmeticError("forecast precision changed the second lot")
    small = replace(law, gap=np.int8(law.gap), retreat=np.uint8(law.retreat))
    if small.touch(8192, -1, 0, 0) != law.touch(8192, -1, 0, 0) or small.touch(
            8192, -1, 2, 1) != law.touch(8192, -1, 2, 1):
        raise ArithmeticError("narrow inputs changed the depth schedule")
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    roi = "At N hours extract [uᵏ]D(u)²ᴺ for ROI k/(8C). Strict loss, first CDF crossings, fractional ES atom."
    scale = ("Mean +Θ(Nm/C), SD +Θ(√(NV)/C), skew +Θ(N⁻½), excess Θ(N⁻¹) signed as T₄, "
             "outer quantile gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
    result = {}
    for mode in fw.MODE_NAMES:
        spread = "Spread zero on the active baselines" if mode=="maker" else "Spread −Θ(Z/L)"
        result[mode] = {
            "Edge rate": ("m/L, idle zero.", "Positive Θ((x−x*)/L) at the activity break.", "exact"),
            "Sources of edge": ("(I−(2+j)Z,−2fZ,(g+2)Z−hB,−aZ,0,0,0,−c(Z+J))/L.",
                                spread+", basis +Θ(Z/L), fees −Θ(fZ/L), selection −Θ(aZ/L), "
                                "messages −Θ(c(Z+J)/L), others zero locally.", "exact"),
            "Variance rate": ("V/L, idle zero.", "Positive Θ(x/L) at low activity with frozen orders.", "exact"),
            "Sharpe rate": ("m/√(LV), undefined idle.", "Positive Θ((x−x*)/√(LV)) near break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Positive Θ(L) locally, undefined idle.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Negative on Noisy disposal taker, positive otherwise, Θ(L) locally, undefined idle.", "exact"),
            "Terminal loss exponent": ("−2 min log D(u)/L for 0<u≤1.",
                                       "Positive Θ(m²/(LV)) near break, infinite idle.", "numeric"),
            "Drawdown exponent": ("D(exp(−R*/8))=1 for R*>0.",
                                  "Positive Θ(m/V) near break, infinite idle.", "numeric"),
            "Tail class": ("Finite signed cash set over fixed horizons.", "Extrema ±Θ(N) locally, idle zero.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−av²Z₈/((a²+v²)²+2a²v²).",
                                            "β zero, Γ negative Θ(x) at fixed tickets, zero idle.", "exact"),
            "Relaxation-horizon convexity": ("Hourly redraw or singleton.",
                                              "No positive decay horizon.", "exact"),
            "Inventory": ("Signed lot-seconds divided by L. Flat at hourly boundaries, one-step redraw.",
                          "RMS +Θ(√x), bound Θ(1) at fixed orders and x>0, idle zero.", "exact"),
            "Capital": ("4096 for the mandate, two-lot margin if inactive.",
                        "Positive Θ(par) at a fixed funding fraction.", "exact"),
            "One-day ROI": (roi,scale,"numeric"),
            "Thirty-day ROI": (roi,scale,"numeric"),
            "Capacity": ("Left E=2(m−m₁)/m after both optimizations, score m−v²Q/64, second-level cost hB.",
                         "Positive Θ(1) locally except zero on Noisy disposal taker. Cap two. Undefined idle.", "exact"),
            "Volatility sensitivity": ("∂m/∂v=0 at fixed orders.", "Zero, undefined E idle.", "exact"),
            "Toxicity sensitivity": ("E=−aZ/m, break a+m/Z.", "Negative Θ(aZ/m), undefined idle.", "exact"),
            "Flow sensitivity": ("E=(m+cJ)/m, break xcJ/(m+cJ).",
                                 "Positive Θ(x/(x−x*)) near break, undefined idle.", "exact"),
            "Fee sensitivity": ("E=−2fZ/m, break f+m/(2Z).",
                                "Negative Θ(fZ/m), undefined idle.", "exact"),
            "Interval sensitivity": ("m/(L ceil(Δ/L)) with reserved callbacks.",
                                     "Zero E between jumps, rate +Θ(m/Δ) at large Δ.", "exact"),
            "Latency class": ("Supremum over profitable enrollments.",
                              "Unbounded by skipping hours, min. None idle.", "exact"),
            "Time per event": ("Replay dated scores, compare lines, check one book.",
                               "Positive Θ(Kd+A) at last opening with K experts, d prior labels, A lines.", "exact"),
            "Memory": ("Two public histories, expert weights and action coefficients.",
                       "Positive Θ(K+d+A) working words.", "exact"),
            "Offline cost": ("Compute intercept and slope per ticket.",
                             "Positive Θ(A) operations on the stated grid.", "exact")}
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
