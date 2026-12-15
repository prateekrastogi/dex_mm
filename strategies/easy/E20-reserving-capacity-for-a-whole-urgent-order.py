"""E20. Keep two lots available when the expected whole-order premium pays for them."""

import argparse
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _terms(env):
    fw.CapacityRound(env.decision).states(env)
    return Decimal(str(env.customer_demand.slot))


@lru_cache(maxsize=16)
def _reserved(env, origin, lag):
    law = env.customer_demand
    return law.supports_visit(origin) and law.supports_lag(env, lag, (0, 2, 4), origin)


def _announcement(window, law, origin, h):
    if (not isinstance(window, fw.CustomerWindow) or not fw._integer(window.side)
            or window.side not in (-1, 1) or not fw._reported_number(window.announced)
            or not fw._reported_number(window.match_time) or not fw._band_input(window.arrival_probability)
            or Decimal(str(window.announced)) != origin or Decimal(str(window.match_time)) != origin+3*h):
        return None
    p = fw._band_number(window.arrival_probability)
    if p in (law.low_probability, law.high_probability):
        return -int(window.side), p


def _appointment(v, env):
    x = fw.new_cohort_image(v, env)
    if (x is None or x.account.message_slots != 1 or not fw.renewed_fixed_book(x, env)
            or len(x.bids) < 2 or len(x.asks) < 2 or not fw._reported_number(v.inventory)
            or not fw._reported_number(v.lag)
            or not isinstance(v.scheduled_sweeps, tuple) or v.scheduled_sweeps):
        return None
    try:
        h = _terms(env)
    except (ArithmeticError, TypeError, ValueError):
        return None
    law = env.customer_demand
    t = Decimal(str(x.source))
    index = fw._mesh_index(x.source, h)
    if (index is None or index % 2 or Decimal(str(x.account.message_reset)) != t+h
            or not law.in_window(x.source, v.time, env)):
        return None
    phase = index % 6
    origin = t-phase*h
    if (not _reserved(env, origin, fw._grid_scalar(v.lag))
            or Decimal(str(v.time)) != Decimal(str(fw._add_units(t+h/4, v.lag)))):
        return None
    old = v.previous
    if phase and not isinstance(old, fw.TurnoverWindow):
        return None
    terms = _announcement(old.customer_window if phase else x.customer_window, law, origin, h)
    if (terms is None or phase == 2 and _announcement(x.customer_window, law, origin, h) != terms
            or phase == 4 and x.customer_window is not None):
        return None
    side, p = terms
    q = side*fw._band_number(v.inventory)/fw._band_number(env.grid.lot)
    mark = fw._band_number(x.perp_mark)
    book = x.touch
    if (q.denominator != 1 or not 0 <= q <= {0: 0, 2: 2, 4: 3}[phase]
            or book.ask-book.bid != (7 if phase == 2 else 1)
            or mark/fw._band_number(env.grid.tick) != Fraction(book.bid+book.ask, 2)
            + (side*law.distance if phase == 0 else 0)):
        return None
    return phase, t, h, side, p, int(q), mark


@lru_cache(maxsize=128)
def _allocation(env, mode, probability, clip, forecast):
    """Smallest maximizing quantity, and later offers after a miss or a one-lot hit."""
    law = env.customer_demand
    tick, lot = map(fw._band_number, (env.grid.tick, env.grid.lot))
    cost = fw._band_number(env.new_cost)/(tick*lot)
    p = fw._band_number(probability)
    post = Fraction(1, 2)-fw._band_number(env.maker_fee)/tick
    take = -Fraction(1, 2)-fw._band_number(env.taker_fee)/tick
    exit_value = fw._band_number(forecast)+(post if mode == "maker" else take)
    late = 3+post+exit_value
    eligible = mode != "taker" and clip >= 2 and post >= 0
    extra = 2*p*late-cost if eligible else 0
    flat = max(0, extra-p*cost)
    immediate = mode != "maker" and law.distance+take >= Fraction(7, 8)
    n = 0
    if immediate or (mode != "taker" and law.distance+post >= Fraction(7, 8)):
        g = law.distance+(take if immediate else post)+exit_value
        w = 1 if immediate else law.regular
        one = w*(g-cost+max(0, extra)-flat)-cost
        two = w*(2*g-cost-flat)-cost
        if one > 0:
            n = 1
        if clip >= 2 and two > max(0, one):
            n = 2
    return n, flat > 0, extra > 0


