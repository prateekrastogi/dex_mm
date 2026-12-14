"""E20. Keep two lots available when the expected whole-order premium pays for them."""

import argparse
from decimal import Decimal
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def _appointment(v, env):
    """Accept only a fresh service image and a reconciled earlier ticket."""
    x = v.image
    if not isinstance(x, fw.MarketImage):
        return None
    law, a, book = env.customer_demand, x.account, x.touch
    if (v.orders != () or x.own_displayed != () or not isinstance(a, fw.PrivateAccountImage)
            or a.stopped or a.reward_eligible or a.tier_eligible or a.source != x.source
            or a.message_slots != 1 or not isinstance(book, fw.Touch)
            or (a.maker_fee, a.taker_fee) != (env.trading_fee("maker"), env.trading_fee("taker"))
            or not all(_finite(i) for i in (v.time, x.source, v.inventory, x.perp_mark))
            or not all(type(i) is int for i in (book.bid, book.ask, book.bid_lots, book.ask_lots))
            or (book.bid_lots, book.ask_lots) != (3, 3)
            or not isinstance(x.bids, tuple) or not x.bids or x.bids[0] != (book.bid, 3)
            or not isinstance(x.asks, tuple) or not x.asks or x.asks[0] != (book.ask, 3)):
        return None
    t, h = Decimal(str(x.source)), Decimal(str(law.slot))
    if (t < 0 or not float(t+h/4) <= v.time <= float(t+h-Decimal(str(env.effect_delay)))
            or env.effect_at(v.time) > float(t+h)
            or a.message_reset != float(t+h) or float(t+h/4) <= x.source):
        return None
    offset = t % (6*h)
    if offset not in (0, 2*h, 4*h) or not offset and not law.supports_visit(t):
        return None
    phase = int(offset/h)
    if book.ask-book.bid != (7 if phase == 2 else 1):
        return None
    q = env.grid.lot_count(abs(v.inventory))
    if q > 3 or env.grid.units(q) != abs(v.inventory):
        return None
    tick, mark = Decimal(str(env.grid.tick)), Decimal(str(x.perp_mark))
    mid = (book.bid+book.ask)*tick/2
    window = x.customer_window
    if phase == 4:
        if window is not None or mark != mid or not q:
            return None
        side = 1 if v.inventory > 0 else -1
    else:
        if (not isinstance(window, fw.CustomerWindow) or type(window.side) is not int
                or window.side not in (-1, 1) or window.announced != float(t-offset)
                or window.match_time != float(t-offset+3*h)
                or window.arrival_probability not in (law.low_probability, law.high_probability)):
            return None
        side = -window.side
        if (phase == 0 and (q or mark-mid != side*law.distance*tick)
                or phase == 2 and (mark != mid or q > 2 or side*v.inventory < 0)):
            return None
    return phase, t, h, mark, tick, side, q


