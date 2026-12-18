"""H08. A private quote lottery against a single joint fill and price law."""

import argparse
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import lru_cache
import gc
from itertools import combinations, product
import json
import math
from pathlib import Path
import sys
from typing import NamedTuple

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
IDLE = fw.PairSession.none
CODES = {"maker": (1, 2), "taker": (0,), "mixed": (0, 1, 2)}
MOMENTS = ((0, 0), (1, 1), (Fraction(7, 4), Fraction(13, 4)))


def additional_markets():
    return {name: fw.pair_preset(name, gaps=gaps, contact=(p/16, q/16), immediate=u/16,
                                 reach=225/256, activity=3/4, primary_risk=3/8,
                                 adverse=a, news=v)
            for name, gaps, p, q, u, a, v in (
                ("Competing exposures", (5, 5), 12, 13, 14, 4, 8),
                ("Rare second buyer", (4, 10), 11, 3, 13, 6, 3),
                ("Deep discount", (13, 2), 13, 8, 14, 1, 3))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    k, v, a = fw.execution_estimates(estimates)
    if min(k, v, a) <= 0:
        raise ValueError("positive slope, news scale and selection move required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, k), v, a


def menu(mode, clip):
    def orders(secondary):
        return [IDLE]+[(i, n) for i in CODES[mode] if i or not secondary
                       for n in range(1, clip+1)]
    return tuple((a, b) for a in orders(False) for b in orders(True) if a[1]+b[1] <= 3)


def scores(env, mode, forecast, pair):
    """Two complete scores from contact marginals, simultaneous reach and conditional size."""
    law = env.customer_demand
    r, v, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)
    (i, z), (j, y) = pair
    p, q = law.probability(0, i, r), law.probability(1, j, r)
    b, b2 = MOMENTS[z]
    s, s2 = MOMENTS[y]
    opening = p*b*(law.gaps[0]+i)+q*s*(law.gaps[1]+j)
    net = p*b+q*s-2*p*q
    residual = p+q-2*p*q+Fraction(3, 4)*p*q*(z != y)
    exposure = p*b2+q*s2-2*p*q*b*s
    x = law.activity
    base = x*(opening-f*(p*b+q*s+net)-c*residual-net*(mode == "taker")
              -v*v*exposure/64)-c*(bool(z)+bool(y))
    return base-x*a*b*p*(1-p), base-x*a*s*q*(1-q)


class Solution(NamedTuple):
    value: Fraction
    first: Fraction
    pairs: tuple

    def weights(self):
        return zip(self.pairs, (self.first, 1-self.first))


def solve(rows, compatible=None):
    """First pure maximizer, then first strict improvement at each diagonal crossing."""
    best = max((Solution(min(a, b), Fraction(1), (i,)) for i, (a, b) in rows.items()),
               key=lambda x: x.value)
    for i, j in combinations(rows, 2):
        ai, bi = rows[i]
        aj, bj = rows[j]
        di, dj = ai-bi, aj-bj
        if di*dj >= 0 or (compatible is not None and not compatible(i, j)):
            continue
        w = dj/(dj-di)
        value = aj+w*(ai-aj)
        if value > best.value:
            best = Solution(value, w, (i, j))
    return best


@dataclass(frozen=True)
class Dispatch:
    env: object
    mode: str
    estimates: tuple
    clip: int
    solution: Solution = field(init=False)

    def __post_init__(self):
        # Only a fresh solve can create a live commitment. Replacing an
        # enrollment field reprices it, even when copied from another plan.
        if not isinstance(self.mode, str) or self.mode not in CODES:
            raise ValueError("unknown paired execution role")
        fw.PairRound(clip=self.clip).states(self.env)
        law = self.env.customer_demand
        if not law.activity or not all(0 < p < 1 for p in (*law.contact, law.immediate)):
            raise ValueError("expected positive activity and uncertain contact")
        estimates = fw.execution_estimates(self.estimates)
        forecast = _forecast(self.env, estimates)
        rows = {key: scores(self.env, self.mode, forecast, key) for key in menu(self.mode, self.clip)}
        object.__setattr__(self, "estimates", estimates)
        object.__setattr__(self, "solution", solve(rows))

    @property
    def first(self):
        return self.solution.first

    def draw(self, randrange):
        """Use an independent uniform integer prepared privately before sending either side."""
        word = randrange(self.first.denominator)
        if not fw._integer(word) or not 0 <= int(word) < self.first.denominator:
            raise ValueError("private draw outside the uniform integer range")
        return int(int(word) >= self.first.numerator)

    def __call__(self, state, env, mode):
        return policy(state, env, mode, prepared=self)


_prepare = lru_cache(maxsize=192)(Dispatch)


class _FixedPair(NamedTuple):
    """Settle the original choices at changed terms for the sensitivity proofs."""
    plan: Dispatch

    @property
    def first(self):
        return self.plan.first

    def __call__(self, state, env, mode):
        return _orders(state, env, mode, self.plan)


def _valid(view, e, plan):
    if (type(view) is not fw.PairWindow or type(view.touch) is not fw.Touch
            or view.secured is not True or type(view.pending) is not tuple or view.pending
            or any(type(x) is not int or x.bit_length() > 53 for x in (*view[:4], view.touch.bid, view.touch.ask,
                           view.touch.bid_lots, view.touch.ask_lots, *view[5:7]))
            or not 0 <= view.source < 2**53-3600 or view.time != view.source+12):
        return False
    if view.source % 3600 == 0:
        valid = (view.direction in (-1, 1) and view.mark == e.capital_mark and not view.position
                 and 0 <= view.ticket < len(plan.solution.pairs))
    else:
        delta = abs(view.mark-e.capital_mark)
        valid = (view.source % 3600 == 60 and not view.direction and not view.ticket
                 and abs(view.position) <= plan.clip
                 and delta in (e.informed_move+e.news_move, abs(e.informed_move-e.news_move)))
    return valid and view.touch == e.customer_demand.touch(view.mark, view.direction)


def policy(state, env, mode, *, estimates=None, clip=None, prepared=None):
    """Bind offline on the service description. A live view carries only the private ticket index."""
    law = env.customer_demand
    if not isinstance(law, fw.PairSession) or not isinstance(mode, str) or mode not in CODES:
        return ()
    if clip is not None and (type(clip) is not int or clip not in (1, 2)):
        if state is law and prepared is None:
            raise ValueError("expected integer pair clip one or two")
        return ()
    try:
        belief = None if estimates is None else fw.execution_estimates(estimates)
        if prepared is None:
            if belief is None:
                belief = fw.execution_estimates(truth(env))
            prepared = _prepare(env, mode, belief, 2 if clip is None else clip)
        elif (type(prepared) is not Dispatch or prepared.env != env or prepared.mode != mode
              or clip is not None and clip != prepared.clip
              or belief is not None and belief != prepared.estimates):
            return ()
    except ValueError:
        if state is law and prepared is None:
            raise
        return ()
    if state is law:
        return prepared
    return _orders(state, env, mode, prepared)


def _orders(state, env, mode, prepared):
    if not _valid(state, env, prepared):
        return ()
    law = env.customer_demand

    def ticket(side, gap, n):
        limit = state.mark-side*gap
        return fw.QuoteIntent(side, limit+side*env.maker_fee, n, good_through=state.source+42,
                              reduce_only=not state.direction)

    if not state.direction:
        q = state.position
        return (ticket(-1 if q > 0 else 1, -int(mode == "taker"), abs(q)),) if q else ()
    pair = prepared.solution.pairs[state.ticket]
    d = state.direction
    return tuple(ticket(side, g+i, n) for side, g, (i, n) in zip((d,-d), law.gaps, pair) if n)


def robust_policy(env, mode, kappa, volatility, markout):
    plan = policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))
    gc.collect()
    return plan


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.PairRound().timing(env, mode, algorithm)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.PairSession):
        return 0.
    steps, rest = divmod(horizon, 3600)
    if rest or steps < 1:
        raise ValueError("use whole hours")
    d = algorithm(env.customer_demand, env, mode)
    rows = fw.PairRound().visits(env, mode, d)
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.PairSession)
    if active:
        model = fw.PairRound()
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
    trial = dict(initial=0, starting_state="flat at par before the private draw" if active else "flat, idle",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/960 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=5802103)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    second, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2,3,4))
    return mean, second, third, fourth-3*second**2


