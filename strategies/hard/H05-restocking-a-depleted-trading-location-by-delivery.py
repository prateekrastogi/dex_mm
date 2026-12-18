"""H05. Price local sales and route deliverable stock across two funded spot books."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import gc
import json
import math
from pathlib import Path
import sys
from typing import NamedTuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
RISK_BASE = Fraction(127, 128)
ACTIONS = {"maker": (0, 3, 4), "taker": (0, -1), "mixed": (0, 3, 4, -1)}


def additional_markets():
    return {name: fw.delivery_preset(name, survival=w, stay=p, activity=x, immediate=s,
                                     reach=r, premiums=d, news=2, adverse=a)
            for name, w, p, x, s, r, d, a in (
                ("Dear late stock", .375, .875, .875, (.5, .5), 225/256, (6, 8), 4),
                ("Durable first bid", .5, .75, .75, (.75, .625), 225/256, (7, 7), 1),
                ("Fading premium", .375, .75, .875, (1, .75), 49/64, (5, 2), 2))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    k, j, a = fw.execution_estimates(estimates)
    if 3*j+2*a > 48:
        raise ValueError("movement exceeds the 50% stress of the physical grid")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), j, a


@lru_cache(maxsize=2048)
def _loss(gain):
    if (8*gain) % 1:
        raise ValueError("operating gain outside the eighth-tick grid")
    return RISK_BASE**int(8*gain)


class Plan(NamedTuple):
    sales: tuple  # first, second
    send: tuple   # first request at same site, at other site
    ready: tuple  # constant and linear coefficients in the pending value
    pending: tuple


def _quotes(env, mode, n, forecast):
    """A confirmed lot stays at the same site after either outcome."""
    law = env.customer_demand
    r, j, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)

    def price(t, future):
        values = {0: future}
        for code in ACTIONS[mode][1:]:
            gross = law.premiums[t-1]+max(code, 0)-2*f-(mode == "taker")
            value = 0
            for b, move in law.marks(j, a):
                hit = law.hit(t, code, b, r)
                filled = sum(num(p)*_loss(min(n, size)*(gross-move)-2*c) for size, p in env.size_law)
                value += (hit*filled+(1-hit)*_loss(-c)*future)/4
            values[code] = value
        key = min(values, key=values.get)
        return key, values[key]

    second, late = price(2, Fraction(1))
    same = 1+law.stay*(late-1)
    first, early = price(1, same)
    return (first, second), (early, same, 1+(1-law.stay)*(late-1))


@lru_cache(maxsize=256)
def _solve(env, mode, n, forecast):
    """Decide which side of each indifference point contains the positive root."""
    law = env.customer_demand
    sales, (early, same, other) = _quotes(env, mode, n, forecast)
    toll = _loss(-num(env.route_cost(n)))
    hold = (early, other)

    def delayed(pending, target):
        value = weight = 0
        for release, p in law.reports(pending, not pending):
            if release == 4:
                weight += p
            elif release == 3:
                value += p
            elif target:
                value += p*(early if release == 1 else same)
            else:
                value += p*other
        return value, weight

    p, u = delayed(True, True)
    p = (p+delayed(True, False)[0])/2
    # On a match, shipping points away from the first request.
    offers = tuple((toll*v, toll*w) for v, w in (delayed(False, False), delayed(False, True)))
    if sum(hold)/2 <= u:
        raise ValueError("pending survival outside the continuing control domain")

    def better(i):
        a, b = offers[i]
        cut = (hold[i]-a)/b
        if cut <= 0:
            return False
        rho = sum(min(h, s+t*cut) for h, (s,t) in zip(hold, offers))/2
        return (rho-u)*cut > p

    send = tuple(map(better, (0,1)))
    chosen = tuple(offers[i] if send[i] else (hold[i], 0) for i in (0,1))
    return Plan(sales, send, tuple(sum(pair)*Fraction(1,2) for pair in zip(*chosen)), (p,u))


@lru_cache(maxsize=128)
def _bind(env, mode, n, estimates):
    fw.DeliveryRound(n).states(env)
    plan = _solve(env, mode, n, _forecast(env, estimates))
    return fw.bind_policy(_dispatch, size=n, estimates=estimates, plan=plan, expected=(env, mode))


def _valid(view, law, n):
    if (not isinstance(view, fw.DeliveryWindow) or type(view.pending) is not tuple
            or view.pending or view.stopped is not False
            or type(view.in_flight) is not bool or type(view.holdings) is not tuple
            or len(view.holdings) != 2):
        return False
    t, i, k = view.stage, view.location, view.sold
    if (not all(type(x) is int for x in (view.source, t, i, k, view.mark, view.request, *view.holdings))
            or t not in range(4) or i not in (0,1) or view.request not in (0,1)
            or not 0 <= k <= n or (k and (t != 3 or view.in_flight))
            or view.source < 0 or view.source % 240 != 60*t or view.source-60*t+240 >= 2**53
            or not fw._reported_number(view.time) or float(view.time) != view.source+12
            or not 84 <= view.mark <= 116 or (t != 3 and view.mark != 100)
            or type(view.touch) is not (fw.Touch if t else type(None))
            or view.touch != law.touch(t, view.mark)):
        return False
    free = 0 if view.in_flight else n-k
    return view.holdings == (free*(1-i), free*i)


def policy(state, env, mode, *, size=1, estimates=None):
    """Admit only the order plan for these delivery and execution terms."""
    law = env.customer_demand
    if not isinstance(law, fw.DeliverySession):
        return ()
    if not isinstance(mode, str) or mode not in ACTIONS or type(size) is not int or size not in (1, 2):
        raise ValueError("invalid order role or delivery mandate")
    try:
        belief = fw.execution_estimates(truth(env) if estimates is None else estimates)
        bound = _bind(env, mode, size, belief)
    except ValueError:
        if state is law:
            raise
        return ()
    return bound if state is law else bound(state, env, mode)


def _dispatch(state, env, mode, *, plan, expected, size=1, estimates=None):
    if not isinstance(mode, str) or expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _bind(env, mode, size, estimates)
    if not _valid(state, law, size) or state.in_flight:
        return ()
    t, i = state.stage, state.location
    mismatch = i != state.request
    if t == 0:
        return (fw.TransferIntent(law.books[i], law.books[1-i], size),) if plan.send[mismatch] else ()
    if mismatch:
        return ()
    if t == 3:
        if not state.sold:
            return ()
        side, quantity = 1, state.sold
        price = state.touch.ask if mode == "taker" else state.mark
    else:
        code = plan.sales[t-1]
        if not code:
            return ()
        side, quantity = -1, size
        price = state.touch.bid+max(code, 0)
    # The bounded integer price and the tariff in eighths add exactly in binary64.
    fee = float(env.maker_fee)
    ticket = fw.QuoteIntent(side, price+side*fee, quantity, good_through=state.source+42)
    return (fw.RoutedIntent(law.books[i], ticket),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.DeliveryRound().timing(env, mode, algorithm)


@lru_cache(maxsize=128)
def _operating(env, mode, decision, n=1):
    """Two receipt states, with terminal displacement retained separately."""
    model = fw.DeliveryRound(n)
    result = []
    for pending in (False, True):
        weights = {}
        for row in model.visits(env, mode, decision, 0, pending):
            key = int(row.pending), sum(row.cash)-n*row.move, row.move
            weights[key] = weights.get(key, 0)+row.weight
        result.append(tuple((*key, p) for key, p in weights.items()))
    return tuple(result)


def _conditional(state, env, mode, algorithm, horizon, theta):
    steps, rest = divmod(horizon, 240)
    if rest or not 1 <= steps <= 64:
        raise ValueError("conditional check uses up to 64 complete visits")
    _, pending, old = state
    rows = _operating(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        v = [sum(p*x for _, _, x, p in row) for row in rows]
        # Each final mark has unconditional mean zero.
        for _ in range(int(steps)):
            v = [sum(p*(g+v[j]) for j, g, _, p in row) for row in rows]
        return float(v[pending]-old)
    v = [math.fsum(float(p)*math.exp(theta*float(g+x)) for j,g,x,p in row) for row in rows]
    for _ in range(1, int(steps)):
        v = [math.fsum(float(p)*math.exp(theta*float(g))*v[j] for j,g,x,p in row) for row in rows]
    return math.log(v[pending])-theta*old


def _rates(rows):
    """Differentiate the two-state characteristic equation in ordinary derivatives."""
    a, b, c, d = ([sum(p*g**k for j,g,x,p in row if j == destination) for k in range(5)]
                  for row in rows for destination in (0,1))
    root = [Fraction(1)]
    log_root = [0]
    for k in range(1,5):
        # lambda^2 - (a+d) lambda + ad - bc = 0
        fixed = sum(math.comb(k,i)*(a[i]*d[k-i]-b[i]*c[k-i]) for i in range(k+1))
        fixed -= sum(math.comb(k,i)*(a[i]+d[i])*root[k-i] for i in range(1,k+1))
        fixed += sum(math.comb(k,i)*root[i]*root[k-i] for i in range(1,k))
        root.append(-fixed/(2-a[0]-d[0]))
        log_root.append(root[k]-sum(math.comb(k-1,i-1)*log_root[i]*root[k-i] for i in range(1,k)))
    return tuple(x/240 for x in log_root[1:])


def _optimality(env, mode, decision, estimates, n):
    """Check each price and both dispatch inequalities without solving for a rounded root."""
    plan = decision.keywords["plan"]
    law = env.customer_demand
    r, j, a = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    best = []
    for t in (2, 1):
        continuation = 1 if t == 2 else law.stay*best[0]+1-law.stay
        values = []
        for act in ACTIONS[mode]:
            hit = Fraction(law.hit(t, act, 1, r))
            informed = t == 2 and act > 0
            hit /= 2 if informed else 1
            marks = [x for b,x in law.marks(j,a) if not informed or b == 1]
            premium = law.premiums[t-1]+max(0,act)-2*f-int(mode == "taker")
            gain = sum(_loss(q*(premium-x)-2*c) for q in (1,n) for x in marks)/(2*len(marks))
            values.append(hit*gain+(1-hit)*continuation*_loss(-c if act else 0))
        best.append(min(values))
        if ACTIONS[mode][values.index(best[-1])] != plan.sales[t-1]:
            return 1
    late, early = best
    same = 1+law.stay*(late-1)
    other = 1+(1-law.stay)*(late-1)
    w = law.survival
    def ends(a1, a2, a4):
        return ((1-a1)*early+(a1-a2)*same+a2-a4, (1-a2)*other+a2-a4)
    old = ends(w*w, w**4, w**8)
    if plan.pending != (sum(old)/2, w**8):
        return 1
    toll = _loss(-num(env.route_cost(n)))
    send = ends(w, w**3, w**7)[::-1]
    v, b = plan.ready
    p, u = plan.pending
    # h=2p/(v-u+sqrt(D)), D=(v-u)^2 + 4bp.
    rad = (v-u)**2+4*b*p
    chosen = [0, 0]
    for i, hold in enumerate((early, other)):
        fixed, coeff = toll*send[i], toll*w**7
        diff = fixed-hold
        x = diff*(v-u)+2*p*coeff
        y = diff
        negative = ((x < 0 or y < 0) if x <= 0 and y <= 0 else
                    x*x > y*y*rad if x < 0 else y < 0 and x*x < y*y*rad)
        if negative != plan.send[i]:
            return 1
        chosen[0] += fixed if negative else hold
        chosen[1] += coeff if negative else 0
    return int(tuple(chosen) != (2*v, 2*b))


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    for n in (1,2):
        bound = algorithm if n == 1 else policy(env.customer_demand, env, mode, size=2,
                                              estimates=tuple(estimates))
        yield f"Bellman inequalities for {n} lots", _optimality(env, mode, bound, estimates, n), 0
    model = fw.DeliveryRound()
    kernel = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    recurrent = kernel.long_run_class()[1]
    rates = recurrent.cumulants()
    small = _rates(_operating(env, mode, algorithm))
    yield "receipt and full custody rates", max(abs(float(x)-y) for x,y in zip(small, rates)), 0
    contours = np.asarray(fw.check_cauchy_derivatives(recurrent, (.016, .021)))
    yield "two contour radii", float(np.max(abs(contours-rates)/np.where(rates == 0,1.,abs(rates)))), 1e-6
    a = env.customer_demand.survival
    clock = -480/math.log(float(a**7/2))
    yield "signed location clock", abs(recurrent.relaxation()/clock-1), 1e-10
    for i in (0,1):
        for p in (False, True):
            issued = tuple(model.visits(env, mode, algorithm, i, p))
            yield f"mass {i} {p}", abs(1-sum(r.weight for r in issued)), 0
            if tuple(estimates) == truth(env):
                val = [sum(r.weight*_loss(sum(r.cash)-r.move) for r in issued if r.pending == tag)
                       for tag in (False, True)]
                plan = algorithm.keywords["plan"]
                yield f"cash objective {i} {p}", int(tuple(val) != (plan.pending if p else plan.ready)), 0


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.DeliverySession)
    if active:
        model = fw.DeliveryRound()
        options = model.timing(env, mode, algorithm, trace)
        capital = env.capital_mark+2*150
        trial = dict(initial=0, starting_state="par, one A1 share, 150 cash per site, no prior shipment",
                     horizon_seconds=1440, cash_unit="currency", tilt_unit="1/currency",
                     tilts=tuple(k/160 for k in (-4,-3,-2,-1,1,2,3,4)),
                     paths=131072, seed=5501701)
    else:
        model = fw.InactiveSpotPair(same_asset=True)
        options = {}
        capital = 2*fw.position_capital("spot", 0, 2*env.size_benchmark, env.capital_mark)
        trial = model.trial(env)
    return dict(kind="finite", model=model, states=model.states(env), initial=0 if active else "stationary",
                capital=capital, trial=trial, conditional=_conditional if active else model.conditional,
                profile_options=options, supplement=supplement)


def _flow(env, mode, plan, n=1):
    """Coefficients at a fixed price and dispatch map, including second service after a miss."""
    law = env.customer_demand
    f, c = num(env.maker_fee), num(env.new_cost)
    w, p = law.survival, law.stay
    a = Fraction(sum(plan.send), 2)
    ready = (1-w**8)/(1-w**8+a*w**7)
    first = last = 0
    for mismatch in (False, True):
        sent = plan.send[mismatch]
        here = sent == mismatch
        if here:
            first += ready*(1-w*sent)/2
        last += ready*(1-w**3*sent)*(p if here else 1-p)/2
    first += (1-ready)*(1-w**2)/2
    last += (1-ready)*(1-w**4)/2
    price, late = plan.sales
    def exposure(t, code):
        if not code:
            return 0, 0
        h = law.immediate[t] if code < 0 else (law.reach if code == 4 else 1)*Fraction(1,2)
        move = env.informed_move if t == 1 and code > 0 else 0
        value = law.premiums[t]+max(0, code)-move-2*f-int(mode=="taker")
        return h, h*(Fraction(n+1,2)*value-c)
    h, e = exposure(0, price)
    _, g = exposure(1, late)
    fixed = -a*ready*num(env.route_cost(n))-c*(first*bool(price)+last*bool(late))
    overlap = first*h*p
    return fixed, first*e+last*g+overlap*c*bool(late), -overlap*g


def _interval_mean(rows, w, every):
    """Trade once every 'every' visits. In between, outstanding deliveries age normally."""
    old = w**(8*(every-1))
    a, b = (old*sum(p*j for j,g,x,p in row) for row in rows)
    ready, pending = (sum(p*g for j,g,x,p in row) for row in rows)
    return ((1-b)*ready+a*pending)/((1-b+a)*every)


def supplement(env, mode, algorithm, profile):
    entries = {"Time per event": "Check two balances, one map lookup and ≤1 instruction",
               "Memory": "2 dispatch bits, 2 opening choices, ≤1 shipment and ≤1 live order",
               "Offline cost": "≤8 sale alternatives × 8 outcomes, 2 threshold comparisons"}
    if not isinstance(env.customer_demand, fw.DeliverySession):
        entries.update({key: "Zero edge, undefined elasticity, no dated sale"
                        for key in fw.PROFILE_METRICS[15:21]})
        entries["Latency class"] = "none"
        return entries
    law = env.customer_demand
    d = algorithm(law, env, mode)
    plan = d.keywords["plan"]
    larger = policy(law, env, mode, size=2, estimates=d.keywords["estimates"])
    rows = _operating(env,mode,d)
    m1 = _interval_mean(rows, law.survival, 1)
    m2 = _interval_mean(_operating(env, mode, larger, 2), law.survival, 1)
    after = _interval_mean(rows, law.survival, 2)
    constant, linear, square = _flow(env, mode, plan)
    x = law.activity
    mean = constant+x*(linear+square*x)
    if mean != m1 or float(mean/240) != profile["edge"] or min(mean, after, -constant) <= 0:
        raise ArithmeticError("flow, account and kernel means disagree or outside published support")
    if not all(sum(p*g for _,g,_,p in row)>0 for row in rows):
        raise ArithmeticError("check every timer regime if either starting mean is nonpositive")
    # From a negative intercept to positive at x, a quadratic crosses once.
    lo, hi = Fraction(0), x
    for _ in range(48):
        mid = (lo+hi)/2
        if constant+mid*(linear+mid*square) > 0:
            hi = mid
        else:
            lo = mid
    facts = tuple(fw.DeliveryRound().stationary_visits(env, mode, d))
    volume = 2*sum(r.weight*r.sold for r in facts)
    exposed = sum(r.weight*r.sold*r.b for r in facts)
    fmt = lambda v: fw.number(float(v))
    a, f = env.informed_move, num(env.maker_fee)
    price = f+mean/volume
    best = "2" if m2 > mean else "1" if m2 < mean else "1 and 2"
    toxic = "E=0, no break"
    if exposed:
        adverse = a+mean/exposed
        toxic = (f"E={fmt(-a*exposed/mean)}, formal A*={fmt(adverse)}"+
                 (" outside support" if 2*adverse+3*env.news_move>32 else
                  f" ticks [{math.floor(adverse)},{math.ceil(adverse)}]"))
    entries.update({
        "Capacity": (f"1, 2 lots earn {fmt(mean)}, {fmt(m2)} per visit, best {best}, "
                     f"right E={fmt((m2-mean)/mean)}, cap 2"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": toxic,
        "Flow sensitivity": f"E={fmt(x*(linear+2*x*square)/mean)}, x*={fmt((lo+hi)/2)}",
        "Fee sensitivity": (f"E={fmt(-f*volume/mean)}, slope {fmt(-volume/240)}/s per tick, "
                            f"formal f*={fmt(price)}"+(" outside support" if price > 1 else
                            f" ticks [{math.floor(8*price)/8},{math.ceil(8*price)/8}]")),
        "Interval sensitivity": f"Left E=0 at 240 s, right limit {fmt(after/240)}/s, no break",
        "Latency class": "min, positive through 300 s, no finite cutoff on the visit grid"})
    return entries


@lru_cache(maxsize=8)
def _rival(env):
    """Best nonshipping mixed factor, independently summed on the ready wallet."""
    law = env.customer_demand
    dealer = policy(law, env, "mixed")
    hold = dealer.keywords["plan"]._replace(send=(False, False))
    actual = _operating(env, "mixed", partial(_dispatch, plan=hold, expected=(env, "mixed")))[0]
    total = sum(p*_loss(g) for _,g,x,p in actual)
    _, (early, _, other) = _quotes(env, "mixed", 1, _forecast(env, truth(env)))
    return (early+other)/2, total


def _six_visits(rows):
    """Ordinary raw moments of operating gain and a separate final paid mark."""
    v = [[Fraction(1), 0, 0, 0, 0] for _ in rows]
    for step in range(6):
        v = [[sum(p*math.comb(k,l)*v[j][l]*(g+(0 if step else x))**(k-l)
                  for j,g,x,p in row for l in range(k+1)) for k in range(5)] for row in rows]
    _, m, e2, e3, e4 = v[0]
    return m, e2-m*m, e3-3*e2*m+2*m**3, e4-4*e3*m-3*e2**2+12*e2*m*m-6*m**4


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    model = fw.DeliveryRound()
    dealer = policy(law, env, mode)
    plan = dealer.keywords["plan"]
    rows = _operating(env, mode, dealer)
    kernel = fw.compile_policy(model, model.states(env), env, mode, dealer)
    recurrent = kernel.long_run_class()[1]
    tests = {}
    for i, (x, y) in enumerate(zip(_rates(rows), recurrent.cumulants()),1):
        tests[f"c{i}"] = x, y
    for i, (x, y) in enumerate(zip(_six_visits(rows), fw.finite_moments(kernel,1440)["cumulants"]),1):
        tests[f"finite{i}"] = x,y
    w = law.survival
    a,b = plan.ready
    c,u = plan.pending
    value, cash = _rival(env)
    tests["rival"] = value, cash
    root = (float(a+u)+math.sqrt(float((a-u)**2+4*b*c)))/2
    if min(value-a, value-u, (value-a)*(value-u)-b*c) <= 0:
        raise ArithmeticError("nonshipping guarantee fails")
    tests["preference"] = root, math.exp(240*recurrent.spectral_rate(8*math.log(float(RISK_BASE))))
    tests["gap"] = -480/math.log(float(w**7/2)), recurrent.relaxation()
    weights = tuple(model.stationary_visits(env, mode, dealer))
    def mean(fn):
        return sum(r.weight*fn(r) for r in weights)
    sent = mean(lambda r:r.sent)
    issued = mean(lambda r:r.pending)
    tests["receipt"] = (w**7/2)/(1-w**8+w**7/2), issued
    tests["shipment"] = (1-issued)/2, sent
    facts = model.timing(env, mode, dealer)
    marg = facts["calendar_inventory"]
    duration = env.transfer_mean-18
    unseen = math.exp(-12/duration)
    tests["cargo"] = (float(sent)*(18+duration*(1-float(w**7)*unseen))
                      +float(issued*(1-w**8))*duration*unseen)/240, marg[0,0,1,1]
    lost = mean(lambda r:r.sold*(180+(12 if mode=="taker" else 24)-60*r.stage-(12 if r.code<0 else 24)))
    tests["inventory"] = 1-lost/240, sum(k*k*p for (_,_,_,k),p in marg.items())
    j, a = env.news_move, env.informed_move
    k = mean(lambda r:r.sold)
    adverse = mean(lambda r:r.sold*int(r.stage==2 and r.code>0))
    f, cost = num(env.maker_fee), num(env.new_cost)
    premium = mean(lambda r:r.sold*(law.premiums[r.stage-1]+2))
    spread = mean(lambda r:r.sold*(max(r.code,0)-2-int(mode=="taker")))
    m = _rates(rows)[0]*240
    fees = -2*k*f
    toll = -sent*num(env.route_cost(1))
    ticket = m-spread-fees-premium+a*adverse-toll
    channels = (spread, fees, premium, -a*adverse, 0, 0, 0, ticket, toll)
    for i, key in enumerate(model.channels):
        tests[key] = channels[i], mean(lambda r:r.cash[i])-(mean(lambda r:r.move) if i==4 else 0)
    v = a*a+5*j*j/4
    fourth = a**4+15*a*a*j*j/2+41*j**4/16
    cov = adverse*(law.premiums[1]+plan.sales[1]-2*f-cost)
    fit = fw.joint_convexity(recurrent, 240, "stationary")
    tests["slope"] = 1+(a*cov-v*k-j*j*adverse)/(2*v), fit["beta"]
    tests["curvature"] = j*j*(cov-3*a*k-5*a*adverse/2)/(fourth+v*v), fit["gamma"]
    tests["timer"] = _interval_mean(rows,w,2), _rates_skipping(rows,w)
    def changed(market):
        return _rates(_operating(market, mode, partial(_dispatch, plan=plan, expected=(market, mode))))[0]*240
    tests["fee"] = m-k/4, changed(replace(env,maker_fee=.25,taker_fee=.25))
    tests["news"] = m, changed(replace(env,news_move=j+2))
    tests["adverse"] = m-adverse, changed(replace(env,informed_move=a+1))
    fixed, linear, square = _flow(env,mode,plan)
    for i in (0,1,2,3,4):
        x = Fraction(i,4)
        tests[f"flow{i}"] = fixed+x*(linear+x*square), changed(replace(env,customer_demand=replace(law,activity=x)))
    large = policy(law,env,mode,size=2)
    fixed,linear,square = _flow(env,mode,large.keywords["plan"],2)
    x = law.activity
    tests["capacity"] = fixed+x*(linear+x*square), _rates(_operating(env,mode,large,2))[0]*240
    return tests


def _rates_skipping(rows,w):
    transition = np.array([[sum(p for j,g,x,p in row if j==i) for i in (0,1)] for row in rows],float)
    payment = np.array([sum(p*g for j,g,x,p in row) for row in rows],float)
    product = transition @ np.array([[1,0],[1-float(w)**8,float(w)**8]])
    stationary = np.linalg.solve(np.eye(2)-product.T+np.ones((2,2)),np.ones(2))
    return stationary @ payment/2


def _idle_rates(env):
    shared = env.name == "Common"
    scale = 2*env.size_benchmark
    rate = env.touch_rate if shared else env.hit_intercept*math.exp(env.kappa*env.half_spread)
    flow = (3 if shared else 2)*rate*env.informed_move**2/2
    news = env.news_rate*env.news_move**2
    variance = env.sigma**2*(17/16 if shared else 1)+flow+news
    fourth = flow*env.informed_move**2+news*env.news_move**2
    if shared:
        variance += env.drift_amplitude**2/env.signal_rate
        fourth += (.75*(env.sigma**4+flow**2)/env.signal_rate
                   -3*env.drift_amplitude**4/env.signal_rate**3)
    return scale**2*variance, scale**4*fourth


@lru_cache(maxsize=8)
def _idle(name):
    env = fw.market_preset(name)
    model = fw.InactiveSpotPair(same_asset=True)
    k = fw.compile_policy(model, model.states(env), env, "mixed", policy)
    return _idle_rates(env), k.cumulants()[1::2]


def claims():
    points = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    def claim(key):
        return dict(points=points, formula=lambda p:_verify(**p)[key][0],
                    reference=lambda p:_verify(**p)[key][1])
    names = ("c1","c2","c3","c4","finite1","finite2","finite3","finite4","rival","preference",
             "gap","receipt","shipment","cargo","inventory",*fw.DeliveryRound.channels,
             "slope","curvature","timer","fee","news","adverse","capacity",
             "flow0","flow1","flow2","flow3","flow4")
    result = {key:claim(key) for key in names}
    for i in range(2):
        result[f"endowment{2*i+2}"] = dict(
            points=[dict(name=n) for n in fw.PRESET_ROWS],
            formula=lambda p,i=i:_idle(**p)[0][i], reference=lambda p,i=i:_idle(**p)[1][i])
    return result


def _check_admission(env):
    law = env.customer_demand
    sale = fw.DeliveryWindow(60, 72, 1, 0, 0, False, (1, 0), 0, 100, law.touch(1, 100))
    lower = tuple(x/2 for x in truth(env))
    base, = policy(sale, env, "maker")
    changed, = policy(sale, env, "maker", estimates=lower)
    if changed.intent.reservation != base.intent.reservation+1:
        raise ArithmeticError("sale reused the old forecast")
    plan = policy(law, env, "maker", estimates=(*lower[:2], 1))
    if (plan(sale, env, np.array(["maker"]))
            or policy(sale, env, "maker", estimates=(*lower[:2], True))):
        raise ArithmeticError("invalid role or markout admitted a sale")
    for changes in (dict(news_move=float(env.news_move)), dict(informed_move=True)):
        try:
            replace(env, **changes)
        except ValueError:
            continue
        raise ArithmeticError("untyped physical movement admitted to the cache")
    if policy(sale, env, "maker", estimates=(env.kappa, 16, 1)):
        raise ArithmeticError("forecast exceeded the stressed payment grid")
    origin = (2**53-241)//240*240
    for stage in range(4):
        source = origin+60*stage
        i = int(stage > 0)
        sold = int(stage == 3)
        mark = 100 if not sold else 100+int(next(law.marks(env.news_move, env.informed_move))[1])
        view = fw.DeliveryWindow(source, source+12, stage, i, 1, False, (1-i, i-sold),
                                 sold, mark, law.touch(stage, mark))
        if not plan(view, env, "maker") or plan(view._replace(source=source+240, time=source+252), env, "maker"):
            raise ArithmeticError("delivery clock must admit or reject a whole visit")


def verification_cases():
    extra = additional_markets()
    _check_admission(extra["Dear late stock"])
    evaluations = {mode:{} for mode in fw.MODE_NAMES}
    timing = {mode:[] for mode in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(v, actions):
                for view in (v, v._replace(stopped=True), v._replace(pending=(1,)),
                             v._replace(time=v.time+.001), v._replace(holdings=(1,1))):
                    timing[mode].append((view,env))
            case = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((case["model"].observe(case["states"][0], env), env))
    return dict(definitions=definitions(),additional_markets=extra, unavailable={},prepare=gc.collect,
                evaluations=evaluations,timing=timing, claims=claims())


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        roi = ("e_R M(z)^(N−1)b(z), index/(8C/U), strict loss, inclusive quantiles and fractional ES. "
               "Idle Y=QΔS.")
        size = ("Mean +Θ(NmU/C), SD +Θ(√(NV)U/C), skew and excess signs of T₃,T₄ at Θ(N⁻½), Θ(N⁻¹). "
                "Outer quantile gaps ±Θ(SD), median gap o(SD), lower ES gap −Θ(SD), −log loss +Θ(NLι). "
                "Idle symmetric, SD +Θ(√T Q√v₀/C).")
        third = "Positive" if mode=="maker" else "Negative on Fading, positive elsewhere"
        spread = {"maker":"Positive", "taker":"Negative", "mixed":"Positive on Dear, negative elsewhere"}[mode]
        mark = {"maker":"−Θ(AK₁)", "taker":"zero", "mixed":"−Θ(AK₁) on Fading, zero elsewhere"}[mode]
        result[mode] = {
            "Edge rate": ("mU/L from the stationary two-state mean.", "Positive Θ((x−x*)U/L) near the "
                          "regular break, idle zero.", "exact"),
            "Sources of edge": ("U/L times E[(d−2−t)K, −2fK, (Dᵢ+2)K, −KX, n(X−X₋), "
                                "0, 0, −cNₒ, −F I_send].",
                                spread+" spread Θ(K₀), fees −Θ(fK₀), basis +Θ(K₀), mark "+mark+
                                ", messages −Θ(c), delivery −Θ(Fλ) in U/L. Other and idle means zero.", "exact"),
            "Variance rate": ("VU²/L from log ρ. Idle Q²v₀.",
                              "Positive Θ(U²/L) at fixed regimes, idle Θ(Q²v₀).", "exact"),
            "Sharpe rate": ("m/√(LV).", "Positive Θ((x−x*)/√(LV)) at a regular break, idle zero.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", third+" Θ(L) locally, idle zero.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Negative Θ(L) locally, idle sign of fourth rate.", "exact"),
            "Terminal loss exponent": ("−min log ρ(M(z))/L over 0<z≤1.",
                                       "Positive Θ(m²/(LV)) near a regular break, idle zero.", "numeric"),
            "Drawdown exponent": ("ρ(M(exp(−R*U/8)))=1 at R*>0.",
                                  "Positive Θ(m/(UV)) near a regular break, idle zero.", "numeric"),
            "Tail class": ("Bounded prices and trades per visit. Idle diffusion with compound jumps.",
                           "Active extrema ±Θ(NU), idle unbounded with exponential moments.", "exact"),
            "Decision-horizon convexity": ("β/z₀=n+(AB₁−vK₀−J²K₁)/(2v), "
                                             "Γτ/z₀=J²(B₁−3AK₀−5AK₁/2)/(H+v²).",
                                             "β +Θ(z₀), Γ −Θ(z₀/τ) locally, idle Q and zero.", "exact"),
            "Relaxation-horizon convexity": ("Par reset gives β=nz₀, Γ=0. Common β=Q, Γ=0.",
                                               "Slope +Θ(z₀), zero curvature. No positive clock on other idle laws.", "exact"),
            "Inventory": ("Transit λ(18+d_AB)/L, sold Dₖ, rest settled. RMS²/z₀²=n²−Σk(2n−k)Dₖ. "
                          "Relaxation −2L/log(w_D⁷/2).",
                          "RMS and bound +Θ(nz₀), relaxation +Θ(L) on the rail range. "
                          "Idle fixed stock, Common time Θ(1/r_Y).", "exact"),
            "Capital": ("n(P₀z₀+300U). Idle 4qP₀.", "Positive Θ(nP₀z₀) at fixed reserve ratio.", "exact"),
            "One-day ROI": (roi,size,"numeric"),
            "Thirty-day ROI": (roi,size,"numeric"),
            "Capacity": ("Reoptimize at n=1,2. E⁺=(m₂−m₁)/m₁.",
                         "Positive Θ(1) locally, boundary two. Idle undefined.", "exact"),
            "Volatility sensitivity": ("At fixed plan ∂m/∂J=−E[Kj(1+b/2)]=0.",
                                       "Zero, no break. Idle undefined.", "exact"),
            "Toxicity sensitivity": ("E=−AK₁/m, A*=A+m/K₁ if K₁>0.", mark+" divided by m. Idle undefined.", "exact"),
            "Flow sensitivity": ("m=a₀+a₁x+a₂x², E=x(a₁+2a₂x)/m. First positive root x*.",
                                 "Positive Θ(x/(x−x*)) at the break, idle undefined.", "numeric"),
            "Fee sensitivity": ("Shared charge E=−2fK₀/m, f*=f+m/(2K₀).",
                                "Negative Θ(fK₀/m), idle undefined.", "exact"),
            "Interval sensitivity": ("g=ceil(Δ/L), pending entry and survival scaled by w_D^(8(g−1)). "
                                     "Divide the adjusted visit mean by g.",
                                     "Flat between cutoffs, negative step at L. Positive Θ(1/g) of edge. Idle undefined.", "exact"),
            "Latency class": ("Supremum of profitable timer spacings with fixed intravisit callbacks.",
                              "Minutes, unbounded on the extended timer grid, idle none.", "exact"),
            "Time per event": ("Check both lines and read the dispatch bit or sale code.",
                               "Θ(1) with two bounded statements.", "exact"),
            "Memory": ("Store two sale codes, two bits and one live commitment.",
                       "Θ(1) at bounded precision.", "exact"),
            "Offline cost": ("Compare Aₒ alternatives on S sign and size combinations, then two thresholds.",
                             "Θ(Aₒ S) arithmetic operations on the fixed grid, idle Θ(1).", "exact")}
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
