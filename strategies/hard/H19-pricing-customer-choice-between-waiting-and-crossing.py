"""H19. Price the customer's choice of role before valuing a surviving ask."""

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
PAR = fw.RoleSession.par
BASE = Fraction(127, 128)


def additional_markets():
    return {name: fw.role_preset(name, gap=g, activity=x, toxic=p, costly=b, reach=r, priority=s,
                                 high=1/2, low_access=lo, high_access=hi, adverse=a, news=v)
            for name, g, x, p, b, r, s, lo, hi, a, v in (
                ("Brief opportunity", 4, 7/8, 5/8, 3/8, 49/64, 15/16, 3/8, 5/8, 2, 3),
                ("Patient sellers", 17, 15/16, 1/8, 1/32, 9/16, 31/32, 13/16, 7/8, 26, 3),
                ("Changing access", 6, 15/16, 1/2, 1/8, 225/256, 7/8, 3/8, 7/8, 4, 4))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = estimates
    r = env.customer_demand.reach
    if slope != env.kappa:
        root = Fraction(math.isqrt(r.numerator), math.isqrt(r.denominator))
        if root**2 != r or slope not in (env.kappa/2, env.kappa*1.5):
            raise ValueError("expected half or three-halves of the physical slope")
        r = root if slope < env.kappa else root*r
    if v not in (env.news_move/2, env.news_move, 1.5*env.news_move) or a not in (
            env.informed_move/2, env.informed_move, 1.5*env.informed_move):
        raise ValueError("unsupported price forecast")
    return r, num(v), num(a)


def _menu(mode, clip):
    bids = [(0, 0)]
    if mode != "taker":
        bids.extend(product((1, 2, 3), range(1, clip+1)))
    return tuple(product(bids, (0,) if mode == "maker" else range(clip+1)))


@lru_cache(maxsize=2048)
def _loss(y):
    power = 8*y
    if power != int(power):
        raise ValueError("gain off the settlement lattice")
    return BASE**int(power)


@lru_cache(maxsize=256)
def _tables(env, mode, estimates, clip):
    law = env.customer_demand
    reach, v, a = _forecast(env, estimates)
    c = num(env.new_cost)
    d = law.gap-2*num(env.maker_fee)-int(mode == "taker")
    miss = _loss(-c)

    @lru_cache(None)
    def filled(z, i, q):
        return sum(_loss(q*(d+i-a*z+news)-c) for news in (-v, v))/2

    def score(h, bid, k):
        i, n = bid
        total = 0
        for z, prior, cross, wait in law.choices(h, bid, reach):
            early = cross*(filled(z, i, n)-1) if n else 0
            late = h*wait*(miss*(1+law.priority*(filled(z, 0, k)-1))-1) if k else 0
            total += prior*(early+late)
        return (miss if n else 1)*(1+law.activity*total)

    menu = _menu(mode, clip)
    return MappingProxyType({h: MappingProxyType({a: score(h, *a) for a in menu})
                             for h in (law.low_access, law.high_access)})


def _bind(env, mode, estimates, clip, chosen):
    law = env.customer_demand
    f8, c8 = int(8*env.maker_fee), int(8*env.new_cost)
    chosen = {h: chosen[h] for h, _ in law.levels}
    receipts = {}
    for h, ((i, n), k) in chosen.items():
        receipts[law.dates[0], h, PAR, 0, 0] = (1, 8*(PAR-law.gap-i)+f8, n)
        start = c8*bool(n)
        for z, early, live, _ in law.outcomes(h, (i, n), law.reach):
            if live:
                receipts[law.dates[1], h, PAR, 0, start] = (1, 8*(PAR-law.gap)+f8, k)
            for q, _ in law.purchases(n if early else 0, k if live else 0):
                paid = start+c8*bool(live and k)+q*(8*(PAR-law.gap-i*early)+f8)
                for news in (-env.news_move, env.news_move):
                    mark = PAR+news-z*env.informed_move
                    receipts[law.dates[2], h, mark, q, paid] = (-1, 8*(mark-int(mode == "taker"))-f8, q)
    return fw.bind_policy(_dispatch, expected=(env, mode), estimates=estimates, clip=clip,
                          opening=MappingProxyType(chosen), receipts=MappingProxyType(receipts))


@lru_cache(maxsize=256)
def _solve(env, mode, estimates, clip):
    fw.RoleRound().states(env)
    tables = _tables(env, mode, estimates, clip)
    return _bind(env, mode, estimates, clip, {h: min(t, key=t.get) for h, t in tables.items()})


def policy(state, env, mode, *, clip=2, estimates=None):
    law = env.customer_demand
    if (not isinstance(law, fw.RoleSession) or mode not in fw.MODE_NAMES
            or type(clip) is not int or clip not in (1, 2)):
        return ()
    belief = truth(env) if estimates is None else tuple(estimates)
    if len(belief) != 3 or any(not fw._band_input(v) or v <= 0 for v in belief):
        raise ValueError("expected positive reach slope, news and adverse forecasts")
    plan = _solve(env, mode, belief, clip)
    return plan if state is law else plan(state, env, mode)


def _dispatch(state, env, mode, *, expected, estimates, clip, opening, receipts):
    if expected != (env, mode):
        return ()
    law = env.customer_demand
    if state is law:
        return _solve(env, mode, estimates, clip)
    if (type(state) is not fw.RoleWindow or state.secured is not True
            or type(state.pending) is not tuple or state.pending
            or type(state.source) is not int or not 0 <= state.source < 2**53-PERIOD
            or type(state.time) is not int or state.time != state.source+12
            or type(state.access) is not Fraction or state.access not in opening
            or type(state.mark) is not int or not 0 < state.mark < 2*PAR
            or type(state.stock) is not int or not 0 <= state.stock <= clip
            or type(state.debit8) is not int or not 0 <= state.debit8 <= 8*law.capital
            or type(state.touch) is not fw.Touch):
        return ()
    when = state.source % PERIOD
    key = when, state.access, state.mark, state.stock, state.debit8
    ticket = receipts.get(key)
    if not ticket or not ticket[2] or state.touch != law.touch(when, state.mark):
        return ()
    side, price8, q = ticket
    return (fw.QuoteIntent(side, price8/8, q, good_through=state.source+55),)


def robust_policy(env, mode, kappa, volatility, markout):
    return policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.RoleRound().timing(env, mode, algorithm)


def _rows(env, mode, plan):
    return fw.RoleRound().visits(env, mode, plan)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    var, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2, 3, 4))
    return mean, var, third, fourth-3*var**2


