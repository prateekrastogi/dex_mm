"""M14. Choose a side and a service time under an account-wide message allowance."""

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
    return {name: fw.quota_preset(name, narrow=a, reach=r) for name, a, r in (
        ("Frequent passive hits", .5, .875), ("Even passive odds", .5, .5),
        ("Rare dislocations", .0625, .125))}


def _send(env, mode, narrow, slot, dry, penalty, reach):
    """Charge one placement on a miss. Compare with the best use of the unspent slot."""
    num, law = fw._band_number, env.customer_demand
    tick = num(env.grid.tick)
    c, f = num(env.new_cost)/(tick*num(env.grid.lot)), num(env.maker_fee)/tick
    if narrow:
        b = (num(env.news_move)/tick*(num(env.informed_probability)-Fraction(1, 2))
             if penalty is None else num(penalty))
        passive = mode == "maker"
        r = (law.reach if reach is None else num(reach)) if passive else 1
        margin = 5-2*int(not passive)-b-2*f-c
        now, later = r*margin-c, r*(margin+1)-c
    elif mode == "taker":
        return False
    else:
        margin = 2-2*f-c
        now = Fraction(3, 10)*margin-c
        later = Fraction(2, 5)*margin-c
    if slot:
        return later > 0
    return now > max(0, (1-dry)*later)


def _confirmed(view, ticket, env, mode, t, h, lag, sign):
    """Reconcile the retained opening with the delivered inventory before reducing."""
    fill = fw.delivered_fill(view.last_fill, view.time, env)
    num, grid = fw._band_number, env.grid
    if (fill is None or not isinstance(ticket, fw.KnownOrder)
            or not isinstance(ticket.order, fw.Instruction) or not fw._integer(ticket.identifier)
            or ticket.identifier != fill.identifier or not fw._reported_number(ticket.submitted)
            or ticket.status != "pending" or ticket.cancel_due is not None
            or not fw._integer(ticket.remaining) or ticket.remaining != 1
            or not view.prior_marks or not fw._reported_number(view.prior_marks[-1])):
        return False
    order = ticket.order
    early = ticket.submitted == fw._add_units(float(t-7*h/4), lag)
    if not early and ticket.submitted != fw._add_units(float(t-3*h/4), lag):
        return False
    cutoff = float(t-(5 if early else 1)*h/4)
    due = env.effect_at(ticket.submitted)
    side = fill.side
    if (not all(map(fw._integer, (order.lots, order.side, order.limit, order.priority_rate)))
            or order.side != side or order.lots != 1 or order.limit != fill.tick or order.priority_rate
            or order.reduce_only is not False or order.expiry_clock != "time"
            or not fw._reported_number(order.good_through) or order.good_through != cutoff
            or num(view.inventory) != side*num(grid.lot)):
        return False
    tick = num(grid.tick)
    old = num(view.prior_marks[-1])/tick
    gain = side*(old-fill.tick)
    narrow = gain != 2
    post = mode == "maker" or mode == "mixed" and not narrow
    if (old % 1 or abs(num(view.image.perp_mark)/tick-old) not in
            (0, num(env.news_move)/tick if narrow else env.customer_demand.wide_ticks)
            or side != (sign if early or narrow else -sign)
            or order.kind != ("post_only" if post else "ioc")
            or narrow and gain != 6-int(early)-int(not post)
            or not narrow and not post):
        return False
    paid = float(num(grid.lot)*num(env.maker_fee))
    expected = fw.OrderNotice(cutoff if post else due, int(ticket.identifier),
                              "maker_fill" if post else "taker_fill", side, fill.tick, 1, 0, paid)
    batch = [] if early else [expected]
    if not early and post:
        batch.insert(0, fw.OrderNotice(due, int(ticket.identifier), "live", side, None, 0, 1))
    return (fw._same_receipt(fill, expected) and len(batch) == len(view.notices)
            and all(map(fw._same_receipt, view.notices, batch)))


