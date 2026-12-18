"""H07. Jointly price two customer books against the risks left after actual fills."""

import argparse
from fractions import Fraction
from functools import lru_cache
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
ACTIONS = {"maker": (0,1,2), "taker": (0,3), "mixed": (0,1,2,3)}


def additional_markets():
    return {name: fw.client_preset(name, gaps=gaps, news=v, adverse=2, rho=rho,
                                   activity=x, immediate=u, reach=r)
            for name,gaps,v,rho,x,u,r in (
                ("Overlapping risks", (5,5), 6, 7/8, (11/16,11/16), (7/8,7/8), 9/16),
                ("Reliable immediate depth", (17,14), 10, 7/8, (3/4,1/2), (27/32,27/32), 49/64),
                ("Patient spot customers", (8,6), 6, 5/8, (3/8,11/16), (15/16,1/2), 9/16))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    k, v, a = fw.execution_estimates(estimates)
    if min(k, v, a) <= 0:
        raise ValueError("invalid customer forecast")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), v, a


class Plan(NamedTuple):
    actions: MappingProxyType
    value: Fraction


def _variance(q, rho):
    x, y = q
    return x*x+y*y+2*rho*x*y


def _admit(env, size, forecast):
    """Require a paying customer in every role, independently of the portfolio."""
    law = env.customer_demand
    r, _, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)
    if not c or max(*law.activity,*law.immediate) >= 1:
        raise ValueError("need a paid ticket and uncertain optional allocations")
    for i,g in enumerate(law.gaps):
        for z,p in enumerate(law.chances(i,r)):
            if z and p*(size*(g+z%3-a-1-2*f)-c) <= c:
                raise ValueError("a client ticket fails its separate round-trip test")


@lru_cache(maxsize=192)
def _solve(env, mode, size, forecast):
    """Bilinear interpolation over the four possible successor inventories."""
    law = env.customer_demand
    r, v, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)
    hit = tuple(law.chances(i,r) for i in range(2))
    income = {}
    for i,g in enumerate(law.gaps):
        for z,p in enumerate(hit[i]):
            gain = size*(g+z%3-f)
            income[i,z] = p*gain-c*bool(z)
    actions = {}

    def close(q):
        return -sum((f+(mode == "taker"))*abs(x-b)+c*(x != b)
                    for x,b in zip(q,law.start))

    def decide(t, q, d, future):
        x, y = q
        dx, dy = d
        sx, sy = x+dx*size, y+dy*size
        ok_a, ok_b = abs(sx) <= 2, 0 <= sy <= 4

        def value(i,j):
            return (future((i,j))-a*(i*dx+(j-2)*dy)
                    -v*v*_variance((i,j),env.correlation)/64)
        base = value(x,y)
        da = value(sx,y)-base if ok_a else 0
        db = value(x,sy)-base if ok_b else 0
        cross = value(sx,sy)-base-da-db if ok_a and ok_b else 0
        best = None
        for i in ACTIONS[mode] if ok_a else (0,):
            p = hit[0][i]
            first = base+income[0,i]+p*da
            for j in ACTIONS[mode] if ok_b else (0,):
                score = first+income[1,j]+hit[1][j]*(db+p*cross)
                if best is None or score > best:
                    best = score
                    actions[t,q,d] = (i,j)
        return best

    values = {}
    for x,y in product((-size,0,size), repeat=2):
        q = (x,2+y)
        values[q] = sum(decide(1,q,d,close) for d in law.sides)/4
    optimum = sum(decide(0,law.start,d,values.__getitem__) for d in law.sides)/4
    return Plan(MappingProxyType(actions),optimum)


def _prepare(env, mode, size, estimates, plan):
    """Admit only joint statements possible under the selected tickets and physical news."""
    law = env.customer_demand
    support = [frozenset({((int(env.capital_mark),)*2, law.start)})]
    for t in range(2):
        following = set()
        for marks, q in support[t]:
            for sides in law.sides:
                codes = plan.actions[t, q, sides]
                for hits, _ in law.fills(codes):
                    holdings = tuple(x+d*h*size for x,d,h in zip(q, sides, hits))
                    for signs in law.sides:
                        end = tuple(s-d*env.informed_move+j*env.news_move
                                    for s,d,j in zip(marks, sides, signs))
                        following.add((end, holdings))
        support.append(frozenset(following))
    return fw.bind_policy(_dispatch, size=size, estimates=estimates, plan=plan,
                          expected=(env, mode), support=tuple(support))


