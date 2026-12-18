"""H11. A firm first quote priced for the rival's best response and residual demand."""

import argparse
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import lru_cache
import gc
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


num = fw._band_number
RISK = Fraction(1, 32)


def additional_markets():
    return {name: fw.competition_preset(name, gap=d, activity=7/8, large=p, reach=225/256,
                                       survival=s, adverse=a, news=v, narrow=.5, premium=w, passive=b)
            for name, d, p, s, a, v, w, b in (
                ("Residual sale", 4, 3/4, 3/4, 4, 2, 0, 5/8),
                ("Expensive news", 7, 57/64, 13/16, 1, 8, 0, 1/2),
                ("Costly competition", 4, 7/8, 3/4, 1, 2, 2, 1/2))}


def truth(env):
    return env.kappa, env.news_move, env.informed_move


def _forecast(env, estimates):
    slope, v, a = fw.execution_estimates(estimates)
    if min(slope, v, a) <= 0:
        raise ValueError("positive slope, innovation and selection estimates required")
    return fw.forecast_reach(env.customer_demand.reach, env.kappa, slope), v, a


def _value(env, mode, belief, first, second):
    """Conditional mark and operating score before the independent closing innovation."""
    law = env.customer_demand
    r, v, a = belief
    i, z = first
    l, n = second
    y, y2, signed, hit = law.fills(first, n if 0 < l < i else 0, r)
    cash = ((law.gap+i-2*num(env.maker_fee)-int(mode == "taker"))*y
            +a*signed-num(env.new_cost)*(bool(z)+hit))
    return cash-RISK*v*v*y2


@dataclass(frozen=True)
class Dispatch:
    env: object
    mode: str
    estimates: tuple
    clip: int
    choices: tuple = field(init=False)
    receipts: frozenset = field(init=False)

    def __post_init__(self):
        if not isinstance(self.mode, str) or self.mode not in fw.MODE_NAMES:
            raise ValueError("unknown execution role")
        fw.CompetitionRound(clip=self.clip).states(self.env)
        estimates = fw.execution_estimates(self.estimates)
        choices = _choose(self.env, self.mode, estimates, self.clip)
        object.__setattr__(self, "estimates", estimates)
        object.__setattr__(self, "choices", choices)
        object.__setattr__(self, "receipts", _receipts(self.env, choices))

    def __call__(self, state, env, mode):
        return policy(state, env, mode, prepared=self)


def _receipts(env, choices):
    """Bind the closing receipts to the opening journal, allowing every legal rival order."""
    law = env.customer_demand
    return frozenset(
        (cap, i, n, y, (1-2*big)*env.informed_move+j*env.news_move)
        for cap, (i, n) in enumerate(choices, 1)
        for reply in law.actions("maker", cap)
        for big, y, _, mass in law.allocations((i, n), reply) if mass
        for j in (-1, 1))


def _choose(env, mode, estimates, clip):
    law = env.customer_demand
    belief = _forecast(env, estimates)
    f, c = num(env.maker_fee), num(env.new_cost)
    choices = []
    for cap in (1, 2):
        def score(first):
            second = law.rival(cap, first, *belief, f, c)
            return _value(env, mode, belief, first, second)
        choices.append(max(law.actions(mode, clip), key=score))
    return tuple(choices)


_solve = lru_cache(maxsize=256)(Dispatch)


def _valid(view, e, clip, choices, receipts):
    if (type(view) is not fw.CompetitionWindow or type(view.touch) is not fw.Touch
            or view.secured is not True or type(view.pending) is not tuple or view.pending
            or type(view.opening) is not tuple
            or any(type(x) is not int or x.bit_length() > 53 for x in
                   (*view[:4], view.touch.bid, view.touch.ask, view.touch.bid_lots,
                    view.touch.ask_lots, view.position, view.capacity))
            or not 0 <= view.source < 2**53-3600 or view.time != view.source+12):
        return False
    if view.source % 3600 == 0:
        cap = view.capacity
        ok = (not view.opening and view.side in (-1, 1) and view.mark == e.capital_mark
              and view.position == 0 and cap in (1, 2))
    else:
        if len(view.opening) != 4 or any(type(x) is not int or x.bit_length() > 3 for x in view.opening):
            return False
        d, cap, i, n = view.opening
        ok = (view.source % 3600 == 60 and not view.side and not view.capacity
              and d in (-1, 1) and cap in (1, 2) and (i, n) == choices[cap-1]
              and abs(view.position) <= clip
              and (cap, i, n, d*view.position, d*(view.mark-e.capital_mark)) in receipts)
    law = e.customer_demand
    return (ok and law.narrow != (0 if cap == 1 else 1)
            and view.touch == law.touch(view.mark, view.side))


