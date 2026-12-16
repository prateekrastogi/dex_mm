"""M18. Value a firm lot through the competitive supply it displaces."""

import argparse
from fractions import Fraction
from functools import lru_cache, partial
import gc
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


SKIP, POST, IOC = -1, 0, 1


def additional_markets():
    return {n: fw.refill_preset(n, far=a, early=t, message=c, move=j)
            for n, a, t, c, j in (("Scarce sweeps", .125, 1/128, 3/16, 5),
                                   ("Fast news", .125, 1/16, 1/8, 7),
                                   ("Costly retry", .875, 1/4, 5/8, 2))}


def _terms(env):
    num = fw._band_number
    tick = num(env.grid.tick)
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    f = num(env.maker_fee)/tick
    loss = num(env.news_move)*num(env.informed_probability)/(2*tick)
    return c, f, (env.customer_demand.early, loss)


@lru_cache(maxsize=128)
def _plan(mode, d, response, c, f, forecast):
    t, loss = forecast
    gross = d-2*(f+c)-loss-int(mode == "taker")
    cross = gross-1
    late = []
    for rival in (0, 1):
        if not rival and mode != "taker" and gross > 0:
            late.append((gross, POST))
        elif mode != "maker" and cross > 0:
            late.append((cross, IOC))
        else:
            late.append((0, SKIP))

    def continuation(n):
        r = response.probability(n, exact=True)
        return (1-t)*((1-r)*late[0][0]+r*late[1][0])

    value, action = continuation(2), SKIP
    post = t*gross+continuation(3)-(1-t)*c
    if mode != "taker" and post > value:
        value, action = post, POST
    if mode != "maker" and cross > value:
        value, action = cross, IOC
    return action, late[0][1], late[1][1]


@lru_cache(maxsize=64)
def _actions(env, mode, d, strong, forecast):
    c, f, natural = _terms(env)
    return _plan(mode, d, env.customer_demand.responses[strong], c, f,
                 natural if forecast is None else forecast)


@lru_cache(maxsize=16, typed=True)
def _dates(env, origin, lag):
    law = env.customer_demand
    if (not law.supports_visit(float(origin))
            or not law.supports_lag(env, lag, (0, 1, 2), origin=float(origin))):
        return ()
    h = fw._band_number(law.slot)
    return tuple((fw._add_units(float(origin+(4*i+1)*h/4), lag),
                  float(origin+(4*i+3)*h/4), origin+(i+1)*h) for i in range(3))


def _prior_order(ticket, side, price, role, date):
    if (not isinstance(ticket, fw.KnownOrder) or not isinstance(ticket.order, fw.Instruction)
            or not fw._integer(ticket.identifier) or ticket.identifier <= 0
            or not fw._integer(ticket.remaining) or ticket.remaining != 1
            or not fw._reported_number(ticket.submitted) or ticket.submitted != date[0]
            or ticket.status != "pending" or ticket.cancel_due is not None):
        return False
    o = ticket.order
    return (all(map(fw._integer, (o.side, o.lots, o.limit, o.priority_rate))) and o.lots == 1
            and o.side == side and o.reduce_only is False and o.expiry_clock == "time"
            and not o.priority_rate and o.kind == ("ioc" if role else "post_only")
            and fw._reported_number(o.good_through) and o.good_through == date[1]
            and int(o.limit) == price)


def _matched(actual, expected):
    return len(actual) == len(expected) and all(map(fw._same_receipt, actual, expected))


def _miss(state, env, dates, price, depth, first):
    """A retry requires an untouched customer and a reconciled flat account."""
    view, old, side = state.report, state.previous, int(state.side)
    if view.trades or view.inventory or state.early or first == IOC:
        return False
    due, cutoff = env.effect_at(dates[0][0]), dates[0][1]
    events = []
    if first == POST:
        if not _prior_order(old, side, price, POST, dates[0]):
            return False
        oid = int(old.identifier)
        if not _matched(view.notices, (fw.OrderNotice(due, oid, "live", side, None, 0, 1),
                                       fw.OrderNotice(cutoff, oid, "expired", side, None, 0, 0))):
            return False
        events.append(fw.PublicBookEvent(due, "add", side, price, 1))
    elif old is not None or view.notices:
        return False
    if view.last_fill is not None:
        past = fw.delivered_fill(view.last_fill, view.time, env)
        if (past is None or past.source >= dates[0][2]-fw._band_number(env.customer_demand.slot)
                or old is not None and past.identifier >= int(old.identifier)):
            return False
    if depth == 2:
        events.append(fw.PublicBookEvent(cutoff, "add", side, price, 1))
    if first == POST:
        events.append(fw.PublicBookEvent(cutoff, "cancel", side, price, 1))
    return _matched(view.book_events, events)


