"""M19. Pay only for attainable extra fills within the unlocked suffix."""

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
num = fw._band_number


def additional_markets():
    return {name: fw.suffix_preset(name, far=a, reach=r, move=j)
            for name, j, r, a in (("Deep sweeps", 7, 11/16, 15/16),
                                  ("Rare reach", 8, 1/8, 1/8),
                                  ("Split entry", 5, 1/2, 3/4))}


@lru_cache(maxsize=128)
def _terms(env):
    return (env.customer_demand.reach, num(env.news_move)*num(env.informed_probability)/2)


def _charge(price, rate):
    return Fraction(price*rate, 100_000_000)


@lru_cache(maxsize=256)
def _choice(env, mode, side, d, young, launch, forecast):
    """Rank only changes at the two smallest strict improvements in rate."""
    law = env.customer_demand
    r, loss = _terms(env) if forecast is None else forecast
    c = num(env.new_cost)
    g = d-2*num(env.maker_fee)-c-loss-int(mode == "taker")
    price = int(env.capital_mark)-side*d
    score, winner = 0, (SKIP, 0)
    if mode != "taker":
        rates = [(0, Fraction(5, 8) if launch else r)]
        if launch:
            rates.append((law.low, Fraction(7, 8)))
            if young:
                rates.append((law.high, Fraction(31, 32)))
        for rate, reach in rates:
            net = reach*g-c-_charge(price, rate)
            if net > score:
                score, winner = net, (POST, rate)
    if mode != "maker" and g-1-c > score:
        return IOC, 0
    return winner


def _opening(view, env, side, price, origin, sent):
    """Two dated public adds at the occupied price, checked before using their ages."""
    if len(view.book_events) != 2 or view.trades or view.notices or view.inventory:
        return None
    early, recent = view.book_events
    if (not isinstance(early, fw.PublicBookEvent) or not fw._reported_number(early.source)
            or not fw._same_receipt(recent, fw.PublicBookEvent(fw._add_units(origin, .94), "add", side, price, 1))):
        return None
    young = early.source == fw._add_units(origin, .84)
    when = fw._add_units(origin, .84 if young else .63)
    if not fw._same_receipt(early, fw.PublicBookEvent(when, "add", side, price, 1)):
        return None
    due = num(env.effect_at(sent))
    window = num(env.passive_priority.window)
    if not (due-window < num(recent.source) and (due-window < num(when)) == young):
        return None
    return young


def _filled(state, env, mode, dates, balance, forecast):
    view, old, side = state.report, state.previous, int(state.side)
    source, sent, cutoff = dates[0]
    if (not isinstance(old, fw.KnownOrder) or not isinstance(old.order, fw.Instruction)
            or not fw._integer(old.identifier) or old.identifier <= 0
            or not fw._integer(old.remaining) or old.remaining != 1 or old.status != "pending"
            or old.cancel_due is not None or not fw._reported_number(old.submitted) or old.submitted != sent):
        return False
    order, oid = old.order, int(old.identifier)
    if (not all(map(fw._integer, (order.side, order.lots, order.limit, order.priority_rate)))
            or order.side != side or order.lots != 1 or order.reduce_only is not False
            or order.kind not in ("post_only", "ioc") or order.expiry_clock != "time"
            or not fw._reported_number(order.good_through) or order.good_through != cutoff):
        return False
    k = int(order.kind == "ioc")
    rate = int(order.priority_rate)
    price = int(order.limit)-side*k
    d = side*(100-price)
    if (d not in (2, 4) or state.launch and d != 4
            or not any(_choice(env, mode, side, d, age, state.launch, forecast) == (k, rate)
                       for age in (False, True))):
        return False
    if state.launch and balance+_charge(price, rate) != Fraction(1, 2):
        return False
    due = env.effect_at(sent)
    fill = fw.OrderNotice(due if k else cutoff, oid, "taker_fill" if k else "maker_fill",
                          side, int(order.limit), 1, 0, env.maker_fee)
    receipts = (fill,) if k else (fw.OrderNotice(due, oid, "live", side, None, 0, 1), fill)
    return (fw._same_receipt(view.last_fill, fill) and len(view.notices) == len(receipts)
            and all(map(fw._same_receipt, view.notices, receipts)))


