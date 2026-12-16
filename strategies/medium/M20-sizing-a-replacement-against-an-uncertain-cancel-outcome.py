"""M20. Price additional firm size while earlier fills remain unconfirmed."""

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


num = fw._band_number


def additional_markets():
    return {name: fw.replacement_preset(name, distance=d, reach=r, move=j)
            for name, d, r, j in (("Deep service", 6, 51/64, 1),
                                  ("Thin service", 4, 1/4, 6),
                                  ("Uncertain service", 5, 1/2, 4))}


def _gross(env, mode):
    return (env.customer_demand.distance - int(mode == "taker") - 2*num(env.maker_fee)
            - num(env.news_move)*num(env.informed_probability)/2)


def _enter(env, mode):
    """The first ticket must pay for itself before its release date is drawn."""
    return (_gross(env, mode)-int(mode == "taker")
            > num(env.new_cost)*(2-int(mode == "taker")+Fraction(23, 32)))


def _scores(env, mode, i, limit):
    """Subtract extra exit tickets and the prices paid for the third and fourth lots."""
    law = env.customer_demand
    p0, p1, p2 = (Fraction(x, 8) for x in law.fill_weights[i])
    g, c = _gross(env, mode), num(env.new_cost)
    gains = (g-5*p2-c*(p0+p2), 2*g-5*(p1+2*p2)-c)
    for n, gain in enumerate(gains[:limit], 1):
        if mode != "taker":
            yield (n, 0), law.reach*gain-c
        if mode != "maker":
            yield (n, 1), gain-n-c


@lru_cache(maxsize=128)
def _choice(env, mode, i, limit=2):
    best, value = (0, 0), 0
    for action, gain in _scores(env, mode, i, limit):
        if gain > value:
            best, value = action, gain
    return best


def _ticket(record, side, sent, price, n, j, expiry):
    """Check the immutable local transmission record before reading its age."""
    if not isinstance(record, fw.KnownOrder) or not isinstance(record.order, fw.Instruction):
        return False
    o = record.order
    return (all(map(fw._integer, (record.identifier, record.remaining, o.side, o.limit, o.lots, o.priority_rate)))
            and record.identifier > 0 and record.remaining == n and record.status == "pending"
            and record.cancel_due is None and fw._reported_number(record.submitted) and record.submitted == sent
            and o.reduce_only is False and fw._reported_number(o.good_through)
            and o == fw.Instruction(side, "ioc" if j else "post_only", price+side*j, n, False, expiry))


def _matches(actual, expected):
    return len(actual) == len(expected) and all(map(fw._same_receipt, actual, expected))


def _pending(state, env, price, e):
    view, old, s = state.report, state.old, int(state.side)
    oid, at = int(old.identifier), env.customer_demand.at
    if state.new is not None or view.inventory or view.trades or view.last_fill is not None:
        return False
    if state.stage == 1:
        if e:
            return False
        due = env.effect_at(old.submitted)
        events = (fw.PublicBookEvent(due, "add", s, price, 2),)
        notices = (fw.OrderNotice(due, oid, "live", s, None, 0, 2),)
        display, cancel = (), None
    else:
        events = () if e else (fw.PublicBookEvent(at(.58), "add", s, price, 1),)
        notices = ()
        display = () if e else ((oid, s, price, 2),)
        cancel = None if e else at(.92)
    expected = old._replace(status="pending" if e else "live", cancel_due=cancel)
    return (_matches(view.orders, (expected,)) and view.image.own_displayed == display
            and _matches(view.notices, notices) and _matches(view.book_events, events))