@lru_cache(maxsize=192)
def _bind(env, mode, size, estimates):
    fw.ClientRound(size).states(env)
    actual = _forecast(env,truth(env))
    _admit(env,size,actual)
    forecast = _forecast(env,estimates)
    if forecast != actual:
        _admit(env,size,forecast)
    plan = _solve(env,mode,size,forecast)
    return _prepare(env, mode, size, estimates, plan)


def _valid(view, law, support):
    if (type(view) is not fw.ClientWindow or type(view.pending) is not tuple or view.pending
            or view.secured is not True or type(view.stage) is not int or view.stage not in range(3)
            or type(view.source) is not int or not 0 <= view.source < 2**53-3600
            or view.source % 3600 != 60*view.stage or type(view.time) not in (int, float)
            or view.time != view.source+12 or type(view.touches) is not tuple or len(view.touches) != 2):
        return False
    t = view.stage
    for values, count in ((view.marks,2),(view.holdings,2),(view.sides,2 if t < 2 else 0)):
        if type(values) is not tuple or len(values) != count:
            return False
        for value in values:
            if type(value) is not int or value.bit_length() > 14:
                return False
    if (view.marks, view.holdings) not in support[t] or (t < 2 and view.sides not in law.sides):
        return False
    for q in view.touches:
        if (type(q) is not fw.Touch or type(q.bid) is not int or type(q.ask) is not int
                or type(q.bid_lots) is not int or type(q.ask_lots) is not int):
            return False
    return view.touches == law.quotes(view.marks, view.sides)


def policy(state, env, mode, *, size=1, estimates=None):
    """Bind before admission and send only fully reconciled, independently protected tickets."""
    law = env.customer_demand
    if not isinstance(law,fw.ClientSession):
        return ()
    if not isinstance(mode, str) or mode not in ACTIONS or type(size) is not int or size not in (1,2):
        raise ValueError("invalid execution role or size")
    try:
        # Numeric equality is insufficient for two feeds with different
        # published decimal precisions on opposite sides of a price switch.
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        callback = _bind(env, mode, size, belief)
    except ValueError:
        if state is law:
            raise
        return ()
    return callback if state is law else callback(state, env, mode)


def _dispatch(state, env, mode, *, size, estimates, plan, expected, support):
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return fw.bind_policy(_dispatch, size=size, estimates=estimates, plan=plan,
                              expected=expected, support=support)
    if not _valid(state, law, support):
        return ()
    t, q = state.stage, state.holdings

    def ticket(i,side,n,gap):
        limit = state.marks[i]-side*gap
        intent = fw.QuoteIntent(side,limit+side*float(env.maker_fee),n,
                                good_through=state.source+42,reduce_only=i == 0 and t == 2)
        return fw.RoutedIntent(law.books[i],intent)

    if t == 2:
        return tuple(ticket(i,1 if b > x else -1,abs(x-b),-int(mode == "taker"))
                     for i,(x,b) in enumerate(zip(q,law.start)) if x != b)
    codes = plan.actions[t,q,state.sides]
    return tuple(ticket(i,state.sides[i],size,law.gaps[i]+z%3) for i,z in enumerate(codes) if z)


def robust_policy(env, mode, kappa, volatility, markout):
    prepared = policy(env.customer_demand,env,mode,estimates=(kappa,volatility,markout))
    # Reclaim the previous forecast's scratch objects before live callbacks.
    gc.collect()
    return prepared


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ClientRound().timing(env,mode,algorithm)


