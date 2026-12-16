"""M09. Admit the marginal lot only after pricing an actual isolated-account close."""

import argparse
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def policy(state, env, mode, *, clip=2, hazard=Fraction(1, 128)):
    """Only the published maintenance fraction and the opening statement enter the stress test."""
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("expected a mode and a positive whole-lot request")
    if not fw._band_input(hazard) or not 0 <= hazard <= 1:
        raise ValueError("expected an adverse tail probability")
    law = env.customer_demand
    if not isinstance(law, fw.MarginSession):
        return ()
    if state is law:
        return partial(policy, clip=clip, hazard=hazard)
    if (not isinstance(state, fw.MarginWindow) or not fw._reported_number(state.maintenance)
            or state.maintenance not in (1/32, 1/8)):
        return ()
    view = state.report
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not fw.renewed_fixed_book(image, env)
            or not all(map(fw._reported_number, (view.time, image.source, image.account.margin_equity,
                                                 view.inventory, state.lag)))
            or state.lag < 0 or image.account.message_slots != 1 or image.touch.ask-image.touch.bid != 2):
        return ()
    num, grid = fw._band_number, env.grid
    t, h = num(image.source), num(law.slot)
    phase = t % (4*h)
    expiry = t+3*h/4
    if (num(image.account.message_reset) != t+h or not law.in_window(image.source, view.time, env)
            or fw._add_units(float(t+h/4), state.lag) != view.time or num(float(expiry)) != expiry):
        return ()
    tick, lot = num(grid.tick), num(grid.lot)
    m, k, c = num(env.maker_fee)/tick, num(env.taker_fee)/tick, num(env.new_cost)/(lot*tick)
    mark = num(image.perp_mark)/tick
    center = (int(image.touch.bid)+1)
    balance = num(image.account.margin_equity)/(lot*tick)
    held = num(view.inventory)/lot
    if held:
        if (phase != 3*h or abs(held) not in (1, 2) or mark not in (98, 100, 102) or center != mark
                or balance-c < abs(held)*mark*num(env.initial_margin)):
            return ()
        side = -1 if held > 0 else 1
        bound = tick*(mark+side*(1+k))
        return (fw.QuoteIntent(side, bound, abs(view.inventory), reduce_only=True, good_through=float(expiry)),)
    if (phase != h or mark != 100 or abs(mark-center) not in (2, 3)
            or not law.supports_visit(image.source, phase=1)
            or not law.supports_lag(env, state.lag, (1, 3), origin=float(t-h))):
        return ()
    side = 1 if center < mark else -1
    for n in range(min(2, clip), 0, -1):
        # For two lots the stop consumes the entire position, including lot one.
        haircut = num(hazard)*(2*(27+law.width)+1) if n == 2 else 0
        bound = tick*(mark-side*(1+k+max(2*c, haircut)))
        size = grid.units(n)
        order = fw.mode_order(mode, side, bound, size, image.touch, grid, image.account.maker_fee,
                              image.account.taker_fee, False, float(expiry))
        if order is None:
            continue
        immediate = order.kind == "ioc"
        if not immediate and order.limit != center:
            continue
        gain = abs(mark-center)-(1+k if immediate else m)
        worst = side*(mark-order.limit)-(k if immediate else m)
        if balance-c < n*max(0, num(env.initial_margin)*mark-worst):
            continue
        # The worst recovered mark still has to finance the exit ticket and
        # the entire inventory while a reduce-only order is awaiting effect.
        if balance-2*c+n*(gain-2) < n*num(env.initial_margin)*(mark-2*side):
            continue

        def buffer(j, drop):
            return balance-c+j*(gain-drop-num(state.maintenance)*(mark-side*drop))

        if buffer(n, 18) < 0 or buffer(1, 27) < 0:
            continue
        return (fw.QuoteIntent(side, bound, size, good_through=float(expiry)),)
    return ()