def _risk(rows):
    return sum(r.weight*_loss(sum(r.cash)) for r in rows)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.RoleSession):
        return 0.
    steps, rest = divmod(horizon, PERIOD)
    if rest or steps < 1:
        raise ValueError("use complete settlement cycles")
    rows = _rows(env, mode, algorithm(env.customer_demand, env, mode))
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.RoleSession)
    if active:
        model = fw.RoleRound()
        states = model.states(env)
        options = model.timing(env, mode, algorithm, trace)
        capital = env.customer_demand.capital
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="No seller appointment. Unenrolled account holds only cash."),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        capital = fw.RoleSession.capital
    trial = dict(initial=0, starting_state="one book at par, funded cash balance, zero stock" if active else "cash only",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/1024 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=619073)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _kernel(env, mode, algorithm):
    model = fw.RoleRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    return full, full.long_run_class()[1]


def _loadings(rows):
    lots = sum(r.weight*r.stock for r in rows)
    adverse = sum(r.weight*r.stock*r.toxic for r in rows)
    posted = sum(r.weight*(r.opening[0][1] > 0) for r in rows)
    return lots, adverse, posted


def supplement(env, mode, algorithm, profile):
    law = env.customer_demand
    if not isinstance(law, fw.RoleSession):
        cells = {"Time per event": "1 eligibility check, 0 orders",
                 "Memory": "0 appointment tables or live orders", "Offline cost": "0 appointment solves"}
        cells.update({k: "No appointment, zero edge, undefined elasticity"
                      for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    count = {"maker": 7, "taker": 3, "mixed": 21}[mode]
    cells = {"Time per event": "1 receipt lookup, ≤1 order",
             "Memory": "≤2 plans, ≤36 receipt keys, ≤1 pending",
             "Offline cost": f"2 access levels × {count} plans × 2 types × 2 waiting costs, bind supported reports"}
    plan = algorithm(law, env, mode)
    one = policy(law, env, mode, clip=1, estimates=plan.keywords["estimates"])
    small = _summary(_rows(env, mode, one))[0]
    rows = _rows(env, mode, plan)
    mean = _summary(rows)[0]
    lots, bad, posted = _loadings(rows)
    fee, a, x = num(env.maker_fee), env.informed_move, law.activity
    charge = posted*num(env.new_cost)
    if float(mean/PERIOD) != profile["edge"]:
        raise ArithmeticError("customer edge mismatch")
    fmt = lambda z: fw.number(float(z))
    elastic = lambda y: fmt(y/mean) if mean else "undefined"
    best = max(0, small, mean)
    limits = ",".join(str(j) for j, y in enumerate((0, small, mean)) if y == best)

    def wins(slope, now, low, high, scale=1):
        grid = [k for k in range(low, high+1) if mean-slope*(Fraction(k, scale)-now) > 0]
        return f"{min(grid)}–{max(grid)}" if grid else "none"

    active = mean > 0
    flow = "above "+fmt(x*charge/(mean+charge))+" through 1" if mean+charge > x*charge else "nowhere"
    cells.update({
        "Capacity": "one lot "+fmt(small/PERIOD)+"/s, E="+elastic(2*(mean-small))+", best limit "+limits,
        "Volatility sensitivity": "E="+elastic(0)+", positive ticks "+("1–32" if active else "none"),
        "Toxicity sensitivity": "E="+elastic(-a*bad)+", positive ticks "+wins(bad, a, 1, 32),
        "Flow sensitivity": "E="+elastic(mean+charge)+", positive "+flow,
        "Fee sensitivity": "E="+elastic(-2*fee*lots)+", positive eighths "+wins(2*lots, fee, 0, 128, 8),
        "Interval sensitivity": "E="+elastic(0)+" inside hourly steps, "+
                                ("positive all steps" if active else "no profitable step"),
        "Latency class": "min, unbounded spacing with later orders protected" if active else "none"})
    return cells


def _best(law, table):
    return sum(w*min(table[h].values()) for h, w in law.levels)


def _residuals(env, mode, estimates, clip, chosen):
    """Value actual debits and credits, independently of the factorized objective."""
    law = env.customer_demand
    r, v, a = _forecast(env, estimates)
    fee, cost = num(env.maker_fee), num(env.new_cost)
    table = _tables(env, mode, estimates, clip)
    possible = {h for h, p in ((law.low_access, 1-law.high), (law.high_access, law.high)) if p}
    if set(chosen) != possible:
        raise ArithmeticError("opening plan contradicts the access distribution")
    for h, scores in table.items():
        if len(scores) != (1+3*clip*(mode != "taker"))*(1+clip*(mode != "maker")):
            raise ArithmeticError("incomplete seller menu")
        for (bid, k), value in scores.items():
            i, n = bid
            total = 0
            for z, early, post, p in law.outcomes(h, bid, r):
                live = post and k > 0
                attempts = bool(n)+live
                fills = ((0, 1-law.priority), (k, law.priority)) if live else ((early*n, 1),)
                for q, w in fills:
                    buy = q*(PAR-law.gap-i*early+fee)+cost*attempts
                    for news in (-v, v):
                        sale = q*(PAR-a*z+news-int(mode == "taker")-fee)-cost*bool(q)
                        total += p*w*_loss(sale-buy)/2
            yield abs(value-total)
        if h not in chosen:
            continue
        optimum = min(scores, key=lambda pair: (scores[pair], pair))
        if optimum != chosen[h]:
            raise ArithmeticError("incorrect price, size or tie rule")
        yield scores[chosen[h]]-min(scores.values())


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    plan = algorithm(law, env, mode)
    for clip in (1, 2):
        current = plan if clip == 2 else policy(law, env, mode, clip=clip, estimates=estimates)
        yield "conditional optimum "+str(clip), max(_residuals(env, mode, estimates, clip,
                                                                current.keywords["opening"])), 0
        rows = _rows(env, mode, current)
        for row in rows:
            (i, n), k = row.opening
            if (max(n, k) > clip or row.early and row.eligible or row.stock not in
                    ((n,) if row.early else (0, k) if row.eligible else (0,))):
                raise ArithmeticError("contradictory purchase receipt")
            if sum(row.cash) < -195:
                raise ArithmeticError("unfunded customer path")
        yield "cash reserve "+str(clip), max(0, 719*195+16451-law.capital), 0
        if tuple(estimates) == truth(env):
            target = _best(law, _tables(env, mode, estimates, clip))
            yield "physical loss "+str(clip), abs(target-_risk(rows)), 0
    _, kernel = _kernel(env, mode, plan)
    rates = kernel.cumulants()
    target = _summary(rows)
    yield "cash cumulants", max(abs(float(x/PERIOD)-y) for x, y in zip(target, rates)), 0
    size = max(float(abs(sum(r.cash))) for r in rows)
    if size:
        ref = fw.check_cauchy_derivatives(kernel, (.16/size, .24/size))
        yield "relative two radii", float(np.max(np.abs(ref-rates)/np.abs(rates))), 1.e-6
    else:
        yield "constant cash", max(abs(rates)), 0
    yield "independent endpoints", abs(kernel.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    a, v, x = env.informed_move, env.news_move, law.activity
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
        tests[f"score{clip}"] = (_best(law, _tables(env, mode, truth(env), clip)),
                                _risk(_rows(env, mode, current)))
    lots, bad, posted = _loadings(rows)
    charge = c*posted
    paid = sum(r.weight*(bool(r.stock)+bool(r.eligible and r.opening[1])) for r in rows)
    improvement = sum(r.weight*r.opening[0][0]*r.stock for r in rows if r.early)
    expected = (improvement-(2+int(mode == "taker"))*lots, -2*f*lots, (law.gap+2)*lots,
                -a*bad, 0, 0, 0, -charge-c*paid)
    for i, key in enumerate(fw.RoleRound.channels):
        tests[key] = expected[i], sum(r.weight*r.cash[i] for r in rows)
    tests["wealth"] = sum(expected), mean
    clock = fw.RoleRound().timing(env, mode, plan)
    duration = 1140 if mode == "taker" else 1170
    total = sum(r.weight*(2100 if r.early else duration)*r.stock**2 for r in rows)
    tests["residence"] = total/PERIOD, sum(p*q*q for q, p in clock["calendar_inventory"].items())
    tests["redraw"] = 0, kernel.relaxation()
    z = x*law.toxic
    yz = sum(r.weight*(r.toxic-z)*sum(r.cash) for r in rows)
    variance = v*v+a*a*z*(1-z)
    squared = z*(1-z)*(a**4*(1-2*z)**2+4*a*a*v*v)
    beta = (v*v*lots-a*yz)/(2*variance)
    gamma = (a*a*(1-2*z)*yz-2*a*v*v*(bad-z*lots))/(squared+2*variance**2)
    ref = fw.joint_convexity(kernel, PERIOD, "stationary")
    tests["slope"] = beta, ref["beta"]
    tests["curvature"] = gamma, ref["gamma"]

    def changed(da=0, dv=0, df=0, activity=x):
        other = fw.role_preset(name, news=v+dv, adverse=a+da, fee=float(f+df), cost=float(c),
                               **vars(replace(law, activity=activity)))
        fixed = _bind(other, mode, truth(env), 2, plan.keywords["opening"])
        return _summary(_rows(other, mode, fixed))[0]

    gain = (mean+charge)/x
    tests["toxicity"] = mean-bad, changed(da=1)
    tests["volatility"] = mean, changed(dv=1)
    tests["fee_axis"] = mean-lots/4, changed(df=Fraction(1, 8))
    tests["activity"] = gain/2-charge, changed(activity=Fraction(1, 2))
    tests["break_even"] = 0, changed(activity=charge/gain)
    return tests


@lru_cache(maxsize=8)
def _selection(toxic, costly, reach):
    p, b, r = Fraction(toxic, 8), Fraction(costly, 8), Fraction(reach, 64)
    env = additional_markets()["Brief opportunity"]
    law = replace(env.customer_demand, toxic=p, costly=b, reach=r)
    other = fw.role_preset(env.name, news=env.news_move, adverse=env.informed_move, **vars(law))
    action = {h: ((2, 2), 2) for h, _ in law.levels}
    rows = _rows(other, "mixed", _bind(other, "mixed", truth(other), 2, action))

    def posterior(high, early):
        group = [row for row in rows if row.access == high and row.stock and row.early == early]
        return sum(row.weight*row.toxic for row in group)/sum(row.weight for row in group)

    lo, hi = law.low_access, law.high_access
    return {"cross_low": (p, posterior(lo, True)), "late_low": (p, posterior(lo, False)),
            "cross_high": (p/(p+(1-p)*b), posterior(hi, True)),
            "late_high": (p*(1-r)/(1-p*r), posterior(hi, False))}


@lru_cache(maxsize=12)
def _preference(x16, p16, u8):
    env = additional_markets()["Changing access"]
    u = Fraction(u8, 8)
    law = replace(env.customer_demand, activity=Fraction(x16, 16), toxic=Fraction(p16, 16), high=u)
    env = fw.role_preset(env.name, news=4, adverse=4, **vars(law))
    lo, hi = law.low_access, law.high_access
    mode = "mixed"
    best = policy(env.customer_demand, env, mode)
    first, second = ((2, 2), 2), ((1, 2), 2)
    if best.keywords["opening"] != {lo: first, hi: second}:
        raise ArithmeticError("changed optimal opening")
    paid = _risk(_rows(env, mode, best))
    tests = {}
    for label, rival in (("paid", env), ("free", replace(env, new_cost=0.))):
        table = _tables(rival, mode, truth(rival), 2)
        bids = {bid for bid, k in table[lo]}
        blind = min(sum(w*min(table[h][bid, k] for k in range(3)) for h, w in law.levels)
                    for bid in bids)
        one = sum(w*min(val for ((i, n), k), val in table[h].items() if n <= 1)
                  for h, w in law.levels)

        def replay(a, b):
            plan = _bind(rival, mode, truth(rival), 2, {lo: a, hi: b})
            return _risk(_rows(rival, mode, plan))

        tests[label+"_common"] = (min(replay(first, first), replay(second, second))-paid,
                                  blind-paid)
        small = [a for a in table[lo] if a[0][1] <= 1]
        choices = [min(small, key=table[h].get) for h in (lo, hi)]
        tests[label+"_one"] = replay(*choices)-paid, one-paid
        if min(blind, one) <= paid or paid >= 1:
            raise ArithmeticError("lost strict preference")
    return tests


@lru_cache(maxsize=32)
def _frontier(name, numerator):
    """Price an arbitrary access mixture both by conditioning and by a new solve."""
    env = additional_markets()[name]
    law = env.customer_demand
    u = Fraction(numerator, 10**8)
    other = replace(env, customer_demand=replace(law, high=u))
    moments = {}
    for mode in fw.MODE_NAMES:
        rows = _rows(env, mode, policy(law, env, mode))
        def mix(k):
            return sum(row.weight*sum(row.cash)**k*(u/law.high if row.access == law.high_access else
                       (1-u)/(1-law.high)) for row in rows)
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


@lru_cache(maxsize=6)
def _access_switch(name, offset):
    """Compare the mixed plans on either side of each within-region tie."""
    env = additional_markets()[name]
    law = env.customer_demand
    p, b, r = law.toxic, law.costly, law.reach
    c, d = num(env.new_cost), law.gap-2*num(env.maker_fee)

    def early(z, i, n):
        return sum(_loss(n*(d+i-env.informed_move*z+v)-c)
                   for v in (-env.news_move, env.news_move))/2-1

    def late(z, k):
        return _loss(-c)*(1+law.priority*early(z, 0, k))-1

    def avg(fn, *args):
        return (1-p)*fn(0, *args)+p*fn(1, *args)

    if name == "Brief opportunity":
        first, second = ((1, 2), 0), ((2, 2), 2)
        intercept = avg(early, 1, 2)-r*avg(early, 2, 2)
        slope = -(1-b)*(1-r)*avg(late, 2)
    else:
        first, second = ((1, 1), 1), ((1, 2), 2)
        intercept = b*avg(early, 1, 1)-b*(1-p)*early(0, 1, 2)-p*early(1, 1, 2)
        slope = (1-b)*(avg(late, 1)-(1-p)*late(0, 2))
    access = -intercept/slope+Fraction(offset, 10**6)
    trial = replace(env, customer_demand=replace(law, low_access=access, high_access=1, high=0))
    settings = trial.customer_demand
    expected = _loss(-c)*law.activity*(intercept+slope*access)
    selected = policy(settings, trial, "mixed").keywords["opening"]
    if selected != {access: first if offset <= 0 else second}:
        raise ArithmeticError("mixed access switch or tie order changed")

    def paid(choice):
        fixed = _bind(trial, "mixed", truth(trial), 2, {access: choice})
        return _risk(_rows(trial, "mixed", fixed))

    return {"access_switch": (expected, paid(first)-paid(second))}


def claims():
    def entry(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0],
                    reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    pairs = [dict(toxic=t, costly=b, reach=r) for t, b, r in product((4, 5), (2, 3), (36, 49))]
    box = [dict(x16=x, p16=p, u8=u) for x, p, u in product((14, 16), (7, 9), (3, 4))]
    box.append(dict(x16=15, p16=8, u8=4))
    frontiers = [dict(name=name, numerator=d) for name in additional_markets()
                 for d in (0, 13731981, 13731982, 50000000, 55841271, 55841272, 10**8)]
    switches = [dict(name=n, offset=j) for n in ("Brief opportunity", "Patient sellers")
                for j in (-1, 0, 1)]
    checks = ((_verify, cases), (_selection, pairs), (_preference, box), (_frontier, frontiers),
              (_access_switch, switches))
    return {k: entry(k, fn, points) for fn, points in checks for k in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    for market in extra.values():
        for u in (0, 1):
            law = replace(market.customer_demand, low_access=0, high_access=1, high=u)
            trial = replace(market, customer_demand=law)
            keys = policy(law, trial, "mixed").keywords
            if (set(keys["opening"]) != {u} or (600, u, PAR, 0, 0) not in keys["receipts"]
                    or any(row[1] != u or (not u and row[0] == 1560) for row in keys["receipts"])):
                raise ArithmeticError("unreachable access or missing opening in the live plan")
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                invalid = (dict(secured=False), dict(pending=(1,)), dict(time=view.time+1),
                           dict(access=float(view.access)), dict(mark=0), dict(stock=-1),
                           dict(debit8=-1), dict(touch=None), dict(stock=True), dict(source=-1))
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
    table = {}
    for mode in fw.MODE_NAMES:
        skew = "Positive" if mode == "maker" else "Negative on Patient sellers, positive elsewhere"
        excess = ("Positive on Brief opportunity and Changing access, negative on Patient sellers"
                  if mode == "taker" else "Positive only on Patient sellers" if mode == "maker" else "Negative")
        horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew sign as T₃ Θ(N⁻½), excess sign as T₄ Θ(N⁻¹), "
                   "outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
        cap = ("Positive Θ(1) locally." if mode == "mixed"
               else "Zero on Patient sellers, positive Θ(1) on the other two.")
        table[mode] = {
            "Edge rate": ("M/L=(xG−U)/L.", "Positive Θ((x−x*)G/L) above break.", "exact"),
            "Sources of edge": ("E[((iI−2−t)q,−2fq,(g+2)q,−aZq,vξq,0,0,−cJₘ)]/L.",
                                "Spread −Θ(x/L), basis +Θ(gx/L), fees −Θ(fx/L), response −Θ(ax/L), "
                                +("tickets −Θ(cx/L)" if mode == "taker" else "tickets −Θ(c/L)")
                                +", other means zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(x/L) as attendance falls.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)G/√(LV)) above break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", skew+", Θ(L) locally.", "exact"),
            "Kurtosis time": ("L g₄/V².", excess+", Θ(L) locally.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L over 0<z≤1.", "Positive Θ(M²/(LV)) near regular break.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1, R*>0.", "Positive Θ(M/V) near regular break.", "numeric"),
            "Tail class": ("Finite customer and news support.", "Endpoints ±Θ(N) at baseline.", "exact"),
            "Decision-horizon convexity": ("β=B₁/(2D₂), Γ=B₂/(D₄+D₂²).",
                                            "Locally β positive Θ(x), Γ negative Θ(x).", "exact"),
            "Relaxation-horizon convexity": ("Independent closing marks.", "No positive decay horizon.", "exact"),
            "Inventory": ("Weight q by time from purchase to sale over L.",
                          "RMS +Θ(√x), bound Θ(1), zero endpoint relaxation.", "exact"),
            "Capital": ("C=20P, one wallet.", "Positive Θ(P) at fixed cash ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("E=2(M−M₁)/M, cap both purchases.", cap, "exact"),
            "Volatility sensitivity": ("∂M/∂v=0 at fixed orders, v=1,…,32.", "Zero throughout.", "exact"),
            "Toxicity sensitivity": ("E=−aE[Zq]/M, a=1,…,32.", "Negative Θ(ax/M).", "exact"),
            "Flow sensitivity": ("E=xG/M, x*=U/G.", "Positive Θ(x/(x−x*)) above break.", "exact"),
            "Fee sensitivity": ("E=−2f E[q]/M, 8f=0,…,128.", "Negative Θ(fx/M).", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), late actions protected.", "Zero inside steps, +Θ(M/Δ) at large Δ.", "exact"),
            "Latency class": ("Supremum of profitable enrollment intervals.", "Unbounded on active baselines, min.", "exact"),
            "Time per event": ("One validated decision lookup.", "Positive Θ(1).", "exact"),
            "Memory": ("Two plans, eligible reports and pending ticket.", "Positive Θ(1).", "exact"),
            "Offline cost": ("Enumerate bids and contingent IOC sizes.", "Positive Θ(1) on bounded grids.", "exact")}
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
