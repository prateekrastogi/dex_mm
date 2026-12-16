"""M07. Quote P1 on an already delivered change of the B1 midpoint."""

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


def _innovation(quotes, t, h):
    """Two different, consecutive source times. Never infer a sign from a level."""
    if not isinstance(quotes, tuple) or len(quotes) != 2:
        return 0
    for quote, date in zip(quotes, (t-h, t)):
        if (not isinstance(quote, fw.LeaderQuote) or not fw._reported_number(quote.source)
                or fw._band_number(quote.source) != date or not isinstance(quote.touch, fw.Touch)
                or quote.touch.ask-quote.touch.bid != 2):
            return 0
    step = quotes[1].touch.bid-quotes[0].touch.bid
    return step//2 if abs(step) == 2 else 0


def policy(state, env, mode, *, clip=1, forecast=None):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("unknown mode or invalid clip")
    if forecast is not None and (not fw._band_input(forecast) or forecast < 0):
        raise ValueError("expected a nonnegative forecast in ticks")
    law = env.customer_demand
    if not isinstance(law, fw.TransmissionSession):
        return ()
    if state is law:
        return partial(policy, clip=clip, forecast=forecast)
    if not isinstance(state, fw.TransmissionWindow):
        return ()
    view = state.follower
    image = fw.new_cohort_image(view, env, exact_dates=True)
    if (image is None or not fw.renewed_fixed_book(image, env)
            or not fw._reported_number(view.inventory) or not fw._reported_number(view.time)
            or not fw._reported_number(image.source) or image.account.message_slots != 1):
        return ()
    t, h = fw._band_number(image.source), fw._band_number(law.slot)
    deadline = t+law.cutoff_quarters*h/4
    if (fw._band_number(image.account.message_reset) != t+h
            or not law.in_window(image.source, view.time, env)
            or fw._band_number(float(deadline)) != deadline):
        return ()
    grid, book = env.grid, image.touch
    tick, lot = fw._band_number(grid.tick), fw._band_number(grid.lot)
    mark = fw._band_number(image.perp_mark)
    if (book.ask+book.bid)*tick != 2*mark:
        return ()
    reducing = bool(view.inventory)
    if reducing:
        if t % (3*h) != 2*h or abs(fw._band_number(view.inventory)) != lot or book.ask-book.bid != 2:
            return ()
        side = -1 if view.inventory > 0 else 1
        limit = mark+side*(tick+fw._band_number(env.taker_fee))
    else:
        if (t % (3*h) != h or book.ask-book.bid not in (2, 8)
                or not law.supports_visit(image.source, phase=1)):
            return ()
        side = _innovation(state.leader, t, h)
        if not side:
            return ()
        shift = (law.loading*fw._band_number(env.news_move) if forecast is None
                 else tick*fw._band_number(forecast))
        if not shift:
            return ()
        limit = mark+side*(shift-1/fw._band_number(env.kappa))
        same = book.bid if side == 1 else book.ask
        if side*(limit-same*tick) < tick+fw._band_number(env.maker_fee):
            return ()
    expiry = float(deadline)
    size = grid.units(min(clip, grid.lot_count(env.size_benchmark)))
    order = fw.mode_order(mode, side, limit, size, book, grid, image.account.maker_fee,
                          image.account.taker_fee, reducing, expiry)
    if order is None:
        return ()
    return (fw.QuoteIntent(side, limit, size, reduce_only=reducing, good_through=expiry),)


def additional_markets():
    return {name: fw.transmission_preset(name, loading=g) for name, g in (
        ("Partial transmission", .86), ("Strong transmission", .92), ("Near-certain transmission", .98))}


def _kernel(env, mode, algorithm=policy):
    model = fw.TransmissionRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


