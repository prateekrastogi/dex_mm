"""M17. Price one firm block against an executable disposal program."""

import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache, partial
import gc
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


BASE = Fraction(17, 16)  # exponential loss per half tick-lot of cost
ROLES = {"maker": (0,), "taker": (1,), "mixed": (0, 1)}


def additional_markets():
    return {n: fw.disposal_preset(n, intake=p, reach=r, far=a, back=b, move=j)
            for n, p, r, a, b, j in (("Frequent blocks", .875, .875, 63/64, .5, 2),
                                     ("Shallow moves", .25, .625, .875, .125, 1),
                                     ("Rare blocks", .25, .25, .5, .5, 2))}


def _inputs(env):
    law, num = env.customer_demand, fw._band_number
    jump = num(env.news_move)/num(env.grid.tick)
    if jump.denominator != 1 or not 0 <= jump <= 128:
        raise ValueError("expected the declared whole-tick mark grid")
    return law.intake, law.reach, int(jump), num(env.informed_probability)


def _mark(q, jump, eta=0):
    x = BASE**(2*q*jump)
    return ((1+eta)*x+(1-eta)/x)/2


@lru_cache(maxsize=64)
def _sales(mode, costs, r, jump):
    """Exact unpriced continuation factors. Every acquired lot pays one exit fee."""
    values, actions = {}, {}
    for i in (3, 2, 1):
        for q in range(5):
            def carry(left):
                return values[i+1, left]*_mark(left, jump)
            choices = []
            if i != 3:
                choices.append((carry(q), 0, 0))
            elif not q:
                choices.append((Fraction(1), 0, 0))
            for v in range(1, min(q, fw.DisposalSession.limits[i])+1):
                if i == 3 and v != q:
                    continue
                for j in ROLES[mode]:
                    hit = 1 if i == 3 or j else r
                    paid = BASE**(2*v*(costs[i-1]+j))
                    factor = paid if i == 3 else hit*paid*carry(q-v)+(1-hit)*carry(q)
                    choices.append((BASE*factor, v, j))
            values[i, q], v, j = min(choices)
            actions[i, q] = v, j
    return values, actions


def _offers(mode, costs, n, d, forecast):
    """For each role the intake risk is intercept + coefficient times BASE**(4*n*f)."""
    p, r, jump, eta = forecast
    value = _sales(mode, costs, r, jump)[0][1, n]*_mark(n, jump, eta)
    for j in ROLES[mode]:
        hit = 1 if j else p
        yield j, BASE*(1-hit), BASE*hit*BASE**(-2*n*(d-j))*value


def _charge(exponent):
    if exponent.denominator == 1:
        return BASE**int(exponent)
    # Tariff probes off the half tick-lot grid. Keep the quoted decimal through the power.
    with localcontext() as ctx:
        ctx.prec = 64
        return Fraction((Decimal(17)/16)**(Decimal(exponent.numerator)/exponent.denominator))


def _program(mode, costs, clip, forecast, fee):
    _, r, jump, _ = forecast
    actions = _sales(mode, costs, r, jump)[1].copy()
    factor = _charge(4*clip*fee)
    for d in (4, 7):
        choices = [(Fraction(1), 0, 0)]
        for j, a, b in _offers(mode, costs, clip, d, forecast):
            choices.append((a+b*factor, clip, j))
        _, v, j = min(choices)
        actions[0, d] = v, j
    return actions


@lru_cache(maxsize=64)
def _plan(env, mode, costs, clip, forecast):
    num = fw._band_number
    return _program(mode, costs, clip, _inputs(env) if forecast is None else forecast,
                    num(env.maker_fee)/num(env.grid.tick))


