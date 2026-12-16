"""M12. Pay for the last qualifying lot only when it changes later execution costs."""

import argparse
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _entry(mode, margin, reach, units, ticket, *, selected=0):
    """Best expected gain at the two executable ticks, with no order winning zero ties."""
    passive = reach*(units*(margin-selected)-ticket)-ticket
    immediate = units*(margin-1)-2*ticket
    if mode != "maker" and immediate > 0 and (mode == "taker" or immediate >= passive):
        return immediate, "taker"
    if mode != "taker" and passive > 0:
        return passive, "maker"
    return Fraction(0), None


def _choice(env, mode, slot, distance, completed, clip, penalty, early):
    law, num = env.customer_demand, fw._band_number
    tick = num(env.grid.tick)
    ticket = num(env.new_cost)/(tick*num(env.grid.lot))
    charge = num(env.maker_fee)/tick
    exit_cost = int(mode != "maker")
    ordinary = 2*charge+exit_cost
    if slot == 0:
        lots = min(clip, 6-distance)
        return lots, _entry(mode, distance-ordinary, early, lots, ticket)[1]

    def later(qualified):
        loss = num(env.news_move)*(num(env.informed_probability)-Fraction(1, 2))/tick
        net = 5-ordinary+2*qualified*law.discount-(loss if penalty is None else penalty)
        return _entry(mode, net, law.late, 1+law.second*(clip >= 2), ticket)

    if slot == 4:
        return min(clip, 2), later(completed >= 6)[1]
    bonus = later(True)[0]-later(False)[0] if completed == 4 else 0
    # A passive fill here selects the entire adverse two-tick move.
    return 1, _entry(mode, distance-ordinary+bonus, Fraction(1, 2), 1, ticket, selected=2)[1]


def _confirmed(view, env, mode, t, h, lag, held, slot, charge, clip):
    """Match the single executed opening to the delayed receipt and any released residual."""
    fill = fw.delivered_fill(view.last_fill, view.time, env)
    if (fill is None or not isinstance(view.notices, tuple) or fill.fill_lots != abs(held)
            or fill.side*fill.fill_lots != held or fill.penalty_cash != 0
            or fill.remaining > (2-abs(held) if slot == 5 else 0)):
        return False
    if (not isinstance(view.prior_marks, tuple) or not view.prior_marks
            or not fw._reported_number(view.prior_marks[-1])):
        return False
    post = fill.status == "maker_fill"
    old = fw._band_number(view.prior_marks[-1])/fw._band_number(env.grid.tick)
    distance = fill.side*(old-fill.tick)+int(not post)
    total = fill.remaining+fill.fill_lots
    if slot == 1:
        if distance not in (4, 5) or total != min(clip, 6-distance):
            return False
    elif slot == 2:
        if distance or post != (mode == "maker") or fill.remaining:
            return False
    elif distance != (3 if slot == 3 else 5) or total != (1 if slot == 3 else min(clip, 2)):
        return False
    due = env.effect_at(fw._add_units(float(t-3*h/4), lag))
    units = fw._band_number(env.grid.lot)*fill.fill_lots
    if (mode == ("taker" if post else "maker") or fill.source != (float(t-h/4) if post else due)
            or fill.fee_cash != float(units*fw._band_number(charge))):
        return False
    expected = [fill]
    if post:
        expected.insert(0, fw.OrderNotice(due, fill.identifier, "live", fill.side, None,
                                         0, fill.fill_lots+fill.remaining))
    if fill.remaining:
        expected.append(fw.OrderNotice(fill.source, fill.identifier, "expired" if post else "ioc_done",
                                       fill.side, None, 0, 0))
    return len(view.notices) == len(expected) and all(map(fw._same_receipt, view.notices, expected))


