"""M08. Value the eligible portion of an order at a discrete funding settlement."""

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


def policy(state, env, mode, *, clip=2, reserve=None):
    """At entry reserve a paid exit. A second passive lot can miss the payment."""
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("expected a mode and a positive whole-lot request")
    if reserve is not None and (not fw._band_input(reserve) or reserve < 0):
        raise ValueError("expected a nonnegative anticipated mark loss in ticks")
    law = env.customer_demand
    if not isinstance(law, fw.FundingSession):
        return ()
    if state is law:
        return partial(policy, clip=clip, reserve=reserve)
    if not isinstance(state, fw.FundingWindow):
        return ()
    view = state.report
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not fw.renewed_fixed_book(image, env)
            or not all(map(fw._reported_number, (view.time, image.source, view.inventory)))
            or image.account.message_slots != 1 or image.touch.ask-image.touch.bid != 2):
        return ()
    num = fw._band_number
    t, h = num(image.source), num(law.slot)
    grid, book = env.grid, image.touch
    mark, tick, lot = map(num, (image.perp_mark, grid.tick, grid.lot))
    if ((book.ask+book.bid)*tick != 2*mark or num(image.account.message_reset) != t+h
            or num(env.funding_period) != 4*h or not law.in_window(image.source, view.time, env)):
        return ()
    if (not fw._reported_number(state.lag) or state.lag < 0
            or num(state.lag)+num(env.effect_delay) > h/2
            or fw._add_units(float(t+h/4), state.lag) != view.time):
        return ()
    f, taker = num(env.maker_fee)/tick, num(env.taker_fee)/tick
    exit_cost = 1+taker
    reducing = bool(view.inventory)
    if reducing:
        held = num(view.inventory)/lot
        if t % (4*h) != 3*h or abs(held) not in (1, 2):
            return ()
        side, lots = (-1 if held > 0 else 1), int(abs(held))
        limit, expiry = mark+side*tick*exit_cost, t+3*h/4
    else:
        fixing = state.fixing
        if (t % (4*h) != h or not law.supports_visit(image.source, phase=1)
                or not law.supports_lag(env, state.lag, (1, 3), origin=float(t-h))
                or not isinstance(fixing, fw.FundingFixing)
                or not fw._reported_number(fixing.source) or num(fixing.source) != t
                or not fw._reported_number(fixing.settlement) or num(fixing.settlement) != t+h
                or not fw._integer(fixing.premium_ticks) or abs(int(fixing.premium_ticks)) not in (5, 14)):
            return ()
        cash = env.funding_cash(1, int(fixing.premium_ticks)*tick)
        side = 1 if cash > 0 else -1
        d, cost = abs(cash)/tick, num(env.new_cost)/(tick*lot)
        loss = law.active*law.response*num(env.news_move)/tick if reserve is None else num(reserve)
        room = d-loss-exit_cost-2*cost
        if room < f:
            return ()
        limit, expiry = mark+side*tick*room, t+h
        taking = mode != "maker" and room >= 1+taker
        second = taking or law.early*d >= loss+exit_cost+f+cost
        lots = min(clip, 1+int(second))
    if num(float(expiry)) != expiry:
        return ()
    size = grid.units(lots)
    order = fw.mode_order(mode, side, limit, size, book, grid, image.account.maker_fee,
                          image.account.taker_fee, reducing, float(expiry))
    if order is None:
        return ()
    return (fw.QuoteIntent(side, limit, size, reduce_only=reducing, good_through=float(expiry)),)


def additional_markets():
    return {name: fw.funding_preset(name, high=x, early=r) for name, x, r in (
        ("Occasional cap", .25, .25), ("Split settlement", .5, .5), ("Early second lot", .5, .875))}


def _kernel(env, mode, algorithm=policy):
    model = fw.FundingRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