@lru_cache(maxsize=32)
def _ticket(env, mode, phase, side, p, q, mark, book, cutoff, clip, forecast):
    """The same immutable instruction is used at dispatch and at reconciliation."""
    tick = fw._band_number(env.grid.tick)
    if phase == 4:
        side = -side
        lots = q
        limit = mark+side*(tick/2+fw._band_number(env.taker_fee))
    else:
        n, flat, occupied = _allocation(env, mode, p, clip, forecast)
        if not phase:
            lots = n
            limit = mark-side*Fraction(7, 8)*tick
        else:
            lots = 2 if q <= 1 and (occupied if q else flat) else 0
            limit = mark-side*3*tick
    if not lots:
        return None, ()
    size = env.grid.units(lots)
    order = fw.mode_order(mode, side, limit, size, book, env.grid, env.trading_fee("maker"),
                          env.trading_fee("taker"), phase == 4, cutoff)
    if order is None:
        return None, ()
    intent = fw.QuoteIntent(side, limit, size, reduce_only=phase == 4, good_through=cutoff)
    return order, (intent,)


def _settled(v, env, mode, appointment, clip, forecast):
    phase, t, h, side, p, q, mark = appointment
    origin = t-phase*h
    old = v.previous
    if not phase:
        if (old is not None or not fw.CapacityRound.reportable(env, v.image.perp_mark)
                or any(not isinstance(rows, tuple) or rows for rows in (v.trades, v.notices, v.book_events))):
            return False
        last = v.last_fill
    else:
        if (not isinstance(old.touch, fw.Touch) or not fw._reported_number(old.mark)
                or not fw._reported_number(old.inventory)
                or not isinstance(v.prior_marks, tuple) or len(v.prior_marks) != 2
                or any(not fw._reported_number(a) or fw._band_number(a) != fw._band_number(old.mark)
                       for a in v.prior_marks)):
            return False
        last = old.last_fill
    if last is not None and not fw._turnover_notice(last, 3):
        return False
    if not phase:
        return last is None or 0 <= Decimal(str(last.source)) <= origin-h

    tick, lot = map(fw._band_number, (env.grid.tick, env.grid.lot))
    prior = side*fw._band_number(old.inventory)/lot
    before = fw._band_number(old.mark)
    delta = side*(mark-before)
    law = env.customer_demand
    jump = fw._band_number(env.news_move)
    if (prior.denominator != 1 or not 0 <= prior <= (0 if phase == 2 else 2)
            or delta and (phase != 4 or abs(delta) != jump
                          or delta < 0 and not env.informed_probability
                          or delta > 0 and env.informed_probability == 1)):
        return False
    bid = before/tick-side*law.distance-Fraction(1, 2)
    if bid.denominator != 1:
        return False
    entry = fw.Touch(int(bid), int(bid)+1, 3, 3)
    opening = _ticket(env, mode, 0, side, p, 0, before, entry, float(origin+h), clip, forecast)[0]
    if prior:
        if not opening or prior != opening.lots or last is None:
            return False
        post = opening.kind == "post_only"
        price = entry.ask if (side < 0) == post else entry.bid
        when = float(origin+h) if post else env.effect_at(fw._add_units(origin+h/4, v.lag))
        fee = fw._band_number(env.maker_fee if post else env.taker_fee)
        receipt = fw.OrderNotice(when, int(last.identifier), "maker_fill" if post else "taker_fill",
                                 side, price, int(prior), 0, float(prior*lot*fee))
        if (post and not law.regular) or not fw._same_receipt(last, receipt):
            return False
    elif ((last is not None and not 0 <= Decimal(str(last.source)) <= origin-h)
          or phase == 4 and opening and (opening.kind == "ioc" or law.regular == 1)):
        return False
    if phase == 2:
        book, expected = entry, opening
    else:
        middle = int(bid)+side*law.distance
        book = fw.Touch(middle-3, middle+4, 3, 3)
        expected = _ticket(env, mode, 2, side, p, int(prior), before, book,
                           float(t-h), clip, forecast)[0]
    if old.touch != book:
        return False
    submitted = fw._add_units(t-7*h/4, v.lag)
    return fw.capacity_receipts(v, env, expected, submitted, float(t-h), phase == 4) is not None


def policy(state, env, mode, *, clip=2, forecast=-5/32):
    if (mode not in fw.MODE_NAMES or not fw._integer(clip) or clip < 1
            or not (fw._band_input(forecast) or isinstance(forecast, Decimal) and forecast.is_finite())):
        raise ValueError("invalid role, acquisition clip or signed mark forecast")
    law = env.customer_demand
    if not isinstance(law, fw.CapacitySession) or not 0 <= env.maker_fee <= env.taker_fee:
        return ()
    clip, forecast = min(2, int(clip)), fw._band_number(forecast)
    if state is law:
        return partial(policy, clip=clip, forecast=forecast)
    if not isinstance(state, fw.PathObservation):
        return ()
    appointment = _appointment(state, env)
    if appointment is None or not _settled(state, env, mode, appointment, clip, forecast):
        return ()
    phase, t, h, side, p, q, mark = appointment
    return _ticket(env, mode, phase, side, p, q, mark, state.image.touch, float(t+h), clip, forecast)[1]