def _settled(v, env, mode, appointment, n):
    phase, t, h, mark, tick, side, q = appointment
    notes, trades, last = v.notices, v.trades, v.last_fill
    if (not isinstance(notes, tuple) or len(notes) > 2 or v.scheduled_sweeps != ()
            or not isinstance(trades, tuple) or len(trades) > 2
            or not all(isinstance(u, fw.PublicTrade) for u in trades)
            or not all(isinstance(u, fw.OrderNotice) for u in notes)
            or last is not None and (not isinstance(last, fw.OrderNotice) or not _finite(last.source))):
        return False
    if not phase:
        return not notes and not trades and (last is None or last.source < t)

    # Receipts carry actual effect dates. Subtracting whole slots from this
    # callback would round a fractional timer lag at a different magnitude.
    delay = Decimal(str(env.observation_delay))+Decimal(str(env.effect_delay))
    end = float(t-h)
    law, grid = env.customer_demand, env.grid
    immediate = mode != "maker" and (law.distance-Decimal("1.375"))*tick >= Decimal(str(env.taker_fee))
    if phase == 4:
        marks = v.prior_marks
        if (not isinstance(marks, tuple) or not marks or not _finite(marks[-1])
                or abs(mark-Decimal(str(marks[-1]))) not in (0, Decimal(str(env.news_move)))):
            return False
        mark = Decimal(str(marks[-1]))
    outside = mark/tick-side*(law.distance+Decimal(".5"))
    if outside != int(outside):
        return False
    opening = int(outside)

    def fill(identifier, when, price, size, passive):
        fee = env.maker_fee if passive else env.taker_fee
        return fw.OrderNotice(when, identifier, "maker_fill" if passive else "taker_fill",
                              side, price, size, 0, grid.units(size)*fee)

    if notes:
        key = notes[0].identifier
        effect = notes[0].source
        if (type(key) is not int or key < 1 or not _finite(effect)
                or not float(t-2*h+delay) <= effect <= end):
            return False
    if phase == 2:
        if not trades:
            return False
        ordinary = trades[-1] if immediate else trades[0]
        if ordinary.lots not in (1, 3) or ordinary != (end, -side, opening, ordinary.lots):
            return False
        if not n:
            return (not notes and not q and len(trades) == 1
                    and (last is None or last.source < t-2*h))
        if not notes:
            return False
        if immediate:
            own = fill(key, effect, opening+side, n, False)
            return (q == n and last == own and notes == (own,)
                    and trades == ((own.source, side, own.tick, n), ordinary))
        price, sent, filled = opening, n, q
    else:
        price, sent = int(mark/tick-side*Decimal("3.5")), 2
        filled = 2 if trades else 0
        if not filled:
            # A prior opening must explain every lot on a late miss.
            if (q > 2 or last is None or not float(t-4*h+delay) <= last.source <= float(t-3*h)
                    or last != fill(last.identifier, last.source if immediate else float(t-3*h),
                                    opening+side*int(immediate), q, not immediate)):
                return False
            if not notes:
                return True
        if not notes or mode == "taker" or q-filled not in (0, 1):
            return False

    live = fw.OrderNotice(effect, key, "live", side, None, 0, sent)
    if filled:
        own = fill(key, end, price, sent, True)
        return (filled == sent and last == own and notes == (live, own)
                and trades == ((end, -side, price, 3), (end, -side, price, sent)))
    expired = fw.OrderNotice(end, key, "expired", side, None, 0, 0)
    return (notes == (live, expired) and (phase == 4 or
            (trades == ((end, -side, price, 1),) and (last is None or last.source < t-2*h))))


def _allocation(env, mode, probability, clip, forecast):
    """Compare the three early sizes and keep both possible later decisions."""
    law = env.customer_demand
    tick = Decimal(str(env.grid.tick))
    m, f = (Decimal(str(x))/tick for x in (env.maker_fee, env.taker_fee))
    cost = Decimal(str(env.new_cost))/(tick*Decimal(str(env.grid.lot)))
    p = Decimal(str(probability))
    post, take = Decimal(".5")-m, -Decimal(".5")-f
    exit_value = Decimal(str(forecast))+(post if mode == "maker" else take)
    late = 3+post+exit_value
    eligible = mode != "taker" and clip >= 2 and post >= 0
    extra = 2*p*late-cost if eligible else Decimal(0)
    flat = max(Decimal(0), extra-p*cost)
    immediate = mode != "maker" and law.distance+take >= Decimal(".875")
    n = 0
    if immediate or (mode != "taker" and law.distance+post >= Decimal(".875")):
        g = law.distance+(take if immediate else post)+exit_value
        w = Decimal(1) if immediate else Decimal(str(law.regular))
        # Increment relative to skipping. A miss retains the flat continuation.
        one = w*(g-cost+max(0, extra)-flat)-cost
        two = w*(2*g-cost-flat)-cost
        if one > 0:
            n = 1
        if clip >= 2 and two > max(0, one):
            n = 2
    return n, flat > 0, extra > 0


