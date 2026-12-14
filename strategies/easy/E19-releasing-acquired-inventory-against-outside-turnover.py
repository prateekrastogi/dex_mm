"""E19. Release only funded inventory against verified cumulative outside lots."""

import argparse
from decimal import Decimal
from functools import lru_cache, partial
import json
import math
from numbers import Real
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _finite(x):
    if type(x) in (int, float):
        return math.isfinite(x)
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


def _phase(view, env):
    image = view.image
    if not isinstance(image, fw.MarketImage):
        return None
    book, acct = image.touch, image.account
    if (view.orders != () or image.own_displayed != ()
            or not isinstance(acct, fw.PrivateAccountImage) or acct.stopped
            or acct.reward_eligible or acct.tier_eligible or acct.message_slots != 1
            or acct.source != image.source or not isinstance(book, fw.Touch)
            or not all(_finite(x) for x in (view.time, view.inventory, image.source, image.perp_mark))
            or not all(type(x) is int for x in (book.bid, book.ask, book.bid_lots, book.ask_lots))
            or book.ask-book.bid != 1
            or (book.bid_lots, book.ask_lots) != (2, 2)
            or not image.bids or image.bids[0] != (book.bid, 2)
            or not image.asks or image.asks[0] != (book.ask, 2)
            or (acct.maker_fee, acct.taker_fee) != (env.trading_fee("maker"), env.trading_fee("taker"))):
        return None
    t, h, now = (Decimal(str(x)) for x in (image.source, env.customer_demand.slot, view.time))
    if (t < 0 or acct.message_reset != float(t+h)
            or not Decimal(str(env.observation_delay)) <= now-t <= h-Decimal(str(env.effect_delay))):
        return None
    # Compare exact appointment dates, without rounding a late receipt
    # to a neighbouring slot. Reuse the dates for accounting and expiry.
    if float(t+h) <= image.source or float(t+h/4) <= image.source:
        return None
    offset = t % (6*h)
    for phase in (0, 2, 4):
        if offset == phase*h:
            return phase, t, h
    return None