def _terms(env, mode, plan):
    """Separate payment, repricing and message totals with the same approved orders."""
    law = env.customer_demand
    x, t = law.activity, law.primary_risk
    opening = volume = response = residual = tickets = basis = close = risk = Fraction(0)
    for pair, weight in plan.solution.weights():
        (i,z), (j,y) = pair
        p, q = law.probability(0, i, law.reach), law.probability(1, j, law.reach)
        b, b2 = MOMENTS[z]
        s, s2 = MOMENTS[y]
        w = x*weight
        opening += w*(p*b*(law.gaps[0]+i)+q*s*(law.gaps[1]+j))
        volume += w*2*(p*b+q*s-p*q)
        response += w*(t*b*p*(1-p)+(1-t)*s*q*(1-q))
        residual += w*(p+q-(2-Fraction(3,4)*(z != y))*p*q)
        tickets += weight*(bool(z)+bool(y))
        basis += w*(p*b-q*s)*(law.gaps[0]+2)
        close += w*(p*b+q*s-2*p*q)*(mode == "taker")
        risk += w*(p*b2+q*s2-2*p*q*b*s)
    cash = (opening-basis-close, -num(env.maker_fee)*volume, basis,
            -env.informed_move*response, 0, 0, 0, -num(env.new_cost)*(tickets+residual))
    return cash, volume, response, tickets, risk


