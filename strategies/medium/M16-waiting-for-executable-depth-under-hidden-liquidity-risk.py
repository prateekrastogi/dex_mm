"""M16. Release or defer a nominated lot using ordered public depth observations."""

import argparse
import gc
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def additional_markets():
    return {name: fw.depth_preset(name, far=a, reach=r) for name, a, r in (
        ("Frequent reach", .5, .875), ("Scarce reach", .125, .375), ("Even reach", .5, .5))}


@lru_cache(maxsize=64)
def forecast(law, bits):
    """Probability of withdrawal at effect. Each observation precedes a transition."""
    q = Fraction(1, 2)
    for thin in bits:
        p = law.accuracy if thin else 1-law.accuracy
        bad, good = q*p, (1-q)*(1-p)
        if not bad+good:
            return None
        q = (bad*law.stay+good*(1-law.stay))/(bad+good)
    return q


@lru_cache(maxsize=96)
def _choice(mode, d, q, c, fee, r, loss):
    """Return role and two dispatch flags. The second requires unencumbered capacity."""
    take = mode == "taker" or mode == "mixed" and d == 9
    gain = d-2*int(take)-2*fee-2*c-loss
    later = gain-1 if take else r*(gain-1)-(1-r)*c
    wait = max(0, later)
    now = gain-2*q > wait if take else r*(1-q)*(gain+c-wait) > c
    return take, now, later > 0


class Appointment(NamedTuple):
    dispatch: float
    expiry: float
    reset: Fraction


@lru_cache(maxsize=16, typed=True)
def _calendar(env, origin, lag):
    """Preflight the actual visit once, using the same dates for instructions and receipts."""
    law = env.customer_demand
    if (not law.supports_visit(float(origin))
            or not law.supports_lag(env, lag, (2, 3, 4), origin=float(origin))):
        return ()
    h = fw._band_number(law.slot)
    return tuple(Appointment(fw._add_units(float(origin+(4*i+1)*h/4), lag),
                             float(origin+(4*i+3)*h/4), origin+(i+1)*h)
                 for i in (2, 3, 4))


def _touch_fields(touch):
    return touch.bid, touch.ask, touch.bid_lots, touch.ask_lots


def _history(records, origin, h, tick, side):
    if not isinstance(records, tuple) or len(records) != 3:
        return None
    bits = []
    date = origin
    for i, record in enumerate(records):
        if (not isinstance(record, fw.DepthRecord) or not fw._reported_number(record.source)
                or fw._band_number(record.source) != date or not fw._reported_number(record.mark)
                or not isinstance(record.touch, fw.Touch) or not all(map(fw._integer, _touch_fields(record.touch)))):
            return None
        bid, ask, nb, na = map(int, _touch_fields(record.touch))
        watched, other = (nb, na) if side == 1 else (na, nb)
        if i == 0:
            original = fw._band_number(record.mark)
            mid = bid+1
        if (original != fw._band_number(record.mark) or bid+1 != mid or ask != mid+1
                or watched not in (3, 6) or other != 6):
            return None
        bits.append(int(watched == 3))
        date += h
    mark = original/tick
    d = side*(mark-mid)
    return (int(mark), int(d), tuple(bits)) if d in (6, 9) else None