@lru_cache(maxsize=16, typed=True)
def _dates(env, origin, lag):
    law = env.customer_demand
    if (not law.supports_visit(float(origin))
            or not law.supports_lag(env, lag, (0, 1, 2, 3), origin=float(origin))):
        return ()
    h = fw._band_number(law.slot)
    return tuple((fw._add_units(float(origin+(4*i+1)*h/4), lag),
                  float(origin+(4*i+3)*h/4), origin+(i+1)*h) for i in range(4))


@lru_cache(maxsize=128, typed=True)
def _index(value, unit):
    """Exact conversion for repeated tick, slot and quantity reports."""
    ratio = fw._band_number(value)/fw._band_number(unit)
    return ratio.numerator if ratio.denominator == 1 else None


def _carried(state, env, i, dates, actions, now, side, prior_mark, step):
    """After silence or expiry, identify the last fill still supporting the balance."""
    view, num = state.report, fw._band_number
    fill = fw.delivered_fill(view.last_fill, view.time, env)
    if (i not in (2, 3) or fill is None or len(view.prior_marks) != 2
            or not fw._reported_number(view.prior_marks[0])
            or state.previous is not None and fill.identifier >= int(state.previous.identifier)):
        return False
    mark = _index(view.prior_marks[0], env.grid.tick)
    if mark is None or abs(prior_mark-mark) != step:
        return False
    clip = max(actions[0, 4][0], actions[0, 7][0])

    def agrees(k, direction, px, n, j):
        sent, expiry, _ = dates[k]
        fee = float(n*num(env.grid.lot)*num(env.maker_fee))
        expected = fw.OrderNotice(env.effect_at(sent) if j else expiry, fill.identifier,
                                  "taker_fill" if j else "maker_fill", direction, px, n, 0, fee)
        return fw._same_receipt(view.last_fill, expected)

    if not 1 <= now <= clip:
        return False
    if now < clip:
        # Only the first disposal could have filled before an idle or missed second.
        n, j = actions[1, clip]
        return (i == 3 and now == clip-n
                and agrees(1, -side, mark-side*(int(state.costs[0])+j), n, j))
    if i == 3 and actions[1, clip][1]:
        return False
    # At the third disposal the intake mark has rolled off the two-mark tape.
    starts = (mark,) if i == 2 else (mark-step, mark+step)
    for d in (4, 7):
        n, j = actions[0, d]
        if n == clip and fill.tick+side*(d-j) in starts and agrees(0, side, fill.tick, n, j):
            return True
    return False


def _settled(state, env, i, dates, actions, now, old, side):
    """Verify the previous execution or expiry before releasing a new reduction."""
    view, ticket, num = state.report, state.previous, fw._band_number
    if not view.prior_marks or not fw._reported_number(view.prior_marks[-1]):
        return False
    mark = _index(view.prior_marks[-1], env.grid.tick)
    step = _index(env.news_move, env.grid.tick)
    if (mark is None or abs(_index(view.image.perp_mark, env.grid.tick)-mark) != step
            or i == 1 and old or i > 1 and not 1 <= old <= 4):
        return False
    dispatch, expiry, _ = dates[i-1]
    if ticket is None:
        return (i > 1 and now == old and not view.notices and not actions[i-1, old][0]
                and _carried(state, env, i, dates, actions, now, side, mark, step))
    if (not isinstance(ticket, fw.KnownOrder) or not isinstance(ticket.order, fw.Instruction)
            or not fw._integer(ticket.identifier) or ticket.identifier < 1
            or not fw._reported_number(ticket.submitted) or ticket.submitted != dispatch
            or not fw._integer(ticket.remaining) or ticket.status != "pending" or ticket.cancel_due is not None):
        return False
    order = ticket.order
    s = side if i == 1 else -side
    if (not all(map(fw._integer, (order.lots, order.side, order.limit, order.priority_rate)))
            or order.lots != ticket.remaining or not 1 <= order.lots <= 4 or order.side != s
            or order.priority_rate or order.reduce_only is not (i > 1) or order.expiry_clock != "time"
            or not fw._reported_number(order.good_through) or order.good_through != expiry
            or order.kind not in ("ioc", "post_only")):
        return False
    n, j, px = int(order.lots), int(order.kind == "ioc"), int(order.limit)
    discount = side*(int(mark)-px+s*j)
    if i == 1:
        if discount not in (4, 7) or actions[0, discount] != (n, j):
            return False
    elif discount != state.costs[i-2] or actions[i-1, old] != (n, j):
        return False
    filled = now-old if i == 1 else old-now
    if filled not in (0, n) or not filled and j:
        return False
    due, oid = env.effect_at(dispatch), int(ticket.identifier)
    expected = [] if j else [fw.OrderNotice(due, oid, "live", s, None, 0, n)]
    if filled:
        fee = float(n*num(env.grid.lot)*num(env.maker_fee))
        note = fw.OrderNotice(due if j else expiry, oid, "taker_fill" if j else "maker_fill",
                              s, px, n, 0, fee)
        if not fw._same_receipt(view.last_fill, note):
            return False
        expected.append(note)
    else:
        if not _carried(state, env, i, dates, actions, now, side, mark, step):
            return False
        expected.append(fw.OrderNotice(expiry, oid, "expired", s, None, 0, 0))
    return len(view.notices) == len(expected) and all(map(fw._same_receipt, view.notices, expected))


