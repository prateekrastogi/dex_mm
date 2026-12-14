"""E17. Select the next opening side by the timing of a public pair of sweeps."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from numbers import Real
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _valid_number(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


def _phase(view, env):
    """Require a complete delivered book and cleared commitments before each ticket."""
    if not isinstance(view, fw.PathObservation) or view.orders or not isinstance(view.image, fw.MarketImage):
        return None
    image = view.image
    book, acct = image.touch, image.account
    if (not isinstance(acct, fw.PrivateAccountImage) or not isinstance(book, fw.Touch)
            or acct.stopped or acct.reward_eligible or acct.tier_eligible or image.own_displayed
            or acct.source != image.source or acct.message_slots != 1
            or (acct.maker_fee, acct.taker_fee) != (env.trading_fee("maker"), env.trading_fee("taker"))
            or not all(map(_valid_number, (image.source, image.perp_mark, view.inventory, view.time)))
            or not image.bids or not image.asks
            or not all(type(n) is int for n in (book.bid, book.ask, book.bid_lots, book.ask_lots))
            or image.bids[0] != (book.bid, book.bid_lots) or image.asks[0] != (book.ask, book.ask_lots)
            or min(book.bid_lots, book.ask_lots) < 1 or book.ask-book.bid != 6):
        return None
    stamp, now, slot = map(lambda x: Fraction(str(x)), (image.source, view.time, env.customer_demand.slot))
    if (stamp < 0 or stamp % slot or now-stamp < Fraction(str(env.observation_delay))
            or now-stamp > slot-Fraction(str(env.effect_delay))):
        return None
    return int(stamp // slot) % 4


def _score(view, law):
    """Consume the previous complete pair, including when neither trade filled us."""
    if len(view.scheduled_sweeps) != 2:
        return 0
    first, last = view.scheduled_sweeps
    if any(not isinstance(t, fw.ScheduledSweep) or type(t.taker_side) is not int
           or t.taker_side not in (-1, 1) or type(t.lots) is not int or t.lots != law.lots
           or not _valid_number(t.source) for t in (first, last)):
        return 0
    end = Fraction(str(view.image.source))
    h = Fraction(str(law.slot))
    if (end < 4*h or first.source != float(end-3*h) or first.taker_side != -last.taker_side
            or last.source not in (float(end-2*h), float(end-h))):
        return 0
    return last.taker_side if last.source == float(end-2*h) else first.taker_side


def _order(view, env, mode, side, reducing):
    acct = view.image.account
    width = 2*Fraction(str(env.grid.tick))-Fraction(str(env.maker_fee))
    limit = Fraction(str(view.image.perp_mark))-side*width
    expiry = float(Fraction(str(view.image.source))+Fraction(str(env.customer_demand.slot)))
    size = env.grid.lot
    if fw.mode_order(mode, side, limit, size, view.image.touch, env.grid,
                     acct.maker_fee, acct.taker_fee, reducing, expiry) is None:
        return ()
    return (fw.QuoteIntent(side, limit, size, good_through=expiry, reduce_only=reducing),)


def _offset(view, env, mode):
    if _phase(view, env) not in (1, 2) or abs(view.inventory) != env.grid.lot:
        return ()
    return _order(view, env, mode, -1 if view.inventory > 0 else 1, True)


def policy(state, env, mode, *, clip=1):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("unknown order mode or illegal clip")
    if not isinstance(env.customer_demand, fw.PairedSession):
        return ()
    side = 0
    if _phase(state, env) == 0 and not state.inventory:
        side = _score(state, env.customer_demand)
    # Both the funded capacity and the signed target are exactly one lot.
    size = min(clip, env.grid.lot_count(env.size_benchmark))
    entry = _order(state, env, mode, side, False) if side and size == 1 else ()
    return fw.VisitOrders(entry, _offset)


def additional_markets():
    return {e.name: e for e in (
        fw.paired_preset("Rare displacement", displacement_probability=1/64),
        fw.paired_preset("Frequent displacement", displacement_probability=.75, news=8.),
        fw.paired_preset("Costly immediacy", displacement_probability=.5,
                         displacement=10., taker=4.75, news=10.))}


def _rates(env, mode):
    """Stationary service moments in tick-lots. Immediate entries close before the timing shock."""
    law = env.customer_demand
    t, z = 2*law.alignment-1, 2*law.persistence-1
    K = (1+z*t*t)/2
    x, D, c = law.displacement_probability, env.dislocation, env.new_cost
    # Net passive reservations track the maker fee. A common fee bump leaves roles unchanged.
    crosses = D-3-env.taker_fee >= 2-env.maker_fee
    maker = mode == "maker" or (mode == "mixed" and not crosses)
    p = 0. if mode == "taker" else (1-x)/2
    q = x/4 if maker else 0.
    b = x/2 if crosses and mode != "maker" else 0.
    passive, fills = p+q, p+q+b
    base = 4-2*env.maker_fee-2*c
    shifted = base+2*(D-4)
    taken = 2*(D-3-env.taker_fee-c)
    miss = 0. if mode == "taker" else -c
    late = law.late_move+c
    sensitivity = p*late+q*(late+D-4)
    m = (1-fills)*miss+p*base+q*shifted+b*taken-(1-K)*sensitivity
    second = (1-fills)*miss**2+b*taken**2+fills*env.news_move**2/2
    for prob, value, cost in ((p, base, late), (q, shifted, late+D-4)):
        second += prob*(K*value**2+(1-K)*(value-cost)**2)
    V = second-m*m+sensitivity**2*(z*t)**2*(1-t*t)/2
    return dict(m=m, V=V, K=K, fills=fills, passive=passive, immediate=b,
                occupancy=(fills+(1-K)*passive)/4,
                tickets=(0 if mode == "taker" else 1-fills)+2*fills+passive*(1-K))


def _kernel(env, mode, algorithm=policy, prefix=None, cold=True):
    model = fw.PairedRound(env.decision, prefix=prefix)
    states = model.states(env)
    return fw.compile_policy(model, states if cold else states[1:], env, mode, algorithm)


def _gamma(env, mode, n):
    """Closed stationary curvature at n complete pairs. See the joint-moment proof."""
    law = env.customer_demand
    a, z = law.alignment, 2*law.persistence-1
    L, J, c = law.late_move, env.news_move, env.new_cost
    rates = _rates(env, mode)
    P, F, K = rates["passive"], rates["fills"], rates["K"]
    extra = law.displacement_probability*(env.dislocation-4)/4 if mode == "maker" else 0.
    S = P*(L+c)+extra
    W = P*(4-2*env.maker_fee-c)+2*extra
    h = 1/(2*a*(1-a))
    same = (h-2)*L**2*((1-K)*S-z*W)
    next_pair = S*L**2*(1-z*(2*a-1)**2*(h-1))+F*J**2*L
    v = (h-1)*L**2
    fourth = .5*L**4*sum((1-k)+(1-k)**4/k**3 for k in (a, 1-a))
    total = v+J**2/2
    den = n*(fourth+3*v*J**2+J**4/2-total**2)+2*n*(n-1)*total**2
    return 2*(n*same+(n-1)*next_pair)/den


def _convexity(env, mode):
    @lru_cache(None)
    def operating():
        return _kernel(env, mode, cold=False)

    def regression(seconds):
        k = operating()
        n, remainder = divmod(seconds, env.decision)
        if not remainder:
            result = fw.joint_convexity(k, seconds, "stationary")
        else:
            end = _kernel(env, mode, prefix=remainder, cold=False)
            law = fw.PeriodicKernel({"pair": k, "end": end}, [("pair", int(n)), ("end", 1)]) if n else end
            result = fw.joint_convexity(law, (n+1)*env.decision, k.stationary())
        # Reflect all signs at the stationary start. The gain is unchanged.
        if "beta" in result:
            if abs(result["beta"]) > 1e-10:
                raise ArithmeticError("opening sign reflection failed")
            result["beta"] = 0.
            if mode == "taker" and seconds == env.decision:
                if abs(result["gamma"]) > 1e-10:
                    raise ArithmeticError("unexpected immediate one-pair curvature")
                result["gamma"] = 0.
        return result
    return regression


def experiment(env, mode):
    law = env.customer_demand
    active = isinstance(law, fw.PairedSession)
    if active:
        model = fw.PairedRound(env.decision)
        states = model.states(env)
        rates = _rates(env, mode)
        occ = rates["occupancy"]
        mixes = np.zeros((3, len(states)))
        mixes[0, 0] = 1.
        weight = dict(law.displacements())
        for j, (h, b, w) in enumerate(states[1:], 1):
            mixes[1 if h == b else 2, j] = weight[w]/2
        options = dict(calendar_inventory={-1: occ/2, 0: 1-occ, 1: occ/2}, inventory_extrema=1,
                       convexity_at=_convexity(env, mode),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=limit,
                                            wrap_tolerance=1e-14, cash_mixtures=mixes)
                                    for d, limit in ((1, 262144), (30, 2097152))})
        start = "flat before a complete observation-only pair, then score every dated pair"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="no scheduled pair or authorized new holding"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without a signed timing report"
    capital = fw.position_capital("perpetual", -env.grid.lot, env.grid.lot, env.capital_mark,
                                  env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=(-.02, -.015, -.01, -.005, .005, .01, .015, .02),
                 paths=65536 if active else 64, seed=170061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤2 groups and 1 instruction per image",
                 "Memory": "1 position, 1 signed observation, 1 ticket",
                 "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.PairedSession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    rates = _rates(env, mode)
    m, V, F, P = (rates[k] for k in ("m", "V", "fills", "passive"))
    age = env.decision
    if not (m > 0 and math.isclose(m, profile["edge"]*age, rel_tol=1e-10)
            and math.isclose(V, profile["variance"]*age, rel_tol=1e-10)):
        raise ArithmeticError("paid service does not match the two-customer moments")
    late = P*(1-rates["K"])
    tox = "E=0, no break"
    if late:
        boundary = law.late_move+m/late
        lo = 9*math.floor(boundary/9)
        tox = (f"E={-late*law.late_move/m:.8g}, interpolated zero {boundary:.8g} ticks, "
               f"grid bracket [{lo},{lo+9}]")
    return {**resources, "Capacity": "1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity": "E=0, no break in independent news",
            "Toxicity sensitivity": tox,
            "Flow sensitivity": "E=1, zero only at 0 pairs/s",
            "Fee sensitivity": (f"E={-2*F*env.taker_fee/m:.8g}, slope {-2*F/age:.8g}/s, "
                                f"break +{m/(2*F):.8g} ticks, ticket break "
                                f"{env.new_cost+m/rates['tickets']:.8g} tick-lots"),
            "Interval sensitivity": f"E undefined at {age:g} s, both limits μ/8={m/(8*age):.8g}/s",
            "Latency class": "min, positive through 300 s for aligned rational timers"}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        taker = mode == "taker"
        skew = "Positive" if taker else "Negative on Rare, positive otherwise"
        exceptional = " Infinite on Rare." if taker else ""
        gamma = {"maker": "Negative", "taker": "Positive", "mixed": "Negative on Rare, positive otherwise"}[mode]
        roi = ("Invert e₀M(θ)ⁿ1 including one observation pair on the U/64 grid. "
               "Use strict loss and split the 5% cutoff atom.")
        horizon = ("n=T/A large, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew "+skew.lower()+
                   " Θ(n⁻½), excess +Θ(n⁻¹). −log loss +Θ(nAι) for two-sided gains."+
                   (" Zero loss on Rare." if taker else "")+
                   " Outer quantiles differ from mean by ±Θ(SD), median by o(SD), ES05 by −Θ(SD). "
                   "Idle return 0, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A with m from the four outcomes in §8.",
                          "Signed Θ((c*−c)U/A) at fixed arrival mix, zero at rest.", "exact"),
            "Sources of edge": ("Equation in §8. Add spread, basis, signed fees and fill mark. Subtract cN_c. "
                                "Mean inventory mark, funding and rewards zero.",
                                ("Spread −Θ(b), basis +Θ(Db), fees −Θ(b f_T), fill mark zero."
                                 if taker else "Basis +Θ(D[q_s+b]), fill mark −Θ(PL[1−K]), spread signed Θ(F) "
                                 "off its zero, fees −Θ(b f_T) or zero at f_M=0.")+
                                " Tickets −Θ(cN_c). Multiply by U/A. Idle zero.", "exact"),
            "Variance rate": ("VU²/A including twice the adjacent covariance.",
                              "Positive Θ(FU²/A) at fixed nonzero news and bounded payoffs. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ((c*−c)/√A) near the ticket break. Idle undefined.", "exact"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³ by the cycle tilt.", skew+" Θ(A) locally. Idle undefined.", "numeric"),
            "Kurtosis time": ("c₄/c₂² by the same tilt.", "Positive Θ(A) locally. Idle undefined.", "numeric"),
            "Terminal loss exponent": ("−min log ρ(M(θ))/A for θ≤0 on a two-sided law.",
                                       "Positive Θ(m²/(AV)) as m↓0 with V>0. Idle infinite."+exceptional, "numeric"),
            "Drawdown exponent": ("Positive R such that ρ(M(−R))=1 for two-sided gains.",
                                  "Positive Θ(m/(UV)) in the same limit. Idle infinite."+exceptional, "numeric"),
            "Tail class": ("Finite branch support and at most three tickets per pair.",
                           "Extrema ±Θ(nU) on two-sided laws. Idle constant."+
                           (" Rare lower endpoint zero for complete pairs." if taker else ""), "exact"),
            "Decision-horizon convexity": ("Stationary β=0, Γ=2 cov(gain,X²)/var(X²), X the total price move.",
                                            ("Both zero." if taker else "Negative Γ of order Θ(z₀/tick) at fixed ratios.")+
                                            " Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Same regression including all events through τ, β=0.",
                                              gamma+" Γ of order Θ(z₀/tick) at fixed ratios. Idle undefined.", "exact"),
            "Inventory": ("O=[F+P(1−K)]/4, masses O/2,1−O,O/2. RMS z₀√O, cap z₀. τ=−A/log(2r−1).",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), τ +Θ(A/(1−r)) as r↑1. Idle zero.", "exact"),
            "Capital": ("C=m_init P₀ z₀ on operating credit.", "Positive Θ(m_init P₀ z₀), also when idle.", "exact"),
            "One-day ROI": (roi, horizon, "numeric"),
            "Thirty-day ROI": (roi, horizon, "numeric"),
            "Capacity": ("Requested lot increment (m(2 lots)−m)/m, funded limit fixed.",
                         "Zero marginal gain at one lot and above. Idle E undefined.", "exact"),
            "Volatility sensitivity": ("Change independent RMS news, leaving entry fixed.",
                                       "Identically zero, no break. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Increase late move L on the compensated grid. E=−P(1−K)L/m.",
                                     ("Zero, no break." if taker else "Negative Θ(PL[1−K]/m), "
                                      "break distance +Θ(m/(P[1−K])).")+" Idle E undefined.", "exact"),
            "Flow sensitivity": ("Pair rate λ=1/A, aligned clock. μ=λmU.",
                                 "Positive Θ(1) elasticity. Zero only at shutdown. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Add (s−1)f_T to both roles. E=−2F f_T/m. Ticket zero c*=c+m/N_c.",
                                "Negative Θ(F f_T/m), added fee to break +Θ(m/F). Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v in lowest terms. Multiply μ by min(u,1+⌊v/8⌋)/u.",
                                     "Drop −Θ(mU/A) either side of A, no derivative. Idle zero.", "exact"),
            "Latency class": ("Supremum of profitable rational timers through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A on this clock. Idle none.", "exact"),
            "Time per event": ("Check dated pair or release a reduction.", "Θ(1) per event.", "exact"),
            "Memory": ("Position, pending ticket, signed observation.", "Θ(1) beyond the image.", "exact"),
            "Offline cost": ("Read terms without fitting.", "Θ(1) setup.", "exact")}
    return result


def claims():
    markets = additional_markets()
    points = [dict(name=name, mode=mode) for name in markets for mode in fw.MODE_NAMES]

    def market(p):
        env = markets[p["name"]]
        bump = p.get("bump", 0.)
        law = replace(env.customer_demand, late_move=p.get("late", 9.),
                      persistence=p.get("r", .94))
        return replace(env, customer_demand=law, maker_fee=env.maker_fee+bump,
                       taker_fee=env.taker_fee+bump, new_cost=p.get("ticket", env.new_cost),
                       news_move=p.get("news", env.news_move))

    @lru_cache(None)
    def measured(env, mode, clip):
        return _kernel(env, mode, partial(policy, clip=clip), cold=False)

    def live(p, clip=1):
        return measured(market(p), p["mode"], clip)

    def rates(p):
        return _rates(market(p), p["mode"])

    def calendar(p):
        env = market(p)
        law = env.customer_demand
        model = fw.PairedRound(env.decision)
        pi = live(p).stationary()
        total = 0.
        for weight, state in zip(pi, model.states(env)[1:]):
            orders = policy(model.observe(state, env), env, p["mode"])
            for d in (1, -1):
                k = float(law.early_chance(state[0], d))
                for timely, prob in ((True, k), (False, 1-k)):
                    # The independent news translates every later order and ladder together.
                    out = model.settle(state, env, p["mode"], orders, d, timely, 0.)
                    total += weight*prob*sum(abs(q)*s for q, s in out.exposures)/2
        return total/env.decision

    def shortfall(p):
        c = market(p).new_cost
        K = rates(p)["K"]
        ordinary = (4+3*c+(1-K)*(9+c)+K*(.5-c/2))/2
        if p["mode"] == "maker":
            shifted = .75*(4+c)+.25*(1-K)*(7+3*c)
        else:
            shifted = .5*(4+c)+.125*(.5+2*c)
        return (63*ordinary+shifted)/64

    def paid(p):
        k = live(p)
        return np.sum(k.stationary()[k.source]*k.weight*np.maximum(4-k.gain, 0.))

    changes = [dict(p, **change) for p in points for change in (
        {}, {"ticket": 1.}, {"news": 5.}, {"bump": .5}, {"bump": 3.}, {"r": .92},
        {"late": 18.}, {"late": 27.}, {"late": 36.}, {"late": 45.}, {"late": 90.}, {"late": 99.})]
    comparisons = [dict(name="Rare displacement", mode=m, r=r)
                   for m in ("maker", "mixed") for r in (.92, .94, .98)]
    return {
        "cash": dict(points=changes, formula=lambda p: rates(p)["m"],
                     reference=lambda p: live(p).cumulants(1)[0]*market(p).decision),
        "variance": dict(points=points, formula=lambda p: rates(p)["V"],
                         reference=lambda p: live(p).cumulants(2)[1]*market(p).decision),
        "calendar": dict(points=points, formula=lambda p: rates(p)["occupancy"], reference=calendar),
        "clip": dict(points=points, formula=lambda p: rates(p)["m"],
                     reference=lambda p: live(p, 2).cumulants(1)[0]*market(p).decision),
        "relaxation": dict(points=comparisons, formula=lambda p: -market(p).decision/math.log(2*p["r"]-1),
                           reference=lambda p: live(p).relaxation()),
        "curvature": dict(points=[dict(p, n=n) for p in points for n in (1, 8, 16)],
                          formula=lambda p: _gamma(market(p), p["mode"], p["n"]),
                          reference=lambda p: _convexity(market(p), p["mode"])(p["n"]*market(p).decision)["gamma"]),
        "shortfall": dict(points=comparisons, formula=shortfall, reference=paid),
    }


def verification_cases():
    extra = additional_markets()
    evaluations = {m: {} for m in fw.MODE_NAMES}
    times = []
    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            evaluations[mode][name] = experiment(env, mode)
        case = evaluations["maker"][name]
        for state in case["states"]:
            view = case["model"].observe(state, env)
            times.append((view, env))
            if isinstance(env.customer_demand, fw.PairedSession):
                times.append((view._replace(time=view.time+env.customer_demand.slot/2), env))
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing={m: times for m in fw.MODE_NAMES}, claims=claims())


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
