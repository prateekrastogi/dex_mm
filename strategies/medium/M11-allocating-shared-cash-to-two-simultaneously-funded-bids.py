"""M11. Allocate one cash tranche to two genuinely competing spot bids."""

import argparse
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _confirmed(view, env, origin, extra):
    """One opening ticket per name. Reconcile a partial post through expiry."""
    notes = view.notices
    if not extra:
        return not notes
    if len(notes) not in (1, 2, 3):
        return False
    fill = fw.delivered_fill(notes[int(len(notes)>1)], view.time, env)
    if (fill is None or fill.side != 1 or fill.fill_lots != extra or fill.remaining+extra > 2
            or not fw._same_receipt(view.last_fill, fill)):
        return False
    law = env.customer_demand
    first, last = (fw._add_units(origin, law.at(t)) for t in (.5,.75))
    if fill.status == "taker_fill":
        return len(notes) == 1 and not fill.remaining and first <= fill.source <= last
    if len(notes) != 2+bool(fill.remaining) or fill.source != last:
        return False
    live = fw.OrderNotice(notes[0].source, fill.identifier, "live", 1, None, 0, extra+fill.remaining)
    expiry = fw.OrderNotice(last, fill.identifier, "expired", 1, None, 0, 0)
    return (first <= live.source <= last and fw._same_receipt(notes[0], live)
            and (not fill.remaining or fw._same_receipt(notes[-1], expiry)))


def _books(state, env):
    """Use one dated statement, two synchronized unencumbered inventories and firm fees."""
    law = env.customer_demand
    if (not isinstance(state, fw.PortfolioObservation) or state.pending_transfers or state.transfers
            or not env.shared_venue1_spot_quote or not env.max_orders or env.batch_interval
            or env.passive_priority is not None or env.grid != fw.Grid(1.)
            or env.capital_mark != 100 or env.size_benchmark != 2 or env.snapshot_interval != law.slot
            or not fw._reported_number(state.time) or not 0 <= env.maker_fee <= env.taker_fee
            or not 0 <= env.new_cost or not fw._integer(env.informed_move)
            or not 0 < env.informed_move < 90):
        return None
    w = state.spot_quote
    if (not isinstance(w, fw.SpotQuoteImage) or w.holds != ()
            or not all(fw._reported_number(x) and x >= 0 for x in
                       (w.source, w.balance, w.reserved, w.bid_reserved, w.bid_cap, w.free_for_bids))
            or w.reserved or w.bid_reserved or w.free_for_bids != min(w.balance, w.bid_cap)
            or not fw.current_mesh_image(w.source, state.time, env)
            or not law.in_window(w.source, state.time, env)):
        return None
    cap = 2*fw._posted_cash(env.capital_mark*env.size_benchmark)*fw._posted_cash(env.spot_bid_escrow_fraction)
    if not w.bid_cap <= cap < math.nextafter(w.bid_cap, math.inf):
        return None
    phase = fw._mesh_index(w.source, fw._decimal(law.slot)) % 2
    origin = fw._add_units(w.source, -law.at(phase))
    lag = fw._add_units(state.time, -fw._delivery_time(w.source, env))
    if (not law.supports_visit(w.source, phase)
            or not phase and not law.supports_lag(env, lag, (0,1), origin)):
        return None
    legs = []
    for k in law.books:
        view = state.decision_book(k)
        image = fw.new_cohort_image(view, env)
        if (image is None or image.source != w.source or image.external_fifo is not True
                or image.best_two_levels() is None or not fw._reported_number(view.inventory)
                or view.inventory not in (2,3,4) or not isinstance(view.notices, tuple)
                or any(not isinstance(n, fw.OrderNotice) or not fw._reported_number(n.source)
                       or not 0 <= n.source <= w.source for n in view.notices)):
            return None
        account, book = image.account, image.touch
        if (account.spot_cash is not None or account.margin_equity is not None
                or account.reward_eligible or account.tier_eligible
                or account.fee_until is not None or not account.message_slots
                or account.message_reset != fw._add_units(w.source, law.slot)
                or not fw.fixed_share_fee(account.maker_fee, env.maker_fee)
                or not fw.fixed_share_fee(account.taker_fee, env.taker_fee)
                or min(book.bid_lots, book.ask_lots) < 2):
            return None
        if phase:
            if (book.ask-book.bid != 2 or abs(book.bid+1-100) != env.informed_move
                    or not _confirmed(view, env, origin, int(view.inventory)-2)):
                return None
        elif (view.inventory != 2 or view.notices or book.bid != 90
              or book.ask not in ((94,) if k == "A1" else (95,100))):
            return None
        legs.append((k, book, int(view.inventory)-2))
    return phase, legs, fw._add_units(w.source, law.at(.75))