def policy(state, env, mode, *, estimates=None, clip=None, prepared=None):
    law = env.customer_demand
    if (not isinstance(law, fw.CompetitionSession) or not isinstance(mode, str)
            or mode not in fw.MODE_NAMES):
        return ()
    if clip is not None and (type(clip) is not int or clip not in (1, 2)):
        return ()
    try:
        inputs = None if estimates is None else fw.execution_estimates(estimates)
        if prepared is None:
            if inputs is None:
                inputs = fw.execution_estimates(truth(env))
            prepared = _solve(env, mode, inputs, 2 if clip is None else clip)
        elif (type(prepared) is not Dispatch or prepared.env != env or prepared.mode != mode
              or clip is not None and clip != prepared.clip
              or inputs is not None and inputs != prepared.estimates):
            return ()
    except ValueError:
        return ()
    if state is law:
        return prepared
    return _orders(state, env, mode, prepared.clip, prepared.choices, prepared.receipts)


def _orders(state, env, mode, clip, choices, receipts):
    if not _valid(state, env, clip, choices, receipts):
        return ()
    if state.side:
        law = env.customer_demand
        i, z = choices[state.capacity-1]
        if not z:
            return ()
        d, distance, expiry = state.side, law.gap+i, state.source+55
    else:
        q = state.position
        d, z = (-1 if q > 0 else 1), abs(q)
        distance, expiry = -int(mode == "taker"), state.source+42
        if not z:
            return ()
    price = state.mark-d*distance
    return (fw.QuoteIntent(d, price+d*env.maker_fee, z, good_through=expiry,
                           reduce_only=not state.side),)


def robust_policy(env, mode, kappa, volatility, markout):
    plan = policy(env.customer_demand, env, mode, estimates=(kappa, volatility, markout))
    gc.collect()
    return plan


def robust_profile_options(env, mode, estimates, algorithm):
    return fw.CompetitionRound().timing(env, mode, algorithm)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.CompetitionSession):
        return 0.
    steps, rest = divmod(horizon, 3600)
    if rest or steps < 1:
        raise ValueError("use whole hours")
    d = algorithm(env.customer_demand, env, mode)
    rows = fw.CompetitionRound().visits(env, mode, d)
    if theta is None:
        return steps*float(sum(r.weight*sum(r.cash) for r in rows))
    return steps*math.log(math.fsum(float(r.weight)*math.exp(theta*float(sum(r.cash))) for r in rows))


def experiment(env, mode, algorithm=policy, trace=None):
    active = isinstance(env.customer_demand, fw.CompetitionSession)
    if active:
        model = fw.CompetitionRound()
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
    trial = dict(initial=0, starting_state="flat at par before the capacity report" if active else "flat, idle",
                 horizon_seconds=6*env.decision, cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(j/960 for j in (-4,-3,-2,-1,1,2,3,4)),
                 paths=131072 if active else 64, seed=6112401)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _summary(rows):
    mean = sum(r.weight*sum(r.cash) for r in rows)
    second, third, fourth = (sum(r.weight*(sum(r.cash)-mean)**n for r in rows) for n in (2,3,4))
    return mean, second, third, fourth-3*second**2


def _rows(plan):
    return fw.CompetitionRound(clip=plan.clip).visits(plan.env, plan.mode, plan)