def policy(state, env, mode, *, clip=2, forecast=-5/32):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1 or not _finite(forecast):
        raise ValueError("invalid role, acquisition clip or signed mark forecast")
    law = env.customer_demand
    if not isinstance(law, fw.CapacitySession) or not 0 <= env.maker_fee <= env.taker_fee:
        return ()
    if state is law:
        return partial(policy, clip=clip, forecast=forecast)
    if not isinstance(state, fw.PathObservation):
        return ()
    appointment = _appointment(state, env)
    if appointment is None:
        return ()
    phase, t, h, mark, tick, side, q = appointment
    n = 0
    if phase != 4:
        n, flat, occupied = _allocation(env, mode, state.image.customer_window.arrival_probability, clip, forecast)
    if not _settled(state, env, mode, appointment, n):
        return ()
    x = state.image
    if phase == 4:
        side = -side
        lots = q
        limit = mark+side*(tick/2+Decimal(str(env.taker_fee)))
    else:
        if not phase:
            lots = n
            limit = mark-side*Decimal(".875")*tick
        else:
            if q > 1 or not (occupied if q else flat):
                return ()
            lots = 2
            limit = mark-side*3*tick
    if not lots:
        return ()
    expiry, size = float(t+h), env.grid.units(lots)
    order = fw.mode_order(mode, side, limit, size, x.touch, env.grid, x.account.maker_fee,
                          x.account.taker_fee, phase == 4, expiry)
    if order is None:
        return ()
    return (fw.QuoteIntent(side, limit, size, reduce_only=phase == 4, good_through=expiry),)


def additional_markets():
    return {name: fw.capacity_preset(name, distance=d, regular=r, high=b)
            for name, d, r, b in (("Frequent early sweeps", 2, 63/64, 15/16),
                                  ("Rare early sweeps", 3, 1/32, 3/8),
                                  ("Wide early concession", 4, 1/8, 5/8))}


def _moments(env, mode, clip=2):
    """Independent maximization over contingent plans in tick-lots on the unit grid."""
    law = env.customer_demand
    d, r = law.distance, law.regular
    c, m, t = env.new_cost, env.maker_fee, env.taker_fee
    take = mode != "maker" and d >= 1.375+t
    early = d+(-.5-t if take else .5-m)
    close = .5-m if mode == "maker" else -.5-t
    late = 3.5-m
    limit = min(clip, 2) if take or (mode != "taker" and early >= .875) else 0
    allow = mode != "taker" and clip >= 2 and late >= 3
    raw = np.zeros(4)
    mean_quantity = 0.
    for p in (law.low_probability, law.high_probability):
        best = -math.inf
        for n in range(limit+1):
            w = float(take or r) if n else 0.
            for flat in range(1+int(allow)):
                for full in range(1+int(allow and n == 1)):
                    plan = []
                    for y, prob in ((0, 1-w), (n, w)):
                        send = full if y else flat
                        for z, weight in ((0, 1-send*p), (2, send*p)):
                            q = y+z
                            base = y*early+z*late+q*close-c*((n > 0)+send+(q > 0))
                            plan.append((base, q, prob*weight))
                    value = math.fsum((u-5*q/32)*v for u, q, v in plan)
                    if value > best:
                        selected, best = plan, value
        for u, q, v in selected:
            mean_quantity += v*q/2
            B = q*env.news_move
            for k in range(1, 5):
                raw[k-1] += v/2*(u**k+math.fsum(
                    math.comb(k, j)*u**(k-j)*B**j*(.5-env.informed_probability if j%2 else .5)
                    for j in range(1, k+1)))
    m1, m2, m3, m4 = raw
    V = m2-m1*m1
    return (m1, V, m3-3*m1*m2+2*m1**3,
            m4-4*m1*m3+6*m1*m1*m2-3*m1**4-3*V*V), mean_quantity


def _occupancy(law, mode):
    b, r, i = law.high_probability, law.regular, int(law.distance == 2)
    t = (1-r)*(b+law.low_probability)/2
    a, c, d = {"maker": (i*r*(2-b)/6, ((2-i)*r+t)/3, i*r*b/6),
               "taker": (0., 2/3, 0.), "mixed": (1/3-b/8, 1/3, b/8)}[mode]
    return {-3: d/2, -2: c/2, -1: a/2, 0: 1-a-c-d, 1: a/2, 2: c/2, 3: d/2}