def _menu(env, mode, limit, book, key, expiry, second, clip):
    """Forecast on actual passivity, protected principal and submitted lots."""
    menu = [(0,0,0,0,None)]
    maker, taker = env.trading_fee("maker"), env.trading_fee("taker")
    order = fw.mode_order(mode, 1, limit, 1, book, env.grid, maker, taker)
    if order is None:
        return menu
    post = order.kind == "post_only"
    floor = 93 if key == "A1" else (94 if book.ask == 95 else 96)
    if post and order.limit < floor:
        return menu
    fee = maker if post else taker
    hold = fw.spot_payment(env.grid, 1, order.limit, fee.at(order.limit), 1)
    price = order.limit if post else book.ask
    paid = fw.spot_payment(env.grid, 1, price, fee.at(price), 1)
    # A posted sale goes at the new midpoint. Otherwise the bid pays one tick less.
    exit_cost = fw._posted_cash(env.maker_fee) if mode == "maker" else 1+fw._posted_cash(env.taker_fee)
    ticket = fw._posted_cash(env.new_cost)
    expected_move = env.informed_move*(1-2*fw._band_number(env.informed_probability))
    before_move = fw._posted_cash(env.capital_mark)-exit_cost-paid
    margin = before_move+expected_move
    for n in range(1, min(clip,2)+1):
        reached = 1+(n-1)*second if post else n
        gain = reached*margin-2*ticket
        if gain > 0:
            intent = fw.QuoteIntent(1, limit, n, good_through=expiry)
            # Minimum cash on either fill size, before the endowment revaluation.
            down = before_move-env.informed_move
            minimum = (min(down, n*down) if post else n*down)-2*ticket
            menu.append((gain, n*hold, n, minimum, fw.RoutedIntent(key,intent)))
    return menu


def policy(state, env, mode, *, clip=2):
    """Choose the best funded size pair at entry. Offer only confirmed additions at exit."""
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip < 1:
        raise ValueError("invalid mode or clip")
    law = env.customer_demand
    if not isinstance(law, fw.ResaleSession):
        return ()
    if state is law:
        return partial(policy, clip=clip)
    data = _books(state, env)
    if data is None:
        return ()
    phase, legs, expiry = data
    wallet = state.spot_quote
    cash = fw._posted_cash(wallet.balance)
    ticket = fw._posted_cash(env.new_cost)
    haircut = 1+fw._band_number(env.taker_fee)
    if phase:
        result = []
        for k, book, n in legs:
            if n:
                floor = book.bid+1-haircut
                if floor <= 0 or cash < ticket:
                    continue
                result.append(fw.RoutedIntent(k, fw.QuoteIntent(-1, floor, n, good_through=expiry)))
                cash -= ticket
        return tuple(result)

    fair = fw._band_number(env.capital_mark)+env.informed_move*(1-2*fw._band_number(env.informed_probability))
    limit = fair-haircut-Fraction(9,4)
    menus = [_menu(env, mode, limit, book, k, expiry, second, clip)
             for (k,book,_),second in zip(legs,(law.second_a,law.second_b))]
    cap = fw._posted_cash(wallet.free_for_bids)
    best, result = (0,0,0), ()
    for va, ca, na, lo_a, a in menus[0]:
        for vb, cb, nb, lo_b, b in menus[1]:
            payment = ca+cb
            # Protect both tickets per used book out of settled cash, independently of the bid cap.
            if lo_a+lo_b < 0 or payment > cap or payment+2*ticket*(bool(na)+bool(nb)) > cash:
                continue
            rank = (va+vb, -payment, na)
            if rank > best:
                best, result = rank, tuple(order for order in (a,b) if order)
    return result


def additional_markets():
    return {name: fw.resale_preset(name, second_a=a, second_b=.75, cheap_b=d, message=c)
            for name, a, d, c in (("Split allocation", .5, .5, .0625),
                                  ("Frequent A sales", .875, .5, .0625),
                                  ("Costly resale", .5, .125, 1.))}