def _smaller(plan):
    env = plan.env
    return policy(env.customer_demand, env, plan.mode, estimates=plan.estimates, clip=1)


def _terms(plan):
    """Conditional means at the actual rival's orders, including the cost of a miss."""
    env, mode = plan.env, plan.mode
    law = env.customer_demand
    f, c = map(num, (env.maker_fee, env.new_cost))
    qty = risk = signed = sent = close = spread = 0
    for k, p in ((1, law.narrow), (2, 1-law.narrow)):
        i, n = first = plan.choices[k-1]
        l, z = law.rival(k, first, law.reach, env.news_move, env.informed_move, f, c)
        y, y2, b, hit = law.fills(first, z if 0 < l < i else 0, law.reach)
        qty += p*y
        risk += p*y2
        signed += p*b
        sent += p*bool(n)
        close += p*hit
        spread += p*y*(i-3-int(mode == "taker"))
    cash = (spread, -2*f*qty, (law.gap+3)*qty, env.informed_move*signed, 0, 0, 0, -c*(sent+close))
    return cash, qty, risk, -signed, c*sent


@lru_cache(maxsize=128)
def _physical(env, mode, choices):
    """Keep our placements. Recompute the competing dealer's true decision at every grid point."""
    law = env.customer_demand
    f0, c = num(env.maker_fee), num(env.new_cost)
    a0, v0 = env.informed_move, env.news_move
    caps = ((1, law.narrow), (2, 1-law.narrow))

    def paid(venue, f, a, v):
        mean = 0
        for k, mass in caps:
            i, n = first = choices[k-1]
            l, z = venue.rival(k, first, law.reach, v, a, f, c)
            y, _, signed, hit = venue.fills(first, z if 0 < l < i else 0, law.reach)
            mean += mass*((law.gap+i-int(mode == "taker")-2*f)*y+a*signed-c*(hit+bool(n)))
        return mean

    # For a passive rival all nonzero tickets have the same intercept -c.
    # The largest gross slope determines both the sole entry cut and the ticket.
    active = replace(law, activity=1)
    cuts = {Fraction(0), Fraction(1)}
    for k, _ in caps:
        i, n = first = choices[k-1]
        l, z = second = active.rival(k, first, law.reach, v0, a0, f0, c)
        if z:
            y, y2, signed, hit = active.fills(second, n if i and i <= l else 0, law.reach)
            gross = (law.gap+l-2*f0-law.premium)*y+a0*signed-c*hit-RISK*v0*v0*y2
            cuts.add(c/gross)
    levels = sorted(cuts)
    debit = c*sum(p for k,p in caps if choices[k-1][1])
    regions = []
    for left, right in zip(levels, levels[1:]):
        # At a cut the competing dealer chooses silence, so the cell is (left,right].
        end = paid(replace(law, activity=right), f0, a0, v0)
        if end > 0:
            start = max(left, right*debit/(end+debit))
            if regions and regions[-1][1] == start:
                start = regions.pop()[0]
            regions.append((start, right))
    return (tuple(i for i in range(1, 65) if paid(law, f0, a0, i) > 0),
            tuple(i for i in range(1, 65) if paid(law, f0, i, v0) > 0),
            tuple(i for i in range(129) if paid(law, Fraction(i, 8), a0, v0) > 0),
            tuple(regions))


def _intervals(points):
    """Compress consecutive profitable grid indices without hiding re-entry."""
    runs = []
    for i in points:
        if not runs or runs[-1][1]+1 != i:
            runs.append([i, i])
        else:
            runs[-1][1] = i
    return ", ".join(str(i) if i == j else f"{i}–{j}" for i, j in runs) or "none"