def policy(state, env, mode, *, clip=4, forecast=None):
    """Fixed opening mandate. Continuation uses residual lots, schedule and date."""
    if mode not in ROLES or not fw._integer(clip) or not 1 <= clip <= 4:
        raise ValueError("invalid mode or block")
    law, num = env.customer_demand, fw._band_number
    if not isinstance(law, fw.DisposalSession):
        return ()
    if forecast is not None:
        if (not isinstance(forecast, tuple) or len(forecast) != 4 or not all(map(fw._band_input, forecast))
                or not all(0 <= forecast[k] <= 1 for k in (0, 1, 3))
                or not fw._integer(forecast[2]) or not 0 <= forecast[2] <= 128):
            raise ValueError("invalid fixed opportunity or news forecast")
        forecast = num(forecast[0]), num(forecast[1]), int(forecast[2]), num(forecast[3])
    if num(env.new_cost)*2 != num(env.grid.tick)*num(env.grid.lot):
        return ()
    if state is law:
        for terms in law.schedules:
            _plan(env, mode, terms, int(clip), forecast)
        return partial(policy, clip=int(clip), forecast=forecast)
    if (not isinstance(state, fw.DisposalWindow) or not fw._integer(state.side) or state.side not in (-1, 1)
            or not isinstance(state.costs, tuple) or not all(map(fw._integer, state.costs))
            or state.costs not in law.schedules or not fw._reported_number(state.before)):
        return ()
    view, side = state.report, int(state.side)
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not isinstance(view.notices, tuple) or not isinstance(view.prior_marks, tuple)
            or not all(map(fw._reported_number, (image.perp_mark, image.source, view.time, view.inventory,
                                                 state.lag, image.account.margin_equity)))):
        return ()
    slot = _index(image.source, law.slot)
    mark = _index(image.perp_mark, env.grid.tick)
    if slot is None or mark is None:
        return ()
    i = slot % 5
    if i == 4 or bool(i) != bool(view.inventory):
        return ()
    dates = _dates(env, (slot-i)*num(law.slot), state.lag)
    account = image.account
    if (not dates or dates[i][0] != view.time or account.message_slots != 4
            or num(account.message_reset) != dates[i][2] or image.external_fifo is not True
            or account.tier_eligible is not False or account.reward_eligible is not False
            or account.fee_until is not None or not fw.fixed_share_fee(account.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(account.taker_fee, env.taker_fee)):
        return ()
    mid = int(image.touch.bid)+1
    if image.best_two_levels() != tuple(((mid-s, 6), (mid-2*s, 6)) for s in (1, -1)):
        return ()
    terms = tuple(map(int, state.costs))
    actions = _plan(env, mode, terms, int(clip), forecast)
    discount = side*(mark-mid)
    if not i:
        if (discount not in (4, 7) or state.before or state.previous is not None or view.notices
                or view.last_fill is not None and (fw.delivered_fill(view.last_fill, view.time, env) is None
                                                  or num(view.last_fill.source) >= num(image.source))):
            return ()
        v, j = actions[0, int(discount)]
    else:
        current = _index(view.inventory, env.grid.lot)
        old = _index(state.before, env.grid.lot)
        if (discount != terms[i-1] or current is None or old is None
                or not 1 <= side*current <= clip or not 0 <= side*old <= clip
                or not _settled(state, env, i, dates, actions, side*current, side*old, side)):
            return ()
        v, j = actions[i, side*current]
        side = -side
    if not v:
        return ()
    price = num(env.grid.tick)*(mid+side*j)+side*num(env.maker_fee)
    return (fw.QuoteIntent(side, price, env.grid.units(v), reduce_only=bool(i), good_through=dates[i][1]),)


def _kernel(env, mode, algorithm=policy):
    model = fw.DisposalRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=128)
