"""Recycle inventory by varying whole-lot quantity at a fixed pair of reservations."""

from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache, partial
from math import isfinite
from pathlib import Path
import math
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _ratio(value):
    return value if isinstance(value, Fraction) else Fraction(str(value))


@dataclass(frozen=True)
class SizeTerms:
    """Base and cap in lots; feedback in lots per inventory lot; band in half-spreads."""
    base_lots: int = 2
    feedback: float = .5
    cap_lots: int = 3
    band_ratio: float = .5

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in (self.base_lots, self.cap_lots)):
            raise ValueError("base size and position cap must be positive whole lots")
        if not (isfinite(self.feedback) and 0 < self.feedback <= 1):
            raise ValueError("feedback must be in (0, 1]")
        if not isfinite(self.band_ratio) or self.band_ratio <= 0:
            raise ValueError("the price concession must be finite and positive")


DEFAULT_TERMS = SizeTerms()


def size_orders(state, env, mode, terms=DEFAULT_TERMS):
    """Price one bid and one ask using only the delivered book and confirmed holdings."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if state is None:
        return ()
    grid = env.grid
    lot = _ratio(grid.lot)
    q = _ratio(state.inventory) / lot
    cap = min(terms.cap_lots, grid.lot_count(env.size_benchmark))
    if q.denominator != 1 or abs(q) > cap or not cap:
        return ()
    q = int(q)
    expiry = None
    slots = min(env.max_orders, env.max_messages)
    maker_fee = env.trading_fee("maker")
    taker_fee = env.trading_fee("taker")
    if isinstance(state, fw.BookObservation):
        # A shared one-visit experiment exposes an empty owner book, with expiry
        # and any marketable quantity handled by that experiment's batch law.
        mark, touch = state.reference, state.outside
    else:
        image = state.image
        if image is None or state.orders or image.own_displayed:
            return ()
        if (image.source < 0 or float(_ratio(image.source) + _ratio(env.observation_delay)) > state.time):
            return ()
        account = image.account
        if account is not None and (account.stopped or account.source != image.source):
            return ()
        mark, touch = image.perp_mark, image.touch
        arrival = env.effect_at(state.time)
        expiry = float(_ratio(arrival) + _ratio(env.decision))
        if account is not None:
            if state.time < account.message_reset:
                slots = min(slots, account.message_slots)
            if account.tier_eligible and account.fee_until is not None and expiry < account.fee_until:
                maker_fee = account.maker_fee
    if mark is None or not isfinite(mark) or touch is None or slots < 1:
        return ()
    center = _ratio(mark)
    width = _ratio(env.half_spread) * _ratio(terms.band_ratio)
    gain = _ratio(terms.feedback)
    # Prefer the side which initially reduces exposure if a remaining slot can
    # serve only one side. At flat inventory give the first slot to the bid.
    sides = (-1, 1) if q > 0 else (1, -1)
    orders = []
    for side in sides:
        target = _ratio(terms.base_lots) - side * gain * q
        lots = min(cap - side * q, max(0, target // 1))
        if lots:
            shares = grid.units(lots)
            reservation = center - side * width
            order = fw.mode_order(mode, side, reservation, shares, touch, grid, maker_fee,
                                  taker_fee, good_through=expiry)
            if order is not None:
                orders.append(fw.QuoteIntent(side, reservation, shares, good_through=expiry))
                if len(orders) == slots:
                    break
    return tuple(orders)


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """Route all live tickets to the funded P1 perpetual in a portfolio."""
    if isinstance(state, fw.PortfolioObservation):
        view = state.books.get("P1")
        if view is None or view.image is None or view.image.account is None:
            return ()
        return tuple(fw.RoutedIntent("P1", x) for x in size_orders(view, env, mode, terms))
    return size_orders(state, env, mode, terms)


def sizing_claims():
    """Check the actual lot rule against independent finite controls and physical executions."""
    def size_points():
        return [dict(q=q,side=side,base_lots=base,cap_lots=cap,feedback=gain)
                for cap,gain,base in ((2,.25,1),(3,.5,2),(4,.75,3),(5,1.,2))
                for q in range(-cap,cap+1) for side in (-1,1)]

    def actual(point):
        from dataclasses import replace
        env=fw.market_preset("Common")
        env=replace(env,size_benchmark=env.grid.units(point["cap_lots"]))
        q=point["q"]
        snap=fw.BookObservation(q*env.grid.lot,env.outside_book(env.capital_mark,0.,1),
                                env.capital_mark,env.decision)
        args=SizeTerms(base_lots=point["base_lots"],feedback=point["feedback"],
                       cap_lots=point["cap_lots"])
        orders=policy(snap,env,"maker",terms=args)
        return sum(env.grid.lot_count(x.size) for x in orders if x.side==point["side"])

    def service_objective(point):
        q,e,b,cap,k=(point[n] for n in ("q","side","base_lots","cap_lots","feedback"))
        def score(n):
            return ((b-.5)*n-(1-k)*n*n/2-k*((q+e*n)**2-q*q)/2,n)
        # Larger maximizer in a tie for a zero last marginal lot.
        return max(range(cap-e*q+1),key=score)

    def saturation(point):
        from math import ceil
        return ceil((2-point["feedback"])*point["cap_lots"])

    def first_full(point):
        cap=point["cap_lots"]
        for base in range(1,2*cap+1):
            if all(actual(dict(point,q=q,side=e,base_lots=base))==cap-e*q
                   for q in range(-cap,cap+1) for e in (-1,1)):
                return base
        raise ArithmeticError("full-cap intervention did not saturate")

    def cash(point):
        q,z0,e,n,p0,move,ticks,fee=(point[k] for k in
                ("q","lot","side","filled","reference","move","ticks","fee"))
        return z0*(q*move+sum(e*(p0+move-tick)-fee for tick in ticks[:n]))

    def ledger(point):
        q,z0,e,n,reference,move,ticks,f=(point[k] for k in
                ("q","lot","side","filled","reference","move","ticks","fee"))
        # Full, partial or missed IOC. Real fills never use unspent limit headroom.
        grid=fw.Grid(1.,z0,minimum_size=z0)
        tariff=fw.Fee(f)
        book=fw.Touch(ticks[0]-10,ticks[0],4,4) if e==1 else fw.Touch(ticks[0],ticks[0]+10,4,4)
        reservation=grid.price(ticks[-1])+e*f
        order=fw.mode_order("taker",e,reservation,2*z0,book,grid,tariff,tariff)
        account=fw.MarketAccount("A","perpetual",grid,-3*z0,3*z0,q*z0,
                                 1000.-q*z0*reference)
        assert account.reserve(17,order,tariff,reference)
        outside=tuple((tick,1,False) for tick in ticks[:n])
        fills,_=fw.match_at_effect(order,outside,current_position_lots=q)
        for tick,lots in fills:
            account.fill(17,tick,lots,tariff,reference,reference)
        account.release(17)
        return account.equity(reference+move)-1000.

    return {
        "whole-lot-sizing-objective":dict(formula=service_objective,reference=actual,points=size_points()),
        "first-full-cap-size":dict(formula=saturation,reference=first_full,
                            points=[dict(cap_lots=q,feedback=k) for q,k in
                                    ((2,.25),(3,.5),(4,.75),(5,1.))]),
        "partial-fill-wealth":dict(formula=cash,reference=ledger,
                            points=[dict(q=-side,side=side,lot=z,reference=101.,move=move,
                                         filled=n,ticks=(101,101+side),fee=f)
                                    for side in (-1,1) for n in (0,1,2)
                                    for z,move,f in ((.25,-1.,.04),(1.,.5,.08),(2.,1.,-.02))])}


def size_competition_claims():
    """Per-cycle paid cash and finite-horizon exponential-risk preference."""
    import math
    from functools import lru_cache
    from itertools import product

    def frontier_formula(point):
        p,r = point["dislocation"],point["followup"]
        c, maker, taker = .03,.03,.07
        passive = 2*(2-maker)
        taking = 2*(2-taker)-2
        backed = 2*(3-maker)-2
        mode = point["mode"]
        if mode == "maker":
            branches = ((1-p,passive,4*c),(p*r,backed,4*c),(p*(1-r),0.,4*c))
        elif mode == "taker":
            branches = ((1-p,0.,0.),(p,taking,2*c))
        else:
            branches = ((1-p,passive,4*c),(p,taking,4*c))
        mean = sum(w*(1.5*a-b) for w,a,b in branches)
        second = sum(w*(2.5*a*a-3*a*b+b*b) for w,a,b in branches)
        return mean/math.sqrt(2*(second-mean*mean))

    def frontier_reference(point):
        kernel = fw.inventory_mode_service(policy,point["mode"],point["dislocation"],point["followup"])
        mean,variance = kernel.cumulants(2)
        return mean/math.sqrt(variance)

    @lru_cache(None)
    def analytical(gamma,first_small,noise):
        last = ((1,.5,0.),(2,.25,.3),(5,.25,.9))
        first = ((1,first_small),(2,1-first_small))
        unit = 2-.03
        @lru_cache(None)
        def loss(q,side,n):
            result = 0.
            for k,prob,adverse in last:
                filled = min(k,n)
                position = q+side*filled
                y = q+filled-side*adverse*position
                result += prob*math.exp(-gamma*y)*math.cosh(gamma*noise*position)
            return result
        def second_choice(q,side):
            n = min(3-side*q, max(0, math.floor(2-.5*side*q)))
            return loss(q,side,n)
        candidate = math.exp(4*gamma*.001/unit)*sum(
            w*second_choice(q,e)/2 for q,w in first for e in (-1,1))
        relaxed = []
        for clip,cap in product(range(1,7),range(4)):
            continuation = []
            for q in (0,1,2):
                best = []
                for e in (-1,1):
                    n = min(clip,max(0,cap-e*q))
                    best.append(min(loss(q,e,0),loss(q,e,n)))
                continuation.append(sum(best)/2)
            relaxed += [sum(w*continuation[min(k,h)] for k,w in first) for h in (0,1,2)]
        return dict(candidate=candidate,rival=min(relaxed),rare_upper=math.exp(10*gamma*.001/unit))

    @lru_cache(None)
    def measured(gamma,p,noise):
        return fw.inventory_selection_risk(policy,gamma,p,noise)

    def evaluate(point, calculate):
        row = calculate(point["gamma"],point["first_small"],point["noise"])
        if "eta" not in point:
            return row[point["quantity"]]
        p = point["eta"]
        return (1-p)*(row["rival"]-row["candidate"])-p*row["rare_upper"]

    params = (dict(gamma=.69,first_small=.58,noise=.49),dict(gamma=.70,first_small=.60,noise=.50),
              dict(gamma=.71,first_small=.62,noise=.51))
    return {"size-mode-frontier":dict(formula=frontier_formula,reference=frontier_reference,
                points=[dict(dislocation=p,followup=r,mode=m)
                        for p,r in ((.1,.995),(.999,.15),(.45,.05)) for m in fw.MODE_NAMES]),
            "size-neighbour-risk":dict(formula=lambda pt:evaluate(pt,analytical),
                reference=lambda pt:evaluate(pt,measured),
                points=[dict(point,quantity=k) for point in params for k in ("candidate","rival","rare_upper")]),
            "size-risk-mixture":dict(formula=lambda pt:evaluate(pt,analytical),
                reference=lambda pt:evaluate(pt,measured),
                points=[dict(point,eta=x) for point in params for x in (.001,.002,.003)])}


def persistent_flow_claim():
    """Stationary size, risk and paid income after full execution of a three-lot sweep."""
    import math
    def formula(point):
        r,w,j,f,c = (point[key] for key in ("p","w","jump","fee","cost"))
        weights = (r*r*(1-r),(1-r)**2,r*(1-r),r*r)
        mass = [v/sum(weights) for v in weights]
        holding = sum(i*p for i,p in enumerate(mass))
        volume = 2*(1-r)*holding
        tickets = 2-mass[3]
        net = math.ceil(w/2+f)-f
        results = (net*volume-j*holding-c*tickets,volume,tickets,
                   sum(i*i*p for i,p in enumerate(mass)))
        return results[point["metric"]]

    def reference(point):
        return fw.inventory_full_sweep(policy,point["p"],point["w"],point["jump"],
                                       point["fee"],point["cost"])[point["metric"]]

    return {"persistent-full-sweep":dict(formula=formula,reference=reference,
            points=[dict(p=r,w=w,jump=j,fee=f,cost=c,metric=k)
                    for r in (.15,.5,.85) for k in range(4)
                    for w,j,f,c in ((4.,1.,.125,.05),(6.,2.,.25,.1),(8.,1.,.5,.15))])}


def size_service_cumulants_claim():
    """Physical FIFO execution verifies all four cash cumulants per second."""
    from functools import lru_cache
    from itertools import product

    def analytical(point):
        mode, p, r = (point[key] for key in ("mode", "dislocation", "followup"))
        maker, taker, charge = 3.94, 1.86, .03
        # Each row is its physical probability and the two equiprobable paid values.
        if mode == "maker":
            missed = p * (1 - r)
            rows = ((1 - missed, maker - 4*charge, 2*maker - 4*charge),
                    (missed, -4*charge, -4*charge))
        elif mode == "taker":
            rows = ((p, taker - 2*charge, 2*taker - 2*charge), (1-p, 0., 0.))
        else:
            rows = ((1-p, maker - 4*charge, 2*maker - 4*charge),
                    (p, taker - 4*charge, 2*taker - 4*charge))
        m1, m2, m3, m4 = (sum(w * (small**j + large**j) / 2 for w, small, large in rows)
                          for j in (1, 2, 3, 4))
        kappa = (m1, m2 - m1**2, m3 - 3*m1*m2 + 2*m1**3,
                 m4 - 4*m1*m3 - 3*m2**2 + 12*m1**2*m2 - 6*m1**4)
        return kappa[point["order"] - 1] / 2

    @lru_cache(None)
    def fifo(mode, p, r):
        return fw.inventory_mode_service(policy, mode, p, r).cumulants(4)

    def physical(point):
        actual = fifo(point["mode"], point["dislocation"], point["followup"])
        return actual[point["order"] - 1]

    points = [dict(mode=m, dislocation=p, followup=r, order=j)
              for m, (p, r), j in product(fw.MODE_NAMES, ((.1, .9), (.45, .1), (.86, .23)), (1, 2, 3, 4))]
    return {"size-service-cumulants": dict(formula=analytical, reference=physical, points=points)}


def timing_cases():
    """Funded P1 portfolios on actual decision clocks, with representative capacity boundaries."""
    from dataclasses import replace
    cases = {mode: [] for mode in fw.MODE_NAMES}
    for name in ("Common", "Slow block", "Rebate venue"):
        env = fw.market_preset(name)
        now = 20 * env.decision
        source = now - env.observation_delay
        expiry = float(_ratio(env.effect_at(now)) + _ratio(env.decision))
        account = fw.PrivateAccountImage(source, env.capital_mark*10, name=="Common", name=="Common",
                                         0, 0., 0., env.trading_fee("maker"), env.trading_fee("taker"),
                                         env.tier_period if name=="Common" else None, env.max_messages,
                                         now+env.message_window)

        def wrap(view):
            return fw.PortfolioObservation(now, {"P1":view}, (), (), None)

        def append(view, physical_env):
            candidate = (wrap(view), physical_env)
            for rows in cases.values():
                rows.append(candidate)

        for direction in (-1, 0, 1):
            mark = env.capital_mark + env.half_spread
            touch = env.outside_book(mark, direction*env.dislocation, 1)
            image = fw.MarketImage(source,touch,None,None,env.capital_mark,mark,
                                   ((touch.bid,touch.bid_lots),), ((touch.ask,touch.ask_lots),),
                                   (), account=account)
            flat = fw.PathObservation(now,image,0.,(),(),(),())
            for q in range(-3,4):
                append(flat._replace(inventory=q*env.grid.lot),env)
        # Single remaining placement, pre-reset tariff and inclusive tier cutoff.
        flat = flat._replace(inventory=env.grid.lot)
        cheap = fw.Fee(env.maker_fee-env.half_spread/8)
        for a in (account._replace(message_slots=0),account._replace(message_slots=1),
                  account._replace(stopped=True),
                  account._replace(tier_eligible=True,fee_until=expiry+env.decision,maker_fee=cheap),
                  account._replace(tier_eligible=True,fee_until=expiry,maker_fee=cheap)):
            append(flat._replace(image=image._replace(account=a)),env)
        append(flat._replace(orders=(fw.KnownOrder(17,now-env.decision,None,1,"pending"),)),env)
        append(flat._replace(image=image._replace(own_displayed=((17,1,touch.bid,1),))),env)
        append(flat._replace(image=image._replace(account=None)),env)
        append(flat,replace(env,grid=replace(env.grid,minimum_notional=10*env.capital_mark)))
        append(None,env)
    # Include unmodified observations actually delivered on the four-book Common path.
    env = fw.market_preset("Common")
    for mode in fw.MODE_NAMES:
        def collect(view,e,m):
            cases[m].append((view,e))
            return policy(view,e,m)
        fw.portfolio_path(env,mode,collect,12*env.decision,320987,
                          funded_books=("P1",), observed_books=("P1",), book_law="preset")
    return cases


def profile_definitions():
    """The physical E04 profiles use calendar fits; section 8 supplies the exact FIFO limits."""
    common = {}
    # m and v use the *same* paid, ordered, two-session gain Z in section 6.
    full_fill = ("On the iid passive full-sweep comparison, mean shares and tickets per visit are "
                 "12z₀/7 and 12/7. For net per-share concession g and adverse move j "
                 "per sweep, E[Y]=(12/7)[z₀(g−j)−c].")
    for mode in fw.MODE_NAMES:
        idle = " Calm taker has zero marked gain on every path from flat." if mode == "taker" else ""
        mode_cash = {
            "maker":"Only post-only fills change q. With missed-pair probability ε=p(1−r), "
                    "the service gain is kAₘ−4c on a completed pair and −4c on a miss.",
            "taker":"Only bounded IOCs change q. A displaced pair gives kAₜ−2c, otherwise zero.",
            "mixed":"Role follows the fee-inclusive crossing test on each side. The pair gives "
                    "kAₘ−4c on a centered book and kAₜ−4c on a displaced one.",
        }[mode]
        # In this grid A_m = 2(2−f_M) = 2(3−f_M)−2 and A_t = 2(2−f_T)−2,
        # both expressed in tick-lots. The sweep and its correlated return stay together.
        signed_edge = {
            "maker":"Positive Θ(Aₘ/L) when almost all pairs complete and tickets cost little. "
                    "At the simple break ε*=1−4c/(1.5 Aₘ), μ has sign(ε*−ε) and magnitude Θ(Aₘ|ε−ε*|/L).",
            "taker":"For a rare displaced pair p↓0, μ=+Θ(p Aₜ/L) when 1.5Aₜ>2c by a fixed fraction of Aₜ.",
            "mixed":"At small p and 4c<1.5Aₘ by a fixed fraction, μ=+Θ(Aₘ/L). Across the two branches its sign is "
                    "that of 1.5[(1−p)Aₘ+pAₜ]−4c.",
        }[mode]
        variance_law = {
            "maker":"+Θ(ε' Aₘ²/L) when the chance ε'=1−p(1−r) of a completed pair tends to zero.",
            "taker":"+Θ(p Aₜ²/L) for rare executable pairs with positive net cash of order Aₜ.",
            "mixed":"+Θ(Aₘ²/L) as p↓0 because the ordinary pair still draws one or two lots with equal probability.",
        }[mode]
        sharpe_law = {
            "maker":"Near the interior completion break, sign(ε*−ε) Θ(|ε*−ε|/√L) "
                    "at fixed nondegenerate fee ratios. Physical signs follow the measured edge.",
            "taker":"+Θ(√(p/L)) for rare profitable displaced pairs. A constant zero-gain account has undefined Sharpe.",
            "mixed":"+Θ(1/√L) as p↓0 when the ticket bill stays below the ordinary mean by a fixed positive fraction.",
        }[mode]
        skew_law = {
            "maker":"+Θ(L/ε') for a rare, completed paid pair (ε'↓0). The constant ticket debit has no higher cumulants.",
            "taker":"+Θ(L/p) as p↓0 with strictly positive cash on each displaced pair. Undefined at zero variance.",
            "mixed":"At fixed p and fee ratios with nonzero skew, sign(κ₃(Z)) Θ(L). A fair one/two-lot "
                    "ordinary pair alone is symmetric about its mean, giving zero signed skew time.",
        }[mode]
        kurt_law = {
            "maker":"+Θ(L/ε') for rare completed pairs. When every pair completes, fair one/two-lot size gives −2L.",
            "taker":"+Θ(L/p) for rare profitable displaced pairs. A deterministic idle account has no standardized fourth moment.",
            "mixed":"−Θ(L) near the pure ordinary book, whose fair two-size gain gives −2L. The sign elsewhere is that of κ₄.",
        }[mode]
        endpoint_law = {
            "maker":"With rare missed pairs ε↓0 and fixed 0<4c<Aₘ, a loss needs a positive fraction of misses. "
                    "Its positive rate scales as Θ(log(1/ε)/L).",
            "taker":"Both paired-service gains are nonnegative at the stated tariffs, so the strict endpoint-loss exponent there is infinite.",
            "mixed":"Both paired-service gains are positive at the stated tariffs, giving an infinite endpoint-loss exponent there.",
        }[mode]
        buffer_law = {
            "maker":"In the two-visit book ε exp(4cR)+(1−ε)E exp[−R(kAₘ−4c)]=1. "
                    "At fixed 0<4c<Aₘ and ε↓0 the positive R grows as Θ(log(1/ε)/(4c)).",
            "taker":"The service is nondecreasing at its pair endpoints; the bounded within-pair drop gives an infinite asymptotic buffer exponent there.",
            "mixed":"Positive completed-pair gains and bounded within-pair variations yield an infinite asymptotic buffer exponent in that service.",
        }[mode]
        defs = {
            "Edge rate":("μ=Λ′(0), the sum of signed stationary cash rates. "+mode_cash+" For iid pairs of length L=2Δ, μ=E[Z]/L.",
                         signed_edge+idle,"numeric"),
            "Sources of edge":("For a signed execution v at P, book spread is v(m−P), fair-value basis v(S−m), fee −|v|f, "
                               "new-share mark vδS. Add the old holding's q₋δS, signed eligible funding, rewards and paid messages.",
                               full_fill+" Positive filled concession scales with executed lots, signed markout with exposed lots, "
                               "and the negative message debit with paid tickets. Unused accounts, transfers and liquidation have zero flow here."
                               +(" Taker pays immediate fees and earns no maker reward." if mode=="taker" else "")+idle,"numeric"),
            "Variance rate":("c₂=Λ″(0) includes covariance between successive signed holdings, trades and price moves. "
                             "For the iid FIFO pairs c₂=Var(Z)/L.",variance_law+idle,"numeric"),
            "Sharpe rate":("μ/√c₂; for the pair E[Z]/√(L Var Z). Its units are s⁻¹ᐟ².",sharpe_law,"numeric"),
            "Signed skew time":("sgn(c₃)c₃²/c₂³; for independent pairs this is L sgn(κ₃(Z))κ₃(Z)²/Var(Z)³.",
                                skew_law,"numeric"),
            "Kurtosis time":("c₄/c₂², using the fourth cumulant rather than the fourth raw moment. "
                             "For independent pairs this is L κ₄(Z)/Var(Z)².",kurt_law,"numeric"),
            "Terminal loss exponent":("For attainable strict losses at positive drift and an interior regular tilt, "
                                      "ι=−min_{θ≤0}Λ(θ). The ordinary values are fitted calendar-endpoint exponents.",
                                      endpoint_law+" At typical negative drift with attainable loss the rate is zero."
                                      +(" Calm taker has infinite exponent." if mode=="taker" else ""),"numeric"),
            "Drawdown exponent":("For positive drift with an interior negative root use Λ(−R*)=0. This describes a fixed buffer "
                                 "and, under reversal, stationary current drawdown. The fitted kernel monitors step endpoints.",
                                 buffer_law+" Regular negative drift gives zero. "
                                 "Near a smooth zero-edge boundary with nonvanishing variance, R*=+Θ(μ/c₂) on the positive side."
                                 +(" Calm taker has infinite exponent." if mode=="taker" else ""),"numeric"),
            "Tail class":("At the stated fixed horizons T, use A=wz₀, the cash value of one half-spread lot. Bounded signed lots and a finite ticket count limit exposure. "
                          "Bounded-rate jumps of finite amplitude and bounded Brownian variance give finite exponential moments of both cash tails.",
                          "In an active preset a held lot can receive arbitrarily many same-sign shocks before later trades settle. "
                          "For x→∞, −log Pr(±Y_T>xA)=+Θ_T(x log x) on either side under that reachable event. "
                          "The upper bound uses the Poisson event count and Brownian maximum."
                          +(" Both Calm taker tails are bounded at zero." if mode=="taker" else ""),"exact"),
            "Inventory":("Calendar masses are the physical seconds at each actual settled holding divided by observed operating time. "
                         "RMS=(Σ q²p_q)¹ᐟ². The absolute cap is Qz₀; the occupied bound can be lower. The fitted phase relaxation is −H/log|r₂| "
                         "for funding cycle H and its subdominant eigenvalue r₂.",
                         "Under balanced iid full sweeps the event-time law is uniform on −3,…,3 lots, hence RMS=2z₀. "
                         "At fixed nonzero dimensionless occupancy, RMS scales as +Θ(z₀). The relaxation time scales as +Θ(H/(1−|r₂|)) as |r₂|↑1."
                         +(" From flat Calm taker has a point mass at zero and no decaying mode." if mode=="taker" else ""),"numeric"),
            "Capital":("C=m_init P₀ Qz₀, Q=min(3,⌊venue size bound/z₀⌋), on the funded P1 perpetual. "
                       "The additive operating law permits continuing after losses.",
                       "+Θ(m_init P₀ Qz₀), including the committed capital of an inactive account.","exact"),
            "Capacity":("For base clip b, recompute π and μ_b from actual priority, fills and all signed holdings. "
                        "Tabulate b=0,…,5 with b=0 idle, increments μ_b−μ_{b−1}, "
                        "and base-clip L/R elasticities b(μ_b−μ_{b−1})/μ_b and b(μ_{b+1}−μ_b)/μ_b when identified.",
                        "The size effect depends on customer depth and the marginal mark. The sign is that of the paid increment. "
                        "At b≥⌈(2−κ)Q⌉ every sized side reaches the signed headroom, so every increment from a saturated clip has zero marginal edge."
                        +(" Calm taker remains idle throughout this size grid." if mode=="taker" else ""),"numeric"),
            "Latency class":("Supremum of intervals Δ≥1 ms with μ(Δ)>0 under physical timer intervention. "
                             "Classify the largest reliably positive tested interval and report a lower bound on the supremum.",
                             "A finite sign-changing break Δ* fixes the latency scale +Θ(Δ*). Disconnected positive regions require "
                             "the uppermost one. A timing change also changes signed expiry and the age of carried commitments."
                             +(" Calm taker's absence of a qualifying touch persists across interval changes." if mode=="taker" else ""),"numeric"),
            "Time per event":("Check one delivered P1 view, signed headroom, two fee-inclusive limits and at most two mode orders. "
                              "Skip the cohort while an earlier ticket is live.",
                              "+Θ(1) per decision at bounded numerical precision for one instrument, including a two-ticket cohort.","exact"),
            "Memory":("Store the fixed rule, delivered signed holding, two candidate sides and at most two own tickets. "
                      "No estimator or control grid is held by the policy.",
                      "+Θ(1) incremental policy space at bounded numeric precision.","exact"),
            "Offline cost":("Initialise the four size/price parameters. The live rule requires no iterative solver, fitting or lookup table.",
                            "Θ(1) initialization. The separate physical paths, periodic profile fit and holdouts are verification work.","exact"),
        }
        for metric,label in (("Decision-horizon convexity","Δ"),("Relaxation-horizon convexity","τ_rel")):
            defs[metric]=("Regress the joint physical increments Y=ΔW and x=ΔS over h="+label+" on (1,x,x²). "
                          "β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂); r₁ residualizes x against (1,x²), "
                          "r₂ residualizes x² against (1,x).",
                          "At nondegenerate, fixed standardized price shape, slopes have the signs of the residual correlations ρᵢ. "
                          "|β|=Θ(|ρ₁| SD(Y)/SD(x)); |Γ|=Θ(|ρ₂| SD(Y)/Var(x)). A held constant q with Y=q x gives β=q and Γ=0."
                          +((" Calm taker gives β=Γ=0." if label=="Δ" else " Calm taker has no positive relaxation horizon.")
                            if mode=="taker" else ""),"numeric")
        for metric,days in (("One-day ROI",1),("Thirty-day ROI",30)):
            defs[metric]=("At T="+str(days)+"×86400 s, invert the actual periodic fixed-start transform "
                          "e₀ᵀ∏M_j(θ/C)1 of the fitted endpoint law. Give mean, SD, standardized third and fourth cumulants, strict loss, five lower quantiles "
                          "and the signed mean of its worst 5% probability mass, with the reported numerical enclosures.",
                          "For a mixing law at T≫τ_rel, nonzero μ gives sign(μ) Θ(|μ|T/C), SD +Θ(√(c₂T)/C), "
                          "skew ~sgn(T₃)√(|T₃|/T), excess ~T₄/T when the leading cumulant is nonzero. "
                          "At 1%,5% and lower ES the central-limit offset from mean is −Θ(SD); at 95%,99% it is +Θ(SD); "
                          "the median offset is o(SD). With regular positive drift and attainable losses P(loss)=exp[−ιT+o(T)]; "
                          "negative drift drives P(loss) toward one."
                          +(" Calm taker has ROI zero surely, loss zero, undefined skew and excess." if mode=="taker" else ""),"numeric")
        paired = ("Use paired central differences at factors 1±.25 and 1±.125, three equal-calendar physical windows and "
                  "the last two windows per path. Use paired three-SE ratio limits, report significant L/R or width disagreement, and bracket opposite supported edge signs.")
        simple_root = (" At a differentiable simple crossing x* with x*≠0, Eₓ~x/(x−x*). "
                       "A sign or crossing outside the measured resolution remains unresolved.")
        sensitivities = {
            "Volatility sensitivity":
                ("Scale Brownian σ while preserving jumps, flow and venue clocks. Compute Eσ=σ∂σμ/μ. ",
                 "A predictable signed lot has zero direct mean revaluation under centered independent Brownian moves and adds "
                 "+Θ(σ² E[q²]) to the spot martingale variance rate. Its direct drift elasticity is zero if eligibility and holdings stay fixed. Execution and selection can change the total in either direction."),
            "Toxicity sensitivity":
                ("Scale signed informed-move magnitude j at unchanged informed fraction and size distribution. Eⱼ=j∂ⱼμ/μ. ",
                 "In the iid full-sweep maker benchmark the price moves by incoming sign times j, giving slope "
                 "−(12/7)z₀ per visit. Positive baseline edge there has negative elasticity of order Θ(j z₀/(Δ|μ|)). "
                 "Physical responses also change future fill eligibility and inventory."),
            "Flow sensitivity":
                ("Scale the ordinary arrival intercept at fixed signed size and informed law; E_λ=λ∂λμ/μ for arrival intercept λ. ",
                 "At fixed positive net concession an added executable lot pays +Θ(gz₀) before its ensuing mark "
                 "and inventory costs. Misses leave old exposure. The full response can have either sign."),
            "Fee sensitivity":
                ("Use f_T(s)=s f_T and f_M(s)=f_M+(s−1)f_T, with signed rebates and actual role/tier cash. "
                 "Measure E_s=s∂sμ/μ at s=1. ",
                 "When ticks and paid volume stay fixed and all fills see the tariff shift, ∂sμ=−f_T times filled shares/s. "
                 "In the iid full-sweep maker book this is −(12/7)f_T z₀/Δ. Crossing or queue changes can overturn that slope."),
            "Interval sensitivity":
                ("Scale Δ at fixed network, feed, funding and batch clocks. Good-through remains effect(t)+Δ. "
                 "E_Δ=Δ∂Δμ/μ. ",
                 "If an entire two-visit service including its customer clocks is dilated at fixed cash law, μ scales as 1/Δ "
                 "and the elasticity is −1. The physical interval-only intervention also changes missed visits, lifetime and rank."),
        }
        for key,(expression,order) in sensitivities.items():
            defs[key]=(expression+paired,order+simple_root+
                       (" At the inactive Calm taker point μ=0 and normalized elasticity is undefined." if mode=="taker" else ""),"numeric")
        common[mode]=defs
    return common


SENSITIVITIES = {
    "volatility": "Volatility sensitivity", "toxicity": "Toxicity sensitivity",
    "flow": "Flow sensitivity", "fee": "Fee sensitivity", "interval": "Interval sensitivity",
}
LOCAL_SCALES = (.75, .875, 1.125, 1.25)
BASE_POINT = ("base", 1.)


def no_take_above(env):
    """Sufficient fee scale for an empty continuous isolated account to stay flat."""
    if env.name == "Common" or env.batch_interval or env.taker_fee <= 0:
        return None
    width = (1 + DEFAULT_TERMS.band_ratio) * env.half_spread
    return (abs(env.dislocation) + env.grid.tick / 2 - width) / env.taker_fee


def capacity_ceiling(env):
    cap = min(DEFAULT_TERMS.cap_lots, env.grid.lot_count(env.size_benchmark))
    return math.ceil((2 - DEFAULT_TERMS.feedback) * cap)


def initial_interventions(env):
    points = [BASE_POINT]
    for axis in SENSITIVITIES:
        grid = {0., .5, *LOCAL_SCALES, 2., 4.}
        if axis == "interval":
            grid.discard(0.)
            grid.add(16. / env.decision)
        if axis == "fee":
            grid.add(8.)
            ceiling = no_take_above(env)
            if ceiling is not None:
                grid.add(max(0., math.floor(ceiling) + 1.))
        points.extend((axis, scale) for scale in sorted(grid) if scale != 1.)
    points.extend(("size", n) for n in range(1, capacity_ceiling(env) + 1)
                  if n != DEFAULT_TERMS.base_lots)
    return points


def intervention_windows(env, mode, algorithm, point, refined):
    axis, scale = point
    if axis == "size":
        physical = env
        # Capacity changes the policy parameter. Other axes retain the supplied policy.
        algorithm = partial(policy, terms=replace(DEFAULT_TERMS, base_lots=int(scale)))
    else:
        physical = fw.perturb_perpetual_market(env, axis, scale)
    seed = 24040000 + 10000 * tuple(fw.PRESET_ROWS).index(env.name)
    paths, decisions = (24, 96) if refined else (8, 48)
    # On a continuous isolated book this inequality rules out the first IOC on
    # every published image. From flat, every later cash window is identically zero.
    ceiling = no_take_above(env)
    fee_scale = scale if axis == "fee" else 1.
    if mode == "taker" and ceiling is not None and fee_scale > ceiling:
        return np.zeros((paths, 3))
    if refined:
        seed += 1000
    duration = decisions * max(env.decision, physical.decision)
    options = dict(books=tuple(fw.PORTFOLIO_BOOKS) if env.name == "Common" else ("P1",),
                   funded_books=("P1",), observed_books=("P1",), wallet=False,
                   depth_levels=2, book_law="preset", path_cap=100000000)
    center = refined and env.name != "Common" and not env.batch_interval
    return np.array([fw.perpetual_edge_windows(physical, mode, algorithm, seed + i, duration,
                        options, subtract_spot_noise=center) for i in range(paths)])


def late_rates(rows):
    windows = np.asarray(rows, dtype=float)
    if windows.ndim != 2 or windows.shape[1] != 3 or not np.isfinite(windows).all():
        raise ValueError("expected three finite market-clock rates per independent path")
    return windows[:, 1:].mean(axis=1)


def edge_interval(values):
    values = np.asarray(values, dtype=float)
    return values.mean(), 3. * values.std(ddof=1) / math.sqrt(len(values))


def interval_sign(values):
    value, radius = edge_interval(values)
    return int(value > radius) - int(value < -radius)


def time_consistent_sign(windows):
    rows = np.asarray(windows)
    if interval_sign(rows[:, 2] - rows[:, 1]):
        return 0
    return interval_sign(late_rates(rows))


def refined_interventions(short):
    # Both slope widths, every clip, and the endpoints of the physical search.
    selected = {point for point in short if point[0] == "size" or point[1] in LOCAL_SCALES}
    selected.add(BASE_POINT)
    for axis in SENSITIVITIES:
        grid = sorted((s, time_consistent_sign(x)) for (a, s), x in short.items()
                      if a in (axis, "base"))
        firm = [(s, sign) for s, sign in grid if sign]
        for (left, before), (right, after) in zip(firm, firm[1:]):
            if before != after:
                selected.update((axis, s) for s, _ in grid if left <= s <= right)
                if axis != "interval":
                    selected.add((axis, (left + right) / 2.))
        selected.update(((axis, grid[0][0]), (axis, grid[-1][0])))
        if axis == "interval":
            positive = [s for s, sign in grid if sign > 0]
            if positive:
                selected.add((axis, max(positive)))
    return sorted({BASE_POINT if a != "size" and s == 1. else (a, s) for a, s in selected})


def edge_estimate(values):
    m, r = edge_interval(values)
    return f"{m:.3g}±{r:.2g}"


def elasticity(numerator, base):
    ratio = fw.paired_edge_ratio(numerator, base)
    if ratio is None:
        return "unresolved (base includes zero)"
    point, lo, hi = ratio
    return f"{point:.3g} [{lo:.3g},{hi:.3g}]"


def capacity_cell(env, refined, stable):
    b = DEFAULT_TERMS.base_lots
    baseline = late_rates(refined[BASE_POINT])
    ceiling = capacity_ceiling(env)
    trials = [np.zeros_like(baseline)]
    for n in range(1, ceiling + 1):
        trials.append(baseline if n == b else late_rates(refined["size", n]))
    curves = fw.lot_capacity(lambda n: np.mean(trials[n]), range(ceiling + 1), env.grid.lot)
    g = env.grid.lot * env.half_spread / env.decision
    changes = [hi - lo for lo, hi in zip(trials, trials[1:])]
    secants = ", ".join(edge_estimate(x / g) for x in changes)
    # A larger base than the saturation point sends exactly the same orders.
    change_at = lambda n: changes[n-1] if 1 <= n <= ceiling else np.zeros_like(baseline)
    left = elasticity(b * change_at(b), baseline)
    right = elasticity(b * change_at(b + 1), baseline)
    def consistent(n):
        return n < 1 or stable(BASE_POINT if n == b else ("size", min(ceiling, n)))
    if not all(consistent(n) for n in (b - 1, b)):
        left += " · long-run value unresolved across windows"
    if not all(consistent(n) for n in (b, b + 1)):
        right += " · long-run value unresolved across windows"
    maximizers = ",".join(str(x) for x in curves["maximizers"])
    return (f"Base-clip L/R elasticity {left} / {right} · increments per g₀ from 0 to "
            f"{ceiling} lots {secants} · maximizing measured base {maximizers} lots · "
            f"exact zero marginal above {ceiling} lots")


def intervention_table(env, mode, short, longer):
    if set(short) != set(initial_interventions(env)) or set(longer) != set(refined_interventions(short)):
        raise ValueError("incomplete E04 physical intervention panel")
    baseline = late_rates(longer[BASE_POINT])
    g = env.grid.lot * env.half_spread / env.decision
    merged = {**short, **longer}
    def stable(point):
        rows = np.asarray(merged[point])
        if interval_sign(rows[:, 2] - rows[:, 1]):
            return False
        if point in short and point in longer:
            m1, r1 = edge_interval(late_rates(short[point]))
            m2, r2 = edge_interval(late_rates(longer[point]))
            if abs(m1 - m2) > math.hypot(r1, r2):
                return False
        return True

    def firm_sign(point):
        return interval_sign(late_rates(merged[point])) if stable(point) else 0

    result = {"Capacity": capacity_cell(env, longer, stable)}
    for axis, label in SENSITIVITIES.items():
        narrow_lo, narrow_hi = (late_rates(longer[axis, s]) for s in (.875, 1.125))
        wide_lo, wide_hi = (late_rates(longer[axis, s]) for s in (.75, 1.25))
        narrow = (narrow_hi - narrow_lo) / .25
        wide = (wide_hi - wide_lo) / .5
        value = (f"E {elasticity(narrow, baseline)} · narrow/wide slopes per g₀ "
                 f"{edge_estimate(narrow/g)} / {edge_estimate(wide/g)}")
        left, right = (baseline - narrow_lo) / .125, (narrow_hi - baseline) / .125
        if interval_sign(left - right) or interval_sign(wide - narrow):
            value += f" · L/R {edge_estimate(left/g)} / {edge_estimate(right/g)}"
        if not all(stable(point) for point in (BASE_POINT, *((axis, s) for s in LOCAL_SCALES))):
            value += " · long-run slopes and elasticity unresolved across windows/cohorts"
        grid = sorted((s, firm_sign((a, s))) for a, s in merged if a in ("base", axis))
        reliable = [(s, sign) for s, sign in grid if sign]
        factor = env.decision if axis == "interval" else 1.
        units = " s" if axis == "interval" else " × base"
        def bracket(lo, hi):
            return f"[{lo*factor:g},{hi*factor:g}]"
        def marked_bracket(lo, hi):
            endpoints = [BASE_POINT if s == 1. else (axis, s) for s in (lo, hi)]
            flag = "" if all(key in longer for key in endpoints) else " (short-window endpoint)"
            return bracket(lo, hi) + flag
        changes = [marked_bracket(lo, hi) for (lo, a), (hi, b) in zip(reliable, reliable[1:]) if a != b]
        value += (" · opposite edge signs " + ", ".join(changes) if changes else
                  " · crossing unresolved over " + bracket(grid[0][0], grid[-1][0])) + units
        if axis == "interval":
            positives = [scale * env.decision for scale, sign in reliable
                         if sign > 0 and (BASE_POINT if scale == 1. else (axis, scale)) in longer]
            if positives:
                last = max(positives)
                group = "ms" if last < .1 else "s" if last <= 10 else "min"
                result["Latency class"] = f"at least {last:g} s ({group}) · upper bound unresolved"
            else:
                result["Latency class"] = "positive edge unresolved on " + bracket(grid[0][0], grid[-1][0]) + units
        if axis == "fee" and mode == "taker":
            ceiling = no_take_above(env)
            if ceiling is not None:
                for (a, s), windows in merged.items():
                    if a in ("fee", "base") and s > ceiling and np.any(np.asarray(windows) != 0.):
                        raise ArithmeticError("eligible taker on a structurally inactive book")
                value += f" · zero edge for scale above sᵢ, sᵢ≈{ceiling:.8g} (§8)"
        result[label] = value
    if mode == "taker" and no_take_above(env) is not None and no_take_above(env) < 1.:
        result["Latency class"] = "none · baseline fees preclude a first IOC at every interval"
        result["Capacity"] = (f"zero marginal on every base size, including the first {capacity_ceiling(env)} "
                              "positive integer clips · elasticity undefined at zero edge")
        for axis in ("volatility", "toxicity", "flow", "interval"):
            result[SENSITIVITIES[axis]] = "zero edge throughout this intervention · slope 0, elasticity undefined"
        _, _, tested = result["Fee sensitivity"].partition(" · ")
        result["Fee sensitivity"] = "local slope 0, elasticity undefined at zero edge · " + tested
    return result


@lru_cache(maxsize=24)
def cached_supplement(env, mode, actual_policy):
    short = {point: intervention_windows(env, mode, actual_policy, point, False)
             for point in initial_interventions(env)}
    longer = {point: intervention_windows(env, mode, actual_policy, point, True)
              for point in refined_interventions(short)}
    cells = intervention_table(env, mode, short, longer)
    cells.update({"Time per event": "≤2 mode-order evaluations, ≤2 submitted tickets",
                  "Memory": "1 confirmed lot balance, ≤2 outstanding tickets, no price history",
                  "Offline cost": "4 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return cached_supplement(env, mode, actual_policy)


CASH = ("spread", "fees", "fair_value_basis", "fill_mark", "inventory_mark", "funding",
        "rewards", "messages", "liquidation_penalty", "transfer_cost", "transit_mark")
COLUMNS = ("time", "q", "mark", "gain", "reserved_buy", "reserved_sell", "reported_orders",
           "basis", "dislocation", "tier", "at_cutoff", "cutoff_q", "cutoff_basis", "stopped",
           "integrated_q2", "basis_cash") + CASH
COL = {key: j for j,key in enumerate(COLUMNS)}
OPENING = ("fresh account",)


def physical_options(env):
    options = dict(wallet=False, depth_levels=2, path_cap=100000000)
    if env.name == "Common":
        options.update(books=tuple(fw.PORTFOLIO_BOOKS),funded_books=("P1",),observed_books=("P1",),
                       book_law="preset")
    return options


def physical_call(env, mode, policy, horizon, seed, **sampling):
    options = physical_options(env)
    if env.name == "Common":
        return fw.portfolio_path(env,mode,policy,horizon,seed,**options,**sampling)
    return fw.preset_path(env,"perpetual",mode,policy,horizon,seed,**options,**sampling)


def inventory_trace(env,mode,policy,horizon,seed,*,sample_interval=None):
    """Time, signed queues, marked cash channels and actual residence on a single physical path."""
    step = env.decision if sample_interval is None else sample_interval
    cap = min(DEFAULT_TERMS.cap_lots,env.grid.lot_count(env.size_benchmark))
    count = round(horizon/step)
    if not math.isclose(count*step,horizon):
        raise ValueError("the trace must end on its sampling clock")
    row_count = 0
    cash_scale = env.half_spread*env.grid.lot
    rows = np.zeros((count+1,len(COLUMNS)+2*cap+1))
    def capture(t, view):
        nonlocal row_count
        if abs(t - step*row_count) > 1e-8:
            raise ArithmeticError("physical trace skipped a measurement boundary")
        book = view["books"]["P1"]
        q = book["q"]
        holds = book["holds"]
        reserved = tuple(sum(item[2] for item in holds if item[1].side==side) for side in (1,-1))
        timestamp,left_q,basis,stopped = view["funding_eligibility"]["P1"] or (0.,0.,0.,False)
        if abs(timestamp-t) > 1e-8:
            raise ArithmeticError("eligibility coordinates are from another cutoff")
        loads = np.zeros(2*cap+1)
        for size, seconds in view["inventory_seconds"]["P1"].items():
            lots = round(size/env.grid.lot)
            if abs(lots)>cap or abs(size-lots*env.grid.lot)>1e-9 or seconds<0.:
                raise ArithmeticError("physical position outside the declared whole-lot grid")
            loads[lots+cap] = seconds
        if abs(loads.sum()-t)>1e-8*max(t,1.):
            raise ArithmeticError("missing inventory residence")
        rows[row_count] = (t,q,book["mark"],view["gain"],*reserved,len(book["private_known_orders"]),
                           book["sign"]["basis"],book["sign"]["dislocation"],
                           int(book["previous_volume"]>=16*env.grid.lot),timestamp,left_q,basis,stopped,
                           book["integrated_q2"],book["inventory_basis_mark"],
                           *(view["channels"].get(k,0.) for k in CASH),*loads)
        row_count += 1
    outcome = physical_call(env,mode,policy,horizon,seed,evaluator=capture,sample_interval=step,
                            sample_fields=("gain","channels","books","funding_eligibility","inventory_seconds"))
    if row_count!=count+1 or abs(math.fsum(outcome["channels"].values())-outcome["gain"])>1e-8*max(1.,cash_scale):
        raise ArithmeticError("physical profile missed the terminal account ledger")
    return rows


def capital_for_lots(e, cap):
    z = cap*e.grid.lot
    return fw.position_capital("perpetual", -z,z,e.capital_mark,e.initial_margin)


def fresh_phase(view):
    account = view["books"]["P1"]
    if account["q"] or account["holds"] or view["gain"]:
        raise ValueError("a fixed start needs an empty funded inventory account")
    return 0


def inventory_states(e, rows, *, split):
    """Projection coordinates include true inventory and the marked basis. Private and public queue
    state continue to affect actual execution within observed transitions."""
    return [(float(row[COL["q"]]),
             *(int(row[COL["reported_orders"]] > 0) if k == "report" else int(row[COL[k]])
               for k in split)) for row in rows]


def observations_on_grid(rows, step):
    sampling = rows[1,0] - rows[0,0]
    stride = round(step/sampling)
    if stride < 1 or not math.isclose(stride*sampling,step) or (len(rows)-1) % stride:
        raise ValueError("physical history and requested grid must share complete boundaries")
    return rows[::stride]


def fitted_weights(env, sheets, states, *, opening_step=None):
    """Match two predictable-exposure moments at each source, preserving destination masses."""
    speed,_ = fw.isolated_spot_moments(env)
    ids = {key:i for i,key in enumerate(states)}
    moments,src,dst,lengths=[],[],[],[]
    for rows,keys in sheets:
        G = np.diff(rows[:,COL["inventory_mark"]]-rows[:,COL["basis_cash"]])
        V = speed*np.diff(rows[:,COL["integrated_q2"]])
        moments.append(np.column_stack((G,G*G-V)))
        src.extend(ids[key] for key in keys[:-1])
        dst.extend(ids[key] for key in keys[1:])
        lengths.append(len(G))
    F = np.vstack(moments)
    src,dst = np.asarray(src),np.asarray(dst)
    start_constraints = None
    if opening_step is not None:
        # These samples share the true flat account at time zero. There is a
        # distinct moment for every signed holding in a step. At the outer
        # tilts a single sample can dominate a raw cash or exposure transform.
        n = min(DEFAULT_TERMS.cap_lots,env.grid.lot_count(env.size_benchmark))
        theta = np.array([-.15,-.075,.075,.15]) / (
            env.half_spread*env.grid.lot*math.sqrt(opening_step/env.decision))
        _,psi = fw.isolated_spot_moments(env,np.outer(env.grid.lot*np.arange(-n,n+1),theta))
        start_rows = [rows[:2] for rows,keys in sheets if keys[0] == OPENING]
        difference = np.stack([points[1]-points[0] for points in start_rows])
        G = difference[:,COL["inventory_mark"]]-difference[:,COL["basis_cash"]]
        residence = difference[:,len(COLUMNS):]
        if not np.allclose(residence.sum(axis=1),opening_step,rtol=0.,atol=1.e-9):
            raise ArithmeticError("first-block holding seconds do not cover the tilt clock")
        start_constraints = np.expm1(np.outer(G,theta)-np.einsum("ij,jk->ik",residence,psi))
    weights = np.ones(len(src))
    evidence = []
    for i,key in enumerate(states):
        keep = src==i
        controls = F[keep]
        if key == OPENING and start_constraints is not None:
            controls = np.column_stack((controls,start_constraints))
        w,err = fw.balance_exposure(controls,dst[keep])
        weights[keep] = w
        evidence.append((key,len(w),float(w.sum()**2/np.sum(w*w)),err))
    return np.split(weights,np.cumsum(lengths)[:-1]), evidence


def periodic_inventory_law(env, records, openings, *, stride=12, split=("basis","dislocation"),
                           width=.25, calibrate=False):
    B = env.decision * stride
    steps = round(env.funding_period/B)
    fee_steps = round(env.reward_period/B)
    if not (math.isclose(steps*B,env.funding_period) and math.isclose(fee_steps*B,env.reward_period)
            and steps%fee_steps == 0):
        raise ValueError("incommensurate funding, tier or reward clock")
    account = env.name=="Common"
    cutoff_law = "reward" if account and fee_steps>1 else "ordinary"
    kinds = ("ordinary","reward","funding") if cutoff_law=="reward" else ("ordinary","funding")
    sampled = []
    states = set()
    for history in records:
        rows = observations_on_grid(history,B)
        keys = [OPENING,*inventory_states(env,rows[1:],split=split)]
        states.update(keys[1:])
        sampled.append((rows,keys))
    opening_data = []
    for data in openings:
        if data[-1,0] != B:
            raise ValueError("wrong opening horizon")
        dst = inventory_states(env, data[-1:], split=split)[0]
        if dst not in states:
            raise ValueError(("fresh route reaches unseen operating phase",dst))
        opening_data.append((data[[0,-1]],[OPENING,dst]))
    states = (OPENING,*sorted(states))
    grids = {kind:fw.SampledPolicyGrid(states,[0. if s==OPENING else s[0] for s in states],
                                      CASH,B,cash_bin=width*env.grid.lot*env.half_spread,
                                      price_bin=width*env.half_spread,max_groups=300000) for kind in kinds}
    sheets = sampled + opening_data
    if calibrate:
        weights, report = fitted_weights(env,sheets,states,opening_step=B)
    else:
        weights, report = [None]*len(sheets), []
    f = CASH.index("funding")
    nstart=len(records)
    for n,(rows,keys) in enumerate(sheets):
        channel = np.diff(rows[:,COL[CASH[0]]:COL[CASH[-1]]+1],axis=0)
        move = np.diff(rows[:,COL["mark"]])
        for j,(src,dst,accrued,px) in enumerate(zip(keys,keys[1:],channel,move),start=1):
            w = 1. if weights[n] is None else weights[n][j-1]
            left=rows[j]
            due = 0. if left[COL["stopped"]] else env.funding_cash(left[COL["cutoff_q"]],left[COL["cutoff_basis"]])
            expected = due if j % steps == 0 else 0.
            if not math.isclose(accrued[f],expected,rel_tol=1e-10,abs_tol=1e-11):
                raise ArithmeticError("actual funding differs from the pre-settlement signed balance")
            base = accrued.copy()
            base[f] = 0.
            kind = cutoff_law if j%fee_steps==0 else "ordinary"
            grids[kind].add(src,dst,base,px,weight=w)
            if n<nstart and (kind==cutoff_law or not account):
                # With operating credit this hypothetical cash payment affects
                # neither orders, constraints nor subsequent market dynamics.
                settled = base.copy()
                settled[f] = due
                grids["funding"].add(src,dst,settled,px,weight=w)
    for key,grid in grids.items():
        if not grid.counts[0]:
            # Only the ordinary clock can be visited at the fresh initial state.
            grid.add(OPENING,states[1],np.zeros(len(CASH)),0.)
        absent=[s for s,n in zip(states,grid.counts) if not n]
        if absent:
            raise ValueError((key,"observed destination lacks a source sample",absent))
    kernels = {name:g.compile()[0] for name,g in grids.items()}
    schedule = []
    for i in range(steps):
        kind = ("funding" if (i+1)%steps==0 else cutoff_law if (i+1)%fee_steps==0 else "ordinary")
        if schedule and schedule[-1][0]==kind:
            schedule[-1]=(kind,schedule[-1][1]+1)
        else:
            schedule.append((kind,1))
    return fw.PeriodicKernel(kernels,schedule),dict(states=states,calibration=report,minimum_counts={k:int(min(g.counts[1:])) for k,g in grids.items()})


def measured_cycles(env, records, capital, *, calibrate=False):
    """From two complete funding periods per path, keep distinct first and continuing cash laws."""
    states=("fresh","operating")
    grid=fw.SampledPolicyGrid(states,(0.,0.),CASH,env.funding_period,
            cash_bin=.05*env.half_spread*env.grid.lot,price_bin=.05*env.half_spread)
    observations = []
    sheets = [(observations_on_grid(rows,env.funding_period),("fresh","operating","operating"))
              for rows in records]
    if not all(len(points)==3 for points,_ in sheets):
        raise ValueError("the coarse estimator takes two full physical cycles per path")
    weights = fitted_weights(env,sheets,states)[0] if calibrate else [np.ones(2) for _ in sheets]
    for (endpoints,keys),pair_weights in zip(sheets,weights):
        channels=np.diff(endpoints[:,COL[CASH[0]]:COL[CASH[-1]]+1],axis=0)
        moves=np.diff(endpoints[:,COL["mark"]])
        observations.append(channels.sum(axis=1))
        for src,paid,move,w in zip(states,channels,moves,pair_weights):
            grid.add(src,"operating",paid,move,weight=w)
    if calibrate:
        # The weights depend on both estimated exposure moments. Delete both
        # hours of a path and re-solve to measure that extra dependence.
        sample = np.asarray(observations)
        speed,_ = fw.isolated_spot_moments(env)
        controls = []
        for endpoints,_ in sheets:
            G = np.diff(endpoints[:,COL["inventory_mark"]] - endpoints[:,COL["basis_cash"]])
            V = speed*np.diff(endpoints[:,COL["integrated_q2"]])
            controls.append(np.column_stack((G,G*G-V)))
        controls = np.stack(controls)
        replicates = {d: [] for d in (1,30)}
        indices = np.arange(len(sample))
        for omit in indices:
            keep = indices != omit
            cumulants = []
            for i in range(2):
                y = sample[keep,i]
                w,_ = fw.balance_exposure(controls[keep,i],np.zeros(len(y),dtype=int))
                w /= w.sum()
                mu = np.sum(w*y)
                centered = y-mu
                variance = np.sum(w*centered**2)
                cumulants.append(np.array([mu,variance,np.sum(w*centered**3),
                                           np.sum(w*centered**4)-3*variance**2]))
            for day,values in replicates.items():
                hours = round(day*86400/env.funding_period)
                values.append((cumulants[0]+(hours-1)*cumulants[1])/capital**np.arange(1,5))
        bounds = {}
        for day,rep in replicates.items():
            centered = rep-np.mean(rep,axis=0)
            bounds[day] = 6*np.sqrt((len(rep)-1)*np.sum(centered**2,axis=0)/len(rep))
        return grid.compile()[0], bounds
    def precision(x):
        n=len(x)
        z=x-np.mean(x)
        variance, third = np.mean(z*z), np.mean(z**3)
        influence=np.column_stack((z,z*z,z**3-3*variance*z,z**4-6*variance*z*z-4*third*z))
        remainder = np.array([0.,variance,3*variance**1.5,9*variance**2])/math.sqrt(n)
        return (np.std(influence,axis=0,ddof=1)+remainder)/math.sqrt(n)
    first,steady=(precision(x) for x in np.asarray(observations).T)
    uncertainty={d:6*(first+(round(d*86400/env.funding_period)-1)*steady)/capital**np.arange(1,5)
                 for d in (1,30)}
    return grid.compile()[0], uncertainty


def actual_relaxation_fit(env,mode,algorithm,horizon,seed,draws=96):
    """Sample physical endpoint pairs uniformly across eligible decision phases.

    With operating credit the hour-specific funded mark is the only cash term
    affected by relocating its settlement; average its conditional contribution
    over the complete funding orbit without moving orders or inventory.
    """
    phase_count = round(env.reward_period/env.decision) if env.name=="Common" else 1
    steps = round(env.funding_period/env.decision)
    if steps % phase_count:
        raise ValueError("indivisible funding comparison")
    orbit=steps//phase_count
    count=phase_count*math.ceil(draws/phase_count)
    dy,dx=[],[]
    for i in range(count):
        start = (120+(i%phase_count))*env.decision
        end=start+horizon
        boundary={}
        contributions=[]
        def observe(t,v):
            if t==start or t==end:
                boundary[t]=v["gain"] - v["channels"].get("funding",0.),v["marks"]["P1"]
            if start<t<=end and math.isclose((t/env.decision)/phase_count,round(t/env.decision/phase_count),abs_tol=1e-10):
                due,q,b,stopped=v["funding_eligibility"]["P1"]
                if not math.isclose(t,due):
                    raise ArithmeticError("wrong cutoff in joint convexity sample")
                if not stopped: contributions.append(env.funding_cash(q,b))
        physical_call(env,mode,algorithm,end,seed+i,evaluator=observe,sample_interval=env.decision,
                      sample_fields=("gain","channels","funding_eligibility","marks"))
        y,x=boundary[start]
        Y,X=boundary[end]
        dy.append(Y-y+math.fsum(contributions)/orbit)
        dx.append(X-x)
    return fw.fit_convexity(fw.PathSample(np.array(dy),np.array(dx),None))


class InventorySizeProfile:
    """The physical funding calendar and a within-calendar phase projection of E04."""
    def __init__(self,env,mode,policy):
        self.env,self.mode,self.policy=env,mode,policy
        self.cap_lots=min(DEFAULT_TERMS.cap_lots,env.grid.lot_count(env.size_benchmark))
        self.capital=capital_for_lots(env,self.cap_lots)
        self.options={}
        self.bounds={}
        self.fine=None
        self.diagnostics={}
        # The only inactive ordinary case is established over all attainable
        # published books while E04 is flat, before this fixed cash reduction.
        self.inactive=(env.name=="Calm small-tick" and mode=="taker")
        if self.inactive:
            if env.dislocation+env.grid.tick/2 >= (1+DEFAULT_TERMS.band_ratio)*env.half_spread+env.taker_fee:
                raise ValueError("Calm taker needs a new projection at these inputs")
            self.options.update(tail={"lower":"bounded","upper":"bounded","constant_wealth_path":True,
                    "basis":"no qualifying touch at any publication; no tickets, cash changes or exposure"},
                    convexity_at=lambda h:dict(status="exact",beta=0.,gamma=0.))

    @staticmethod
    def refined(env, mode):
        return (env.name == "Toxic flow"
                or (env.name == "Slow block" and mode == "maker")
                or (env.name == "Funding carry" and mode in ("maker", "mixed"))
                or (env.name == "Rebate venue" and mode == "maker"))

    @staticmethod
    def extra_hours_only(env, mode):
        # Resolution of the independent hourly comparison can require
        # additional paths even when the short-step fit is stable.
        return ((env.name == "Funding carry" and mode == "taker")
                or (env.name == "Calm small-tick" and mode in ("maker", "mixed")))

    def load_histories(self,env,mode,policy,physical_batch=None,*,coarse=False):
        H = env.funding_period
        records = [inventory_trace(env,mode,policy,2*H,s) for s in range(804001,804017)]
        if self.refined(env, mode) or (coarse and self.extra_hours_only(env,mode)):
            seeds = range(10004000,10004128)
            step = 12*env.decision
            if physical_batch is None:
                extra = (inventory_trace(env,mode,policy,2*H,s,sample_interval=step) for s in seeds)
            else:
                extra = physical_batch(inventory_trace,env,mode,policy,2*H,seeds,sample_interval=step)
            records.extend(extra)
        return records

    def openings(self,env,mode,policy,stride,physical_batch=None):
        B = stride*env.decision
        opening = [inventory_trace(env,mode,policy,B,s)[[0,-1]] for s in range(905800,905928)]
        # Increase only the flat initial row. On Slow maker, 272 starts
        # overstate the dispersion of gains in the first twelve decisions.
        if env.name == "Toxic flow":
            seeds = (*range(11004000,11006048),*range(18000000,18016384))
        elif env.name == "Slow block" and mode == "maker":
            seeds = range(28400000,28416384)
        else:
            return opening
        if physical_batch is None:
            extra = (inventory_trace(env,mode,policy,B,s,sample_interval=B) for s in seeds)
        else:
            extra = physical_batch(inventory_trace,env,mode,policy,B,seeds,sample_interval=B)
        opening.extend(extra)
        return opening

    def fitted(self,env,mode,policy,records,physical_batch=None):
        stride=12
        opening=self.openings(env,mode,policy,stride,physical_batch)
        split = ("basis","dislocation","report") if self.refined(env,mode) else ("basis","dislocation")
        if env.name=="Rebate venue" and mode=="maker":
            split = ("basis","dislocation","reported_orders")
        fine,detail=periodic_inventory_law(env,records,opening,stride=stride,split=split,
                                           calibrate=env.name=="Toxic flow")
        stats=fine.operating_statistics(0)
        rates=stats["cumulants"]
        radius=.55/math.sqrt(rates[1]*env.funding_period)
        contour=fw.check_cauchy_derivatives(fine,(radius,1.4*radius),nodes=32)
        detail["cauchy_error"]=float(np.max(abs((np.asarray(contour)-rates)/rates)))
        detail["edge"]=float(rates[0])
        detail["sharpe"]=float(rates[0]/math.sqrt(rates[1]))
        detail["rates"]=tuple(rates)
        self.diagnostics.update(detail)
        # Each last whole hour is a separate, physically run operating cycle.
        # Calendar residence is read from the actual inventory clock even when
        # the position flips twice before the next reported grid boundary.
        n=round(env.funding_period/env.decision)
        holdings=np.sum([r[-1,len(COLUMNS):]-r[len(r)//2,len(COLUMNS):] for r in records],axis=0)
        occup=holdings/holdings.sum()
        positions=np.arange(-self.cap_lots,self.cap_lots+1)*env.grid.lot
        gains=np.concatenate([np.diff(r[n:,COL["gain"]]) for r in records if len(r)==2*n+1])
        dx=np.concatenate([np.diff(r[n:,COL["mark"]]) for r in records if len(r)==2*n+1])
        fits={env.decision:fw.fit_convexity(fw.PathSample(gains,dx,None))}
        def regression(h):
            if h not in fits: fits[h]=actual_relaxation_fit(env,mode,policy,h,9327500)
            return fits[h]
        # Refine the day-one inversions whose loss mass can be resolved
        # directly. The farther tails use finite log-probability bounds.
        refine_loss = ((env.name == "Slow block" and mode in ("maker","mixed"))
                       or (env.name == "Jump-prone" and mode == "maker"))
        self.options.update(calendar_inventory=dict(zip(positions,occup)),
                      inventory_extrema=self.cap_lots*env.grid.lot,convexity_at=regression,
                      tail=dict(lower="exponential (all finite tilts)",upper="exponential (all finite tilts)",
                                basis="bounded positions and messages; finite marked move per external jump; an exposed position can survive to the horizon"),
                      roi_options={1:dict(max_fourier_bins=131072 if refine_loss else 2048),
                                   30:dict(max_fourier_bins=2048)})
        return fine

    def fit_pair(self,env,mode,policy,*,physical_batch=None):
        records = self.load_histories(env,mode,policy,physical_batch,coarse=True)
        coarse_records = records[:16] if env.name=="Rebate venue" and mode=="maker" else records
        fine_records = records[:16] if self.extra_hours_only(env,mode) else records
        coarse,uncertainty = measured_cycles(env,coarse_records,self.capital,calibrate=env.name=="Toxic flow")
        self.bounds.update(uncertainty)
        return coarse,self.fitted(env,mode,policy,fine_records,physical_batch)

    def _fine(self,env,mode,policy):
        return self.fitted(env,mode,policy,self.load_histories(env,mode,policy))

    def profile(self,*,catalogue_only=False):
        if self.inactive:
            model=fw.InactivePerpetualAccount(self.env.decision)
            kernel=fw.compile_policy(model,(0,),self.env,self.mode,self.policy)
        else:
            if self.fine is None:
                self.fine=self._fine(self.env,self.mode,self.policy)
            kernel=self.fine
        self.kernel = kernel
        return fw.policy_profile(kernel,self.env.decision,self.capital,initial=0,catalogue_only=catalogue_only,**self.options)

    def experiment(self):
        env=self.env
        def trial(horizon,seed):
            scale=env.grid.lot*env.half_spread*math.sqrt(horizon/env.decision)
            return dict(initial=0,starting_state="initial empty flat P1 account with no previous orders or fees",
                        horizon_seconds=horizon,paths=16,seed=seed,tilts=tuple(v/scale for v in (-.15,-.075,.075,.15)),
                        cash_unit="settlement currency",tilt_unit="1/settlement currency")
        if self.inactive:
            return dict(kind="finite",model=fw.InactivePerpetualAccount(env.decision),states=(0,),initial=0,
                        capital=self.capital,profile_options=self.options,trial=trial(4*env.decision,5105000))
        def fine_trial(horizon, seed):
            experiment = trial(horizon, seed)
            # Early exposure to the outer signed jump tilts makes the
            # first-block wealth transform highly concentrated in a few paths.
            if horizon == 12 * env.decision:
                if env.name == "Toxic flow":
                    experiment["paths"] = 2048
                elif env.name == "Slow block" and self.mode == "maker":
                    experiment.update(paths=1024, seed=28600000)
            return dict(experiment, start_seconds=0., start_step=0, phase_source="evaluator",
                        phase=fresh_phase, initial_states=[0])
        clocks=("funding_period","reward_period","tier_period") if env.name=="Common" else ("funding_period",)
        cycle_trial = trial(env.funding_period, 9102300)
        if env.name == "Toxic flow" and self.mode == "mixed":
            # The calibrated outer transform has Var/mean² ≈ 28.04. At
            # least 253 draws are needed for 3 SE to fall below its mean.
            cycle_trial.update(paths=256, seed=13000000)
        return dict(kind="projection",initial=0,capital=self.capital,fit_pair=self.fit_pair,
                    fit=lambda e,m,p:self.fit_pair(e,m,p)[0],
                    physical=dict(engine="portfolio" if env.name=="Common" else "preset",product="perpetual",
                                  options=physical_options(env), initial_phase=fresh_phase),
                    trial=cycle_trial,profile_clock="periodic",profile_options=self.options,
                    periodic=dict(fit=self._fine,initial=0,initial_phase=fresh_phase,clock_fields=clocks,
                        roi_cumulant_bounds=self.bounds,
                        relation="Whole cash cycles versus shorter signed-inventory and reference-basis transitions across the same settlement calendar.",
                        intracycle_evidence="Actual residence seconds at each whole-lot position, eligible left-limit funding and dated joint cash/price regressions.",
                        trials=[fine_trial(12*env.decision,9132900),fine_trial(env.funding_period,9129500)]))


def ordinary_taker_bound(env):
    """Sufficient edge in currency/second with a fully refreshed, isolated wide-dislocation book."""
    if (env.batch_interval or env.name == "Common" or env.observation_delay != env.decision/4
            or env.effect_delay != env.decision/4 or env.snapshot_interval != env.decision/4
            or DEFAULT_TERMS != SizeTerms(2,.5,3,.5)
            or env.grid.lot_count(env.size_benchmark) < 3
            or env.grid.minimum_notional or env.grid.minimum_size > env.grid.lot
            or env.size_at_depth <= abs(env.depth_imbalance) or env.max_orders < 1
            or env.max_messages < 1 or env.message_window > env.decision):
        raise ValueError("bound requires E04's three-lot continuous isolated taker on quarter clocks")
    h = env.decision / 2
    w, lot = env.half_spread, env.grid.lot
    margin = abs(env.dislocation) - 2*w - env.grid.tick/2 - env.taker_fee
    room = margin - 1.5*w
    if room <= 0:
        raise ValueError("the wide-dislocation sufficient condition is inapplicable")
    variance = h * fw.isolated_spot_moments(env)[0]
    flip = env.reference_laws()["dislocation_flip"]
    two_signs = -math.expm1(-4*flip*h)/4
    per_lot = margin * (two_signs - variance/room**2) - 3*(w/2 + math.sqrt(variance))
    worst_funding = 3 * lot * env.capital_mark * env.funding_cap / env.funding_period
    return (lot*per_lot - env.new_cost) / env.decision - worst_funding


def ordinary_taker_claim():
    def market(point):
        env = fw.market_preset(point["preset"])
        return replace(env,dislocation=point["dislocation_ratio"]*env.half_spread)

    def reference(point):
        env = market(point)
        w = env.half_spread
        h = env.decision / 2
        # Opposite sign after the first Poisson interval, even flips in the second.
        count = env.reference_laws()["dislocation_flip"] * h
        mass = [math.exp(-count)*count**n/math.factorial(n) for n in range(30)]
        opportunity = sum(mass[1::2]) * sum(mass[::2])
        informed = sum(p*env.informed_chance(k) for k,p in env.size_law)
        hazard = 2 * env.hit_intercept * math.exp(env.kappa*w) * informed
        variance = h * (env.sigma**2 + env.news_rate*env.news_move**2 + hazard*env.informed_move**2)
        reach = env.dislocation - 3.5*w - env.grid.tick/2 - env.taker_fee
        good = env.dislocation - 2*w - env.grid.tick/2 - env.taker_fee
        marginal = good * (opportunity - variance/reach**2) - 3*(w/2 + math.sqrt(variance))
        return ((env.grid.lot*marginal - env.new_cost) / env.decision
                - 3*env.grid.lot*env.capital_mark*env.funding_cap/env.funding_period)

    return {"wide-dislocation-edge-bound": dict(formula=lambda p: ordinary_taker_bound(market(p)),
            reference=reference, points=[dict(preset=name,dislocation_ratio=d) for name,d in
            (("Large-tick",32),("Funding carry",80),("Rebate venue",55))])}


def verification_cases():
    evaluations = {m: {} for m in fw.MODE_NAMES}
    for mode, cases in evaluations.items():
        for name, env in fw.profile_markets().items():
            experiment = InventorySizeProfile(env,mode,policy).experiment()
            cases[name] = {**experiment, "supplement": supplemental_cells}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims={**sizing_claims(), **size_competition_claims(),
                                                **persistent_flow_claim(), **size_service_cumulants_claim(), **ordinary_taker_claim()})


def evaluate_inventory_case(job):
    mode, name, task = job
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, cached_supplement(env, mode, policy)
    case = InventorySizeProfile(env,mode,policy)
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel,value)
    return mode, name, value


def main():
    import argparse
    import json
    import multiprocessing
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--common", action="store_true", help="print the three Common headlines")
    commands.add_argument("--profile", action="store_true", help="print the three complete profiles")
    parser.add_argument("--workers", type=int, choices=range(1,9),
                        default=min(8,max(1,int(os.environ.get("DEX_CHECK_WORKERS","4")))))
    args = parser.parse_args()
    names = ("Common",) if args.common else tuple(fw.profile_markets())
    # Fit and interventions run on disjoint market histories. Schedule
    # long fits first and use spare workers for intervention panels.
    tasks = ("headline",) if args.common else ("core", "interventions")
    jobs = [(mode,name,task) for task in tasks for name in names for mode in fw.MODE_NAMES]
    jobs.sort(key=lambda job: job[1] != "Toxic flow")
    if args.workers == 1:
        rows = list(map(evaluate_inventory_case,jobs))
    else:
        for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS",
                    "VECLIB_MAXIMUM_THREADS","BLIS_NUM_THREADS"):
            os.environ[key] = "1"
        with multiprocessing.get_context("spawn").Pool(min(len(jobs),args.workers)) as pool:
            rows = pool.map(evaluate_inventory_case,jobs,chunksize=1)
    if args.common:
        print(json.dumps({mode:value for mode,_,value in rows},allow_nan=False))
    else:
        cells = {m:{} for m in fw.MODE_NAMES}
        for mode,name,value in rows:
            table = cells[mode].setdefault(name, {})
            if table.keys() & value.keys():
                raise ValueError("overlapping profile results")
            table.update(value)
        print(fw.render_profiles(profile_definitions(),cells,{}))


if __name__ == "__main__":
    main()