def _rates(env, mode, *, forecast=None, bump=0):
    """Raw visit moments in tick-lots by execution role, independent of FIFO replay."""
    law = env.customer_demand
    tick, lot = fw._band_number(env.grid.tick), fw._band_number(env.grid.lot)
    J = fw._band_number(env.news_move)/tick
    D = J*law.loading if forecast is None else fw._band_number(forecast)
    k = D-1/(fw._band_number(env.kappa)*tick)
    maker = fw._band_number(env.maker_fee)/tick+bump
    taker = fw._band_number(env.taker_fee)/tick+bump
    c = fw._band_number(env.new_cost)/(tick*lot)
    raw = [Fraction(0)]*4
    fills = posts = tickets = spread = fees = Fraction(0)
    for b, p in ((1, law.near), (4, 1-law.near)):
        if not D or k-maker < 1-b:
            continue
        cross = mode != "maker" and k >= b+taker
        if not cross and mode == "taker":
            continue
        sent = law.active*p
        done = sent if cross else sent/2
        entry = b if cross else min(b-1, math.floor(k-maker))
        cost = entry+int(mode != "maker")
        tariff = (taker if cross else maker)+(maker if mode == "maker" else taker)
        paid = cost+tariff+2*c
        for n in range(1, 5):
            raw[n-1] += (sent-done)*(-c)**n + done*((1+law.loading)*(J-paid)**n
                                                     +(1-law.loading)*(-J-paid)**n)/2
        fills += done
        posts += done*(not cross)
        tickets += sent+done
        spread -= done*cost
        fees -= done*tariff
    m, q2, q3, q4 = raw
    v = q2-m*m
    third = q3-3*m*q2+2*m**3
    fourth = q4-4*m*q3+6*m*m*q2-3*m**4-3*v*v
    ell = (fw._band_number(env.observation_delay)+fw._band_number(env.effect_delay))/fw._band_number(law.slot)
    occupied = (fills-posts*(Fraction(3, 4)-ell)*(mode == "mixed"))/3
    return dict(cumulants=(m, v, third, fourth), occupancy=occupied, fills=fills, J=J, D=D,
                spread=spread, fees=fees, messages=-tickets*c, inventory_mark=fills*J*law.loading)