def _statistics(env, mode, clip=4, forecast=None):
    """Cash polynomial conditional on the two early sale opportunities, averaged over side."""
    from itertools import product
    law, num = env.customer_demand, fw._band_number
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    fee = num(env.maker_fee)/tick
    p, r, jump, eta = _inputs(env)
    atoms, calendar = {}, {}
    basis = spread = tickets = lots = carried = Fraction(0)
    for costs, weight in zip(law.schedules, (1-law.back, law.back)):
        actions = _plan(env, mode, costs, clip, forecast)
        for d, freq in ((4, 1-law.far), (7, law.far)):
            n, j = actions[0, d]
            mass = weight*freq
            hit = 1 if j else p
            w = mass*hit if n else 0
            tickets += mass*bool(n)
            miss = -Fraction(bool(n), 2)
            if mass > w:
                atoms[miss] = atoms.get(miss, 0)+mass-w
            if not w:
                continue
            lots += w*n
            for a, b in product((0, 1), repeat=2):
                prob = w*(r if a else 1-r)*(r if b else 1-r)
                if not prob:
                    continue
                x, u = actions[1, n]
                x1 = x*max(u, a)
                y, v = actions[2, n-x1]
                x2 = y*max(v, b)
                x3 = n-x1-x2
                z, t = actions[3, x3]
                if z != x3:
                    raise ArithmeticError("terminal order must cover the remainder")
                exposed = (n, n-x1, x3)
                carried += prob*(n-x1+x3)
                times = (3-j, 7-u, 11-v, 15-t)
                for q, left, right in zip(exposed, times, times[1:]):
                    if q:
                        calendar[q] = calendar.get(q, 0)+prob*(right-left)/20
                gap = n*d-sum(k*c for k, c in zip((x1, x2, x3), costs))
                crossed = n*j+x1*u+x2*v+x3*t
                count = bool(x)+bool(y)+bool(z)
                basis += prob*gap
                spread -= prob*crossed
                tickets += prob*count
                net = gap-crossed-2*n*fee-Fraction(1+count, 2)
                for signs in product((-1, 1), repeat=3):
                    gain = net+jump*sum(q*s for q, s in zip(exposed, signs))
                    atoms[gain] = atoms.get(gain, 0)+prob*(1-eta*signs[0])/8
    channels = dict(spread=spread, fees=-2*fee*lots, fair_value_basis=basis,
                    inventory_mark=-jump*eta*lots, messages=-tickets/2)
    mean = sum(x*w for x, w in atoms.items())
    if sum(atoms.values()) != 1 or mean != sum(channels.values()):
        raise ArithmeticError("unbalanced disposal polynomial")
    v, k, fourth = (sum((x-mean)**i*w for x, w in atoms.items()) for i in (2, 3, 4))
    return dict(cumulants=(mean, v, k, fourth-3*v*v), calendar=calendar, atoms=atoms,
                lots=lots, gamma=-lot*eta*carried/(3*jump*tick) if jump else None, **channels)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.DisposalSession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.DisposalSession):
        model = fw.DisposalRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        held = stats["calendar"]
        calendar = {0.: float(1-sum(held.values()))}
        for q, weight in held.items():
            for s in (-1, 1):
                calendar[s*env.grid.units(q)] = float(weight/2)
        options = dict(calendar_inventory=calendar, inventory_extrema=env.grid.units(4),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=131072,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat before the block nomination and disposal calendar"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no nominated block with dated reductions"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        unit, count = 1., 64
    cap = env.grid.units(4)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.01, -.0075, -.005, -.0025, .0025, .005, .0075, .01)),
                 paths=count, seed=1709027)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    """First representable common tariff with no opening, in ticks per side."""
    law = env.customer_demand
    ratios = []
    for costs, b in zip(law.schedules, (1-law.back, law.back)):
        for d, a in ((4, 1-law.far), (7, law.far)):
            if a*b:
                for _, x, y in _offers(mode, costs, 4, d, _inputs(env)):
                    if y and 1-x > y:
                        ratios.append((1-x)/y)
    if not ratios:
        return 0.
    last = max(ratios)
    with localcontext() as ctx:
        ctx.prec = 64
        ratio = Decimal(last.numerator)/last.denominator
        f = float(ratio.ln()/(16*(Decimal(17)/16).ln()))
    # Decisions consume the printed decimal of the tariff. Verify the two adjacent inputs.
    if _charge(16*fw._band_number(f)) < last:
        f = math.nextafter(f, math.inf)
    elif _charge(16*fw._band_number(math.nextafter(f, 0.))) >= last:
        f = math.nextafter(f, 0.)
    if not (_charge(16*fw._band_number(math.nextafter(f, 0.))) < last <= _charge(16*fw._band_number(f))):
        raise ArithmeticError("unresolved adjacent tariffs")
    return f


