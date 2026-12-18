"""H06. Acquire spot only with an executable, separately funded carry opportunity."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import gc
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
RISK_BASE = Fraction(127,128)
ACTIONS = {"maker": (0,1,2), "taker": (0,-1), "mixed": (0,1,2,-1)}


def additional_markets():
    return {name: fw.carry_preset(name, basis=levels, samples=samples, cap=cap, news=v,
                                  adverse=a, early=e, activity=x, immediate=u, reach=r)
            for name, levels, samples, cap, v, a, e, x, u, r in (
                ("Wide funding", (9,25), (-24,26), 12, 12, 3, .125, .875, (.6875,.9375,.75), 49/64),
                ("Thin first bid", (6,28), (-4,10), 4, 10, 3, .5, .5625, (.875,.75,.625), 9/16),
                ("Exposed hedge", (0,18), (-4,10), 4, 18, 1, .75, .875, (.875,63/64,.375), 9/16))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    k, v, a = fw.execution_estimates(estimates)
    if not 0 < v <= 27 or not 0 < a <= 12:
        raise ValueError("movement outside the stressed carry grid")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), v, a


@lru_cache(maxsize=4096)
def _loss(amount):
    if (8*amount) % 1:
        raise ValueError("loss factor requires a whole number of eighths")
    return RISK_BASE**int(8*amount)


class Plan(NamedTuple):
    first: MappingProxyType
    second: MappingProxyType
    close: MappingProxyType
    value: Fraction


@lru_cache(maxsize=256)
def _solve(env, mode, size, forecast):
    """Conditional loss factors from the last legal cover back to the initial bid."""
    law = env.customer_demand
    r, v, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)
    actions = ACTIONS[mode]
    first, second, close = {}, {}, {}

    def move(amount):
        return (_loss(amount)+_loss(-amount))/2

    def best(target, key, stage, n, future):
        costs = {}
        for z in actions:
            cost = 0
            for o in ((-1,1) if stage == 0 else (0,)):
                for k,d,p in law.fills(stage, z, n, o, r):
                    gain = k*(z-1-f+o*a)-c*bool(z)
                    cost += p*_loss(gain)*future(k,d)
            costs[z] = cost/(2 if stage == 0 else 1)
        target[key] = min(costs, key=costs.get)
        return costs[target[key]]

    @lru_cache(None)
    def cover(s,k,b):
        def settle(h,unused):
            left = k-h
            paid = (s+left)*(f+(mode == "taker"))+c*(bool(s)+bool(left))
            return _loss(left*(b-3)-paid)*move((s-left)*v/2)
        return best(close,(s,k,b),2,k,settle) if k else settle(0,0)

    @lru_cache(None)
    def short(B,s,D):
        def carry(k,d):
            return move((s-k)*v)*sum(_loss(k*(B-b)+d*D)*cover(s,k,b) for b in (1,5))/2
        return best(second,(B,s,D),1,s,carry) if s else Fraction(1)

    def bid(B):
        def enter(s,unused):
            return sum(short(B,s,env.funding_cash(-1, p)) for p in law.samples)/2
        return best(first,B,0,size,enter)

    loss = sum(map(bid,law.basis))/2
    return Plan(MappingProxyType(first), MappingProxyType(second), MappingProxyType(close), loss)


@lru_cache(maxsize=192)
def _bind(env, mode, size, estimates):
    model = fw.CarryRound(size)
    model.states(env)
    law = env.customer_demand
    if min(law.activity, *law.immediate) <= 0:
        raise ValueError("each carry window needs a positive chance of execution")
    plan = _solve(env, mode, size, _forecast(env, estimates))
    # Traverse only physical outcomes of the selected orders, even if the
    # prices were solved under a different forecast.
    support = set()

    def record(view, orders):
        support.add(_key(view))

    model.visits(env, mode, partial(_tickets, plan=plan, size=size), record)
    return fw.bind_policy(_dispatch, size=size, estimates=estimates, plan=plan,
                          expected=(env, mode), support=frozenset(support))


def _key(view):
    return view.stage, view.spot, view.basis, view.premium, view.stock, view.short


def _valid(view, law, support):
    if (type(view) is not fw.CarryWindow or type(view.pending) is not tuple or view.pending
            or view.secured is not True or type(view.touches) is not tuple or len(view.touches) != 2):
        return False
    t = view.stage
    if (not all(type(x) is int for x in (view.source, t, view.spot, view.basis, view.stock, view.short))
            or t not in range(4) or view.source < 0 or view.source % 3600 != 60*t
            or view.source-60*t+3600 >= 2**53 or not fw._reported_number(view.time)
            or float(view.time) != view.source+12
            or (type(view.premium) is not int if t == 1 else view.premium is not None)
            or _key(view) not in support):
        return False
    for q in view.touches:
        if type(q) is not fw.Touch or not all(type(x) is int for x in
                                             (q.bid, q.ask, q.bid_lots, q.ask_lots)):
            return False
    return view.touches == law.quotes(t, view.spot, view.basis)


def policy(state, env, mode, *, size=2, estimates=None):
    """Only the current enrollment, market, mode and forecast may price an order."""
    law = env.customer_demand
    if not isinstance(law, fw.CarrySession):
        return ()
    if not isinstance(mode, str) or mode not in ACTIONS or type(size) is not int or size not in (1, 2):
        raise ValueError("invalid role or enrollment")
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        bound = _bind(env, mode, size, belief)
    except ValueError:
        if state is law:
            raise
        return ()
    return bound if state is law else bound(state, env, mode)


def _dispatch(state, env, mode, *, size, estimates, plan, expected, support):
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    if state is env.customer_demand:
        return _bind(env, mode, size, estimates)
    if not _valid(state, env.customer_demand, support):
        return ()
    return _tickets(state, env, mode, size=size, plan=plan)


def _tickets(state, env, mode, *, size, plan):
    law = env.customer_demand
    t, B, s, k = state.stage, state.basis, state.stock, state.short

    def ticket(i, side, n, concession):
        px = state.spot+i*B-side*concession
        intent = fw.QuoteIntent(side, px+side*float(env.maker_fee), n,
                                good_through=state.source+42, reduce_only=i == 1 and t >= 2)
        return fw.RoutedIntent(law.books[i],intent)

    if t == 3:
        return tuple(ticket(i,side,n,-int(mode == "taker")) for i,side,n in ((0,-1,s),(1,1,k)) if n)
    if t == 0:
        z = plan.first[B]
    elif t == 1 and s:
        z = plan.second[B,s,env.funding_cash(-1,state.premium)]
    elif t == 2 and k:
        z = plan.close[s,k,B]
    else:
        return ()
    return (ticket(int(t != 0),-1 if t == 1 else 1,(size,s,k)[t],z-1),) if z else ()


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa,volatility,markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.CarryRound().timing(env, mode, algorithm)


def _coefficients(env, mode, rows):
    """Multiply the three chances of finding volume by a common factor."""
    f, c = num(env.maker_fee), num(env.new_cost)
    t = int(mode == "taker")
    coef = [0]*4
    volume = pressure = 0
    for row in rows:
        p, s, k, h = row.weight, row.stock, row.short, row.covered
        x, y, w = row.codes
        coef[0] -= p*c*bool(x)
        coef[1] += p*(s*(x-1-2*f-t+env.informed_move*row.pressure)-c*(bool(s)+bool(y)))
        coef[2] += p*(k*(y-1-2*f-t+row.opening-3)+row.cash[5]-c*(bool(k)+bool(w)))
        coef[3] += p*(h*(w-1+t+3-row.basis)+c*(k == h > 0))
        volume += p*2*(s+k)
        pressure -= p*row.pressure*s
    return tuple(coef),volume,pressure


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand,fw.CarrySession):
        return 0.
    steps, rest = divmod(horizon,3600)
    if rest:
        raise ValueError("hourly renewal required")
    rows = fw.CarryRound().visits(env,mode,algorithm(env.customer_demand,env,mode))
    if theta is None:
        return steps*float(sum(row.weight*sum(row.cash) for row in rows))
    return steps*math.log(math.fsum(float(row.weight)*math.exp(theta*float(sum(row.cash)))
                                    for row in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.CarrySession)
    if active:
        model = fw.CarryRound()
        states = model.states(env)
        options = model.timing(env,mode,algorithm,trace)
        capital = 2*env.customer_demand.wallet
        start = "flat at par before opening quotes, 65536 cash in each wallet"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="no scheduled package, no orders or opening holdings"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = (fw.position_capital("spot",0,2*env.size_benchmark,env.capital_mark)
                   +fw.position_capital("perpetual",-2*env.size_benchmark,0,
                                        env.capital_mark,env.initial_margin))
        start = "flat without an eligible package service"
    trial = dict(initial=0, starting_state=start, horizon_seconds=6*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/640 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=56012051)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital, trial=trial,
                conditional=_conditional, profile_options=options, supplement=supplement)


def _metrics(rows):
    mean = sum(row.weight*sum(row.cash) for row in rows)
    variance, third, fourth = (sum(row.weight*(sum(row.cash)-mean)**j for row in rows)
                               for j in (2,3,4))
    return mean, variance, third, fourth-3*variance**2


def _smaller(env, mode, decision):
    alt = policy(env.customer_demand,env,mode,size=1,estimates=decision.keywords["estimates"])
    return fw.CarryRound(1).visits(env,mode,alt)


def supplement(env, mode, algorithm, profile):
    cells = {"Time per event": "Check two books and one report key, ≤1 price lookup, ≤2 tickets",
             "Memory": "≤16 choices and 122 report keys, 2 balances, ≤2 live orders",
             "Offline cost": "≤16 rows × 4 actions × 8 local outcomes, ≤2304 settlement paths"}
    absent = not isinstance(env.customer_demand, fw.CarrySession)
    text = lambda x: fw.number(float(x))
    if not absent:
        d = algorithm(env.customer_demand,env,mode)
        rows = fw.CarryRound().visits(env,mode,d)
        coeff, volume, exposure = _coefficients(env,mode,rows)
        m = sum(coeff)
        if m != sum(r.weight*sum(r.cash) for r in rows) or float(m/3600) != profile["edge"]:
            raise ArithmeticError("carry gain does not reconcile")
        one = sum(r.weight*sum(r.cash) for r in _smaller(env,mode,d))
        best = "1" if one > m else "2" if m > one else "1 and 2"
        size = f"1, 2 lots earn {text(one)}, {text(m)} per hour, best {best}, cap 2"
        cells["Capacity"] = size+(f", left E={text(2*(m-one)/m)}" if m else ", undefined E")
    if absent:
        cells.update({"Time per event": "1 service check, 0 orders", "Memory": "0 carry states",
                      "Offline cost": "0 control rows"})
    if absent or not volume:
        for key in fw.PROFILE_METRICS[15:21]:
            cells.setdefault(key, "Zero gain, undefined E, no positive interval")
        cells["Latency class"] = "none"
        return cells
    base, linear, square, cubic = coeff
    a, f = env.informed_move, num(env.maker_fee)
    if not (m > 0 > base and square > 0 and cubic >= 0 and exposure > 0
            and a+m/exposure > 8 and f+m/volume > 1):
        raise ArithmeticError("check the intervention domain")
    lo, hi = Fraction(0), Fraction(1)
    for _ in range(48):
        t = (lo+hi)/2
        if base+t*(linear+t*(square+t*cubic)) > 0:
            hi = t
        else:
            lo = t
    cells.update({
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": f"E={text(-a*exposure/m)}, formal a*={text(a+m/exposure)} outside support",
        "Flow sensitivity": f"E={text((linear+2*square+3*cubic)/m)}, multiplier*={text((lo+hi)/2)}",
        "Fee sensitivity": (f"E={text(-f*volume/m)}, slope {text(-volume/3600)}/s per tick, "
                            f"formal f*={text(f+m/volume)} outside support"),
        "Interval sensitivity": f"Left E=0 at 3600 s, right limit {text(m/7200)}/s, no break",
        "Latency class": "min, positive through 3600 s, no finite cutoff under whole-visit skipping"})
    return cells


def _verify_control(env, mode, estimates, size, actual):
    """Reprice terminal holdings in cash at actual sides, then test every competing order."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    signs = (-1,1)
    errors = []

    def select(t, key, count, value):
        prices = []
        for z in ACTIONS[mode]:
            score = 0
            for o in (signs if t == 0 else (0,)):
                for n,d,p in law.fills(t,z,count,o,r):
                    charge = c*bool(z)+f*n
                    gain = n*(0 if z == 1 else 1 if z == 2 else -2)
                    score += p*_loss(gain-charge)*value(n,d,o)
            prices.append(score/(2 if t == 0 else 1))
        i = prices.index(min(prices))
        errors.append(actual[t].get(key) != ACTIONS[mode][i])
        return prices[i]

    @lru_cache(None)
    def exit_value(s,k,b):
        def settle(h,d,o):
            q = k-h
            bill = (s+q)*(f+(mode == "taker"))+c*(bool(s)+bool(q))
            return sum(_loss(k*b-h*b+s*l*v/2-q*(l*v/2+3)-bill)
                       for l in signs)/2
        return select(2,(s,k,b),k,settle) if k else settle(0,0,0)

    @lru_cache(None)
    def opening(s,B,D):
        def mark(k,d,o):
            return sum(_loss(k*(B-b)+d*D+j*v*(s-k))*exit_value(s,k,b)
                       for b in (1,5) for j in signs)/4
        return select(1,(B,s,D),s,mark) if s else Fraction(1)

    def level(B):
        return select(0,B,size,lambda s,d,o:
                      sum(_loss(s*o*a)*opening(s,B,env.funding_cash(-1,x))
                          for x in law.samples)/2)

    return sum(map(level,law.basis))/2, errors


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    for n in (1,2):
        d = policy(env.customer_demand,env,mode,size=n,estimates=tuple(estimates))
        plan = d.keywords["plan"]
        loss, errors = _verify_control(env,mode,estimates,n,plan)
        yield f"all competing orders at size {n}", sum(errors)+int(loss != plan.value), 0
        rows = fw.CarryRound(n).visits(env,mode,d)
        yield f"probability at size {n}", abs(sum(r.weight for r in rows)-1), 0
        if tuple(estimates) == truth(env):
            payment = sum(r.weight*_loss(sum(r.cash)) for r in rows)
            yield f"actual paid utility at size {n}", abs(payment-loss), 0
    model = fw.CarryRound()
    k = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    recurrent = k.long_run_class()[1]
    rates = recurrent.cumulants()
    expected = _metrics(rows)
    yield "central moments and log derivatives", max(abs(float(x/3600)-y) for x,y in zip(expected,rates)), 0
    if expected[1]:
        ref = np.asarray(fw.check_cauchy_derivatives(recurrent,(.006,.008)))
        yield "two contour radii", float(np.max(abs(ref-rates)/np.abs(rates))), 1.e-6
    yield "one-step loss of starting phase", abs(recurrent.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name,mode):
    env = additional_markets()[name]
    law = env.customer_demand
    model = fw.CarryRound()
    d = policy(law,env,mode)
    plan = d.keywords["plan"]
    rows = model.visits(env,mode,d)
    k = fw.compile_policy(model,model.states(env),env,mode,d)
    recurrent = k.long_run_class()[1]
    summary = _metrics(rows)
    tests = {}
    for i, (g,rate,finite) in enumerate(zip(summary,recurrent.cumulants(),
                                             fw.finite_moments(k,21600)["cumulants"]),1):
        tests[f"c{i}"] = g/3600,rate
        tests[f"finite{i}"] = 6*g,finite
    m,V = summary[:2]

    def mean(fn):
        return sum(r.weight*fn(r) for r in rows)

    tests["utility"] = plan.value,math.exp(3600*recurrent.spectral_rate(8*math.log(float(RISK_BASE))))
    tests["gap"] = 0,recurrent.relaxation()
    timing = model.timing(env,mode,d)
    mass = timing["calendar_inventory"]
    end = 180+(24 if mode == "taker" else 36)

    def duration(row, index):
        s,k,h = row.stock,row.short,row.covered
        when = [60*i+(24 if code == -1 else 36) for i,code in enumerate(row.codes)]
        spot = s*s*(end-when[0])
        short = k*k*(end-when[1])-(k*k-row.eligible**2)*(102-when[1])
        short -= (k*k-(k-h)**2)*(end-when[2])
        cross = s*(k*(end-when[1])-(k-row.eligible)*(102-when[1])-h*(end-when[2]))
        return (spot,short,spot+short-2*cross)[index]

    for i,key in enumerate(("stock","short","net")):
        tests[key] = mean(lambda r:duration(r,i))/3600,sum(p*q[i]**2 for q,p in mass.items())
    f,c = num(env.maker_fee),num(env.new_cost)
    coeff,volume,exposure = _coefficients(env,mode,rows)
    a,v = env.informed_move,env.news_move
    basis = mean(lambda r:r.short*(r.opening-3)+r.covered*(3-r.basis))
    selection = -a*mean(lambda r:r.stock)/8
    transfer = mean(lambda r:r.eligible*max(-env.capital_mark*env.funding_cap,
                         min(env.capital_mark*env.funding_cap,r.sample/2)))
    messages = -c*mean(lambda r:sum(map(bool,r.codes))+bool(r.stock)+int(r.short>r.covered))
    spread = m+f*volume-basis-selection-transfer-messages
    for i,x in enumerate((spread,-f*volume,basis,selection,0,transfer,0,messages)):
        tests[model.channels[i]] = x,mean(lambda r:r.cash[i])
    tests["late"] = (1-law.early)*mean(lambda r:int(r.short == 2 and r.codes[1]>0)), mean(
        lambda r:r.short-r.eligible)
    var = a*a+Fraction(5*v*v,4)
    fourth = 3*var**2-2*(a**4+Fraction(17*v**4,16))
    fit = fw.joint_convexity(recurrent,3600,"stationary")
    tests["slope"] = mean(lambda r:r.move*sum(r.cash))/(2*var),fit["beta"]
    tests["curvature"] = mean(lambda r:r.move**2*(sum(r.cash)-m))/(fourth+var**2),fit["gamma"]
    tests["pressure"] = exposure,mean(lambda r:r.stock)/8
    smaller = _smaller(env,mode,d)
    tests["capacity"] = sum(_coefficients(env,mode,smaller)[0]),_metrics(smaller)[0]

    def changed(market):
        fixed = partial(_tickets, plan=plan, size=2)
        return model.visits(market,mode,fixed)

    def gain(market):
        return sum(r.weight*sum(r.cash) for r in changed(market))

    tests["fee"] = m-volume/8,gain(replace(env,maker_fee=.25,taker_fee=.25))
    tests["news"] = m,gain(replace(env,news_move=v-2))
    tests["adverse"] = m-exposure,gain(replace(env,informed_move=a+1))
    for i in range(5):
        x = Fraction(i,4)
        other = replace(law,activity=x*law.activity,immediate=tuple(x*u for u in law.immediate))
        tests[f"flow{i}"] = sum(x**j*p for j,p in enumerate(coeff)),gain(replace(env,customer_demand=other))
    cuts = []
    for e in (0,1):
        out = replace(env,customer_demand=replace(law,early=e))
        recalibrated = policy(out.customer_demand,out,mode).keywords["plan"]
        if recalibrated[:3] != plan[:3]:
            raise ArithmeticError("mode interval needs a new control")
        cuts.append(tuple(sum(r.weight*sum(r.cash)**i for r in changed(out)) for i in (1,2)))
    for i,key in enumerate(("firstmoment","secondmoment")):
        tests[key] = cuts[0][i]+law.early*(cuts[1][i]-cuts[0][i]),(m,V+m*m)[i]
    return tests


