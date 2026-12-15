"""E17. Select the next opening side by the timing of a public pair of sweeps."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _phase(view, env):
    """Validate the scheduled account, book, price displacement and callback."""
    law = env.customer_demand
    image = fw.new_cohort_image(view, env)
    if (not isinstance(law, fw.PairedSession) or image is None
            or not fw.renewed_fixed_book(image, env)
            or image.account.message_slots != 1 or not fw._reported_number(view.inventory)
            or image.touch.ask-image.touch.bid != 6 or env.grid.price_origin):
        return None
    stamp, slot = fw._band_number(image.source), fw._band_number(law.slot)
    if (stamp % slot or fw._band_number(image.account.message_reset) != stamp+slot
            or not law.in_window(image.source, fw._grid_scalar(view.time), env)):
        return None
    phase = int(stamp // slot) % law.slots
    tick = fw._band_number(env.grid.tick)
    mark = fw._band_number(image.perp_mark)
    gap = abs(mark-(image.touch.bid+3)*tick)
    if mark % tick or (gap and (phase >= 2 or gap != fw._band_number(env.dislocation))):
        return None
    return phase


def update_score(register, groups, source, law):
    """Consume one scheduled delivery, including empty slots. Pass 0 on a feed gap.

    Use the expected source date. At an opening reset only after the attempt or
    timeout. Keep processing the three following deliveries on a skipped visit.
    """
    if (not isinstance(law, fw.PairedSession) or not fw._integer(register)
            or not isinstance(groups, tuple) or len(groups) > 1
            or not fw._band_input(source) or source < 0):
        return 0
    stamp = fw._band_number(source)
    index, remainder = divmod(stamp, fw._band_number(law.slot))
    if remainder:
        return 0
    phase, register = index % law.slots, int(register)
    if not groups:
        if phase == 0:
            return 3
        # A late second lot is still possible at slot 2. A timely pair
        # must be followed by an empty slot 3.
        if (phase == 2 and abs(register) == 2) or (phase == 3 and abs(register) == 1):
            return register
        return 0
    t = groups[0]
    if (not isinstance(t, fw.ScheduledSweep) or not fw._integer(t.taker_side)
            or t.taker_side not in (-1, 1) or not fw._integer(t.lots)
            or int(t.lots) != law.lots or not fw._reported_number(t.source)
            or fw._band_number(t.source) != stamp):
        return 0
    side = int(t.taker_side)
    if phase == 1 and register == 3:
        return -2*side
    if phase in (2, 3) and register == 2*side:
        return side if phase == 2 else -side
    return 0


def scored_opening(view, register, law):
    """Encode a completed streaming score for policy using the evaluator's representative pair."""
    if (not isinstance(view, fw.PathObservation) or not isinstance(view.image, fw.MarketImage)
            or not isinstance(law, fw.PairedSession) or not fw._reported_number(view.image.source)
            or not isinstance(view.scheduled_sweeps, tuple) or view.scheduled_sweeps
            or not fw._integer(register) or register not in (-1, 1)):
        return None
    end, h = fw._band_number(view.image.source), fw._band_number(law.slot)
    if end < 4*h or end % (4*h):
        return None
    groups = (fw.ScheduledSweep(float(end-3*h), -1, law.lots),
              fw.ScheduledSweep(float(end-(2 if register == 1 else 1)*h), 1, law.lots))
    return view._replace(scheduled_sweeps=groups)


def _score(view, law):
    """Apply the streaming transition to the two reports supplied at an opening."""
    groups = view.scheduled_sweeps
    if not isinstance(groups, tuple) or len(groups) != 2:
        return 0
    end, h = fw._band_number(view.image.source), fw._band_number(law.slot)
    if end < 4*h:
        return 0
    first = update_score(3, groups[:1], end-3*h, law)
    return (update_score(first, groups[1:], end-2*h, law)
            or update_score(first, groups[1:], end-h, law))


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
    if _phase(view, env) not in (1, 2) or abs(fw._band_number(view.inventory)) != fw._band_number(env.grid.lot):
        return ()
    return _order(view, env, mode, -1 if view.inventory > 0 else 1, True)


def policy(state, env, mode, *, clip=1):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("unknown order mode or illegal clip")
    if not isinstance(env.customer_demand, fw.PairedSession):
        return ()
    side = 0
    if (_phase(state, env) == 0 and not state.inventory
            and env.customer_demand.supports_visit(state.image.source)):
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