def _credit(view, env, appointment, previous, per_lot, mode, clip):
    """Check group totals against matched slices, separating our IOC or passive fills."""
    phase, t, h = appointment
    pair, cutoff = float(t-h/2), float(t-h)
    groups, prints, notices = view.scheduled_sweeps, view.trades, view.notices
    if (not all(isinstance(x, tuple) for x in (groups, prints, notices))
            or len(groups) not in (2, 3) or len(prints) > 12 or len(notices) > 3):
        return None
    gross = {}
    for group in groups:
        if (not isinstance(group, fw.ScheduledSweep) or not _finite(group.source)
                or type(group.taker_side) is not int or group.taker_side not in (-1, 1)
                or type(group.lots) is not int or group.lots <= 0 or group[:2] in gross):
            return None
        gross[group[:2]] = group.lots
    n = groups[-1].lots
    if (groups[-2:] != ((pair, 1, n), (pair, -1, n))
            or (phase == 2 and (n not in (1, 2, 4) or previous or len(groups) != 3))
            or (phase == 4 and (n != 3 or previous not in (2, 4, 8)))):
        return None
    customer = 0
    if len(groups) == 3:
        customer = groups[0].lots
        if groups[0].source != cutoff or customer not in ((1, 4) if phase == 2 else (3, 4)):
            return None
    matched, last = {}, {}
    for trade in prints:
        if (not isinstance(trade, fw.PublicTrade) or not _finite(trade.source)
                or not all(type(x) is int for x in trade[1:])
                or trade.lots <= 0 or trade.taker_side not in (-1, 1)):
            return None
        key = trade[:2]
        # Paired outside sweeps walk successive levels. Customer trades
        # may also meet our slice at the same tick as an older order.
        if (trade.lots > 2 or (key in last and
                (trade.tick-last[key])*trade.taker_side not in ((1,) if trade.source == pair else (0, 1)))):
            return None
        last[key] = trade.tick
        matched[key] = matched.get(key, 0)+trade.lots
    # One reconciled ticket per service window. An old last_fill may
    # remain visible on a miss, but no new fill may be missing or duplicated.
    own = passive = 0
    latest = view.last_fill
    if not isinstance(latest, fw.OrderNotice) or not _finite(latest.source):
        return None
    begin = float(t-2*h)
    current = latest if latest.source > begin else None
    if current is not None and current not in notices:
        return None
    for note in notices:
        if (not isinstance(note, fw.OrderNotice)
                or not _finite(note.source) or not begin < note.source <= cutoff
                or type(note.identifier) is not int or note.identifier <= 0
                or note.identifier != notices[0].identifier or note.side != notices[0].side
                or type(note.side) is not int or note.side not in (-1, 1)
                or type(note.remaining) is not int or not 0 <= note.remaining <= 2
                or type(note.fill_lots) is not int or not 0 <= note.fill_lots <= 2
                or not _finite(note.fee_cash) or note.penalty_cash != 0):
            return None
        if not note.fill_lots:
            if note.tick is not None or note.fee_cash or note.status not in ("live", "expired"):
                return None
            continue
        maker = note.status == "maker_fill"
        if (note != current or own or type(note.tick) is not int
                or (not maker and note.status != "taker_fill")
                or (maker and (note.source != cutoff or mode == "taker"))
                or (not maker and mode == "maker")
                or note.fee_cash != env.grid.units(note.fill_lots)*(env.maker_fee if maker else env.taker_fee)):
            return None
        sign = -note.side if maker else note.side
        if (note.source, sign, note.tick, note.fill_lots) not in prints:
            return None
        own = note.fill_lots
        if maker:
            passive = own
        else:
            key = note.source, sign
            matched[key] -= own
            if not matched[key]:
                del matched[key]
        if note.side*view.inventory*(1 if phase == 2 else -1) < 0:
            return None
    if notices:
        if notices[0].status == "live":
            posted = notices[0].remaining
            expected = ("live",) + ("maker_fill",)*bool(passive) + ("expired",)*(passive < posted)
            if (not posted or tuple(x.status for x in notices) != expected
                    or (passive and current.remaining != posted-passive)
                    or notices[-1].source != cutoff or notices[-1].remaining):
                return None
        elif len(notices) != 1 or notices[0].status != "taker_fill" or notices[0].remaining:
            return None
    q = env.grid.lot_count(abs(view.inventory))
    block = min(clip, 2)
    expected = block if phase == 2 else min(block, previous//per_lot)
    sent = notices[0].remaining if notices and notices[0].status == "live" else own
    if (matched != gross or passive > customer or sent != expected
            or (phase == 2 and own != q)
            or (phase == 4 and (own+q != block or own*per_lot > previous))):
        return None
    # The acquisition cutoff itself is excluded even after an immediate fill.
    return 2*n if phase == 2 else previous+customer-passive+2*n-own*per_lot


def policy(state, env, mode, *, clip=2, per_lot=4, concession=2):
    if (mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1
            or type(per_lot) is not int or not 1 <= per_lot <= 4 or not _finite(concession) or concession < 0):
        raise ValueError("invalid mode, block size, turnover requirement or price")
    law = env.customer_demand
    if not isinstance(law, fw.TurnoverSession):
        return ()
    if state is law:
        return partial(policy, clip=clip, per_lot=per_lot, concession=concession)
    stopped = None, ()
    if (not isinstance(state, fw.TurnoverView) or not isinstance(state.report, fw.PathObservation)
            or type(state.balance) is not int or state.balance < 0):
        return stopped
    view = state.report
    appointment = _phase(view, env)
    if appointment is None:
        return stopped
    phase, t, h = appointment
    image, book = view.image, view.image.touch
    step, mark = Decimal(str(env.grid.tick)), Decimal(str(image.perp_mark))
    difference = mark-(book.bid+Decimal("0.5"))*step
    if phase == 0:
        if view.inventory or state.balance or abs(difference) not in (2*step, 3*step):
            return stopped
        balance = 0
        side = 1 if difference > 0 else -1
        limit = mark-side*Decimal(str(concession))*step
        if side*(limit-(book.bid if side == 1 else book.ask)*step) < Decimal(str(env.maker_fee)):
            return balance, ()
        lots = min(clip, 2)
    else:
        if difference:
            return stopped
        if not view.inventory and not state.balance:
            return 0, ()
        q = env.grid.lot_count(abs(view.inventory))
        if q > 2 or env.grid.units(q) != abs(view.inventory):
            return stopped
        balance = _credit(view, env, appointment, state.balance, per_lot, mode, clip)
        if balance is None:
            return stopped
        if not q:
            return 0, ()
        lots = min(q, balance//per_lot)
        if not lots:
            return balance, ()
        side = -1 if view.inventory > 0 else 1
        limit = mark+side*(step/2+Decimal(str(env.taker_fee)))
    expiry = float(t+h)
    size = env.grid.units(lots)
    order = fw.mode_order(mode, side, limit, size, book, env.grid,
                          image.account.maker_fee, image.account.taker_fee, bool(phase), expiry)
    if order is None:
        return balance, ()
    return balance, (fw.QuoteIntent(side, limit, size, reduce_only=bool(phase), good_through=expiry),)


def additional_markets():
    return {name: fw.turnover_preset(name, large_probability=r) for name, r in (
        ("Small opening flow", 1/64), ("Variable opening flow", .25), ("Large opening flow", 63/64))}


def _moments(env, mode, clip=2):
    """Independent raw moments from conditional binomial expansions in §8, in tick-lots."""
    r, n = env.customer_demand.large_probability, min(clip, 2)
    b, t, c, J = env.maker_fee, env.taker_fee, env.new_cost, env.news_move
    raw, entered = np.zeros(4), 0.
    for d in (2, 3):
        post = mode == "maker" or d-2 < .5+t
        if d-2 < b-.5 or (post and mode == "taker"):
            continue
        hit = r if post else 1.
        entered += hit/2
        raw += (1-hit)/2*np.array([-c, c*c, -c**3, c**4])
        g = d+(.5-b if post else -.5-t)+(.5-b if mode == "maker" else -.5-t)
        for i, w in enumerate((.25, .5, .25)):
            a = env.informed_probability
            signed = .5-a-(1-a)*i/2
            reach = ((0, .25), (1, .25), (2, .5)) if mode == "maker" else ((2, 1.),)
            for u, p in reach:
                q = n-min(n, i, u)
                y = n*g-c*(1+(i > 0)+(q > 0))
                x = q*J
                for k in range(1, 5):
                    raw[k-1] += hit*w*p/2*(y**k+math.fsum(
                        math.comb(k,j)*y**(k-j)*x**j*(signed if j%2 else .5)
                        for j in range(1, k+1)))
    m, m2, m3, m4 = raw
    V = m2-m*m
    return (m, V, m3-3*m*m2+2*m**3, m4-4*m*m3+6*m*m*m2-3*m**4-3*V*V), entered


def _occupancy(r, mode):
    one, two = {"maker": (7*r/48, 23*r/48), "taker": (1/12, 5/24),
                "mixed": ((1+r)/12, 5/24+r/6)}[mode]
    return {-2: two/2, -1: one/2, 0: 1-one-two, 1: one/2, 2: two/2}


def _gamma(r, mode, n):
    return {"maker": 7*r/160, "taker": 1/16, "mixed": (1+r)/16}[mode]/(2*n-1)


def experiment(env, mode):
    law = env.customer_demand
    if isinstance(law, fw.TurnoverSession):
        model = fw.TurnoverRound(env.decision)
        states = model.states(env)
        r = law.large_probability
        options = dict(calendar_inventory=_occupancy(r, mode), inventory_extrema=2,
                       convexity_at=lambda h: dict(status="exact", beta=0.,
                                                   gamma=_gamma(r, mode, h/env.decision)),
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
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=(-.02, -.015, -.01, -.005, .005, .01, .015, .02),
                 paths=count, seed=190061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def _change(env, **changes):
    inputs = dict(large_probability=env.customer_demand.large_probability, move=env.news_move,
                  toxicity=env.informed_probability, slot=env.customer_demand.slot,
                  maker=env.maker_fee, taker=env.taker_fee, message=env.new_cost)
    bump = changes.pop("fee", 0.)
    return fw.turnover_preset(env.name, **{**inputs, **changes,
                                           "maker": env.maker_fee+bump, "taker": env.taker_fee+bump})


def _fee_limits(env, mode):
    """Report discontinuities separately from interior zeroes of each affine piece."""
    ends = {"maker": (3/8, 11/8), "mixed": (1/4, 3/8, 11/8), "taker": (1/4,)}[mode]
    pieces, lo = [], 0.
    for hi in ends:
        (y, *_), filled = _moments(_change(env, fee=hi), mode)
        left = y+4*filled*(hi-lo)
        root = hi+y/(4*filled)
        if lo < root <= hi:
            pieces.append(f"zero +{root:.8g}")
        pieces.append(f"({lo:g},{hi:g}] {left:.8g}→{y:.8g}")
        lo = hi
    return ", ".join(pieces)+", then idle"


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤3 groups, 12 slices, 3 notices, 1 order",
                 "Memory": "1 position, 1 lot balance, 1 ticket", "Offline cost": "0 s solve"}
    if not isinstance(env.customer_demand, fw.TurnoverSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    (m, V, *_), F = _moments(env, mode)
    A = env.decision
    if not (m > 0 and math.isclose(m, profile["edge"]*A, rel_tol=1e-10)
            and math.isclose(V, profile["variance"]*A, rel_tol=1e-10)):
        raise ArithmeticError("paid turnover service and conditional moments disagree")
    def mean(**kw):
        return _moments(_change(env, **kw), mode)[0][0]
    gain = m-mean(move=0.)
    loss = mean(toxicity=0.)-mean(toxicity=1.)
    a = env.informed_probability
    root = a+m/loss
    end = f"zero at {root:.8g}" if root <= 1 else f"zero outside [0,1] at {root:.8g}"
    m1 = _moments(env, mode, 1)[0][0]
    return {**resources,
            "Capacity": (f"1→2 Δμ={(m-m1)/A:.8g}/s, E⁻={2*(m-m1)/m:.8g}, "
                         "2→3 Δμ=E⁺=0, maximum at 2 lots"),
            "Volatility sensitivity": f"RMS E={gain/m:.8g}, μ(0)={(m-gain)/A:.8g}/s, no zero for J≥0",
            "Toxicity sensitivity": f"E={-a*loss/m:.8g}, {end}",
            "Flow sensitivity": "E=1, zero only at 0 visits/s",
            "Fee sensitivity": (f"E={-4*F*env.taker_fee/m:.8g}, slope {-4*F/A:.8g}/s, "
                                "m in tick-lots "+_fee_limits(env, mode)),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/12={m/(12*A):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}

def definitions():
    tables = {}
    for mode in fw.MODE_NAMES:
        roi = "Sum coefficients of H(z)ⁿ on the U/16 lattice, scale by C, use strict loss and split the ES05 atom."
        scaling = ("As n=T/A grows, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess +Θ(n⁻¹), "
                   "−log loss +Θ(Tι). Outer quantile offsets ±Θ(SD), median o(SD) about mean, "
                   "ES05 offset −Θ(SD). Idle 0 with standardized moments undefined.")
        gamma = {"maker": "7r/160", "taker": "1/16", "mixed": "(1+r)/16"}[mode]
        spread = {"maker": "+2F", "taker": "−2F", "mixed": "−1"}[mode]
        ratio = {"maker": "r", "taker": "1", "mixed": "1+r"}[mode]
        tables[mode] = {
            "Edge rate": ("mU/A with m from §8, F entry probability.",
                          "Signed Θ(D(a*−a)U/A), D=−∂m/∂a. Idle zero.", "exact"),
            "Sources of edge": ("Spread "+spread+", basis E[2d I], inventory mark B=E[QX], "
                                "fees −2E[I(f₀+f₁)], messages −cE[N]. Other channels zero. Scale U/A.",
                                "Spread signed Θ(F), basis +Θ(F), mark +Θ(FJ) locally, fees −Θ(F), "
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
            "Decision-horizon convexity": ("β=0, Γ=("+gamma+") z₀/tick.",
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

    def market(p):
        keys = ("fee", "move", "large_probability", "toxicity", "slot")
        return _change(markets[p["name"]], **{k: p[k] for k in keys if k in p})

    @lru_cache(None)
    def measured(e, mode, clip):
        model = fw.TurnoverRound(e.decision)
        return fw.compile_policy(model, model.states(e), e, mode, partial(policy, clip=clip))

    def live(p):
        return measured(market(p), p["mode"], p.get("clip", 2))

    def cash(p):
        return _moments(market(p), p["mode"], p.get("clip", 2))[0][p.get("j", 0)]

    def realized(p):
        k = live(p)
        return k.cumulants()[p.get("j", 0)]*market(p).decision

    @lru_cache(None)
    def calendar(e, mode):
        model = fw.TurnoverRound(e.decision)
        duration = dict.fromkeys(range(-2, 3), 0.)
        for outcome, w in e.customer_demand.outcomes(e):
            _, _, seconds, q = model.settle(e, mode, policy, *outcome)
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
    return {
        "cash": dict(points=changes, formula=cash, reference=realized),
        "cumulants": dict(points=[dict(p, j=j) for p in points for j in (1,2,3)],
                          formula=cash, reference=realized),
        "calendar": dict(points=[dict(p, q=q) for p in points for q in range(-2, 3)],
                         formula=lambda p: _occupancy(r(p), p["mode"])[p["q"]],
                         reference=lambda p: calendar(market(p), p["mode"])[p["q"]]),
        "clip": dict(points=[dict(p, clip=j) for p in points for j in (1,3)],
                     formula=cash, reference=realized),
        "frontier": dict(points=[dict(p, k=k, large_probability=x) for p in points[:3] for k in (1,2)
                                 for x in (.01, .03, .031, .35, .36, .55, .56, .99)],
                         formula=scaled, reference=lambda p: live(p).weight@live(p).gain**p["k"]),
        "curvature": dict(points=[dict(p, n=n) for p in points for n in (1,2,8)],
                          formula=lambda p: _gamma(r(p), p["mode"], p["n"]),
                          reference=lambda p: fw.joint_convexity(
                              live(p), p["n"]*market(p).decision, 0)["gamma"]),
        "shortfall": dict(points=[dict(points[0], large_probability=x) for x in (.95, .97, 63/64, 1.)],
                          formula=lambda p: (8955*r(p)-8576)/8192, reference=risk),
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
