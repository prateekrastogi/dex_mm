"""M15. Choose the final eligible customer of a firm two-lot order."""

import argparse
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def additional_markets():
    return {name: fw.expiry_preset(name, far=a, early=r) for name, a, r in (
        ("Frequent early fills", .5, .75), ("Scarce early fills", .5, .0625),
        ("Occasional displacement", .25, .25))}


def _choice(env, mode, distance, u, belief, fixed, clip):
    """Return (immediate, extended), or decline. Forecast interventions keep actual fees."""
    num, law = fw._band_number, env.customer_demand
    tick = num(env.grid.tick)
    f = num(env.maker_fee)/tick
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    g = distance-2*f
    if mode == "taker" or mode == "mixed" and distance == 4:
        return (True, False) if clip*(g-2) > 2*c else None
    if belief is None:
        r = law.early
        J = num(env.news_move)/tick if distance == 4 else law.near_ticks
        b = J*num(env.informed_probability)
    else:
        r, far, near = belief
        b = far if distance == 4 else near
    early = (1+clip)*r/2
    short = early*g-c*(1+r)
    extra = ((clip-early)*(g-u*b)-(1-r)*c)/2
    extend = extra > 0 if fixed is None else fixed
    return (False, extend) if short+extend*extra > 0 else None


def _reconcile(state, env, mode, mid, t, h, belief, fixed, clip):
    """Verify the original signed instruction and every notice, including residual expiry."""
    view, ticket = state.report, state.opening
    grid, num = env.grid, fw._band_number
    if (not isinstance(ticket, fw.KnownOrder) or not isinstance(ticket.order, fw.Instruction)
            or not fw._integer(ticket.identifier) or ticket.identifier < 1
            or not fw._integer(ticket.remaining) or ticket.remaining != clip
            or ticket.status != "pending" or ticket.cancel_due is not None
            or not fw._reported_number(ticket.submitted)
            or ticket.submitted != fw._add_units(float(t-7*h/4), state.lag)
            or len(view.prior_marks) != 2 or not all(map(fw._reported_number, view.prior_marks))
            or num(view.prior_marks[0]) != num(view.prior_marks[1])):
        return None
    order = ticket.order
    if (not all(map(fw._integer, (order.lots, order.side, order.limit, order.priority_rate)))
            or order.lots != clip or order.priority_rate or order.reduce_only is not False
            or order.expiry_clock != "time" or not fw._reported_number(order.good_through)):
        return None
    q = num(view.inventory)/num(grid.lot)
    if q not in (-2, -1, 1, 2):
        return None
    side = 1 if q > 0 else -1
    take = order.kind == "ioc"
    tick = num(grid.tick)
    old = num(view.prior_marks[0])/tick
    d = side*(old-int(order.limit))+int(take)
    a, b = float(t-5*h/4), float(t-h/4)
    if (d not in (2, 4) or order.side != side or order.kind not in ("ioc", "post_only")
            or abs(mid-old) != (num(env.news_move)/tick if d == 4 else env.customer_demand.near_ticks)
            or order.good_through not in (a, b)
            or _choice(env, mode, d, num(state.forecast), belief, fixed, clip) != (take, order.good_through == b)):
        return None
    due, oid = env.effect_at(ticket.submitted), int(ticket.identifier)
    batch = view.notices
    if not 1 <= len(batch) <= 3:
        return None
    expected = [] if take else [fw.OrderNotice(due, oid, "live", side, None, 0, clip)]
    remaining = clip
    last = None
    for when in ((due,) if take else ((a, b) if order.good_through == b else (a,))):
        if not remaining or len(expected) == len(batch):
            break
        note = fw.delivered_fill(batch[len(expected)], view.time, env)
        if note is None or note.source != when:
            continue
        n = note.fill_lots
        if n > remaining or (take or when == b) and n != remaining:
            return None
        remaining -= n
        paid = float(n*num(grid.lot)*num(env.maker_fee))
        last = fw.OrderNotice(when, oid, "taker_fill" if take else "maker_fill",
                              side, int(order.limit), n, remaining, paid)
        expected.append(last)
    if remaining:
        expected.append(fw.OrderNotice(order.good_through, oid, "expired", side, None, 0, 0))
    if (not last or clip-remaining != abs(q) or len(expected) != len(batch)
            or not fw._same_receipt(view.last_fill, last)
            or not all(map(fw._same_receipt, batch, expected))):
        return None
    return -side, take, clip-remaining