def _conditional(state, env, mode, algorithm, horizon, theta):
    steps, rest = divmod(horizon,3600)
    if rest or steps < 1:
        raise ValueError("use positive whole visits")
    rows = fw.ClientRound().visits(env,mode,algorithm(env.customer_demand,env,mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))-2*state

    def transform(end):
        return math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash)+end*r.move))
                                  for r in rows))
    return (steps-1)*transform(0)+transform(2)-2*theta*state


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.ClientSession)
    if active:
        model = fw.ClientRound()
        options = model.timing(env,mode,algorithm,trace)
        capital = 2*env.customer_demand.wallet
        trial = dict(initial=0, starting_state="par, flat P1 and two B1 shares, 131072 per site",
                     horizon_seconds=21600, cash_unit="currency", tilt_unit="1/currency",
                     tilts=tuple(k/960 for k in (-4,-3,-2,-1,1,2,3,4)),
                     paths=131072, seed=5701301)
    else:
        model = fw.InactiveSpotPair(b_only=True)
        options = {}
        q = env.size_benchmark
        capital = (fw.position_capital("spot",0,2*q,env.capital_mark)
                   +fw.position_capital("perpetual",-q,q,env.capital_mark,env.initial_margin))
        trial = model.trial(env)
    return dict(kind="finite", model=model, states=model.states(env), initial=0 if active else "stationary",
                capital=capital, trial=trial, conditional=_conditional if active else model.conditional,
                profile_options=options, supplement=supplement)


def _totals(env, mode, size, plan, flow):
    """Expected optional lots, total lots, messages and spread and basis cash.

    Propagate the first fill pair. Conditional on it the last close cost
    separates by book, even when the optimal final decisions are coupled.
    """
    law = env.customer_demand
    lots = volume = tickets = spread = basis = 0
    weights = {}
    for t in (0,1):
        for q,w in ([(law.start, Fraction(1))] if t == 0 else weights.items()):
            for d in law.sides:
                codes = plan.actions[t,q,d]
                p = [flow*law.chances(i)[z] for i,z in enumerate(codes)]
                if t == 0:
                    for a,x in enumerate((1-p[0],p[0])):
                        for b,y in enumerate((1-p[1],p[1])):
                            r = (d[0]*a*size,2+d[1]*b*size)
                            weights[r] = weights.get(r,0)+x*y/4
                for i,z in enumerate(codes):
                    freq = w*p[i]/4
                    lots += size*freq
                    tickets += w*bool(z)/4
                    spread += size*(z%3-2)*freq
                    basis += size*(law.gaps[i]+2)*freq
                    if t:
                        before = abs(q[i]-law.start[i])
                        after = abs(q[i]-law.start[i]+d[i]*size)
                        volume += (w/4-freq)*before+freq*after
                        tickets += (w/4-freq)*bool(before)+freq*bool(after)
    return lots, volume+lots, tickets, spread-volume*(mode == "taker"), basis


def _mean(env, totals):
    lots,volume,tickets,spread,basis = totals
    return spread+basis-env.informed_move*lots-num(env.maker_fee)*volume-num(env.new_cost)*tickets


def _flow(env, mode, plan):
    law = env.customer_demand
    cap = 1/max(*law.activity,*law.immediate)
    w = 3/cap
    a,b,c,d = (_mean(env,_totals(env,mode,1,plan,i/w)) for i in range(4))
    u, v, h = b-a, c-2*b+a, d-3*c+3*b-a
    return (a,w*(u-v/2+h/3),w**2*(v-h)/2,w**3*h/6), cap


def _summary(rows, end=0):
    masses = {}
    for r in rows:
        y = sum(r.cash)+end*r.move
        masses[y] = masses.get(y,0)+r.weight
    m = sum(y*p for y,p in masses.items())
    v,h,k = (sum((y-m)**i*p for y,p in masses.items()) for i in range(2,5))
    return m,v,h,k-3*v*v


def _score(env, rows):
    return sum(r.weight*(sum(r.cash)-env.news_move**2*
                         sum(_variance(q,env.correlation) for q in r.holdings)/64) for r in rows)