def additional_markets():
    return {name: fw.margin_preset(name, tight=x, far=y, contra=p) for name, x, y, p in (
        ("Loose maintenance", .25, .25, .75), ("Frequent review", .75, .5, .5),
        ("Sparse contra flow", .5, .75, .125))}


def _kernel(env, mode, algorithm=policy):
    model = fw.MarginRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


def _statistics(env, mode, *, clip=2, hazard=Fraction(1, 128)):
    """Independent moments on the admission cells in §8, in tick-lots."""
    law, num = env.customer_demand, fw._band_number
    tick, unit = num(env.grid.tick), num(env.grid.cash_unit)
    m, k, c = num(env.maker_fee)/tick, num(env.taker_fee)/tick, num(env.new_cost)/unit
    if (m > k or k-m != Fraction(1, 8) or k < Fraction(1, 4) or c != Fraction(1, 16)):
        raise ValueError("use the common fee-shift experiment")
    occupancy = [Fraction(0)]*3
    raw = [Fraction(0)]*5
    volume = survived = stops = deficit = Fraction(0)
    spread = basis = fees = mark = tickets = penalty = Fraction(0)
    ell = (num(env.observation_delay)+num(env.effect_delay))/num(law.slot)
    for d, book in ((2, 1-law.far), (3, law.far)):
        for cap, mass in ((1, law.tight), (2, 1-law.tight)):
            p = book*mass
            for n in range(min(cap, clip), 0, -1):
                extra = num(hazard)*(55+2*law.width) if n == 2 else 0
                hurdle = 1+k+max(2*c, extra)
                cross = mode != "maker" and d-1-k >= hurdle
                if cross or (mode != "taker" and d-m >= hurdle):
                    break
            else:
                raw[0] += p
                continue
            filled = p if cross else p*law.contra
            miss = p-filled
            dead = filled*law.crash if n == 2 else 0
            live = filled-dead
            immediate = mode != "maker"
            f = k if cross else m
            g = k if immediate else m
            before = n*(d-int(cross)-f)-c
            normal = before-n*(int(immediate)+g)-c
            forced = before-n*(27+law.width+1+k)-1
            stops += dead
            deficit += dead*max(0, -42-forced)
            volume += n*filled
            survived += n*live
            basis += n*d*filled
            spread -= n*(int(cross)*filled+int(immediate)*live)
            spread -= (n*law.width+1)*dead
            fees -= n*(f*filled+g*live+k*dead)
            mark -= n*(2*law.active*law.response*live+27*dead)
            tickets -= c*(p+live)
            penalty -= n*dead
            start = ell if cross else Fraction(3, 4)
            end = 2+(ell if immediate else Fraction(3, 4))
            occupancy[n] += (live*(end-start)+dead*(1-start))/4
            for j in range(5):
                raw[j] += miss*(-c)**j+dead*forced**j
                for i in range(j+1):
                    shock = 1 if not i else (2*n)**i*law.active*(-law.response if i % 2 else 1)
                    raw[j] += live*math.comb(j, i)*normal**(j-i)*shock
    occupancy[0] = 1-sum(occupancy)
    total, mean, a, b, d = raw
    if total != 1 or mean != spread+basis+fees+mark+tickets+penalty:
        raise ArithmeticError("cash moments disagree with the margin ledger")
    var = a-mean**2
    skew = b-3*mean*a+2*mean**3
    kurt = d-4*mean*b+6*mean**2*a-3*mean**4-3*var**2
    return dict(cumulants=(mean, var, skew, kurt), occupancy=tuple(occupancy),
                stops=stops, deficit=deficit, volume=volume, survived=survived,
                spread=spread, fees=fees, fair_value_basis=basis, inventory_mark=mark,
                messages=tickets, liquidation_penalty=penalty)


def _regression(env, mode, n):
    law = env.customer_demand
    a = law.active
    denominator = fw._band_number(env.grid.tick)*(1-a+2*(n-1)*a)
    if not a or not denominator:
        return dict(status="unavailable", reason="squared change is constant")
    gamma = -_statistics(env, mode)["survived"]*law.response*(1-a)*fw._band_number(env.grid.lot)/denominator
    return dict(status="exact", beta=0., gamma=float(gamma))


