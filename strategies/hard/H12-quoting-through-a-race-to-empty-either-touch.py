"""H12. Price the first empty queue with the dealer's own tagged lots in it."""

import argparse
from collections import defaultdict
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
PAR = 8192
RISK = Fraction(1, 32)
REPORTS = tuple(product(range(3), (-1, 1), (-1, 0, 1)))


def additional_markets():
    return {name: fw.race_preset(name, gap=g, news=v, adverse=a, pressure=p/8,
                                reach=r*r/64, refill=phi/8, contact=w/8, cost=c/8,
                                shallow=.5, activity=7/8)
            for name,g,v,a,p,r,phi,w,c in (
                ("Fast refill", 1, 1, 2, 6, 5, 6, 7, 1),
                ("Firm exit", 3, 6, 1, 3, 5, 6, 4, 3),
                ("Opposite depth", 1, 2, 3, 6, 7, 6, 4, 1))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _early(env, mode, forecast, report, ticket):
    """Incremental value after an opening fill. Both trading fees are sunk per lot."""
    r, v, a = forecast
    y, z, u = report
    h, n = ticket
    c = num(env.new_cost)
    value = -c*bool(n)
    for k, p in env.customer_demand.early(ticket, r):
        left = y-k
        value += p*(k*(u+h)+left*(a*z-int(mode == "taker"))
                    -c*bool(left)-RISK*(v*left)**2)
    return value


def _opening(env, reach, values, depth, ticket):
    law = env.customer_demand
    i, n = ticket
    if not n:
        return Fraction(0)
    gross = law.gap+i-2*num(env.maker_fee)
    return law.activity*sum(
        p*mass*(len(dates)*gross+values[len(dates), z, u])
        for z,p in ((-1,law.pressure), (1,1-law.pressure))
        for dates,u,mass in law.race(depth,ticket,z,reach))-num(env.new_cost)


@lru_cache(maxsize=128)
def _receipts(law):
    """Positive-mass reports for each possible opening and early order, before any forecast."""
    fills = frozenset(
        (b,ticket,z,u,len(dates))
        for b,prior in ((1,law.shallow),(3,1-law.shallow)) if prior and law.activity
        for ticket in law.menu(0,"mixed",2,b) if ticket[1]
        for z,p in ((-1,law.pressure),(1,1-law.pressure)) if p
        for dates,u,mass in law.race(b,ticket,z,law.reach) if dates and mass)
    exits = frozenset((ticket,k) for ticket in law.menu(1,"mixed",2,2)
                      for k,prob in law.early(ticket,law.reach) if prob)
    return fills,exits


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    fw.RaceRound().states(env)
    law = env.customer_demand
    forecast = _forecast(env, estimates)
    early, values, opening = {}, {}, {}
    for key in REPORTS:
        y,z,u = key
        choices = law.menu(1, mode, y, 1 if u == -1 else 2)
        scores = {t:_early(env, mode, forecast, key, t) for t in choices}
        early[key] = max(scores, key=scores.get)
        values[key] = scores[early[key]]
    for b in (1, 3):
        opening[b] = max(law.menu(0,mode,clip,b),
                         key=lambda t:_opening(env, forecast[0], values, b, t))
    return fw.bind_policy(_dispatch, expected=(env,mode), estimates=estimates, clip=clip,
                          receipts=_receipts(law),
                          opening=MappingProxyType(opening), early=MappingProxyType(early))


def _valid(view, env, clip, opening, early, receipts):
    if (type(view) is not fw.RaceWindow or view.secured is not True
            or type(view.pending) is not tuple or view.pending or type(view.touch) is not fw.Touch
            or any(type(t) is not int or t.bit_length() > 53 for t in (view.source,view.side,view.opposite,view.pressure,
                                               view.offset,view.mark,view.shares,view.entered))
            or not 0 <= view.source < 2**53-3600 or view.source%3600 not in (0,60,120)
            or type(view.time) not in (float,int) or view.time != view.source+12):
        return False
    d, b, z, u = view.side, view.opposite, view.pressure, view.offset
    law = env.customer_demand
    if (d not in (-1,1) or b not in (1,3) or u not in (-1,0,1)
            or law.shallow == (0 if b == 1 else 1)):
        return False
    stage = view.source%3600//60
    if type(view.early_omitted) is not bool or stage < 2 and (view.entered or view.early_omitted):
        return False
    if not stage:
        if z or u or view.shares != 2:
            return False
    else:
        left = d*(view.shares-2)
        y = left if stage == 1 else view.entered
        fills,exits = receipts
        if not 0 < left <= y <= clip or (b,opening[b],z,u,y) not in fills:
            return False
        if stage == 2:
            ticket = early[y,z,u]
            if view.early_omitted:
                # A proved local omission incurred neither a fill nor a fee.
                if not ticket[1] or left != y:
                    return False
            elif (ticket, y-left) not in exits:
                return False
    if stage == 2:
        if abs(view.mark-PAR-d*z*env.informed_move) != env.news_move:
            return False
    elif view.mark != PAR:
        return False
    return view.touch == law.touch(stage,d,b,u,view.mark)


def policy(state, env, mode, *, estimates=None, clip=2):
    law = env.customer_demand
    if (not isinstance(law, fw.RaceSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES or type(clip) is not int or clip not in (1,2)):
        return ()
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        plan = _solve(env,mode,belief,clip)
    except ValueError:
        return ()
    return plan if state is law else plan(state,env,mode)


def _dispatch(state, env, mode, *, estimates, clip, expected, opening, early, receipts):
    if expected != (env,mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env,mode,estimates,clip)
    if not _valid(state,env,clip,opening,early,receipts):
        return ()
    stage, d = state.source%3600//60, state.side
    y = d*(state.shares-2)
    if stage == 0:
        i, n = opening[state.opposite]
        side, limit = d, PAR-d*(law.gap+i)
    elif stage == 1:
        h, n = early[y,state.pressure,state.offset]
        side, limit = -d, PAR+d*(state.offset+h)
    else:
        side, n = -d, y
        limit = state.mark-d*int(mode == "taker")
    if not n:
        return ()
    return (fw.QuoteIntent(side,limit+side*env.maker_fee,n,good_through=state.source+55),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand,env,mode,estimates=(kappa,volatility,markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.RaceRound().timing(env,mode,algorithm)


def _conditional(state, env, mode, algorithm, horizon, theta):
    steps, rest = divmod(horizon,3600)
    if rest or steps < 1:
        raise ValueError("the queue trial needs whole visits")
    plan = algorithm(env.customer_demand,env,mode)
    rows = fw.RaceRound().paths(env,mode,plan)
    if theta is None:
        return float(sum(r.weight*(int(steps)*r.gain+2*r.move) for r in rows)-2*state)

    def transform(end):
        return math.log(math.fsum(float(r.weight)*math.exp(theta*(r.gain+end*2*r.move)) for r in rows))
    return (steps-1)*transform(False)+transform(True)-2*state*theta


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand,fw.RaceSession)
    if active:
        model = fw.RaceRound()
        options = model.timing(env,mode,algorithm,trace)
        trial = dict(initial=0, starting_state="par, two shares and 24576 cash, no pending tickets",
                     horizon_seconds=6*3600, cash_unit="currency", tilt_unit="1/currency",
                     tilts=tuple(i/512 for i in (-4,-3,-2,-1,1,2,3,4)),
                     paths=131072, seed=612051)
        capital = fw.position_capital("spot",0,4,PAR,reserves=PAR)
    else:
        model = fw.InactiveSpotPair(single_site=True)
        options = {}
        trial = model.trial(env)
        capital = fw.position_capital("spot",0,2*env.size_benchmark,env.capital_mark)
    return dict(kind="finite", model=model, states=model.states(env), initial=0 if active else "stationary",
                capital=capital, trial=trial, conditional=_conditional if active else model.conditional,
                profile_options=options, supplement=supplement)


def _cash_rates(rows):
    m = sum(r.weight*r.gain for r in rows)
    v, third, fourth = (sum(r.weight*(r.gain-m)**i for r in rows) for i in (2,3,4))
    return m,v,third,fourth-3*v*v


def _kernel(env, mode, plan):
    model = fw.RaceRound()
    full = fw.compile_policy(model,model.states(env),env,mode,plan)
    return full, full.long_run_class()[1]


def _action_values(env, mode, plan, forecast):
    """Check Bellman choices by summing per-lot continuation increments."""
    law = env.customer_demand
    r,v,a = forecast
    f,c = num(env.maker_fee),num(env.new_cost)
    t = int(mode == "taker")
    values = {}
    results = {}
    for report in REPORTS:
        y,z,u = report
        wait = y*(a*z-t)-c*bool(y)-RISK*(v*y)**2
        options = {}
        for h,n in law.menu(1,mode,y,1 if u == -1 else 2):
            val = wait-c*bool(n)
            for j in range(1,n+1):
                tail = 1 if h == -1 else law.contact*r**(h+j-1)
                val += tail*(u+h-a*z+t+c*(j==y)+RISK*v**2*(2*(y-j)+1))
            options[h,n] = val
        results[report] = options
        values[report] = max(options.values())
    for b in (1,3):
        options = {}
        for i,n in law.menu(0,mode,plan.keywords["clip"],b):
            value = -c*bool(n)
            for z,p in ((-1,law.pressure),(1,1-law.pressure)):
                for dates,u,mass in law.race(b,(i,n),z,r):
                    y = len(dates)
                    value += p*mass*law.activity*(values[y,z,u]+y*(law.gap+i-2*f))
            options[i,n] = value
        results[b] = options
    return results


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    model = fw.RaceRound()
    forecast = _forecast(env,estimates)
    scores = _action_values(env,mode,algorithm,forecast)
    chosen = dict(algorithm.keywords["early"])
    chosen.update(algorithm.keywords["opening"])
    yield "first maximizers", sum(max(v,key=v.get) != chosen[k] for k,v in scores.items()), 0
    alt = [abs(value-_early(env,mode,forecast,key,ticket))
           for key in REPORTS for ticket,value in scores[key].items()]
    yield "all continuation increments", max(alt), 0
    full, kernel = _kernel(env,mode,algorithm)
    rows = model.paths(env,mode,algorithm)
    shifts, probabilities = full._paid_redraw()
    states = model.states(env)
    mass = defaultdict(int)
    for row in rows:
        mass[states.index(row.move),row.gain] += row.weight
    yield "realized spot holdings", max(abs(x-2*j) for x,j in zip(shifts,states)), 0
    yield "full joint paid law", int(mass != probabilities), 0
    rates = np.array([float(c/3600) for c in _cash_rates(rows)])
    yield "cash cumulants", np.max(abs(rates-kernel.cumulants())), 0
    if rates[1]:
        check = fw.check_cauchy_derivatives(kernel,(.018,.024))
        yield "two contours", np.max(abs(check-rates)/np.where(rates==0.,1.,abs(rates))), 1.e-6
    else:
        yield "zero trading gain", max(abs(r.gain) for r in rows), 0
    if tuple(estimates) == truth(env):
        actual = _score(rows,env.news_move)
        u = env.customer_demand.shallow
        yield "settlement score", abs(actual-u*max(scores[1].values())-(1-u)*max(scores[3].values())), 0


def _loadings(rows):
    vol = pressure = credit = 0
    for r in rows:
        y = len(r.dates)
        vol += r.weight*2*y
        pressure += r.weight*(y-r.reduced)*r.pressure
        credit += r.weight*bool(r.opening[1])
    return vol,pressure,credit


def _profitable(m, slope, at, low, high, scale):
    # The named physical grids are exact, including the end points.
    wins = [i for i in range(low,high+1) if m+slope*(Fraction(i,scale)-at) > 0]
    return (f"{min(wins)}–{max(wins)}" if wins else "none")


def supplement(env, mode, algorithm, profile):
    cells = {"Time per event":"1 eligibility check, 0 orders",
             "Memory":"0 queue tables or live orders",
             "Offline cost":"0 queue solves"}
    if not isinstance(env.customer_demand, fw.RaceSession):
        cells.update({k:"No race, zero edge, undefined elasticity" for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    law = env.customer_demand
    plan = algorithm(law,env,mode)
    fills,exits = plan.keywords["receipts"]
    cells.update({"Time per event":"≤4 policy and receipt lookups, ≤1 order",
                  "Memory":f"2 openings, 18 reductions, {len(fills)} opening and {len(exits)} exit receipts",
                  "Offline cost":"5 slots, ≤5 openings per depth, ≤7 actions per reduction, ≤14 receipt trees"})
    small = policy(law,env,mode,clip=1,estimates=plan.keywords["estimates"])
    model = fw.RaceRound()
    rows = model.paths(env,mode,plan)
    m = sum(r.weight*r.gain for r in rows)
    one = sum(r.weight*r.gain for r in model.paths(env,mode,small))
    vol,h,orders = _loadings(rows)
    if float(m/3600) != profile["edge"]:
        raise ArithmeticError("queue edge mismatch")
    fmt = lambda x:fw.number(float(x))
    elasticity = lambda n:fmt(n/m) if m else "undefined"
    cells["Capacity"] = ("one lot "+fmt(one/3600)+"/s, E="+elasticity(2*(m-one))
                         +", best cap "+("1" if one>m else "2" if one<m else "1 and 2"))
    a,f,x = env.informed_move,num(env.maker_fee),law.activity
    slope = (m+num(env.new_cost)*orders)/x if x else 0
    if slope > 0:
        root = num(env.new_cost)*orders/slope
        active = "positive above "+fmt(root)+" through 1" if root < 1 else "no positive region"
    else:
        active = "no positive region"
    cells.update({
        "Volatility sensitivity":"E="+elasticity(0)+", positive ticks "+("1–32" if m>0 else "none"),
        "Toxicity sensitivity":"E="+elasticity(a*h)+", positive ticks "+_profitable(m,h,a,1,32,1),
        "Flow sensitivity":"E="+elasticity(x*slope)+", "+active,
        "Fee sensitivity":"E="+elasticity(-f*vol)+", positive eighths "+_profitable(m,-vol,f,0,128,8),
        "Interval sensitivity":("E=0 below hour, jump at hour, "+("no break" if m>0 else "no positive region")
                                if m else "idle, undefined E"),
        "Latency class":"min, unbounded admission spacing with three reserved dates" if m>0 else "none"})
    return cells


def _score(rows, v):
    return sum(r.weight*(r.gain-RISK*(v*(len(r.dates)-r.reduced))**2) for r in rows)


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law, model = env.customer_demand, fw.RaceRound()
    plan = policy(law,env,mode)
    rows = model.paths(env,mode,plan)
    full,k = _kernel(env,mode,plan)
    tests = {}
    rates = _cash_rates(rows)
    end = _cash_rates([r._replace(gain=r.gain+2*r.move) for r in rows])
    finite = fw.finite_moments(full,21600)["cumulants"]
    for j,(c,d,w,b) in enumerate(zip(rates,end,k.cumulants(),finite),1):
        tests[f"rate{j}"] = c/3600,w
        tests[f"finite{j}"] = 5*c+d,b

    a,v,f,c = env.informed_move,env.news_move,num(env.maker_fee),num(env.new_cost)
    vol,h,bids = _loadings(rows)
    expected = [0]*8
    seconds = 0
    for row in rows:
        i,n = row.opening
        l,m = row.early
        y,e = len(row.dates),row.reduced
        jv = row.side*row.move-a*row.pressure
        t = int(mode == "taker")
        parts = ((2*i-1)*y/num(2)+l*e-t*(y-e), -2*f*y, (law.gap+Fraction(1,2))*y+row.offset*e,
                 a*row.pressure*(y-e), jv*(y-e)+2*row.move, 0, 0,
                 -c*(bool(n)+bool(m)+(y>e)))
        for j,value in enumerate(parts):
            expected[j] += row.weight*value
        # Changes in the squared deviation are 1,3 on entry and telescope on release.
        seconds += row.weight*((y-e)**2*(144 if t else 150)
                               +(y*y-(y-e)**2)*(84 if l == -1 else 90)
                               -sum((2*j+1)*date for j,date in enumerate(row.dates)))
    for j,key in enumerate(model.channels):
        tests[key] = expected[j],sum(row.weight*row.cash[j] for row in rows)
    cal = model.timing(env,mode,plan)["calendar_inventory"]
    tests["residence"] = 4+seconds/3600,sum(p*q*q for q,p in cal.items())
    tests["redraw"] = 0,k.relaxation()
    fit = fw.joint_convexity(k,3600,"stationary")
    s = a*a+v*v
    tests["slope"] = 2,fit["beta"]
    tests["curvature"] = 2*a*v*v*h/(2*s*s+4*a*a*v*v),fit["gamma"]

    for clip in (1,2):
        bound = policy(law,env,mode,clip=clip)
        scores = _action_values(env,mode,bound,_forecast(env,truth(env)))
        tests[f"score{clip}"] = (law.shallow*max(scores[1].values())+(1-law.shallow)*max(scores[3].values()),
                                 _score(model.paths(env,mode,bound),v))

    # Carry the same tickets into a changed physical market, including the
    # report and fee-inclusive price of the mandatory restoration.
    def changed(da=0,dv=0,df=0,x=law.activity):
        other = fw.race_preset(name, news=v+dv,adverse=a+da,fee=float(f+df),cost=float(c),
                               **vars(replace(law,activity=x)))
        rule = fw.bind_policy(_dispatch, **dict(plan.keywords,expected=(other,mode),
                                               receipts=_receipts(other.customer_demand)))
        return sum(r.weight*r.gain for r in model.paths(other,mode,rule))

    g = rates[0]
    tests["adverse"] = g+h,changed(da=1)
    tests["charge"] = g-vol/8,changed(df=Fraction(1,8))
    tests["volatility"] = g,changed(dv=1)
    activity = (g+c*bids)/law.activity
    for j,x in enumerate((0,Fraction(1,2),1,c*bids/activity)):
        tests[f"activity{j}"] = x*activity-c*bids,changed(x=x)
    return tests


@lru_cache(maxsize=6)
def _dominance(eighths,clip):
    env = additional_markets()["Opposite depth"]
    u = Fraction(eighths,8)
    law = replace(env.customer_demand,shallow=u)
    env = replace(env,customer_demand=law)
    plan = policy(law,env,"mixed",clip=clip)
    scores = _action_values(env,"mixed",plan,_forecast(env,truth(env)))
    post = (1,clip)
    best = dict(plan.keywords["opening"])
    if best != {1:(0,1),3:post}:
        raise ArithmeticError("missing depth switch")
    loss1 = scores[1][best[1]]-scores[1][post]
    loss3 = scores[3][post]-max(v for t,v in scores[3].items() if t != post)
    if min(loss1,loss3) <= 0:
        raise ArithmeticError("non-strict depth incentives")

    def score(pair):
        rule = fw.bind_policy(_dispatch,**dict(plan.keywords,opening=dict(zip((1,3),pair))))
        rows = fw.RaceRound().paths(env,"mixed",rule)
        return _score(rows,env.news_move)
    winners = score((best[1],best[3]))
    rivals = [score(pair) for pair in product(scores[1],scores[3]) if pair[1] != post or pair[0] == post]
    return {"depth":(min(u*loss1,(1-u)*loss3),winners-max(rivals))}


@lru_cache(maxsize=6)
def _threshold(a):
    env = additional_markets()["Fast refill"]
    law = env.customer_demand
    params = (env.kappa,env.news_move,a)
    plan = robust_policy(env,"taker",*params)
    scores = _action_values(env,"taker",plan,_forecast(env,params))
    result = {"front":(Fraction(145+224*(a-2),1024),scores[1][0,1]),
              "deep":(Fraction(-191+224*(a-2),1024),scores[3][0,1]),
              "cross":(int(224*a>639),plan.keywords["opening"][3][1])}
    return result


def claims():
    def entry(key,fn,points):
        return dict(points=points,formula=lambda p:fn(**p)[key][0],reference=lambda p:fn(**p)[key][1])
    cases = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    mix = [dict(eighths=j,clip=c) for c in (1,2) for j in (1,4,7)]
    # Use integer grid coordinates for the checker's portable input maps.
    marks = [dict(a=j) for j in (448,560,639,672)]
    methods = ((_verify,cases),(_dominance,mix),(lambda a:_threshold(Fraction(a,224)),marks))
    return {key:entry(key,fn,points) for fn,points in methods for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m:{} for m in fw.MODE_NAMES}
    timing = {m:[] for m in fw.MODE_NAMES}
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view,action):
                timing[mode].append((view,env))
                if not view.source:
                    for wrong in (True,1.,0,3):
                        if policy(view,env,mode,clip=wrong):
                            raise ArithmeticError("invalid cached clip")
                if view.source == 120:
                    for missing in (0,True,1.,3):
                        if policy(view._replace(entered=missing),env,mode):
                            raise ArithmeticError("restoration without a valid opening count")
                if (name == "Opposite depth" and mode == "mixed" and view.source == 60
                        and view.opposite == 3 and abs(view.shares-2) == 2):
                    # Filling two behind one and clearing the other three takes at least six events.
                    book = env.customer_demand.touch(1,view.side,3,1,PAR)
                    bad = view._replace(offset=1,touch=book)
                    if policy(bad,env,mode):
                        raise ArithmeticError("incompatible fill and depletion")
                    timing[mode].append((bad,env))
                for bad in (view._replace(secured=False),view._replace(pending=(1,)),
                            view._replace(time=view.time+1),view._replace(shares=5),
                            view._replace(opposite=2),view._replace(mark=view.mark+1),
                            view._replace(touch=None)):
                    if policy(bad,env,mode):
                        raise ArithmeticError("unauthorized queue release")
                    timing[mode].append((bad,env))
            obj = evaluations[mode][name] = experiment(env,mode,trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(obj["states"][0],env),env))
    env = extra["Firm exit"]
    law = env.customer_demand
    early = fw.RaceWindow(60,72,1,3,1,1,8192,4,law.touch(1,1,3,1,8192),secured=True)
    short = np.float32(4.8558893)
    for v, code in ((short, 0), (float(short), -1), (short, 0)):
        plan = policy(law, env, "mixed", estimates=(env.kappa, v, 1))
        if fw.RaceRound._read(early, plan(early, env, "mixed"), env, "mixed") != (code,2):
            raise ArithmeticError("forecast precision changed the restoration")
    final = fw.RaceWindow(120,132,1,3,1,1,8199,4,law.touch(2,1,3,1,8199),
                          secured=True,entered=2,early_omitted=True)
    normal = policy(law, env, "mixed")
    if fw.RaceRound._read(final, normal(final, env, "mixed"), env, "mixed") != (0,2):
        raise ArithmeticError("omitted reduction still needs both shares restored")
    for bad in (early._replace(early_omitted=True), final._replace(early_omitted=1),
                final._replace(shares=3), final._replace(pending=(1,)),
                final._replace(secured=False), final._replace(early_omitted=False)):
        if normal(bad, env, "mixed"):
            raise ArithmeticError("unconfirmed or inconsistent restoration")
        timing["mixed"].append((bad,env))
    timing["mixed"].append((final,env))
    return dict(definitions=definitions(),additional_markets=extra,unavailable={},
                evaluations=evaluations,timing=timing,claims=claims(),prepare=gc.collect)



def definitions():
    distribution = ("Mass at k/(8C) is coefficient k in F^(N−1)D. Strict loss k<0, first CDF "
                    "crossings, split the fifth-percentile atom in signed ES.")
    table = {}
    for mode in fw.MODE_NAMES:
        taker = mode == "taker"
        mixed = mode == "mixed"
        third = "Negative on Firm exit, positive elsewhere" if taker else "Positive"
        fourth = "Negative on Firm exit, positive elsewhere" if mixed else "Positive"
        curvature = ("Positive" if mixed else "Negative only on Firm exit, positive elsewhere"
                     if taker else "Negative")
        size = "Positive only on Firm exit, zero elsewhere" if taker else "Positive"
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew "+third.lower()+" Θ(N⁻½), excess "
                   +fourth.lower()+" Θ(N⁻¹), outer gaps ±Θ(SD), median gap o(SD), "
                   "ES gap −Θ(SD), −log loss +Θ(NLι).")
        table[mode] = {
            "Edge rate": ("M/L=(xH−cB)/L.", "Positive Θ(H(x−x*)/L) above break.", "exact"),
            "Sources of edge": ("E[((i−½)y+he−tR,−2fy,(g+½)y+Ue,azR,vjR+2ΔX,0,0,−cJ)]/L.",
                                "Spread "+("+" if mode=="maker" else "−")+"Θ(x/L), basis +Θ(x/L), "
                                "selection "+curvature.lower()+" Θ(ax/L), fees −Θ(fx/L), "
                                "messages −Θ(c(B+x)/L), others zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(x/L) near inactivity with baseline orders.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ(H(x−x*)/√(LV)) above break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", third+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", fourth+", Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L on 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1 with R*>0.",
                                  "Positive Θ(M/V) near break.", "numeric"),
            "Tail class": ("Finite ticket tree and bounded endowment revaluation.",
                           "Endpoints ±Θ(N) at fixed active inputs.", "exact"),
            "Decision-horizon convexity": ("β=2, Γ=2av²T/(2(a²+v²)²+4a²v²).",
                                            "Slope +Θ(1), curvature "+curvature.lower()+" Θ(x).", "exact"),
            "Relaxation-horizon convexity": ("Independent boundary redraw.",
                                              "No positive decay horizon.", "exact"),
            "Inventory": ("Expected seconds at each q divided by L. Start and end at two.",
                          "RMS and bound +Θ(1), excess second moment +Θ(x/L) at fixed fill dates.", "exact"),
            "Capital": ("C=5P, including two shares. Idle A1 funds two benchmark lots at its capital mark.",
                        "Positive Θ(P) at fixed lot and reserve ratio.", "exact"),
            "One-day ROI": (distribution,horizon,"numeric"),
            "Thirty-day ROI": (distribution,horizon,"numeric"),
            "Capacity": ("E=2(M−M₁)/M after separate policy solves, hard opening limit two.",
                         size+", Θ(1) where positive.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 for frozen orders at integer v=1,…,32.",
                                       "Zero at all admissible v.", "exact"),
            "Toxicity sensitivity": ("E=aT/M, a=1,…,32.",curvature+", Θ(a abs(T)/M).", "exact"),
            "Flow sensitivity": ("E=xH/M, x*=cB/H when H>0.",
                                 "Positive Θ(x/(x−x*)) above break.", "exact"),
            "Fee sensitivity": ("E=−2f E[y]/M, 8f=0,…,128.","Negative Θ(f E[y]/M).", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), reserve the two later dates.",
                                     "Zero E between steps, positive rate Θ(M/Δ) at large Δ.", "exact"),
            "Latency class": ("Supremum of admission spacings with M>0.",
                              "Unbounded on profitable plans, min.", "exact"),
            "Time per event": ("Match a report to the selected opening and any early reduction.",
                               "Positive Θ(1) for bounded inputs.", "exact"),
            "Memory": ("Opening and exit decisions, feasible receipts and one live ticket.",
                       "Positive Θ(1) on this grid.", "exact"),
            "Offline cost": ("Backward comparisons and physical receipt sets from the queue trees.",
                             "Positive Θ(1) on this five-event grid, bounded rational inputs.", "exact")}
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