def supplement(env, mode, algorithm, profile):
    cells = {"Time per event": "Check 2 books, 1 joint support test, ≤1 action lookup, ≤2 tickets",
             "Memory": "40 action pairs, ≤794 joint states, ≤2 pending tickets",
             "Offline cost": "40 decisions × ≤16 pairs, ≤4160 support transitions"}
    if not isinstance(env.customer_demand,fw.ClientSession):
        cells.update({"Time per event": "1 service check, 0 orders",
                      "Memory": "0 customer plans, 0 pending tickets",
                      "Offline cost": "0 customer decisions"})
        for key in fw.PROFILE_METRICS[15:21]:
            cells[key] = "Zero edge, undefined E, no positive interval"
        cells["Latency class"] = "none"
        return cells
    law = env.customer_demand
    d = algorithm(law,env,mode)
    plan = d.keywords["plan"]
    totals = _totals(env,mode,1,plan,Fraction(1))
    lots, volume = totals[:2]
    m = _mean(env,totals)
    larger = policy(law,env,mode,size=2,estimates=d.keywords["estimates"])
    two = _mean(env,_totals(env,mode,2,larger.keywords["plan"],Fraction(1)))
    (a,b,c,h),cap = _flow(env,mode,plan)
    if (not two > m > 0 > a or a+b+c+h != m or float(m/3600) != profile["edge"]
            or min(b,b+c*cap,b+2*c*cap+3*h*cap**2) <= 0):
        raise ArithmeticError("check flow or clip domain")
    lo, hi = Fraction(0), Fraction(1)
    for _ in range(48):
        x = (lo+hi)/2
        if a+x*(b+x*(c+x*h)) > 0:
            hi = x
        else:
            lo = x
    adverse, f = env.informed_move, num(env.maker_fee)
    a0, f0 = adverse+m/lots, f+m/volume
    text = lambda x: fw.number(float(x))
    calendar = profile["inventory"]["calendar_marginal"]
    risk = env.news_move**2*math.fsum(p*float(_variance(k[:2],env.correlation))
                                     for k,p in calendar.items())
    paid = _score(env,fw.ClientRound().visits(env,mode,d))
    cells.update({
        "Capacity": (f"1, 2 lots earn {text(m)}, {text(two)} per hour, best 2, right E={text((two-m)/m)}. "
                     f"One-lot net score {text(paid)}, calendar E[qᵀΣq]={text(risk)}"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": (f"E={text(-adverse*lots/m)}, a*={text(a0)}, "
                                 f"first nonpositive tick {math.ceil(a0)}"),
        "Flow sensitivity": f"E={text((b+2*c+3*h)/m)}, multiplier*={text((lo+hi)/2)}",
        "Fee sensitivity": (f"E={text(-f*volume/m)}, slope {text(-volume/3600)}/s per tick, "
                            f"f*={text(f0)}, first nonpositive tariff {text(math.ceil(8*f0)/8)}"),
        "Interval sensitivity": f"Left E=0 at 3600 s, right limit {text(m/7200)}/s, no break",
        "Latency class": "min, no finite cutoff with whole-hour skipping"})
    return cells


