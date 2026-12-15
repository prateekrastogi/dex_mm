"""E18. Restore one lot only after a dated outside sweep and a surviving concession."""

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


def _match(view, env, phase):
    image = fw.new_cohort_image(view, env)
    if (image is None or not fw.renewed_fixed_book(image, env, touch_only=phase==3)
            or image.account.message_slots != 1 or image.touch.ask-image.touch.bid != 1
            or env.grid.price_origin):
        return False
    law = env.customer_demand
    t, h = fw._band_number(image.source), fw._band_number(law.slot)
    return (t % (law.slots*h) == phase*h and fw._band_number(image.account.message_reset) == t+h
            and law.in_window(image.source, fw._grid_scalar(view.time), env))


def _pulse(view, env):
    """Check the opening sweep and any undrained closing trades from the last visit."""
    image, groups, prints = view.image, view.scheduled_sweeps, view.trades
    if (not isinstance(view.prior_marks, tuple) or not view.prior_marks
            or not fw._reported_number(view.prior_marks[-1])
            or fw._band_number(view.prior_marks[-1]) != fw._band_number(image.perp_mark)
            or not isinstance(groups, tuple) or not 1 <= len(groups) <= 2
            or not isinstance(prints, tuple)
            or any(not isinstance(g, fw.ScheduledSweep) or not fw._reported_number(g.source)
                   or g.source < 0 or not fw._integer(g.taker_side) or g.taker_side not in (-1, 1)
                   or not fw._integer(g.lots) for g in groups)):
        return None
    last, law = groups[-1], env.customer_demand
    t = fw._band_number(image.source)
    if fw._band_number(last.source) != t:
        return None
    earlier = t-2*fw._band_number(law.slot)
    if len(groups)==2 and (fw._band_number(groups[0].source) != earlier
                           or int(groups[0].lots) != law.exit_lots):
        return None
    i = int(last.lots)-law.pulse_lots
    if i not in (0, 1, 2):
        return None
    step, side = fw._band_number(env.grid.tick), int(last.taker_side)
    shift = (image.touch.bid+Fraction(1, 2))*step-fw._band_number(image.perp_mark)
    if shift != side*4*step:
        return None
    count = 4+int(i>0)
    previous = len(prints)-count
    if previous not in ((2, 3) if len(groups)==2 else (0,)):
        return None
    if any(not isinstance(trade, fw.PublicTrade) or not fw._reported_number(trade.source)
           or not all(fw._integer(x) for x in trade[1:]) for trade in prints):
        return None
    if previous:
        # A deferred final sweep takes the restored touch and one more
        # lot, possibly across an empty interval. A prior IOC is optional.
        g = int(groups[0].taker_side)
        a, b = prints[previous-2:previous]
        best = fw._band_number(image.perp_mark)/step+Fraction(g, 2)
        if (any(fw._band_number(trade.source)!=earlier or int(trade.taker_side)!=g
                for trade in (a,b)) or int(a.lots)!=env.size_at_depth or int(b.lots)!=1
                or int(a.tick)!=best or g*(int(b.tick)-best)<0):
            return None
        if previous==3:
            prior = prints[0]
            earliest = earlier-fw._band_number(law.slot)+fw._band_number(env.observation_delay)
            if (int(b.tick)==best or not (fw._band_number(env.effect_at(float(earliest)))
                    <= fw._band_number(prior.source) <= earlier)
                    or int(prior.taker_side)!=-g or int(prior.tick)!=best-g or int(prior.lots)!=1):
                return None
    first = image.touch.ask-4 if side==1 else image.touch.bid+4
    for j, trade in enumerate(prints[-count:]):
        if (fw._band_number(trade.source) != t or int(trade.taker_side) != side
                or int(trade.tick) != first+j*side
                or int(trade.lots) != (env.size_at_depth if j<4 else i)):
            return None
    return -side, (1, 3, 7)[i]