def _reconciled(state, env, price, e, n, j, q, mark):
    """Both entry identifiers must have terminal evidence before using net inventory."""
    view, s, old, new = state.report, int(state.side), state.old, state.new
    at, fee = env.customer_demand.at, num(env.maker_fee)
    oid = int(old.identifier)
    if n:
        if not _ticket(new, s, at(.85), price, n, j, at(1.04)) or new.identifier != oid+1:
            return False
    elif new is not None:
        return False
    notes = []
    if state.stage == 4:
        # A residual needs a full two-lot first reduction and enough original firm size.
        if not 1 <= q <= n:
            return False
        key = oid+1+int(n > 0)
        if not e:
            notes.append(fw.OrderNotice(at(2.35), key, "live", -s, None, 0, 2))
        fill = fw.OrderNotice(at(2.35 if e else 2.75), key, "taker_fill" if e else "maker_fill",
                              -s, mark-s*e, 2, 0, float(2*fee))
        return _matches(view.notices, notes+[fill]) and fw._same_receipt(view.last_fill, fill)
    # The new post is either hit in full or expires unfilled. An IOC always trades.
    if not all(isinstance(a, fw.OrderNotice) and fw._integer(a.fill_lots) for a in view.notices):
        return False
    x = sum(a.fill_lots for a in view.notices if a.identifier == oid)
    y = q-x
    if x not in (0, 1, 2) or y not in (0, n) or j and y != n:
        return False
    last = None
    if x:
        last = fw.OrderNotice(env.effect_at(old.submitted) if e else at(.81), oid,
                              "taker_fill" if e else "maker_fill", s, price+s*e, x, 2-x, float(x*fee))
        notes.append(last)
    if x < 2:
        notes.append(fw.OrderNotice(env.effect_at(old.submitted) if e else at(.92), oid,
                                    "ioc_done" if e else "canceled", s, None, 0, 0))
    if n:
        if not j:
            notes.append(fw.OrderNotice(at(.95), oid+1, "live", s, None, 0, n))
        if y:
            last = fw.OrderNotice(at(.95 if j else 1.04), oid+1, "taker_fill" if j else "maker_fill",
                                  s, price+s*j, y, 0, float(y*fee))
            notes.append(last)
        else:
            notes.append(fw.OrderNotice(at(1.04), oid+1, "expired", s, None, 0, 0))
    return _matches(view.notices, notes) and fw._same_receipt(view.last_fill, last)