def supplement(env, mode, algorithm, profile):
    cells = {}
    law = env.customer_demand
    if not isinstance(law, fw.PairSession):
        cells.update({k: "Zero edge, undefined elasticity, no break" for k in fw.PROFILE_METRICS[15:21]})
        cells.update({"Latency class": "none", "Time per event": "1 service check, 0 orders",
                      "Memory": "0 private tickets, 0 pending orders", "Offline cost": "0 payoff rows"})
        return cells
    rows = len(menu(mode, 2))
    cells.update({"Time per event": "1 private index, ≤2 opening orders or 1 reduction",
                  "Memory": f"≤2 live pairs, {rows} payoff pairs offline, ≤2 pending orders",
                  "Offline cost": f"{rows} rows × 2 scores, {rows*(rows-1)//2} row pairs"})
    plan = algorithm(law, env, mode)
    smaller = policy(law, env, mode, estimates=plan.estimates, clip=1)
    one = sum(_terms(env, mode, smaller)[0])
    cash, volume, response, tickets, risk = _terms(env, mode, plan)
    m = sum(cash)
    if not (m > 0 and volume > 0 and response > 0 and tickets > 0 and
            math.isclose(float(m/3600), profile["edge"], rel_tol=1.e-12)):
        raise ArithmeticError("check the physical operating region")
    f, a, x, bill = num(env.maker_fee), env.informed_move, law.activity, num(env.new_cost)*tickets
    a0, fee0 = a+m/response, f+m/volume
    best = "1" if one > m else "2" if one < m else "both"
    fmt = lambda y: fw.number(float(y))
    cells.update({
        "Capacity": (f"1, 2 lots earn {fmt(one)}, {fmt(m)} per hour, best {best}, left E={fmt(2*(m-one)/m)}. "
                     f"Physical score {fmt(m-env.news_move**2*risk/64)}"),
        "Volatility sensitivity": "E=0, no break",
        "Toxicity sensitivity": (f"E={fmt(-a*response/m)}, break {fmt(a0)}, "
                                 f"first nonpositive tick {math.ceil(a0)}"),
        "Flow sensitivity": f"E={fmt((m+bill)/m)}, activity break {fmt(x*bill/(m+bill))}",
        "Fee sensitivity": (f"E={fmt(-f*volume/m)}, slope {fmt(-volume/3600)}/s per tick, "
                            f"break {fmt(fee0)}, first nonpositive eighth {math.ceil(8*fee0)}/8"),
        "Interval sensitivity": f"Left E=0 at 3600 s, right limit {fmt(m/7200)}/s, no break",
        "Latency class": "min, unbounded admission spacing by skipping whole hours"})
    return cells


def _audit(env, mode, forecast, pair):
    """Expected score by summing clipped, marked allocations under each endpoint."""
    law = env.customer_demand
    (i,z), (j,y) = pair
    r, v, a = forecast
    f, c = num(env.maker_fee), num(env.new_cost)
    for vertex in (0, 1):
        value = -c*(bool(z)+bool(y))
        for sign, b, s, mass in law.allocations(pair, r, vertex):
            q = b-s
            gain = b*(law.gaps[0]+i)+s*(law.gaps[1]+j)+q*a*sign
            gain -= f*(b+s+abs(q))+c*bool(q)+abs(q)*(mode == "taker")
            value += law.activity*mass*(gain-(v*q)**2/64)
        yield value