def _statistics(env, mode, *, clip=2, reserve=None):
    """Integrate the four conditional moments analytically at the funded lot counts."""
    law, num = env.customer_demand, fw._band_number
    unit, tick = num(env.grid.tick)*num(env.grid.lot), num(env.grid.tick)
    maker, taker, c = num(env.maker_fee)/tick, num(env.taker_fee)/tick, num(env.new_cost)/unit
    jump = num(env.news_move)/tick
    b = jump*law.active*law.response
    penalty = b if reserve is None else num(reserve)
    raw = [Fraction(0)]*5
    exposure = spread = fees = funding = tickets = Fraction(0)
    residence = [Fraction(0)]*3
    ell = (num(env.observation_delay)+num(env.effect_delay))/num(law.slot)
    for sample, mass in ((5, 1-law.high), (14, law.high)):
        d = min(sample*num(env.funding_slope), num(env.funding_cap)*num(env.capital_mark)/tick)
        ioc = mode != "maker" and d >= penalty+2*(1+taker+c)
        if not ioc and (mode == "taker" or d < penalty+maker+1+taker+2*c):
            raw[0] += mass
            continue
        two = ioc or law.early*d >= penalty+maker+1+taker+c
        n = min(clip, 2 if two else 1)
        cross = int(ioc)+int(mode != "maker")
        tariff = cross*taker+(2-cross)*maker
        fill = mass if ioc else mass*law.contra
        miss = mass-fill
        tickets += mass+fill
        exposure += n*fill
        spread -= n*cross*fill
        fees -= n*tariff*fill
        # The first lot always qualifies. Only a passive second lot can be late.
        both = law.early if n == 2 and not ioc else Fraction(1)
        funding += fill*d*(1+(n-1)*both)
        duration = 2 if mode == "maker" or ioc else 2+ell-Fraction(3, 4)
        residence[n] += fill*duration/4
        if n == 2:
            residence[1] += fill*(1-both)/16
            residence[2] -= fill*(1-both)/16
        for k in range(5):
            raw[k] += miss*(-c)**k
            for paid, prob in ((n, both), (1, 1-both)):
                gain = paid*d-n*(tariff+cross)-2*c
                for j in range(k+1):
                    shock = 1 if not j else law.active*(-jump*n)**j*(law.response if j % 2 else 1)
                    raw[k] += fill*prob*math.comb(k, j)*gain**(k-j)*shock
    residence[0] = 1-sum(residence)
    total, m, r2, r3, r4 = raw
    if total != 1 or m != spread+fees+funding-b*exposure-c*tickets:
        raise ArithmeticError("the funding and variation accounts do not reconcile")
    v = r2-m*m
    k3 = r3-3*m*r2+2*m**3
    k4 = r4-4*m*r3+6*m*m*r2-3*m**4-3*v*v
    return dict(cumulants=(m, v, k3, k4), occupancy=tuple(residence), lots=exposure,
                spread=spread, fees=fees, inventory_mark=-b*exposure, funding=funding, messages=-c*tickets)


def _regression(env, mode, n):
    law = env.customer_demand
    a = law.active
    denominator = fw._band_number(env.news_move)*(1-a+2*(n-1)*a)
    if not a or not denominator:
        return dict(status="unavailable", reason="no variation in the squared mark change")
    gamma = -2*_statistics(env, mode)["lots"]*law.response*(1-a)*fw._band_number(env.grid.lot)/denominator
    return dict(status="exact", beta=0., gamma=float(gamma))