def additional_markets():
    return {name: fw.capacity_preset(name, distance=d, regular=r, high=b)
            for name, d, r, b in (("Frequent early sweeps", 2, 63/64, 15/16),
                                  ("Rare early sweeps", 3, 1/32, 3/8),
                                  ("Wide early concession", 4, 1/8, 5/8))}


def _plans(env, mode, arrival, clip, bump):
    """Enumerate feasible contingent plans at the quoted fees, smallest action first."""
    law = env.customer_demand
    tick, lot = map(fw._band_number, (env.grid.tick, env.grid.lot))
    c = fw._band_number(env.new_cost)/(tick*lot)
    post = Fraction(1, 2)-fw._band_number(env.maker_fee)/tick-bump
    cross = -Fraction(1, 2)-fw._band_number(env.taker_fee)/tick-bump
    take = mode != "maker" and law.distance+cross >= Fraction(7, 8)
    early = law.distance+(cross if take else post)
    close = post if mode == "maker" else cross
    late = 3+post
    limit = min(clip, 2) if take or (mode != "taker" and early >= Fraction(7, 8)) else 0
    allow = mode != "taker" and clip >= 2 and late >= 3
    for n in range(limit+1):
        w = (1 if take else law.regular) if n else 0
        for flat in range(1+int(allow and w < 1)):
            for full in range(1+int(allow and n == 1 and w > 0)):
                plan = []
                for y, prob in ((0, 1-w), (n, w)):
                    send = full if y else flat
                    for z, weight in ((0, 1-send*arrival), (2, send*arrival)):
                        if prob and weight:
                            q = y+z
                            base = y*early+z*late+q*close-c*((n > 0)+send+(q > 0))
                            plan.append((base, y, q, prob*weight, take))
                yield tuple(plan)


def _value(plan, forecast):
    return sum((u+q*forecast)*v for u, _, q, v, _ in plan)


def _optimal_outcomes(env, mode, clip=2, *, bump=0, forecast=-5/32):
    law = env.customer_demand
    x = fw._band_number(forecast)
    for p in (law.low_probability, law.high_probability):
        plans = _plans(env, mode, p, clip, fw._band_number(bump))
        for u, y, q, v, take in max(plans, key=lambda plan: _value(plan, x)):
            yield u, y, q, v/2, take


def _moments(env, mode, clip=2, *, bump=0, forecast=-5/32):
    raw = [Fraction(0)]*4
    mean_quantity = Fraction(0)
    J = fw._band_number(env.news_move)/fw._band_number(env.grid.tick)
    half = Fraction(1, 2)
    bias = half-fw._band_number(env.informed_probability)
    for u, _, q, v, _ in _optimal_outcomes(env, mode, clip, bump=bump, forecast=forecast):
        mean_quantity += v*q
        B = q*J
        for k in range(1, 5):
            raw[k-1] += v*(u**k+sum(math.comb(k, j)*u**(k-j)*B**j*(bias if j%2 else half)
                                   for j in range(1, k+1)))
    m1, m2, m3, m4 = raw
    V = m2-m1*m1
    return (m1, V, m3-3*m1*m2+2*m1**3,
            m4-4*m1*m3+6*m1*m1*m2-3*m1**4-3*V*V), mean_quantity


def _occupancy(env, mode, clip=2, *, forecast=-5/32):
    """Expected residence through the two fills and the actual disposal date."""
    mass = [Fraction(0)]*4
    immediate = ((fw._band_number(env.observation_delay)+fw._band_number(env.effect_delay))
                 / fw._band_number(env.customer_demand.slot))
    end = 5 if mode == "maker" else 4+immediate
    for _, y, q, v, take in _optimal_outcomes(env, mode, clip, forecast=forecast):
        start = immediate if take else 1
        mass[y] += v*(3-start)/6
        mass[q] += v*(end-3)/6
    return {q: mass[abs(q)]/2 if q else 1-sum(mass[1:]) for q in range(-3, 4)}


def _convexity(env, mode, n, clip=2, *, forecast=-5/32):
    """The shock sign is independent of the number of lots acquired (§8)."""
    if not env.news_move:
        return dict(status="unavailable", reason="reference variance is zero")
    _, lots = _moments(env, mode, clip, forecast=forecast)
    gamma = (2*(1-2*fw._band_number(env.informed_probability))*lots*fw._band_number(env.grid.lot)
             / (fw._band_number(env.news_move)*(2*fw._band_number(n)-1)))
    return dict(status="exact", beta=0., gamma=float(gamma))