def _terms(env, mode, clip=2):
    """Closed-form cells of §8, in tick-lots. Applicable near the three active presets."""
    law = env.customer_demand
    a, b, d = law.second_a, law.second_b, law.cheap_b
    c = fw._posted_cash(env.new_cost)
    for cheap, weight in ((True,d), (False,1-d)):
        if mode == "maker":
            to_a = 13*a >= (11 if cheap else 7)*b
            h = Fraction(23 if cheap else 15,4)
            counts = ((1,1,1),) if clip == 1 else (
                ((1,1,1-a),(2,1,a)) if to_a else ((1,1,1-b),(1,2,b)))
            for n, m, p in counts:
                yield weight*p, n, m, n*Fraction(27,4)+m*h-4*c, cheap
        else:
            n, m = min(clip,2), int(cheap or mode == "mixed")
            h = Fraction(7,2) if cheap else Fraction(21,8)
            yield weight, n, m, n*Fraction(9,2)+m*h-2*c*(1+m), cheap


def _rates(env, mode, clip=2):
    """Integrate conditional cash moments without compiling the state matrix."""
    q, J = fw._band_number(env.informed_probability), env.informed_move
    raw = [0]*4
    first = lots = basis = fee = tickets = mixed_post = 0
    for p, n, m, g, cheap in _terms(env, mode, clip):
        first += p*n
        lots += p*(n+m)
        basis += p*(8*n + m*Fraction(15 if cheap else 10,2))
        cost = 2*fw._posted_cash(env.new_cost)*(1+bool(m))
        tickets += p*cost
        post = int(mode == "mixed" and not cheap)
        mixed_post += p*post
        fee += p*(Fraction(n+m,4) if mode == "maker" else Fraction(n+m,2)-Fraction(post,8))
        # Integrate raw powers over independent signs before centering.
        for x, px in ((-J,q),(J,1-q)):
            for y, py in ((-J,q),(J,1-q)):
                z = g+n*x+m*y
                for i in range(4):
                    raw[i] += p*px*py*z**(i+1)
    u, v, w, r = raw
    var = v-u*u
    third = w-3*u*v+2*u**3
    fourth = r-4*u*w+6*u*u*v-3*u**4-3*var**2
    marks = lots*J*(1-2*q)
    occupied = lots/2-mixed_post/8
    return dict(cumulants=(u,var,third,fourth), first=first, lots=lots, occupied=occupied,
                spread=u+fee+tickets-marks-basis, fees=-fee, fair_value_basis=basis,
                inventory_mark=marks, messages=-tickets, beta=2+first/2,
                gamma=first*(2*q-1)/(2*J*(q*q+(1-q)**2)))


def _conditional(state, env, mode, algorithm, horizon, theta):
    N = round(horizon/env.decision)
    if N < 1 or N*env.decision != horizon:
        raise ValueError("expected whole visits")
    q, J = float(env.informed_probability), env.informed_move
    if theta is None:
        return N*float(_rates(env,mode)["cumulants"][0])+J*(4*(1-2*q)-2*sum(state))

    def factor(k):
        return q*math.exp(-theta*J*k)+(1-q)*math.exp(theta*J*k)

    def log_sum(extra):
        return math.log(math.fsum(float(p)*math.exp(theta*float(g))*factor(n+extra)*factor(m+extra)
                                  for p,n,m,g,_ in _terms(env, mode)))

    return (N-1)*log_sum(0)+log_sum(2)-2*theta*J*sum(state)


def _calendar(env, mode, model, record=None):
    """Use actual elapsed time before and after each execution, including mixed legs."""
    masses = {}
    for event, p in env.customer_demand.outcomes(env):
        _, pair = model.settle(env, mode, record or policy, *event)
        for (a,b), seconds in pair.joint_seconds.items():
            key = (a,b,a+b)
            masses[key] = masses.get(key,0.)+float(p)*seconds/env.decision
    return masses


def experiment(env, mode, record=None):
    active = isinstance(env.customer_demand, fw.ResaleSession)
    if active:
        model = fw.ResaleRound(env.decision)
        calendar = _calendar(env, mode, model, record)
        options = dict(calendar_inventory=calendar, inventory_extrema=tuple(map(max,zip(*calendar))),
                       roi_options={d: dict(max_enumeration_ops=10, max_lattice_bins=131072,
                                            wrap_tolerance=1e-12) for d in (1,30)})
        trial = dict(initial=0, starting_state="both spot endowments at par, no outstanding orders",
                     horizon_seconds=8*env.decision, cash_unit="currency", tilt_unit="1/currency",
                     tilts=(-.04,-.03,-.02,-.01,.01,.02,.03,.04), paths=65536, seed=111061)
    else:
        model = fw.InactiveSpotPair()
        trial = model.trial(env)
        options = {}
    return dict(kind="finite", model=model, states=model.states(env), initial=0 if active else "stationary",
                capital=4*env.capital_mark*env.size_benchmark, profile_options=options,
                supplement=supplement, trial=trial, conditional=_conditional if active else model.conditional)