def _regression(env, mode, n=1):
    a = env.customer_demand.active
    stats = _rates(env, mode)
    J, m = stats["J"], stats["cumulants"][0]
    denom = J**2*a*(1-a+2*(n-1)*a)
    if not denom:
        return dict(status="unavailable", reason="singular price-square regression")
    gamma = 2*m*(1-a)*fw._band_number(env.grid.lot)/(denom*fw._band_number(env.grid.tick))
    return dict(status="exact", beta=0., gamma=float(gamma))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.TransmissionSession):
        model = fw.TransmissionRound(env.decision)
        states = model.states(env)
        occ = float(_rates(env, mode)["occupancy"])
        calendar = {-env.grid.lot: occ/2, 0: 1-occ, env.grid.lot: occ/2}
        options = dict(calendar_inventory=calendar, inventory_extrema=env.grid.lot,
                       convexity_at=lambda h: _regression(env, mode, h/env.decision),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=2097152,
                                            wrap_tolerance=1e-14) for d in (1, 30)})
        start = "flat before the first B1 publication, no outstanding instructions"
        unit, count = env.grid.cash_unit, 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no dated B1 to P1 transmission service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without the required transmission law"
        unit, count = 1., 64
    capital = fw.position_capital("perpetual", -env.grid.lot, env.grid.lot, env.capital_mark,
                                  env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.04, -.03, -.02, -.01, .01, .02, .03, .04)),
                 paths=count, seed=707061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤2 leader images, 1 P1 instruction",
                 "Memory": "1 prior midpoint with date, 1 position, 1 ticket", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.TransmissionSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    stats = _rates(env, mode)
    m, v, *_ = stats["cumulants"]
    unit, A = env.grid.cash_unit, env.decision
    if not (m > 0 and math.isclose(m*unit, profile["edge"]*A, rel_tol=1e-10)
            and math.isclose(v*unit**2, profile["variance"]*A, rel_tol=1e-10)):
        raise ArithmeticError("transmission moments disagree with execution")
    F, J, D, x = (stats["fills"], stats["J"], stats["D"], law.near)
    # Keep the forecast fixed for changes to the physical jump size and error rate.
    threshold = D-m/F
    j_break = threshold/law.loading
    error = (1-law.loading)/2
    fee_root = {"maker": (D-Fraction(28, 100)-(1-x))/2,
                "taker": (D-Fraction(252, 100))/2,
                "mixed": (x*(D-Fraction(252, 100))+(1-x)*(D-Fraction(3405, 1000))/2)/(1+x)}[mode]
    if _rates(env, mode, bump=fee_root)["cumulants"][0]:
        raise ArithmeticError("fee root left the stated preset cell")
    return {**resources, "Capacity": "1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity": (f"E={float(F*D/m):.8g}, zero at {float(j_break):.8g} ticks "
                                       f"between {math.floor(j_break)} and {math.ceil(j_break)}"),
            "Toxicity sensitivity": (f"E={float(-2*J*F*error/m):.8g}, break at error probability "
                                     f"{float((1-threshold/J)/2):.8g}"),
            "Flow sensitivity": "E=1 on visits/s, zero at shutdown",
            "Fee sensitivity": (f"E={float(-2*F*fw._band_number(env.taker_fee)/(fw._band_number(env.grid.tick)*m)):.8g}, "
                                f"slope {float(-2*F*unit/A):.8g}/s, zero at +{float(fee_root):.8g} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/12={float(m*unit/(12*A)):.8g}/s",
            "Latency class": "min, positive through 300 s for aligned rational timers"}


def _conditional(state, env, mode, algorithm, horizon, theta):
    """A separate fixed-start formula in the three published tick cells."""
    law = env.customer_demand
    if not isinstance(law, fw.TransmissionSession):
        return 0.
    a, x, g = map(float, (law.active, law.near, law.loading))
    J = env.news_move/env.grid.tick
    n, unit = horizon/env.decision, env.grid.cash_unit
    if theta is None:
        mean = {"maker": (J*g-.28-3*(1-x))/2, "taker": x*(J*g-2.52),
                "mixed": x*(J*g-2.52)+(1-x)*(J*g-4.405)/2}
        return n*unit*a*mean[mode]
    t = theta*unit
    signed = math.cosh(t*J)+g*math.sinh(t*J)
    near = signed*math.exp(-2.52*t)
    miss = math.exp(-.01*t)
    active = {"maker": (miss+signed*math.exp(-.27*t)*(x+(1-x)*math.exp(-3*t)))/2,
              "taker": x*near+1-x, "mixed": x*near+(1-x)*(miss+signed*math.exp(-4.395*t))/2}
    return n*math.log(1+a*(active[mode]-1))


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]
    grids = [dict(p, grid=g) for p in points for g in ((.5, 2.), (.1, .3), (2., 3.))]

    def market(p):
        law = markets[p["name"]].customer_demand
        bump = p.get("bump", 0)
        env = fw.transmission_preset(p["name"], loading=p.get("g", law.loading), move=p.get("J", 5),
                                     near=p.get("x", law.near), active=p.get("active", law.active),
                                     maker=.125+bump, taker=.25+bump)
        return fw.service_grid(env, *p["grid"]) if "grid" in p else env

    @lru_cache(None)
    def measured(env, mode, clip, forecast):
        return _kernel(env, mode, partial(policy, clip=clip, forecast=forecast))

    def live(p):
        return measured(market(p), p["mode"], p.get("clip", 1), p.get("forecast"))

    def rate(p):
        return _rates(market(p), p["mode"], forecast=p.get("forecast"))

    def coefficient(p):
        k = live(p)
        return k.cumulants()[p["j"]]*k.block_seconds/market(p).grid.cash_unit**(1+p["j"])

    def channel(p):
        k = live(p)
        return k.mean_channels()[p["channel"]]*k.block_seconds/market(p).grid.cash_unit

    def calendar(p):
        env = market(p)
        model = fw.TransmissionRound(env.decision)
        total = 0.
        for outcome, weight in env.customer_demand.outcomes(env):
            _, _, seconds, residual = model.settle(env, p["mode"], policy, *outcome)
            if residual:
                raise ArithmeticError("unmatched transmission inventory")
            total += weight*sum(abs(q)*d for q, d in seconds.items())
        return total/(env.decision*env.grid.lot)

    def sign(p):
        # Integrate over X conditional on its positive sign, independently of the wedge proof.
        rho = p["rho"]
        nodes, weights = np.polynomial.legendre.leggauss(100)
        return math.fsum(12*w*math.exp(-z*z/2)/math.sqrt(2*math.pi)
                         *math.erf(z*rho/math.sqrt(2*(1-rho*rho))) for z, w in zip(6*(nodes+1), weights))

    changes = [dict(p, **change, j=0) for p in points for change in (
        {"clip": 2}, {"forecast": 4.6, "g": .65}, {"forecast": 4.6, "g": .45},
        {"forecast": 4.6, "J": 3}, {"forecast": 4.6, "J": 7},
        *({"bump": b} for b in (.25, .875, 1.125, 1.75, 2.25, 3.5, 5.5, 7.)))]
    roots = (.8903296480948, .9047617693106, .9537518785242)
    frontier = [dict(p, j=j, g=g+d) for p in points[:3] for j in (0, 1)
                for g in roots for d in (-1.e-6, 1.e-6)]
    rivals = [dict(p, x=x, J=6, g=g, active=1.) for p in points[:3]
              for x in (.90, .94, .97) for g in (.75, .775, 4.9/6)]
    return {
        "sign": dict(points=[dict(rho=r) for r in (.25, .5, .8, .95, .99, .9995)],
                     formula=lambda p: 1-2*math.acos(p["rho"])/math.pi, reference=sign),
        "cash": dict(points=[dict(p, channel=c) for p in points+grids for c in
                             ("spread", "fees", "messages", "inventory_mark")],
                     formula=lambda p: rate(p)[p["channel"]], reference=channel),
        "cumulants": dict(points=[dict(p, j=j) for p in points+grids for j in range(4)],
                          formula=lambda p: rate(p)["cumulants"][p["j"]], reference=coefficient),
        "calendar": dict(points=points+grids, formula=lambda p: rate(p)["occupancy"], reference=calendar),
        "convexity": dict(points=[dict(p, n=n) for p in points+grids for n in (1, 2, 8)],
                          formula=lambda p: _regression(market(p), p["mode"], p["n"])["gamma"],
                          reference=lambda p: fw.joint_convexity(live(p), p["n"]*market(p).decision, 0)["gamma"]),
        "frontier": dict(points=frontier, formula=lambda p: rate(p)["cumulants"][p["j"]], reference=coefficient),
        "changes": dict(points=changes, formula=lambda p: rate(p)["cumulants"][0], reference=coefficient),
        "preference": dict(points=rivals,
                           formula=lambda p: math.exp(_conditional(0, market(p), p["mode"], policy, 120., -.05)),
                           reference=lambda p: live(p).finite(120., -.05, initial=0)),
    }


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = "negative" if mode != "maker" else "negative except positive on Near-certain"
        kurt = "positive" if mode != "maker" else "positive except negative on Near-certain"
        fee = {"maker": "2F f_M", "taker": "2F f_T", "mixed": "P f_M+(2F−P)f_T"}[mode]
        spread = {"maker": "−3a(1−x)/2", "taker": "−2ax", "mixed": "−2a"}[mode]
        roi = ("Coefficients of H(z)ⁿ, cash scaled by U/C. Strict loss, ES with fractional boundary mass. "
               "Use tilt for the rare side.")
        scale = ("For n=T/A large, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew "+skew+
                 " Θ(n⁻½), excess "+kurt+" Θ(n⁻¹), −log loss +Θ(Tι). "
                 "Outer quantiles differ from mean by ±Θ(SD), median by o(SD), ES05 by −Θ(SD). "
                 "Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A, m=F(D−D₀) with fixed orders.",
                          "Signed Θ(F(D−D₀)U/A). Idle zero.", "exact"),
            "Sources of edge": ("Spread "+spread+", inventory mark FD, subtract "+fee+
                                " and cN. Multiply by U/A. Remaining channels zero.",
                                "Spread −Θ(F) locally, marks +Θ(FD), fees −Θ(F), messages −Θ(cN) "
                                "in tick-lots at preset ratios. Idle zero.", "exact"),
            "Variance rate": ("V U²/A, V=E[Y²]−m².",
                              "Positive Θ(aU²/A) near presets and at rare innovation. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(√(a/A)) at fixed nonzero conditional mean. Idle undefined.", "exact"),
            "Signed skew time": ("A sgn(k₃) k₃²/V³ from §8.",
                                 skew.capitalize()+" Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V², k₄=E[(Y−m)⁴]−3V².",
                              kurt.capitalize()+" Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) as m↓0 at fixed orders. Idle infinite.", "numeric"),
            "Drawdown exponent": ("E exp(−R UY)=1 for R>0.",
                                  "Positive Θ(m/(VU)) at the same break. Idle infinite.", "numeric"),
            "Tail class": ("Finite outcome support, bounded intermediate gains.",
                           "Both ends bounded at fixed n, extrema ±Θ(nU). Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2m z₀/(aJ² tick).",
                                            "Positive Θ(z₀/tick) locally. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Requires a positive finite phase relaxation horizon.",
                                              "Undefined at zero renewal time, including idle.", "exact"),
            "Inventory": ("O=[F−P(3/4−ℓ)1_mixed]/3, masses O/2,1−O,O/2. RMS z₀√O, cap z₀. τ=0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), zero renewal memory. Idle zero.", "exact"),
            "Capital": ("C=m_init S₀ z₀, operating credit.",
                        "Positive Θ(m_init S₀ z₀) including idle accounts.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("Raise requested lots at the fixed one-lot exposure cap.",
                         "Zero incremental edge after one lot. Idle elasticity undefined.", "exact"),
            "Volatility sensitivity": ("RMS jump J√a. E=FD/m at fixed forecast, break J=D₀/g.",
                                       "Positive Θ(FD/m), break +Θ(D₀/g) interpolated. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Increase wrong-sign chance ε=(1−g)/2. E=−2JFε/m, zero at (1−D₀/J)/2.",
                                     "Negative Θ(JFε/m), distance +Θ(m/(FJ)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("Scale independent visits per second at fixed within-visit law.",
                                 "Positive Θ(1) elasticity, zero at shutdown. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Add d=(s−1)f_T to both fees. E=−2F f_T/m at s=1. Reprice at §8 boundaries.",
                                "Negative Θ(F f_T/m), break at +Θ(1) added ticks here. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v reduced. Retain min(u,1+⌊v/12⌋)/u of μ.",
                                     "Drop −Θ(mU/A) either side of A. Idle zero.", "exact"),
            "Latency class": ("Supremum over profitable rational timers through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Read two source dates and midpoint levels, check one follower ladder and order.",
                               "Θ(1) on fixed depth.", "exact"),
            "Memory": ("One prior dated leader level, confirmed signed position and pending instruction.",
                       "Θ(1) beyond delivered messages.", "exact"),
            "Offline cost": ("Use declared lag and sign law.", "Θ(1) setup, no solve.", "exact")}
    return result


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
                def record(view, market, role):
                    times[role].append((view, market))
                    return policy(view, market, role)
                for outcome, _ in env.customer_demand.outcomes(env):
                    for lag in (0., env.customer_demand.slot/4):
                        model.settle(env, mode, record, *outcome, lag=lag)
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