def experiment(env, mode):
    law = env.customer_demand
    if isinstance(law, fw.CapacitySession):
        model = fw.CapacityRound(env.decision)
        states = model.states(env)
        calendar = {env.grid.shares(q): p for q, p in _occupancy(env, mode).items() if p}
        bound = max(calendar)
        options = dict(calendar_inventory=calendar, inventory_extrema=bound,
                       convexity_at=lambda h: _convexity(env, mode, h/env.decision),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=1048576,
                                            wrap_tolerance=1e-14) for d in (1, 30)})
        start = "flat before the sign and public announcement, no live order"
        count = 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no scheduled size-sensitive customer service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without a whole-order calendar"
        count = 64
    if isinstance(law, fw.CapacitySession):
        capital = fw.preset_account(env, "A", "perpetual", check_wallet=False).cash
        unit = env.grid.cash_unit
    else:
        limit = env.grid.units(3)
        capital = fw.position_capital("perpetual", -limit, limit, env.capital_mark, env.initial_margin)
        unit = 1.
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
                 paths=count, seed=200061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def _change(env, **changes):
    law = env.customer_demand
    inputs = dict(distance=law.distance, regular=law.regular, low=law.low_probability,
                  high=law.high_probability, move=env.news_move, toxicity=env.informed_probability,
                  slot=law.slot, message=env.new_cost)
    bump = fw._band_number(changes.pop("fee", 0))
    inputs.update(maker=float(fw._band_number(env.maker_fee)+bump),
                  taker=float(fw._band_number(env.taker_fee)+bump))
    return fw.capacity_preset(env.name, **{**inputs, **changes})


def _fee_line(env, mode, bump, forecast=-5/32):
    """Slope and intercept of the physical gain for the plan chosen at this charge."""
    bump = fw._band_number(bump)
    J = fw._band_number(env.news_move)/fw._band_number(env.grid.tick)
    adjustment = J*(Fraction(1, 2)-fw._band_number(env.informed_probability))
    plan = tuple(_optimal_outcomes(env, mode, bump=bump, forecast=forecast))
    slope = -2*sum(q*v for _, _, q, v, _ in plan)
    return slope, _value(plan, adjustment)-slope*bump


def _fee_cells(env, mode, forecast=-5/32, *, start=0):
    """Find the upper envelope of forecast gains, then reprice the winning plans."""
    law = env.customer_demand
    tick = fw._band_number(env.grid.tick)
    maker, taker = (fw._band_number(x)/tick for x in (env.maker_fee, env.taker_fee))
    x = fw._band_number(forecast)
    ends = set()
    if mode != "maker":
        ends.add(law.distance-Fraction(11, 8)-taker)
    if mode != "taker":
        ends.update((law.distance-Fraction(3, 8)-maker, Fraction(1, 2)-maker))

    left = fw._band_number(start)
    points = {left}
    for right in sorted(u for u in ends if u > left):
        points.add(right)
        # Within (left,right] each plan has constant fill probabilities.
        # Intersect its half-lines of dominance against every other plan.
        for p in (law.low_probability, law.high_probability):
            lines = {(_value(plan, x), -2*sum(q*v for _, _, q, v, _ in plan))
                     for plan in _plans(env, mode, p, 2, right)}
            for y, slope in lines:
                lo, hi = left, right
                for z, other in lines:
                    if slope == other:
                        if y < z:
                            lo = right
                            break
                        continue
                    tie = right+(z-y)/(slope-other)
                    if slope > other:
                        lo = max(lo, tie)
                    else:
                        hi = min(hi, tie)
                if lo < hi:
                    points.update((lo, hi))
        left = right

    cells = []
    points = sorted(points)
    for lo, hi in zip(points, points[1:]):
        line = _fee_line(env, mode, (lo+hi)/2, x)
        if cells and cells[-1][2:] == line and _fee_line(env, mode, lo, x) == line:
            lo = cells.pop()[0]
        cells.append((lo, hi, *line))
    return cells


def _show(x, *boundaries):
    """Preserve a strict distinction when a rounded root looks like a boundary."""
    try:
        shown = f"{float(x):.8g}"
        if x and abs(float(x)) < sys.float_info.min:
            return str(x)
        if any(x != b and shown == f"{float(b):.8g}" for b in boundaries):
            return str(x)
        return shown
    except OverflowError:
        return str(x)