def _audit(env, mode, forecast, size, start=(0,2), rival=None):
    """Alternative backward check using actual positions and expected ticket surplus.

    Evaluate all four corner outcomes directly. The enlarged neighbouring
    mandates have a free final mark and no terminal restoration bill.
    """
    law = env.customer_demand
    r,v,a = forecast
    c, f = num(env.new_cost),num(env.maker_fee)
    hit = [law.chances(i,r) for i in (0,1)]
    actions = {}
    widths = {"M10": (2,1), "M11": (0,2), "H06": (2,0)}

    def orders(i, t, q, d):
        yield 0,0
        if rival == "M10" and i == 0 and (not t or q[1] == start[1]):
            return
        for n in ((size,) if not rival else range(1,widths[rival][i]+1)):
            after = q[i]+d[i]*n
            if (i == 0 and not -2 <= after-start[0] <= (0 if rival == "H06" else 2)
                    or i == 1 and not 0 <= after <= 4):
                continue
            for z in ACTIONS[mode][1:]:
                yield z,n

    @lru_cache(None)
    def charge(x,y):
        return sum((1+env.correlation*j*k)*(x*j+y*k)**2
                   for j,k in law.sides)*v*v/256

    @lru_cache(None)
    def continuation(t,q):
        if t == 2:
            if rival:
                return 0
            lots = [abs(u-b) for u,b in zip(q,start)]
            return -(f+(mode == "taker"))*sum(lots)-c*sum(map(bool,lots))
        total = 0
        for d in law.sides:
            best = None
            for (i,n),(j,l) in product(orders(0,t,q,d),orders(1,t,q,d)):
                p, w = hit[0][i], hit[1][j]
                score = -c*(bool(i)+bool(j))
                for u,b in ((0,1-p),(n,p)):
                    for s,h in ((0,1-w),(l,w)):
                        if not b*h:
                            continue
                        x,y = q[0]+d[0]*u,q[1]+d[1]*s
                        gain = u*(law.gaps[0]+i%3-f)+s*(law.gaps[1]+j%3-f)
                        gain -= a*(x*d[0]+y*d[1])
                        score += b*h*(gain-charge(x,y)+continuation(t+1,(x,y)))
                if best is None or score > best:
                    best = score
                    actions[t,q,d] = (i,j)
            total += best
        return total/4

    value = continuation(0,start)
    if not rival:
        for x,y in product((-size,0,size),repeat=2):
            continuation(1,(x,2+y))
    return Plan(MappingProxyType(actions),value)


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    forecast = _forecast(env,estimates)
    for n in (2,1):
        d = policy(law,env,mode,size=n,estimates=tuple(estimates))
        actual = d.keywords["plan"]
        check = _audit(env,mode,forecast,n)
        yield f"all orders and objective at {n}", int(actual != check or len(check.actions) != 40), 0
        rows = fw.ClientRound(n).visits(env,mode,d)
        yield f"probability at {n}", abs(sum(row.weight for row in rows)-1), 0
        score = _score(env,rows)
        optimum = _solve(env,mode,n,_forecast(env,truth(env))).value
        yield f"physical score at {n}", abs(score-optimum) if tuple(estimates)==truth(env) else max(0,score-optimum), 0
    model = fw.ClientRound()
    k = fw.compile_policy(model,model.states(env),env,mode,algorithm)
    rates = k.cumulants()
    ref = np.asarray(fw.check_cauchy_derivatives(k,(.006,.008)))
    yield "central moments", max(abs(float(x/3600)-y) for x,y in zip(_summary(rows),rates)), 0
    yield "two contour radii", float(np.max(abs(ref-rates)/np.abs(rates))), 1.e-6
    yield "reset", abs(k.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name,mode):
    env = additional_markets()[name]
    law = env.customer_demand
    d = policy(law,env,mode)
    plan = d.keywords["plan"]
    model = fw.ClientRound()
    rows = model.visits(env,mode,d)
    k = fw.compile_policy(model,model.states(env),env,mode,d)
    tests = {}
    rates = _summary(rows)
    end = _summary(rows,2)
    finite = fw.finite_moments(k,21600)["cumulants"]
    for i,(u,v,x,y) in enumerate(zip(rates,end,k.cumulants(),finite),1):
        tests[f"c{i}"] = u/3600,x
        tests[f"finite{i}"] = 5*u+v,y
    m = rates[0]
    tests["score"] = plan.value,_score(env,rows)
    tests["gap"] = 0,k.relaxation()
    a,v = env.informed_move,env.news_move
    var = 2*(a*a+v*v)
    fourth = 3*var**2-4*(a**4+v**4)

    def mean(fn):
        return sum(row.weight*fn(row) for row in rows)

    fit = fw.joint_convexity(k,3600,"stationary")
    tests["slope"] = 2+mean(lambda r:r.move*sum(r.cash))/(2*var),fit["beta"]
    tests["curvature"] = mean(lambda r:r.move**2*(sum(r.cash)-m))/(fourth+var**2),fit["gamma"]
    totals = _totals(env,mode,1,plan,Fraction(1))
    lots,volume,tickets,spread,basis = totals
    amounts = spread,-num(env.maker_fee)*volume,basis,-a*lots,0,0,0,-num(env.new_cost)*tickets
    for i,x in enumerate(amounts):
        tests[model.channels[i]] = x,mean(lambda r:r.cash[i])
    mass = model.timing(env,mode,d)["calendar_inventory"]

    def occupancy(r,weights):
        changes = [(0,2*weights[1])]
        old = law.start
        for t,(q,z) in enumerate(zip(r.holdings,r.codes)):
            for j in (0,1):
                time = 60*t+(24 if z[j] == 3 else 36)
                changes.append((time,(q[j]-old[j])*weights[j]))
            old = q
        close = 144 if mode=="taker" else 156
        changes.append((close,-sum(y for x,y in changes[1:])))
        return sum(u*v*(3600-max(s,t)) for s,u in changes for t,v in changes)

    for i,(key,w) in enumerate((("perpetual",(1,0)),("stock",(0,1)),("factor",(1,env.correlation)))):
        tests[key] = mean(lambda r:occupancy(r,w))/3600,sum(p*q[i]**2 for q,p in mass.items())

    larger = policy(law,env,mode,size=2)
    tests["capacity"] = (_mean(env,_totals(env,mode,2,larger.keywords["plan"],Fraction(1))),
                         _summary(fw.ClientRound(2).visits(env,mode,larger))[0])

    def gain(**edits):
        from dataclasses import replace
        market = replace(env,**edits)
        return _summary(model.visits(market,mode,_prepare(market, mode, 1, truth(env), plan)))[0]

    tests["fee"] = m-volume/8,gain(maker_fee=.25,taker_fee=.25)
    tests["adverse"] = m-lots,gain(informed_move=a+1)
    tests["news"] = m,gain(news_move=v-1)
    co,cap = _flow(env,mode,plan)
    for i,x in enumerate((0,Fraction(1,5),Fraction(1,2),Fraction(3,4),cap)):
        other = fw.ClientSession(law.gaps,tuple(t*x for t in law.activity),
                                 tuple(t*x for t in law.immediate),law.reach)
        tests[f"flow{i}"] = sum(t*x**j for j,t in enumerate(co)),gain(customer_demand=other)
    return tests