def _gamma(env, mode, n):
    return -_moments(env, mode)[1]/(40*(2*n-1))


def experiment(env, mode):
    law = env.customer_demand
    if isinstance(law, fw.CapacitySession):
        model = fw.CapacityRound(env.decision)
        states = model.states(env)
        calendar = {q: p for q, p in _occupancy(law, mode).items() if p}
        bound = max(calendar)
        options = dict(calendar_inventory=calendar, inventory_extrema=bound,
                       convexity_at=lambda h: dict(status="exact", beta=0.,
                                                   gamma=_gamma(env, mode, h/env.decision)),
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
    limit = env.grid.units(3)
    capital = fw.position_capital("perpetual", -limit, limit, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=(-.02, -.015, -.01, -.005, .005, .01, .015, .02),
                 paths=count, seed=200061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def _change(env, **changes):
    law = env.customer_demand
    inputs = dict(distance=law.distance, regular=law.regular, low=law.low_probability,
                  high=law.high_probability, move=env.news_move, toxicity=env.informed_probability,
                  slot=law.slot, message=env.new_cost)
    bump = changes.pop("fee", 0.)
    return fw.capacity_preset(env.name, **{**inputs, **changes,
                                           "maker": env.maker_fee+bump, "taker": env.taker_fee+bump})


def _fee_threshold(env, mode):
    d, r = env.customer_demand.distance, env.customer_demand.regular
    stop = d/2-55/64
    if mode == "maker":
        stop = d/2+(18-1/r)/64
    elif mode == "mixed" and d == 2:
        stop = d/2-(18+1/r)/64
    weight = r if mode == "maker" or mode == "mixed" and d == 2 else 1
    return stop, 4*weight


def _fee_break(env, mode):
    d = env.customer_demand.distance
    stop, slope = _fee_threshold(env, mode)
    steps = ""
    if mode != "taker":
        above = slope*(stop-3/8)
        at = _moments(_change(env, fee=3/8), mode)[0][0]
        steps = f"at +3/8 m={at:.8g}→{above:.8g} on right, "
        if mode == "mixed" and d == 2:
            steps = "clip changes at +25/448, +57/512, +71/512, "+steps
    return steps+f"idle from +{stop:.8g} ticks"


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤3 sizes, 2 notices, 3 slices, 1 order",
                 "Memory": "1 position, 1 ticket, public window in snapshot", "Offline cost": "0 s solve"}
    if not isinstance(env.customer_demand, fw.CapacitySession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    (m, V, *_), Q = _moments(env, mode)
    A = env.decision
    if not (m > 0 and math.isclose(m, profile["edge"]*A, rel_tol=1e-10)
            and math.isclose(V, profile["variance"]*A, rel_tol=1e-10)):
        raise ArithmeticError("whole-order cash and conditional moments disagree")
    a, J = env.informed_probability, env.news_move
    m1 = _moments(env, mode, 1)[0][0]
    mark = Q*J*(.5-a)
    j = J*(1-m/mark)
    root = a+m/(J*Q)
    end = f"zero at {root:.8g}" if root <= 1 else f"zero beyond [0,1] at {root:.8g}"
    return {**resources,
            "Capacity": (f"1→2 Δμ={(m-m1)/A:.8g}/s, E⁻={2*(m-m1)/m:.8g}, "
                         "2→3 Δμ=E⁺=0, maximum at 2 lots"),
            "Volatility sensitivity": (f"RMS E={mark/m:.8g}, zero at J={j:.8g} ticks, "
                                       f"first nonpositive integer {math.ceil(j)}"),
            "Toxicity sensitivity": f"E={-a*J*Q/m:.8g}, {end}",
            "Flow sensitivity": "E=1, zero only at 0 visits/s",
            "Fee sensitivity": (f"E={-2*Q*env.taker_fee/m:.8g}, slope {-2*Q/A:.8g}/s, "
                                +_fee_break(env, mode)),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/12={m/(12*A):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def definitions():
    tables = {}
    for mode in fw.MODE_NAMES:
        roi = ("Use H(z)ⁿ with ROI lattice U/(16C), strict loss and fractional ES05.")
        signs = {"maker": "−,+,+", "taker": "−,−,−", "mixed": "−,+,−"}[mode]
        scaling = ("As n=T/A grows, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), "
                   "excess ("+signs+") Θ(n⁻¹), −log loss +Θ(Tι). Outer quantile offsets ±Θ(SD), "
                   "median o(SD) about mean, ES05 offset −Θ(SD). Idle zero, standardized moments undefined.")
        spread = {"maker": "E[y+4z]", "taker": "−E[y]", "mixed": "E[3z−y]"}[mode]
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
            "Interval sensitivity": ("For Δ/A=u/v reduced multiply μ by min(u,1+⌊v/12⌋)/u.",
                                     "Discontinuous drop −Θ(mU/A) beside A. Idle zero.", "exact"),
            "Latency class": ("Supremum of profitable rational timers through 300 s.",
                              "Minutes, positive Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check ticket and compare up to three clip values.",
                               "Θ(1) on the bounded service.", "exact"),
            "Memory": ("Use confirmed holdings, one commitment and the delivered class.",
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

    def market(p):
        keys = ("fee", "move", "regular", "low", "high", "toxicity", "slot")
        return _change(markets[p["name"]], **{k: p[k] for k in keys if k in p})

    @lru_cache(None)
    def measured(e, mode, clip):
        model = fw.CapacityRound(e.decision)
        return fw.compile_policy(model, model.states(e), e, mode, partial(policy, clip=clip))

    def live(p):
        return measured(market(p), p["mode"], p.get("clip", 2))

    def cash(p):
        return _moments(market(p), p["mode"], p.get("clip", 2))[0][p.get("j", 0)]

    def realized(p):
        return live(p).cumulants()[p.get("j", 0)]*market(p).decision

    @lru_cache(None)
    def calendar(e, mode):
        model = fw.CapacityRound(e.decision)
        duration = dict.fromkeys(range(-3, 4), 0.)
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

    def fee_stop(p):
        stop, slope = _fee_threshold(market(p), p["mode"])
        return slope*max(0, stop-p["fee"])

    changes = [dict(p, **change) for p in points for change in (
        {}, {"toxicity": 0.}, {"toxicity": .5}, {"toxicity": 1.},
        {"move": 0.}, {"move": 8.}, {"move": 125.}, {"slot": 8.}, {"slot": 24.},
        *({"fee": b} for b in (-.125, .0625, 57/512, 71/512, .25, 3/8, 3/8+1/1024, .5, 1.5)))]
    stops = []
    for p in points:
        stop, _ = _fee_threshold(market(p), p["mode"])
        stops.extend(dict(p, fee=stop+b) for b in (-1/32, -1/64, 1/64))
    return {
        "cash": dict(points=changes, formula=cash, reference=realized),
        "cumulants": dict(points=[dict(p, j=j) for p in points for j in (1, 2, 3)],
                          formula=cash, reference=realized),
        "calendar": dict(points=[dict(p, q=q) for p in points for q in range(-3, 4)],
                         formula=lambda p: _occupancy(market(p).customer_demand, p["mode"])[p["q"]],
                         reference=lambda p: calendar(market(p), p["mode"])[p["q"]]),
        "clip": dict(points=[dict(p, clip=j) for p in points for j in (1, 3)],
                     formula=cash, reference=realized),
        "curvature": dict(points=[dict(p, n=n) for p in points for n in (1, 2, 8)],
                          formula=lambda p: _gamma(market(p), p["mode"], p["n"]),
                          reference=lambda p: fw.joint_convexity(
                              live(p), p["n"]*market(p).decision, 0)["gamma"]),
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