def policy(state, env, mode, *, forecast=None):
    if mode not in fw.MODE_NAMES:
        raise ValueError("invalid mode")
    law = env.customer_demand
    if not isinstance(law, fw.SuffixSession) or not isinstance(env.passive_priority, fw.PassivePriority):
        return ()
    if forecast is not None:
        if (not isinstance(forecast, tuple) or len(forecast) != 2 or not all(map(fw._band_input, forecast))
                or not 0 <= forecast[0] <= 1 or forecast[1] < 0):
            raise ValueError("invalid reach or jump cost forecast")
        forecast = tuple(map(num, forecast))
    if state is law:
        return partial(policy, forecast=forecast)
    if (not isinstance(state, fw.SuffixWindow) or type(state.launch) is not bool
            or not fw._integer(state.side) or state.side not in (-1, 1)):
        return ()
    view, side = state.report, int(state.side)
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or image.external_fifo is not False
            or not all(isinstance(x, tuple) for x in (view.trades, view.notices, view.book_events, image.priority_stake))
            or len(image.priority_stake) != 4 or not all(map(fw._reported_number, image.priority_stake))
            or not all(map(fw._reported_number, (image.source, image.perp_mark, view.time,
                                                 view.inventory, image.account.margin_equity)))):
        return ()
    stamp, units, pending, conversion = image.priority_stake
    balance = num(units)
    if stamp != image.source or pending or conversion != 1 or not 0 <= balance <= Fraction(1, 2):
        return ()
    slot, offset = divmod(num(image.source)-1, 120)
    if offset or slot < 0:
        return ()
    i, origin = slot%2, (slot-slot%2)*120
    dates = law.dispatch(env, origin, state.lag)
    acc = image.account
    if (not dates or dates[i][:2] != (image.source, view.time) or acc.message_slots != 4
            or acc.message_reset != origin+120*(i+1) or acc.tier_eligible is not False
            or acc.reward_eligible is not False or acc.fee_until is not None
            or not fw.fixed_share_fee(acc.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(acc.taker_fee, env.taker_fee)
            or mode == "taker" and balance != Fraction(1, 2)
            or not state.launch and mode != "taker" and balance > Fraction(1, 5)):
        return ()
    levels = image.best_two_levels()
    if not levels or any(len(v) != 2 for v in levels):
        return ()
    if not i:
        own, opposite = levels if side == 1 else levels[::-1]
        price = int(own[0][0])
        d = side*(100-price)
        if (state.previous is not None or image.perp_mark != 100 or d not in (2, 4)
                or state.launch and (d != 4 or balance != Fraction(1, 2))
                or own != ((price, 3), (price-side, 6))
                or opposite != ((price+side, 6), (price+2*side, 6))
                or view.last_fill is not None and (fw.delivered_fill(view.last_fill, view.time, env) is None
                                                  or view.last_fill.source >= origin)):
            return ()
        young = _opening(view, env, side, price, origin, view.time)
        if young is None:
            return ()
        role, rate = _choice(env, mode, side, d, young, state.launch, forecast)
        if role == SKIP or _charge(price, rate) > balance:
            return ()
    else:
        price = int(image.perp_mark)
        if (view.inventory != side or price != image.perp_mark or abs(price-100) not in (0, env.news_move)
                or levels != tuple(((price-s, 6), (price-2*s, 6)) for s in (1, -1))
                or not _filled(state, env, mode, dates, balance, forecast)):
            return ()
        side, role, rate = -side, int(mode == "taker"), 0
    reservation = price+side*(role+num(env.maker_fee))
    return (fw.QuoteIntent(side, reservation, 1., reduce_only=bool(i),
                           good_through=dates[i][2], priority_rate=rate),)


def _kernel(env, mode, algorithm=policy, *, operating=False):
    model = fw.SuffixRound(env.decision)
    states = model.states(env)
    return fw.compile_policy(model, states[1:] if operating else states, env, mode, algorithm)


@lru_cache(maxsize=128)
def _statistics(env, mode, launch=False, forecast=None):
    """Conditional accounting from a single reach probability per admissible placement."""
    law = env.customer_demand
    f, c = num(env.maker_fee), num(env.new_cost)
    far = 1 if launch else law.far
    J, eta = num(env.news_move), num(env.informed_probability)
    e = int(mode == "taker")
    atoms = {}
    F = K = X = basis = paid = held = Fraction(0)
    for side in (-1, 1):
        for d, prob in ((2, 1-far), (4, far)):
            if not prob:
                continue
            for young in (False, True):
                u = Fraction(prob, 4)
                role, rate = _choice(env, mode, side, d, young, launch, forecast)
                if role == SKIP:
                    atoms[0] = atoms.get(0, 0)+u
                    continue
                bill = _charge(100-side*d, rate)
                q = (1 if role else law.reach if not launch else
                     Fraction(31, 32) if young and rate >= law.high else
                     Fraction(7, 8) if rate >= law.low else Fraction(5, 8))
                F += q*u
                K += (1+q)*u
                X += (role+e)*q*u
                paid += bill*u
                basis += q*u*(d-Fraction(1, 2))
                held += q*u*(Fraction(1, 2)+Fraction(role-e, 4000))
                if q < 1:
                    miss = -bill-c
                    atoms[miss] = atoms.get(miss, 0)+u*(1-q)
                for z in (-1, 0, 1):
                    w = u*q*((1-z*eta)/4 if z else Fraction(1, 2))
                    y = d-role-e-2*f-2*c-bill+J*z
                    if w:
                        atoms[y] = atoms.get(y, 0)+w
    mean = sum(p*y for y, p in atoms.items())
    channel = dict(spread=F/2-X, fees=-2*f*F, fair_value_basis=basis, inventory_mark=-eta*J*F/2,
                   messages=-c*K, priority_fees=-paid)
    if sum(atoms.values()) != 1 or sum(channel.values()) != mean:
        raise ArithmeticError("suffix payments do not reconcile")
    v, k3, m4 = (sum(p*(y-mean)**k for y, p in atoms.items()) for k in (2, 3, 4))
    return dict(cumulants=(mean, v, k3, m4-3*v*v), one=held, lots=F, atoms=atoms,
                gamma=-eta*F/(3*J), **channel)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.SuffixSession):
        return 0.
    visits = horizon/env.decision

    def value(first):
        s = _statistics(env, mode, first)
        if theta is None:
            return float(s["cumulants"][0])
        return math.log(math.fsum(float(p)*math.exp(theta*float(y)) for y, p in s["atoms"].items()))

    return value(True)+(visits-1)*value(False)


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.SuffixSession):
        model = fw.SuffixRound(env.decision)
        states = model.states(env)
        held = float(_statistics(env, mode)["one"])
        calendar = {0.: 1-held, 1.: held/2, -1.: held/2}
        bins = 131072 if mode == "taker" else 1048576
        options = dict(calendar_inventory=calendar, inventory_extrema=1.,
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=bins,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat at the launch before the suffix is announced, half a token unreserved"
        stake, count = env.passive_priority.token_units*env.passive_priority.token_mark, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no funded suffix service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        stake, count = 0., 64
    cap = env.grid.lot
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)+stake
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=(-.02, -.015, -.01, -.005, .005, .01, .015, .02),
                 paths=count, seed=1907013)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _flow(env, mode):
    def mean(r):
        actual = fw.replace(env, customer_demand=fw.replace(env.customer_demand, reach=r))
        return _statistics(actual, mode, False, _terms(env))["cumulants"][0]
    return mean(0), mean(1)