def _conditional(state, env, mode, algorithm, horizon, theta):
    """Fixed-start transform on the published fee and fixing cells in tick-lot units."""
    law = env.customer_demand
    if not isinstance(law, fw.FundingSession):
        return 0.
    x, rho = float(law.high), float(law.early)
    jump, b = env.news_move/env.grid.tick, float(law.active*law.response)*env.news_move/env.grid.tick
    n, unit = horizon/env.decision, env.grid.cash_unit

    def conditional(d):
        if d == 2.5 and mode == "taker":
            return 1. if theta is not None else 0.
        take = d == 6 and mode != "maker"
        count = 2 if take or rho*d >= b+1.425 else 1
        fill = 1. if take else float(law.contra)
        paid = 1. if take else rho
        charges = count*(2.5 if take else .25 if mode == "maker" else 1.375)+.1
        if theta is None:
            return fill*(d*(1+paid*(count-1))-count*b-charges)-(1-fill)*.05
        t = theta*unit
        z = t*count*jump
        price = 1+float(law.active)*(math.cosh(z)-float(law.response)*math.sinh(z)-1)
        funding = paid*math.exp(t*d*count)+(1-paid)*math.exp(t*d)
        return fill*price*funding*math.exp(-t*charges)+(1-fill)*math.exp(-.05*t)

    value = x*conditional(6)+(1-x)*conditional(2.5)
    return n*unit*value if theta is None else n*math.log(value)


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.FundingSession):
        model = fw.FundingRound(env.decision)
        states = model.states(env)
        mass = _statistics(env, mode)["occupancy"]
        calendar = {env.grid.shares(i): float(mass[abs(i)]/(2 if i else 1))
                    for i in range(-2, 3) if mass[abs(i)]}
        options = dict(calendar_inventory=calendar, inventory_extrema=max(calendar),
                       convexity_at=lambda h: _regression(env, mode, h/env.decision),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=2097152,
                                            wrap_tolerance=1e-14) for d in (1, 30)})
        start = "flat before the first premium fixing, no outstanding orders"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no irrevocable signed fixing before the order"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat on a contract whose premium is sampled at settlement"
        unit, count = 1., 64
    cap = env.grid.units(2)
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.04, -.03, -.02, -.01, .01, .02, .03, .04)),
                 paths=count, seed=808061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "1 fixing, 1 touch, ≤1 ticket",
                 "Memory": "1 fixing, 1 signed position, 1 pending ticket", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.FundingSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _statistics(env, mode)
    mean, v, *_ = stats["cumulants"]
    unit, A = env.grid.cash_unit, env.decision
    if not (mean > 0 and math.isclose(mean*unit, profile["edge"]*A, rel_tol=1e-10)
            and math.isclose(v*unit**2, profile["variance"]*A, rel_tol=1e-10)):
        raise ArithmeticError("dated transfer disagrees with paid moments")
    mark, n = stats["inventory_mark"], stats["lots"]
    gain = mean-_statistics(env, mode, clip=1)["cumulants"][0]
    max_size = 2 if gain else 1
    j0 = (mean-mark)/(law.active*law.response*n)
    eta0 = j0*law.response*fw._band_number(env.grid.tick)/fw._band_number(env.news_move)
    response = f"zero at {float(eta0):.8g}" if eta0 <= 1 else f"positive through 1, formal zero {float(eta0):.8g}"
    # Conditional on customer direction, the other prices and all cutoffs are unchanged.
    zero = _statistics(fw.replace(env, customer_demand=fw.replace(law, contra=0)), mode)["cumulants"][0]
    p0 = ("no zero on [0,1]" if zero > 0 else f"zero at p={float(-zero*law.contra/(mean-zero)):.8g}")
    step = {"maker": "positive through +2.0125, then idle",
            "taker": "positive through +1.45, then idle",
            "mixed": "zero at +1.9875, negative to +2.0125 inclusive, then idle"}[mode]
    return {**resources,
            "Capacity": (f"1→2 Δμ={float(gain*unit/A):.8g}/s, E₁={float(gain/(mean-gain)):.8g}, "
                         f"E₂=0, plateau at {max_size} lot(s)"),
            "Volatility sensitivity": (f"E={float(mark/mean):.8g}, zero at J={float(j0):.8g} ticks "
                                       f"between {math.floor(j0)} and {math.ceil(j0)}"),
            "Toxicity sensitivity": f"E={float(mark/mean):.8g}, {response}",
            "Flow sensitivity": f"E={float(1-zero/mean):.8g}, {p0}",
            "Fee sensitivity": (f"E={float(-2*n*env.taker_fee/(env.grid.tick*mean)):.8g}, "
                                f"slope {float(-2*n*unit/A):.8g}/s per added tick, {step}"),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/16={float(mean*unit/(16*A)):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]
    base = points+[dict(p, grid=g) for p in points for g in ((.02, .3), (.5, 2.), (.0025, .125))]

    def market(p):
        law = markets[p["name"]].customer_demand
        d = fw._band_number(p.get("bump", 0))
        env = fw.funding_preset(p["name"], high=p.get("x", law.high), early=p.get("rho", law.early),
                                maker=float(Fraction(1, 8)+d), taker=float(Fraction(1, 4)+d),
                                contra=p.get("p", .5), response=p.get("eta", .25), move=p.get("J", 4))
        return fw.service_grid(env, *p["grid"]) if "grid" in p else env

    @lru_cache(None)
    def measured(env, mode, clip, reserve):
        return _kernel(env, mode, partial(policy, clip=clip, reserve=reserve))

    def live(p):
        return measured(market(p), p["mode"], p.get("clip", 2), p.get("reserve"))

    def rate(p):
        return _statistics(market(p), p["mode"], clip=p.get("clip", 2), reserve=p.get("reserve"))

    def coefficient(p):
        k = live(p)
        return k.cumulants()[p["j"]]*k.block_seconds/market(p).grid.cash_unit**(1+p["j"])

    def channel(p):
        k = live(p)
        return k.mean_channels()[p["channel"]]*k.block_seconds/market(p).grid.cash_unit

    @lru_cache(None)
    def residence(e, mode):
        model = fw.FundingRound(e.decision)
        times = [0., 0., 0.]
        for outcome, weight in e.customer_demand.outcomes(e):
            _, _, seconds, residual = model.settle(e, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched funding inventory")
            for q, t in seconds.items():
                times[e.grid.lot_count(abs(q))] += float(weight)*t/e.decision
        return times

    def paid_mean(p):
        # Keep exact receipts at a fee where positive and negative branches cancel.
        e = market(p)
        model = fw.FundingRound(e.decision)
        rule = partial(policy, clip=p.get("clip", 2), reserve=p.get("reserve"))
        total = Fraction(0)
        for outcome, weight in e.customer_demand.outcomes(e):
            cash, _, _, _ = model.settle(e, p["mode"], rule, *outcome)
            total += weight*sum(map(fw._band_number, cash))
        return total/fw._band_number(e.grid.cash_unit)

    changes = [dict(p, **extra) for p in points for extra in (
        {"clip": 1}, {"clip": 3}, {"reserve": .5, "J": 2}, {"reserve": .5, "J": 8},
        {"reserve": .5, "eta": .5}, {"reserve": .5, "eta": 1},
        {"p": 0}, {"p": .25}, {"p": .75}, {"p": 1})]
    fees = [dict(p, bump=round(d+offset, 8)) for p in points for offset in (-.000001, 0, .000001)
            for d in (.13125, .2625, .5375, 1.45, 1.6625, 1.9875, 2.0125)]
    switches = ((.25, .427251835819), (.5, .26654588998), (.875, .398183407278))
    frontier = [dict(p, j=j, x=x+offset, rho=r) for p in points[:3] for r, x in switches
                for offset in (-.000001, .000001) for j in (0, 1)]
    rivals = [dict(points[2], x=x, rho=r) for x in (.5, .7, .9) for r in (.25, .5, .7, .75)]
    return {
        "ledger": dict(points=[dict(p, channel=c) for p in base for c in
                               ("spread", "fees", "inventory_mark", "funding", "messages")],
                       formula=lambda p: rate(p)[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, j=j) for p in base for j in range(4)],
                        formula=lambda p: rate(p)["cumulants"][p["j"]], reference=coefficient),
        "calendar": dict(points=[dict(p, j=j) for p in base for j in range(3)],
                         formula=lambda p: rate(p)["occupancy"][p["j"]],
                         reference=lambda p: residence(market(p), p["mode"])[p["j"]]),
        "convexity": dict(points=[dict(p, n=n) for p in base for n in (1, 2, 8)],
                          formula=lambda p: _regression(market(p), p["mode"], p["n"])["gamma"],
                          reference=lambda p: fw.joint_convexity(live(p), p["n"]*market(p).decision, 0)["gamma"]),
        "frontier": dict(points=frontier, formula=lambda p: rate(p)["cumulants"][p["j"]], reference=coefficient),
        "changes": dict(points=changes, formula=lambda p: rate(p)["cumulants"][0], reference=paid_mean),
        "fees": dict(points=fees, formula=lambda p: rate(p)["cumulants"][0], reference=paid_mean),
        "preference": dict(points=rivals,
                           formula=lambda p: math.exp(_conditional(0, market(p), p["mode"], policy, 240., -1/64)),
                           reference=lambda p: live(p).finite(240., -1/64, initial=0)),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        excess = "positive except negative on Early second lot" if mode == "mixed" else "positive"
        spread = "Zero spread cost" if mode == "maker" else "Spread −Θ(N)"
        flow = {"maker": "Positive Θ(1), positive zero-crossing",
                "mixed": "Positive Θ(1), no zero", "taker": "Zero sensitivity, no zero"}[mode]
        roi = ("Coefficient at j of H(z)ⁿ on the one-visit cash grid, return jdU/C with d the lattice step. "
               "Sum j<0 for loss, split the ES atom.")
        scale = ("At n=T/A large, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew +Θ(n⁻½), excess "+excess+
                 " Θ(n⁻¹). Outer quantiles move ±Θ(SD) from mean, median o(SD), ES05 −Θ(SD), "
                 "−log loss +Θ(Tι). Flat ROI zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A from §8, including unpaid-at-cutoff fills.",
                          "Signed Θ((B−bN)U/A) with B net before variation. Idle zero.", "exact"),
            "Sources of edge": ("(E[DP−nX−n(k+f)−cLₜ]−bN) U/A. Other channels zero.",
                                spread+", fees −Θ(N), funding +Θ(E[DP]), mark −Θ(bN), tickets −Θ(cE[Lₜ]) "
                                "in tick-lots per visit near presets. Idle zero.", "exact"),
            "Variance rate": ("VU²/A from V=E[(Y−m)²].",
                              "Positive Θ(NU²/A) at fixed bounded marks and interior jump risk. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AN)) in the same region. Idle undefined.", "exact"),
            "Signed skew time": ("A sgn(k₃) k₃²/V³ from the paid law.",
                                 "Positive Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V² from the paid law.", excess.capitalize()+" Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) near smooth break-even from above. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) at the same boundary. Idle infinite.", "numeric"),
            "Tail class": ("Finite support per visit including transitory holdings.",
                           "Finite-date extrema ±Θ(nU) over n visits. Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2Nηz₀/(J tick).",
                                            "Negative Θ(Nηz₀/(J tick)). Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive renewal relaxation horizon.",
                                              "Undefined at zero phase memory, including idle.", "exact"),
            "Inventory": ("Calendar masses O₁,O₂ split equally by sign, RMS z₀√(O₁+4O₂), τ=0.",
                          "RMS +Θ(z₀√N), bound +Θ(z₀) at active settings. Idle zero.", "exact"),
            "Capital": ("2m_init P₀z₀ under operating credit.",
                        "Positive Θ(m_init P₀z₀), including the unused allocation.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("Forward Eᵢ=i(mᵢ₊₁−mᵢ)/mᵢ at request i.",
                         "Second lot +Θ(U/A) if admitted, zero otherwise. No gain beyond two. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("RMS jump J√a. E=−bN/m at fixed orders. J₀=B/(aηN).",
                                       "Negative Θ(bN/m), break +Θ(B/(aηN)) interpolated. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Adverse response η. E=−bN/m, formal η₀=B/(aJN).",
                                     "Negative Θ(bN/m), no feasible zero here. Idle E undefined.", "exact"),
            "Flow sensitivity": ("Receiver-side customer intensity 2p/A. E=1−m(0)/m(p).",
                                 flow+" at active settings. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Add d=(s−1)f_T ticks to both charges. E=−2N f_T/m at s=1. Reprice as in §8.",
                                "Negative Θ(N f_T/m), last profitable surcharge +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v reduced. Fraction min(u,1+⌊v/16⌋)/u retained.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Largest profitable aligned rational interval tested through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check dated fixing, premium cap, two lot tests and one price.",
                               "Θ(1) on fixed depth.", "exact"),
            "Memory": ("One premium report, current position and outstanding order.",
                       "Θ(1) beyond the snapshot.", "exact"),
            "Offline cost": ("Specified cash schedule and conditional response.",
                             "Θ(1) setup, no solve.", "exact")}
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