def _terms(env, mode):
    """Keep settled cash and the probability law separate from displayed precision."""
    law = env.customer_demand
    t, z = 2*fw._band_number(law.alignment)-1, 2*fw._band_number(law.persistence)-1
    K = (1+z*t*t)/2
    grid = env.grid
    x, tick = fw._band_number(law.displacement_probability), fw._band_number(grid.tick)
    D = fw._band_number(env.dislocation)/tick
    unit = tick*fw._band_number(grid.lot)
    c = Fraction(float(env.new_cost))/unit
    f_m, f_t = (Fraction(float(v*grid.lot))/unit for v in (env.maker_fee, env.taker_fee))
    # Keep the exact price comparison at a fee tie.
    crosses = (Fraction(str(env.dislocation)) - 5*Fraction(str(grid.tick))
               >= Fraction(str(env.taker_fee)) - Fraction(str(env.maker_fee)))
    maker = mode == "maker" or (mode == "mixed" and not crosses)
    p = 0 if mode == "taker" else (1-x)/2
    q = x/4 if maker else 0
    b = x/2 if crosses and mode != "maker" else 0
    passive, fills = p+q, p+q+b
    # The ledger posts spread and basis separately, before they offset.
    two, three, basis = (Fraction(float(k*unit))/unit for k in (2, 3, D))
    shock, news = (Fraction(float(v*grid.lot))/unit for v in (law.late_move, env.news_move))
    advantage = basis-2*two
    base = 2*(two-f_m-c)
    shifted = base+2*advantage
    taken = 2*(basis-three-f_t-c)
    miss = 0 if mode == "taker" else -c
    late = shock+c
    sensitivity = passive*late+q*advantage
    m = (1-fills)*miss+p*base+q*shifted+b*taken-(1-K)*sensitivity
    second = (1-fills)*miss**2+b*taken**2+fills*news**2/2
    for prob, value, cost in ((p, base, late), (q, shifted, late+advantage)):
        second += prob*(K*value**2+(1-K)*(value-cost)**2)
    V = second-m*m+sensitivity**2*(z*t)**2*(1-t*t)/2
    tickets = (0 if mode == "taker" else 1-fills)+2*fills+passive*(1-K)
    rates = dict(m=m, V=V, K=K, fills=fills, passive=passive, shifted=q, immediate=b,
                 occupancy=(fills+(1-K)*passive)/4, tickets=tickets)
    return rates, sensitivity, p*(base+c)+q*(shifted+c), news


def _rates(env, mode):
    return {k: float(v) for k, v in _terms(env, mode)[0].items()}


def _kernel(env, mode, algorithm=policy, prefix=None, cold=True):
    model = fw.PairedRound(env.decision, prefix=prefix)
    states = model.states(env)
    return fw.compile_policy(model, states if cold else states[1:], env, mode, algorithm)


def _gamma(env, mode, n):
    """Closed stationary curvature at n complete pairs. See the joint-moment proof."""
    law = env.customer_demand
    a, z = law.early_chance(1, 1), 2*fw._band_number(law.persistence)-1
    tick = fw._band_number(env.grid.tick)
    L, J = (fw._band_number(v)/tick for v in (law.late_move, env.news_move))
    rates, S, W, news = _terms(env, mode)
    h = 1/(2*a*(1-a))
    same = (h-2)*L**2*((1-rates["K"])*S-z*W)
    # One factor is paid news in tick-lots, the other is the price move in ticks.
    next_pair = S*L**2*(1-z*(2*a-1)**2*(h-1))+rates["fills"]*news*J*L
    v = (h-1)*L**2
    fourth = L**4*sum(1-k+(1-k)**4/k**3 for k in (a, 1-a))/2
    total = v+J**2/2
    den = n*(fourth+3*v*J**2+J**4/2-total**2)+2*n*(n-1)*total**2
    return float(fw._band_number(env.grid.lot)/tick*2*(n*same+(n-1)*next_pair)/den)