def _proof(rows, solution):
    """Intersect all adverse-law half intervals. Require exact primal and dual feasibility."""
    value = solution.value
    lo, hi = Fraction(0), Fraction(1)
    for a, b in rows.values():
        if a > b:
            hi = min(hi, (value-b)/(a-b))
        elif a < b:
            lo = max(lo, (value-b)/(a-b))
        elif a > value:
            raise ArithmeticError("constant row dominates lower bound")
    if (lo > hi or not 0 < solution.first <= 1 or sum(p for _,p in solution.weights()) != 1
            or min(sum(p*rows[i][k] for i,p in solution.weights()) for k in (0,1)) != value):
        raise ArithmeticError("no saddle certificate")
    return lo, hi


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    law = env.customer_demand
    forecast = _forecast(env, estimates)
    for n in (1, 2):
        plan = (policy(law, env, mode, estimates=tuple(estimates), clip=n) if n == 1 else
                algorithm(law, env, mode))
        table = {key: tuple(_audit(env, mode, forecast, key)) for key in menu(mode, n)}
        yield f"all endpoint prices {n}", sum(table[i] != scores(env, mode, forecast, i) for i in table), 0
        lo, hi = _proof(table, plan.solution)
        yield f"exact dual interval {n}", max(0, lo-hi), 0
        rows = fw.PairRound(clip=n).visits(env, mode, plan)
        yield f"allocation weights {n}", abs(sum(r.weight for r in rows)-1), 0
        channels, _, _, _, risk = _terms(env, mode, plan)
        yield f"priced receipts {n}", max(abs(sum(r.weight*r.cash[j] for r in rows)-x)
                                            for j, x in enumerate(channels)), 0
        yield f"net risk {n}", abs(risk-sum(r.weight*(r.fills[0]-r.fills[1])**2 for r in rows)), 0
    model = fw.PairRound()
    full = fw.compile_policy(model, model.states(env), env, mode, algorithm)
    _, k = full.long_run_class()
    rates = k.cumulants()
    ref = np.asarray(fw.check_cauchy_derivatives(k, (.006, .009)))
    yield "central moments", max(abs(float(x/3600)-y) for x,y in zip(_summary(rows), rates)), 0
    yield "two radii", float(np.max(abs(ref-rates)/np.abs(rates))), 1.e-6
    yield "memory reset", abs(k.relaxation()), 0


def _rivals(rows):
    def aligned(i, j, field):
        return all(not a[1] or not b[1] or a[field] == b[field] for a,b in zip(i,j))
    single = {k:v for k,v in rows.items() if any(not z for _,z in k)}
    return (solve(single), solve(rows, lambda i,j: aligned(i,j,0)),
            solve(rows, lambda i,j: aligned(i,j,1)))