def policy(state, env, mode, *, belief=None, fixed=None, clip=2):
    """Use only delivered information and keep the signed deadline through acknowledgement."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if not fw._integer(clip) or clip not in (1, 2):
        raise ValueError("expected one or two funded lots")
    clip = int(clip)
    if (fixed is not None and type(fixed) is not bool or belief is not None and
            (not isinstance(belief, tuple) or len(belief) != 3 or
             not all(fw._band_input(x) and x >= 0 for x in belief) or belief[0] > 1)):
        raise ValueError("invalid intervention on deadlines or forecasts")
    if belief is not None:
        belief = tuple(map(fw._band_number, belief))
    law = env.customer_demand
    if not isinstance(law, fw.ExpirySession):
        return ()
    if state is law:
        return partial(policy, belief=belief, fixed=fixed, clip=clip)
    if not isinstance(state, fw.ExpiryWindow):
        return ()
    view, num = state.report, fw._band_number
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not all(map(fw._reported_number, (image.perp_mark, image.source,
            view.time, view.inventory, state.lag, image.account.margin_equity))) or state.lag < 0
            or not fw._band_input(state.forecast) or num(state.forecast) not in law.forecasts
            or not isinstance(view.notices, tuple) or not isinstance(view.prior_marks, tuple)):
        return ()
    account = image.account
    t, h = num(image.source), num(law.slot)
    phase = int(t/h) % 4
    if (phase not in (0, 2) or t % h or account.message_slots != 4
            or num(account.message_reset) != t+h
            or account.tier_eligible is not False or account.reward_eligible is not False
            or account.fee_until is not None or image.external_fifo is not True
            or not fw.fixed_share_fee(account.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(account.taker_fee, env.taker_fee)
            or fw._add_units(float(t+h/4), state.lag) != view.time
            or not law.in_window(image.source, view.time, env)
            or not law.supports_visit(image.source, phase=phase)
            or not law.supports_lag(env, state.lag, (0, 2), origin=float(t-phase*h))):
        return ()
    book = image.touch
    if not all(map(fw._integer, (book.ask, book.bid, book.ask_lots, book.bid_lots))):
        return ()
    mid, levels = int(book.bid)+1, image.best_two_levels()
    if levels != tuple(tuple((mid+s*i, env.size_at_depth) for i in (1, 2)) for s in (-1, 1)):
        return ()
    tick = num(env.grid.tick)
    mark = num(image.perp_mark)/tick
    if phase == 0:
        if (state.opening is not None or view.inventory or view.notices
                or view.last_fill is not None and (fw.delivered_fill(view.last_fill, view.time, env) is None
                                                  or num(view.last_fill.source) >= t)
                or abs(mark-mid) not in (2, 4)):
            return ()
        side, lots = (1 if mark > mid else -1), clip
        action = _choice(env, mode, abs(mark-mid), num(state.forecast), belief, fixed, clip)
        if action is None:
            return ()
        take, extend = action
    else:
        if mark != mid:
            return ()
        action = _reconcile(state, env, mode, mid, t, h, belief, fixed, clip)
        if action is None:
            return ()
        side, take, lots = action
        extend = False
    price = mid+side*int(take)
    bound = tick*price+side*num(env.maker_fee)
    return (fw.QuoteIntent(side, bound, env.grid.units(lots), reduce_only=phase == 2,
                           good_through=float(t+3*h/4+extend*h)),)


def _kernel(env, mode, algorithm=policy):
    model = fw.ExpiryRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=128)
def _statistics(env, mode, belief=None, fixed=None, clip=2):
    """Independent terminal-lot law, marginalizing the second customer when ineligible."""
    num, law = fw._band_number, env.customer_demand
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    c, f = num(env.new_cost)/(tick*lot), num(env.maker_fee)/tick
    H = Fraction(1, 2)
    atoms = {}
    held = [Fraction(0)]*3
    spread = fees = basis = mark = tickets = lots = Fraction(0)
    sx2 = sx4 = syx2 = Fraction(0)
    for d, a in ((2, 1-law.far), (4, law.far)):
        J = num(env.news_move)/tick if d == 4 else law.near_ticks
        take = mode == "taker" or mode == "mixed" and d == 4
        sale = d-2*int(take)-2*f
        for u in law.forecasts:
            r = law.early if belief is None else num(belief[0])
            b = u*(J*num(env.informed_probability) if belief is None else num(belief[1 if d == 4 else 2]))
            if take:
                send, extend = clip*sale > 2*c, False
            else:
                # Price the full late transfer separately from a missed second arrival.
                first = sum(p*(min(k, clip)*sale-c) for k, p in ((1, r/2), (2, r/2)))
                second = clip*sale-c-b*((1-r)*clip+r*(clip-1)/2)
                extend = second > first if fixed is None else fixed
                send = (first+second)/2 > c if extend else first > c
            r = law.early
            early = ((clip*int(send), 1),) if take or not send else (
                (0, 1-r), (1, r/2), (clip, r/2))
            for k, p in early:
                branches = ((k, 1, 0),)
                if send and extend:
                    bias = u*num(env.informed_probability)
                    branches = ((clip, H, -bias), (k, H, bias))
                for n, w, direction in branches:
                    weight = a*p*w/2
                    held[k] += weight/4
                    held[n] += weight/4
                    unit = n*sale-c*(send+int(n > 0))
                    lots += weight*n
                    spread -= weight*n*2*int(take)
                    basis += weight*n*d
                    fees -= weight*n*2*f
                    mark += weight*n*J*direction
                    tickets -= weight*c*(send+int(n > 0))
                    sx2 += weight*J**2
                    sx4 += weight*J**4
                    for z in (-1, 1):
                        y = unit+n*J*z
                        prob = weight*(1+z*direction)/2
                        if prob:
                            atoms[y] = atoms.get(y, 0)+prob
                            syx2 += prob*y*J**2
    m = sum(y*p for y, p in atoms.items())
    if sum(atoms.values()) != 1 or m != basis+spread+fees+mark+tickets or sum(held) != H:
        raise ArithmeticError("terminal cash, holds or clock disagree")
    v, k3, m4 = (sum((y-m)**j*p for y, p in atoms.items()) for j in (2, 3, 4))
    gamma = 2*(syx2-m*sx2)*lot/(tick*(sx4-sx2*sx2)) if sx4 > sx2*sx2 else None
    return dict(cumulants=(m, v, k3, m4-3*v*v), one=held[1], two=held[2], gamma=gamma,
                atoms=atoms, spread=spread, fees=fees, fair_value_basis=basis, inventory_mark=mark,
                messages=tickets, lots=lots)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ExpirySession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.ExpirySession):
        model = fw.ExpiryRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        one, two = stats["one"], stats["two"]
        calendar = {0.: float(1-one-two)}
        for k, prob in ((1, one), (2, two)):
            if prob:
                for s in (-1, 1):
                    calendar[s*env.grid.units(k)] = float(prob/2)
        options = dict(calendar_inventory=calendar, inventory_extrema=env.grid.units(2),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=524288,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat before the book, orientation and late selection forecast"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no dated pair of customers and late selection forecast"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        unit, count = 1., 64
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
                 paths=count, seed=1509027)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    """Last profitable action across both books, both expiry dates and both forecasts."""
    law = env.customer_demand
    num = fw._band_number
    tick = num(env.grid.tick)
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    r = law.early
    k = 3*r/2
    bounds = []
    for d, J in ((2, law.near_ticks), (4, num(env.news_move)/tick)):
        if mode == "taker" or mode == "mixed" and d == 4:
            bounds.append((d-2-c)/2)
        else:
            b = J*num(env.informed_probability)*min(law.forecasts)
            if k:
                bounds.append((d-c*(1+r)/k)/2)
            bounds.append((d-((2-k)*b+c*(3+r))/(2+k))/2)
    return max(bounds)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "2 cutoffs, ≤3 opening notices, ≤1 order",
                 "Memory": "1 ticket, 1 forecast, 2 previous marks", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.ExpirySession):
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
    thin = fw.replace(env, customer_demand=fw.replace(law, early=0))
    single = _statistics(env, mode, clip=1)["cumulants"][0]
    zero = _statistics(thin, mode, belief=(law.early, Fraction(21, 4), 7))["cumulants"][0]
    E = stats["inventory_mark"]/m
    stop = 1-1/E if E else None
    if not (m >= zero > 0 and m > single > 0 and (not E or stop > Fraction(8, 7))):
        raise ArithmeticError("interventions outside the published parameter cells")
    vol = (f"E={float(E):.8g}, zero multiplier {float(stop):.8g}, common factors "
           f"[{math.floor(2*stop)/2:g}, {math.ceil(2*stop)/2:g}]") if E else "E=0, no zero"
    toxic = f"E={float(E):.8g}, positive through η=1, formal zero {float(stop*7/8):.8g}" if E else "E=0, no zero"
    return {**resources, "Capacity": (f"E₁={float(m/single-1):.8g}, second adds {float((m-single)*unit/A):.8g}/s, "
                                       "E₂=0, cap 2 lots"),
            "Volatility sensitivity": vol, "Toxicity sensitivity": toxic,
            "Flow sensitivity": f"E={float(1-zero/m):.8g}, μ(r=0)={float(zero*unit/A):.8g}/s, no zero",
            "Fee sensitivity": (f"E={float(-stats['lots']/(4*m)):.8g}, slope "
                                f"{float(-2*stats['lots']*unit/A):.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/16={float(m*unit/(16*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def args(p):
        src = markets[p["name"]]
        law = src.customer_demand
        e = fw.expiry_preset(src.name, far=law.far, early=p.get("r", law.early),
                             adverse=p.get("eta", .875), fee=p.get("fee", .125),
                             move=3*p.get("j", 2), near_ticks=4*p.get("j", 2))
        forecast = (law.early, Fraction(21, 4), 7) if p.get("frozen") else None
        return e, p["mode"], forecast, p.get("fixed"), p.get("clip", 2)

    @lru_cache(maxsize=None)
    def physical(e, mode, belief, fixed, clip):
        rule = partial(policy, belief=belief, fixed=fixed, clip=clip)
        return _kernel(e, mode, rule)

    def coefficient(p):
        k = physical(*args(p))
        return k.cumulants()[p["j_order"]]*k.block_seconds

    def channel(p):
        k = physical(*args(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds

    def calendar(p):
        e, mode, *_ = args(p)
        model = fw.ExpiryRound(e.decision)
        held = 0.
        for outcome, weight in e.customer_demand.outcomes(e):
            _, _, occupied, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched inventory on a renewal")
            held += float(weight)*sum(t for q, t in occupied.items() if abs(q) == p["size"])/e.decision
        return held

    def loss(p):
        return math.fsum(float(w)*math.exp(-.005*float(y)) for y, w in _statistics(*args(p))["atoms"].items())

    def risk(p):
        return physical(*args(p)).finite(args(p)[0].decision, -.005, initial=0)

    changes = [dict(p, **kw) for p in points for kw in (
        {"r": 0, "frozen": True}, {"j": 4, "frozen": True}, {"eta": 1, "frozen": True},
        {"clip": 1}, {"fee": .2})]
    changes += [dict(p, fee=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
                for p in points for step in (-.00001, .00001)]
    rivals = [dict(p, fixed=x) for p in points if p["mode"] == "maker" for x in (None, True, False)]
    return {
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: _statistics(*args(p))[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, j_order=j) for p in points for j in range(4)],
                        formula=lambda p: _statistics(*args(p))["cumulants"][p["j_order"]], reference=coefficient),
        "calendar": dict(points=[dict(p, size=i) for p in points for i in (1, 2)],
                         formula=lambda p: _statistics(*args(p))["one" if p["size"] == 1 else "two"],
                         reference=calendar),
        "convexity": dict(points=points, formula=lambda p: _statistics(*args(p))["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*args(p)), args(p)[0].decision)["gamma"]),
        "changes": dict(points=[dict(p, j_order=0) for p in changes],
                        formula=lambda p: _statistics(*args(p))["cumulants"][0], reference=coefficient),
        "preference": dict(points=rivals, formula=loss, reference=risk),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        take = mode == "taker"
        spread = "Spread zero" if mode == "maker" else "Spread −Θ(a)"
        mark = "zero" if take else "−Θ(B)"
        sensitivity = "Zero, no break" if take else "Negative Θ(B/m)"
        kurt = {"maker": "Positive on Scarce, negative elsewhere",
                "taker": "Positive on Occasional, negative elsewhere", "mixed": "Negative"}[mode]
        roi = ("Coefficients of H(x)ⁿ at cash indices j, ROI jU/(16C). Sum j<0, invert CDF "
               "and split the last atom for signed ES.")
        scale = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess signed Θ(n⁻¹) as T₄. "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES05 gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A with m=P−B from §8.", "Signed Θ((P−B)U/A). Idle zero.", "exact"),
            "Sources of edge": ("E[N(D−2j−2f+Jz)−c(I+1{N>0})] U/A.",
                                f"{spread}, basis +Θ(F), fees −Θ(fF), inventory mark {mark}, "
                                "messages −Θ(c E[I+1{N>0}]) in U per visit. Other flows and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].", "Positive Θ(FU²/A) locally. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally. Idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", "Positive Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", kurt+", Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary. Idle infinite.", "numeric"),
            "Tail class": ("Two tickets, ≤2 units and a bounded terminal jump.",
                           "Fixed-date extremes ±Θ(nU) over n visits. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2z₀(m₄−m₂)/(τ(J₄²−J₂²)).",
                                            "Negative Θ(z₀/τ) locally. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Mass Oᵢ/2 on each sign of i lots, rest flat. RMS z₀√(O₁+4O₂), relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("2m_init P₀z₀ with operating credit.",
                        "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E_d=d(m(d+1)−m(d))/m(d), cap two lots.",
                         "First +Θ(1), zero from two. Idle undefined.", "exact"),
            "Volatility sensitivity": ("Scale both jumps by λ. E=−B/m, λ*=P/B for B>0.",
                                       sensitivity+("." if take else ", break +Θ(P/B) by interpolation.")+
                                       " Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Vary η. E=−B/m, formal zero ηP/B for B>0.",
                                     sensitivity+", positive to η=1. Idle E undefined.", "exact"),
            "Flow sensitivity": ("Early arrival r at fixed forecast. E=1−m(0)/m.",
                                 ("Zero" if take else "Positive Θ(r/m) locally")+", no break. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Reprice both roles. E=−2fF/m, last fee in §8.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=x/y reduced. Retain min(x,1+⌊y/16⌋)/x.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable aligned rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check two dates and reconcile an opening.",
                               "Θ(1) at fixed depth.", "exact"),
            "Memory": ("Retain one ticket, forecast and receipt batch.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Load calendar and mark probabilities.",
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
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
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
