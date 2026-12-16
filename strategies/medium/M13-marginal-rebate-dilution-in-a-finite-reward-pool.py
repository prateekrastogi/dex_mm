"""M13. Price the change in a finite pool share conditional on the lots reached."""

import argparse
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _opening(env, mode, slot, score, u, clip, penalty, early):
    """Choose one size. Compare both positive clips with zero before paying the ticket."""
    law, num = env.customer_demand, fw._band_number
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    f, c = num(env.maker_fee)/tick, num(env.new_cost)/(tick*lot)
    if slot == 0:
        r = law.early if early is None else num(early)
        value = r*(4-2*f-c)-c if mode == "maker" else 2-2*f-2*c
        return int(value > 0)
    if mode == "taker":
        return 0
    b = (num(env.news_move)/tick*(num(env.informed_probability)-Fraction(1, 2))
         if penalty is None else num(penalty))

    def increment(q, w):
        # Exact change in tick-lots from two more executed maker legs.
        return Fraction(8*w, (q+w)*(q+2+w))

    first = (increment(score, 2)+increment(score, 14))/2
    margin = 1-b-2*f
    values = [0, law.late*(margin+first-c)-c]
    if clip >= 2:
        second = u*increment(score+2, 2)+(1-u)*increment(score+2, 14)
        values.append(values[1]+law.late*(margin+second)/2)
    return max(range(len(values)), key=values.__getitem__)


def _receipt(view, env, t, h, lag, side, n, tick, post, cap):
    """Check a live instruction, sole fill and expiry of any residual, or the single IOC fill."""
    fill = fw.delivered_fill(view.last_fill, view.time, env)
    if (fill is None or fill.remaining+n > cap or (not post and fill.remaining)
            or not isinstance(view.notices, tuple)):
        return False
    due = env.effect_at(fw._add_units(float(t-3*h/4), lag))
    when = float(t-h/4) if post else due
    fee = float(fw._band_number(env.grid.lot)*fw._band_number(env.maker_fee)*n)
    expected = fw.OrderNotice(when, fill.identifier, "maker_fill" if post else "taker_fill",
                              side, tick, n, fill.remaining, fee_cash=fee)
    if not fw._same_receipt(fill, expected):
        return False
    batch = [expected]
    if post:
        batch.insert(0, fw.OrderNotice(due, fill.identifier, "live", side, None, 0, n+fill.remaining))
        if fill.remaining:
            batch.append(fw.OrderNotice(when, fill.identifier, "expired", side, None, 0, 0))
    return len(view.notices) == len(batch) and all(map(fw._same_receipt, view.notices, batch))