@lru_cache(maxsize=8)
def _idle(name):
    env = fw.market_preset(name)
    model = fw.InactiveSpotPair(b_only=True)
    k = fw.compile_policy(model,model.states(env),env,"mixed",policy)
    common = name == "Common"
    intensity = env.touch_rate if common else env.hit_intercept*math.exp(env.kappa*env.half_spread)
    informed = sum(w*env.informed_chance(n) for n,w in env.size_law)
    news = env.news_rate*env.news_move**2
    jump = 2*intensity*informed*env.informed_move**2
    var = news+jump+(17/16 if common else 1)*env.sigma**2
    fourth = news*env.news_move**2+jump*env.informed_move**2
    if common:
        fourth += 3*(env.sigma**4+jump**2)/(4*env.signal_rate)
    q = env.size_benchmark
    return (q*q*var,q**4*fourth),k.cumulants()[1::2]


@lru_cache(maxsize=3)
def _preference(name):
    env = additional_markets()[name]
    forecast = _forecast(env,truth(env))
    rivals = {}
    for peer,starts in (("M10",[(0,2)]),("M11",product(range(3),range(5))),
                        ("H06",product(range(3),(0,)))):
        rivals[peer] = max(_audit(env,"mixed",forecast,1,q,peer).value for q in starts)
    benefit = _solve(env,"mixed",1,forecast).value-max(rivals.values())
    paid = _verify(name,"mixed")["score"][1]
    if benefit <= 0 or max(rivals.values()) != rivals["H06"]:
        raise ArithmeticError("the claimed customer preference needs review")
    return benefit,paid-rivals["H06"]