def _convexity(env, mode):
    """Project the paid signed kernel, retaining the last pair's actual prefix."""
    tick = fw._band_number(env.grid.tick)
    start = fw._band_number(env.capital_mark)

    @lru_cache(None)
    def move_index(move):
        index = round(Fraction(float(move))/tick)
        lower, value, upper = (float(start+k*tick)-env.capital_mark
                               for k in (index-1, index, index+1))
        if not lower < value == move < upper:
            raise ArithmeticError("paired mark is not identifiable on its tick grid")
        return index

    @lru_cache(None)
    def operating():
        kernel = _kernel(env, mode, cold=False)
        pi = kernel._block_inverse()[0]
        # First two move moments entering each next state, including its mass.
        first, second = [0]*kernel.n, [0]*kernel.n
        for i, j, p, x, y in atoms(kernel):
            first[j] += pi[i]*p*x
            second[j] += pi[i]*p*x*x
        return pi, first, second, moments(kernel, pi, first, second)

    def atoms(kernel):
        for i, j, move, (p, row) in zip(kernel.source, kernel.destination,
                                      kernel.move, kernel._exact_atoms):
            # Every allowed shock is on grid. Recover its integer index after
            # the ledger has differenced two binary price levels.
            yield i, j, p, move_index(move), sum(row)

    def moments(kernel, pi, first, second):
        previous_variance = sum(second)
        mean = variance = fourth = cross = adjacent = 0
        for i, j, p, x, y in atoms(kernel):
            weight = pi[i]*p
            mean += weight*y
            variance += weight*x*x
            fourth += weight*x**4
            cross += weight*y*x*x
            adjacent += p*y*(second[i]-pi[i]*previous_variance+2*x*first[i])
        return mean, variance, fourth-variance**2, cross-mean*variance, adjacent

    def regression(seconds):
        if not math.isfinite(seconds):
            return dict(status="unavailable", reason="no finite relaxation horizon")
        pi, first, second, (m, v, d, same, prior) = operating()
        n, remainder = divmod(fw._band_number(seconds), fw._band_number(env.decision))
        cov = n*same+max(0, n-1)*prior
        mean, variance, den = n*m, n*v, n*d+2*n*(n-1)*v**2
        if remainder:
            end = _kernel(env, mode, prefix=float(remainder), cold=False)
            my, vx, dx, current, lag = moments(end, pi, first, second)
            cov += current+(lag if n else 0)
            den += dx+4*variance*vx
            variance += vx
            mean += my
        if not variance or not den:
            reason = "reference variance is zero" if not variance else "quadratic regression lacks rank"
            return dict(status="unavailable", reason=reason)
        # Joint reflection kills the linear term. Convert ticks to price units.
        quad = cov/den
        ratio = den/variance**2
        return dict(beta=0., gamma=float(2*quad/tick**2), intercept=float(mean-quad*variance),
                    status="exact", method="stationary signed-pair joint moments",
                    gram_condition=float(max(ratio, 1/ratio)))
    return regression