@lru_cache(maxsize=3)
def _comparison(level):
    base = next(iter(additional_markets().values()))
    law = replace(base.customer_demand, activity=Fraction(level, 8))
    env = replace(base, customer_demand=law)
    forecast = _forecast(env, truth(env))
    table = {i: scores(env, "mixed", forecast, i) for i in menu("mixed", 2)}
    rivals = _rivals(table)
    result = {}
    for key, winner in zip(("one_side", "fixed_price", "fixed_size"), rivals):
        def feasible(pair, bound):
            if key == "one_side":
                return any(not z for _,z in pair)
            field = int(key == "fixed_size")
            return all(not order[1] or order[field] == cap for order, cap in zip(pair,bound))
        choices = (((),) if key == "one_side" else
                   product((0,1,2) if key == "fixed_price" else (1,2), (1,2)))
        # Each commitment has its own adverse law. All compatible rows share it.
        values = []
        for bound in choices:
            subset = {i:v for i,v in table.items() if feasible(i, bound)}
            optimum = solve(subset)
            _proof(subset, optimum)
            values.append(optimum.value)
        result[key] = winner.value, max(values)
    for mode in ("maker", "mixed"):
        d = policy(law, env, mode)
        sol = d.solution
        _proof({i:table[i] for i in menu(mode, 2)}, sol)
        values = []
        for vertex in (0, 1):
            market = replace(env, customer_demand=replace(law, primary_risk=1-vertex))
            paths = fw.PairRound().visits(market, mode, _FixedPair(d))
            values.append(sum(r.weight*(sum(r.cash)-Fraction(env.news_move**2*(r.fills[0]-r.fills[1])**2,64))
                              for r in paths))
        if min(values) <= max(x.value for x in rivals):
            raise ArithmeticError("no strict preference on the claimed interval")
        result[mode] = sol.value, min(values)
        w = sol.first
        i,j = sol.pairs
        diff = w*abs(table[i][0]-table[i][1])
        t = Fraction(level-4, 5)
        actual = sum(min(sum(prob*p*table[k][v] for (k,prob),p in zip(sol.weights(), signals))
                         for v in (0,1)) for signals in ((t,0), (0,t), (1-t,1-t)))
        result[mode+"_leak"] = sol.value-t*diff, actual
    return result


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    model = fw.PairRound()
    plan = policy(env.customer_demand, env, mode)
    rows = model.visits(env, mode, plan)
    full = fw.compile_policy(model, model.states(env), env, mode, policy)
    _, k = full.long_run_class()
    tests = {}
    finite = fw.finite_moments(full, 21600)["cumulants"]
    for i,(x,y,z) in enumerate(zip(_summary(rows), k.cumulants(), finite),1):
        tests[f"c{i}"] = x/3600, y
        tests[f"finite{i}"] = 6*x, z
    cash, volume, response, tickets, risk = _terms(env, mode, plan)
    m = sum(cash)
    def mean(fn):
        return sum(r.weight*fn(r) for r in rows)
    for i,channel in enumerate(model.channels):
        tests[channel] = cash[i], mean(lambda r: r.cash[i])
    tests["reset"] = 0, k.relaxation()
    tests["score"] = m-env.news_move**2*risk/64, mean(
        lambda r: sum(r.cash)-Fraction((r.fills[0]-r.fills[1])**2*env.news_move**2, 64))
    option = model.timing(env, mode, plan)
    mass = option["calendar_inventory"]
    tests["residence"] = sum(p*q*q for q,p in mass.items()), mean(
        lambda r: Fraction((12 if not r.pair[0][0] else 6)*r.fills[0]**2+
                           (48 if mode == "taker" else 54)*(r.fills[0]-r.fills[1])**2, 3600))
    v, a = env.news_move, env.informed_move
    w = a*a+v*v
    tests["slope"] = 0, mean(lambda r: r.move*sum(r.cash))/(2*w)
    tests["curvature"] = -a*v*v*response/(w*w+2*a*a*v*v), fw.joint_convexity(k,3600,"stationary")["gamma"]
    tests["fit"] = option["convexity_at"](3600)["gamma"], tests["curvature"][0]
    small = policy(env.customer_demand, env, mode, clip=1)
    tests["clip"] = sum(_terms(env, mode, small)[0]), _summary(fw.PairRound(clip=1).visits(env,mode,small))[0]

    def gain(**changes):
        other = replace(env, **changes)
        return _summary(model.visits(other, mode, _FixedPair(plan)))[0]

    tests["fee"] = m-volume/8, gain(maker_fee=.25,taker_fee=.25)
    tests["adverse"] = m-response, gain(informed_move=a+1)
    tests["volatility"] = m, gain(news_move=v-1)
    bill = tickets*num(env.new_cost)
    law = env.customer_demand
    for j,x in enumerate((0, Fraction(1,2), 1, law.activity*bill/(m+bill))):
        tests[f"activity{j}"] = (m+bill)*x/law.activity-bill, gain(customer_demand=replace(law,activity=x))
    return tests


def claims():
    def checked(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0], reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n,mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    levels = [dict(level=i) for i in (5,6,7)]
    return {**{key: checked(key, _verify, cases) for key in _verify(**cases[0])},
            **{key: checked(key, _comparison, levels) for key in _comparison(5)}}