def supplement(env, mode, algorithm, profile):
    cells = {"Time per event": "1 eligibility check, 0 orders",
             "Memory": "0 stored tickets or receipts",
             "Offline cost": "0 reply scores, 0 receipt cases"}
    law = env.customer_demand
    if not isinstance(law, fw.CompetitionSession):
        cells.update({k: "Zero edge, undefined E, no positive region" for k in fw.PROFILE_METRICS[15:21]})
        cells["Latency class"] = "none"
        return cells
    plan = algorithm(law, env, mode)
    cells.update({"Time per event": "≤2 lookups and ≤1 order after clock, touch and account checks",
                  "Memory": f"2 tickets, {len(plan.receipts)} possible receipts, ≤1 outstanding order",
                  "Offline cost": f"{14*len(law.actions(mode, plan.clip))} reply scores, ≤560 receipt cases"})
    one = sum(_terms(_smaller(plan))[0])
    cash, qty, risk, adverse, bill = _terms(plan)
    m = sum(cash)
    if not math.isclose(float(m/3600), profile["edge"], rel_tol=1.e-12):
        raise ArithmeticError("inconsistent competition cash")
    fmt = lambda v: fw.number(float(v))
    if not bill and not qty and not one and not m:
        cells.update({k: "No ticket, undefined E, no positive interval" for k in fw.PROFILE_METRICS[15:21]})
        cells["Capacity"] = "Both clips earn zero, no order, undefined E"
        cells["Latency class"] = "none"
        return cells
    if min(m, qty, adverse, bill) <= 0:
        raise ArithmeticError("outside the active forecast panel")
    f, a = num(env.maker_fee), env.informed_move
    best = "1" if one > m else "2" if one < m else "both"
    news, toxicity, fees, regions = _physical(env, mode, plan.choices)
    flow = ", ".join(f"({fmt(l)}, {fmt(r)}]" for l,r in regions)
    cells.update({
        "Capacity": (f"1, 2 lots earn {fmt(one)}, {fmt(m)} per hour, best {best}, "
                     f"left E={fmt(2*(m-one)/m)}. Score {fmt(m-RISK*env.news_move**2*risk)}"),
        "Volatility sensitivity": f"Local E=0, positive ticks {_intervals(news)}",
        "Toxicity sensitivity": f"E={fmt(-a*adverse/m)}, positive ticks {_intervals(toxicity)}",
        "Flow sensitivity": f"E={fmt((m+bill)/m)}, positive x in {flow}",
        "Fee sensitivity": (f"E={fmt(-2*f*qty/m)}, slope {fmt(-2*qty/3600)}/s per tick, "
                            f"positive eighths {_intervals(fees)}"),
        "Interval sensitivity": f"Left E=0 at 3600 s, right limit {fmt(m/7200)}/s, no break",
        "Latency class": "min, unbounded admission spacing with reserved restoration"})
    return cells


def _deviations(plan):
    """Check backward induction independently by summing size-specific marginal lot gains."""
    env, mode = plan.env, plan.mode
    r, v, a = _forecast(env, plan.estimates)
    law = env.customer_demand
    f, c = map(num, (env.maker_fee, env.new_cost))

    def score(action, ahead, rival=False):
        i, n = action
        if not n:
            return 0
        contact = law.activity*(law.survival if i == 0 else law.passive*r**(i-1))
        answer = -c
        for lot in range(1, n+1):
            # Lot t adds the difference t² − (t−1)² to conditional squared exposure.
            cost = 2*f + RISK*v*v*(2*lot-1) + (c if lot == 1 else 0)
            cost += law.premium if rival else int(mode == "taker")
            for size, p, news in ((1, 1-law.large, a), (3, law.large, -a)):
                if not i or size >= ahead+lot:
                    answer += p*contact*(law.gap+i+news-cost)
        return answer

    total = 0
    for cap, mass in ((1, law.narrow), (2, 1-law.narrow)):
        values = {}
        for first in law.actions(mode, plan.clip):
            i, n = first
            responses = {b: score(b, n if i and i <= b[0] else 0, True)
                         for b in law.actions("maker", cap)}
            l, z = second = max(responses, key=responses.get)
            if second != law.rival(cap, first, r, v, a, f, c):
                raise ArithmeticError("incorrect rival deviation")
            values[first] = score(first, z if l and l < i else 0)
            if values[first] != _value(env, mode, (r, v, a), first, second):
                raise ArithmeticError("incorrect first ticket value")
        if max(values, key=values.get) != plan.choices[cap-1]:
            raise ArithmeticError("profitable first deviation or wrong tie")
        total += mass*max(values.values())
    return total