def _conditional(state, env, mode, algorithm, horizon, theta):
    """Normal offset and forced-close transform at the three published appointments."""
    law = env.customer_demand
    if not isinstance(law, fw.MarginSession):
        return 0.
    t = theta*env.grid.cash_unit if theta is not None else None
    r, p, x, y = map(float, (law.crash, law.contra, law.tight, law.far))

    def branch(n, d):
        if mode == "taker" and d == 2:
            return 1. if t is not None else 0.
        enter = mode != "maker" and d == 3
        prob = 1. if enter else p
        charge = 1.25 if enter else .125
        good = n*(d-charge-(.125 if mode == "maker" else 1.25))-.125
        bad = 2*(d-charge-29.75)-.0625
        stop = r if n == 2 else 0.
        if t is None:
            return prob*((1-stop)*(good-n*.125)+stop*bad)-(1-prob)*.0625
        z = 2*n*t
        variation = .5+.5*(math.cosh(z)-.125*math.sinh(z))
        return ((1-prob)*math.exp(-t/16)+prob*((1-stop)*math.exp(t*good)*variation
                                              +stop*math.exp(t*bad)))

    value = sum(b*w*branch(n, d) for d, b in ((2, 1-y), (3, y)) for n, w in ((1, x), (2, 1-x)))
    steps = horizon/env.decision
    return steps*value*env.grid.cash_unit if t is None else steps*math.log(value)


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.MarginSession):
        model = fw.MarginRound(env.decision)
        states = model.states(env)
        mass = _statistics(env, mode)["occupancy"]
        calendar = {env.grid.shares(i): float(mass[abs(i)]/(2 if i else 1))
                    for i in range(-2, 3) if mass[abs(i)]}
        options = dict(calendar_inventory=calendar, inventory_extrema=max(calendar),
                       convexity_at=lambda h: _regression(env, mode, h/env.decision),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=2097152,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=1e-4) for d in (1, 30)})
        start = "funded and flat before the first maintenance announcement, no orders"
        unit, count = env.grid.cash_unit, 131072
        reserve = 2*unit
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no published isolated stress appointment"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without the isolated margin appointment"
        unit, count, reserve = 1., 64, 0.
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin, reserve)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.008, -.006, -.004, -.002, .002, .004, .006, .008)),
                 paths=count, seed=909061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_cells(env, mode):
    """Breaks on the common additive fee path. On each cell both legs cost the increment."""
    cells = []
    start = Fraction(0)
    for i in (28, 92, 192, 256, 604, 768):
        end = Fraction(i, 1024)
        e = fw.replace(env, maker_fee=float(Fraction(1, 8)+end),
                       taker_fee=float(Fraction(1, 4)+end))
        stats = _statistics(e, mode)
        change = 2*stats["volume"]
        right = stats["cumulants"][0]
        left = right+change*(end-start)
        if left > 0:
            zero = end+right/change if right <= 0 else None
            upper = zero if zero is not None else end
            if cells and cells[-1][1] == start and cells[-1][2]:
                start = cells.pop()[0]
            cells.append((start, upper, zero is None))
        start = end
    return " ∪ ".join(("[" if not lo else "(")+f"{lo},{hi}"+("]" if closed else ")")
                      for lo, hi, closed in cells)


