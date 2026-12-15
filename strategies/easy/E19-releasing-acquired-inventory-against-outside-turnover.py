"""E19. Release only funded inventory against verified cumulative outside lots."""

import argparse
from dataclasses import replace
from decimal import Decimal
from functools import lru_cache, partial
import json
import math
from fractions import Fraction
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


@lru_cache(maxsize=8)
def _terms(env):
    """Validate the immutable service terms on setup and on any change."""
    fw.TurnoverRound(env.decision).states(env)
    return Decimal(str(env.customer_demand.slot))


@lru_cache(maxsize=8)
def _reserved(env, origin, lag):
    """The same reservation covers all three calls of one visit."""
    law = env.customer_demand
    return law.supports_visit(origin) and law.supports_lag(env, lag, (0, 2, 4), origin)


def _appointment(state, env):
    view, law = state.report, env.customer_demand
    image = fw.new_cohort_image(view, env)
    if (image is None or image.account.message_slots != 1
            or not fw.renewed_fixed_book(image, env)
            or len(image.bids) < 2 or len(image.asks) < 2
            or image.touch.ask-image.touch.bid != 1
            or not fw._band_input(view.inventory)
            or not law.large_probability):
        return None
    try:
        h = _terms(env)
    except (ArithmeticError, TypeError, ValueError):
        return None
    t = Decimal(str(image.source))
    index = fw._mesh_index(image.source, h)
    if (index is None or index % 2 or Decimal(str(image.account.message_reset)) != t+h
            or not law.in_window(image.source, view.time, env)):
        return None
    phase = index % 6
    origin = t-phase*h
    lag = state.lag
    if lag is None and not phase:
        lag = float(Decimal(str(view.time))-t-h/4)
    if (not fw._reported_number(lag) or not _reserved(env, origin, fw._grid_scalar(lag))
            or Decimal(str(view.time)) != Decimal(str(fw._add_units(t+h/4, lag)))):
        return None
    return phase, t, h, lag


def _intent(env, side, lots, limit, reduce, book, cutoff, mode):
    if not lots:
        return None, ()
    size = env.grid.units(lots)
    order = fw.mode_order(mode, side, limit, size, book, env.grid, env.trading_fee("maker"),
                          env.trading_fee("taker"), reduce, cutoff)
    if order is None:
        return None, ()
    return order, (fw.QuoteIntent(side, limit, size, reduce_only=reduce, good_through=cutoff),)


def _disposal_possible(env, mode):
    return (mode != "maker" or fw._band_number(env.maker_fee)
            <= fw._band_number(env.taker_fee)+fw._band_number(env.grid.tick))


# Both reconciliation and first submission require the same instruction.
# Reuse the immutable quote for that exact appointment. Always recheck
# the feed and the actual fills, including on a cache hit.
@lru_cache(maxsize=16)
def _opening(env, book, mark, direction, clip, concession, cutoff, mode):
    tick = fw._band_number(env.grid.tick)
    displacement = direction*(mark/tick-book.bid-Fraction(1, 2))
    if displacement not in (2, 3):
        return None
    if (displacement+Fraction(1, 2)-concession)*tick < fw._band_number(env.maker_fee):
        return None, ()
    return _intent(env, direction, clip, mark-direction*concession*tick, False, book, cutoff, mode)