def policy(state, env, mode, *, plan=None):
    """A fixed action menu is used only for counterfactuals at the replacement date."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("invalid mode")
    law = env.customer_demand
    if not isinstance(law, fw.ReplacementSession):
        return ()
    if state is law:
        return partial(policy, plan=plan)
    if (not isinstance(state, fw.ReplacementWindow) or not fw._integer(state.side)
            or state.side not in (-1, 1) or not fw._integer(state.stage) or not 0 <= state.stage <= 4
            or not fw._reported_number(state.lag) or not 0 <= state.lag <= law.at(.05)):
        return ()
    view, old, s, k = state.report, state.old, int(state.side), int(state.stage)
    e, at = int(mode == "taker"), law.at
    check = fw.delivered_account_image if k in (1, 2) else fw.new_cohort_image
    image = check(view, env, exact_dates=True)
    if (image is None or not all(isinstance(t, tuple) for t in (view.notices, view.book_events, view.trades))
            or not all(map(fw._reported_number, (view.inventory, image.perp_mark, image.account.margin_equity)))
            or image.external_fifo is not True or view.scheduled_sweeps):
        return ()
    acc = image.account
    slot = (0, 0, .60, 2, 3)[k]
    now = fw._add_units(at(.25), state.lag) if not k else at((0, .82, .85, 2.25, 3.25)[k])
    if (image.source != at(slot) or view.time != now or acc.message_reset != at(1+int(slot))
            or acc.message_slots != 4-int(k == 2 and not e) or acc.tier_eligible is not False
            or acc.reward_eligible is not False or acc.fee_until is not None
            or not fw.fixed_share_fee(acc.maker_fee, env.maker_fee)
            or not fw.fixed_share_fee(acc.taker_fee, env.taker_fee)
            or env.size_benchmark != 4 or env.effect_delay != at(.1) or env.observation_delay != at(.25)):
        return ()
    price = 100-s*law.distance
    mark, levels = int(image.perp_mark), image.best_two_levels()
    if k < 3:
        depth = 9 if k == 2 and not e else 6
        pair = (((price, depth), (price-s, 6)), ((price+s, 6), (price+2*s, 6)))
        if image.perp_mark != 100 or levels != (pair if s == 1 else pair[::-1]):
            return ()
    if not k:
        if (old is not None or state.new is not None or view.inventory or view.trades or view.notices
                or view.book_events or view.last_fill is not None or acc.margin_equity != 80
                or not (_enter(env, mode) if plan is None else plan[0])):
            return ()
        n, j, end = 2, e, at(1.5)
    else:
        if not isinstance(old, fw.KnownOrder) or not fw._reported_number(old.submitted):
            return ()
        i = next((i for i in range(3) if old.submitted == law.release(mode, i)), None)
        if i is None or not _ticket(old, s, law.release(mode, i), price, 2, e, at(1.5)):
            return ()
        if k in (1, 2) and not _pending(state, env, price, e):
            return ()
        if k == 1:
            return (fw.CancelIntent(old.identifier),)
        n, j = _choice(env, mode, i) if plan is None else plan[1][i]
        if (not fw._integer(n) or not 0 <= n <= 4-old.remaining or j not in (0, 1)
                or n and mode != "mixed" and j != e):
            return ()
        if k == 2:
            if not n:
                return ()
            end = at(1.04)
        else:
            q = s*view.inventory
            if (q not in (1, 2, 3, 4) or mark != image.perp_mark or abs(mark-100) not in (0, env.news_move)
                    or k == 4 and view.prior_marks != (mark,)
                    or not _reconciled(state, env, price, e, n, j, int(q), mark)):
                return ()
            price = mark-5*s*(k-3)
            if levels != tuple(((price-u, 6), (price-2*u, 6)) for u in (1, -1)):
                return ()
            s, n, j, end = -s, min(2, int(q)), e, at(k-.25)
    return (fw.QuoteIntent(s, price+s*(j+num(env.maker_fee)), n, good_through=end, reduce_only=k >= 3),)


def _kernel(env, mode, algorithm=policy):
    model = fw.ReplacementRound(env.decision)
    return fw.compile_policy(model, model.states(env), env, mode, algorithm)


@lru_cache(maxsize=256)
def _statistics(env, mode, *, reach=None, limit=2):
    """Integrate the old fill and fresh ticket independently of the physical matcher."""
    law = env.customer_demand
    if limit not in (0, 1, 2) or (reach is not None and
            (not fw._band_input(reach) or not 0 <= reach <= 1)):
        raise ValueError("invalid new ticket cap or physical reach")
    r = law.reach if reach is None else num(reach)
    D, J, eta = law.distance, num(env.news_move), num(env.informed_probability)
    e, f, c = int(mode == "taker"), num(env.maker_fee), num(env.new_cost)
    active = _enter(env, mode)
    atoms, calendar = {}, {}
    old = new = excess = second = tickets = crossed = Fraction(0)
    # Times in slots. The release and the callbacks after admission are anchored.
    close = Fraction(11, 4)-Fraction(2*e, 5)
    for i, a in enumerate((1, 2, 1)):
        n, j = _choice(env, mode, i, limit) if active and limit else (0, 0)
        first = Fraction(30+i, 40) if e else Fraction(81, 100)
        fresh = Fraction(104-9*j, 100)
        for x in range(3) if active else (0,):
            prob = Fraction(a*(6 if x == i else 1), 32) if active else Fraction(a, 4)
            hit = 1 if j else r
            for N, mass in ((n, hit), (0, 1-hit)):
                w = prob*mass
                if not w:
                    continue
                Q = x+N
                R = max(Q-2, 0)
                K = (2-e)+(n > 0)+(Q > 0)+(Q > 2) if active else 0
                old += w*x
                new += w*N
                excess += w*R
                second += w*Q*Q
                tickets += w*K
                crossed += w*(e*x+j*N+e*Q)
                for q, duration in ((0, first+3-close), (x, fresh-first), (Q, close-fresh), (R, 1)):
                    for sign in (-1, 1):
                        pos = sign*q
                        calendar[pos] = calendar.get(pos, 0)+w*duration/8
                before = (D-2*e-2*f)*x+(D-j-e-2*f)*N-5*R-c*K
                for z in (-1, 0, 1):
                    p = w*((1-z*eta)/4 if z else Fraction(1, 2))
                    if p:
                        y = before+J*z*Q
                        atoms[y] = atoms.get(y, 0)+p
    lots = old+new
    channels = dict(spread=lots/2-crossed, fees=-2*f*lots,
                    fair_value_basis=(D-Fraction(1, 2))*lots-5*excess,
                    inventory_mark=-J*eta*lots/2, messages=-c*tickets)
    mean = sum(p*y for y, p in atoms.items())
    if (sum(atoms.values()) != 1 or mean != sum(channels.values()) or old != int(active)
            or sum(calendar.values()) != 1 or min(calendar.values()) < 0):
        raise ArithmeticError("replacement inventory or cash does not reconcile")
    v, k3, m4 = (sum(p*(y-mean)**k for y, p in atoms.items()) for k in (2, 3, 4))
    return dict(cumulants=(mean, v, k3, m4-3*v*v), atoms=atoms, calendar=calendar,
                bound=max(map(abs, calendar)), old=old, new=new, lots=lots, second=second,
                excess=excess, tickets=tickets, gamma=-2*eta*lots/J if J else None, **channels)


def _conditional(state, env, mode, algorithm, horizon, theta):
    if not isinstance(env.customer_demand, fw.ReplacementSession):
        return 0.
    stats = _statistics(env, mode)
    visits = horizon/env.decision
    if theta is None:
        return visits*float(stats["cumulants"][0])
    return visits*math.log(math.fsum(float(p)*math.exp(theta*float(y))
                                    for y, p in stats["atoms"].items()))


def experiment(env, mode):
    if isinstance(env.customer_demand, fw.ReplacementSession):
        model = fw.ReplacementRound(env.decision)
        states = model.states(env)
        stats = _statistics(env, mode)
        calendar = {float(q): float(p) for q, p in stats["calendar"].items()}
        options = dict(calendar_inventory=calendar, inventory_extrema=float(stats["bound"]),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=524288,
                                            wrap_tolerance=1e-14, lattice_loss_cutoff=.5) for d in (1, 30)})
        start = "flat before the nomination, release and both fills"
        count = 65536
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                 basis="no eligible two-ticket service"),
                       convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))
        start = "flat with no eligible service"
        count = 64
    cap = 4*env.grid.lot
    capital = fw.position_capital("perpetual", -cap, cap, env.capital_mark, env.initial_margin)
    trial = dict(initial=0, starting_state=start, horizon_seconds=8*env.decision,
                 cash_unit="currency", tilt_unit="1/currency",
                 tilts=(-.01, -.0075, -.005, -.0025, .0025, .005, .0075, .01),
                 paths=count, seed=2007029)
    return dict(kind="finite", model=model, states=states, initial=0, capital=capital,
                profile_options=options, supplement=supplement, trial=trial, conditional=_conditional)


def _fee_stop(env, mode):
    """Zero expected profit on the mandatory old ticket before its release is known."""
    e = int(mode == "taker")
    loss = num(env.news_move)*num(env.informed_probability)/2
    return (env.customer_demand.distance-2*e-loss-num(env.new_cost)*(2-e+Fraction(23, 32)))/2


def _flow(env, mode):
    """Only the later sweep varies. Preserve the dealer's nominal decision forecast."""
    return tuple(_statistics(env, mode, reach=r)["cumulants"][0] for r in (0, 1))