def _kernel(plan):
    model = fw.CompetitionRound(clip=plan.clip)
    full = fw.compile_policy(model, model.states(plan.env), plan.env, plan.mode, plan)
    return full, full.long_run_class()[1]


def certificate(fw, module, cases, env, mode, estimates, algorithm):
    plan = algorithm(env.customer_demand, env, mode)
    for choice in (_smaller(plan), plan):
        label = str(choice.clip)
        believed = _deviations(choice)
        yield "verified deviations "+label, max(0, -believed), 0
        rows = _rows(choice)
        yield "joint mass "+label, abs(sum(r.weight for r in rows)-1), 0
        cash, _, risk, _, _ = _terms(choice)
        paid = [sum(r.weight*r.cash[j] for r in rows) for j in range(len(cash))]
        yield "channels "+label, max(abs(x-y) for x, y in zip(paid, cash)), 0
        yield "exposure "+label, abs(risk-sum(r.weight*r.filled**2 for r in rows)), 0
        for row in rows:
            opening = env.capital_mark-row.side*(env.customer_demand.gap+row.first[0])
            close = env.capital_mark+row.move-row.side*(mode == "taker")
            g = (row.filled*(row.side*(close-opening)-2*num(env.maker_fee))
                 -num(env.new_cost)*(bool(row.first[1])+bool(row.filled)))
            if g != sum(row.cash) or row.filled+row.rival_filled > 4:
                raise ArithmeticError("unfunded exit or incorrect settlement")
    _, k = _kernel(plan)
    target = _summary(rows)
    rates = k.cumulants()
    yield "cash cumulants", max(abs(float(x/3600)-y) for x, y in zip(target, rates)), 0
    if target[1]:
        ref = fw.check_cauchy_derivatives(k, (.003, .005))
        yield "relative two radii", float(np.max(np.abs(ref-rates)/np.abs(rates))), 1.e-6
    yield "hourly redraw", abs(k.relaxation()), 0