@lru_cache(maxsize=16)
def _release(env, book, mark, q, balance, per_lot, cutoff, mode):
    lots = min(abs(q), balance//per_lot)
    side = -1 if q > 0 else 1
    limit = mark+side*(fw._band_number(env.grid.tick)/2+fw._band_number(env.taker_fee))
    return _intent(env, side, lots, limit, True, book, cutoff, mode)


def _settled(note, t, h):
    return note is None or (fw._turnover_notice(note) and
                            0 <= Decimal(str(note.source)) <= t-h)


def _acquisition(env, mode, old, origin, h, lag, clip, concession, direction):
    """The opening receipt must still explain the block held at the early appointment."""
    note = old.last_fill
    if (not fw._turnover_notice(note) or note.side != direction or note.fill_lots != clip):
        return False
    maker = note.status == "maker_fill"
    mark = fw._band_number(old.mark)
    price = int(note.tick)
    bid = price-(direction < 0 if maker else direction > 0)
    cutoff = float(origin+h)
    entry = _opening(env, fw.Touch(bid, bid+1, 2, 2), mark, direction, clip, concession, cutoff, mode)
    if not entry or not entry[0] or (entry[0].kind == "post_only") != maker:
        return False
    when = cutoff if maker else env.effect_at(fw._add_units(origin+h/4, lag))
    fee = env.maker_fee if maker else env.taker_fee
    return (fw._grid_scalar(note.source) == when
            and fw._grid_scalar(note.fee_cash) == float(clip*fw._band_number(env.grid.lot)*fw._band_number(fee)))


def _credit(state, env, appointment, q, mode, clip, per_lot, concession):
    phase, t, h, lag = appointment
    view, balance, old = state.report, int(state.balance), state.previous
    pair, cutoff = float(t-h/2), float(t-h)
    groups = view.scheduled_sweeps
    if (not isinstance(old, fw.TurnoverWindow) or not isinstance(old.touch, fw.Touch)
            or (old.touch.bid_lots, old.touch.ask_lots, old.touch.ask-old.touch.bid) != (2, 2, 1)
            or not fw._reported_number(old.mark) or not fw._band_input(old.inventory)
            or not isinstance(view.prior_marks, tuple) or len(view.prior_marks) != 2
            or any(not fw._reported_number(x) or fw._band_number(x) != fw._band_number(old.mark)
                   for x in view.prior_marks)
            or not isinstance(groups, tuple) or len(groups) not in (2, 3)
            or any(not isinstance(g, fw.ScheduledSweep) or not fw._reported_number(g.source)
                   or not fw._integer(g.taker_side) or not fw._integer(g.lots) for g in groups)):
        return None
    mark = fw._band_number(old.mark)
    change = abs(fw._band_number(view.image.perp_mark)-mark)
    n = int(groups[-1].lots)
    if not all(fw._same_receipt(g, fw.ScheduledSweep(pair, sign, n))
               for g, sign in zip(groups[-2:], (1, -1))):
        return None
    if phase == 2:
        if (balance or old.inventory or change or not _settled(old.last_fill, t-2*h, h)
                or n not in (1, 2, 4)
                or len(groups) != 3 or int(groups[0].lots) not in (1, 4)):
            return None
        direction = 1 if mark > fw._band_number(env.grid.tick)*old.touch.bid else -1
        expected = _opening(env, old.touch, mark, direction, clip, concession, cutoff, mode)
        if expected is None:
            return None
        customer_side = -direction
    else:
        prior = fw._band_number(old.inventory)/fw._band_number(env.grid.lot)
        if (n != 3
                or change not in (0, fw._band_number(env.news_move))
                or mark != (old.touch.bid+Fraction(1, 2))*fw._band_number(env.grid.tick)
                or len(groups) == 3 and int(groups[0].lots) not in (3, 4)):
            return None
        if prior:
            customer_side = 1 if prior > 0 else -1
            if (balance not in (2, 4, 8) or abs(prior) != clip
                    or not _acquisition(env, mode, old, t-4*h, h, lag, clip, concession, customer_side)):
                return None
        else:
            # After a miss no credit or release survived. Either opening
            # direction is possible from this renewed flat snapshot.
            customer_side = int(groups[0].taker_side)
            if (q or balance or customer_side not in (-1, 1)
                    or not _settled(old.last_fill, t-4*h, h)):
                return None
        expected = _release(env, old.touch, mark, int(prior), balance, per_lot, cutoff, mode)
    customer = int(groups[0].lots) if len(groups) == 3 else 0
    if customer and not fw._same_receipt(groups[0], fw.ScheduledSweep(cutoff, customer_side, customer)):
        return None
    submitted = fw._add_units(t-7*h/4, lag)
    result = fw.turnover_receipts(view, env, old, expected[0], submitted,
                                  cutoff, pair, customer_side, customer, n)
    if result is None:
        return None
    filled, passive = result
    if not q:
        return 0
    return 2*n if phase == 2 else balance+customer-passive+2*n-filled*per_lot


def policy(state, env, mode, *, clip=2, per_lot=4, concession=2):
    if (mode not in fw.MODE_NAMES or not fw._integer(clip) or clip < 1
            or not fw._integer(per_lot) or not 1 <= per_lot <= 4
            or not (fw._band_input(concession) or isinstance(concession, Decimal) and concession.is_finite())
            or concession < 0):
        raise ValueError("invalid mode, block size, turnover requirement or price")
    law = env.customer_demand
    if not isinstance(law, fw.TurnoverSession):
        return ()
    clip, per_lot, concession = min(int(clip), 2), int(per_lot), fw._band_number(concession)
    if state is law:
        return partial(policy, clip=clip, per_lot=per_lot, concession=concession)
    stopped = None, ()
    if (not isinstance(state, fw.TurnoverView) or not isinstance(state.report, fw.PathObservation)
            or not fw._integer(state.balance) or state.balance < 0):
        return stopped
    appointment = _appointment(state, env)
    if appointment is None:
        return stopped
    phase, t, h, lag = appointment
    view = state.report
    book = view.image.touch
    mark = fw._band_number(view.image.perp_mark)
    position = fw._band_number(view.inventory)/fw._band_number(env.grid.lot)
    if position.denominator != 1 or abs(position) > clip:
        return stopped
    q, expiry = int(position), float(t+h)
    if not phase:
        if (q or state.balance or state.previous is not None or view.orders
                or not fw.TurnoverRound.reportable(env, view.image.perp_mark) or not _disposal_possible(env, mode)
                or any(not isinstance(items, tuple) or items for items in (
                    view.trades, view.notices, view.book_events, view.scheduled_sweeps))
                or not _settled(view.last_fill, t, h)):
            return stopped
        direction = 1 if mark > fw._band_number(env.grid.tick)*book.bid else -1
        entry = _opening(env, book, mark, direction, clip, concession, expiry, mode)
        return stopped if entry is None else (0, entry[1])
    if mark != (book.bid+Fraction(1, 2))*fw._band_number(env.grid.tick):
        return stopped
    balance = _credit(state, env, appointment, q, mode, clip, per_lot, concession)
    if balance is None:
        return stopped
    return balance, _release(env, book, mark, q, balance, per_lot, expiry, mode)[1]


def additional_markets():
    return {name: fw.turnover_preset(name, large_probability=r) for name, r in (
        ("Small opening flow", 1/64), ("Variable opening flow", .25), ("Large opening flow", 63/64))}


def _thresholds(env, mode):
    """Highest common surcharge in ticks for each opening action, equality included."""
    if not _disposal_possible(env, mode) or not env.customer_demand.large_probability:
        return
    tick = fw._band_number(env.grid.tick)
    maker, taker = (fw._band_number(x)/tick for x in (env.maker_fee, env.taker_fee))
    for d in (2, 3):
        post = d-Fraction(3, 2)-maker
        cross = min(post, d-Fraction(5, 2)-taker)
        yield d, post if mode != "taker" else cross, cross if mode != "maker" else None


def _entries(env, mode, bump=0):
    bump = fw._band_number(bump)
    r = fw._band_number(env.customer_demand.large_probability)
    for d, limit, cross in _thresholds(env, mode):
        if bump <= limit:
            passive = cross is None or bump > cross
            yield d, passive, r if passive else Fraction(1)


def _moments(env, mode, clip=2, *, bump=0):
    """Independent binomial expansion of the conditional payments in §8, in tick-lots."""
    n = min(clip, 2)
    bump = fw._band_number(bump)
    half = Fraction(1, 2)
    tick, lot = map(fw._band_number, (env.grid.tick, env.grid.lot))
    b, t = (fw._band_number(x)/tick+bump for x in (env.maker_fee, env.taker_fee))
    c = fw._band_number(env.new_cost)/(tick*lot)
    J = fw._band_number(env.news_move)/tick
    a = fw._band_number(env.informed_probability)
    reach = ((0, half/2), (1, half/2), (2, half)) if mode == "maker" else ((2, 1),)
    raw, entered = [Fraction(0)]*4, Fraction(0)
    for d, post, hit in _entries(env, mode, bump):
        entered += hit/2
        for k in range(1, 5):
            raw[k-1] += (1-hit)*(-c)**k/2
        g = d+(half-b if post else -half-t)+(half-b if mode == "maker" else -half-t)
        for i, w in enumerate((half/2, half, half/2)):
            signed = half-a-(1-a)*i/2
            for u, p in reach:
                q = n-min(n, i, u)
                y = n*g-c*(1+(i > 0)+(q > 0))
                x = q*J
                for k in range(1, 5):
                    raw[k-1] += hit*w*p/2*(y**k+sum(
                        math.comb(k,j)*y**(k-j)*x**j*(signed if j%2 else half)
                        for j in range(1, k+1)))
    m, m2, m3, m4 = raw
    V = m2-m*m
    return (m, V, m3-3*m*m2+2*m**3, m4-4*m*m3+6*m*m*m2-3*m**4-3*V*V), entered


def _occupancy(env, mode, clip=2):
    """Integrate residence until early disposal, then for two slots on the residual."""
    filled = posted = Fraction(0)
    for _, post, hit in _entries(env, mode):
        filled += hit/2
        posted += post*hit/2
    first = 2*filled
    if mode == "mixed":
        effect = (fw._band_number(env.observation_delay)+fw._band_number(env.effect_delay))
        first -= posted*(1-effect/fw._band_number(env.customer_demand.slot))
    unchanged = Fraction(7, 16) if mode == "maker" else Fraction(1, 4)
    full = (first+2*filled*unchanged)/6
    split = filled*(Fraction(7, 16) if mode == "maker" else Fraction(1, 2))/3
    one, two = (full, 0) if clip == 1 else (split, full)
    return {-2: two/2, -1: one/2, 0: 1-one-two, 1: one/2, 2: two/2}


def _news_exposure(env, mode, filled, clip=2):
    """Expected residual times signed shock in units of J, including missed entries."""
    if clip == 1:
        quarters = (4, 1, 1) if mode == "maker" else (4, 0, 0)
    else:
        quarters = (8, 5, 3) if mode == "maker" else (8, 4, 0)
    return filled*sum(fw._band_number(p)*q*(Fraction(1, 2)-fw._band_number(env.informed_chance(volume)))
                      for (volume, p), q in zip(env.size_law, quarters))/4


def _convexity(env, mode, n, clip=2):
    if not env.news_move:
        return dict(status="unavailable", reason="reference variance is zero")
    filled = sum((hit/2 for _, _, hit in _entries(env, mode)), Fraction(0))
    gamma = (4*_news_exposure(env, mode, filled, clip)*fw._band_number(env.grid.lot)
             / (fw._band_number(env.news_move)*(2*fw._band_number(n)-1)))
    return dict(status="exact", beta=0., gamma=float(gamma))


def experiment(env, mode):
    law = env.customer_demand
    if isinstance(law, fw.TurnoverSession):
        model = fw.TurnoverRound(env.decision)
        states = model.states(env)
        calendar = {env.grid.shares(q): p for q, p in _occupancy(env, mode).items() if p}
        options = dict(calendar_inventory=calendar, inventory_extrema=max(calendar),
                       convexity_at=lambda h: _convexity(env, mode, h/env.decision),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=1048576,
                                            wrap_tolerance=1e-14) for d in (1, 30)})
        start = "flat at the opening appointment before side or size, no credit or live ticket"
        count = 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no scheduled transfer and outside turnover service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without a scheduled service"
        count = 64
    bound = env.grid.units(2)
    capital = fw.position_capital("perpetual", -bound, bound, env.capital_mark, env.initial_margin)
    unit = env.grid.cash_unit if isinstance(env.customer_demand, fw.TurnoverSession) else 1.
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
                 paths=count, seed=190061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def _change(env, **changes):
    inputs = dict(large_probability=env.customer_demand.large_probability, move=env.news_move,
                  toxicity=env.informed_probability, slot=env.customer_demand.slot,
                  maker=env.maker_fee, taker=env.taker_fee, message=env.new_cost)
    bump = fw._band_number(changes.pop("fee", 0))
    for key in ("maker", "taker"):
        inputs[key] = float(fw._band_number(inputs[key])+bump)
    return fw.turnover_preset(env.name, **{**inputs, **changes})