def policy(state, env, mode, *, clip=1, incidence=7/64, loss=6, cushion=5/8):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("unknown role or inadmissible lots")
    if not (fw._band_input(incidence) and 0 <= fw._band_number(incidence) <= Fraction(1, 7)
            and fw._band_input(cushion) and cushion >= 0 and fw._band_input(loss) and loss >= 0):
        raise ValueError("invalid news assessment or cushion")
    law = env.customer_demand
    if not isinstance(law, fw.RecoverySession):
        return ()
    if state is law:
        return partial(policy, clip=clip, incidence=incidence, loss=loss, cushion=cushion)
    if (not isinstance(state, fw.PathObservation) or not isinstance(state.image, fw.MarketImage)
            or not fw._reported_number(state.inventory)):
        return ()
    reducing = bool(state.inventory)
    if not _match(state, env, 3 if reducing else 1):
        return ()
    image = state.image
    mark = Fraction(str(image.perp_mark))
    step, lot = Fraction(str(env.grid.tick)), Fraction(str(env.grid.lot))
    exit_cost = step/2+Fraction(str(env.taker_fee))
    if reducing:
        if abs(fw._band_number(state.inventory)) != lot or (2*image.touch.bid+1)*step != 2*mark:
            return ()
        side = -1 if state.inventory > 0 else 1
        limit = mark+side*exit_cost
    else:
        if not law.supports_visit(image.source, phase=1):
            return ()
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


def _entry_thresholds(env):
    """Common fee increments through which posting and crossing remain eligible."""
    # Compare the exact fee increments, including equality.
    tick, lot, maker, taker, c = (Fraction(str(x)) for x in
                                    (env.grid.tick, env.grid.lot, env.maker_fee, env.taker_fee, env.new_cost))
    maker, taker, c = maker/tick, taker/tick, c/(tick*lot)
    width = Fraction(9, 8)+taker+2*c
    for factor in (1, 3, 7):
        margin = 4-Fraction(42*factor, 64)-width
        yield factor, (margin+Fraction(1, 2)-maker)/2, (margin-Fraction(1, 2)-taker)/2


def _rates(env, mode, bump=0):
    """Closed first four cumulants in tick-lots on the fee cells in §8."""
    bump = fw._band_number(bump)
    law = env.customer_demand
    tick, lot = fw._band_number(env.grid.tick), fw._band_number(env.grid.lot)
    unit = tick*lot
    # Work in decimal tick-lots, with each cash posting rounded once as
    # on the ledger. The common fee intervention is linear within a cell.
    J = Fraction(float(law.continuation_move*env.grid.lot))/unit
    one = Fraction(env.grid.cash_unit)/unit
    r = fw._band_number(law.long_probability)
    c = Fraction(float(env.new_cost))/unit
    b, t = (Fraction(float(f*env.grid.lot))/unit for f in (env.maker_fee, env.taker_fee))
    half = one/2
    raw = [0]*4
    joint = filled = posted = adverse = exposure = bad = 0
    for (lots, fraction), (factor, post, take) in zip(env.size_law, _entry_thresholds(env)):
        mass, a = fw._band_number(fraction), fw._band_number(env.informed_chance(lots))
        bad += mass*a
        aggressive = mode != "maker" and take >= bump
        if post < bump or (mode == "taker" and not aggressive):
            continue
        f = 1 if aggressive else r
        g = 4*one+(-half-t if aggressive else half-b)+(half-b if mode=="maker" else -half-t)-2*(c+bump)
        filled += mass*f
        posted += mass*f*(not aggressive)
        adverse += mass*f*a
        exposure += mass*f*factor
        joint += mass*a*(f*(g-J)-(1-f)*c)
        for k in range(1, 5):
            raw[k-1] += mass*(f*((1-a)*g**k+a*(g-J)**k)+(1-f)*(-c)**k)
    m, q2, q3, q4 = raw
    V = q2-m*m
    k3 = q3-3*m*q2+2*m**3
    k4 = q4-4*m*q3+6*m*m*q2-3*m**4-3*V*V
    immediate = (fw._band_number(env.observation_delay)+fw._band_number(env.effect_delay))/fw._band_number(law.slot)
    occ = (2*filled-(posted*(1-immediate) if mode=="mixed" else 0))/5
    spread = filled if mode=="maker" else posted-filled
    return dict(m=m, V=V, paid_jump=J, cumulants=(m,V,k3,k4), occupancy=occ, fills=filled,
                spread=spread*one, joint=joint, adverse=adverse, bad=bad, incidence_exposure=exposure)