def _entry(state, env, dates, mode, forecast, mark):
    """Identify the opening from the actual ticket, its dated fill and the two earlier marks."""
    view, old, side = state.report, state.previous, int(state.side)
    num = fw._band_number
    if (not isinstance(old, fw.KnownOrder) or not isinstance(old.order, fw.Instruction)
            or not fw._integer(old.order.limit) or not fw._reported_number(old.submitted)
            or len(view.prior_marks) != 2 or not all(map(fw._reported_number, view.prior_marks))
            or num(view.prior_marks[0]) != num(view.prior_marks[1])):
        return False
    prior = num(view.prior_marks[0])/num(env.grid.tick)
    if prior.denominator != 1 or abs(mark-prior)*num(env.grid.tick) not in (0, num(env.news_move)):
        return False
    role = int(old.order.kind == "ioc")
    price = int(old.order.limit)
    d = side*(int(prior)-price)+role
    i = int(old.submitted != dates[0][0])
    if d not in (2, 5) or not _prior_order(old, side, price, role, dates[i]):
        return False
    first, clear, blocked = _actions(env, mode, d, int(state.strong), forecast)
    if not i:
        if first != role or role == POST and not state.early:
            return False
    elif state.early or first == IOC or role not in (clear, blocked):
        return False
    due, expiry, oid = env.effect_at(dates[i][0]), dates[i][1], int(old.identifier)
    fee = float(num(env.grid.lot)*num(env.maker_fee))
    fill = fw.OrderNotice(due if role else expiry, oid, "taker_fill" if role else "maker_fill",
                          side, price, 1, 0, fee)
    if not fw._same_receipt(view.last_fill, fill):
        return False
    if not i:
        return not view.notices
    notices = (fill,) if role else (fw.OrderNotice(due, oid, "live", side, None, 0, 1), fill)
    return _matched(view.notices, notices)


def policy(state, env, mode, *, forecast=None):
    if mode not in fw.MODE_NAMES:
        raise ValueError("invalid order mode")
    law, num = env.customer_demand, fw._band_number
    if not isinstance(law, fw.RefillSession):
        return ()
    if forecast is not None:
        if (not isinstance(forecast, tuple) or len(forecast) != 2 or not all(map(fw._band_input, forecast))
                or not 0 <= forecast[0] <= 1 or forecast[1] < 0):
            raise ValueError("invalid customer or adverse jump forecast")
        forecast = tuple(map(num, forecast))
    if state is law:
        return partial(policy, forecast=forecast)
    if (not isinstance(state, fw.RefillWindow) or not fw._integer(state.side)
            or state.side not in (-1, 1) or not fw._integer(state.strong) or state.strong not in (0, 1)):
        return ()
    view, side = state.report, int(state.side)
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not all(isinstance(x, tuple) for x in (view.prior_marks, view.notices, view.trades, view.book_events))
            or not all(map(fw._reported_number, (image.perp_mark, image.source, view.time, state.lag,
                                                 view.inventory, image.account.margin_equity)))):
        return ()
    h, tick = num(law.slot), num(env.grid.tick)
    slot = num(image.source)/h
    mark = num(image.perp_mark)/tick
    if slot.denominator != 1 or mark.denominator != 1:
        return ()
    i, mark = int(slot)%4, int(mark)
    if (i == 3 or bool(view.inventory) != (i == 2)
            or i and (not fw._integer(state.early) or state.early not in (0, 1))
            or i == 1 and state.early):
        return ()
    dates = _dates(env, (int(slot)-i)*h, state.lag)
    acc = image.account
    if (not dates or dates[i][0] != view.time or acc.message_slots != 4
            or num(acc.message_reset) != dates[i][2] or image.external_fifo is not True
            or acc.tier_eligible is not False or acc.reward_eligible is not False
            or acc.fee_until is not None or not fw.fixed_share_fee(acc.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(acc.taker_fee, env.taker_fee)):
        return ()
    levels = image.best_two_levels()
    if not levels or not all(len(x) == 2 for x in levels):
        return ()
    if i == 2:
        if (num(view.inventory) != side*num(env.grid.lot)
                or levels != tuple(((mark-s, 6), (mark-2*s, 6)) for s in (1, -1))
                or not _entry(state, env, dates, mode, forecast, mark)):
            return ()
        price = mark
        side = -side
        action = IOC if mode == "taker" else POST
    else:
        own, opposite = levels if side == 1 else levels[::-1]
        price, depth = own[0]
        d = side*(mark-price)
        if (d not in (2, 5) or depth not in (1, 2) or own[1] != (price-side, 1)
                or opposite != ((price+side, 6), (price+2*side, 6))):
            return ()
        first, clear, blocked = _actions(env, mode, d, int(state.strong), forecast)
        if not i:
            if (depth != 1 or state.early is not None or state.previous is not None or view.notices
                    or view.last_fill is not None and (fw.delivered_fill(view.last_fill, view.time, env) is None
                                                      or num(view.last_fill.source) >= num(image.source))):
                return ()
            action = first
        else:
            if (not view.prior_marks or not fw._reported_number(view.prior_marks[-1])
                    or num(view.prior_marks[-1]) != mark*tick or not _miss(state, env, dates, price, depth, first)):
                return ()
            action = blocked if depth == 2 else clear
    if action == SKIP:
        return ()
    reservation = (price+side*action)*tick+side*num(env.maker_fee)
    return (fw.QuoteIntent(side, reservation, env.grid.lot, reduce_only=i == 2, good_through=dates[i][1]),)


def _kernel(env, mode, algorithm=policy):
    model = fw.RefillRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=128)