def claims():
    points = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    def claim(key):
        return dict(points=points,formula=lambda p:_verify(**p)[key][0],
                    reference=lambda p:_verify(**p)[key][1])
    names = ("c1","c2","c3","c4","finite1","finite2","finite3","finite4","utility","gap",
             "stock","short","net",*fw.CarryRound.channels,"late","slope","curvature","pressure",
             "capacity","fee","news","adverse","flow0","flow1","flow2","flow3","flow4",
             "firstmoment","secondmoment")
    return {key:claim(key) for key in names}


def _check_admission(env):
    law = env.customer_demand
    maker = policy(law, env, "maker")
    report = fw.CarryWindow(60, 72, 1, 8189, 9, -24, 1, 0, law.quotes(1, 8189, 9), (), True)
    if maker(report, env, "maker") or maker.keywords["plan"].first[9]:
        raise ArithmeticError("a short followed a withheld spot purchase")
    high = report._replace(basis=25, touches=law.quotes(1, 8189, 25))
    if not maker(high, env, "maker") or maker(high, env, np.array(["maker"])):
        raise ArithmeticError("invalid role or supported purchase mishandled")
    est = (*truth(env)[:2], 1)
    policy(law, env, "maker", estimates=est)
    if policy(high, env, "maker", estimates=(*est[:2], True)):
        raise ArithmeticError("a Boolean forecast matched a numerical plan")