def _fee_break(env, mode, m, quantity):
    """Report true boundary values, including ties and disjoint profitable intervals."""
    cells = _fee_cells(env, mode)
    fee = fw._band_number(env.taker_fee)/fw._band_number(env.grid.tick)
    unit = fw._band_number(env.grid.tick)*fw._band_number(env.grid.lot)
    rate = unit/fw._band_number(env.decision)
    if not fee:
        local = "E undefined at zero taker fee"
    elif not m:
        local = "E undefined at zero edge"
    else:
        start = -fw._band_number(env.maker_fee)/fw._band_number(env.grid.tick)
        right_line = cells[0][2:] if cells else (0, 0)
        left_line = next((row[2:] for row in _fee_cells(env, mode, start=start)
                          if row[0] < 0 <= row[1]), (0, 0)) if start else right_line
        if right_line != (-2*quantity, m) or left_line != right_line:
            local = "E undefined at a switch"
        else:
            side = "right " if not start else ""
            local = f"{side}E={_show(-2*quantity*fee/m)}, slope {_show(-2*quantity*rate)}/s"
    # Use the selected action's own line at a tie, even if its value
    # happens to coincide with a different action under correct forecasts.
    rows = []
    left, assigned = m, False
    if cells and cells[-1][2:] == (0, 0):
        cells.pop()
    if not cells:
        return local+(", idle above zero surcharge" if quantity else ", idle at every surcharge")
    for lo, hi, slope, intercept in cells:
        k, b = _fee_line(env, mode, hi)
        right = k*hi+b
        start, stop = intercept+slope*lo, intercept+slope*hi
        lower = "[" if not assigned and left == start else "("
        upper = "]" if (k, b) == (slope, intercept) else ")"
        if not assigned and left != start:
            rows.append(f"at {lo} {_show(left)}")
        label = f"{lower}{lo},{hi}{upper}"
        text = f"{_show(start)}→{_show(stop)}" if slope else "idle"
        if slope and lo < -intercept/slope < hi:
            text += f", zero at {-intercept/slope}"
        rows.append(text+" on "+label)
        left, assigned = right, upper == "]"
    if not assigned and k:
        rows.append(f"at {cells[-1][1]} {_show(left)}")
    return local+", m in tick-lots by surcharge "+", ".join(rows)+", then idle"


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤3 sizes, 2 notices, 3 slices, 1 order",
                 "Memory": "1 position, 1 ticket, 1 pre-news mark", "Offline cost": "0 s solve"}
    if not isinstance(env.customer_demand, fw.CapacitySession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    (m, V, *_), Q = _moments(env, mode)
    tick = fw._band_number(env.grid.tick)
    A, unit = fw._band_number(env.decision), tick*fw._band_number(env.grid.lot)
    if not (math.isclose(m*unit/A, profile["edge"], rel_tol=1e-10)
            and math.isclose(V*unit**2/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("whole-order cash and conditional moments disagree")
    a, J = fw._band_number(env.informed_probability), fw._band_number(env.news_move)/tick
    m1 = _moments(env, mode, 1)[0][0]
    best = max(0, m1, m)
    choices = [str(n) for n, y in enumerate((0, m1, m)) if y == best]
    optimum = " and ".join(choices)+(" lot" if choices == ["1"] else " lots")
    backward = _show(2*(m-m1)/m) if m else "undefined"
    forward = "Δμ=E⁺=0" if m else "Δμ=0, E⁺ undefined"
    slope = Q*(Fraction(1, 2)-a)
    shock = "no zero for J≥0" if m or slope else "zero for every J≥0"
    if slope:
        j = J-m/slope
        if j >= 0:
            lo, hi = math.floor(j), math.ceil(j)
            try:
                move = float(hi*tick)
                supported = (math.isfinite(move) and fw._band_number(move) == hi*tick
                             and fw.CapacityRound.reportable(replace(env, news_move=move), env.capital_mark))
            except (ArithmeticError, ValueError):
                supported = False
            if not supported:
                shock = "zero outside supported mark precision"
            elif lo == hi:
                shock = f"zero at J={lo} ticks"
            else:
                shock = f"zero at J={_show(j, J, lo, hi)} ticks between {lo} and {hi}"
    end = "no zero on [0,1]" if m else "zero throughout [0,1]"
    if J*Q:
        root = a+m/(J*Q)
        end = ("zero at " if 0 <= root <= 1 else "zero outside [0,1] at ")+_show(root, 0, 1, a)

    def elasticity(x):
        return "E="+_show(x/m) if m else "E undefined at zero edge"

    if J:
        rms = elasticity(J*slope)
    else:
        # Convert to currency per second before rounding a near-cancelling slope.
        rate = slope*unit/A
        right = Decimal(2).sqrt()*Decimal(rate.numerator)/Decimal(rate.denominator) if rate else Decimal(0)
        rms = f"E undefined at zero, right slope {right:.8g}/s"
    toxicity = (elasticity(-a*J*Q) if a else
                f"E undefined at zero, right slope {_show(-J*Q*unit/A)}/s")
    slack = Fraction(1, 8)-fw._band_number(env.effect_delay)/A
    flow = "E=1, zero only at 0 visits/s" if m else "E undefined, zero at every rate"
    latency = "min, positive through 300 s on aligned rational timers" if m > 0 else "none"
    return {**resources,
            "Capacity": (f"1→2 Δμ={_show((m-m1)*unit/A)}/s, E⁻={backward}, "
                         f"2→3 {forward}, maximum at {optimum}"),
            "Volatility sensitivity": f"RMS {rms}, {shock}",
            "Toxicity sensitivity": f"{toxicity}, {end}",
            "Flow sensitivity": flow,
            "Fee sensitivity": _fee_break(env, mode, m, Q),
            "Interval sensitivity": (f"E undefined at {_show(A)} s, both limits μ"
                                     f"×{slack}={_show(m*unit*slack/A)}/s"),
            "Latency class": latency}


def definitions():
    tables = {}
    for mode in fw.MODE_NAMES:
        roi = ("Use H(z)ⁿ with ROI lattice U/(16C), strict loss and fractional ES05.")
        signs = {"maker": "−,+,+", "taker": "−,−,−", "mixed": "−,+,−"}[mode]
        scaling = ("As n=T/A grows, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), "
                   "excess ("+signs+") Θ(n⁻¹), −log loss +Θ(Tι). Outer quantile offsets ±Θ(SD), "
                   "median o(SD) about mean, ES05 offset −Θ(SD). Idle zero, standardized moments undefined.")
        spread = {"maker": "E[y+4z]", "taker": "−E[y]", "mixed": "E[3z−y·1{early IOC}]"}[mode]
        direction = {"maker": "positive", "taker": "negative", "mixed": "+,−,+"}[mode]
        tables[mode] = {
            "Edge rate": ("mU/A with m=E[Y] from §8.",
                          "Signed Θ((a*−a)JLU/A) at fixed forecasts. Idle zero.", "exact"),
            "Sources of edge": ("Spread "+spread+", basis dE[y], mark JL(½−a), fees −E[yf₀+zf_M+Qf₁], "
                                "messages −cE[N]. Others zero. Scale by U/A.",
                                "Spread "+direction+" Θ(L), basis +Θ(dE[y]), mark −Θ(JL(a−½)), "
                                "fees −Θ(L), messages −Θ(cE[N]) locally in tick-lots. Idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=Var(Y).", "Positive Θ(U²/A) locally. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ((a*−a)JL/√(AV)). Idle undefined.", "exact"),
            "Signed skew time": ("A sgn(κ₃)κ₃²/V³, κ₃=E[(Y−m)³].",
                                 "Positive Θ(A) near presets. Idle undefined.", "exact"),
            "Kurtosis time": ("Aκ₄/V², κ₄=E[(Y−m)⁴]−3V².",
                              "Signs "+signs+" in order of increasing d, Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) as m↓0 at V>0. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(UV)) in that limit. Idle infinite.", "numeric"),
            "Tail class": ("Bounded including intravisit fills and news.",
                           "Extrema ±Θ(nU) at fixed active inputs. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2(1−2a)L z₀/(J tick).",
                                            "Negative Θ((a−½)L z₀/(J tick)). Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive finite relaxation time.",
                                              "Undefined at zero relaxation in every row.", "exact"),
            "Inventory": ("Split O₁,O₂,O₃ from §8 equally. RMS z₀√(O₁+4O₂+9O₃), bound at last positive mass. τ=0.",
                          "RMS +Θ(z₀√L), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("C=3m_init P₀ z₀ with operating credit.",
                        "Positive Θ(m_init P₀ z₀) even idle.", "exact"),
            "One-day ROI": (roi, scaling, "numeric"),
            "Thirty-day ROI": (roi, scaling, "numeric"),
            "Capacity": ("Scale the intake clip. E⁻=2(m−m₁)/m, where m₁ admits at most one.",
                         "Left increment +Θ(mU/A) locally, right zero. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Zero diffusion. Interpolate RMS J/√2. E=JL(½−a)/m, J*=J+m/[L(a−½)].",
                                       "Negative Θ(JL(a−½)/m), distance Θ(m/[L(a−½)]). Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Change physical incidence a. E=−aJL/m, a*=a+m/(JL).",
                                     "Negative Θ(aJL/m), distance Θ(m/(JL)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("Dilate visit arrivals at rate 1/A with aligned appointments.",
                                 "E positive Θ(1), zero at shutdown. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Add b=(s−1)f_T to both fees and reallocate. E=−2Lf_T/m, stops in §8.",
                                "Negative Θ(L f_T/m), break at Θ(1) added ticks locally. Idle E undefined.", "exact"),
            "Interval sensitivity": ("For Δ/A=u/v reduced multiply μ by min(u,1+⌊v·(1/8−dₑ/A)⌋)/u.",
                                     "Discontinuous drop −Θ(mU/A) beside A. Idle zero.", "exact"),
            "Latency class": ("Supremum of profitable rational timers through 300 s.",
                              "Minutes, positive Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check ticket and compare up to three clip values.",
                               "Θ(1) on the bounded service.", "exact"),
            "Memory": ("Retain holdings, one commitment and the pre-news mark. Read the class from the snapshot.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Read fixed inputs.", "Θ(1) initialization, no solve.", "exact")}
    return tables


def _blind_risk(env):
    """Best early class-blind action on the comparison region, followed by optimal posts."""
    model = fw.CapacityRound(env.decision)
    sign = None

    def choose(v, market, mode):
        nonlocal sign
        x = v.image
        if x.source == 0:
            sign = -x.customer_window.side
            side, amount, concession = sign, 1, 2.5
        elif x.source == market.customer_demand.at(2):
            side = sign
            amount, concession = (3, 2.5) if v.inventory == 0 else (2, 3.5)
        else:
            side, amount, concession = -sign, 3, .5
        limit = x.perp_mark-side*(concession-market.maker_fee)
        return (fw.QuoteIntent(side, limit, float(amount), good_through=x.source+market.customer_demand.slot),)

    def risk(outcome):
        cash, _, _, q = model.settle(env, "maker", choose, *outcome)
        if abs(q) > 3:
            raise ArithmeticError("unfunded comparison")
        return max(0., 23-math.fsum(cash))
    return math.fsum(w*risk(outcome) for outcome, w in env.customer_demand.outcomes(env))


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]
    grids = [dict(p, grid=g) for p in points[3:6]
             for g in ((.5, 2.), (.1, .3), (2., 3.))]

    def market(p):
        keys = ("fee", "move", "regular", "low", "high", "toxicity", "slot")
        e = _change(markets[p["name"]], **{k: p[k] for k in keys if k in p})
        return fw.service_grid(e, *p["grid"]) if "grid" in p else e

    @lru_cache(None)
    def measured(e, mode, clip):
        model = fw.CapacityRound(e.decision)
        return fw.compile_policy(model, model.states(e), e, mode, partial(policy, clip=clip))

    def live(p):
        return measured(market(p), p["mode"], p.get("clip", 2))

    def cash(p):
        return _moments(market(p), p["mode"], p.get("clip", 2))[0][p.get("j", 0)]

    def realized(p):
        e, j = market(p), p.get("j", 0)
        return live(p).cumulants()[j]*e.decision/e.grid.cash_unit**(j+1)

    def spread(p):
        mode = p["mode"]
        def capture(y, q, take):
            if mode == "maker":
                return y+4*(q-y)
            return 3*(q-y)-y*take
        return math.fsum(v*capture(y, q, take)
                         for _, y, q, v, take in _optimal_outcomes(market(p), mode))

    def curvature(p):
        k = live(p)
        if p["n"] == 1:
            # Equal mass at zero movement and |move|=J. Difference the two
            # conditional means directly to preserve exact cancellation at a=1/2.
            change = math.fsum(w*y if z else -w*y for w,y,z in zip(k.weight, k.gain, k.move))
            return 4*change/market(p).news_move**2
        return fw.joint_convexity(k, p["n"]*market(p).decision, 0)["gamma"]

    @lru_cache(None)
    def calendar(e, mode):
        model = fw.CapacityRound(e.decision)
        duration = dict.fromkeys((e.grid.shares(q) for q in range(-3, 4)), 0.)
        for outcome, w in e.customer_demand.outcomes(e):
            _, _, seconds, q = model.settle(e, mode, policy, *outcome)
            if q:
                raise ArithmeticError("residual at renewal")
            for pos, dt in seconds.items():
                duration[pos] += w*dt/e.decision
        return duration

    def risk(p):
        k = live(p)
        return _blind_risk(market(p))-k.weight@np.maximum(23-k.gain, 0.)

    @lru_cache(None)
    def cells(base, mode):
        return _fee_cells(base, mode)

    def fee_stop(p):
        base = market(dict(p, fee=0.))
        b = fw._band_number(p["fee"])
        for lo, hi, slope, intercept in cells(base, p["mode"]):
            if lo < b < hi:
                return intercept+slope*b
        slope, intercept = _fee_line(base, p["mode"], b)
        return intercept+slope*b

    changes = [dict(p, **change) for p in points for change in (
        {}, {"toxicity": 0.}, {"toxicity": .5}, {"toxicity": 1.},
        {"move": 0.}, {"move": 8.}, {"move": 125.}, {"slot": 8.}, {"slot": 24.},
        *({"fee": b} for b in (-.125, .0625, 57/512, 71/512, .25, 3/8, 3/8+1/1024, .5, 1.5)))]
    stops = []
    for p in points:
        active = [hi for _, hi, slope, _ in cells(market(p), p["mode"]) if slope]
        stop = max(active)
        stops.extend(dict(p, fee=float(stop+b), **change) for b in (-1/32, -1/64, 1/64)
                     for change in ({}, {"move": 8.}, {"toxicity": .5}))
        stops.extend(dict(p, fee=b, **change)
                     for b in (0., 9/64, 1/4, 3/8, 1/2, 45/64, 1.)
                     for change in ({"regular": 0.}, {"regular": 1., "low": 0., "high": 0.}))
    stops.extend(dict(name="Frequent early sweeps",mode="mixed",move=37.,fee=b)
                 for b in (0., 3/64, 13/256, 7/128, 1/16, 57/512, 71/512, 3/8,
                           385/1024, 45/64))
    stops.extend(dict(name="Frequent early sweeps",mode="taker",move=8.,fee=b)
                 for b in (1/16, 3/32, 13/128))
    boundaries = [dict(name="Frequent early sweeps", mode="mixed", move=37., fee=b)
                  for b in (math.nextafter(25/448, 0.), 25/448, math.nextafter(25/448, 1.),
                            57/512, 71/512, .25, 3/8, 385/1024, .5, .75)]
    extra = [dict(p, grid=g) for p in points for g in ((.07,.29), (.1,.23))]
    extra.extend(dict(p, toxicity=a) for p in points if p["mode"]=="taker"
                 for a in (.5875, .7875, .9875))
    return {
        "cash": dict(points=changes+boundaries+grids+extra, formula=cash, reference=realized),
        "spread": dict(points=points+boundaries, formula=spread,
                       reference=lambda p: live(p).mean_channels()["spread"]*market(p).decision),
        "cumulants": dict(points=[dict(p, j=j) for p in points+boundaries+grids for j in (1, 2, 3)]
                          + [dict(p, grid=g, j=j, move=0.) for p in points if p["mode"] == "taker"
                             for g in ((.01,.1), (.03,.3), (.5,2.)) for j in (1, 2, 3)],
                          formula=cash, reference=realized),
        "calendar": dict(points=[dict(p, q=q) for p in points+boundaries+grids for q in range(-3, 4)],
                         formula=lambda p: _occupancy(market(p), p["mode"])[p["q"]],
                         reference=lambda p: calendar(market(p), p["mode"])[market(p).grid.shares(p["q"])]),
        "clip": dict(points=[dict(p, clip=j) for p in points for j in (1, 3)]
                     + [dict(name="Wide early concession", mode="maker", move=J, clip=j)
                        for J in (121.,122.,123.) for j in (1,2,3)],
                     formula=cash, reference=realized),
        "curvature": dict(points=[dict(p, n=n, **change) for p in points for n in (1, 2, 8)
                                  for change in ({}, {"toxicity": .25}, {"move": 8.})]
                                 + [dict(p, n=1, toxicity=.5) for p in points]
                                 + [dict(p, n=1) for p in boundaries+grids],
                          formula=lambda p: _convexity(market(p), p["mode"], p["n"])["gamma"],
                          reference=curvature),
        "fees": dict(points=stops, formula=fee_stop, reference=realized),
        "shortfall": dict(points=[dict(points[0], regular=x, low=u, high=1-u)
                                  for x in (63/64, 127/128, 1.) for u in (1/16, .25, 1/3)],
                          formula=lambda p: ((3633-6865*p["low"])*p["regular"]-1681)/2048,
                          reference=risk),
    }


def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    times = {m: [] for m in fw.MODE_NAMES}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env, mode)
            model = case["model"]
            times[mode].append((model.observe(0, env), env))
            if name in extra:
                def record(view, e, role):
                    times[role].append((view, e))
                    return policy(view, e, role)
                for outcome, _ in env.customer_demand.outcomes(env):
                    model.settle(env, mode, record, *outcome, lag=env.customer_demand.slot/2)
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=times, claims=claims())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--common", action="store_true")
    command.add_argument("--profile", action="store_true")
    args = parser.parse_args()
    extra = additional_markets()
    markets = {"Common": fw.market_preset("Common")} if args.common else fw.profile_markets(extra)
    values = {m: {} for m in fw.MODE_NAMES}
    for name, env in markets.items():
        for mode in fw.MODE_NAMES:
            case = experiment(env, mode)
            k = fw.compile_policy(case["model"], case["states"], env, mode, policy)
            result = fw.policy_profile(k, env.decision, case["capital"], initial=case["initial"],
                                       catalogue_only=args.common, **case["profile_options"])
            if args.common:
                values[mode] = result
            else:
                values[mode][name] = {**fw.core_cells(k, result), **supplement(env, mode, policy, result)}
    if args.common:
        print(json.dumps(values, allow_nan=False))
    else:
        print(fw.render_profiles(definitions(), values, {}, additional_markets=extra))


if __name__ == "__main__":
    main()