def _flow(env, mode):
    """Linear in opening frequency, quadratic in each common early reach probability."""
    law = env.customer_demand
    def gain(p, r):
        changed = fw.replace(env, customer_demand=fw.replace(law, intake=p, reach=r))
        return _statistics(changed, mode, forecast=_inputs(env))["cumulants"][0]
    a, b = gain(0, law.reach), gain(1, law.reach)
    lo, mid, hi = (gain(law.intake, r) for r in (0, .5, 1))
    square = 2*(lo+hi)-4*mid
    return (a, b-a, 0), (lo, hi-lo-square, square)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤2 notices, ≤1 order, 1 table lookup",
                 "Memory": "34 action cells per mode, 1 ticket, 2 marks, last fill",
                 "Offline cost": "2 schedules × (15 exit states + 2 openings)"}
    law = env.customer_demand
    if not isinstance(law, fw.DisposalSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _statistics(env, mode)
    m, v, *_ = stats["cumulants"]
    A, unit = env.decision, env.grid.cash_unit
    if (not math.isclose(float(m)*unit/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)*unit**2/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("terminal cash moments disagree with the executed orders")
    elasticity = stats["inventory_mark"]/m
    stop = 1-1/elasticity
    eta = stop*fw._band_number(env.informed_probability)
    step = stop*fw._band_number(env.news_move)/fw._band_number(env.grid.tick)
    flow = []
    for key, x, (a, b, c) in zip(("p", "r"), (law.intake, law.reach), _flow(env, mode)):
        if a+x*(b+c*x) != m or min(b, c) < 0 or a <= 0 and c:
            raise ArithmeticError("unexpected flow response")
        zero = f"zero {float(-a/b):.8g}" if a <= 0 else "no zero"
        flow.append(f"{key} E={float(x*(b+2*c*x)/m):.8g}, {zero}")
    means = [0]+[_statistics(env, mode, n)["cumulants"][0] for n in range(1, 5)]
    increments = [y-x for x, y in zip(means, means[1:])]
    if min(increments) <= 0:
        raise ArithmeticError("check interior capacity maxima")
    gains = ", ".join(f"{float(x)*unit/A:.8g}" for x in increments)
    return {**resources, "Capacity": f"lots 1–4 add {gains}/s, then 0, E₄=0",
            "Volatility sensitivity": f"E={float(elasticity):.8g}, zero multiplier {float(stop):.8g}, "
                                      f"jump ticks [{math.floor(step)}, {math.ceil(step)}]",
            "Toxicity sensitivity": f"E={float(elasticity):.8g}, {'formal ' if eta>1 else ''}zero η={float(eta):.8g}",
            "Flow sensitivity": ", ".join(flow),
            "Fee sensitivity": (f"E={float(stats['fees']/m):.8g}, slope "
                                f"{float(-2*stats['lots']*unit/A):.8g}/s/tick, first idle {_fee_stop(env, mode)!r} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/20={float(m*unit/(20*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def args(p):
        e = markets[p["name"]]
        law = e.customer_demand
        changed = fw.disposal_preset(e.name, far=law.far, back=law.back, intake=p.get("p", law.intake),
                                     reach=p.get("r", law.reach), adverse=p.get("eta", .125),
                                     move=p.get("j", e.news_move), fee=p.get("fee", .25))
        return changed, p["mode"], p.get("n", 4), _inputs(e) if p.get("frozen") else None

    @lru_cache(maxsize=None)
    def physical(e, mode, clip, forecast):
        return _kernel(e, mode, partial(policy, clip=clip, forecast=forecast))

    def coefficient(p):
        k = physical(*args(p))
        return k.cumulants()[p.get("order", 0)]*k.block_seconds

    def channel(p):
        k = physical(*args(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds

    @lru_cache(maxsize=None)
    def occupation(e, mode):
        model = fw.DisposalRound(e.decision)
        weights = {}
        for outcome, prob in e.customer_demand.outcomes(e):
            _, _, occupied, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched inventory on a renewal")
            for q, duration in occupied.items():
                k = abs(q)/e.grid.lot
                weights[k] = weights.get(k, 0)+float(prob)*duration/e.decision
        return weights

    def flow(p):
        i = int("r" in p)
        a, b, c = _flow(markets[p["name"]], p["mode"])[i]
        x = fw._band_number(p[("p", "r")[i]])
        return a+x*(b+c*x)

    def loss(p):
        e, mode, clip, _ = args(p)
        law = e.customer_demand
        t = 0
        for costs, w in zip(law.schedules, (1-law.back, law.back)):
            for d, a in ((4, 1-law.far), (7, law.far)):
                options = [x+y*BASE**4 for _, x, y in _offers(mode, costs, clip, d, _inputs(e))]
                t += w*a*min([1]+options)
        return t

    def transform(p):
        k = physical(*args(p))
        return k.finite(k.block_seconds, -2*math.log(float(BASE)), initial=0)

    changes = [dict(p, **kw) for p in points for kw in (
        {"j": 3, "frozen": True}, {"eta": 1, "frozen": True}, {"fee": .5})]
    changes += [dict(p, fee=_fee_stop(markets[p["name"]], p["mode"])+step)
                for p in points for step in (-.00001, .00001)]
    mean = lambda p: _statistics(*args(p))["cumulants"][0]
    return {
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: _statistics(*args(p))[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, order=j) for p in points for j in range(4)],
                        formula=lambda p: _statistics(*args(p))["cumulants"][p["order"]], reference=coefficient),
        "calendar": dict(points=[dict(p, q=q) for p in points for q in (2, 4)],
                         formula=lambda p: _statistics(*args(p))["calendar"].get(p["q"], 0),
                         reference=lambda p: occupation(*args(p)[:2]).get(p["q"], 0)),
        "convexity": dict(points=points, formula=lambda p: _statistics(*args(p))["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*args(p)), args(p)[0].decision)["gamma"]),
        "flow": dict(points=[dict(p, **{k: x}, frozen=True) for p in points
                             for k in ("p", "r") for x in (0, .5, 1)], formula=flow, reference=coefficient),
        "changes": dict(points=changes, formula=mean, reference=coefficient),
        "capacity": dict(points=[dict(p, n=n) for p in points for n in (1, 2, 3)],
                         formula=mean, reference=coefficient),
        "preference": dict(points=points, formula=loss, reference=transform),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = "Positive" if mode == "maker" else "Negative on Shallow, positive elsewhere"
        kurt = "Negative on Frequent, positive elsewhere"
        flow = {"maker": "Positive Θ(p/m), Θ(r/m), opening zero Θ(1).",
                "taker": "Both zero, no break.",
                "mixed": "Opening +Θ(p/m) except Shallow, sale +Θ(r/m) on Frequent, else zero. No break."}[mode]
        spread = "zero" if mode == "maker" else "−Θ(F)"
        roi = ("Coefficient of xᵏ in H(x)ⁿ gives kU/(2C). Sum k<0, invert CDF, "
               "split mass at 5% for signed ES.")
        scale = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew signed Θ(n⁻½) as T₃, excess signed Θ(n⁻¹) as T₄. "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A from net Y in §8.", "Signed Θ((P−B)U/A). Idle zero.", "exact"),
            "Sources of edge": ("E[ND−ΣxᵢHᵢ−I−2fN+JΣqᵢ₋₁zᵢ−K/2] U/A.",
                                f"Basis +Θ(F), spread {spread}, fees −Θ(fF), marks −Θ(B), "
                                "tickets −Θ(E[K]) in U per visit. Others and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].", "Positive Θ(FU²/A) locally, idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally, idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", skew+", Θ(A) locally, idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", kurt+", Θ(A) locally, idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above, idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary, idle infinite.", "numeric"),
            "Tail class": ("Four tickets at most, bounded offsets and three jumps.",
                           "Extremes ±Θ(nU) over n visits, idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−ηz₀ E[q₁+q₂]/(3Jτ).",
                                            "Negative Θ(ηFz₀/(Jτ)) locally, idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Mass O(q)/2 at each sign, rest flat. RMS z₀√Σq²O(q), relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("4 m_init P₀z₀ on operating credit.",
                        "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E₄=4(m(5)−m(4))/m(4), cap at four.",
                         "Increments +Θ(U/A) to cap then zero. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Multiply J by λ. E=−B/m, λ*=P/B.",
                                       "Negative Θ(B/m), interpolated break +Θ(P/B). Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Change first adverse imbalance η. E=−B/m, zero ηP/B if feasible.",
                                     "Negative Θ(B/m), threshold +Θ(P/(JF)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("E=x(b₁+2b₂x)/m at x=p or r, roots in §8.",
                                 flow+" Idle E undefined.", "exact"),
            "Fee sensitivity": ("Shift both fees, reprice. E=−2fF/m. Last threshold in §8.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "numeric"),
            "Interval sensitivity": ("Δ/A=x/y reduced. Retain min(x,1+⌊y/20⌋)/x.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Verify prior order and select a stored action.",
                               "Θ(1) on the bounded grid.", "exact"),
            "Memory": ("Two schedules, L dates, Q+1 residuals, bounded receipts.",
                       "Θ(LQ) stored cells per mode.", "exact"),
            "Offline cost": ("Test sizes through B₀ and two roles at each residual and date.",
                             "Θ(LQB₀) arithmetic operations, 1≤B₀≤Q.", "exact")}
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