def verification_cases():
    extra = additional_markets()
    _check_admission(extra["Wide funding"])
    evaluations = {mode:{} for mode in fw.MODE_NAMES}
    timing = {mode:[] for mode in fw.MODE_NAMES}
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(v,actions):
                for view in (v,v._replace(secured=False),v._replace(pending=(1,)),
                             v._replace(time=v.time+.001),v._replace(short=3)):
                    timing[mode].append((view,env))
            case = evaluations[mode][name] = experiment(env,mode,trace=record)
            if name not in extra:
                timing[mode].append((case["model"].observe(0,env),env))
    return dict(definitions=definitions(),additional_markets=extra,unavailable={},prepare=gc.collect,
                evaluations=evaluations,timing=timing,claims=claims())


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        roi = "Coefficients of G(z)^N at J/(8C/U). Strict loss, inclusive quantiles, fractional ES."
        scale = ("Mean +Θ(NmU/C), SD +Θ(√(NV)U/C), skew +Θ(N⁻½), excess +Θ(N⁻¹). "
                 "Outer quantile gaps ±Θ(SD), median gap o(SD), lower ES gap −Θ(SD), −log loss +Θ(NLι). "
                 "Idle zero, shape undefined.")
        spread = "Positive" if mode == "maker" else "Negative"
        funding = "positive" if mode == "mixed" else "zero on Wide, positive elsewhere"
        capacity = {"maker":"Negative", "taker":"Positive", "mixed":"Positive on Exposed, negative elsewhere"}[mode]
        result[mode] = {
            "Edge rate": ("mU/L with m=E Y.", "Positive Θ((λ−λ*)U/L) above the simple flow break. Idle zero.", "exact"),
            "Sources of edge": ("U/L times E[Σ(Zᵢ−1)Nᵢ−t(s+k−h), −2f(s+k), k(B−3)+h(3−b), "
                                "oas, v(j(s−k)+ℓ(s−k+h)/2), dD, 0, −cNₒ].",
                                spread+" spread Θ(E s), fees −Θ(f E s), basis +Θ(E k), mark −Θ(a E s), "
                                "funding "+funding+" of order Θ(E d) when nonzero, messages −Θ(c) in U/L. "
                                "Other and idle means zero.", "exact"),
            "Variance rate": ("VU²/L from G.", "Positive Θ(U²/L) locally. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(LV).", "Positive Θ((λ−λ*)/√(LV)) at the flow break. Idle undefined.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Positive Θ(L) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Positive Θ(L) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log G(z)/L for 0<z≤1.", "Positive Θ(m²/(LV)) near break. Idle infinite.", "numeric"),
            "Drawdown exponent": ("G(exp(−R*U/8))=1 at R*>0.", "Positive Θ(m/(UV)) near break. Idle infinite.", "numeric"),
            "Tail class": ("Finite visits with bounded demand, moves and payments.", "Active extrema ±Θ(NU), idle zero.", "exact"),
            "Decision-horizon convexity": ("β/z₀=Cov(Y,X)/(2vₓ), Γτ/z₀=Cov(Y,X²)/(Hₓ+vₓ²).",
                                             "β +Θ(z₀), Γ −Θ(z₀/τ) locally. Idle both zero.", "exact"),
            "Relaxation-horizon convexity": ("All terminal price rows redraw in one step.",
                                               "No positive relaxation horizon, also on idle cash.", "exact"),
            "Inventory": ("RMSᵢ=z₀√(E Σ qᵢ² Δt/L) over executed lots. Bounds from reachable holdings. "
                          "Zero subdominant modulus.",
                          "RMS +Θ(z₀√(D_s/L)), limits +Θ(z₀), time zero. Idle flat.", "exact"),
            "Capital": ("2×65536U active. Idle 2q_ref P_ref(1+m_init).",
                        "Positive Θ(z₀P₀) at fixed reserve ratio.", "exact"),
            "One-day ROI": (roi,scale,"numeric"),
            "Thirty-day ROI": (roi,scale,"numeric"),
            "Capacity": ("Resolve n=1,2. E⁻=2(m₂−m₁)/m₂.", capacity+" Θ(1) locally. Idle undefined.", "exact"),
            "Volatility sensitivity": ("E=0 by the independent news signs.", "Zero, no break. Idle undefined.", "exact"),
            "Toxicity sensitivity": ("E=−a E s/(8m), a*=a+8m/E s.", "Negative Θ(a E s/m). Idle undefined.", "exact"),
            "Flow sensitivity": ("m=Σ Aᵢλⁱ, E=Σ iAᵢ/m at 1. Unique positive root λ*.",
                                 "Positive Θ(λ/(λ−λ*)) at the break. Idle undefined.", "numeric"),
            "Fee sensitivity": ("E=−fQ/m, f*=f+m/Q, Q=2E(s+k).", "Negative Θ(fQ/m). Idle undefined.", "exact"),
            "Interval sensitivity": ("Skip to every g=ceil(Δ/L)th service. Edge mU/(gL).",
                                     "Flat between visits, negative step at L, positive Θ(1/g) of edge. Idle undefined.", "exact"),
            "Latency class": ("Supremum over spacing of starts with fixed intravisit releases.",
                              "Minutes, no finite break on extended grid. Idle none.", "exact"),
            "Time per event": ("Validate statement, look up action and issue ≤2 legs.",
                               "Θ(1) for two books.", "exact"),
            "Memory": ("Decision table, feasible reports and at most two live tickets.",
                       "Θ(S+R) live for S decisions and R reports, Θ(P+S+R) preparing P paths. Idle Θ(1).", "exact"),
            "Offline cost": ("Evaluate each price and trace the selected orders under physical fills.",
                             "Θ(SA+P) for A actions, bounded local outcomes and P paths. Idle Θ(1).", "exact")}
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