def claims():
    points = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    def claim(key):
        return dict(points=points,formula=lambda p:_verify(**p)[key][0],
                    reference=lambda p:_verify(**p)[key][1])
    names = ("c1","c2","c3","c4","finite1","finite2","finite3","finite4","score","gap",
             "perpetual","stock","factor",*fw.ClientRound.channels,"slope","curvature","capacity",
             "fee","adverse","news","flow0","flow1","flow2","flow3","flow4")
    result = {key:claim(key) for key in names}
    result["preference"] = dict(points=[dict(name=n) for n in additional_markets()],
                                formula=lambda p:_preference(**p)[0],
                                reference=lambda p:_preference(**p)[1])
    for i in range(2):
        result[f"idle{2*i+2}"] = dict(points=[dict(name=n) for n in fw.PRESET_ROWS],
                                       formula=lambda p,i=i:_idle(**p)[0][i],
                                       reference=lambda p,i=i:_idle(**p)[1][i])
    return result


def verification_cases():
    extra = additional_markets()
    evaluations = {mode:{} for mode in fw.MODE_NAMES}
    timing = {mode:[] for mode in fw.MODE_NAMES}
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(v,orders):
                timing[mode].append((v,env))
                if v.stage == 0:
                    for bad in (v._replace(secured=False),v._replace(pending=(1,)),
                                v._replace(time=v.time+.001),v._replace(holdings=(0,3))):
                        timing[mode].append((bad,env))
            obj = evaluations[mode][name] = experiment(env,mode,trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(obj["states"][0],env),env))
    # Both +8 moves require the initial (+1, +1) customer directions here.
    # The one-lot maker quotes P1 alone on that pair, so no B1 purchase is possible.
    env = extra["Reliable immediate depth"]
    marks, sides = (8200, 8200), (-1, -1)
    bad = fw.ClientWindow(60, 72, 1, marks, sides, (0, 3),
                          env.customer_demand.quotes(marks, sides), (), True)
    if policy(bad, env, "maker"):
        raise ArithmeticError("customer report includes an unsubmitted purchase")
    timing["maker"].append((bad, env))
    law = env.customer_demand
    par, sides = (8192, 8192), (1, -1)
    opening = fw.ClientWindow(0, 12, 0, par, sides, law.start, law.quotes(par, sides), (), True)
    if len(policy(opening, env, "maker", estimates=(env.kappa, 10, 1))) != 2:
        raise ArithmeticError("missing customer orders")
    if policy(opening, env, "maker", estimates=(env.kappa, 10, True)):
        raise ArithmeticError("Boolean markout matched a cached customer plan")
    env = extra["Overlapping risks"]
    law = env.customer_demand
    marks, sides = (8196, 8196), (-1, 1)
    view = fw.ClientWindow(60, 72, 1, marks, sides, law.start, law.quotes(marks, sides), (), True)
    short = np.float32(8.515307)
    for news, books in ((short, ("P1", "B1")), (float(short), ("P1",)), (short, ("P1", "B1"))):
        orders = policy(view, env, "maker", estimates=(env.kappa, news, 2))
        if tuple(order.book for order in orders) != books:
            raise ArithmeticError("different customer forecasts reused the same order")
    return dict(definitions=definitions(),additional_markets=extra,unavailable={},prepare=gc.collect,
                evaluations=evaluations,timing=timing,claims=claims())