def supplement(env, mode, algorithm, profile):
    limits = {"Time per event": "≤2 sizes, 2 stress marks, ≤1 ticket",
              "Memory": "1 tier, 1 balance, 1 signed position, 1 pending order", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.MarginSession):
        idle = "zero edge, undefined elasticity"
        return {**limits, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    a = _statistics(env, mode)
    m, v, *_ = a["cumulants"]
    N, L = a["volume"], a["survived"]
    U, A = env.grid.cash_unit, env.decision
    if not (m > 0 and math.isclose(m*U, profile["edge"]*A, rel_tol=1e-10)
            and math.isclose(v*U**2, profile["variance"]*A, rel_tol=1e-10)):
        raise ArithmeticError("margin settlement disagrees with the branch calculation")

    def mean(**changes):
        return _statistics(fw.replace(env, customer_demand=fw.replace(law, **changes)), mode)["cumulants"][0]

    first = _statistics(env, mode, clip=1)["cumulants"][0]
    diff = m-first
    flow = mean(contra=0)
    flow_zero = "positive on [0,1]" if flow > 0 else f"zero at p={-flow*law.contra/(m-flow)}"
    pre = mean(crash=0)
    r0 = pre*law.crash/(pre-m)
    d2 = 18**2*law.stress+27**2*law.crash
    vol = 2*d2*(m-pre)/(27**2*law.crash*m)
    adverse = 2*law.active*L
    eta0 = law.response+m/adverse
    tox = "formal zero outside [0,1] at " if eta0 > 1 else "zero at "
    return {**limits,
            "Capacity": (f"1→2 Δμ={float(diff*U/A):.8g}/s, E₁={float(diff/first):.8g}, "
                         f"E₂=0, maximum at {2 if diff > 0 else 1} lot request"),
            "Volatility sensitivity": (f"E={float(vol):.8g}, zero at r={r0}, "
                                       f"RMS={math.sqrt(18**2*law.stress+27**2*r0):.8g} ticks"),
            "Toxicity sensitivity": f"E={float(-adverse*law.response/m):.8g}, "+tox+str(eta0),
            "Flow sensitivity": f"E={float(1-flow/m):.8g}, {flow_zero}",
            "Fee sensitivity": (f"E={float(-2*N*fw._band_number(env.taker_fee)/m):.8g}, "
                                f"positive on {_fee_cells(env, mode)} ticks (§8)"),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/16={float(m*U/(16*A)):.8g}/s",
            "Latency class": "min through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    points = [dict(name=name, mode=mode) for name in markets for mode in fw.MODE_NAMES]
    base = points+[dict(p, grid=g) for p in points for g in ((.125, .25), (2., .5), (.5, 2.))]

    def market(p):
        law = markets[p["name"]].customer_demand
        fee = p.get("bump", 0)/1024
        env = fw.margin_preset(p["name"], tight=p.get("x", law.tight), far=p.get("y", law.far),
                               contra=p.get("p", law.contra), stress=p.get("a", law.stress),
                               crash=p.get("r", law.crash), active=p.get("b", law.active),
                               response=p.get("eta", law.response), width=p.get("w", law.width),
                               maker=.125+fee, taker=.25+fee)
        return fw.service_grid(env, *p["grid"]) if "grid" in p else env

    @lru_cache(None)
    def measure(e, mode, clip):
        return _kernel(e, mode, partial(policy, clip=clip))

    def live(p):
        return measure(market(p), p["mode"], p.get("clip", 2))

    def rate(p):
        return _statistics(market(p), p["mode"], clip=p.get("clip", 2))

    def coefficient(p):
        k = live(p)
        return k.cumulants()[p["j"]]*k.block_seconds/market(p).grid.cash_unit**(1+p["j"])

    def channel(p):
        k = live(p)
        return k.mean_channels()[p["channel"]]*k.block_seconds/market(p).grid.cash_unit

    @lru_cache(None)
    def observations(e, mode):
        model = fw.MarginRound(e.decision)
        result = dict(stops=0, deficit=0)
        times = [0., 0., 0.]
        for outcome, weight in e.customer_demand.outcomes(e):
            def receipt(stopped, deficit):
                result["stops"] += weight*stopped
                result["deficit"] += weight*deficit/e.grid.cash_unit

            _, _, seconds, residual = model.settle(e, mode, policy, *outcome, audit=receipt)
            if residual:
                raise ArithmeticError("unmatched contract")
            for q, t in seconds.items():
                times[e.grid.lot_count(abs(q))] += float(weight)*t/e.decision
        result["occupancy"] = times
        return result

    def observed(p):
        return observations(market(p), p["mode"])

    def paid_mean(p):
        return sum(w*sum(c) for w, c in live(p)._exact_atoms)/fw._band_number(market(p).grid.cash_unit)

    def preference(p):
        # One forced leg is an entire two-lot market order.
        low = ((1-1/128)*math.exp(-3.375/128)+math.exp(55.8125/128)/128)
        return (1-p["x"])*low+p["x"]*math.exp(-1.625/128)

    changes = [dict(p, **extra) for p in points for extra in (
        {"clip": 1}, {"clip": 3}, {"r": 0}, {"r": .25}, {"eta": 0}, {"eta": 1},
        {"p": 0}, {"p": 1}, {"w": 5}, {"w": 13})]
    fees = [dict(p, bump=d+i) for p in points for d in (28, 92, 128, 192, 256, 604, 768)
            for i in (-1, 0, 1)]
    switches = (.0287442948124378, .043589931686912, .03273854354864)
    frontier = [dict(p, j=j, p=switches[i//3]+offset) for i, p in enumerate(points)
                for offset in (-.000001, .000001) for j in (0, 1)]
    frontier += [dict(p, j=j, x=.25, y=.75, b=.125, r=1/2048, p=z+offset) for p in points[:3]
                 for z in (.1074993864644, .1591684331356) for offset in (-.000001, .000001)
                 for j in (0, 1)]
    rivals = [dict(points[0], x=x, y=0, a=a, b=0, p=1) for x in (.4, .5, .6) for a in (.4, .5, .6)]
    return {
        "ledger": dict(points=[dict(p, channel=c) for p in base for c in
                               ("spread", "fees", "fair_value_basis", "inventory_mark", "messages",
                                "liquidation_penalty")],
                       formula=lambda p: rate(p)[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, j=j) for p in base for j in range(4)],
                        formula=lambda p: rate(p)["cumulants"][p["j"]], reference=coefficient),
        "calendar": dict(points=[dict(p, j=j) for p in base for j in range(3)],
                         formula=lambda p: rate(p)["occupancy"][p["j"]],
                         reference=lambda p: observed(p)["occupancy"][p["j"]]),
        "stopped": dict(points=[dict(p, measure=k) for p in base for k in ("stops", "deficit")],
                        formula=lambda p: rate(p)[p["measure"]], reference=lambda p: observed(p)[p["measure"]]),
        "convexity": dict(points=[dict(p, n=n) for p in base for n in (1, 2, 8)],
                          formula=lambda p: _regression(market(p), p["mode"], p["n"])["gamma"],
                          reference=lambda p: fw.joint_convexity(live(p), p["n"]*market(p).decision, 0)["gamma"]),
        "frontier": dict(points=frontier, formula=lambda p: rate(p)["cumulants"][p["j"]], reference=coefficient),
        "changes": dict(points=changes, formula=lambda p: rate(p)["cumulants"][0], reference=paid_mean),
        "fees": dict(points=fees, formula=lambda p: rate(p)["cumulants"][0], reference=paid_mean),
        "preference": dict(points=rivals, formula=preference,
                           reference=lambda p: live(p).finite(240., -1/128, initial=0)),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        size = {"maker": "positive", "taker": "negative", "mixed": "positive only on Loose maintenance"}[mode]
        flow = {"maker": "Positive Θ(1), positive zero crossing", "taker": "Zero, no crossing",
                "mixed": "Positive Θ(1), no crossing"}[mode]
        roi = ("Mass [zʲ]H(z)ⁿ at jU/(16C) on operating credit. Use j<0 for loss and fractional ES atom.")
        scale = ("n=T/A large, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew −Θ(n⁻½), excess +Θ(n⁻¹), "
                 "outer quantile offsets ±Θ(SD), median offset o(SD), ES offset −Θ(SD), "
                 "−log loss +Θ(Tι). Idle return zero, shape undefined.")
        result[mode] = {
            "Edge rate": ("mU/A for the full visit including forced executions.",
                          "Signed Θ((B−rD)U/A) with B=m(0), D the crash cost. Idle zero.", "exact"),
            "Sources of edge": ("E[nd−spread cost−fees+variation−tickets−penalty] U/A, §8. Carry and rewards zero.",
                                "Basis +Θ(N), fees −Θ(N), tickets −Θ(cP), penalty −Θ(H), "
                                "variation −Θ(aηL+H), spread −Θ(I+wH) per visit in tick-lots. Idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[Y²]−m².",
                              "Positive Θ(NU²/A) locally with nondegenerate shocks. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AN)). Idle undefined.", "exact"),
            "Signed skew time": ("A sgn(k₃)k₃²/V³.", "Negative Θ(A) near presets. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", "Positive Θ(A) near presets. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0, operating.",
                                       "Positive Θ(m²/(AV)) near regular break-even from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 with E exp(−RUY)=1, operating.",
                                  "Positive Θ(m/(VU)) at that boundary. Idle infinite.", "numeric"),
            "Tail class": ("Bounded cash and finite depth walk, including stops.",
                           "At n visits extrema ±Θ(nU). Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−Lηz₀/tick for the terminal two-tick shock.",
                                            "Negative Θ(Lηz₀/tick). Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("No positive horizon at a single renewal state.",
                                              "Undefined at zero memory, including idle.", "exact"),
            "Inventory": ("O₁,O₂ split equally by sign. RMS z₀√(O₁+4O₂), τ=0.",
                          "RMS +Θ(z₀√N), reachable bound +Θ(z₀). Idle zero.", "exact"),
            "Capital": ("2m_init S₀z₀ plus 2U on the margin visit, opening margin alone elsewhere.",
                        "Positive Θ(m_init S₀z₀) at fixed reserve ratio.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("Eᵢ=i(mᵢ₊₁−mᵢ)/mᵢ with the same two-lot wallet.",
                         "Second increment Θ(U/A), "+size+". Zero above two. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Interim RMS v²=18²s+27²r, E=−2v²D/(27²m), r₀=B/D.",
                                       "Negative Θ(v²D/(27²m)), r₀ +Θ(B/D). Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("E=−2aηL/m, η₀=η+m/(2aL).",
                                     "Negative Θ(aηL/m), positive threshold when feasible. Idle E undefined.", "exact"),
            "Flow sensitivity": ("Outside contra rate 2p/A, E=1−m(p=0)/m.",
                                 flow+" locally. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Shift both by (surcharge factor−1)f_T. E=−2N f_T/m. Reprice at each step.",
                                "Negative Θ(N f_T/m), fee limits +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v′ reduced, retained fraction min(u,1+⌊v′/16⌋)/u.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Last profitable rational timer in the aligned test domain through 300 s.",
                              "Minutes, +Θ(mU/Δ) above A. Idle none.", "exact"),
            "Time per event": ("Check the live statement, margin tests, clip and reservation.",
                               "Θ(1) at fixed depth.", "exact"),
            "Memory": ("One signed commitment, account and schedule.", "Θ(1) beyond the book.", "exact"),
            "Offline cost": ("Read the fixed stress terms.", "Θ(1) initialization without a solve.", "exact")}
    return result


def verification_cases():
    extra = additional_markets()
    evaluations = {mode: {} for mode in fw.MODE_NAMES}
    timing = {mode: [] for mode in fw.MODE_NAMES}

    def record(view, market, role):
        timing[role].append((view, market))
        return policy(view, market, role)

    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env, mode)
            model = case["model"]
            timing[mode].append((model.observe(0, env), env))
            if name in extra:
                for outcome, _ in env.customer_demand.outcomes(env):
                    for lag in (0., env.customer_demand.slot/4):
                        model.settle(env, mode, record, *outcome, lag=lag)
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims())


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
