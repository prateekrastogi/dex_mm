"""H10. Buy spot to hedge confirmed customer shorts, or wait for another customer."""

import argparse
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import lru_cache
import gc
import json
import math
from pathlib import Path
import sys
from types import MappingProxyType

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
CODES = {"maker": (1,2), "taker": (0,), "mixed": (0,1,2)}
SILENT = (-1,0)


def additional_markets():
    return {name: fw.impact_preset(name, opening=18, offset=b, response=h, news=v, adverse=a,
                                   passive=tuple(p/16 for p in post), immediate=tuple(u/16 for u in take),
                                   reach=r/64, recovery=rho, activity=.75)
            for name,b,h,v,a,post,take,r,rho in (
                ("Slow refill",6,6,11,2,(7,15,8),(12,7,10),36,.25),
                ("Narrow response",6,3,12,3,(12,14,9),(11,11,12),25,.5),
                ("Costly delay",4,6,15,3,(9,7,9),(10,7,13),36,.5))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def forecast(env, estimates):
    k, v, a = fw.execution_estimates(estimates)
    if min(k, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), v, a


@dataclass(frozen=True, eq=False)
class Plan:
    env: object
    mode: str
    estimates: tuple
    clip: int
    rights: str = "full"
    tickets: MappingProxyType = field(init=False)
    value: Fraction = field(init=False)
    authorized: frozenset = field(init=False)

    def __post_init__(self):
        if not isinstance(self.mode, str) or self.mode not in CODES:
            raise ValueError("unknown execution role")
        if self.rights not in ("full", "one", "fresh", "none"):
            raise ValueError("unknown hedge rights")
        fw.ImpactRound(clip=self.clip).states(self.env)
        estimates = fw.execution_estimates(self.estimates)
        tickets, value = _optimum(self.env, self.mode, self.clip, estimates, self.rights)
        object.__setattr__(self, "estimates", estimates)
        object.__setattr__(self, "tickets", MappingProxyType(tickets))
        object.__setattr__(self, "value", value)
        keys = self.env.customer_demand.supported_tickets(tickets) if tickets else ()
        object.__setattr__(self, "authorized", frozenset(keys))

    def __call__(self, state, env, mode):
        return policy(state,env,mode,prepared=self)


def _optimum(env, mode, clip, estimates, rights):
    """Backward values. A restricted right changes only the set of legal spot dates."""
    law = env.customer_demand
    r,v,a = forecast(env,estimates)
    f,c = map(num,(env.maker_fee,env.new_cost))
    risk = v*v/32
    tickets = {}

    @lru_cache(None)
    def value(t, short, stock, debt, blocked=False):
        if t == 4:
            return -(mode == "taker")*(short+stock)-c*((short>0)+(stock>0))
        q = short-stock
        cap = (clip,q,min(q,1),q)[t]
        if t in (1,3) and (rights == "none" or blocked or (rights == "one" and stock)):
            cap = 0

        def next_value(n):
            if t == 0:
                return value(1,n,0,0)
            if t == 3:
                return value(4,short,stock+n,0)-risk*(q-n)**2
            if t == 1:
                return (sum(p*value(2,short,n,d) for d,p in law.after_gate(law.response*n))
                        -risk*(q-n)**2)
            return sum(p*value(3,short-n,stock,d,rights == "fresh" and not n)
                       for d,p in law.after_gate(debt))

        future = [next_value(n) for n in range(cap+1)]
        best, order = future[0], SILENT
        for size in range(1,cap+1):
            for i in CODES[mode]:
                unit = (law.opening+i-a/4-2*f,i-2-2*f,law.offset+i,i-2-debt-2*f)[t]
                mass = law.fills(t,(i,size),reach=r)
                score = sum(p*(unit*n+future[n]) for n,p in enumerate(mass))-c
                if score > best:
                    best, order = score,(i,size)
        if rights == "full":
            tickets[t,short,stock,debt] = order
        return best

    score = value(0,0,0,0)
    return tickets, score


def solve(env, mode, clip, estimates, *, rights="full"):
    return Plan(env, mode, estimates, clip, rights)


_prepare = lru_cache(maxsize=128)(solve)


def _valid(view, plan):
    if (type(view) is not fw.ImpactWindow or view.secured is not True
            or type(view.pending) is not tuple or view.pending
            or type(view.touches) is not tuple or len(view.touches) != 2
            or any(type(x) is not int or x.bit_length() > 53 for x in view[:7])
            or any(type(touch) is not fw.Touch or any(type(x) is not int or x.bit_length() > 53
                   for x in (touch.bid,touch.ask,touch.bid_lots,touch.ask_lots)) for touch in view.touches)):
        return False
    s,u,t,mark,short,stock,debt = view[:7]
    law = plan.env.customer_demand
    if (not 0 <= s < 2**53-3600 or u != s+12 or not 0 <= t <= 4 or s%3600 != 60*t
            or not 0 <= stock <= short <= plan.clip or (not t and short) or (t < 2 and stock)
            or not 0 <= debt <= stock*law.response or debt % law.response
            or (t in (2,3) and debt and debt != stock*law.response)
            or (t == 1 and mark == plan.env.capital_mark)
            or abs(mark-plan.env.capital_mark) > 32*(0,1,2,2,3)[t]):
        return False
    return view.touches == law.touches(t,mark,debt)


def policy(state, env, mode, *, clip=None, estimates=None, prepared=None):
    law = env.customer_demand
    if not isinstance(law, fw.ImpactSession) or not isinstance(mode, str) or mode not in CODES:
        return ()
    if clip is not None and (type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        inputs = None if estimates is None else fw.execution_estimates(estimates)
        if prepared is None:
            if inputs is None:
                inputs = fw.execution_estimates(truth(env))
            prepared = _prepare(env, mode, 2 if clip is None else clip, inputs)
        elif (type(prepared) is not Plan or prepared.rights != "full"
              or prepared.env != env or prepared.mode != mode
              or clip is not None and clip != prepared.clip
              or inputs is not None and inputs != prepared.estimates):
            return ()
    except ValueError:
        return ()
    if state is law:
        return prepared
    return _orders(state, env, mode, prepared=prepared)


def _orders(state, env, mode, *, prepared):
    law = env.customer_demand
    if not _valid(state,prepared):
        return ()
    t,mark,short,stock,debt = state[2:7]

    def order(book, side, limit, n):
        return law.books[book],fw.QuoteIntent(side,limit+side*env.maker_fee,n,
                      good_through=state.source+42,reduce_only=bool(book and t))

    if t == 4:
        return tuple(order(book,side,mark+side*int(mode == "taker"),n)
                     for book,side,n in ((0,-1,stock),(1,1,short)) if n)
    key = t, short, stock, debt
    if key not in prepared.authorized:
        return ()
    code,n = prepared.tickets[key]
    if not n:
        return ()
    book = int(t%2 == 0)
    side = 1 if t else -1
    touch = state.touches[book]
    price = (touch.ask if side > 0 else touch.bid)-side*code
    return (order(book,side,price,n),)


def robust_policy(env, mode, kappa, volatility, markout):
    plan = policy(env.customer_demand,env,mode,estimates=(kappa,volatility,markout))
    gc.collect()
    return plan


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.ImpactRound().timing(env,mode,algorithm)


def _rows(env, mode, plan):
    return fw.ImpactRound(clip=plan.clip).visits(env,mode,plan)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand,fw.ImpactSession):
        return 0.
    n,part = divmod(horizon,3600)
    if part:
        raise ValueError("use complete paid service hours")
    rows = _rows(env,mode,algorithm(env.customer_demand,env,mode))
    if theta is None:
        return n*float(sum(row.weight*sum(row.cash) for row in rows))
    return n*math.log(math.fsum(float(row.weight)*math.exp(theta*float(sum(row.cash)))
                                for row in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand,fw.ImpactSession)
    if active:
        model = fw.ImpactRound()
        states = model.states(env)
        options = model.timing(env,mode,algorithm,trace)
        capital = 2*env.customer_demand.wallet
        start = "flat at par before a client sale, separate stock and margin balances"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded",upper="bounded",constant_wealth_path=True,
                                 basis="no client and hedge appointments, both accounts flat"),
                       convexity_at=lambda h:dict(status="exact",beta=0.,gamma=0.))
        capital = (fw.position_capital("spot",0,2*env.size_benchmark,env.capital_mark)
                   +fw.position_capital("perpetual",-2*env.size_benchmark,0,
                                        env.capital_mark,env.initial_margin))
        start = "flat accounts without a client service"
    trial = dict(initial=0,starting_state=start,horizon_seconds=4*env.decision,cash_unit="currency",
                 tilt_unit="1/currency",tilts=tuple(i/1024 for i in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64,seed=6004011)
    return dict(kind="finite",model=model,states=states,initial=0,capital=capital,trial=trial,
                profile_options=options,supplement=supplement,conditional=_conditional)


def _smaller(env,mode,plan):
    return policy(env.customer_demand,env,mode,estimates=plan.estimates,clip=1)


def _totals(rows):
    """Cash, opening lots, spot lots, surcharge, total exposure and squared exposure."""
    gain = sales = stock = extra = exposure = risk = 0
    for row in rows:
        z,l,w,m = row.fills
        p = row.weight
        gain += p*sum(row.cash)
        sales += p*z
        stock += p*(l+m)
        extra += p*m*row.debts[1]
        exposure += p*(2*(z-l)-w-m)
        risk += p*((z-l)**2+(z-l-w-m)**2)
    return gain,sales,stock,extra,exposure,risk


def supplement(env, mode, algorithm, profile):
    cells = {"Time per event":"One book pair, ≤1 support check and ≤1 ticket lookup, at most two orders",
             "Memory":"≤22 decisions, ≤22 supported keys and one outstanding order per book",
             "Offline cost":"≤22 states × (≤7 choices and one support pass) × ≤3 sizes × ≤2 recoveries"}
    law = env.customer_demand
    if not isinstance(law,fw.ImpactSession):
        for key in fw.PROFILE_METRICS[15:21]:
            cells[key] = "Zero gain, undefined E, no positive interval"
        cells.update({"Latency class": "none", "Time per event": "1 service check, 0 orders",
                      "Memory": "0 decision cells, 0 live orders", "Offline cost": "0 hedge solves"})
        return cells
    plan = algorithm(law,env,mode)
    one = _totals(_rows(env,mode,_smaller(env,mode,plan)))[0]
    gain,z,h,extra,_,risk = _totals(_rows(env,mode,plan))
    if not (gain > 0 and z and math.isclose(float(gain/3600),profile["edge"],rel_tol=1.e-12)):
        raise ArithmeticError("check the positive opening rule against the paid ledger")
    f,c = num(env.maker_fee),num(env.new_cost)
    a,v = env.informed_move,env.news_move
    volume = 2*(z+h)
    a0,fee0 = a+4*gain/z, f+gain/volume
    fmt = lambda x:fw.number(float(x))
    abreak = f"first nonpositive tick {math.ceil(a0)}" if a0 <= 32 else "outside support"
    fbreak = f"first nonpositive eighth {math.ceil(8*fee0)}/8" if fee0 <= 16 else "outside support"
    best = "1" if one > gain else "2" if gain > one else "both"
    cells.update({
        "Capacity": (f"1, 2 lots earn {fmt(one)}, {fmt(gain)} per hour, best {best}, "
                     f"left E={fmt(2*(gain-one)/gain)}. Score {fmt(gain-v*v*risk/32)}, "
                     f"paid response {fmt(extra)}"),
        "Volatility sensitivity": "E=0 with the ticket map fixed, no break",
        "Toxicity sensitivity": f"E={fmt(-a*z/(4*gain))}, a*={fmt(a0)}, {abreak}",
        "Flow sensitivity": f"E={fmt((gain+c)/gain)}, activity break {fmt(law.activity*c/(gain+c))}",
        "Fee sensitivity": (f"E={fmt(-f*volume/gain)}, slope {fmt(-volume/3600)}/s per tick, "
                            f"f*={fmt(fee0)}, {fbreak}"),
        "Interval sensitivity": f"Left E=0 at 3600 s, right limit {fmt(gain/7200)}/s, no break",
        "Latency class": "min, unbounded admission spacing by skipping complete hours"})
    return cells


def _check_plan(plan):
    """Independent marginal values with fees paid at their actual dates."""
    env,mode,N = plan.env,plan.mode,plan.clip
    law = env.customer_demand
    r,v,a = forecast(env,plan.estimates)
    f,c = map(num,(env.maker_fee,env.new_cost))
    R = v*v/32
    h,rho = law.response,law.recovery
    checked = {}

    def optimize(t,s,y,d,cap,outcomes):
        base = outcomes[0]
        profits = {SILENT:base}
        for i in CODES[mode]:
            key = (0,1,2,1)[t]
            hit = law.immediate[key] if not i else law.passive[key]*(r if i==2 else 1)
            if not t:
                hit *= law.activity
            unit = (law.opening+i-a/4,i-2,law.offset+i,i-2-d)[t]-f
            for n in range(1,cap+1):
                surplus = (outcomes[1]+unit+3*(outcomes[n]+n*unit))/4-base
                profits[i,n] = base+hit*surplus-c
        choice = min(profits,key=lambda k:(-profits[k],k[1],k[0]))
        # The full grid above zero-probability transitions still prices both
        # outcomes. Only record actions on the support of the recovery law.
        if (rho > 0 and d == 0) or (rho < 1 and d == h*y):
            checked[t,s,y,d] = choice
        return profits[choice]

    def close(s,y):
        return -(f+(mode=="taker"))*(s+y)-c*((s>0)+(y>0))

    late = {}
    internal = {}
    for s in range(N+1):
        for y in range(s+1):
            for d in {0,h*y}:
                outcomes = [close(s,y+m)-R*(s-y-m)**2 for m in range(s-y+1)]
                late[s,y,d] = optimize(3,s,y,d,s-y,outcomes)
    for s,y,d in late:
        limit = min(1,s-y)
        outcomes = [rho*late[s-w,y,0]+(1-rho)*late[s-w,y,d] for w in range(limit+1)]
        internal[s,y,d] = optimize(2,s,y,d,limit,outcomes)
    first = []
    for z in range(N+1):
        outcomes = [rho*internal[z,l,0]+(1-rho)*internal[z,l,h*l]-R*(z-l)**2
                    for l in range(z+1)]
        first.append(optimize(1,z,0,0,z,outcomes))
    expected = optimize(0,0,0,0,N,first)
    if checked != plan.tickets or expected != plan.value:
        raise ArithmeticError("a different legal ticket or value wins at actual fee dates")
    return expected


def _moments(rows):
    series = [(sum(row.cash),row.weight) for row in rows]
    m = sum(p*y for y,p in series)
    v,g,h = [sum(p*(y-m)**i for y,p in series) for i in (2,3,4)]
    return m,v,g,h-3*v*v


def _accounts(env, mode, rows):
    """Validate channel attribution using signed quantities and all six prices."""
    law = env.customer_demand
    fee,c = num(env.maker_fee),num(env.new_cost)
    cross = int(mode=="taker")
    totals = [0]*8
    for row in rows:
        z,l,w,m = row.fills
        o,j,k = row.signs
        i,p,u,b = (i for i,n in row.tickets)
        _,d,e = row.debts
        s0 = int(env.capital_mark)
        s1 = s0+env.informed_move*o
        s2 = s1+env.news_move*j
        s3 = s2+env.news_move*k
        quantity = (-z,l,w,m,-l-m,z-w)
        marks = (s0,s1,s2,s2,s3,s3)
        mid = (s0+law.opening+2,s1,s2-law.offset-2,s2+Fraction(d,2),s3+Fraction(e,2),s3)
        prices = (s0+law.opening+i,s1+2-p,s2-law.offset-u,s2+2+d-b,s3-cross,s3+cross)
        spread = sum(q*(a-x) for q,a,x in zip(quantity,mid,prices))
        basis = sum(q*(s-a) for q,s,a in zip(quantity,marks,mid))
        volume = sum(map(abs,quantity))
        charged = sum(n>0 for _,n in row.tickets)+sum(q!=0 for q in quantity[-2:])
        selection = z*(s0-s1)
        news = (l-z)*(s2-s1)+(l+m-z+w)*(s3-s2)
        flow = (spread,-fee*volume,basis,selection,news,0,0,-c*charged)
        actual = -sum(q*x for q,x in zip(quantity,prices))-fee*volume-c*charged
        if sum(row.cash)!=actual or row.cash!=flow or s3-s0!=row.move:
            raise ArithmeticError("unreconciled customer, hedge or terminal sale")
        for n,x in enumerate(flow):
            totals[n] += row.weight*x
    return tuple(totals)


def _rates(env, mode, plan):
    model = fw.ImpactRound()
    full = fw.compile_policy(model,model.states(env),env,mode,plan)
    _,k = full.long_run_class()
    return full,k


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    plan = algorithm(law,env,mode)
    for choice in (_smaller(env,mode,plan),plan):
        label = str(choice.clip)
        yield "optimal map "+label,abs(choice.value-_check_plan(choice)),0
        rows = _rows(env,mode,choice)
        yield "complete paths "+label,abs(sum(row.weight for row in rows)-1),0
        yield "two ledgers "+label,abs(sum(_accounts(env,mode,rows))-_totals(rows)[0]),0
    _,kernel = _rates(env,mode,plan)
    rates = kernel.cumulants()
    yield "hourly cumulants",max(abs(float(x/3600)-y) for x,y in zip(_moments(rows),rates)),0
    ref = np.asarray(fw.check_cauchy_derivatives(kernel,(.003,.005)))
    yield "two radii",float(np.max(abs(ref-rates)/np.abs(rates))),1.e-6
    yield "renewal",abs(kernel.relaxation()),0


def _regression(env, rows):
    gain,z,_,_,q,_ = _totals(rows)
    a,v = env.informed_move,env.news_move
    A = a*a+2*v*v
    B = 4*(2*a*a*v*v+v**4)
    beta = (a*((gain+num(env.new_cost))/4-15*a*z/16)-v*v*q)/(2*A)
    return beta,-a*v*v*q/(2*B+4*A*A)


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    plan = policy(law,env,mode)
    rows = _rows(env,mode,plan)
    full,k = _rates(env,mode,plan)
    tests = {}
    cumulants = _moments(rows)
    finite = fw.finite_moments(full,14400)["cumulants"]
    for j,(x,y,w) in enumerate(zip(cumulants,k.cumulants(),finite),1):
        tests[f"c{j}"] = x/3600,y
        tests[f"finite{j}"] = x*4,w
    for j,(key,x) in enumerate(zip(fw.ImpactRound.channels,_accounts(env,mode,rows))):
        tests[key] = x,sum(row.weight*row.cash[j] for row in rows)
    paid,z,h,extra,q,risk = _totals(rows)
    a,v = env.informed_move,env.news_move
    tests["value"] = paid-v*v*risk/32,_check_plan(plan)
    tests["selection"] = z/4,sum(row.weight*row.signs[0]*row.fills[0] for row in rows)
    tests["response"] = extra,sum(row.weight*(row.debts[1]+2-row.tickets[3][0])*row.fills[3]
                                  for row in rows)-sum(row.weight*(2-row.tickets[3][0])*row.fills[3]
                                                       for row in rows)
    cal = fw.ImpactRound().timing(env,mode,plan)["calendar_inventory"]
    seconds = [0,0,0]
    for row in rows:
        last = 264 if mode == "taker" else 270
        t0,t1,t2,t3 = [i*60+(24 if code==0 else 30) for i,(code,n) in enumerate(row.tickets)]
        s,l,w,m = row.fills
        seconds[0] += row.weight*(l*l*(t3-t1)+(l+m)**2*(last-t3))
        seconds[1] += row.weight*(s*s*(t2-t0)+(s-w)**2*(last-t2))
        seconds[2] += row.weight*(s*s*(t1-t0)+(s-l)**2*(t2-t1)
                                  +(s-l-w)**2*(t3-t2)+(s-l-w-m)**2*(last-t3))
    for i,key in enumerate(("stock","short","net")):
        tests[key] = seconds[i]/3600,sum(p*s[i]**2 for s,p in cal.items())
    tests["reset"] = 0,k.relaxation()
    fit = fw.joint_convexity(k,3600,"stationary")
    beta,gamma = _regression(env,rows)
    tests["slope"] = beta,fit["beta"]
    tests["curvature"] = gamma,fit["gamma"]
    smaller = _smaller(env,mode,plan)
    small = _rows(env,mode,smaller)
    tests["clip"] = _moments(small)[0],_check_plan(smaller)+v*v*_totals(small)[-1]/32

    def frozen(**changes):
        other = replace(env,**changes)
        # The intervention changes execution costs or flow with decisions fixed.
        fixed = fw.bind_policy(_orders, prepared=plan)
        return _totals(fw.ImpactRound(clip=plan.clip).visits(other,mode,fixed))[0]

    tests["fee"] = paid-(z+h)/4,frozen(maker_fee=.25,taker_fee=.25)
    tests["adverse"] = paid-z/4,frozen(informed_move=a+1)
    tests["volatility"] = paid,frozen(news_move=v+1)
    c = num(env.new_cost)
    for i,x in enumerate((0,Fraction(1,2),1,c*law.activity/(paid+c))):
        tests[f"flow{i}"] = (paid+c)*x/law.activity-c,frozen(customer_demand=replace(law,activity=x))
    return tests


@lru_cache(maxsize=9)
def _comparison(name, level):
    base = additional_markets()[name]
    env = replace(base,customer_demand=replace(base.customer_demand,activity=Fraction(level,8)))
    law = env.customer_demand
    mode = "mixed"
    result = {}
    for rights in ("full","one","fresh","none"):
        value = solve(env,mode,2,truth(env),rights=rights).value
        # Evaluate the analytic slope at the other endpoint, including the fixed message.
        other = replace(env,customer_demand=replace(law,activity=1))
        c = num(env.new_cost)
        endpoint = solve(other,mode,2,truth(other),rights=rights).value
        result[rights] = (endpoint+c)*law.activity-c,value
    if not result["full"][1] > result["one"][1] >= result["fresh"][1] >= result["none"][1]:
        raise ArithmeticError("no strict comparison against the enlarged hedge mandates")
    return result


@lru_cache(maxsize=24)
def _recovery(name, eighths):
    base = additional_markets()[name]
    env = replace(base,customer_demand=replace(base.customer_demand,recovery=Fraction(eighths,8)))
    law = env.customer_demand
    R,c,f = Fraction(env.news_move**2,32),num(env.new_cost),num(env.maker_fee)
    def gain(d):
        hits = law.immediate[1],law.passive[1],law.passive[1]*law.reach
        return max([0]+[p*(R-d-2+i-2*f)-c for i,p in enumerate(hits)])
    delta = (1-law.immediate[2])*(gain(0)-(gain(0)-gain(law.response))*(1-law.recovery)**2)
    slope = {"Slow refill":Fraction(9,16)*max(15*delta/64,15*delta/16-Fraction(3735,16384)),
             "Narrow response":Fraction(9,16)*7*delta/8,
             "Costly delay":Fraction(27,64)*7*delta/64}[name]
    plan = policy(law,env,"mixed")
    rival = solve(env,"mixed",2,truth(env),rights="one")
    return {"refill":(law.activity*slope,_check_plan(plan)-rival.value)}


def claims():
    def checked(key, fn, points):
        return dict(points=points,formula=lambda p:fn(**p)[key][0],reference=lambda p:fn(**p)[key][1])
    cases = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    levels = [dict(name=n,level=i) for n in additional_markets() for i in (5,6,7)]
    gates = [dict(name=n,eighths=i) for n in additional_markets() for i in (0,1,2,4,6,8)]
    return {key:checked(key,fn,points) for fn,points in (
        (_verify,cases),(_comparison,levels),(_recovery,gates)) for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m:{} for m in fw.MODE_NAMES}
    timing = {m:[] for m in fw.MODE_NAMES}
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view,orders):
                timing[mode].append((view,env))
                for bad in (view._replace(secured=False),view._replace(pending=(1,)),
                            view._replace(time=view.time+1),view._replace(stock=3),
                            view._replace(debt=-1),view._replace(touches=())):
                    if policy(bad,env,mode):
                        raise ArithmeticError("unauthorized hedge release")
                    timing[mode].append((bad,env))
            obj = evaluations[mode][name] = experiment(env,mode,trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0,env),env))
    env = extra["Slow refill"]
    law = env.customer_demand
    view = fw.ImpactWindow(0,12,0,8192,0,0,0,law.touches(0,8192,0),secured=True)
    single = policy(law, env, "mixed", clip=1)
    for prepared in (None, single):
        for bad in (True, 1., np.uint8(1)):
            if policy(view, env, "mixed", clip=bad, prepared=prepared):
                raise ArithmeticError("invalid cap reused the one-lot plan")
    expanded = replace(single, clip=2)
    for plan in (single, expanded):
        ((book, order),) = plan(view, env, "mixed")
        if book != "P1" or order.size != plan.clip:
            raise ArithmeticError("opening retained the wrong hedge rights")
    short = np.float32(10.198039)
    late = fw.ImpactWindow(180,192,3,8205,2,0,0,law.touches(3,8205,0),secured=True)
    for v, n in ((short, 1), (float(short), 2), (short, 1)):
        ((book, order),) = policy(late, env, "taker", estimates=(env.kappa, v, 2))
        if book != "A1" or order.size != n:
            raise ArithmeticError("hedge reused a different forecast")
    env = extra["Costly delay"]
    law = env.customer_demand
    first = fw.ImpactWindow(60,72,1,8195,1,0,0,law.touches(1,8195,0),secured=True)
    plan = policy(law, env, "taker")
    if not plan(first,env,"taker") or plan(first._replace(short=2),env,"taker"):
        raise ArithmeticError("first hedge must respect the elected opening size")
    return dict(definitions=definitions(),additional_markets=extra,unavailable={},
                evaluations=evaluations,timing=timing,claims=claims(),prepare=gc.collect)