def verification_cases():
    extra = additional_markets()
    env = extra["Competing exposures"]
    law = env.customer_demand
    plan = policy(law, env, "mixed")
    n, d = plan.first.numerator, plan.first.denominator
    if not n < d or plan.draw(lambda _: n-1) != 0 or plan.draw(lambda _: n) != 1:
        raise ArithmeticError("private ticket boundary moved")
    for bad in (-1, True, d, 0.5):
        try:
            plan.draw(lambda _: bad)
        except ValueError:
            continue
        raise ArithmeticError("malformed private integer selected a ticket")
    view = fw.PairWindow(0, 12, 1, 8192, law.touch(8192, 1), 0, 0, secured=True)
    one = policy(law, env, "maker", clip=1)
    if (policy(view, env, "maker", clip=True) or policy(view, env, "maker", prepared=one, clip=True)
            or policy(view, env, "mixed", prepared=_FixedPair(plan))):
        raise ArithmeticError("unapproved opening commitment")
    evaluations = {m:{} for m in fw.MODE_NAMES}
    timing = {m:[] for m in fw.MODE_NAMES}
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, orders):
                bad = (view._replace(time=view.time+1), view._replace(pending=(1,)),
                       view._replace(secured=False), view._replace(position=3),
                       view._replace(ticket=2), view._replace(mark=0))
                if any(policy(v,env,mode) for v in bad):
                    raise ArithmeticError("invalid release")
                timing[mode].extend((v,env) for v in (view, *bad))
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    roi = "At N hours use [uᵏ]D(u)ᴺ at k/(8C), strict loss, first CDF crossings, split ES atom."
    scale = ("Mean +Θ(Nm/C), SD +Θ(√(NV)/C), positive skew Θ(N⁻½), signed excess Θ(N⁻¹) as T₄, "
             "outer quantile gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
    result = {}
    for mode in fw.MODE_NAMES:
        sources = ("Spread −Θ(volume/L), basis +Θ(volume/L)" if mode == "taker" else
                   "Spread +Θ(volume/L), basis − on Competing and + elsewhere, Θ(volume/L)")
        result[mode] = {
            "Edge rate": ("m/L, idle zero.", "Positive Θ((x−x*)/L) near activity break.", "exact"),
            "Sources of edge": ("(P−B−I,−fZ,B,−aH,0,0,0,−cJ)/L.",
                                sources+", fee −Θ(fZ/L), adverse −Θ(aH/L), messages −Θ(cJ/L), others zero locally.", "exact"),
            "Variance rate": ("V/L, idle zero.", "Positive Θ(x/L) as x decreases at fixed orders.", "exact"),
            "Sharpe rate": ("m/√(LV), undefined idle.", "Positive Θ((x−x*)/√(LV)) near break.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Positive Θ(L) locally, undefined idle.", "exact"),
            "Kurtosis time": ("L g₄/V².", "Positive on Rare, negative elsewhere, Θ(L) locally, undefined idle.", "exact"),
            "Terminal loss exponent": ("−min log D(u)/L for 0<u≤1.",
                                       "Positive Θ(m²/(LV)) near break, infinite idle.", "numeric"),
            "Drawdown exponent": ("D(exp(−R*/8))=1 at R*>0.",
                                  "Positive Θ(m/V) near break, infinite idle.", "numeric"),
            "Tail class": ("Both sides bounded at fixed horizon.", "Extrema ±Θ(N) locally, idle zero.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−av²H/((a²+v²)²+2a²v²).",
                                            "β zero, Γ negative Θ(x) for frozen menu, zero idle.", "exact"),
            "Relaxation-horizon convexity": ("Redraw or singleton law.", "No positive decay horizon.", "exact"),
            "Inventory": ("Calendar mass from order durations. Boundary flat, redraw in one step.",
                          "RMS +Θ(√x), bound Θ(1) for positive x and fixed plan, idle zero.", "exact"),
            "Capital": ("C=4096 in service, two-lot margin otherwise.",
                        "Positive Θ(par) at fixed reserve fraction.", "exact"),
            "One-day ROI": (roi,scale,"numeric"),
            "Thirty-day ROI": (roi,scale,"numeric"),
            "Capacity": ("Left E=2(m−m₁)/m after solving both clip menus. Physical score m−v²Q/64.",
                         "Positive Θ(1) locally, boundary two, undefined idle.", "exact"),
            "Volatility sensitivity": ("∂m/∂v=0 at fixed plan.", "Zero, undefined E idle.", "exact"),
            "Toxicity sensitivity": ("E=−aH/m, break a+m/H.", "Negative Θ(aH/m), undefined idle.", "exact"),
            "Flow sensitivity": ("E=(m+F)/m, break xF/(m+F).",
                                 "Positive Θ(x/(x−x*)) near break, undefined idle.", "exact"),
            "Fee sensitivity": ("E=−fZ/m, break f+m/Z.", "Negative Θ(fZ/m), undefined idle.", "exact"),
            "Interval sensitivity": ("m/(L ceil(Δ/L)) with callbacks.", "Stepwise zero E, rate +Θ(m/Δ) at large Δ.", "exact"),
            "Latency class": ("Supremum over enrollment spacings.", "Unbounded by skipping, min. None idle.", "exact"),
            "Time per event": ("Read prepared ticket and validate one book.",
                               "Θ(1) bounded inputs with private index ready.", "exact"),
            "Memory": ("One payoff pair per action, two active instructions.",
                       "Offline Θ(K), live Θ(1) for K feasible rows.", "exact"),
            "Offline cost": ("Two scores per row, K(K−1)/2 possible comparisons.",
                             "Θ(K²) bounded-precision operations.", "exact")}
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