def supplement(env, mode, algorithm, profile):
    resources = {"Time per event": "≤5 new choices, ≤3 old fill sizes, ≤1 instruction",
                 "Memory": "2 entry records, bounded notices and book", "Offline cost": "0 s solve"}
    law = env.customer_demand
    stats = _statistics(env, mode) if isinstance(law, fw.ReplacementSession) else None
    if not stats or not stats["lots"]:
        idle = "zero edge, undefined elasticity"
        return {**resources, "Capacity": "0 increment, undefined elasticity",
                "Volatility sensitivity": idle, "Toxicity sensitivity": idle, "Flow sensitivity": idle,
                "Fee sensitivity": idle, "Interval sensitivity": idle, "Latency class": "none"}
    m, v, *_ = stats["cumulants"]
    A, F = env.decision, stats["lots"]
    if (not math.isclose(float(m)/A, profile["edge"], rel_tol=1e-10)
            or not math.isclose(float(v)/A, profile["variance"], rel_tol=1e-10)):
        raise ArithmeticError("two-order accounting disagrees with physical settlement")
    small = _statistics(env, mode, limit=1)["cumulants"][0]
    add = m-small
    if not 0 < small <= m:
        raise ArithmeticError("larger clip cap reduced the feasible value")
    E = stats["inventory_mark"]/m
    J, eta = num(env.news_move), num(env.informed_probability)
    if E:
        stop = 1-1/E
        jump = stop*J
        volatility = (f"E={float(E):.8g}, zero multiplier {float(stop):.8g}, "
                      f"jump ticks [{math.floor(jump)}, {math.ceil(jump)}]")
    else:
        volatility = "E=0, no break" if J else "undefined E, zero jump"
    if J:
        root = eta+2*m/(J*F)
        elasticity = f"{float(E):.8g}" if eta else "undefined"
        toxicity = f"E={elasticity}, {'formal ' if root>1 else ''}zero η={float(root):.8g}"
    else:
        toxicity = "E=0, no break"
    a, b = _flow(env, mode)
    r = law.reach
    if a+r*(b-a) != m:
        raise ArithmeticError("incorrect physical reach interpolation")
    root = a/(a-b) if a != b else None
    where = f"zero r={root}" if root is not None and 0 <= root <= 1 else "no zero"
    return {**resources,
            "Capacity": (f"new cap 1→2, E₁={float(add/small):.8g}, E₂⁻={float(2*add/m):.8g}, "
                         f"adds {float(add)/A:.8g}/s, 2 legal maximum"),
            "Volatility sensitivity": volatility, "Toxicity sensitivity": toxicity,
            "Flow sensitivity": f"E={float(r*(b-a)/m):.8g}, r slope {float(b-a)/A:.8g}/s, {where}",
            "Fee sensitivity": (f"E={float(stats['fees']/m):.8g}, slope "
                                f"{float(-2*F)/A:.8g}/s/tick, idle f≥{_fee_stop(env, mode)} ticks"),
            "Interval sensitivity": f"E undefined at {A:g} s, either limit μ/80={float(m)/(80*A):.8g}/s",
            "Latency class": "min, positive through 300 s on aligned rational timers"}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = "Negative" if mode == "taker" else "Negative on Deep, positive elsewhere"
        kurtosis = {"maker": "Positive", "taker": "Negative on Uncertain, positive elsewhere",
                    "mixed": "Positive on Deep, negative elsewhere"}[mode]
        spread = {"maker": "+Θ(F)", "taker": "−Θ(F)", "mixed": "zero on Thin, +Θ(F) elsewhere"}[mode]
        flow = {"maker": "Positive Θ(r/m)", "taker": "Zero",
                "mixed": "Zero on Thin, positive Θ(r/m) elsewhere"}[mode]
        roi = ("Coefficient of xᵏ in G(x)ⁿ pays kU/(16C). Sum k<0, invert CDF, "
               "split mass at 5% for signed ES.")
        scale = (f"Mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew Θ(n⁻½) and excess Θ(n⁻¹) "
                 "with signs as T₃,T₄. Outer gaps ±Θ(SD), median gap o(SD), ES gap −Θ(SD), "
                 "−log loss +Θ(Tι). Idle zero, standardized moments undefined.")
        result[mode] = {
            "Edge rate": ("mU/A, m=E[Y].", "Signed Θ((M−B)U/A), idle zero.", "exact"),
            "Sources of edge": ("E[(D−½)Q−5(Q−2)₊+Q/2−eX−jN−eQ−2fQ+JzQ−cK] U/A.",
                                f"Basis +Θ(F), spread {spread}, fees −Θ(fF), mark −Θ(B), "
                                "tickets −Θ(c E[K]) per visit in U. Others and idle zero.", "exact"),
            "Variance rate": ("VU²/A, V=E[(Y−m)²].", "Positive Θ(FU²/A) locally, idle zero.", "exact"),
            "Sharpe rate": ("m/√(AV).", "Signed Θ(m/√(AF)) locally, idle undefined.", "exact"),
            "Signed skew time": ("A sign(k₃) k₃²/V³.", skew+", Θ(A) locally, idle undefined.", "exact"),
            "Kurtosis time": ("A k₄/V².", kurtosis+", Θ(A) locally, idle undefined.", "exact"),
            "Terminal loss exponent": ("−min log E exp(uY)/A over u≤0.",
                                       "Positive Θ(m²/(AV)) near regular zero from above, idle infinite.", "numeric"),
            "Drawdown exponent": ("R>0 solving E exp(−RUY)=1.",
                                  "Positive Θ(m/(VU)) near the same boundary, idle infinite.", "numeric"),
            "Tail class": ("≤4 filled lots, ≤5 charged messages, one bounded shock.",
                           "Extremes ±Θ(nU) over n visits, idle constant.", "exact"),
            "Decision-horizon convexity": ("β=0, Γ=−2ηFz₀/(Jτ).",
                                            "Negative Θ(ηFz₀/(Jτ)), idle zero.", "exact"),
            "Relaxation-horizon convexity": ("Needs a positive relaxation horizon.",
                                              "Undefined with zero renewal memory, including idle.", "exact"),
            "Inventory": ("Time weights wᵢ in §8. RMS z₀√Σi²wᵢ, bound 4z₀, relaxation 0.",
                          "RMS +Θ(z₀√F), bound +Θ(z₀), idle zero.", "exact"),
            "Capital": ("4m_init P₀z₀ on operating credit.", "Positive Θ(m_init P₀z₀) including idle.", "exact"),
            "One-day ROI": (roi, scale, "numeric"),
            "Thirty-day ROI": (roi, scale, "numeric"),
            "Capacity": ("Old fixed at two. New cap u, E₁=(m₂−m₁)/m₁, E₂⁻=2(m₂−m₁)/m₂.",
                         "Gain +Θ((m₂−m₁)U/A) locally. Boundary optimum 2, idle E undefined.", "exact"),
            "Volatility sensitivity": ("Multiply J by λ at fixed forecasts. E=−B/m, λ*=M/B.",
                                       "Negative Θ(B/m), interpolated break +Θ(M/B). Idle E undefined.", "exact"),
            "Toxicity sensitivity": ("Vary η at fixed forecasts. E=−B/m, zero ηM/B if feasible.",
                                     "Negative Θ(B/m), threshold +Θ(M/(JF)). Idle E undefined.", "exact"),
            "Flow sensitivity": ("Sweep probability r at fixed forecast. E=r(b−a)/m, zero a/(a−b) if feasible.",
                                 flow+" locally. No break. Idle E undefined.", "exact"),
            "Fee sensitivity": ("Reprice both fees. E=−2fF/m, old mandate stops at f* in §8.",
                                "Negative Θ(fF/m), shutdown +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=x/y reduced. Retain min(x,1+⌊y/80⌋)/x.",
                                     "Drop −Θ(mU/A) either side of A, idle zero.", "exact"),
            "Latency class": ("Largest profitable rational timer through 300 s.",
                              "Minutes, +Θ(mU/Δ) for Δ≥A. Idle none.", "exact"),
            "Time per event": ("Verify delivered state, compare ≤5 choices over 3 old fill totals.",
                               "Θ(1) on bounded reports.", "exact"),
            "Memory": ("Two entry records and bounded history.", "Θ(1) retained fields.", "exact"),
            "Offline cost": ("Finite enumeration at dispatch.", "Zero offline solve, Θ(1) setup.", "exact")}
    return result