@lru_cache(maxsize=9)
def _verify(name, mode):
    env = additional_markets()[name]
    law = env.customer_demand
    plan = policy(law, env, mode)
    full, k = _kernel(plan)
    rows = _rows(plan)
    cash, y, y2, t, bill = _terms(plan)
    a, v = env.informed_move, env.news_move
    g = sum(cash)
    tests = {}
    finite = fw.finite_moments(full, 21600)["cumulants"]
    for j, (c, r, f) in enumerate(zip(_summary(rows), k.cumulants(), finite), 1):
        tests[f"rate{j}"] = c/3600, r
        tests[f"finite{j}"] = c*6, f
    for j, key in enumerate(fw.CompetitionRound.channels):
        tests[key] = cash[j], sum(row.weight*row.cash[j] for row in rows)
    tests["value"] = g-RISK*v*v*y2, _deviations(plan)
    small = _smaller(plan)
    tests["clip"] = sum(_terms(small)[0]), _summary(_rows(small))[0]
    tests["reaction"] = _deviations(small), sum(row.weight*(sum(row.cash)-RISK*v*v*row.filled**2)
                                                for row in _rows(small))
    tests["selection"] = t, sum(r.weight*r.filled*(2*r.big-1) for r in rows)
    cal = fw.CompetitionRound().timing(env, mode, plan)["calendar_inventory"]
    seconds = sum(r.weight*r.filled**2*(60 if mode == "taker" else 36 if r.first[0] else 66)
                  for r in rows)
    tests["residence"] = seconds/3600, sum(p*q*q for q,p in cal.items())
    tests["redraw"] = 0, k.relaxation()
    fit = fw.joint_convexity(k, 3600, "stationary")
    # Cancellation at a zero slope must hold exactly. Check the odd normal
    # equations in rational arithmetic before using the numerical even fit.
    odd = [sum(r.weight*r.move**j for r in rows) for j in (1, 3)]
    if any(odd):
        raise ArithmeticError("asymmetric mark law")
    tests["slope"] = 0, sum(r.weight*r.move*sum(r.cash) for r in rows)/(2*(a*a+v*v))
    h = a*a+v*v
    tests["curvature"] = -2*a*v*v*t/(2*h*h+4*a*a*v*v), fit["gamma"]

    # Reprice every paid path at fixed orders. Only allocations from the original game enter.
    def repriced(ds=0, da=0, df=0):
        total = 0
        for row in rows:
            new_mark = row.move+row.side*(1-2*row.big)*da
            new_mark += row.side*(ds if row.side*row.move > (1-2*row.big)*a else -ds)
            # The independent innovation has sign relative to the nominated side.
            quote = -row.side*(law.gap+row.first[0])
            exit_price = new_mark-row.side*(mode == "taker")
            leg = row.side*(exit_price-quote)-2*(num(env.maker_fee)+df)
            total += row.weight*(row.filled*leg-num(env.new_cost)*(bool(row.first[1])+bool(row.filled)))
        return total
    tests["adverse"] = g-t, repriced(da=1)
    tests["fee"] = g-y/4, repriced(df=Fraction(1, 8))
    tests["volatility"] = g, repriced(ds=1)
    for j, x in enumerate((0, Fraction(1, 2), 1, law.activity*bill/(g+bill))):
        changed = replace(law, activity=x)
        total = 0
        for cap, w in ((1, law.narrow), (2, 1-law.narrow)):
            first = plan.choices[cap-1]
            second = law.rival(cap, first, law.reach, v, a, num(env.maker_fee), num(env.new_cost))
            for b, n, other, p in changed.allocations(first, second):
                paid = n*(law.gap+first[0]+a*(1-2*b)-2*num(env.maker_fee)-int(mode == "taker"))
                total += w*p*(paid-num(env.new_cost)*(bool(first[1])+bool(n)))
        tests[f"activity{j}"] = (g+bill)*x/law.activity-bill, total
    return tests


@lru_cache(maxsize=6)
def _preference(eighths, quarters):
    """Every contingent pair, permitting either precommitted close after any opening."""
    env = additional_markets()["Residual sale"]
    law = replace(env.customer_demand, premium=Fraction(eighths, 8), survival=Fraction(quarters, 4))
    env = replace(env, customer_demand=law)
    plan = policy(law, env, "maker")
    actions = {}
    for first in law.actions("mixed", 2):
        # The competing fixed tickets are comparison rules, never live plans.
        choices = (first, first)
        fixed = fw.bind_policy(_orders, clip=2, choices=choices, receipts=_receipts(env, choices))
        rows = fw.CompetitionRound(clip=2).visits(env, "mixed", fixed)
        for debit in range(1+bool(first[1])):
            actions[first, debit] = tuple(
                tuple(2*sum(r.weight*(sum(r.cash)-debit*r.filled)**j
                            for r in rows if r.capacity == k) for j in (1, 2))
                for k in (2, 1))
    target = tuple(actions[choice, 0][j] for j, choice in enumerate(reversed(plan.choices)))
    if plan.choices != ((4, 2), (2, 1)) or len(actions) != 21 or law.narrow != Fraction(1, 2):
        raise ArithmeticError("unexpected competition menu or first quote")

    def polynomial(left, right):
        m, n = left[0][0], left[1][0]
        z, w = right[0][1], right[1][1]
        return (m*m*z, m*m*w+2*m*n*z, n*n*z+2*m*n*w, n*n*w)

    strict = positive = 0
    for k2 in actions.values():
        for k1 in actions.values():
            alternative = (k2[0], k1[1])
            f = polynomial(target, alternative)
            b = polynomial(alternative, target)
            if any(x < y for x,y in zip(f,b)):
                raise ArithmeticError("a Sharpe comparison has an adverse coefficient")
            strict += f != b
            positive += sum(x > y for x,y in zip(f,b))
    return {"strict": (21**2-2, strict), "positive": (1676, positive)}