def _fee_cells(env, mode):
    """Evaluate each attained right endpoint before extrapolating back to the open left."""
    ends = {b for _, limit, cross in _thresholds(env, mode)
            for b in (limit, cross) if b is not None and b > 0}
    lo = Fraction(0)
    for hi in sorted(ends):
        (m, *_), filled = _moments(env, mode, bump=hi)
        yield lo, hi, m+4*filled*(hi-lo), m, filled
        lo = hi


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


def _fee_limits(env, mode):
    pieces = []
    cells = tuple(_fee_cells(env, mode))
    ends = [hi for _, hi, *_ in cells]
    labels = {x: _show(x, *ends) for x in [0, *ends]}
    for lo, hi, left, y, filled in cells:
        label = labels[hi]
        if filled and left > 0 >= y:
            root = hi+y/(4*filled)
            pieces.append("zero +"+(label if root == hi else _show(root, lo, hi)))
        pieces.append(f"({labels[lo]},{label}] {_show(left)}→{_show(y)}")
    return ", ".join(pieces)+", then idle" if pieces else "idle at every positive surcharge"


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤3 groups, 12 slices, 3 notices, 1 order",
                 "Memory": "1 position, 1 lot balance, 1 ticket", "Offline cost": "0 s solve"}
    if not isinstance(env.customer_demand, fw.TurnoverSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    (m, V, *_), F = _moments(env, mode)
    tick = fw._band_number(env.grid.tick)
    A, unit = fw._band_number(env.decision), tick*fw._band_number(env.grid.lot)
    if not (math.isclose(m*unit, profile["edge"]*float(A), rel_tol=1e-10)
            and math.isclose(V*unit**2, profile["variance"]*float(A), rel_tol=1e-10)):
        raise ArithmeticError("paid turnover service and conditional moments disagree")
    J = fw._band_number(env.news_move)/tick
    slope = _news_exposure(env, mode, F)
    gain = J*slope
    loss = F*J*(Fraction(13, 16) if mode=="maker" else Fraction(3, 4))
    a = fw._band_number(env.informed_probability)
    end = "no zero on [0,1]" if m else "zero throughout [0,1]"
    if loss:
        root = a+m/loss
        end = ("zero at " if 0 <= root <= 1 else "zero outside [0,1] at ")+_show(root, 0, 1, a)
    shock = "no zero for J≥0" if m or slope else "zero for every J≥0"
    if slope:
        root = J-m/slope
        if root >= 0:
            lo, hi = math.floor(root), math.ceil(root)
            try:
                move = float(hi*tick)
                supported = (math.isfinite(move) and fw._band_number(move) == hi*tick
                             and fw.TurnoverRound.reportable(replace(env, news_move=move), env.capital_mark))
            except (ArithmeticError, ValueError):
                supported = False
            if not supported:
                shock = "zero outside supported mark precision"
            elif lo == hi:
                shock = f"zero at J={lo}"
            else:
                shock = f"zero at J={_show(root, J, lo, hi)} between ticks {lo} and {hi}"
    def elasticity(x):
        return "E="+_show(x/m) if m else "E undefined at zero edge"

    if J:
        rms = elasticity(gain)
    else:
        # Convert to currency per second before rounding a near-cancelling slope.
        rate = slope*unit/A
        right = Decimal(2).sqrt()*Decimal(rate.numerator)/Decimal(rate.denominator) if rate else Decimal(0)
        rms = f"E undefined at zero, right slope {right:.8g}/s"
    toxicity = (elasticity(-a*loss) if a else
                f"E undefined at zero, right slope {_show(-loss*unit/A)}/s")
    m1 = _moments(env, mode, 1)[0][0]
    best = max(0, m1, m)
    choices = [str(n) for n, y in enumerate((0, m1, m)) if y == best]
    optimum = " and ".join(choices)+(" lot" if choices == ["1"] else " lots")
    backward = _show(2*(m-m1)/m) if m else "undefined"
    forward = "Δμ=E⁺=0" if m else "Δμ=0, E⁺ undefined"
    fee = fw._band_number(env.taker_fee)/tick
    fees = elasticity(-4*F*fee)+f", slope {_show(-4*F*unit/A)}/s"
    if not fee:
        fees = "E undefined at zero taker fee"
    elif any(limit == 0 or cross == 0 for _, limit, cross in _thresholds(env, mode)):
        fees = "E undefined at an admission or role boundary"
    flow = "E=1, zero only at 0 visits/s" if m else "E undefined, zero at every rate"
    slack = Fraction(1, 8)-fw._band_number(env.effect_delay)/A
    latency = "min, positive through 300 s on aligned rational timers" if m > 0 else "none"
    return {**resources,
            "Capacity": (f"1→2 Δμ={_show((m-m1)*unit/A)}/s, E⁻={backward}, "
                         f"2→3 {forward}, maximum at {optimum}"),
            "Volatility sensitivity": f"RMS {rms}, μ(0)={_show((m-gain)*unit/A)}/s, {shock}",
            "Toxicity sensitivity": f"{toxicity}, {end}",
            "Flow sensitivity": flow,
            "Fee sensitivity": fees+", m in tick-lots "+_fee_limits(env, mode),
            "Interval sensitivity": (f"E undefined at {_show(A)} s, both limits μ"
                                     f"×{slack}={_show(m*unit*slack/A)}/s"),
            "Latency class": latency}


def definitions():
    tables = {}
    for mode in fw.MODE_NAMES:
        roi = "Sum coefficients of H(z)ⁿ on the U/16 lattice, scale by C, use strict loss and split the ES05 atom."
        scaling = ("As n=T/A grows, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess +Θ(n⁻¹), "
                   "−log loss +Θ(Tι). Outer quantile offsets ±Θ(SD), median o(SD) about mean, "
                   "ES05 offset −Θ(SD). Idle 0 with standardized moments undefined.")
        spread = {"maker": "+nF", "taker": "−nF", "mixed": "−n Pr(filled opening IOC)"}[mode]
        ratio = {"maker": "r", "taker": "1", "mixed": "1+r"}[mode]
        tables[mode] = {
            "Edge rate": ("mU/A with m from §8, F entry probability.",
                          "Signed Θ(D(a*−a)U/A), D=−∂m/∂a. Idle zero.", "exact"),
            "Sources of edge": ("For n acquired lots on a hit, spread "+spread+", basis E[nd I], inventory mark B=E[IQX], "
                                "fees −nE[I(f₀+f₁)], messages −cE[N]. Other channels zero. Scale U/A.",
                                "Spread signed Θ(F) near presets, basis +Θ(F), mark +Θ(FJ) locally, fees −Θ(F), "
                                "messages −Θ(cE[N]) in tick-lots. Idle zero.", "exact"),
            "Variance rate": ("VU²/A where V=E[Y²]−m².", "Positive Θ(U²/A) locally. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(D(a*−a)/√(AV)). Idle undefined.", "exact"),
            "Signed skew time": ("A sgn(κ₃)κ₃²/V³ using third central moment.",
                                 "Positive Θ(A) on preset neighbourhoods. Idle undefined.", "exact"),
            "Kurtosis time": ("Aκ₄/V² with κ₄=E[(Y−m)⁴]−3V².",
                              "Positive Θ(A) on preset neighbourhoods. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) as m↓0, V>0. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(UV)) in that limit. Idle infinite.", "numeric"),
            "Tail class": ("Bounded per visit including between appointments.",
                           "Extrema ±Θ(nU) at fixed visit inputs. Idle constant.", "exact"),
            "Decision-horizon convexity": ("For J>0, β=0, Γ=4B z₀/(J² tick).",
                                            "Positive Θ(("+ratio+")z₀/tick). Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Evaluate only at a positive finite e-fold time.",
                                              "Undefined at zero relaxation in every row.", "exact"),
            "Inventory": ("Absolute masses O₁,O₂ in §8 split equally. RMS z₀√(O₁+4O₂), cap 2z₀. τ=0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), no renewal memory. Idle zero.", "exact"),
            "Capital": ("C=2m_init P₀ z₀ with operating credit.", "Positive Θ(m_init P₀ z₀) even idle.", "exact"),
            "One-day ROI": (roi, scaling, "numeric"),
            "Thirty-day ROI": (roi, scaling, "numeric"),
            "Capacity": ("Scale opening clip, release actual stock. E⁻=2(m−m₁)/m. Hard cap two.",
                         "Left increment +Θ(mU/A) locally, right zero. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("No diffusion. Interpolate RMS J/√2, E=B/m, m(0)=m−B.",
                                       "Positive Θ(FJ/m) locally. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Change adverse incidence a. E=−aD/m, a*=a+m/D.",
                                     "Negative Θ(aFJ/m). Distance Θ(m/(FJ)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("Dilate the aligned visit calendar at λ=1/A.",
                                 "E positive Θ(1), break at shutdown. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Add b=(s−1)f_T to both fees. E=−4F f_T/m. Reprice at each step.",
                                "Negative Θ(F f_T/m), breaks at Θ(1) added ticks locally. Idle E undefined.", "exact"),
            "Interval sensitivity": ("For Δ/A=u/v reduced multiply μ by min(u,1+⌊v/12⌋)/u.",
                                     "Discontinuous drop −Θ(mU/A) around A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable rational timer through 300 s.",
                              "Minutes, positive Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Reconcile matched lots and notices, issue at most one instruction.",
                               "Θ(1) on the bounded service.", "exact"),
            "Memory": ("Confirmed inventory, turnover balance and one outstanding commitment.",
                       "Θ(1) beyond current bundle.", "exact"),
            "Offline cost": ("Read fixed inputs.", "Θ(1) setup, no solve.", "exact")}
    return tables


def _outside_blind(env):
    """Strongest blind comparison at r≥.95, including new positions after a miss."""
    def choose(state, market, role):
        v = state.report
        mid = v.image.touch.midpoint(market.grid)
        if not v.image.source:
            sign = 1 if mid < v.image.perp_mark else -1
            side, lots = sign, 2
        else:
            sign = state.balance
            side, lots = -sign, min(2, 2+sign*int(v.inventory))
        if not lots:
            return sign, ()
        intent = fw.QuoteIntent(side, mid-side*(.5-market.maker_fee), float(lots),
                                good_through=v.image.source+market.customer_demand.slot)
        return sign, (intent,)

    model = fw.TurnoverRound(env.decision)
    def cost(outcome):
        cash, _, _, q = model.settle(env, "mixed", choose, *outcome)
        if abs(q) > 2:
            raise ArithmeticError("unfunded comparison")
        return max(0., 17-math.fsum(cash))
    return math.fsum(w*cost(outcome) for outcome, w in env.customer_demand.outcomes(env))


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]
    grids = [dict(p, grid=g) for p in points[3:6]
             for g in ((.5, 2.), (.1, .3), (2., 3.))]

    def market(p):
        keys = ("fee", "move", "large_probability", "toxicity", "slot")
        e = _change(markets[p["name"]], **{k: p[k] for k in keys if k in p})
        return fw.service_grid(e, *p["grid"]) if "grid" in p else e

    @lru_cache(None)
    def measured(e, mode, clip):
        model = fw.TurnoverRound(e.decision)
        return fw.compile_policy(model, model.states(e), e, mode, partial(policy, clip=clip))

    def live(p):
        return measured(market(p), p["mode"], p.get("clip", 2))

    def cash(p):
        if "channel" in p:
            n = min(2, p.get("clip", 2))
            return n*math.fsum(hit*(int(post)+int(p["mode"] == "maker")-1)/2
                               for _, post, hit in _entries(market(p), p["mode"]))
        return _moments(market(p), p["mode"], p.get("clip", 2))[0][p.get("j", 0)]

    def realized(p):
        e, j = market(p), p.get("j", 0)
        k = live(p)
        if "channel" in p:
            return k.mean_channels()["spread"]*e.decision/e.grid.cash_unit
        return k.cumulants()[j]*e.decision/e.grid.cash_unit**(j+1)

    def fee_cash(p):
        base = p["initial_fee"]
        e = _change(markets[p["name"]], fee=base)
        bump = p["fee"]-base
        for lo, hi, left, _, filled in _fee_cells(e, p["mode"]):
            if lo < bump <= hi:
                return left-4*filled*(bump-lo)
        return 0.

    @lru_cache(None)
    def calendar(e, mode, clip):
        model = fw.TurnoverRound(e.decision)
        duration = dict.fromkeys((e.grid.shares(q) for q in range(-2, 3)), 0.)
        decision = partial(policy, clip=clip)
        for outcome, w in e.customer_demand.outcomes(e):
            _, _, seconds, q = model.settle(e, mode, decision, *outcome)
            if q:
                raise ArithmeticError("residual at renewal")
            for pos, dt in seconds.items():
                duration[pos] += w*dt/e.decision
        return duration

    def r(p):
        return market(p).customer_demand.large_probability

    def scaled(p):
        x = r(p)
        return {"maker": ((427*x-4)/64, (8+147567*x)/2048),
                "taker": (29/16, 16051/1024),
                "mixed": ((57+63*x)/32, (16053+17009*x)/1024)}[p["mode"]][p["k"]-1]

    def risk(p):
        k = live(p)
        return _outside_blind(market(p))-k.weight@np.maximum(17-k.gain, 0.)

    changes = [dict(p, **change) for p in points for change in (
        {}, {"toxicity": 0.}, {"toxicity": .5}, {"toxicity": 1.},
        {"move": 0.}, {"move": 8.}, {"slot": 8.}, {"slot": 24.},
        *({"fee": b} for b in (-.125, .25, .25+1/1024, 3/8, .5, 11/8, 1.5)))]
    shifted = [dict(p, fee=b, clip=n) for p in points[3:6] for b in (.25, .3125, .5, 1.5) for n in (1, 2)]
    return {
        "cash": dict(points=changes+grids+[dict(p, channel="spread") for p in shifted],
                     formula=cash, reference=realized),
        "cumulants": dict(points=[dict(p, j=j) for p in points+grids for j in (1,2,3)],
                          formula=cash, reference=realized),
        "calendar": dict(points=[dict(p, q=q) for p in points+shifted+grids for q in range(-2, 3)],
                         formula=lambda p: _occupancy(market(p), p["mode"], p.get("clip", 2))[p["q"]],
                         reference=lambda p: calendar(market(p), p["mode"], p.get("clip", 2))[market(p).grid.shares(p["q"])]),
        "clip": dict(points=[dict(p, clip=j) for p in points for j in (1,3)]
                     + [dict(name="Variable opening flow", mode=m, clip=j, move=J, toxicity=.5)
                        for m in fw.MODE_NAMES for J in ((17,18,19) if m == "maker" else (11,12,13))
                        for j in (1,2)]
                     + [dict(name="Variable opening flow", mode=m, clip=j, move=16,
                             large_probability=r, toxicity=a)
                        for m,r,a in (("maker", .25, 1081/2048), ("taker", .25, 111/256),
                                      ("mixed", 1., 113/256)) for j in (1,2)],
                     formula=cash, reference=realized),
        "fees": dict(points=[dict(p, initial_fee=b, fee=x) for p in points[3:6]
                             for b in (1/64, 1/8, 1/4)
                             for x in (1/4, 1/4+1/1024, 3/8, 3/8+1/1024, 11/8, 11/8+1/1024)
                             if x > b], formula=fee_cash, reference=realized),
        "frontier": dict(points=[dict(p, k=k, large_probability=x) for p in points[:3] for k in (1,2)
                                 for x in (.01, .03, .031, .35, .36, .55, .56, .99)],
                         formula=scaled, reference=lambda p: live(p).weight@live(p).gain**p["k"]),
        "curvature": dict(points=[dict(p, n=n, **change) for p in points for n in (1,2,8)
                                  for change in ({}, {"toxicity": .5}, {"move": 8.})]
                          + [dict(p, n=1) for p in shifted+grids],
                          formula=lambda p: _convexity(market(p), p["mode"], p["n"], p.get("clip", 2))["gamma"],
                          reference=lambda p: fw.joint_convexity(
                              live(p), p["n"]*market(p).decision, 0)["gamma"]),
        "shortfall": dict(points=[dict(points[0], large_probability=x) for x in (.95, .97, 63/64, 1.)],
                          formula=lambda p: (8955*r(p)-8576)/8192, reference=risk),
    }

def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    times = {m: [] for m in fw.MODE_NAMES}
    # Different future draws can deliver the very same immutable report.
    # Retain every timed call but store each identical input only once.
    reports = {}
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env, mode)
            model = case["model"]
            times[mode].append((model.observe(0, env), env))
            if name in extra:
                def record(view, e, role):
                    times[role].append((reports.setdefault(view, view), e))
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