def _confirmed(state, env, phase, calendar, mid, take, now, later):
    """Prove a terminal first miss before retry, or a one-lot fill before reduction."""
    view, ticket, s = state.report, state.opening, int(state.side)
    num = fw._band_number
    if phase == 3 and not now:
        return ticket is None and not view.notices and not view.inventory
    if (not isinstance(ticket, fw.KnownOrder) or not isinstance(ticket.order, fw.Instruction)
            or not fw._integer(ticket.identifier) or ticket.identifier < 1
            or not fw._integer(ticket.remaining) or ticket.remaining != 1
            or ticket.status != "pending" or ticket.cancel_due is not None
            or not fw._reported_number(ticket.submitted)):
        return False
    early = ticket.submitted == calendar[0].dispatch
    if early:
        if not now:
            return False
    elif (phase != 4 or not later or (now and take)
          or ticket.submitted != calendar[1].dispatch):
        return False
    expiry = calendar[0 if early else 1].expiry
    level = mid+s*int(not early)
    bound = level+s*int(take)*(3 if early else 1)
    order = ticket.order
    if (not all(map(fw._integer, (order.lots, order.side, order.limit, order.priority_rate)))
            or order.lots != 1 or order.side != s or order.limit != bound or order.priority_rate
            or order.kind != ("ioc" if take else "post_only") or order.reduce_only is not False
            or order.expiry_clock != "time" or not fw._reported_number(order.good_through)
            or order.good_through != expiry):
        return False
    due, oid = env.effect_at(ticket.submitted), int(ticket.identifier)
    expected = [] if take else [fw.OrderNotice(due, oid, "live", s, None, 0, 1)]
    if phase == 3:
        if take or view.inventory:
            return False
        expected.append(fw.OrderNotice(expiry, oid, "expired", s, None, 0, 0))
    else:
        fill = fw.delivered_fill(view.last_fill, view.time, env)
        if (num(view.inventory) != s*num(env.grid.lot) or fill is None
                or fill.tick not in (bound, level+s*int(take))):
            return False
        fee = float(num(env.grid.lot)*num(env.maker_fee))
        notice = fw.OrderNotice(due if take else expiry, oid, "taker_fill" if take else "maker_fill",
                                s, fill.tick, 1, 0, fee)
        if not fw._same_receipt(view.last_fill, notice):
            return False
        expected = [] if early else expected+[notice]
    return len(view.notices) == len(expected) and all(map(fw._same_receipt, view.notices, expected))