def claims():
    def test(key, fn, points):
        return dict(points=points, formula=lambda p: fn(**p)[key][0], reference=lambda p: fn(**p)[key][1])
    cases = [dict(name=n, mode=m) for n in additional_markets() for m in fw.MODE_NAMES]
    mixtures = [dict(eighths=w, quarters=i) for w in range(3) for i in (2, 3)]
    return {key: test(key, fn, points) for fn, points in ((_verify, cases), (_preference, mixtures))
            for key in fn(**points[0])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    timing = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            def record(view, action):
                timing[mode].append((view, env))
                if view.side and view.capacity == 1:
                    plan = policy(env.customer_demand, env, mode)
                    for wrong in (True, 2., 0, 3):
                        if policy(view, env, mode, clip=wrong) or policy(view, env, mode, prepared=plan, clip=wrong):
                            raise ArithmeticError("invalid cached clip")
                    for changes in (dict(choices=((1, 1),)*2), dict(receipts=frozenset())):
                        try:
                            replace(plan, **changes)
                        except ValueError:
                            continue
                        raise ArithmeticError("opening and receipt permissions must be derived together")
                if not view.side and view.position:
                    d, cap, i, n = view.opening
                    for wrong in ((), (d, True, i, n), (-d, cap, i, n), (d, cap, i, 0)):
                        if policy(view._replace(opening=wrong), env, mode):
                            raise ArithmeticError("closing without a matching opening")
                    if i and abs(view.position) == 2:
                        # A small late order cannot supply two. Use the largest favorable move.
                        mark = int(env.capital_mark)+d*(env.informed_move+env.news_move)
                        wrong = view._replace(mark=mark, touch=env.customer_demand.touch(mark, 0))
                        if policy(wrong, env, mode):
                            raise ArithmeticError("two passive fills against one customer lot")
                        timing[mode].append((wrong, env))
                for bad in (view._replace(secured=False), view._replace(pending=(1,)),
                            view._replace(time=view.time+1), view._replace(position=3),
                            view._replace(capacity=3), view._replace(touch=None)):
                    if policy(bad, env, mode):
                        raise ArithmeticError("unauthorized competition release")
                    timing[mode].append((bad, env))
            obj = evaluations[mode][name] = experiment(env, mode, trace=record)
            if name not in extra:
                timing[mode].append((obj["model"].observe(0, env), env))
    env = extra["Expensive news"]
    law = env.customer_demand
    window = fw.CompetitionWindow(0,12,1,8192,law.touch(8192,1),0,2,secured=True)
    short = np.float32(10.010185)
    for v, i in ((short, 3), (float(short), 0), (short, 3)):
        orders = policy(window, env, "mixed", estimates=(env.kappa,v,1))
        if fw.CompetitionRound()._order(window,orders,env,"mixed") != (i,1):
            raise ArithmeticError("the reported forecast changed the rival response")
    plan = policy(law, env, "maker", estimates=(env.kappa/2,8,1))
    for mark in (8183,8199):
        close = fw.CompetitionWindow(60,72,0,mark,law.touch(mark,0),1,0,
                                     secured=True,opening=(1,2,2,2))
        ticket, = plan(close,env,"maker")
        if ticket.size != 1 or ticket.side != -1 or not ticket.reduce_only:
            raise ArithmeticError("lost a real partial fill after a different rival response")
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims(), prepare=gc.collect)