def policy(state, env, mode, *, penalty=None, reach=None, forecast=None):
    """A reset renews admission. Only a reconciled actual fill permits a reduction."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if (penalty is not None and (not fw._band_input(penalty) or penalty < 0)
            or any(x is not None and (not fw._band_input(x) or not 0 <= x <= 1)
                   for x in (reach, forecast))):
        raise ValueError("invalid mark or customer forecast")
    law = env.customer_demand
    if not isinstance(law, fw.QuotaSession):
        return ()
    if state is law:
        return partial(policy, penalty=penalty, reach=reach, forecast=forecast)
    if not isinstance(state, fw.QuotaWindow):
        return ()
    view = state.report
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not all(map(fw._reported_number, (image.perp_mark, image.source,
            view.time, view.inventory, state.lag, image.account.margin_equity))) or state.lag < 0
            or not fw._integer(state.sign) or abs(int(state.sign)) != 1
            or not isinstance(view.notices, tuple) or not isinstance(view.prior_marks, tuple)):
        return ()
    account, num = image.account, fw._band_number
    t, h = num(image.source), num(law.slot)
    slot = int(t/h) % 4
    if (slot > 2 or t % h or account.message_slots != 1
            or num(account.message_reset) != t+(1 if slot == 1 else 2)*h
            or account.tier_eligible is not False or account.reward_eligible is not False
            or account.fee_until is not None or image.external_fifo is not True
            or not fw.fixed_share_fee(account.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(account.taker_fee, env.taker_fee)
            or fw._add_units(float(t+h/4), state.lag) != view.time
            or not law.in_window(image.source, view.time, env)
            or not law.supports_visit(image.source, phase=slot)
            or num(state.lag)+num(env.effect_delay) > h/2
            or slot == 0 and not law.supports_lag(env, state.lag, range(3), origin=float(t))):
        return ()
    book, levels = image.touch, image.best_two_levels()
    if (levels is None or any(len(rows) != 2 for rows in levels)
            or not all(map(fw._integer, (book.ask, book.bid, book.ask_lots, book.bid_lots)))
            or any(n != env.size_at_depth or at != rows[0][0]-s*i
                   for s, rows in zip((1, -1), levels) for i, (at, n) in enumerate(rows))):
        return ()
    tick = num(env.grid.tick)
    mark = num(image.perp_mark)/tick
    sign = int(state.sign)
    if mark % 1 or slot and state.dry is not None:
        return ()
    width = int(book.ask)-int(book.bid)
    mid = int(book.bid)+width//2
    if slot == 2:
        if (width != 2 or mid != mark or not view.inventory
                or not _confirmed(view, state.opening, env, mode, t, h, state.lag, sign)):
            return ()
        side = -int(view.last_fill.side)
        price = mid+side*int(view.last_fill.status == "taker_fill")
    else:
        if (state.opening is not None or view.inventory or view.notices
                or view.last_fill is not None and (fw.delivered_fill(view.last_fill, view.time, env) is None
                or num(view.last_fill.source) >= t-slot*h)
                or slot and (not view.prior_marks or not fw._reported_number(view.prior_marks[-1])
                             or num(view.prior_marks[-1]) != num(image.perp_mark))):
            return ()
        narrow = width == 2
        if (width not in (2, 6) or mark-mid != (sign*(5+slot) if narrow else 0)
                or not slot and (not fw._band_input(state.dry) or num(state.dry) not in law.forecasts)):
            return ()
        dry = None if slot else num(state.dry if forecast is None else forecast)
        if not _send(env, mode, narrow, slot, dry, penalty, reach):
            return ()
        side = sign if narrow or not slot else -sign
        price = mid+side*(int(mode != "maker") if narrow else -2)
    bound = tick*price+side*num(env.maker_fee)
    return (fw.QuoteIntent(side, bound, env.grid.lot, reduce_only=slot == 2,
                           good_through=float(t+3*h/4)),)


def _kernel(env, mode, algorithm=policy):
    model = fw.QuotaRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)



@lru_cache(maxsize=128)
def _statistics(env, mode, penalty=None, reach=None, forecast=None):
    """Independent entry-to-exit cash differences. Marginalize all unchosen customer marks."""
    law, num = env.customer_demand, fw._band_number
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    c, f = num(env.new_cost)/(tick*lot), num(env.maker_fee)/tick
    H = Fraction(1, 2)
    atoms = {}
    spread = fees = basis = mark = tickets = lots = narrow_lots = time = Fraction(0)
    sx2 = sx4 = syx2 = Fraction(0)
    for tight, a in ((True, law.narrow), (False, 1-law.narrow)):
        J = num(env.news_move)/tick if tight else law.wide_ticks
        bad = num(env.informed_probability) if tight else H
        bias = (J*(bad-H) if penalty is None else num(penalty)) if tight else 0
        take = mode == "taker" or mode == "mixed" and tight
        for dry in law.forecasts:
            forecast_dry = dry if forecast is None else num(forecast)
            # Alphabet of terminal cash outcomes for doing nothing, waiting, sending.
            choices = [(0, None, 0, 0, 0, 0)]
            for slot in (1, 0):
                p = (law.reach if tight else Fraction(3+slot, 10)) if not take else 1
                x = num(reach) if tight and not take and reach is not None else p
                midpoint = 5+slot if tight else 0
                concession = (0 if tight else 2) if not take else (-2 if tight else -4)
                gain = midpoint+concession-2*f-2*c
                conditional = x*(gain-bias)-(1-x)*c
                if conditional > 0:
                    score = (1-forecast_dry if slot else 1)*conditional
                    choices.append((score, slot, p, gain, midpoint, concession))
            # A surprise wet opening still gets a fresh decision even at predicted dryness one.
            _, slot, p, gain, mid, edge = max(choices, key=lambda choice: (choice[0], choice[1] == 1))
            attempt = (1-dry if slot else 1) if slot is not None else 0
            hit = attempt*p
            scale = a/2
            lots += scale*hit
            narrow_lots += scale*hit*tight
            time += scale*hit*(1 if slot else 2)/4
            spread += scale*hit*edge
            fees -= scale*hit*2*f
            basis += scale*hit*mid
            tickets -= scale*(hit+attempt)*c
            mark -= scale*hit*J*(bad-H)
            for z, prob in ((-1, bad/2), (0, H), (1, (1-bad)/2)):
                move = J*z
                x2 = move*move
                w = scale*prob
                sx2 += w*x2
                sx4 += w*x2*x2
                change = -move if not tight and slot else move
                for y, b in ((gain+change, hit), (-c, attempt-hit), (0, 1-attempt)):
                    if w*b:
                        atoms[y] = atoms.get(y, 0)+w*b
                        syx2 += w*b*y*x2
    m = sum(y*p for y, p in atoms.items())
    if sum(atoms.values()) != 1 or m != basis+spread+fees+mark+tickets:
        raise ArithmeticError("slot costs disagree with the direct round-trip cash sum")
    v, k3, m4 = (sum((y-m)**j*p for y, p in atoms.items()) for j in (2, 3, 4))
    gamma = 2*(syx2-m*sx2)*lot/(tick*(sx4-sx2*sx2)) if sx4 > sx2*sx2 else None
    return dict(cumulants=(m, v, k3, m4-3*v*v), occupancy=time, gamma=gamma, atoms=atoms,
                spread=spread, fees=fees, fair_value_basis=basis, inventory_mark=mark,
                messages=tickets, lots=lots, narrow_lots=narrow_lots)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.QuotaSession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.QuotaSession):
        model = fw.QuotaRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        occ = stats["occupancy"]
        calendar = {-env.grid.lot: float(occ/2), 0.: float(1-occ), env.grid.lot: float(occ/2)}
        options = dict(calendar_inventory=calendar, inventory_extrema=env.grid.lot,
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=524288,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat with the entire opening quota, before observing either book or forecast"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no paired quota opportunities or dated customer forecast"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        unit, count = 1., 64
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.04, -.03, -.02, -.01, .01, .02, .03, .04)),
                 paths=count, seed=1409027)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    num, law = fw._band_number, env.customer_demand
    tick = num(env.grid.tick)
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    b = num(env.news_move)/tick*(num(env.informed_probability)-Fraction(1, 2))
    r = law.reach if mode == "maker" else Fraction(1)
    return (6-b-2*int(mode != "maker")-c*(1+1/r))/2


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "2 sides, 2 dates, ≤1 instruction",
                 "Memory": "1 ticket, 1 forecast and a receipt batch", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.QuotaSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _statistics(env, mode)
    m, v, *_ = stats["cumulants"]
    A, unit = env.decision, env.grid.cash_unit
    if (not math.isclose(float(m)*unit/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)*unit**2/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("wallet moments disagree with the physical kernel")
    thin = fw.replace(env, customer_demand=fw.replace(law, reach=0))
    zero = _statistics(thin, mode, reach=law.reach)["cumulants"][0]
    L = stats["narrow_lots"]
    E = -L/(2*m)
    stop = 1-1/E
    if not (stop > 4 and m >= zero > 0):
        raise ArithmeticError("interventions outside the published parameter cells")
    return {**resources, "Capacity": "1 lot per ticket, next increment 0, E₁=0",
            "Volatility sensitivity": (f"E={float(E):.8g}, zero multiplier {float(stop):.8g}, "
                                       f"narrow ticks [{math.floor(4*stop)}, {math.ceil(4*stop)}]"),
            "Toxicity sensitivity": f"E={float(E):.8g}, positive through η=1, formal zero {float(stop/4):.8g}",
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
        e = fw.quota_preset(src.name, narrow=law.narrow, reach=p.get("r", law.reach),
                            adverse=p.get("adverse", .625), fee=p.get("fee", .125),
                            move=p.get("J", 4), wide_ticks=2*p.get("J", 4))
        return e, p["mode"], p.get("penalty"), p.get("reach"), p.get("forecast")

    @lru_cache(maxsize=None)
    def physical(e, mode, penalty, reach, forecast):
        rule = partial(policy, penalty=penalty, reach=reach, forecast=forecast)
        return _kernel(e, mode, rule)

    def coefficient(p):
        k = physical(*args(p))
        return k.cumulants()[p["j"]]*k.block_seconds

    def channel(p):
        k = physical(*args(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds

    def calendar(p):
        e, mode, *_ = args(p)
        model = fw.QuotaRound(e.decision)
        held = 0.
        for outcome, weight in e.customer_demand.outcomes(e):
            _, _, occupied, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched lots on a renewal")
            held += float(weight)*sum(t for q, t in occupied.items() if q)/e.decision
        return held

    def loss(p):
        return math.fsum(float(w)*math.exp(-.01*float(y)) for y, w in _statistics(*args(p))["atoms"].items())

    def risk(p):
        return physical(*args(p)).finite(args(p)[0].decision, -.01, initial=0)

    changes = [dict(p, **kw) for p in points for kw in (
        {"r": 0, "reach": float(markets[p["name"]].customer_demand.reach)},
        {"penalty": .5, "J": 8}, {"penalty": .5, "adverse": 1}, {"fee": .2})]
    changes += [dict(p, fee=2.5, forecast=1.) for p in points if p["mode"] == "maker"]
    fees = [dict(p, fee=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
            for p in points for step in (-.00001, .00001)]
    rivals = [dict(p, forecast=x) if x is not None else p for p in points if p["mode"] == "maker"
              for x in (None, 0., .25, 1.)]
    return {
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: _statistics(*args(p))[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, j=j) for p in points for j in range(4)],
                        formula=lambda p: _statistics(*args(p))["cumulants"][p["j"]], reference=coefficient),
        "calendar": dict(points=points, formula=lambda p: _statistics(*args(p))["occupancy"],
                         reference=calendar),
        "convexity": dict(points=points, formula=lambda p: _statistics(*args(p))["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*args(p)), args(p)[0].decision)["gamma"]),
        "changes": dict(points=[dict(p, j=0) for p in changes+fees],
                        formula=lambda p: _statistics(*args(p))["cumulants"][0], reference=coefficient),
        "preference": dict(points=rivals, formula=loss, reference=risk),
    }



def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        spread = {"maker": "Spread +Θ(F−L)", "taker": "Spread −Θ(L)",
                  "mixed": "Spread 2(F−2L), negative on frequent and even, positive on rare"}[mode]
        roi = ("Coefficients of H(x)ⁿ, index times U/(16C). Sum negative indices, invert CDF, "
               "split the last atom for signed ES.")
        scale = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess +Θ(n⁻¹). "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES05 gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A with m=B−bL from §8.", "Signed Θ((B−bL)U/A). Idle zero.", "exact"),
            "Sources of edge": ("E[I(D+g−2f+dJz)−c(M+I)] U/A.",
                                f"{spread}, basis +Θ(L), fees −Θ(fF), inventory mark −Θ(bL), "
                                "messages −Θ(c E[M+I]) in U per visit. Other flows and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].",
                              "Positive Θ(FU²/A) locally. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally. Idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", "Positive Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", "Positive Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary. Idle infinite.", "numeric"),
            "Tail class": ("At most two tickets, one lot and one bounded mark move.",
                           "Fixed-date extremes ±Θ(nU) over n visits. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2z₀ Cov(Y,Z²)/(τ Var(Z²)).",
                                            "Negative Θ(z₀/τ) locally. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Mass O/2 on each sign, 1−O flat. RMS z₀√O, relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("2m_init P₀z₀ with operating credit.",
                        "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E_d=d(m_{d+1}−m_d)/m_d on submitted size ceiling d.",
                         "Zero after one permitted lot. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Multiply both RMS moves by λ. E=−bL/m, λ*=B/(bL).",
                                       "Negative Θ(bL/m), break +Θ(B/(bL)) interpolated. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Narrow bias η. E=−bL/m, η*=2B/(JₙL).",
                                     "Negative Θ(bL/m), no feasible zero. Idle E undefined.", "exact"),
            "Flow sensitivity": ("Narrow customer probability r. E=1−m(0)/m at fixed forecast.",
                                 ("Positive Θ(ar/m)" if mode == "maker" else "Zero")+
                                 ", no break. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Common f. E=−2fF/m. Last active fee in §8.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v reduced. Retain min(u,1+⌊v/16⌋)/u.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable aligned rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Verify the statement and compare two opportunities.",
                               "Θ(1) at fixed depth.", "exact"),
            "Memory": ("One opening ticket and the delivered receipt and forecast.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Load the calendar and customer probabilities.",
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