def _statistics(env, mode, forecast=None):
    """Independent distribution from early completion and the two possible retry queues."""
    law, num = env.customer_demand, fw._band_number
    c, f, (_, loss) = _terms(env)
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    J, eta = num(env.news_move)/tick, num(env.informed_probability)
    t, exit_ioc = law.early, int(mode == "taker")
    lead = Fraction(1, 2)-num(env.effect_delay)/num(law.slot)
    atoms = {}
    tickets = basis = crossed = filled = occupied = Fraction(0)
    for d, mass in ((2, 1-law.far), (5, law.far)):
        for strong, weight in ((0, 1-law.strong), (1, law.strong)):
            first, clear, blocked = _actions(env, mode, d, strong, forecast)
            r = law.responses[strong].probability(2+int(first == POST), exact=True)
            opened = 1 if first == IOC else t*int(first == POST)
            retry = (1-t)*int(first != IOC)
            extra = int(first == POST)
            branches = ((opened, first, 0, 0), (retry*(1-r), clear, 1, extra),
                        (retry*r, blocked, 1, extra), (1-opened-retry, SKIP, 0, 0))
            for chance, action, i, missed in branches:
                w = mass*weight*chance
                if not w:
                    continue
                tickets += w*missed
                if action == SKIP:
                    atoms[-c*missed] = atoms.get(-c*missed, 0)+w
                    continue
                filled += w
                tickets += 2*w
                basis += w*(d-Fraction(1, 2))
                crossed += w*(action+exit_ioc)
                occupied += w*(2-i+(action-exit_ioc)*lead)/4
                gain = d-action-exit_ioc-2*f-(2+missed)*c
                for z in (-1, 0, 1):
                    p = (1-z*eta)/4 if z else Fraction(1, 2)
                    y = gain+J*z
                    atoms[y] = atoms.get(y, 0)+w*p
    channels = dict(spread=filled/2-crossed, fees=-2*f*filled, fair_value_basis=basis,
                    inventory_mark=-loss*filled, messages=-c*tickets)
    mean = sum(p*y for y, p in atoms.items())
    if sum(atoms.values()) != 1 or mean != sum(channels.values()):
        raise ArithmeticError("retry margins do not reconcile")
    v, k3, m4 = (sum(p*(y-mean)**k for y, p in atoms.items()) for k in (2, 3, 4))
    return dict(cumulants=(mean, v, k3, m4-3*v*v), one=occupied, lots=filled, atoms=atoms,
                gamma=-2*lot*filled*eta/(J*tick) if J else None, **channels)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.RefillSession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.RefillSession):
        model = fw.RefillRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        held = float(stats["one"])
        calendar = {0.: 1-held, env.grid.lot: held/2, -env.grid.lot: held/2}
        bins = 65536 if mode == "taker" else 131072
        options = dict(calendar_inventory=calendar, inventory_extrema=env.grid.lot,
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=bins,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat before the nomination, supply type and first queue"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no dated outside placement proposal"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        unit, count = 1., 64
    cap = env.grid.lot
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
                 paths=count, seed=1809027)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    c, _, (_, loss) = _terms(env)
    return (5-2*c-loss)/2-int(mode == "taker")


