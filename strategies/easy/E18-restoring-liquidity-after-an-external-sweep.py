"""E18. Restore one lot only after a dated outside sweep and a surviving concession."""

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


def _finite(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


def _match(view, env, phase):
    image = view.image
    book, account = image.touch, image.account
    if (view.orders != () or image.own_displayed != () or not isinstance(book, fw.Touch)
            or not isinstance(account, fw.PrivateAccountImage) or account.stopped
            or account.source != image.source or account.reward_eligible or account.tier_eligible
            or type(account.message_slots) is not int or account.message_slots != 1
            or not all(isinstance(x, tuple) and x for x in (image.bids, image.asks))
            or (account.maker_fee, account.taker_fee) != (env.trading_fee("maker"), env.trading_fee("taker"))
            or not all(_finite(x) for x in (view.time, view.inventory, image.source, image.perp_mark))
            or not all(type(n) is int for n in (book.bid, book.ask, book.bid_lots, book.ask_lots))
            or image.bids[0] != (book.bid, book.bid_lots) or image.asks[0] != (book.ask, book.ask_lots)
            or book.bid_lots != env.size_at_depth or book.ask_lots != env.size_at_depth
            or book.ask-book.bid != 1):
        return False
    t, h, now = (Fraction(str(x)) for x in (image.source, env.customer_demand.slot, view.time))
    return (t >= 0 and t % (5*h) == phase*h and account.message_reset == float(t+h)
            and Fraction(str(env.observation_delay)) <= now-t <= h-Fraction(str(env.effect_delay)))


def _pulse(view, env):
    # At most the preceding visit's final receipt can accompany the fresh pulse.
    image = view.image
    groups = view.scheduled_sweeps
    if (not isinstance(view.prior_marks, tuple) or not view.prior_marks
            or not _finite(view.prior_marks[-1]) or view.prior_marks[-1] != image.perp_mark
            or not isinstance(groups, tuple) or not 1 <= len(groups) <= 2
            or not isinstance(view.trades, tuple)
            or any(not isinstance(g, fw.ScheduledSweep) or not _finite(g.source) or g.source < 0
                   or type(g.taker_side) is not int or g.taker_side not in (-1, 1)
                   or type(g.lots) is not int for g in groups)):
        return None
    last = groups[-1]
    if last.source != image.source:
        return None
    if len(groups)==2:
        earlier = Fraction(str(last.source))-2*Fraction(str(env.customer_demand.slot))
        if groups[0].source != float(earlier) or groups[0].lots != env.customer_demand.exit_lots:
            return None
    i = last.lots-env.customer_demand.pulse_lots
    if i not in (0, 1, 2):
        return None
    step = Fraction(str(env.grid.tick))
    shift = (image.touch.bid+Fraction(1, 2))*step-Fraction(str(view.prior_marks[-1]))
    if shift != last.taker_side*4*step:
        return None
    # Validate the grouped volume against the bounded suffix of fresh FIFO prints.
    count = 4+int(i>0)
    prints = view.trades
    if len(prints)<count or (len(prints)>count and (not isinstance(prints[-count-1], fw.PublicTrade)
            or not _finite(prints[-count-1].source) or prints[-count-1].source >= image.source)):
        return None
    first = (image.touch.ask-4 if last.taker_side==1 else image.touch.bid+4)
    for j, trade in enumerate(prints[-count:]):
        if (not isinstance(trade, fw.PublicTrade) or not _finite(trade.source)
                or not all(type(x) is int for x in trade[1:])
                or trade != (image.source, last.taker_side, first+j*last.taker_side,
                             env.size_at_depth if j<4 else i)):
            return None
    return -last.taker_side, (1, 3, 7)[i]


def policy(state, env, mode, *, clip=1, incidence=7/64, loss=6, cushion=5/8):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("unknown role or inadmissible lots")
    if not (_finite(incidence) and 0 <= incidence <= 1/7 and _finite(cushion) and cushion >= 0
            and _finite(loss) and loss >= 0):
        raise ValueError("invalid news assessment or cushion")
    law = env.customer_demand
    if not isinstance(law, fw.RecoverySession):
        return ()
    if state is law:
        return partial(policy, clip=clip, incidence=incidence, loss=loss, cushion=cushion)
    if (not isinstance(state, fw.PathObservation) or not isinstance(state.image, fw.MarketImage)
            or not _finite(state.inventory)):
        return ()
    reducing = bool(state.inventory)
    if not _match(state, env, 3 if reducing else 1):
        return ()
    image = state.image
    mark = Fraction(str(image.perp_mark))
    step, lot = Fraction(str(env.grid.tick)), Fraction(str(env.grid.lot))
    exit_cost = step/2+Fraction(str(env.taker_fee))
    if reducing:
        if abs(state.inventory) != env.grid.lot or (2*image.touch.bid+1)*step != 2*mark:
            return ()
        side = -1 if state.inventory > 0 else 1
        limit = mark+side*exit_cost
    else:
        pulse = _pulse(state, env)
        if pulse is None:
            return ()
        side, severity = pulse
        fair = mark-side*severity*Fraction(str(incidence))*Fraction(str(loss))*step
        width = exit_cost+2*Fraction(str(env.new_cost))/lot+step*Fraction(str(cushion))
        limit = fair-side*width
        same = image.touch.bid if side == 1 else image.touch.ask
        if side*(limit-same*step) < Fraction(str(env.maker_fee)):
            return ()
    expiry = float(Fraction(str(image.source))+Fraction(str(law.slot)))
    size = env.grid.units(min(clip, env.grid.lot_count(env.size_benchmark)))
    order = fw.mode_order(mode, side, limit, size, image.touch, env.grid,
                          image.account.maker_fee, image.account.taker_fee, reducing, expiry)
    if order is None:
        return ()
    return (fw.QuoteIntent(side, limit, size, reduce_only=reducing, good_through=expiry),)


def additional_markets():
    return {name: fw.recovery_preset(name, long_probability=r) for name, r in (
        ("Thin follow-up", 1/16), ("Variable follow-up", .25), ("Deep follow-up", .875))}


def _kernel(env, mode, algorithm=policy):
    model = fw.RecoveryRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


def _rates(env, mode):
    """Closed first four cumulants in tick-lots on the fee cells in §8."""
    law = env.customer_demand
    r, J, c = law.long_probability, law.continuation_move, env.new_cost
    b, t = env.maker_fee, env.taker_fee
    width = .5+t+2*c+5/8
    raw = np.zeros(4)
    joint = filled = posted = adverse = 0.
    for i, factor in enumerate((1, 3, 7)):
        margin = 4-6*factor*7/64-width
        if margin < b-.5:
            continue
        aggressive = mode != "maker" and margin >= .5+t
        if mode == "taker" and not aggressive:
            continue
        mass = .5 if i==2 else .25
        a = env.informed_chance(16+i)
        f = 1. if aggressive else r
        g = 4+(-.5-t if aggressive else .5-b)+(.5-b if mode=="maker" else -.5-t)-2*c
        filled += mass*f
        posted += mass*f*(not aggressive)
        adverse += mass*f*a
        joint += mass*a*(f*(g-J)-(1-f)*c)
        for k in range(1, 5):
            raw[k-1] += mass*(f*((1-a)*g**k+a*(g-J)**k)+(1-f)*(-c)**k)
    m, q2, q3, q4 = raw
    V = q2-m*m
    k3 = q3-3*m*q2+2*m**3
    k4 = q4-4*m*q3+6*m*m*q2-3*m**4-3*V*V
    bad = sum(p*env.informed_chance(n) for n,p in env.size_law)
    occ = (2*filled-(posted/2 if mode=="mixed" else 0))/5
    return dict(m=m, V=V, cumulants=(m,V,k3,k4), occupancy=occ, fills=filled,
                joint=joint, adverse=adverse, bad=bad)


def _regression(env, mode, n=1):
    a = _rates(env, mode)
    p, J = a["bad"], env.customer_demand.continuation_move
    gamma = 2*(a["joint"]-p*a["m"])/(J**2*p*(1-p+2*(n-1)*p))
    return dict(beta=0., gamma=gamma, status="exact")


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.RecoverySession):
        model = fw.RecoveryRound(env.decision)
        states = model.states(env)
        occ = _rates(env, mode)["occupancy"]
        options = dict(calendar_inventory={-1: occ/2, 0: 1-occ, 1: occ/2}, inventory_extrema=1,
                       convexity_at=lambda h: _regression(env, mode, h/env.decision),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=262144,
                                            wrap_tolerance=1e-14) for d in (1, 30)})
        start = "flat at renewal before any customer, no tickets, no previous event required"
        count = 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no scheduled outside pressure service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat without the required schedule"
        count = 64
    capital = fw.position_capital("perpetual", -env.grid.lot, env.grid.lot, env.capital_mark,
                                  env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=(-.02, -.015, -.01, -.005, .005, .01, .015, .02),
                 paths=count, seed=180061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤2 groups and 1 instruction per image",
                 "Memory": "1 position, 1 prior mark, 1 ticket", "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.RecoverySession):
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    a = _rates(env, mode)
    m, V, F, b = (a[k] for k in ("m", "V", "fills", "adverse"))
    age = env.decision
    if not (m > 0 and math.isclose(m, profile["edge"]*age, rel_tol=1e-10)
            and math.isclose(V, profile["variance"]*age, rel_tol=1e-10)):
        raise ArithmeticError("recovery moments disagree with the funded execution ledger")
    J = law.continuation_move
    elasticity = -b*J/m
    stop = J+m/b
    incidence = env.informed_probability*stop/J
    # Entry fees and estimated exit costs move together. At the last step
    # crossing may cease while posting remains possible for mixed.
    cap = 35/64 if mode=="taker" else 71/64
    crossing = f"positive through +{cap:.8g}, then idle"
    r = law.long_probability
    post_zero = (3.5-6*env.informed_probability-env.new_cost*(1-r)/r)/2
    if mode=="mixed" and post_zero < cap:
        crossing = f"zero at +{post_zero:.8g}, negative to +{cap:.8g}, then idle"
    return {**resources, "Capacity": "1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity": (f"E={elasticity:.8g} on RMS jump scale, J zero {stop:.8g} ticks "
                                       f"between {math.floor(stop)} and {math.ceil(stop)}"),
            "Toxicity sensitivity": (f"E={elasticity:.8g}, incidence zero "+
                                    (f"{incidence:.8g}" if incidence<=1/7 else "unreachable on [0,1/7]")),
            "Flow sensitivity": "E=1, zero only at 0 visits/s",
            "Fee sensitivity": f"E={-2*F*env.taker_fee/m:.8g}, slope {-2*F/age:.8g}/s, {crossing}",
            "Interval sensitivity": f"E undefined at {age:g} s, both limits μ/10={m/(10*age):.8g}/s",
            "Latency class": "min, positive through 300 s for aligned rational timers"}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = "positive" if mode=="maker" else "negative"
        kurt = "positive" if mode=="taker" else "negative on Deep, positive otherwise"
        spread = {"maker": "+F", "mixed": "−1/4", "taker": "−F"}[mode]
        roi = ("Sum coefficients of H(z)ⁿ on the U/16 grid. Scale cash by C. "
               "Split the ES05 atom and use strict loss.")
        horizon = ("Large n=T/A. Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew "+skew+
                   " Θ(n⁻½), excess "+kurt+" Θ(n⁻¹), −log loss +Θ(Tι). "
                   "Outer quantiles differ from mean by ±Θ(SD), median by o(SD), ES05 by −Θ(SD). "
                   "Idle 0, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A from the size and reach mixture in §8.",
                          "Signed Θ((J*−J)bU/A), b the paid adverse mass. Idle zero.", "exact"),
            "Sources of edge": ("Spread "+spread+", basis 4F, inventory mark −Jb, "
                                "fees −Σfᵢ per executed leg in expectation, messages −cN. "
                                "Fill mark, funding and rewards zero. Multiply by U/A.",
                                "Spread signed Θ(F), basis +Θ(F), mark −Θ(Jb), fees −Θ(F), "
                                "messages −Θ(cN) in tick-lots at fixed fee ratios. Idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[Y²]−m².",
                              "Positive Θ(U²/A) at interior ratios. Idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ((J*−J)b/√(AV)). Idle undefined.", "exact"),
            "Signed skew time": ("A sgn(κ₃)κ₃²/V³ from the central third moment of Y.",
                                 skew.capitalize()+" Θ(A) locally. Idle undefined.", "exact"),
            "Kurtosis time": ("Aκ₄/V² with κ₄=E[(Y−m)⁴]−3V².",
                              kurt.capitalize()+" Θ(A) locally. Idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(tY)/A over t≤0.",
                                       "Positive Θ(m²/(AV)) as m↓0 with V>0. Idle infinite.", "numeric"),
            "Drawdown exponent": ("Positive R with E exp(−RUY)=1.",
                                  "Positive Θ(m/(UV)) in the same limit. Idle infinite.", "numeric"),
            "Tail class": ("Finite outcomes and bounded intravisit drawdowns.",
                           "Both ends bounded at fixed n. Extrema ±Θ(nU). Idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=2 cov(Y,B) z₀/[J²p(1−p) tick].",
                                            "Negative Γ of order Θ(z₀/tick) at preset ratios. Idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Evaluate only at a positive finite e-fold time.",
                                              "Undefined at zero relaxation in every row.", "exact"),
            "Inventory": ("O=(2F−P/2)/5 with P the passive-to-immediate mass. "
                          "Masses O/2,1−O,O/2, RMS z₀√O, cap z₀. Flat renewal gives τ=0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), zero renewal memory. Idle zero.", "exact"),
            "Capital": ("C=m_init P₀ z₀ with operating credit.", "Positive Θ(m_init P₀ z₀) also at rest.", "exact"),
            "One-day ROI": (roi, horizon, "numeric"),
            "Thirty-day ROI": (roi, horizon, "numeric"),
            "Capacity": ("Scale clip with the same funded one-lot limit.",
                         "Zero marginal gain from one lot onward. Idle elasticity undefined.", "exact"),
            "Volatility sensitivity": ("RMS=J√p ticks per visit. Interpolate E=−Jb/m, J*=J+m/b.",
                                       "Negative Θ(Jb/m), grid break bracket around J*. No diffusion. Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Change incidence a with forecast fixed. E=−Jb/m. Zero at aJ*/J if feasible.",
                                     "Negative Θ(Jb/m). Reachable distance Θ(am/(Jb)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("Visit rate λ=1/A. Dilate the aligned service clock.",
                                 "Positive Θ(1) elasticity. Break at shutdown. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Add (s−1)f_T ticks per leg. Local E=−2F f_T/m. Reprice at the §8 steps.",
                                "Negative Θ(F f_T/m). Break at Θ(1) added ticks here. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=u/v reduced. Multiply μ by min(u,1+⌊v/10⌋)/u.",
                                     "Drop −Θ(mU/A) on either side of A. No derivative. Idle zero.", "exact"),
            "Latency class": ("Largest profitable rational timer through 300 s.",
                              "Minutes with +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Check the latest sweep against at most five prints and its predecessor.",
                               "Θ(1) on the specified ladder.", "exact"),
            "Memory": ("Confirmed position, pending ticket and last pre-sweep reference.",
                       "Θ(1) beyond delivered messages.", "exact"),
            "Offline cost": ("Read fixed market and policy inputs.", "Θ(1) setup, no solver.", "exact")}
    return result


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def market(p):
        e = markets[p["name"]]
        bump = p.get("fee", 0.)
        return fw.recovery_preset(e.name, long_probability=p.get("r", e.customer_demand.long_probability),
                                  incidence=p.get("a", 7/64), move=p.get("J", 6.),
                                  maker=e.maker_fee+bump, taker=e.taker_fee+bump)

    @lru_cache(None)
    def measured(e, mode, clip):
        return _kernel(e, mode, partial(policy, clip=clip))

    def live(p, clip=1):
        return measured(market(p), p["mode"], clip)

    def rate(p):
        return _rates(market(p), p["mode"])

    def calendar(p):
        e, mode = market(p), p["mode"]
        model = fw.RecoveryRound(e.decision)
        total = 0.
        for outcome, weight in e.customer_demand.outcomes(e):
            _, _, seconds = model.settle(e, mode, policy, *outcome)
            total += weight*sum(abs(q)*d for q,d in seconds.items())
        return total/e.decision

    def paid_gap(p):
        k = live(p)
        return k.weight@np.maximum(19/8-k.gain, 0.)

    def scaled(p):
        r = market(p).customer_demand.long_probability
        return {"maker": (216*r-4, 8766*r+2), "taker": (55, 1654),
                "mixed": (53+51*r, 2631*r+1655)}[p["mode"]][p["j"]]

    def moment(p):
        k = live(p)
        return (128,1024)[p["j"]]*(k.weight@k.gain**(p["j"]+1))

    changes = [dict(p, **change) for p in points for change in (
        {}, {"a": .1}, {"a": .125}, {"J": 0.}, {"J": 8.}, {"J": 24.},
        *({"fee": b} for b in (.25, 29/64, .5, 35/64, .625, 61/64, 1., 71/64, 1.25)))]
    return {
        "cash": dict(points=changes, formula=lambda p: rate(p)["m"],
                     reference=lambda p: live(p).cumulants(1)[0]*market(p).decision),
        "cumulants": dict(points=[dict(p, j=j) for p in points for j in (1,2,3)],
                          formula=lambda p: rate(p)["cumulants"][p["j"]],
                          reference=lambda p: live(p).cumulants()[p["j"]]*market(p).decision),
        "calendar": dict(points=points, formula=lambda p: rate(p)["occupancy"], reference=calendar),
        "clip": dict(points=points, formula=lambda p: rate(p)["m"],
                     reference=lambda p: live(p, 2).cumulants(1)[0]*market(p).decision),
        "frontier": dict(points=[dict(p, j=j, r=r) for p in points[:3] for j in (0,1)
                                 for r in (.01, .195, .20, .375, .4, .41, .415, .875)],
                         formula=scaled, reference=moment),
        "curvature": dict(points=[dict(p, n=n) for p in points for n in (1,2,8)],
                          formula=lambda p: _regression(market(p), p["mode"], p["n"])["gamma"],
                          reference=lambda p: fw.joint_convexity(
                              live(p), p["n"]*market(p).decision, 0)["gamma"]),
        "shortfall": dict(points=[dict(p, a=a) for p in points if p["mode"]=="taker"
                                  for a in (.10, 7/64, .125)],
                          formula=lambda p: 57/32+1.5*p["a"], reference=paid_gap),
    }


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
                def record(view, e, role):
                    times[role].append((view, e))
                    return policy(view, e, role)
                for outcome, _ in env.customer_demand.outcomes(env):
                    model.settle(env, mode, record, *outcome, lag=env.customer_demand.slot/2)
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