def supplement(env, mode, algorithm, profile):
    costs = {"Time per event": "≤9 size pairs, ≤2 orders", "Memory": "2 books, 1 wallet, ≤2 commitments",
             "Offline cost": "0 s solve"}
    law = env.customer_demand
    if not isinstance(law, fw.ResaleSession):
        idle = "zero trading edge, E undefined, no positive region"
        return {**costs, "Capacity": "Δμ=0, E undefined", "Volatility sensitivity": idle,
                "Toxicity sensitivity": idle, "Flow sensitivity": idle, "Fee sensitivity": idle,
                "Interval sensitivity": idle, "Latency class": "none"}
    stats = _rates(env, mode)
    u, v, _, _ = stats["cumulants"]
    A, F = env.decision, stats["lots"]
    if not (u > 0 and math.isclose(u, profile["edge"]*A, rel_tol=1e-11)
            and math.isclose(v, profile["variance"]*A, rel_tol=1e-11)):
        raise ArithmeticError("resale moments disagree with the funded matcher")
    delta = u-_rates(env, mode, 1)["cumulants"][0]
    endpoint = "1" if mode == "taker" else "1.5625"
    if mode == "mixed" and env.new_cost == 1:
        endpoint = "1.3125"
    return {**costs,
            "Capacity": f"1→2 Δμ={float(delta/A):.8g}/s, 2→3 Δμ=0, forward E=0, plateau at 2",
            "Volatility sensitivity": "right E=0, no break on RMS 1–2 ticks at fixed mean",
            "Toxicity sensitivity": f"E={float(-2*fw._band_number(env.informed_probability)*F/u):.8g}, no break for q∈[0,1]",
            "Flow sensitivity": "E=1 in visits/s, zero at shutdown",
            "Fee sensitivity": (f"E={float(-2*F*fw._band_number(env.taker_fee)/u):.8g}, "
                                f"slope {float(-2*F/A):.8g}/s, positive through +{endpoint} ticks, then idle"),
            "Interval sensitivity": f"E undefined at {A:g} s, both limits μ/8={float(u/(8*A)):.8g}/s",
            "Latency class": "min, through 300 s on aligned rational timers"}


def _idle_rates(env):
    """Joint marked-stock transform in the accompanying metric derivation."""
    q, s2 = env.size_benchmark, env.sigma**2
    common = env.name == "Common"
    m = 3 if common else 1
    rate = env.touch_rate if common else env.hit_intercept*math.exp(env.kappa*env.half_spread)
    a = .5*rate*env.informed_move**2
    n = env.news_rate*env.news_move**2
    v = (17/16 if common else 1)*s2
    second = q*q*(2*v*(1+env.correlation)+2*n+(m+1)*a)
    fourth = q**4*(2*n*env.news_move**2+(m+1)*a*env.informed_move**2)
    if common:
        r = env.signal_rate
        second += (q*env.drift_amplitude)**2/r
        fourth += (12*((q*q*s2*(1+env.correlation)/2)**2+(q*q*a)**2)/r
                   -3*(q*env.drift_amplitude)**4/r**3)
    return second, fourth