def definitions():
    roi = ("N hours, ROI k/(8C) with mass [uᵏ]D(u)ᴺ. Strict loss and first CDF crossings, "
           "split the last ES atom.")
    scale = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew +Θ(N⁻½), excess signed as T₄ Θ(N⁻¹), "
             "outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
    result = {}
    for mode in fw.MODE_NAMES:
        sign = {"maker":"Negative on Narrow response, positive elsewhere",
                "taker":"Positive on Costly delay, negative elsewhere",
                "mixed":"Positive on Costly delay, negative elsewhere"}[mode]
        result[mode] = {
            "Edge rate": ("M/L over one settlement hour.", "Positive Θ((x−x*)/L) near break, zero idle.", "exact"),
            "Sources of edge": ("E[(P,−2f(z+l+m),B,−aoz,−v(jq₁+kq₂),0,0,−cJ)]/L.",
                                "Spread −Θ(x/L), basis +Θ(x/L), fees −Θ(fx/L), selection −Θ(ax/L), "
                                "messages −Θ(c(1+x)/L), others zero, idle zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(x/L) at low activity with fixed orders, zero idle.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)/√L) locally, undefined idle.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Positive Θ(L) locally, undefined idle.", "exact"),
            "Kurtosis time": ("L g₄/V².", sign+", Θ(L) locally, undefined idle.", "exact"),
            "Terminal loss exponent": ("−min log D(u)/L over 0<u≤1.",
                                       "Positive Θ(M²/(LV)) near break, infinite idle.", "numeric"),
            "Drawdown exponent": ("D(exp(−R*/8))=1 at R*>0.",
                                  "Positive Θ(M/V) near break, infinite idle.", "numeric"),
            "Tail class": ("Finite set of realized cash payments per hour.",
                           "Fixed-horizon endpoints ±Θ(N), idle zero.", "exact"),
            "Decision-horizon convexity": ("β=[a((M+c)/4−15aZ/16)−v²Q]/(2A), Γ=−av²Q/(2F+4A²).",
                                            "Both negative Θ(x) at fixed active tickets, zero idle.", "exact"),
            "Relaxation-horizon convexity": ("Independent hourly draw or idle singleton.",
                                              "No positive decay horizon.", "exact"),
            "Inventory": ("Joint seconds at (stock,−short,stock−short) divided by L. Hourly redraw.",
                          "RMS +Θ(√x), bound Θ(1) for positive activity with fixed orders, zero idle.", "exact"),
            "Capital": ("Two separate 65536 reserves, idle spot and P1 capacity at stated limits.",
                        "Positive Θ(par) at fixed reserve multiples.", "exact"),
            "One-day ROI": (roi,scale,"numeric"),
            "Thirty-day ROI": (roi,scale,"numeric"),
            "Capacity": ("E=2(M−M₁)/M after reoptimization, score M−v²Q₂/32, response E[mD₃].",
                         "Positive Θ(1) locally except zero for Costly delay taker. Two lots. Undefined idle.", "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 with selected tickets fixed.", "Zero, undefined E idle.", "exact"),
            "Toxicity sensitivity": ("E=−aZ/(4M), break a+4M/Z.", "Negative Θ(aZ/M), undefined idle.", "exact"),
            "Flow sensitivity": ("E=(M+c)/M, break xc/(M+c).",
                                 "Positive Θ(x/(x−x*)) near break, undefined idle.", "exact"),
            "Fee sensitivity": ("E=−fU/M for U=2E[z+l+m], break f+M/U.",
                                "Negative Θ(fU/M), undefined idle.", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)) with release times reserved.",
                                     "Zero E between jumps, positive Θ(M/Δ) rate at large Δ.", "exact"),
            "Latency class": ("Supremum of profitable admission intervals in seconds.",
                              "Unbounded interval by skipping hours, min. None idle.", "exact"),
            "Time per event": ("Check current accounts, books, clock and support before looking up an order.",
                               "Positive Θ(1) expected on fixed-size keys.", "exact"),
            "Memory": ("One action and at most one support key per state, two account records.",
                       "Positive Θ(S) for S decision states.", "exact"),
            "Offline cost": ("Compare A′ tickets at S states, propagate support with ≤6 successors each.",
                             "Positive Θ(SA′) on this grid.", "exact")}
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