def _fee_stop(env, mode):
    law = env.customer_demand
    loss = _terms(env)[1]
    c = num(env.new_cost)
    d = 4 if law.far else 2
    hurdles = []
    if mode != "taker" and law.reach:
        hurdles.append((d-c-c/law.reach-loss)/2)
    if mode != "maker":
        hurdles.append((d-2*c-1-int(mode == "taker")-loss)/2)
    return max(hurdles, default=0)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "2 dated additions, ≤4 entry alternatives plus omission",
                 "Memory": "1 ticket, 1 stake statement, 2 reports", "Offline cost": "0 s solve"}
    if not isinstance(env.customer_demand, fw.SuffixSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _statistics(env, mode)
    m, v, *_ = stats["cumulants"]
    A = env.decision
    if (not math.isclose(float(m)/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("conditional calculation disagrees with the operating class")
    if not m or not stats["inventory_mark"]:
        raise ValueError("the reported elasticities require positive trading and adverse jump risk")
    E = stats["inventory_mark"]/m
    stop = 1-1/E
    eta = stop*num(env.informed_probability)
    jump = stop*num(env.news_move)
    low, high = _flow(env, mode)
    r = env.customer_demand.reach
    if low+r*(high-low) != m:
        raise ArithmeticError("queue reach decomposition failed")
    root = low/(low-high) if low != high else None
    boundary = f"zero r={root}" if root is not None and 0 <= root <= 1 else "no zero"
    return {**resources, "Capacity": "E₁=0, next adds 0/s, one eligible lot",
            "Volatility sensitivity": f"E={float(E):.8g}, zero multiplier {float(stop):.8g}, "
                                      f"jump ticks [{math.floor(jump)}, {math.ceil(jump)}]",
            "Toxicity sensitivity": f"E={float(E):.8g}, {'formal ' if eta>1 else ''}zero η={float(eta):.8g}",
            "Flow sensitivity": f"E={float(r*(high-low)/m):.8g}, r slope {float(high-low)/A:.8g}/s, {boundary}",
            "Fee sensitivity": (f"E={float(stats['fees']/m):.8g}, slope "
                                f"{float(-2*stats['lots']/A):.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/4000={float(m/(4000*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    cases = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def inputs(p):
        e = markets[p["name"]]
        actual = fw.suffix_preset(e.name, far=e.customer_demand.far, reach=p.get("reach", e.customer_demand.reach),
                                  fee=p.get("fee", e.maker_fee), adverse=p.get("eta", e.informed_probability),
                                  move=p.get("jump", e.news_move))
        return actual, p["mode"], _terms(e) if p.get("hold") else None

    @lru_cache(maxsize=128)
    def physical(e, mode, forecast, operating):
        return _kernel(e, mode, partial(policy, forecast=forecast), operating=operating)

    def source(p, op=False):
        return physical(*inputs(p), op)

    def recurrent(p):
        return source(p).long_run_class()[1]

    def estimate(p):
        e, mode, forecast = inputs(p)
        return _statistics(e, mode, p.get("launch", False), forecast)

    def column(p):
        k = source(p)
        j = k.labels.index(p["channel"])
        start = 0 if p["launch"] else 2
        return sum(w*cash[j] for s, (w, cash) in zip(k.source, k._exact_atoms) if s == start)

    def occupied(p):
        env, mode, _ = inputs(p)
        model = fw.SuffixRound(env.decision)
        total = 0.
        for outcome, w in env.customer_demand.outcomes(env, False):
            _, _, times, residual = model.settle(env, mode, policy, 2, *outcome)
            if residual:
                raise ArithmeticError("unsettled closing instruction")
            total += float(w)*sum(t for q, t in times.items() if q)/env.decision
        return total

    def flow(p):
        a, b = _flow(markets[p["name"]], p["mode"])
        return a+(b-a)*num(p["reach"])

    def operating(p):
        k = source(p, True)
        return k.cumulants()[0]*k.block_seconds

    def finite(p):
        k = source(p)
        values = fw.finite_moments(k, 8*k.block_seconds, 0)["cumulants"]
        return values[p["index"]]

    def risk(p):
        return sum(max(0, Fraction(37, 8)-y)*w for y, w in estimate(p)["atoms"].items())

    def shortfall(p):
        k = source(p)
        return sum(w*max(0, Fraction(37, 8)-sum(cash)) for s, (w, cash) in zip(k.source, k._exact_atoms)
                   if s == 0)

    moments = [dict(p, index=j) for p in cases for j in range(4)]
    moves = [dict(p, **kw) for p in cases for kw in (
        dict(jump=9, hold=True), dict(eta=1, hold=True), dict(fee=.25))]
    for p in cases:
        fee = _fee_stop(markets[p["name"]], p["mode"])
        # Enclose a nonterminating boundary by successive quoted decimals.
        for delta in (-1, 0, 1):
            moves.append(dict(p, fee=(math.ceil(fee*65536)+delta)/65536))
    return {
        "ledger": dict(points=[dict(p, channel=k, launch=x) for p in cases for x in (True, False)
                               for k in ("spread", "fees", "fair_value_basis", "inventory_mark",
                                         "messages", "priority_fees")],
                       formula=lambda p: estimate(p)[p["channel"]], reference=column),
        "moments": dict(points=moments, formula=lambda p: estimate(p)["cumulants"][p["index"]],
                        reference=lambda p: 240*recurrent(p).cumulants()[p["index"]]),
        "launch": dict(points=moments, formula=lambda p: (estimate(dict(p, launch=True))["cumulants"][p["index"]]
                                                          +7*estimate(p)["cumulants"][p["index"]]),
                       reference=finite),
        "calendar": dict(points=cases, formula=lambda p: estimate(p)["one"], reference=occupied),
        "convexity": dict(points=cases, formula=lambda p: estimate(p)["gamma"],
                          reference=lambda p: fw.joint_convexity(recurrent(p), 240, "stationary")["gamma"]),
        "flow": dict(points=[dict(p, reach=r, hold=True) for p in cases for r in (0, .25, .5, 1)],
                     formula=flow, reference=operating),
        "changes": dict(points=moves, formula=lambda p: estimate(p)["cumulants"][0], reference=operating),
        "preference": dict(points=[dict(p, launch=True) for p in cases], formula=risk, reference=shortfall)}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        excess = {"maker": "Negative on Deep, positive elsewhere",
                  "taker": "Positive on Rare, negative elsewhere", "mixed": "Negative"}[mode]
        flow = {"maker": "Positive Θ(r/m), break +Θ(c) locally.",
                "taker": "Zero, no break.",
                "mixed": "Zero on Rare, positive Θ(r(1−a)/m) elsewhere, no break."}[mode]
        spread = "+" if mode == "maker" else "−"
        roi = ("Coefficient of xᵏ in G₀(x)G(x)ⁿ⁻¹ pays kU/(80C). Sum k<0, invert CDF, "
               "split mass at 5% for signed ES.")
        scale = ("Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess signed Θ(n⁻¹) as T₄. "
                 "Outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), −log loss +Θ(Tι). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A, operating m=E[Y].", "Signed Θ((M−B)U/A), idle zero.", "exact"),
            "Sources of edge": ("E[L(D−½)+L(½−j−e)−2fL+LJz−cK−d] U/A.",
                                f"Basis +Θ(F), spread {spread}Θ(F), fees −Θ(fF), mark −Θ(B), "
                                "tickets −Θ(c E[K]) per visit in U. Priority −Θ(d) on paid launch only. Others and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].", "Positive Θ(FU²/A) locally, idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally, idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", "Positive Θ(A) locally, idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", excess+", Θ(A) locally, idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(uY)/A over u≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above, idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary, idle infinite.", "numeric"),
            "Tail class": ("Bounded offsets, ≤2 tickets, one bid and one shock.",
                           "Extremes ±Θ(nU) over n visits, idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−ηFz₀/(3Jτ).",
                                            "Negative Θ(ηFz₀/(Jτ)), idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Needs a positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Mass w/2 per sign, rest flat. RMS z₀√w, bound z₀, relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), idle zero.", "exact"),
            "Capital": ("m_init P₀z₀ plus committed tokens G₀P_g.", "Positive Θ(m_init P₀z₀+G₀P_g), no idle stake.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("E₁=(m(2)−m(1))/m(1). One slot.", "Zero increment beyond one, idle E undefined.", "exact"),
            "Volatility sensitivity": ("Multiply J by λ. E=−B/m, λ*=M/B.",
                                       "Negative Θ(B/m), interpolated break +Θ(M/B). Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Vary η. E=−B/m, zero ηM/B if feasible.",
                                     "Negative Θ(B/m), threshold +Θ(M/(JF)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("E=r(m₁−m₀)/m, zero m₀/(m₀−m₁) when feasible.", flow+" Idle E undefined.", "exact"),
            "Fee sensitivity": ("Reprice both fees. E=−2fF/m, stop f≥f* in §8.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=x/y reduced. Retain min(x,1+⌊y/4000⌋)/x.",
                                     "Drop −Θ(mU/A) either side of A, idle zero.", "exact"),
            "Latency class": ("Largest profitable rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check two timestamps and compare ≤5 entries.",
                               "Θ(1) on bounded reports.", "exact"),
            "Memory": ("One previous ticket and bounded history.", "Θ(1) retained fields.", "exact"),
            "Offline cost": ("Direct comparison of rank increments.", "Zero offline solve, Θ(1) setup.", "exact")}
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
                for state in (0, 2):
                    for outcome, _ in env.customer_demand.outcomes(env, not state):
                        for lag in (0., .06):
                            model.settle(env, mode, record, state, *outcome, lag=lag)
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