def claims():
    extra = additional_markets()
    points = [dict(name=name, mode=mode) for name in extra for mode in fw.MODE_NAMES]

    @lru_cache(None)
    def kernel(name, mode):
        env = extra.get(name) or fw.market_preset(name)
        model = fw.ResaleRound(env.decision) if name in extra else fw.InactiveSpotPair()
        return fw.compile_policy(model, model.states(env), env, mode, policy)

    def live(p):
        return kernel(p["name"], p["mode"])

    def operating(p):
        return live(p).long_run_class()[1]

    def rates(p):
        return _rates(extra[p["name"]], p["mode"])

    def calendar(p):
        env = extra[p["name"]]
        mass = _calendar(env,p["mode"],fw.ResaleRound(env.decision))
        return math.fsum((total-4)*w for (_,_,total),w in mass.items())

    def changed(p):
        base = extra[p["name"]]
        law = base.customer_demand
        b = p.get("bump",0)
        return fw.resale_preset(base.name, second_a=law.second_a, second_b=law.second_b,
                                cheap_b=law.cheap_b, adverse=p.get("q",.625), move=p.get("J",1),
                                maker=.125+b, taker=.25+b, message=base.new_cost)

    def predicted(p):
        u = _rates(extra[p["name"]],p["mode"],p.get("clip",2))["cumulants"][0]
        e = changed(p)
        return u+rates(p)["lots"]*(.25+e.informed_move*(1-2*e.informed_probability)-2*p.get("bump",0))

    def measured(p):
        e = changed(p)
        r = fw.ResaleRound(e.decision)
        actions = partial(policy, clip=p.get("clip",2))
        # Fresh marked visit less the independently known endowment mean.
        y = sum(row.weight*sum(row.cash) for row in r.branches((0,0),e,p["mode"],actions))
        return y-4*e.informed_move*(1-2*e.informed_probability)

    changes = [dict(p, **test) for p in points for test in (
        {"clip":1}, {"clip":3}, {"bump":1/64}, {"bump":1/32},
        {"q":39/64}, {"q":41/64}, {"q":9/16,"J":2})]
    idle = [dict(name=n, mode="maker", i=i) for n in fw.PRESET_ROWS for i in (0,1)]
    return {
        "cash": dict(points=[dict(p,k=k) for p in points for k in
                             ("spread","fees","fair_value_basis","inventory_mark","messages")],
                     formula=lambda p: rates(p)[p["k"]],
                     reference=lambda p: operating(p).mean_channels()[p["k"]]*live(p).block_seconds),
        "cumulants": dict(points=[dict(p,i=i) for p in points for i in range(4)],
                          formula=lambda p: rates(p)["cumulants"][p["i"]],
                          reference=lambda p: operating(p).cumulants()[p["i"]]*live(p).block_seconds),
        "calendar": dict(points=points, formula=lambda p: rates(p)["occupied"], reference=calendar),
        "convexity": dict(points=[dict(p,k=k) for p in points for k in ("beta","gamma")],
                          formula=lambda p: rates(p)[p["k"]],
                          reference=lambda p: fw.joint_convexity(operating(p),live(p).block_seconds,
                                                                 "stationary")[p["k"]]),
        "changes": dict(points=changes, formula=predicted, reference=measured),
        "preference": dict(points=points, formula=lambda p: math.exp(_conditional(
            (0,0),extra[p["name"]],p["mode"],policy,live(p).block_seconds,-1/16)),
            reference=lambda p: live(p).finite(live(p).block_seconds,-1/16,initial=0)),
        "endowment": dict(points=idle, formula=lambda p: _idle_rates(fw.market_preset(p["name"]))[p["i"]],
                          reference=lambda p: live(p).cumulants()[1+2*p["i"]])}