def definitions():
    result = {}
    roi = ("Coefficients of D(z)^(N−1)B(z), cell k/(8C) in tick-lot units. "
           "Strict loss, lower quantiles, fractional ES. Idle qΔS_B/C.")
    asymptotic = ("Mean +Θ(Nm/C), SD +Θ(√(NV)/C), signed skew and excess follow T₃ and T₄ at "
                  "Θ(N⁻½), Θ(N⁻¹). Outer quantile gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD). "
                  "−log loss +Θ(NLι). Idle symmetric with SD +Θ(q√(Tv₀)/C).")
    for mode in fw.MODE_NAMES:
        skew = "Positive" if mode == "maker" else "Negative on Patient, positive elsewhere"
        kurt = ("Negative on Reliable, positive elsewhere" if mode == "maker"
                else "Positive on Overlapping, negative elsewhere")
        result[mode] = {
            "Edge rate": ("m/L. Idle zero.", "Positive Θ((λ−λ*)/L) near activity break.", "exact"),
            "Sources of edge": ("(S,−fZ,H,−aO,0,0,0,−cJ)/L, zero idle.",
                                "Spread −Θ(O/L), fee −Θ(fZ/L), basis +Θ(H/L), response −Θ(aO/L), "
                                "messages −Θ(cJ/L), others zero locally.", "exact"),
            "Variance rate": ("V/L. Idle q²v₀.", "Positive Θ(1/L) locally, idle Θ(q²v₀).", "exact"),
            "Sharpe rate": ("m/√(LV). Idle zero.", "Positive Θ((λ−λ*)/√(LV)) near break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+" Θ(L) locally, zero idle.", "exact"),
            "Kurtosis time": ("L g₄/V².", kurt+" Θ(L) locally, positive idle.", "exact"),
            "Terminal loss exponent": ("−min log D(z)/L on 0<z≤1.",
                                       "Positive Θ(m²/(LV)) near break, zero idle.", "numeric"),
            "Drawdown exponent": ("D(exp(−R*/8))=1 for R*>0, in tick-lot units.",
                                  "Positive Θ(m/V) near break, zero idle.", "numeric"),
            "Tail class": ("Bounded visit supports. Idle Brownian moves with compound jumps.",
                           "Extrema ±Θ(N) cash. Idle unbounded with every finite tilt.", "exact"),
            "Decision-horizon convexity": ("β=2+E[YX]/(2w₂), Γ=Cov(Y,X²)/(w₄+w₂²). Idle q, 0.",
                                             "Locally β +Θ(1) lots, Γ −Θ(1) lots per tick.", "exact"),
            "Relaxation-horizon convexity": ("Absent on renewal and singleton laws. Common q, 0.",
                                               "Common slope +Θ(q), curvature zero.", "exact"),
            "Inventory": ("Time law of A, B and A+ρB. RMS by second moments. Instant phase reset. "
                          "Idle B only, A=0, Common relaxation 1/(2r₀).",
                          "Bounds Θ(1) lots. A RMS +Θ(√(60/L)) as idle time grows, B and factor "
                          "+Θ(1) for fixed positive ρ. Idle B constant.", "exact"),
            "Capital": ("Two site allotments. Idle (2+initial margin)qP₀.",
                        "Positive Θ(P₀) at fixed lots and buffers in notional units.", "exact"),
            "One-day ROI": (roi,asymptotic,"numeric"),
            "Thirty-day ROI": (roi,asymptotic,"numeric"),
            "Capacity": ("Right E=(m₂−m)/m, compare clips with a fresh solve. "
                         "Show unit score and calendar risk. Idle zero edge.",
                         "Positive Θ(1) locally, cap two lots.", "exact"),
            "Volatility sensitivity": ("∂m/∂v=0 with fixed menu. Idle E undefined.", "Identically zero.", "exact"),
            "Toxicity sensitivity": ("−aO/m, break a+m/O. Idle E undefined.",
                                     "Negative Θ(aO/m) through positive edge.", "exact"),
            "Flow sensitivity": ("P′(1)/m. First root of P by bisection. Idle E undefined.",
                                 "Positive Θ(λ/(λ−λ*)) near break.", "numeric"),
            "Fee sensitivity": ("−fZ/m, break f+m/Z. Idle E undefined.",
                                "Negative Θ(fZ/m) through positive edge.", "exact"),
            "Interval sensitivity": ("m/(L ceil(Δ/L)) under reserved callbacks, idle E undefined.",
                                     "Zero on steps, positive rate Θ(m/Δ) for large Δ.", "exact"),
            "Latency class": ("Supremum over profitable admission spacings. Idle none.",
                              "Unbounded under skipping, min.", "exact"),
            "Time per event": ("Check the joint mark and inventory, both touches and the action.", "Θ(1) with two markets.", "exact"),
            "Memory": ("G actions and Gₛ joint mark and inventory states.", "Θ(G+Gₛ) stored entries.", "exact"),
            "Offline cost": ("Four corners and at most K² joint tickets per decision, plus reachable states.",
                             "Θ(GK²+Gₛ) with fixed branching and bounded inputs.", "exact")}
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