def _flow(env, mode):
    """Two customer dates, one sweep. Hold the decision forecast fixed."""
    def mean(t):
        law = fw.replace(env.customer_demand, early=t)
        return _statistics(fw.replace(env, customer_demand=law), mode, _terms(env)[2])["cumulants"][0]
    return mean(0), mean(1)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤2 notices, 2 occupied levels per side, ≤1 order",
                 "Memory": "1 ticket, last fill, 2 prior marks", "Offline cost": "0 s solve"}
    law = env.customer_demand
    stats = _statistics(env, mode) if isinstance(law, fw.RefillSession) else None
    if not stats or not stats["lots"]:
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    m, v, *_ = stats["cumulants"]
    A, unit = env.decision, env.grid.cash_unit
    if (not math.isclose(float(m)*unit/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)*unit**2/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("conditional opportunity calculation disagrees with the matcher")
    E = stats["inventory_mark"]/m
    if E:
        stop = 1-1/E
        eta = stop*fw._band_number(env.informed_probability)
        jump = stop*fw._band_number(env.news_move)/fw._band_number(env.grid.tick)
        volatility = (f"E={float(E):.8g}, zero multiplier {float(stop):.8g}, "
                      f"jump ticks [{math.floor(jump)}, {math.ceil(jump)}]")
        toxicity = f"E={float(E):.8g}, {'formal ' if eta>1 else ''}zero η={float(eta):.8g}"
    else:
        # At zero adverse cost, relative rescaling cannot create a loss.
        volatility = "E=0, no break" if env.news_move else "undefined E, zero jump"
        toxicity = "E=0, no break"
        if not env.informed_probability:
            toxicity = "undefined E, no break"
            if env.news_move:
                eta = 2*m*fw._band_number(env.grid.tick)/(stats["lots"]*fw._band_number(env.news_move))
                toxicity = f"undefined E, {'formal ' if eta>1 else ''}zero η={eta}"
    late, early = _flow(env, mode)
    t = law.early
    if late+t*(early-late) != m:
        raise ArithmeticError("customer-date decomposition failed")
    root = late/(late-early) if late != early else None
    boundary = f"zero t={root}" if root is not None and 0 <= root <= 1 else "no zero"
    return {**resources, "Capacity": "E₁=0, next adds 0/s, one nominated lot",
            "Volatility sensitivity": volatility, "Toxicity sensitivity": toxicity,
            "Flow sensitivity": f"E={float(t*(early-late)/m):.8g}, t slope {float(early-late)*unit/A:.8g}/s, {boundary}",
            "Fee sensitivity": (f"E={float(stats['fees']/m):.8g}, slope "
                                f"{float(-2*stats['lots']*unit/A):.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/16={float(m*unit/(16*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def args(p):
        e = markets[p["name"]]
        law = e.customer_demand
        actual = fw.refill_preset(e.name, far=law.far, early=p.get("early", law.early), message=e.new_cost,
                                  move=p.get("j", e.news_move), adverse=p.get("eta", e.informed_probability),
                                  fee=p.get("fee", e.maker_fee))
        return actual, p["mode"], _terms(e)[2] if p.get("frozen") else None

    @lru_cache(maxsize=None)
    def physical(e, mode, forecast):
        return _kernel(e, mode, partial(policy, forecast=forecast))

    def coefficient(p):
        k = physical(*args(p))
        return k.cumulants()[p.get("order", 0)]*k.block_seconds

    def channel(p):
        k = physical(*args(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds

    def calendar(p):
        e, mode, _ = args(p)
        model = fw.RefillRound(e.decision)
        held = 0.
        for outcome, prob in e.customer_demand.outcomes(e):
            _, _, seconds, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unsettled inventory on renewal")
            held += float(prob)*sum(x for q, x in seconds.items() if q)/e.decision
        return held

    def displaced(p):
        law = fw.RefillSession.responses[p["kind"]]
        k = law.depth_scale_lots
        n = p["depth"]
        return (1-law.floor)*k/((k+n)*(k+n+1))

    def difference(p):
        law = fw.RefillSession.responses[p["kind"]]
        n = p["depth"]
        return law.probability(n, exact=True)-law.probability(n+1, exact=True)

    def flow(p):
        a, b = _flow(markets[p["name"]], p["mode"])
        return a+(b-a)*fw._band_number(p["early"])

    def shortfall(p):
        return sum(max(Fraction(0), Fraction(21, 4)-y)*w for y, w in _statistics(*args(p))["atoms"].items())

    def observed(p):
        e, mode, _ = args(p)
        model = fw.RefillRound(e.decision)
        return math.fsum(float(prob)*max(0., 5.25-math.fsum(model.settle(e, mode, policy, *outcome)[0]))
                         for outcome, prob in e.customer_demand.outcomes(e))

    changes = [dict(p, **kw) for p in points for kw in ({"j": 9, "frozen": True},
               {"eta": 1, "frozen": True}, {"fee": .25})]
    changes += [dict(p, fee=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
                for p in points for step in (-1/256, 0, 1/256)]
    return {
        "response": dict(points=[dict(kind=k, depth=n) for k in (0, 1) for n in (1, 2, 3)],
                         formula=displaced, reference=difference),
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: _statistics(*args(p))[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, order=j) for p in points for j in range(4)],
                        formula=lambda p: _statistics(*args(p))["cumulants"][p["order"]], reference=coefficient),
        "calendar": dict(points=points, formula=lambda p: _statistics(*args(p))["one"], reference=calendar),
        "convexity": dict(points=points, formula=lambda p: _statistics(*args(p))["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*args(p)), args(p)[0].decision)["gamma"]),
        "flow": dict(points=[dict(p, early=x, frozen=True) for p in points for x in (0, .25, .5, 1)],
                     formula=flow, reference=coefficient),
        "changes": dict(points=changes,
                        formula=lambda p: _statistics(*args(p))["cumulants"][0], reference=coefficient),
        "preference": dict(points=points, formula=shortfall, reference=observed),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        excess = "Negative" if mode == "mixed" else "Negative on Costly, positive elsewhere"
        flow = ("Zero, no break." if mode == "taker" else
                "Negative on Scarce, positive elsewhere, Θ(t/m) locally. "
                + ("Zero at t=1 on Scarce only." if mode == "mixed" else "No break."))
        spread = "+" if mode == "maker" else "−"
        roi = ("Coefficient of xᵏ in G(x)ⁿ pays kU/(16C). Sum k<0, invert CDF, "
               "split mass at 5% for signed ES.")
        scale = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess signed Θ(n⁻¹) as T₄. "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A, m=E[Y].", "Signed Θ((M−B)U/A), idle zero.", "exact"),
            "Sources of edge": ("E[L(D−½)+L(½−j−e)−2fL+LJz−cK] U/A.",
                                f"Basis +Θ(F), spread {spread}Θ(F), fees −Θ(fF), mark −Θ(B), "
                                "tickets −Θ(c E[K]) per visit in U. Others and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].", "Positive Θ(FU²/A) locally, idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally, idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", "Positive Θ(A) locally, idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", excess+", Θ(A) locally, idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(uY)/A over u≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above, idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary, idle infinite.", "numeric"),
            "Tail class": ("Bounded offsets, ≤3 tickets, one bounded jump.",
                           "Extremes ±Θ(nU) over n visits, idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2ηFz₀/(Jτ).",
                                            "Negative Θ(ηFz₀/(Jτ)), idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Needs a positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Mass w/2 per sign, rest flat. RMS z₀√w, bound z₀, relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), idle zero.", "exact"),
            "Capital": ("m_init P₀z₀ on operating credit.", "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E₁=(m(2)−m(1))/m(1). One slot.", "Zero increment beyond one, idle E undefined.", "exact"),
            "Volatility sensitivity": ("Multiply J by λ. E=−B/m, λ*=M/B.",
                                       "Negative Θ(B/m), interpolated break +Θ(M/B). Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Vary η. E=−B/m, zero ηM/B if feasible.",
                                     "Negative Θ(B/m), threshold +Θ(M/(JF)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("E=t(m₁−m₀)/m, zero m₀/(m₀−m₁) when feasible.", flow+" Idle E undefined.", "exact"),
            "Fee sensitivity": ("Reprice both fees. E=−2fF/m, stop f≥(5−2c−Jη/2)/2−e.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=x/y reduced. Retain min(x,1+⌊y/16⌋)/x.",
                                     "Drop −Θ(mU/A) either side of A, idle zero.", "exact"),
            "Latency class": ("Largest profitable rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Reconcile notices, verify depth and compare ≤3 actions.",
                               "Θ(1) on bounded reports.", "exact"),
            "Memory": ("One previous ticket and bounded history.", "Θ(1) retained fields.", "exact"),
            "Offline cost": ("Direct evaluation at both depths.", "Zero offline solve, Θ(1) setup.", "exact")}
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