def claims():
    markets = additional_markets()
    points = [dict(name=n, mode=m) for n in markets for m in fw.MODE_NAMES]

    def terms(p):
        base = markets[p["name"]]
        mode = p["mode"]
        env = fw.replacement_preset(base.name, distance=base.customer_demand.distance,
                      reach=p.get("r", base.customer_demand.reach), move=p.get("J", base.news_move),
                      adverse=p.get("eta", base.informed_probability), fee=p.get("f", base.maker_fee))
        fixed = base if "r" in p or "J" in p or "eta" in p else env
        actions = tuple(_choice(fixed, mode, i, p.get("limit", 2)) for i in range(3))
        if "action" in p:
            actions = (tuple(p["action"]),)*3
        return env, mode, (_enter(fixed, mode), actions)

    @lru_cache(maxsize=192)
    def physical(env, mode, plan):
        return _kernel(env, mode, partial(policy, plan=plan))

    def mean(p):
        k = physical(*terms(p))
        return k.cumulants()[p.get("order", 0)]*k.block_seconds

    def channel(p):
        k = physical(*terms(p))
        return k.mean_channels()[p["channel"]]*k.block_seconds

    def analytical(p):
        env, mode, _ = terms(p)
        return _statistics(env, mode, limit=p.get("limit", 2))

    def calendar(p):
        env, mode, _ = terms(p)
        model = fw.ReplacementRound(env.decision)
        total = 0.
        for outcome, prob in env.customer_demand.outcomes(env):
            _, _, seconds, residual = model.settle(env, mode, policy, *outcome)
            if residual:
                raise ArithmeticError("unsettled inventory")
            total += float(prob)*sum(t*q*q for q, t in seconds.items())/env.decision
        return total

    def frozen(p):
        stats = _statistics(markets[p["name"]], p["mode"])
        env, mode, _ = terms(p)
        if "r" in p:
            a, b = _flow(markets[p["name"]], mode)
            return a+(b-a)*num(p["r"])
        return (stats["cumulants"][0]-stats["inventory_mark"]
                -num(env.news_move)*num(env.informed_probability)*stats["lots"]/2)

    def increment(p):
        env, mode, _ = terms(p)
        return dict(_scores(env, mode, p["i"], 2))[tuple(p["action"])]

    def matched_increment(p):
        env, mode, plan = terms(p)
        model = fw.ReplacementRound(env.decision)
        empty = (True, ((0, 0),)*3)
        def conditional(menu):
            algo = partial(policy, plan=menu)
            return sum(prob*sum(model.settle(env, mode, algo, *outcome)[0])
                       for outcome, prob in env.customer_demand.outcomes(env) if outcome[1] == p["i"])
        return (conditional(plan)-conditional(empty))*4/env.customer_demand.release_weights[p["i"]]

    def shortfall(p):
        return sum(max(0, 14-y)*w for y, w in analytical(p)["atoms"].items())

    def observed(p):
        env, mode, plan = terms(p)
        model = fw.ReplacementRound(env.decision)
        algo = partial(policy, plan=plan)
        return sum(prob*max(0, 14-sum(model.settle(env, mode, algo, *outcome)[0]))
                   for outcome, prob in env.customer_demand.outcomes(env))

    def blind(p):
        # Thin mixed shortfalls for a fixed new action, regardless of old submission date.
        r = num(p["reach"])
        return min(Fraction(178265, 16384), (183180-18723*r)/16384)

    def best_blind(p):
        trial = dict(name="Thin service", mode="mixed", r=p["reach"])
        return min(observed(dict(trial, action=a)) for a in ((0, 0), (1, 0), (1, 1), (2, 0), (2, 1)))

    def informed(p):
        # Fix a clip before the release draw, then grant every date and both roles.
        base = markets["Thin service"]
        env = fw.replace(base, customer_demand=fw.replace(base.customer_demand, reach=p["reach"]))
        model = fw.ReplacementRound(env.decision)
        n = p["clip"]
        best = [math.inf]*3
        for a in ((0, 0), (n, 0), (n, 1)):
            algo = partial(policy, plan=(True, (a,)*3))
            risks = [0]*3
            for outcome, prob in env.customer_demand.outcomes(env):
                cash = sum(model.settle(env, "mixed", algo, *outcome)[0])
                risks[outcome[1]] += prob*max(0, 14-cash)
            best = list(map(min, best, risks))
        return sum(best)

    fees = [dict(p, f=float(_fee_stop(markets[p["name"]], p["mode"]))+step)
            for p in points for step in (-1/256, 0, 1/256)]
    return {
        "margins": dict(points=[dict(p, i=i, action=a) for p in points for i in range(3)
                        for a, _ in _scores(markets[p["name"]], p["mode"], i, 2)],
                        formula=increment, reference=matched_increment),
        "ledger": dict(points=[dict(p, channel=k) for p in points for k in
                              ("spread", "fees", "fair_value_basis", "inventory_mark", "messages")],
                       formula=lambda p: analytical(p)[p["channel"]], reference=channel),
        "moments": dict(points=[dict(p, order=j) for p in points for j in range(4)],
                        formula=lambda p: analytical(p)["cumulants"][p["order"]], reference=mean),
        "calendar": dict(points=points,
                         formula=lambda p: sum(q*q*w for q, w in analytical(p)["calendar"].items()),
                         reference=calendar),
        "convexity": dict(points=points, formula=lambda p: analytical(p)["gamma"],
                          reference=lambda p: fw.joint_convexity(physical(*terms(p)), terms(p)[0].decision)["gamma"]),
        "capacity": dict(points=[dict(p, limit=1) for p in points],
                         formula=lambda p: analytical(p)["cumulants"][0], reference=mean),
        "shocks": dict(points=[dict(p, **kw) for p in points for kw in
                       ({"J": 8}, {"eta": 1}, {"r": 0}, {"r": .5}, {"r": 1})],
                       formula=frozen, reference=mean),
        "fees": dict(points=fees, formula=lambda p: analytical(p)["cumulants"][0], reference=mean),
        "risk": dict(points=points, formula=shortfall, reference=observed),
        "fixed": dict(points=[dict(reach=r, clip=n) for r in (1/8, 1/4, 1/2) for n in (1, 2)],
                      formula=lambda p: Fraction(169241 if p["clip"] == 1 else 174854, 16384),
                      reference=informed),
        "preference": dict(points=[dict(reach=r) for r in (1/8, 1/4, 3/8, 1/2)],
                           formula=blind, reference=best_blind)}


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
                    for lag in (0., env.customer_demand.at(.05)):
                        model.settle(env, mode, record, *outcome, lag=lag)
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