def _regression(env, mode, n=1):
    a = _rates(env, mode)
    p, J = a["bad"], fw._band_number(env.customer_demand.continuation_move)/fw._band_number(env.grid.tick)
    if not p or not J:
        return dict(status="unavailable", reason="reference variance is zero")
    gamma = 2*(a["joint"]-p*a["m"])/(J**2*p*(1-p+2*(fw._band_number(n)-1)*p))
    return dict(beta=0., gamma=float(gamma*fw._band_number(env.grid.lot)/fw._band_number(env.grid.tick)), status="exact")


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.RecoverySession):
        model = fw.RecoveryRound(env.decision)
        states = model.states(env)
        occ = float(_rates(env, mode)["occupancy"])
        calendar = {-env.grid.lot: occ/2, 0: 1-occ, env.grid.lot: occ/2} if occ else {0: 1.}
        options = dict(calendar_inventory=calendar, inventory_extrema=max(calendar),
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
    unit = env.grid.cash_unit if isinstance(env.customer_demand, fw.RecoverySession) else 1.
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(x/unit for x in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
                 paths=count, seed=180061)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial)


def _fee_break(env, mode):
    """Each §8 cell includes its upper end. Removing a losing order can restore profit."""
    ends = set()
    for _, post, take in _entry_thresholds(env):
        if mode != "taker":
            ends.add(post)
        if mode != "maker":
            ends.add(take)
    def show(value):
        return f"{float(value):.8g}"

    previous = 0
    losses = []
    for bump in sorted(d for d in ends if d > 0):
        cell = _rates(env, mode, bump)
        if cell["m"] <= 0 and cell["fills"]:
            root = bump+cell["m"]/(2*cell["fills"])
            if root <= previous:
                losses.append(f"negative on (+{show(previous)},+{show(bump)}]")
            elif root == bump:
                losses.append(f"zero at +{show(bump)}")
            else:
                label = str(root) if show(root) in (show(previous), show(bump)) else show(root)
                losses.append(f"zero at +{label}, negative to +{show(bump)}")
        previous = bump
    if not losses:
        return f"positive through +{show(previous)}, then idle"
    if len(losses)==1 and cell["m"]<=0:
        return losses[0]+", then idle"
    return ", ".join(losses)+f", positive elsewhere through +{show(previous)}, then idle"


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
    age, unit = env.decision, env.grid.cash_unit
    if not (m > 0 and math.isclose(m*unit, profile["edge"]*age, rel_tol=1e-10)
            and math.isclose(V*unit**2, profile["variance"]*age, rel_tol=1e-10)):
        raise ArithmeticError("recovery moments disagree with the funded execution ledger")
    J = a["paid_jump"]
    without_jump = m+b*J
    elasticity = -b*J/m if J else 0.
    volatility = "RMS fixed at zero, E undefined, no zero for J≥0"
    if b:
        stop = fw.paid_jump_break(env.grid, without_jump/b)
        if J:
            rms = f"E={float(elasticity):.8g}"
        else:
            # Factor b/sqrt(p) as (b/p)*sqrt(p). Normalize p before
            # converting to float so a rare event keeps its significant bits.
            p = a["bad"]
            shift = (p.denominator.bit_length()-p.numerator.bit_length())//2
            root_p = math.ldexp(math.sqrt(float(p*(1 << (2*shift)))), -shift)
            rms_slope = -float(b/p)*root_p*unit/age
            rms = f"E undefined at zero, right slope {rms_slope:.8g}/s"
        volatility = rms+" on RMS jump scale, "
        if stop is None:
            volatility += "J zero outside distinguishable tick grid"
        else:
            volatility += (f"J zero {float(stop):.8g} ticks "
                           f"between {math.floor(stop)} and {math.ceil(stop)}")
    slope = -J*a["incidence_exposure"]
    toxicity = (f"E={float(elasticity):.8g}" if env.informed_probability else
                f"E undefined at zero, right slope {slope*unit/age:.8g}/s")
    incidence = -without_jump/slope if slope else math.inf
    crossing = _fee_break(env, mode)
    return {**resources, "Capacity": "1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity": volatility,
            "Toxicity sensitivity": (f"{toxicity}, incidence zero "+
                                    (f"{float(incidence):.8g}" if incidence<=Fraction(1,7) else "unreachable on [0,1/7]")),
            "Flow sensitivity": "E=1, zero only at 0 visits/s",
            "Fee sensitivity": f"E={-2*F*env.grid.in_ticks(env.taker_fee)/m:.8g}, slope {-2*F*unit/age:.8g}/s, {crossing}",
            "Interval sensitivity": f"E undefined at {age:g} s, both limits μ/10={m*unit/(10*age):.8g}/s",
            "Latency class": "min, positive through 300 s for aligned rational timers"}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = "positive" if mode=="maker" else "negative"
        kurt = "positive" if mode=="taker" else "negative on Deep, positive otherwise"
        spread = {"maker": "+F", "mixed": "P−F (P passive-to-immediate mass)", "taker": "−F"}[mode]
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
                                "Spread signed Θ(F) near presets, basis +Θ(F), mark −Θ(Jb), fees −Θ(F), "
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
            "Inventory": ("O=[2F−P(1−ℓ)]/5, P passive-to-immediate mass, ℓ delay to effect in slots from publication. "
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
            "Time per event": ("Check ≤5 current prints and ≤3 retained prints from the last exit.",
                               "Θ(1) on the specified ladder.", "exact"),
            "Memory": ("Confirmed position, pending ticket and last pre-sweep reference.",
                       "Θ(1) beyond delivered messages.", "exact"),
            "Offline cost": ("Read fixed market and policy inputs.", "Θ(1) setup, no solver.", "exact")}
    return result


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]
    grids = [dict(p, grid=g) for p in points[3:6]
             for g in ((.5, 2.), (.1, .3), (2., 3.))]

    def market(p):
        e = markets[p["name"]]
        bump = p.get("fee", 0.)
        taker = e.taker_fee+bump
        if p.get("next_taker"):
            taker = math.nextafter(taker, math.inf)
        e = fw.recovery_preset(e.name, long_probability=p.get("r", e.customer_demand.long_probability),
                               incidence=p.get("a", 7/64), move=p.get("J", 6.),
                               maker=e.maker_fee+bump, taker=taker)
        return fw.service_grid(e, *p["grid"]) if "grid" in p else e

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

    def inventory(p):
        e = market(p)
        options = experiment(e, p["mode"])["profile_options"]
        return math.fsum(abs(q)*w for q, w in options["calendar_inventory"].items())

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
    shifted = [dict(p, fee=b) for p in points[3:6] for b in (.5, .625, 1.25)]
    adjacent = [dict(p, fee=b, next_taker=True) for p in points[3:6] for b in (29/64, 35/64, 71/64)]
    return {
        "cash": dict(points=changes+adjacent+grids+[dict(p, channel="spread") for p in shifted],
                     formula=lambda p: rate(p)[p.get("channel", "m")],
                     reference=lambda p: market(p).decision*(live(p).mean_channels()["spread"]
                         if "channel" in p else live(p).cumulants(1)[0])/market(p).grid.cash_unit),
        "cumulants": dict(points=[dict(p, j=j) for p in points+grids for j in (1,2,3)],
                          formula=lambda p: rate(p)["cumulants"][p["j"]],
                          reference=lambda p: live(p).cumulants()[p["j"]]*market(p).decision
                          /market(p).grid.cash_unit**(p["j"]+1)),
        "calendar": dict(points=points+shifted+grids, formula=inventory, reference=calendar),
        "clip": dict(points=points, formula=lambda p: rate(p)["m"],
                     reference=lambda p: live(p, 2).cumulants(1)[0]*market(p).decision),
        "frontier": dict(points=[dict(p, j=j, r=r) for p in points[:3] for j in (0,1)
                                 for r in (.01, .195, .20, .375, .4, .41, .415, .875)],
                         formula=scaled, reference=moment),
        "curvature": dict(points=[dict(p, n=n) for p in points+grids for n in (1,2,8)],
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