def verification_cases():
    extra = additional_markets()
    evaluations = {m:{} for m in fw.MODE_NAMES}
    timing = {m:[] for m in fw.MODE_NAMES}

    def record(view, env, mode):
        timing[mode].append((view,env))
        return policy(view,env,mode)

    for name, env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            case = evaluations[mode][name] = experiment(env,mode,record)
            model = case["model"]
            timing[mode].append((model.observe(case["states"][0],env),env))
            if name in extra:
                for outcome,_ in env.customer_demand.outcomes(env):
                    model.settle(env,mode,record,*outcome,lag=env.effect_delay)
    return dict(definitions=definitions(), additional_markets=extra, unavailable={},
                evaluations=evaluations, timing=timing, claims=claims())


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        skew = "negative except positive on Costly resale" if mode == "maker" else "positive"
        fee = {"maker":"F/4", "taker":"F/2", "mixed":"F/2−(1−d)/8"}[mode]
        roi = ("H(t/C)ⁿ⁻¹ H₂(t/C) from par. Idle joint transform at (t/C,0). "
               "Invert for Q and fractional lower ES. Strict loss.")
        scale = ("Active mean +Θ(nu/C), SD +Θ(√(nV)/C), skew "+skew+" Θ(n⁻½), excess −Θ(1/n), "
                 "loss zero. Idle mean, median, skew zero, loss ½, SD +Θ(√(Tc₂)/C), excess +Θ(T₄/T). "
                 "Outer Q differ from mean by ±Θ(SD), ES by −Θ(SD), active median by o(SD).")
        result[mode] = {
            "Edge rate": ("u/A from realized operating cash G. Idle zero.",
                          "Positive Θ(F/A) in preset tick-lots near active cells.", "exact"),
            "Sources of edge": ("Basis D, marks FJ(1−2q), subtract fees "+fee+", messages −cN, "
                                "spread by subtraction. Divide by A. Idle zero.",
                                "Basis +Θ(F), marks, fees and spread −Θ(F), messages −Θ(cN) per visit locally.", "exact"),
            "Variance rate": ("V/A. Idle k₂(T)/T in the limit.",
                              "Positive Θ((FJ)²/A) locally, idle +Θ(Q²(V_A+V_B)).", "exact"),
            "Sharpe rate": ("u/√(AV). Idle zero.", "Positive Θ(1/√A) locally.", "exact"),
            "Signed skew time": ("sgn(k₃) A k₃²/V³. Idle zero by reflection.",
                                 skew.capitalize()+" Θ(A) near the presets.", "exact"),
            "Kurtosis time": ("A k₄/V². Idle c₄/c₂² from the two marked stocks.",
                              "Negative Θ(A) locally, idle +Θ(c₄/c₂²) at preset ratios.", "exact"),
            "Terminal loss exponent": ("Active infimum of log H is −∞. Idle minimum zero.",
                                       "Infinite on positive operating support, zero for idle.", "exact"),
            "Drawdown exponent": ("G strictly positive, terminal stock correction bounded. Idle zero drift.",
                                  "Infinite for active, bounded cash buffer Θ(1) in time. Idle zero.", "exact"),
            "Tail class": ("Active finite support. Idle bounded jumps with unrestricted counts and diffusion.",
                           "Active upper endpoint +Θ(n), no left tail below zero from par. Idle both sides exponential.", "exact"),
            "Decision-horizon convexity": ("β=2+E[n_A]/2, Γ=E[n_A] × (2q−1)/(2Jw₀). Idle β=Q(1+V_AB/V_A), Γ=0.",
                                            "Positive β Θ(Q), active Γ +Θ(E[n_A]/J) locally.", "exact"),
            "Relaxation-horizon convexity": ("Only Common has τ>0. Use its β at τ and Γ=0.",
                                              "Common β +Θ(Q), zero curvature. Else unidentified.", "exact"),
            "Inventory": ("Calendar masses from actual openings and sales, RMS from second moments. "
                          "Idle fixed (Q,Q,2Q), τ=1/(2r) on Common, zero otherwise.",
                          "Positive RMS and bound Θ(Q) per book, τ zero active, +Θ(1/r) on Common.", "exact"),
            "Capital": ("4QP₀ counting opening shares and cash once.", "Positive Θ(QP₀) in all markets.", "exact"),
            "One-day ROI": (roi,scale,"numeric"),
            "Thirty-day ROI": (roi,scale,"numeric"),
            "Capacity": ("Raise clip, rerun integer menu with the same tranche. Idle undefined E.",
                         "First step +Θ(1/A) locally, zero marginal above two. Idle zero.", "exact"),
            "Volatility sensitivity": ("Announced mixture of J=1,2 with J(1−2q) fixed. Idle E undefined.",
                                       "Zero slope and no active break on this range.", "exact"),
            "Toxicity sensitivity": ("Reprice at down chance q. E=−2JqF/u locally. Idle E undefined.",
                                     "Negative Θ(JqF/u), no active break.", "exact"),
            "Flow sensitivity": ("Vary complete opportunities per second with unchanged terms. Idle E undefined.",
                                 "Positive Θ(1) elasticity. Break at no opportunities.", "exact"),
            "Fee sensitivity": ("Add x=(s−1)f_T to both fees. E=−2F f_T/u locally. Reallocate at each change.",
                                "Negative Θ(F f_T/u), last admission +Θ(1) ticks. Idle E undefined.", "exact"),
            "Interval sensitivity": ("Δ/A=l/v reduced. Multiply μ by min(l,1+⌊v/8⌋)/l. Idle E undefined.",
                                     "Drop −Θ(u/A) either side of A. Idle edge unchanged.", "exact"),
            "Latency class": ("Aligned rational entry timer with reserved resale, through 300 s.",
                              "Minutes, +Θ(u/Δ) for Δ≥A, idle none.", "exact"),
            "Time per event": ("Test two clip menus and their funded pairs, check the notices.",
                               "Θ((1+clip)²) through two, then Θ(1).", "exact"),
            "Memory": ("Two menus, one best pair, two position records and one statement.",
                       "Θ(1+clip) through two, then Θ(1).", "exact"),
            "Offline cost": ("Take announced supply and adverse probabilities as inputs.", "Θ(1) setup.", "exact")}
    return result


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