def experiment(env, mode):
    law = env.customer_demand
    active = isinstance(law, fw.PairedSession)
    if active:
        model = fw.PairedRound(env.decision)
        states = model.states(env)
        rates = _rates(env, mode)
        occ = rates["occupancy"]
        mixes = np.zeros((3, len(states)), dtype=object)
        mixes[0, 0] = 1
        weight = dict(law.displacements())
        for j, (h, b, w) in enumerate(states[1:], 1):
            mixes[1 if h == b else 2, j] = weight[w]/2
        lot = env.grid.lot
        options = dict(calendar_inventory={-lot: occ/2, 0: 1-occ, lot: occ/2}, inventory_extrema=lot,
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
    unit = env.grid.cash_unit if active else 1.
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=tuple(t/unit for t in (-.02, -.015, -.01, -.005, .005, .01, .015, .02)),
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
    exact = _terms(env, mode)[0]
    m, V, F = (float(exact[k]) for k in ("m", "V", "fills"))
    age = env.decision
    unit = env.grid.cash_unit
    if not (m > 0 and math.isclose(m*unit, profile["edge"]*age, rel_tol=1e-10)
            and math.isclose(V*unit**2, profile["variance"]*age, rel_tol=1e-10)):
        raise ArithmeticError("paid service does not match the two-customer moments")
    late = exact["passive"]*(1-exact["K"])
    news = "E=0" if env.news_move else "E undefined at zero, right slope 0"
    tox = "E=0, no break"
    if late:
        unit_exact = fw._band_number(env.grid.tick)*fw._band_number(env.grid.lot)
        paid = Fraction(float(law.late_move*env.grid.lot))/unit_exact
        a = law.early_chance(1, 1)
        odds = a/(1-a)
        step = odds.numerator*odds.denominator
        boundary = fw.paid_jump_break(env.grid, paid+exact["m"]/late, step)
        tox = f"E={float(-late*paid/exact['m']):.8g}, "
        if boundary is None:
            tox += "zero outside distinguishable tick grid"
        else:
            lo = step*(boundary//step)
            tox += f"interpolated zero {float(boundary):.8g} ticks, grid bracket [{lo},{lo+step}]"
    return {**resources, "Capacity": "1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity": news+", no break in independent news",
            "Toxicity sensitivity": tox,
            "Flow sensitivity": "E=1, zero only at 0 pairs/s",
            "Fee sensitivity": (f"E={-2*F*env.grid.in_ticks(env.taker_fee)/m:.8g}, slope {-2*F*unit/age:.8g}/s, "
                                f"break +{m/(2*F):.8g} ticks, ticket break "
                                f"{env.grid.in_tick_lots(env.new_cost)+float(exact['m']/exact['tickets']):.8g} tick-lots"),
            "Interval sensitivity": f"E undefined at {age:g} s, both limits μ/8={m*unit/(8*age):.8g}/s",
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
        if p["name"] == "Curvature cancellation":
            return fw.paired_preset(p["name"], displacement_probability=.4, alignment=.75,
                                    persistence=.75, late_move=3., news=p["news"], message=p["ticket"],
                                    maker=.453125 if p["mode"] == "mixed" else .734375, taker=1.)
        env = markets[p["name"]]
        bump = p.get("bump", 0.)
        law = replace(env.customer_demand, late_move=p.get("late", 9.),
                      persistence=p.get("r", .94))
        env = replace(env, customer_demand=law, maker_fee=env.maker_fee+bump,
                      taker_fee=env.taker_fee+bump, new_cost=p.get("ticket", env.new_cost),
                      news_move=p.get("news", env.news_move))
        if "grid" in p:
            env = fw.service_grid(env, *p["grid"])
        return replace(env, new_cost=p["bill"]) if "bill" in p else env

    @lru_cache(None)
    def measured(env, mode, clip):
        return _kernel(env, mode, partial(policy, clip=clip), cold=False)

    def live(p, clip=1):
        return measured(market(p), p["mode"], clip)

    def rates(p):
        return _rates(market(p), p["mode"])

    @lru_cache(None)
    def curvature(env, mode):
        return _convexity(env, mode)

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

    scaled = [dict(p, grid=g) for p, g in zip(points[::4], ((.5, 2.), (.1, .3), (2., 3.)))]
    changes = [dict(p, **change) for p in points for change in (
        {}, {"ticket": 1.}, {"news": 5.}, {"news": 0.}, {"bump": .5}, {"bump": 3.}, {"r": .92},
        {"late": 18.}, {"late": 27.}, {"late": 36.}, {"late": 45.}, {"late": 90.}, {"late": 99.})]
    def adjacent(x):
        return (math.nextafter(x, -math.inf), x, math.nextafter(x, math.inf))

    # Compare actual bills at the two adjacent machine prices as well as the
    # nearest representation of each algebraic break. Scale tickets after fees.
    boundaries = []
    for point in points:
        env = market(point)
        terms = _terms(env, point["mode"])[0]
        bump = terms["m"]/(2*terms["fills"])
        ticket = Fraction(env.new_cost)+terms["m"]/terms["tickets"]
        for grid in ((.1, .3), (.03, .23)):
            unit = fw._band_number(grid[0])*fw._band_number(grid[1])
            boundaries.extend(dict(point, grid=grid, bump=v) for v in adjacent(float(bump)))
            boundaries.extend(dict(point, grid=grid, bill=v) for v in adjacent(float(unit*ticket)))
    cancellation = [dict(name="Curvature cancellation", mode=mode, ticket=c, news=j, n=n)
                    for mode in fw.MODE_NAMES for c in adjacent(.25) for j in (0., 2.) for n in (1, 2)]
    comparisons = [dict(name="Rare displacement", mode=m, r=r)
                   for m in ("maker", "mixed") for r in (.92, .94, .98)]
    return {
        "cash": dict(points=changes+scaled+boundaries, formula=lambda p: rates(p)["m"]*market(p).grid.cash_unit,
                     reference=lambda p: live(p).cumulants(1)[0]*market(p).decision),
        "variance": dict(points=points+scaled+boundaries+[dict(p,news=0.) for p in points],
                         formula=lambda p: rates(p)["V"]*market(p).grid.cash_unit**2,
                         reference=lambda p: live(p).cumulants(2)[1]*market(p).decision),
        "calendar": dict(points=points+scaled, formula=lambda p: rates(p)["occupancy"], reference=calendar),
        "clip": dict(points=points, formula=lambda p: rates(p)["m"],
                     reference=lambda p: live(p, 2).cumulants(1)[0]*market(p).decision),
        "relaxation": dict(points=comparisons, formula=lambda p: -market(p).decision/math.log(2*p["r"]-1),
                           reference=lambda p: live(p).relaxation()),
        "curvature": dict(points=[dict(p, n=n) for p in points+scaled for n in (1, 8, 16)]+cancellation,
                          formula=lambda p: _gamma(market(p), p["mode"], p["n"]),
                          reference=lambda p: curvature(market(p), p["mode"])(p["n"]*market(p).decision)["gamma"]),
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