def policy(state, env, mode, *, clip=2, penalty=None, early=None):
    """The fee statement contains settled lots. Pending orders never advance the counter."""
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("expected a mode and a positive whole-lot request")
    if penalty is not None and not fw._band_input(penalty):
        raise ValueError("expected a finite adverse selection charge")
    if early is not None and (not fw._band_input(early) or not 0 <= early <= 1):
        raise ValueError("expected a valid early execution probability")
    law = env.customer_demand
    if not isinstance(law, fw.TierSession):
        return ()
    if state is law:
        return partial(policy, clip=clip, penalty=penalty, early=early)
    if not isinstance(state, fw.TierWindow):
        return ()
    view = state.report
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not all(map(fw._reported_number, (image.perp_mark, image.source,
            view.time, view.inventory, state.lag))) or state.lag < 0
            or not fw._integer(state.lots) or not fw._integer(state.previous_lots)):
        return ()
    a, num, grid = image.account, fw._band_number, env.grid
    t, h = num(image.source), num(law.slot)
    slot = int(t/h) % 8
    if (image.external_fifo is not True or not fw._reported_number(a.margin_equity)
            or t % h or slot >= 6 or a.tier_eligible is not True or a.reward_eligible is not False
            or not fw._integer(a.programme_epoch) or a.programme_epoch != t//(4*h)
            or num(a.fee_until) != t+(4-slot%4)*h or num(a.message_reset) != t+h
            or num(env.tier_period) != 4*h or a.message_slots != 1
            or fw._add_units(float(t+h/4), state.lag) != view.time
            or not law.in_window(image.source, view.time, env)
            or not law.supports_visit(image.source, phase=slot)
            or num(state.lag)+num(env.effect_delay) > h/2
            # Reserve the complete visit on admission. Each later callback
            # need only recheck the current publication and physical deadline.
            or slot == 0 and not law.supports_lag(env, state.lag, range(6), origin=float(t))):
        return ()
    current, prior = int(state.lots), int(state.previous_lots)
    if (prior not in ((0, 2, 4) if slot < 4 else (0, 2, 4, 6))
            or not fw._reported_number(a.maker_units) or not fw._reported_number(a.previous_maker_units)):
        return ()
    tick, lot = num(grid.tick), num(grid.lot)
    for paid, volume in ((a.maker_units, current), (a.previous_maker_units, prior)):
        if (num(paid) % lot or not 0 <= num(paid)/lot <= volume
                or mode == "maker" and num(paid) != volume*lot
                or mode == "taker" and paid):
            return ()
    charge = law.fee(env, "maker", prior).per_share
    if not fw.fixed_share_fee(a.maker_fee, charge) or not fw.fixed_share_fee(a.taker_fee, charge):
        return ()
    book, levels = image.touch, image.best_two_levels()
    if levels is None or any(len(rows) != 2 for rows in levels) or book.ask-book.bid != 2 or any(
            n != env.size_at_depth or at != rows[0][0]-side*i
            for side, rows in zip((1, -1), levels) for i, (at, n) in enumerate(rows)):
        return ()
    mid = (book.bid+book.ask)//2
    offset = num(image.perp_mark)/tick-mid
    held = num(view.inventory)/lot
    reducing = bool(slot % 2)
    if reducing:
        if (offset or abs(held) not in (1, 2) or slot == 3 and abs(held) > 1
                or current-abs(held) not in ((0, 2, 4) if slot == 3 else (0,))
                or not _confirmed(view, env, mode, t, h, state.lag, held, slot, charge, clip)):
            return ()
        lots, side = int(abs(held)), (-1 if held > 0 else 1)
        role = "maker" if mode == "maker" else "taker"
    else:
        distance = abs(offset)
        if (held or distance not in {0: (4, 5), 2: (3,), 4: (5,)}[slot]
                or current not in ((0, 2, 4) if slot == 2 else (0,))):
            return ()
        side = 1 if offset > 0 else -1
        if slot == 2:
            if current:
                if not _confirmed(view, env, mode, t, h, state.lag, -side*(current//2), slot, charge, clip):
                    return ()
            elif view.notices or (view.last_fill is not None and (
                    not isinstance(view.last_fill, fw.OrderNotice) or not fw._reported_number(view.last_fill.source)
                    or num(view.last_fill.source) >= t-2*h)):
                return ()
        lots, role = _choice(env, mode, slot, int(distance), prior if slot == 4 else current,
                             clip, None if penalty is None else num(penalty),
                             law.early if early is None else num(early))
        if role is None:
            return ()
    limit = tick*(mid+side*int(role == "taker"))+side*num(charge)
    expiry = float(t+3*h/4)
    return (fw.QuoteIntent(side, limit, grid.units(lots), reduce_only=reducing, good_through=expiry),)


def additional_markets():
    return {name: fw.tier_preset(name, early=r, late=p) for name, r, p in (
        ("Sparse later sweeps", .5, .25), ("Late recovery", .125, .6875), ("Deep passive flow", .875, .875))}


def _kernel(env, mode, algorithm=policy):
    model = fw.TierRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=256)
def _statistics(env, mode, clip=2, penalty=None, early=None):
    """Independent finite sums of visit cash in tick-lots, conditional on the paid tariff."""
    law, num = env.customer_demand, fw._band_number
    tick = num(env.grid.tick)
    c = num(env.new_cost)/(tick*num(env.grid.lot))
    f, J = num(env.maker_fee)/tick, num(env.news_move)/tick
    e = int(mode != "maker")
    q = num(env.informed_probability)
    b = J*(q-Fraction(1, 2)) if penalty is None else num(penalty)
    r = law.early if early is None else num(early)
    L = 1+law.second*(clip >= 2)
    # Index 0 denotes no instruction, 1 a passive bid/offer and 2 an IOC.
    def best(post, take):
        return max(((0, 0), (post if mode != "taker" else 0, 1),
                    (take if mode != "maker" else 0, 2)), key=lambda x: (x[0], x[1] if x[0] > 0 else 0))

    later = []
    for fee in (f, f-law.discount):
        h = 5-b-2*fee-e
        later.append(best(law.late*(L*h-c)-c, L*(h-1)-2*c))
    lift = later[1][0]-later[0][0]
    atoms, occ = {}, [Fraction(0)]*3
    basis = spread = fees = mark = tickets = lots = future = qualified = Fraction(0)
    sx2 = sx4 = syx2 = Fraction(0)
    for n in (1, 2):
        a = min(n, clip)
        d = 6-n
        _, A = best(r*(a*(d-e-2*f)-c)-c, a*(d-e-1-2*f)-2*c)
        fill = (0, law.early, 1)[A]
        for i, mass in ((a, fill), (0, 1-fill)):
            if not mass:
                continue
            room = 3-2*f-e+(lift if i == 2 else 0)
            _, B = best((room-2-3*c)/2, room-1-2*c)
            for sign in (-1, 1):
                j = int(B == 2 or B == 1 and sign < 0)
                flag = int(i+j == 3)
                C = later[flag][1]
                reach = (0, law.late, 1)[C]
                for k, prob in ((0, 1-reach), (1, reach*(2-L)), (2, reach*(L-1))):
                    if not prob:
                        continue
                    w = num(mass)*prob/4
                    count = i+j+k
                    cross = e*count+i*(A == 2)+j*(B == 2)+k*(C == 2)
                    ticket_count = sum(int(action > 0)+int(size > 0)
                                       for action, size in ((A, i), (B, j), (C, k)))
                    tariff = 2*(count*f-k*flag*law.discount)
                    gross = i*d+3*j+5*k
                    fixed = gross-cross-tariff-ticket_count*c+2*j*sign
                    for action, size in ((A, i), (B, j), (C, k)):
                        if size:
                            held = 1
                            if action == 1 and e:
                                held = Fraction(1, 2)+num(env.effect_delay)/num(law.slot)
                            occ[size] += w*held/8
                    lots += w*count
                    future += w*k
                    qualified += w*flag
                    spread -= w*cross
                    fees -= w*tariff
                    basis += w*gross
                    tickets -= w*ticket_count*c
                    mark += w*(2*j*sign-k*J*(q-Fraction(1, 2)))
                    for z, chance in ((-1, q/2), (0, Fraction(1, 2)), (1, (1-q)/2)):
                        weight = w*chance
                        y = fixed+k*J*z
                        x2 = (2*sign+J*z)**2
                        atoms[y] = atoms.get(y, 0)+weight
                        sx2 += weight*x2
                        sx4 += weight*x2*x2
                        syx2 += weight*y*x2
    occ[0] = 1-sum(occ)
    m = sum(y*p for y, p in atoms.items())
    if sum(atoms.values()) != 1 or m != basis+spread+fees+mark+tickets:
        raise ArithmeticError("the three conditional fee-period accounts do not reconcile")
    v, k3, m4 = (sum((y-m)**j*p for y, p in atoms.items()) for j in (2, 3, 4))
    gamma = 2*(syx2-m*sx2)*num(env.grid.lot)/(tick*(sx4-sx2*sx2)) if sx4 > sx2*sx2 else None
    return dict(cumulants=(m, v, k3, m4-3*v*v), occupancy=tuple(occ), gamma=gamma,
                spread=spread, fees=fees, fair_value_basis=basis, inventory_mark=mark, messages=tickets,
                lots=lots, future=future, qualified=qualified, lift=lift, atoms=atoms)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.TierSession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.TierSession):
        model = fw.TierRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        occ = stats["occupancy"]
        calendar = {env.grid.shares(i): float(occ[abs(i)]/(2 if i else 1))
                    for i in range(-2, 3) if occ[abs(i)]}
        options = dict(calendar_inventory=calendar, inventory_extrema=max(calendar),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=float(stats["gamma"])),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=2097152,
                                            wrap_tolerance=1e-14) for d in (1, 30)})
        start = "flat before the opening service with no previous qualifying volume"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no signed pair of completed-volume tariffs and services"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible two-role service"
        unit, count = 1., 64
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.04, -.03, -.02, -.01, .01, .02, .03, .04)),
                 paths=count, seed=1208061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    """First base fee in ticks where both ordinary services have zero standalone value."""
    law = env.customer_demand
    c = fw._band_number(env.new_cost)/fw._band_number(env.grid.cash_unit)
    bounds = []
    for d, n, p in ((5, 1, law.early), (4, 2, law.early),
                    (Fraction(19, 4), 1+law.second, law.late)):
        if mode != "maker":
            bounds.append((d-2-2*c/n)/2)
        if mode != "taker" and p:
            bounds.append((Fraction(d)-int(mode != "maker"))/2-c*(1+1/p)/(2*n))
    return max(bounds)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤6 entry alternatives, 1 order",
                 "Memory": "2 volume totals, 1 receipt, 1 ticket", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.TierSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _statistics(env, mode)
    m, v, *_ = stats["cumulants"]
    A, unit = env.decision, env.grid.cash_unit
    if (not math.isclose(float(m)*unit/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)*unit**2/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("closed fee-period moments disagree with the physical kernel")
    one = _statistics(env, mode, clip=1)["cumulants"][0]
    slow = fw.replace(env, customer_demand=fw.replace(law, early=0))
    zero = _statistics(slow, mode, early=law.early)["cumulants"][0]
    cost = stats["future"]/4
    J0 = 4*(1+m/cost)
    eta0 = J0/32
    if not (m > one > 0 and m >= zero > 0 and eta0 > 1):
        raise ArithmeticError("interventions outside the published parameter cells")
    return {**resources,
            "Capacity": (f"1→2 Δμ={float((m-one)*unit/A):.8g}/s, E₁={float(m/one-1):.8g}, "
                         "E₂=0, plateau at 2 lots"),
            "Volatility sensitivity": (f"E={float(-cost/m):.8g}, zero J={float(J0):.8g} ticks "
                                       f"[{math.floor(J0)}, {math.ceil(J0)}]"),
            "Toxicity sensitivity": f"E={float(-cost/m):.8g}, positive through η=1, formal zero {float(eta0):.8g}",
            "Flow sensitivity": f"E={float(1-zero/m):.8g}, μ(r=0)={float(zero*unit/A):.8g}/s, no zero",
            "Fee sensitivity": (f"E={float(-stats['lots']/m):.8g}, slope "
                                f"{float(-2*stats['lots']*unit/A):.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/32={float(m*unit/(32*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def _common_action(state, env, mode, take):
    """Taker comparator. Use a single common decision at the last qualifying opportunity."""
    if state is env.customer_demand:
        return partial(_common_action, take=take)
    if state.report.image.source == env.customer_demand.at(2):
        if not take:
            return ()
        image = state.report.image
        tick = fw._band_number(env.grid.tick)
        side = 1 if image.perp_mark > image.touch.ask*tick else -1
        entry = image.touch.ask if side > 0 else image.touch.bid
        bound = entry*tick+side*fw._band_number(image.account.taker_fee.per_share)
        return (fw.QuoteIntent(side, bound, env.grid.lot, good_through=env.customer_demand.at(2.75)),)
    return policy(state, env, mode)


def _risk(p):
    g = .1
    y, q, d = p["second"], p["adverse"], p["discount"]

    def cost(n):
        z = 4*g*n
        return math.exp(-g*(2*n-.125))*(1+q*math.exp(z)+(1-q)*math.exp(-z))/2

    def continuation(saving):
        a = math.exp(-2*g*saving)
        return a*((1-y)*cost(1)+y*a*cost(2))

    H = math.exp(g/8)*math.cosh(2*g)
    regular = continuation(0)
    skip = p["rule"] == "never"
    return math.exp(-15*g/8)*((H if p["rule"] == "always" else 1)*regular+
                              (regular if skip else H*continuation(d)))/2


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def market(p):
        src = markets[p["name"]]
        law = src.customer_demand
        e = fw.tier_preset(src.name, early=p.get("r", law.early), late=law.late,
                           adverse=p.get("adverse", .5625), second=p.get("second", .5),
                           fee=p.get("fee", .5), discount=p.get("discount", .375), move=p.get("J", 4))
        return fw.service_grid(e, *p["grid"]) if "grid" in p else e

    def args(p):
        return (market(p), p["mode"], p.get("clip", 2), p.get("penalty"), p.get("early"))

    @lru_cache(maxsize=None)
    def physical(e, mode, clip, penalty, early):
        return _kernel(e, mode, partial(policy, clip=clip, penalty=penalty, early=early))

    def coefficient(p):
        k = physical(*args(p))
        return k.cumulants()[p["j"]]*k.block_seconds/market(p).grid.cash_unit**(1+p["j"])

    def channel(p):
        k = physical(*args(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds/market(p).grid.cash_unit

    @lru_cache(maxsize=None)
    def calendar(e, mode):
        model = fw.TierRound(e.decision)
        times = [0., 0., 0.]
        for outcome, weight in e.customer_demand.outcomes(e):
            _, _, occupied, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched lots on a renewal")
            for q, t in occupied.items():
                times[e.grid.lot_count(abs(q))] += float(weight)*t/e.decision
        return times

    def risk(p):
        e = market(p)
        rule = policy if p["rule"] == "tier" else partial(_common_action, take=p["rule"] == "always")
        return _kernel(e, "taker", rule).finite(e.decision, -.1, initial=0)

    interventions = [dict(p, **kw) for p in points for kw in (
        {"clip": 1}, {"clip": 3}, {"r": 0, "early": float(markets[p["name"]].customer_demand.early)},
        {"penalty": .25, "J": 8}, {"penalty": .25, "adverse": .75})]
    intervals = [dict(p, fee=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
                 for p in points for step in (-.00001, .00001)]
    changes = [dict(points[1], second=y, adverse=q, discount=d, rule=r)
               for y, q, d in ((.25, .5, .25), (.5, .5625, .375), (.75, .625, .5))
               for r in ("tier", "never", "always")]
    return {
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: _statistics(*args(p))[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, j=j) for p in points for j in range(4)],
                        formula=lambda p: _statistics(*args(p))["cumulants"][p["j"]], reference=coefficient),
        "calendar": dict(points=[dict(p, j=j) for p in points for j in range(3)],
                         formula=lambda p: _statistics(*args(p))["occupancy"][p["j"]],
                         reference=lambda p: calendar(market(p), p["mode"])[p["j"]]),
        "convexity": dict(points=points, formula=lambda p: _statistics(*args(p))["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*args(p)), market(p).decision)["gamma"]),
        "changes": dict(points=[dict(p, j=0) for p in interventions+intervals],
                        formula=lambda p: _statistics(*args(p))["cumulants"][0], reference=coefficient),
        "preference": dict(points=changes, formula=_risk, reference=risk),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        flow = {"maker": "Positive Θ(r/m)", "taker": "Zero",
                "mixed": "Zero on Late recovery, positive Θ(r/m) elsewhere"}[mode]
        excess = {"maker": "Positive", "taker": "Negative",
                  "mixed": "Negative on Sparse, positive elsewhere"}[mode]
        spread = "Zero spread" if mode == "maker" else "Spread −Θ(N)"
        roi = ("Coefficients of H(z)ⁿ for paid cash on a U/16 lattice, ROI index × U/(16C). "
               "Sum below zero, invert the CDF, split the ES atom.")
        scale = ("At n=T/A large, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess "+
                 excess.lower()+" Θ(n⁻¹). Outer quantile gaps ±Θ(SD), median gap o(SD), "
                 "ES05 gap −Θ(SD), −log loss +Θ(Tι). Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A from the paid lots in §8.",
                          "Signed Θ((B−bN₃)U/A), B before the last mark. Idle zero.", "exact"),
            "Sources of edge": ("E[D−X−2fQ+2dIk+2sj+Juk−cLₜ] U/A. Other flows zero.",
                                spread+", basis +Θ(N), fees −Θ(fN), mark −Θ(bN₃+E[j]), "
                                "tickets −Θ(cE[Lₜ]) in U per visit locally. Idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].",
                              "Positive Θ(NU²/A) at fixed concessions and interior risk. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AN)) in the same region. Idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", "Positive Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", excess+" Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near a regular zero from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R with E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) at the same boundary. Idle infinite.", "numeric"),
            "Tail class": ("Bounded per visit, including between its six windows.",
                           "Fixed-date extremes ±Θ(nU) over n visits. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2z₀ Cov(Y,Z²)/(τ Var(Z²)).",
                                            "Negative Θ(z₀/τ) locally. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive phase relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Absolute masses O₁,O₂ split equally by sign, RMS z₀√(O₁+4O₂), relaxation 0.",
                          "RMS +Θ(z₀√N), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("2m_init P₀z₀ with operating credit.",
                        "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("Forward Eᵢ=i(mᵢ₊₁−mᵢ)/mᵢ with a common opening cap i.",
                         "Second lot +Θ(U/A), zero beyond two. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Last jump RMS J/√2. E=−bN₃/m. J₀=2B/(ηN₃).",
                                       "Negative Θ(bN₃/m), break +Θ(B/(ηN₃)) interpolated. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Sign bias η. E=−bN₃/m. η₀=2B/(JN₃).",
                                     "Negative Θ(bN₃/m), no feasible zero. Idle E undefined.", "exact"),
            "Flow sensitivity": ("First passive customer intensity r/A. E=1−m(0)/m at fixed forecast.",
                                 flow+", no zero. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Common base f per share in ticks. E=−2fN/m. Last active bound from §8.",
                                "Negative Θ(fN/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v reduced. Retained fraction min(u,1+⌊v/32⌋)/u.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable aligned rational interval tested through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check one statement, compare at most six priced alternatives.",
                               "Θ(1) at fixed depth.", "exact"),
            "Memory": ("Two counts, one outstanding instruction, one preceding receipt.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Read tariff, flow and adverse mark parameters.",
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