def policy(state, env, mode, *, clip=2, penalty=None, early=None):
    """No score from a submission. Read the current epoch statement on confirmed shares."""
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("expected a mode and a positive lot cap")
    if penalty is not None and (not fw._band_input(penalty) or penalty < 0):
        raise ValueError("expected a nonnegative markout forecast")
    if early is not None and (not fw._band_input(early) or not 0 <= early <= 1):
        raise ValueError("expected a first-sweep probability")
    law = env.customer_demand
    if not isinstance(law, fw.PoolSession):
        return ()
    if state is law:
        return partial(policy, clip=clip, penalty=penalty, early=early)
    if not isinstance(state, fw.PoolWindow):
        return ()
    view = state.report
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not all(map(fw._reported_number, (image.perp_mark, image.source,
            view.time, view.inventory, state.lag))) or state.lag < 0):
        return ()
    account, num, grid = image.account, fw._band_number, env.grid
    t, h = num(image.source), num(law.slot)
    slot = int(t/h) % 4
    if (image.external_fifo is not True or not fw._reported_number(account.margin_equity)
            or t % h or account.reward_eligible is not True or account.tier_eligible is not False
            or not fw._integer(account.programme_epoch) or account.programme_epoch != t//(4*h)
            or account.fee_until is not None or num(account.message_reset) != t+h
            or num(env.reward_period) != 4*h or account.message_slots != 1
            or not fw.fixed_share_fee(account.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(account.taker_fee, env.taker_fee)
            or fw._add_units(float(t+h/4), state.lag) != view.time
            or not law.in_window(image.source, view.time, env)
            or not law.supports_visit(image.source, phase=slot)
            or num(state.lag)+num(env.effect_delay) > h/2
            or slot == 0 and not law.supports_lag(env, state.lag, range(4), origin=float(t))):
        return ()
    if (not all(map(fw._reported_number, (account.maker_units, account.previous_maker_units)))
            or not isinstance(view.notices, tuple) or not isinstance(view.prior_marks, tuple)):
        return ()
    tick, lot = num(grid.tick), num(grid.lot)
    current = num(account.maker_units)/lot
    prior = num(account.previous_maker_units)/lot
    if prior not in (0, 2, 4, 6) or (t < 4*h and prior):
        return ()
    book, levels = image.touch, image.best_two_levels()
    if (levels is None or any(len(rows) != 2 for rows in levels)
            or not all(map(fw._integer, (book.ask, book.bid, book.ask_lots, book.bid_lots)))
            or int(book.ask)-int(book.bid) != 2 or any(n != env.size_at_depth or at != rows[0][0]-s*i
            for s, rows in zip((1, -1), levels) for i, (at, n) in enumerate(rows))):
        return ()
    mid = int(book.bid)+1
    offset = num(image.perp_mark)/tick-mid
    held = num(view.inventory)/lot
    reducing = bool(slot % 2)
    post = mode == "maker" or slot >= 2
    u = state.association
    if slot == 2:
        if not fw._band_input(u) or num(u) not in law.reports:
            return ()
        u = num(u)
    elif u is not None:
        return ()
    if reducing:
        cap = 1 if slot == 1 else min(clip, 2)
        if (offset or abs(held) not in (1, 2) or abs(held) > cap or slot == 3 and mode == "taker"
                or not view.prior_marks or not fw._reported_number(view.prior_marks[-1])):
            return ()
        n, side = int(abs(held)), (-1 if held > 0 else 1)
        before = current-n*post
        old = num(view.prior_marks[-1])/tick
        move = law.first_ticks if slot == 1 else num(env.news_move)/tick
        if (before not in ((0, 2) if slot == 3 and mode == "maker" else (0,))
                or old % 1 or abs(mid-old) not in (0, move)
                or not _receipt(view, env, t, h, state.lag, -side, n,
                                int(old)+side*((4 if slot == 1 else 1)-int(not post)), post, cap)):
            return ()
    else:
        if (held or abs(offset) != (4 if slot == 0 else 1)
                or current not in ((0, 2) if slot == 2 and mode == "maker" else (0,))):
            return ()
        side = 1 if offset > 0 else -1
        if slot == 0 and (view.notices or view.last_fill is not None and (
                fw.delivered_fill(view.last_fill, view.time, env) is None or num(view.last_fill.source) >= t)):
            return ()
        if slot == 2:
            if (not view.prior_marks or not fw._reported_number(view.prior_marks[-1])
                    or num(view.prior_marks[-1]) != num(image.perp_mark)):
                return ()
            if view.notices:
                passive = mode == "maker"
                if (current != 2*passive or not _receipt(view, env, t, h, state.lag, -side, 1,
                        mid+side*int(passive), passive, 1)):
                    return ()
            elif (current or mode != "maker" and _opening(env, mode, 0, 0, None, clip, penalty, early)
                    or view.last_fill is not None and (fw.delivered_fill(view.last_fill, view.time, env) is None
                    or num(view.last_fill.source) >= t-2*h)):
                return ()
        n = _opening(env, mode, slot, int(current), u, clip, penalty, early)
        if not n:
            return ()
    limit = tick*(mid+side*int(not post))+side*num(env.maker_fee)
    return (fw.QuoteIntent(side, limit, grid.units(n), reduce_only=reducing, good_through=float(t+3*h/4)),)


def additional_markets():
    return {name: fw.pool_preset(name, early=r, late=p, first_ticks=j) for name, r, p, j in (
        ("Sparse second sweep", .125, .5, 4), ("Frequent second sweep", .125, .875, 6),
        ("Frequent first sweep", .875, .875, 6))}


def _kernel(env, mode, algorithm=policy):
    model = fw.PoolRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=256)