def policy(state, env, mode, *, belief=None):
    """Hold the forecast fixed only when measuring physical sensitivities."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if belief is not None:
        if (not isinstance(belief, tuple) or len(belief) != 2 or not all(map(fw._band_input, belief))
                or not 0 <= belief[0] <= 1 or belief[1] < 0):
            raise ValueError("expected a reach probability and nonnegative mark loss")
        belief = tuple(map(fw._band_number, belief))
    law = env.customer_demand
    if not isinstance(law, fw.DepthSession):
        return ()
    if state is law:
        return partial(policy, belief=belief)
    if not isinstance(state, fw.DepthWindow) or not fw._integer(state.side) or state.side not in (-1, 1):
        return ()
    view, num, side = state.report, fw._band_number, int(state.side)
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not isinstance(view.notices, tuple)
            or not all(map(fw._reported_number, (image.perp_mark, image.source, view.time, view.inventory,
                                                 state.lag, image.account.margin_equity)))):
        return ()
    t, h, tick = num(image.source), num(law.slot), num(env.grid.tick)
    phase = int(t/h) % 6
    # No live order is legal before release, on a filled retry or on a flat close.
    if phase not in (2, 3, 4) or t % h or (phase == 4) != bool(view.inventory):
        return ()
    origin = t-phase*h
    calendar = _calendar(env, origin, state.lag)
    if not calendar:
        return ()
    appointment = calendar[phase-2]
    account = image.account
    if (account.message_slots != 4 or num(account.message_reset) != appointment.reset
            or account.tier_eligible is not False or account.reward_eligible is not False
            or account.fee_until is not None or image.external_fifo is not True
            or not fw.fixed_share_fee(account.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(account.taker_fee, env.taker_fee)
            or appointment.dispatch != view.time):
        return ()
    history = _history(state.history, origin, h, tick, side)
    if history is None or not all(map(fw._integer, _touch_fields(image.touch))):
        return ()
    mark, d, bits = history
    q = forecast(law, bits)
    if q is None:
        return ()
    # Only the conditional values repeat. Reconcile the current book and ledger on every call.
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    r, loss = belief if belief is not None else (
        law.reach, num(env.news_move)*num(env.informed_probability)/(2*tick))
    take, now, later = _choice(mode, d, q, c, num(env.maker_fee)/tick, r, loss)
    current, mid = num(image.perp_mark)/tick, int(image.touch.bid)+1
    start = mark-side*d
    thin = side if phase == 2 and bits[-1] else 0
    if image.best_two_levels() != tuple(((mid-s, 3 if s == thin else 6), (mid-2*s, 6)) for s in (1, -1)):
        return ()
    if phase < 4 and view.last_fill is not None:
        last = fw.delivered_fill(view.last_fill, view.time, env)
        if last is None or num(last.source) >= origin:
            return ()
    if phase == 2:
        if (not now or current != mark or mid != start or state.opening is not None
                or view.notices or view.inventory):
            return ()
    elif phase == 3:
        if not later or mid != start+side or current != mark:
            return ()
    elif current != mid or abs(current-mark) not in (0, num(env.news_move)/tick):
        return ()
    if phase != 2 and not _confirmed(state, env, phase, calendar, start, take, now, later):
        return ()
    if phase == 4:
        side = -side
    limit = mid+side*int(take)*(3 if phase == 2 else 1)
    return (fw.QuoteIntent(side, tick*limit+side*num(env.maker_fee), env.grid.lot,
                           reduce_only=phase == 4, good_through=appointment.expiry),)


def _kernel(env, mode, algorithm=policy):
    model = fw.DepthRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=128)
def _statistics(env, mode, belief=None):
    """Check the matcher with a conditional cash polynomial, integrating out the side."""
    law, num = env.customer_demand, fw._band_number
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    c, f = num(env.new_cost)/(tick*lot), num(env.maker_fee)/tick
    J, eta = num(env.news_move)/tick, num(env.informed_probability)
    r, loss = (law.reach, J*eta/2) if belief is None else belief
    masses = dict(law.paths())
    atoms = {}
    spread = fees = basis = mark = tickets = fills = held = Fraction(0)
    for d, prior in ((6, 1-law.far), (9, law.far)):
        take = mode == "taker" or mode == "mixed" and d == 9
        hit = 1 if take else r
        chance = 1 if take else law.reach
        gross = d-2*int(take)-2*f-2*c
        late = hit*(gross-1-loss)-(1-hit)*c
        for bits in sorted({key[0] for key in masses}):
            safe, bad = (masses.get((bits, i), 0) for i in range(2))
            w = safe+bad
            # Compare all four combinations of attempts, breaking ties by waiting.
            first = hit*(w if take else safe)
            offered = first*(gross-loss)-2*bad*int(take)
            value = {(a, b): (offered if a else 0)+(w-first*a)*(b*late-a*c)
                     for a in (0, 1) for b in (0, 1)}
            now = max(value, key=value.get)[0]
            retry = int(late > 0)
            normal, slip = now*safe*chance, now*bad*int(take)
            residual = w-normal-slip
            second = residual*chance*retry
            opened = normal+slip+second
            empty = residual-second
            fills += prior*opened
            held += prior*(2*(normal+slip)+second)/6
            spread -= prior*(2*opened*int(take)+2*slip)
            fees -= prior*2*opened*f
            basis += prior*(d*opened-second)
            mark -= prior*opened*J*eta/2
            tickets -= prior*c*(w*now+residual*retry+opened)
            if empty:
                y = -c*(now+retry)
                atoms[y] = atoms.get(y, 0)+prior*empty
            for volume, cost in ((normal, 0), (slip, 2), (second, 1+c*now)):
                if volume:
                    for z in (-1, 0, 1):
                        y = gross-cost+J*z
                        mass = prior*volume*((1-z*eta)/4 if z else Fraction(1, 2))
                        if mass:
                            atoms[y] = atoms.get(y, 0)+mass
    mean = sum(y*p for y, p in atoms.items())
    if sum(atoms.values()) != 1 or mean != spread+fees+basis+mark+tickets:
        raise ArithmeticError("terminal visit law and channel ledger disagree")
    v, k3, m4 = (sum((y-mean)**j*p for y, p in atoms.items()) for j in (2, 3, 4))
    return dict(cumulants=(mean, v, k3, m4-3*v*v), one=held, lots=fills, atoms=atoms,
                gamma=-2*lot*fills*eta/(J*tick) if J else None,
                spread=spread, fees=fees, fair_value_basis=basis, inventory_mark=mark, messages=tickets)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.DepthSession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.DepthSession):
        model = fw.DepthRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        held = float(stats["one"])
        calendar = {0.: 1-held, env.grid.lot: held/2, -env.grid.lot: held/2}
        options = dict(calendar_inventory=calendar, inventory_extrema=env.grid.lot,
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=131072,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat before the nomination and first depth report"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no dated depth and retry service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        unit, count = 1., 64
    cap = env.grid.lot
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
                 paths=count, seed=1609027)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    """Last non-losing tariff boundary for a single opening date and word."""
    law, num = env.customer_demand, fw._band_number
    tick = num(env.grid.tick)
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    loss = num(env.news_move)*num(env.informed_probability)/(2*tick)
    q = min(forecast(law, bits) for (bits, _), p in law.paths() if p)
    bounds = []
    for d, mass in ((6, 1-law.far), (9, law.far)):
        if not mass:
            continue
        take = mode == "taker" or mode == "mixed" and d == 9
        base = d-2*int(take)-2*c-loss
        for prob, cost in ((1 if take else law.reach*(1-q), 2*q*int(take)),
                           (1 if take else law.reach, 1)):
            if prob:
                bounds.append((base-cost-c*(1-prob)/prob)/2)
    return max(bounds, default=0)


def _flow(env, mode):
    """Quadratic in physical reach with all dispatch flags frozen."""
    law = env.customer_demand
    belief = (law.reach, fw._band_number(env.news_move)*fw._band_number(env.informed_probability)
              /(2*fw._band_number(env.grid.tick)))
    def gain(r):
        changed = fw.replace(env, customer_demand=fw.replace(law, reach=r))
        return _statistics(changed, mode, belief)["cumulants"][0]
    low, mid, high = gain(0), gain(.5), gain(1)
    second = 2*(low+high)-4*mid
    return low, high-low-second, second


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "3 updates, ≤2 notices, ≤1 order",
                 "Memory": "3 depth records, 1 ticket, last fill", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.DepthSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _statistics(env, mode)
    m, v, *_ = stats["cumulants"]
    A, unit = env.decision, env.grid.cash_unit
    if (not math.isclose(float(m)*unit/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)*unit**2/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("terminal cash moments disagree with physical executions")
    E = stats["inventory_mark"]/m
    stop = 1-1/E
    eta = stop*fw._band_number(env.informed_probability)
    step = stop*fw._band_number(env.news_move)/fw._band_number(env.grid.tick)
    low, slope, square = _flow(env, mode)
    r = law.reach
    if low+r*(slope+r*square) != m or square > 0 or low+slope+square <= 0:
        raise ArithmeticError("unexpected flow response")
    response = float(r*(slope+2*r*square)/m)
    boundary = "no zero"
    if low <= 0:
        root = -2*float(low)/(float(slope)+math.sqrt(float(slope*slope-4*low*square)))
        boundary = f"zero at r={root:.8g}"
    return {**resources, "Capacity": "E₁=0, next adds 0/s, one nominated lot",
            "Volatility sensitivity": f"E={float(E):.8g}, zero multiplier {float(stop):.8g}, "
                                      f"jump ticks [{math.floor(step)}, {math.ceil(step)}]",
            "Toxicity sensitivity": f"E={float(E):.8g}, {'formal ' if eta>1 else ''}zero η={float(eta):.8g}",
            "Flow sensitivity": f"E={response:.8g}, μ(0)={float(low*unit/A):.8g}/s, {boundary}",
            "Fee sensitivity": (f"E={float(stats['fees']/m):.8g}, slope "
                                f"{float(-2*stats['lots']*unit/A):.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/24={float(m*unit/(24*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def args(p):
        law = markets[p["name"]].customer_demand
        e = fw.depth_preset(p["name"], far=law.far, reach=p.get("r", law.reach),
                            adverse=p.get("eta", .125), fee=p.get("fee", .125), move=p.get("j", 6))
        return e, p["mode"], (law.reach, Fraction(3, 8)) if p.get("frozen") else None

    @lru_cache(maxsize=None)
    def physical(e, mode, belief):
        return _kernel(e, mode, partial(policy, belief=belief))

    def coefficient(p):
        k = physical(*args(p))
        return k.cumulants()[p["order"]]*k.block_seconds

    def channel(p):
        k = physical(*args(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds

    def calendar(p):
        e, mode, _ = args(p)
        model = fw.DepthRound(e.decision)
        held = 0.
        for outcome, weight in e.customer_demand.outcomes(e):
            _, _, occupied, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched inventory on a renewal")
            held += float(weight)*sum(t for q, t in occupied.items() if q)/e.decision
        return held

    def product_moment(p):
        law = fw.DepthSession(40., .5, .5, p["stay"], p["accuracy"])
        return sum(prob*(2*bits[0]-1)*(2*bits[p["lag"]]-1) for (bits, _), prob in law.paths())

    def endpoint(p):
        weights = dict(markets[p["name"]].customer_demand.paths())
        k = tuple(p["bits"])
        return weights[k, 1]/(weights[k, 0]+weights[k, 1])

    def flow(p):
        a, b, c = _flow(markets[p["name"]], p["mode"])
        r = fw._band_number(p["r"])
        return a+r*(b+c*r)

    def loss(p):
        return math.fsum(float(w)*math.exp(-.005*float(y)) for y, w in _statistics(*args(p))["atoms"].items())

    changes = [dict(p, **kw) for p in points for kw in (
        {"j": 9, "frozen": True}, {"eta": 1, "frozen": True}, {"fee": .2})]
    changes += [dict(p, fee=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
                for p in points for step in (-.00001, .00001)]
    words = sorted({bits for (bits, _), _ in next(iter(markets.values())).customer_demand.paths()})
    return {
        "filter": dict(points=[dict(name=n, bits=bits) for n in markets for bits in words],
                       formula=lambda p: forecast(markets[p["name"]].customer_demand, p["bits"]), reference=endpoint),
        "identification": dict(points=[dict(stay=r, accuracy=a, lag=k) for r, a in
                                       ((.9375, .75), (.75, .875), (.625, .625)) for k in (1, 2)],
                               formula=lambda p: (2*p["accuracy"]-1)**2*(2*p["stay"]-1)**p["lag"],
                               reference=product_moment),
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: _statistics(*args(p))[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, order=j) for p in points for j in range(4)],
                        formula=lambda p: _statistics(*args(p))["cumulants"][p["order"]], reference=coefficient),
        "calendar": dict(points=points, formula=lambda p: _statistics(*args(p))["one"], reference=calendar),
        "convexity": dict(points=points, formula=lambda p: _statistics(*args(p))["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*args(p)), args(p)[0].decision)["gamma"]),
        "flow": dict(points=[dict(p, r=r, order=0, frozen=True) for p in points for r in (0, .25, .75, 1)],
                     formula=flow, reference=coefficient),
        "changes": dict(points=[dict(p, order=0) for p in changes],
                        formula=lambda p: _statistics(*args(p))["cumulants"][0], reference=coefficient),
        "preference": dict(points=points, formula=loss,
                           reference=lambda p: physical(*args(p)).finite(args(p)[0].decision, -.005, initial=0)),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        spread = {"maker": "zero", "taker": "−Θ(1)", "mixed": "−Θ(a)"}[mode]
        flow = "Zero, no break" if mode == "taker" else "Positive Θ(r/m) locally, root Θ(1) where present"
        kurt = "Negative" if mode == "taker" else "Positive on Scarce, negative elsewhere"
        roi = ("Coefficients of H(x)ⁿ at indices i, ROI iU/(8C). Sum i<0, invert CDF "
               "and split the last atom for signed ES.")
        scale = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess signed Θ(n⁻¹) as T₄. "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES05 gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A from the four masses in §8.", "Signed Θ((P−B)U/A). Idle zero.", "exact"),
            "Sources of edge": ("E[N(D−L−2j−2f+Jz)−2G−c(I+N)] U/A.",
                                f"Spread {spread}, basis +Θ(F), fees −Θ(fF), inventory mark −Θ(B), "
                                "messages −Θ(c E[I+N]) in U per visit. Other flows and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].", "Positive Θ(FU²/A) locally. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally. Idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", "Positive Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", kurt+", Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary. Idle infinite.", "numeric"),
            "Tail class": ("At most three tickets, one lot and a bounded mark step.",
                           "Extremes ±Θ(nU) over n visits. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2Fηz₀/(Jτ).",
                                            "Negative Θ(Fηz₀/(Jτ)). Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Mass O/2 at each sign of one lot, rest flat. RMS z₀√O, relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("m_init P₀z₀ with operating credit.",
                        "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E₁=(m(2)−m(1))/m(1), cap one.",
                         "First +Θ(mU/A), zero thereafter. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Scale J by λ. E=−B/m, λ*=P/B.",
                                       "Negative Θ(B/m), break +Θ(P/B) by interpolation. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Vary η. E=−B/m, zero ηP/B if feasible.",
                                     "Negative Θ(B/m), threshold +Θ(P/(JF)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("E=r(b₁+2b₂r)/m with root in §8.",
                                 flow+". Idle E undefined.", "exact"),
            "Fee sensitivity": ("Reprice both roles. E=−2fF/m, last fee in §8.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=x/y reduced. Retain min(x,1+⌊y/24⌋)/x.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable aligned rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Update three reports, reconcile one admission.",
                               "Θ(1) at fixed depth.", "exact"),
            "Memory": ("Retain one ticket, last fill and three depths.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Load transition, emission and reach probabilities.",
                             "Θ(1) setup, no solve.", "exact")}
    return result


def verification_cases():
    extra = additional_markets()
    evaluations = {mode: {} for mode in fw.MODE_NAMES}
    timing = {mode: {} for mode in fw.MODE_NAMES}

    def record(view, market, role):
        timing[role][view, market] = None
        return policy(view, market, role)

    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env, mode)
            model = case["model"]
            timing[mode][model.observe(0, env), env] = None
            if name in extra:
                for outcome, _ in env.customer_demand.outcomes(env):
                    for lag in (0., env.customer_demand.slot/4):
                        model.settle(env, mode, record, *outcome, lag=lag)
    # Release the completed simulation paths before timing. Keep automatic collection enabled.
    return dict(definitions=definitions(), additional_markets=extra, unavailable={}, prepare=gc.collect,
                evaluations=evaluations, timing={m: tuple(cases) for m, cases in timing.items()},
                claims=claims())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--common", action="store_true")
    command.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    extra = additional_markets()
    markets = {"Common": fw.market_preset("Common")} if args.common else fw.profile_markets(extra)
    values = {mode: {} for mode in fw.MODE_NAMES}
    for name, env in markets.items():
        for mode in fw.MODE_NAMES:
            case = experiment(env, mode)
            kernel = fw.compile_policy(case["model"], case["states"], env, mode, policy)
            profile = fw.policy_profile(kernel, env.decision, case["capital"], initial=case["initial"],
                                        catalogue_only=args.common, **case["profile_options"])
            if args.common:
                values[mode] = profile
            else:
                values[mode][name] = {**fw.core_cells(kernel, profile), **supplement(env, mode, policy, profile)}
    if args.common:
        print(json.dumps(values, allow_nan=False))
    else:
        print(fw.render_profiles(definitions(), values, {}, additional_markets=extra))


if __name__ == "__main__":
    main()