def definitions():
    distribution = ("Mass at k/(8C) is coefficient k of F(z)ᴺ. Use first CDF crossings, k<0 for loss, "
                    "split the boundary atom of ES.")
    horizon = ("Mean +Θ(NM/C), SD +Θ(√(NV)/C), skew +Θ(N⁻½), excess as T₄ Θ(N⁻¹), "
               "outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(NLι).")
    definitions_by_mode = {}
    for mode in fw.MODE_NAMES:
        kurt = {"maker": "Positive", "taker": "Positive only on Residual sale, negative elsewhere",
                "mixed": "Negative only on Costly competition, positive elsewhere"}[mode]
        definitions_by_mode[mode] = {
            "Edge rate": ("M/L, M=xH−B₀.", "Positive Θ((x−x*)/L) above the fixed-order break. Zero idle.", "exact"),
            "Sources of edge": ("E[(Y(i−3−t),−2fY,(g+3)Y,aY(1−2B),vjY,0,0,−cJ)]/L.",
                                "Spread signed Θ(x/L), basis +Θ(x/L), selection −Θ(ax/L), "
                                "fees −Θ(fx/L), messages −Θ(c(1+x)/L), rest zero.", "exact"),
            "Variance rate": ("V/L.", "Positive Θ(x/L) at small x with baseline tickets. Zero idle.", "exact"),
            "Sharpe rate": ("M/√(LV).", "Positive Θ((x−x*)/√L) near break, undefined idle.", "exact"),
            "Signed skew time": ("L sign(g₃)g₃²/V³.", "Positive Θ(L) locally, undefined idle.", "exact"),
            "Kurtosis time": ("L g₄/V².", kurt+", Θ(L) locally, undefined idle.", "exact"),
            "Terminal loss exponent": ("−min log F(z)/L on 0<z≤1.",
                                       "Positive Θ(M²/(LV)) near break, infinite idle.", "numeric"),
            "Drawdown exponent": ("F(exp(−R*/8))=1 for R*>0.",
                                  "Positive Θ(M/V) near break, infinite idle.", "numeric"),
            "Tail class": ("Finite grid with a bounded number of executions.",
                           "Endpoints ±Θ(N) at fixed active inputs. Idle zero.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2av²T/(2(a²+v²)²+4a²v²).",
                                            "Slope zero, curvature negative Θ(x) for fixed tickets. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Every endpoint is redrawn or the idle state is unique.",
                                              "No positive decay horizon.", "exact"),
            "Inventory": ("At q≠0, E[1{dY=q} times held seconds]/L. Remainder at zero.",
                          "RMS +Θ(√x), bound +Θ(1) at positive activity, zero idle.", "exact"),
            "Capital": ("C=4096 per service wallet, ordinary P1 margin at two lots on idle markets.",
                        "Positive Θ(par) with fixed allocation ratio.", "exact"),
            "One-day ROI": (distribution, horizon, "numeric"),
            "Thirty-day ROI": (distribution, horizon, "numeric"),
            "Capacity": ("Left E=2(M−M₁)/M after solving both games. Score M−v²E[Y²]/32.",
                         "Positive Θ(1) locally except zero on Expensive news taker. Undefined idle.", "exact"),
            "Volatility sensitivity": ("Local ∂M/∂v=0. Solve rival at v=1,…,64.", "Zero, undefined E idle.", "exact"),
            "Toxicity sensitivity": ("Local E=−aT/M. Solve rival at a=1,…,64.", "Negative Θ(aT/M), undefined idle.", "exact"),
            "Flow sensitivity": ("Local E=(M+B₀)/M. In each response cell x>x*=B₀/H.",
                                 "Positive Θ(x/(x−x*)) above break, undefined idle.", "exact"),
            "Fee sensitivity": ("Local E=−2fQ/M. Solve rival at 8f=0,…,128.", "Negative Θ(fQ/M), undefined idle.", "exact"),
            "Interval sensitivity": ("M/(L ceil(Δ/L)), reserved closing callback.",
                                     "Zero E between steps, rate +Θ(M/Δ) for large Δ.", "exact"),
            "Latency class": ("Supremum of profitable admission spacings.",
                              "Unbounded spacing on active profiles, min. None idle.", "exact"),
            "Time per event": ("Check nomination and at closure the joint receipt, at most one send.",
                               "Positive Θ(1) on bounded keys.", "exact"),
            "Memory": ("One ticket and ≤12 possible receipts per public capacity.",
                       "Positive Θ(K₀) for K₀ capacity reports.", "exact"),
            "Offline cost": ("Score every reply and enumerate receipts for each winning ticket.",
                             "Positive Θ(K₀ A₁ A₂) with bounded arithmetic.", "exact")}
    return definitions_by_mode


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