def _statistics(env, mode, clip=2, penalty=None, early=None):
    """Direct conditional wallet sum in tick-lots, using total payouts for every candidate."""
    law, num = env.customer_demand, fw._band_number
    tick, lot = num(env.grid.tick), num(env.grid.lot)
    c, f = num(env.new_cost)/(tick*lot), num(env.maker_fee)/tick
    J, q = num(env.news_move)/tick, num(env.informed_probability)
    b = J*(q-Fraction(1, 2)) if penalty is None else num(penalty)
    r = law.early if early is None else num(early)
    post = mode == "maker"
    enter = (r if post else 1)*(4-2*int(not post)-2*f-c) > c
    reach = (law.early if post else 1)*enter
    atoms, occ = {}, [Fraction(0)]*3
    basis = spread = fees = mark = rewards = tickets = lots = late = Fraction(0)
    sx2 = sx4 = syx2 = Fraction(0)
    half = Fraction(1, 2)

    def pool(x, w):
        return Fraction(4*x, x+w)

    for a, prob in ((1, reach), (0, 1-reach)):
        if not prob:
            continue
        score = 2*a*post
        for u in law.reports:
            cells = []
            for w in (2, 14):
                cells.append((0, w, (1-law.late)/2))
                for k in (1, 2):
                    chance = u if (k == 2) == (w == 2) else 1-u
                    cells.append((k, w, law.late*chance/2))

            def value(n):
                return sum(weight*(min(n, k)*(1-2*f-b)+pool(score+2*min(n, k), w)
                                   -c*((n > 0)+(n > 0 and k > 0))) for k, w, weight in cells)

            n = 0 if mode == "taker" else max(range(1+min(clip, 2)), key=value)
            for k, w, weight in cells:
                weight *= prob*half
                if not weight:
                    continue
                l = min(k, n)
                count = a+l
                gross, cross = 4*a+l, 2*a*int(not post)
                messages = int(enter)+a+int(n > 0)+int(l > 0)
                reward = pool(score+2*l, w)
                paid = gross-cross-2*f*count-c*messages+reward
                basis += weight*gross
                spread -= weight*cross
                fees -= weight*2*f*count
                rewards += weight*reward
                tickets -= weight*c*messages
                mark -= weight*l*J*(q-half)
                lots += weight*count
                late += weight*l
                occ[1] += weight*a/4
                if l:
                    occ[l] += weight/4
                for j in (-1, 0, 1):
                    d = law.first_ticks*j
                    for z, chance in ((-1, q/2), (0, half), (1, (1-q)/2)):
                        if not chance:
                            continue
                        mass = weight*chance*(half/2 if j else half)
                        y = paid+a*d+l*J*z
                        x2 = (d+J*z)**2
                        atoms[y] = atoms.get(y, 0)+mass
                        sx2 += mass*x2
                        sx4 += mass*x2*x2
                        syx2 += mass*y*x2
    occ[0] = 1-sum(occ)
    m = sum(y*p for y, p in atoms.items())
    if sum(atoms.values()) != 1 or m != basis+spread+fees+mark+rewards+tickets:
        raise ArithmeticError("pool cash does not reconcile")
    v, k3, m4 = (sum((y-m)**j*p for y, p in atoms.items()) for j in (2, 3, 4))
    gamma = 2*(syx2-m*sx2)*lot/(tick*(sx4-sx2*sx2)) if sx4 > sx2*sx2 else None
    return dict(cumulants=(m, v, k3, m4-3*v*v), occupancy=tuple(occ), gamma=gamma,
                spread=spread, fees=fees, fair_value_basis=basis, inventory_mark=mark,
                messages=tickets, rewards=rewards, lots=lots, late=late, atoms=atoms)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.PoolSession):
        return 0.
    stats = _statistics(env, mode)
    unit, visits = env.grid.cash_unit, horizon/env.decision
    if theta is None:
        return visits*unit*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*unit*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.PoolSession):
        model = fw.PoolRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        occ = stats["occupancy"]
        calendar = {env.grid.shares(i): float(occ[abs(i)]/(2 if i else 1))
                    for i in range(-2, 3) if occ[abs(i)]}
        options = dict(calendar_inventory=calendar, inventory_extrema=max(calendar),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=float(stats["gamma"])),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=2097152,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat before the opening service with zero maker score"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no dated pool service or joint reach forecast"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible pool service"
        unit, count = 1., 64
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.04, -.03, -.02, -.01, .01, .02, .03, .04)),
                 paths=count, seed=1308173)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    law, num = env.customer_demand, fw._band_number
    c = num(env.new_cost)/(num(env.grid.lot)*num(env.grid.tick))
    return (4-c*(1+1/law.early))/2 if mode == "maker" else 1-c


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤3 sizes, 1 instruction",
                 "Memory": "1 score, 1 receipt batch, 1 ticket", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.PoolSession):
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
    one = _statistics(env, mode, clip=1)["cumulants"][0]
    slow = fw.replace(env, customer_demand=fw.replace(law, early=0))
    zero = _statistics(slow, mode, early=law.early)["cumulants"][0]
    cost = stats["late"]
    vol = tox = "E=0, no zero"
    if cost:
        stop = 4*(1+m/cost)
        if not stop > 8:
            raise ArithmeticError("toxicity can exhaust the baseline mean")
        vol = (f"E={float(-cost/m):.8g}, zero J={float(stop):.8g} ticks "
               f"[{math.floor(stop)}, {math.ceil(stop)}]")
        tox = f"E={float(-cost/m):.8g}, positive through η=1, formal zero {float(stop/8):.8g}"
    if not (m >= one > 0 and m >= zero > 0):
        raise ArithmeticError("interventions outside the published parameter cells")
    return {**resources,
            "Capacity": (f"1→2 Δμ={float((m-one)*unit/A):.8g}/s, E₁={float(m/one-1):.8g}, "
                         f"E₂=0, plateau at {'1 lot' if one == m else '2 lots'}"),
            "Volatility sensitivity": vol, "Toxicity sensitivity": tox,
            "Flow sensitivity": f"E={float(1-zero/m):.8g}, μ(r=0)={float(zero*unit/A):.8g}/s, no zero",
            "Fee sensitivity": (f"E={float(-stats['lots']/(2*m)):.8g}, slope "
                                f"{float(-2*stats['lots']*unit/A):.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/16={float(m*unit/(16*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def _common_action(state, env, mode, *, lots):
    """A competing mixed policy that posts the same second clip under either forecast."""
    if state is env.customer_demand:
        return partial(_common_action, lots=lots)
    if state.association is None or state.report.image.account.maker_units:
        return policy(state, env, mode)
    image = state.report.image
    tick = fw._band_number(env.grid.tick)
    mid = image.touch.bid+1
    side = 1 if image.perp_mark > mid*tick else -1
    bound = mid*tick+side*fw._band_number(image.account.maker_fee.per_share)
    return (fw.QuoteIntent(side, bound, env.grid.units(lots), good_through=env.customer_demand.at(2.75)),)


def _risk(point):
    g = .005
    p = point["p"]

    def hit(k, v):
        jump = math.exp(4*g*k)
        return math.exp(-g*(k/2+4*k/(v+k)-.125))*(3*jump+4+1/jump)/8

    a = hit(1, 1)-hit(2, 1)
    b = hit(2, 7)-hit(1, 7)
    one = (1-p)*math.exp(g/16)+p*(hit(1, 1)+hit(1, 7))/2
    change = {0: (b-.875*(a+b))/2, 1: 0, 2: b-.5*(a+b)}[point["fixed"]]
    early = (1+math.cosh(g*point["first"]))/2
    late = one+p*change/2
    if point["mode"] == "mixed":
        return math.exp(-11*g/8)*early*late
    success = math.exp(-27*g/8)*early*(math.exp(-2*g)+math.exp(-g/2))/2
    return point["r"]*success+(1-point["r"])*math.exp(g/16)*late


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def market(p):
        src = markets[p["name"]]
        law = src.customer_demand
        return fw.pool_preset(src.name, early=p.get("r", law.early), late=p.get("p", law.late),
                              first_ticks=p.get("first", law.first_ticks), adverse=p.get("adverse", .75),
                              fee=p.get("fee", .25), move=p.get("J", 4))

    def args(p):
        return market(p), p["mode"], p.get("clip", 2), p.get("penalty"), p.get("early")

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
        model = fw.PoolRound(e.decision)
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
        rule = partial(_common_action, lots=p["fixed"]) if p["fixed"] else policy
        return _kernel(e, p["mode"], rule).finite(e.decision, -.005, initial=0)

    interventions = [dict(p, **kw) for p in points for kw in (
        {"clip": 1}, {"clip": 3}, {"r": 0, "early": float(markets[p["name"]].customer_demand.early)},
        {"penalty": 1, "J": 8}, {"penalty": 1, "adverse": 1}, {"p": .0875}, {"fee": .2})]
    intervals = [dict(p, fee=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
                 for p in points for step in (-.00001, .00001)]
    changes = [dict(name=src.name, mode=mode, r=float(law.early), p=float(law.late),
                    first=law.first_ticks, fixed=n)
               for src in markets.values() for law in (src.customer_demand,)
               for mode in ("maker", "mixed") for n in (0, 1, 2)]
    return {
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages", "rewards")],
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
        immediate = mode == "taker"
        skew = "zero" if immediate else "positive Θ(n⁻½)"
        excess = {"maker": "positive except negative on Frequent first",
                  "mixed": "positive on Sparse, negative elsewhere", "taker": "negative"}[mode]
        spread = "Zero spread" if mode == "maker" else "Spread −Θ(N)"
        flows = ("zero final mark and reward" if immediate else "mark −Θ(bL), reward +Θ(E[Q])")
        roi = ("Coefficients of H(z)ⁿ, ROI index × U/(144C). Sum strictly negative, invert CDF, "
               "split the cutoff atom for signed ES.")
        scale = (f"Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew {skew}, excess {excess} Θ(n⁻¹). "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES05 gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        final = "Zero, no break" if immediate else "Negative Θ(bL/m)"
        result[mode] = {
            "Edge rate": ("mU/A, m=B−bL from §8.", "Signed Θ((B−bL)U/A). Idle zero.", "exact"),
            "Sources of edge": ("E[4a+l−2ia−2f(a+l)+aJₐj+lJz+P(Q,W)−cD] U/A.",
                                f"{spread}, basis +Θ(N), fees −Θ(fN), {flows}, messages −Θ(cE[D]) "
                                "in U per visit. Other flows and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].",
                              "Positive Θ(NU²/A) at fixed margins and interior mark risks. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AN)) locally. Idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.",
                                 ("Zero" if immediate else "Positive Θ(A) locally")+". Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", excess.capitalize()+" Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near a regular zero from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R with E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary. Idle infinite.", "numeric"),
            "Tail class": ("Bounded movements and payment per appointment and epoch.",
                           "Fixed-date extremes ±Θ(nU) over n epochs. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2z₀ Cov(Y,Z²)/(τ Var(Z²)).",
                                            "Negative Θ(z₀/τ) locally. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Absolute masses O₁,O₂ split equally by sign, RMS z₀√(O₁+4O₂), relaxation 0.",
                          "RMS +Θ(z₀√N), bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("2m_init P₀z₀ with operating credit.",
                        "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E_d=d(m_{d+1}−m_d)/m_d at size cap d.",
                         ("Zero after one" if immediate else "Second lot +Θ(U/A), zero beyond two")+
                         ". Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Final RMS J/√2. E=−bL/m, J*=2B/(ηL) for L>0.",
                                       final+("" if immediate else ", break +Θ(B/(ηL)) interpolated")+
                                       ". Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Final sign bias η. E=−bL/m, η*=2B/(JL) for L>0.",
                                     final+("" if immediate else ", no feasible zero")+". Idle E undefined.", "exact"),
            "Flow sensitivity": ("Early sweep intensity r/A. E=1−m(0)/m at fixed forecast.",
                                 ("Positive Θ(r/m)" if mode == "maker" else "Zero")+
                                 ", no break. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Common f. E=−2fN/m. Last active bound in §8.",
                                "Negative Θ(fN/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u′/v′ reduced. Retain min(u′,1+⌊v′/16⌋)/u′.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable aligned rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Read the dated ledger, price at most three sizes.",
                               "Θ(1) at fixed depth.", "exact"),
            "Memory": ("One score, one outstanding order, preceding receipt batch.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Load published rules and prescribed probabilities.",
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
