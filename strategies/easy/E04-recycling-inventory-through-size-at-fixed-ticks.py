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
    """Tilt both lot counts without moving either reservation price."""
    def quantities(i, cap, _):
        tilt = i * _ratio(terms.feedback)
        return tuple(min(cap - side*i, max(0, (terms.base_lots - side*tilt) // 1))
                     for side in (1, -1))
    return fw.fixed_band_orders(state, env, mode, terms.cap_lots, terms.band_ratio, quantities)


def policy(state, env, mode, *, terms=DEFAULT_TERMS):
    """Route all live tickets to the funded P1 perpetual in a portfolio."""
    if isinstance(state, fw.PortfolioObservation):
        view = state.decision_book("P1")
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
        if point["base"] == 2:
            weights = (r*r*(1-r),(1-r)**2,r*(1-r),r*r)
            mass = [v/sum(weights) for v in weights]
            holding = sum(i*p for i,p in enumerate(mass))
            tickets = 2-mass[3]
            mean_square = sum(i*i*p for i,p in enumerate(mass))
        else:
            m = min(3,point["base"])
            holding = m/(2-r)
            tickets = (3-2*r)/(2-r)
            mean_square = m*holding
        volume = 2*(1-r)*holding
        net = math.ceil(w/2+f)-f
        results = (net*volume-j*holding-c*tickets,volume,tickets,mean_square)
        return results[point["metric"]]

    @lru_cache(None)
    def sweep(base, r, w, jump, fee, cost):
        quote = partial(policy, terms=SizeTerms(base_lots=base))
        return fw.inventory_full_sweep(quote, r, w, jump, fee, cost)

    def reference(point):
        args = (point[key] for key in ("p","w","jump","fee","cost"))
        return sweep(point["base"], *args)[point["metric"]]

    return {"persistent-full-sweep":dict(formula=formula,reference=reference,
            points=[dict(p=r,w=w,jump=j,fee=f,cost=c,metric=k,base=b)
                    for b in (1,2,3,6) for r in (.15,.5,.85) for k in range(4)
                    for w,j,f,c in ((4.,1.,.125,.05),(6.,2.,.25,.1),(8.,1.,.5,.15),(3.5,1.,.125,.05))])}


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


def intervention_panel(env, mode, actual_policy):
    cap = min(DEFAULT_TERMS.cap_lots, env.grid.lot_count(env.size_benchmark))
    ceiling = math.ceil((2 - DEFAULT_TERMS.feedback) * cap)
    cutoff = fw.taker_fee_ceiling(env, DEFAULT_TERMS.band_ratio)
    return fw.PerpetualInterventions(
        env, mode, actual_policy, lambda n: partial(policy, terms=replace(DEFAULT_TERMS, base_lots=n)),
        base_lots=DEFAULT_TERMS.base_lots, ceiling=ceiling, seed=24040000, fee_cutoff=cutoff)


@lru_cache(maxsize=24)
def cached_supplement(env, mode, actual_policy):
    cells = intervention_panel(env, mode, actual_policy).run()
    cells.update({"Time per event": "≤2 mode-order evaluations, ≤2 submitted tickets",
                  "Memory": "1 confirmed lot balance, ≤2 outstanding tickets, no price history",
                  "Offline cost": "4 policy parameters, 0 fitted coefficients, 0 control solves"})
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return cached_supplement(env, mode, actual_policy)


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=DEFAULT_TERMS.cap_lots,
                              sample_interval=sample_interval)


class InventorySizeProfile(fw.InventoryProfile):
    """Fit the E04 calendar, including the inactive Calm taker."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, DEFAULT_TERMS.cap_lots)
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
        refine_loss = ((env.name == "Slow block" and mode in ("maker","mixed"))
                       or (env.name == "Jump-prone" and mode == "maker"))
        return self.project(records, opening, policy, split=split, regression_seed=9327500,
                            calibrate=env.name == "Toxic flow", refine_loss=refine_loss)

    def fit_pair(self,env,mode,policy,*,physical_batch=None):
        records = self.load_histories(env,mode,policy,physical_batch,coarse=True)
        coarse_records = records[:16] if env.name=="Rebate venue" and mode=="maker" else records
        fine_records = records[:16] if self.extra_hours_only(env,mode) else records
        coarse,uncertainty = fw.measured_cycles(env,coarse_records,self.capital,calibrate=env.name=="Toxic flow")
        self.bounds.update(uncertainty)
        return coarse,self.fitted(env,mode,policy,fine_records,physical_batch)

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
            return experiment
        cycle_trial = trial(env.funding_period, 9102300)
        if env.name == "Toxic flow" and self.mode == "mixed":
            # The calibrated outer transform has Var/mean² ≈ 28.04. At
            # least 253 draws are needed for 3 SE to fall below its mean.
            cycle_trial.update(paths=256, seed=13000000)
        return self.projection_experiment(cycle_trial, fine_trial(12*env.decision,9132900),
                                          fine_trial(env.funding_period,9129500))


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


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions)
