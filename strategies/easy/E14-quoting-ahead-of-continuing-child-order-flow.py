"""E14. Quote the residual executable response to a completed signed-volume window."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import json
import math
from numbers import Integral, Real
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _real(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


def _valid(view, env, phase):
    if not isinstance(view,fw.PathObservation) or not isinstance(view.image,fw.MarketImage) or view.orders:
        return False
    image = view.image
    book, acct = image.touch, image.account
    law = env.customer_demand
    if (not isinstance(book,fw.Touch) or not isinstance(acct,fw.PrivateAccountImage)
            or acct.stopped or acct.tier_eligible or acct.reward_eligible or image.own_displayed
            or acct.source!=image.source or acct.message_slots!=1
            or (acct.maker_fee,acct.taker_fee)!=(env.trading_fee("maker"),env.trading_fee("taker"))
            or not all(map(_real,(view.inventory,view.time,image.source,image.perp_mark)))
            or not all(isinstance(v,Integral) and not isinstance(v,bool) for v in (book.bid,book.ask))
            or not image.bids or image.bids[0]!=(book.bid,book.bid_lots)
            or not image.asks or image.asks[0]!=(book.ask,book.ask_lots)
            or book.ask-book.bid!=2 or min(book.ask_lots,book.bid_lots)<1):
        return False
    slot = Fraction(str(law.slot))
    source = Fraction(str(image.source))
    age = Fraction(str(view.time))-source
    return (source>=0 and source%(law.slots*slot)==phase*slot and
            Fraction(str(env.observation_delay))<=age<=slot-Fraction(str(env.effect_delay)))


def _width(env):
    return Fraction(str(env.half_spread))+1/Fraction(str(env.kappa))


def _offset(view, env, mode):
    """Release the actual lot at the updated book even if the prediction failed."""
    if not _valid(view,env,4) or abs(view.inventory)!=env.grid.lot:
        return ()
    side = -1 if view.inventory>0 else 1
    book = view.image.touch
    tick = book.ask if side==1 else book.bid
    limit = Fraction(str(env.grid.price(tick)))+side*Fraction(str(env.taker_fee))
    cutoff = float(Fraction(str(view.image.source))+Fraction(str(env.customer_demand.slot)))
    return (fw.QuoteIntent(side,limit,env.grid.lot,good_through=cutoff,reduce_only=True),)


def policy(state, env, mode, *, clip=1):
    if mode not in fw.MODE_NAMES or type(clip) is not int or clip<1:
        raise ValueError("unknown mode or invalid clip")
    law = env.customer_demand
    if not isinstance(law,fw.ContinuationSession):
        return ()
    # The exchange publishes grouped executions as well as individual matches.
    # Use the groups once. Any participation makes this observation ineligible.
    wait = fw.VisitOrders((),_offset)
    if not _valid(state,env,2) or state.inventory or len(state.scheduled_sweeps)!=2:
        return wait
    img = state.image
    if img.touch.midpoint(env.grid)!=img.perp_mark or env.kappa<=0:
        return wait
    slot = Fraction(str(law.slot))
    source = Fraction(str(img.source))
    signed = 0
    for trade,size,stamp in zip(state.scheduled_sweeps,(law.first_lots,law.second_lots),
                                (source-slot,source)):
        if (not isinstance(trade,fw.ScheduledSweep) or trade.source!=float(stamp)
                or type(trade.taker_side) is not int or trade.taker_side not in (-1,1)
                or type(trade.lots) is not int or trade.lots!=size):
            return wait
        signed += size*trade.taker_side
    start = float(source-slot)
    if (not signed or (state.last_fill is not None and state.last_fill.source>=start)
            or any(n.fill_lots and n.source>=start for n in state.notices)):
        return wait
    side = 1 if signed>0 else -1
    shift = (Fraction(str(law.displacement))*Fraction(str(law.continuation))
             * signed/(law.first_lots+law.second_lots))
    price = Fraction(str(img.perp_mark))+shift-side*_width(env)
    size = env.grid.units(min(clip,env.grid.lot_count(env.size_benchmark)))
    expiry = float(source+slot)
    order = fw.mode_order(mode,side,price,size,img.touch,env.grid,
                          env.trading_fee("maker"),env.trading_fee("taker"),good_through=expiry)
    if order is None:
        return wait
    return fw.VisitOrders((fw.QuoteIntent(side,price,size,good_through=expiry),),_offset)


def additional_markets():
    return {name:fw.continuation_preset(name,arrival=a) for name,a in (
        ("Sparse early service",1/8),("Occasional early service",3/8),("Frequent early service",7/8))}


def _kernel(env,mode,algorithm=policy):
    model = fw.ContinuationRound(env.decision)
    return fw.compile_policy(model,model.states(env),env,mode,algorithm)


def experiment(env,mode):
    active = isinstance(env.customer_demand,fw.ContinuationSession)
    if active:
        model = fw.ContinuationRound(env.decision)
        states = model.states(env)
        law = _rates(env,mode)
        occ = law["occupancy"]
        options = dict(calendar_inventory={-1:occ/2,0:1-occ,1:occ/2},inventory_extrema=1,
                       roi_options={d:dict(max_enumeration_ops=10,max_lattice_bins=262144,
                                           wrap_tolerance=1e-14) for d in (1,30)})
        start = "flat after the nine-lot and one-lot buys, before entry on the renewed book"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded",upper="bounded",constant_wealth_path=True,
                                 basis="no paired receipts and subsequent local repricing service"))
        start = "flat without qualifying scheduled flow"
    # Given the entire independent news sequence, mean exposure at each shock is
    # zero by reflection. Grid translations leave every fill and offset unchanged.
    def regression(h):
        if active and (not env.news_move or h<env.customer_demand.at(1.75)):
            return dict(status="unavailable",reason="constant reference before news")
        return dict(status="exact",beta=0.,gamma=0.)
    options["convexity_at"] = regression
    lot = env.grid.lot
    capital = fw.position_capital("perpetual",-lot,lot,env.capital_mark,env.initial_margin)
    trial = dict(initial=0,starting_state=start,horizon_seconds=8*env.decision,
                 cash_unit="currency",tilt_unit="1/currency",
                 tilts=(-.04,-.03,-.02,-.01,.01,.02,.03,.04),
                 paths=65536 if active else 64,seed=140061)
    return dict(kind="finite",model=model,states=states,initial=0,capital=capital,
                profile_options=options,supplement=supplement,trial=trial)


def _rates(env,mode):
    """Stationary identities in ticks, for the one-tick half-spread and equal fee bumps."""
    law = env.customer_demand
    a,xi,j = law.arrival,env.informed_probability,law.exit_admission
    d,c = law.displacement,env.new_cost
    b = env.maker_fee if mode=="maker" else 1+env.taker_fee
    w2 = env.news_move**2/2
    F = immediate = orders = u0 = s0 = l0 = 0.
    # Derivatives of F and D*m with respect to log arrival and informed incidence.
    fa = na = fi = ni = 0.
    weak = Fraction(abs(law.first_lots-law.second_lots),law.first_lots+law.second_lots)
    for z in (Fraction(1),weak):
        p = law.continuation*float(z)
        h = (1+p)/2
        margin = Fraction(str(d))*Fraction(str(law.continuation))*z-_width(env)
        cross = mode!="maker" and 1+Fraction(str(env.taker_fee))<=margin
        bill = c if cross or mode!="taker" else 0.
        if cross:
            f,g,e = 1.,p,1+env.taker_fee
            immediate += .5
        elif mode!="taker" and Fraction(str(env.maker_fee))<=margin:
            f,g,e = a*(1-xi*h),a*(p-xi*h),env.maker_fee
            fa += f/2
            fi -= a*h/2
            na += (j*d*g-(e+b+c/j)*f)*j/2
            ni -= (j*d-e-b-c/j)*a*h*j/2
        else:
            f = g = e = 0.
        F += f/2
        orders += (cross or mode!="taker")/2
        A = bill+e+c
        u0 += (-bill*(1-f)-A*f+j*(d*g-b*f))/2
        s0 += (bill**2*(1-f)+(A*A+w2)*f+j*((d*d+b*b+2*A*b)*f-2*d*(A+b)*g))/2
        l0 -= (1-j)*A*f/2
    u1,s1,l1 = -c-j*b,w2+c*c+j*(d*d+b*b+2*c*b),j*(c+b)
    D = j+(1-j)*F
    flat,held = j/D,(1-j)*F/D
    mean = flat*u0+held*u1
    v = (u1-u0)/D
    var = flat*s0+held*s1-mean*mean+2*v*(flat*l0+held*l1)+2*v*v*j*held
    occ = held+flat*(immediate/2+(2 if mode=="maker" else 1.5)*F)/6
    return dict(m=mean,V=var,occupancy=occ,F=F,D=D,fa=fa,fi=fi,na=na,ni=ni,
                fills=flat*F,tickets=flat*(orders+F/j))


def _fee_intervals(env,mode):
    """Positive mean under a common upward shift. Ties use the lower-fee action."""
    parts = []
    lo = 0.
    law = env.customer_demand
    shift = Fraction(str(law.continuation))*Fraction(str(law.displacement))
    weak = Fraction(abs(law.first_lots-law.second_lots),law.first_lots+law.second_lots)
    # On the declared region the weak signal posts and the strong one can cross.
    post = _width(env)+Fraction(str(env.maker_fee))
    take = _width(env)+1+Fraction(str(env.taker_fee))
    if not post <= weak*shift < take <= shift:
        raise ValueError("fee frontier needs the strong-only crossing region")
    for step in sorted({weak*shift-post,shift-take,shift-post}):
        hi = float(step)
        mid = (lo+hi)/2
        market = replace(env,maker_fee=env.maker_fee+mid,taker_fee=env.taker_fee+mid)
        rates = _rates(market,mode)
        slope = 2*rates["fills"]
        if slope and rates["m"]+slope*(mid-lo)>0:
            zero = mid+rates["m"]/slope
            end = min(hi,zero)
            left = lo
            if parts and parts[-1][1]==lo and parts[-1][2]:
                left = parts.pop()[0]
            parts.append((left,end,zero>hi))
        lo = hi
    return " ∪ ".join(("[" if left==0 else "(")+f"{left:.8g},{end:.8g}"+("]" if closed else ")")
                      for left,end,closed in parts)


def supplement(env,mode,algorithm,profile):
    resources = {"Time per event":"1 image, read ≤2 entry groups, ≤1 order per window",
                 "Memory":"1 signed holding, 1 sum, ≤1 pending order",
                 "Offline cost":"0 s policy solve"}
    law = env.customer_demand
    if not isinstance(law,fw.ContinuationSession):
        idle = "no qualifying service, zero gain, undefined elasticity"
        return {**resources,"Capacity":"zero increment, undefined elasticity",
                "Volatility sensitivity":idle,"Toxicity sensitivity":idle,"Flow sensitivity":idle,
                "Fee sensitivity":idle,"Interval sensitivity":idle,"Latency class":"none"}
    rates = _rates(env,mode)
    m,D,L = rates["m"],rates["D"],env.decision
    if not (m>0 and math.isclose(m,profile["edge"]*L,rel_tol=1e-10)
            and math.isclose(rates["V"],profile["variance"]*L,rel_tol=1e-10)):
        raise ArithmeticError("continuation moments disagree with the settled FIFO law")
    a,j,xi = law.arrival,law.exit_admission,env.informed_probability
    na,ni = rates["na"],rates["ni"]
    flow = (na-(1-j)*m*rates["fa"])/(D*m)
    toxicity = xi*(ni-(1-j)*m*rates["fi"])/(D*m)
    a_break = f"{a*(1-D*m/na):.8g}" if na>=D*m else "none"
    xi_break = f"{xi-D*m/ni:.8g}" if -ni*(1-xi)>=D*m else "none"
    fee = -2*env.taker_fee*rates["fills"]/m
    ticket = env.new_cost+m/rates["tickets"]
    return {**resources,
            "Capacity":"1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity":"E=0, no break in news amplitude",
            "Toxicity sensitivity":f"E={toxicity:.8g}, ξ break {xi_break}",
            "Flow sensitivity":f"E={flow:.8g}, a break {a_break}",
            "Fee sensitivity":f"E={fee:.8g}, positive for added ticks {_fee_intervals(env,mode)}, "
                              f"separate ticket break {ticket:.8g} tick-lots",
            "Interval sensitivity":f"at {L:g} s E undefined, both limits μ/12={m/(12*L):.8g}/s",
            "Latency class":"min, positive through 300 s on rational timers"}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        maker, taker = mode=="maker",mode=="taker"
        skew = "Positive on Sparse and Occasional, negative on Frequent" if maker else "Negative"
        fourth = "Positive" if taker else "Positive on Sparse and Occasional, negative on Frequent"
        roi = ("From flat after two buys invert row zero of M(θ)ⁿ1 on the lattice U/8. "
               "Scale gain by 1/C. Use strict loss and split the 5% boundary atom.")
        horizon = ("With n=T/L large, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), skew "+skew.lower()+
                   " Θ(n⁻½), excess "+fourth.lower()+" Θ(n⁻¹). Negative log loss +Θ(nLι). "
                   "Outer quantiles differ from the mean by ±Θ(SD), median by o(SD), ES05 by −Θ(SD). "
                   "Idle ROI 0, standardized moments undefined.")
        result[mode] = {
            "Edge rate":("mU/L, m=π₀u₀+π₁u₁.",
                         "Signed Θ((c*−c)U/L) at the ticket break, other inputs fixed. Idle 0.","exact"),
            "Sources of edge":("Per visit basis jdGπ₀ less spread, fees and c times tickets in §8. "
                               "Expected inventory news, simultaneous markout, rewards and funding zero.",
                               "Basis +Θ(jdGU/L), fees −Θ(FU/L), tickets −Θ(cU/L) here. "+
                               ("Spread zero." if maker else "Spread −Θ(FU/L).")+" Idle 0.","exact"),
            "Variance rate":("VU²/L from the corrected second moment.",
                             "Positive Θ(U²/L) near c* at fixed arrival. Idle 0.","exact"),
            "Sharpe rate":("m/√(LV) for V>0.",
                           "Signed Θ((c*−c)/√L) near c*. Idle undefined.","exact"),
            "Signed skew time":("sgn(c₃)c₃²/c₂³ using log spectral radius per second.",
                                skew+" with magnitude Θ(L) near the active points. Idle undefined.","numeric"),
            "Kurtosis time":("c₄/c₂² on the same law.",
                             fourth+" with magnitude Θ(L) near the active points. Idle undefined.","numeric"),
            "Terminal loss exponent":("−min log ρ(M(θ))/L over θ≤0.",
                                      "Positive Θ(m²/(LV)) as m↓0. Infinite at rest.","numeric"),
            "Drawdown exponent":("Positive R solving ρ(M(−R))=1 for current drawdown.",
                                 "Positive Θ(m/(UV)) as m↓0. Infinite at rest.","numeric"),
            "Tail class":("Bounded tickets, one held lot and one bounded shock per visit.",
                          "Endpoints ±Θ(nU) on active markets. Idle constant.","exact"),
            "Decision-horizon convexity":("At stationary entry β=Γ=0 by reflection.",
                                           "Both identically zero, including idle.","exact"),
            "Relaxation-horizon convexity":("At stationary entry β=Γ=0 with one shock before τ.",
                                             "Both identically zero here. No idle relaxation.","exact"),
            "Inventory":("Calendar masses O/2, 1−O, O/2. RMS z₀√O, bound z₀, τ=−L/log(1−j).",
                         "RMS +Θ(z₀√F) at fixed j. Cap +Θ(z₀), τ +Θ(L/j) as j↓0. Idle zero.","exact"),
            "Capital":("C=m_init P₀ z₀ under operating credit.",
                       "Positive Θ(m_init P₀ z₀) including unused accounts.","exact"),
            "One-day ROI":(roi,horizon,"numeric"),
            "Thirty-day ROI":(roi,horizon,"numeric"),
            "Capacity":("Fixed funded cap, E=(m₂−m)/m for a requested second lot.",
                        "Increment zero from one lot. Idle E undefined.","exact"),
            "Volatility sensitivity":("Vary the RMS of independent news. No change in m.",
                                      "Zero on whole-tick support, no break. Idle E undefined.","exact"),
            "Toxicity sensitivity":("Vary informed fraction ξ. E=ξ∂ξ log(R/H) from §8.",
                                    ("Zero, no break." if taker else "Negative Θ(ξa/m) here. "
                                     "Use the affine R zero in [0,1] if present.")+" Idle E undefined.","exact"),
            "Flow sensitivity":("Vary early arrival a. E=a∂ₐ log(R/H).",
                                ("Zero, no break." if taker else "Positive Θ(a/m) here. "
                                 "Break distance Θ(a/E) near a simple root.")+" Idle E undefined.","exact"),
            "Fee sensitivity":("Add (s−1)f_T to both fees. E=−2π₀F f_T/m at s=1. Ticket zero c* separately.",
                               "Negative Θ(F f_T/m), break Θ(m/F) ticks within a cell or at a step. Idle E undefined.","exact"),
            "Interval sensitivity":("Δ/L=A/B reduced. Multiply μ by min(A,1+⌊B/12⌋)/A.",
                                    "At L drop −Θ(mU/L) on both sides, E undefined. Idle zero.","exact"),
            "Latency class":("Largest profitable rational timer through 300 s from aligned start.",
                             "Minutes here. Positive Θ(mU/Δ) for Δ≥L at fixed clocks. Idle none.","exact"),
            "Time per event":("Accumulate two receipts or emit a protected order.",
                              "Θ(1) on this feed.","exact"),
            "Memory":("Position, signed sum and one commitment.","Θ(1) beyond the image.","exact"),
            "Offline cost":("Read calibration and contract terms.","Θ(1) setup, no numerical solve.","exact")}
    return result


def claims():
    markets = additional_markets()
    points = [dict(market=n,mode=m) for n in markets for m in fw.MODE_NAMES]

    def market(p):
        e = markets[p["market"]]
        law = replace(e.customer_demand,**{s:p[s] for s in ("exit_admission","arrival","continuation")
                                         if s in p})
        bump = p.get("fee",0.)
        return replace(e,customer_demand=law,maker_fee=e.maker_fee+bump,taker_fee=e.taker_fee+bump,
                       new_cost=p.get("ticket",e.new_cost),news_move=p.get("news",e.news_move),
                       informed_probability=p.get("xi",e.informed_probability))

    @lru_cache(None)
    def measured(env,mode,clip):
        k = _kernel(env,mode,partial(policy,clip=clip))
        return k._reachable_kernel([0])[1]

    def live(p,clip=1):
        return measured(market(p),p["mode"],clip)

    def calc(p):
        return _rates(market(p),p["mode"])

    def calendar(p):
        # Infer the times of both executions from settled spread, ticket and position channels.
        k = live(p)
        pre = abs(k.inventory[k.source])
        end = abs(k.inventory[k.destination])
        count = -k.reward[:,k.labels.index("messages")]/market(p).new_cost
        opened = (pre==0)&(count==2)
        reduced = pre+opened-end
        immediate_out = reduced*(p["mode"]!="maker")
        immediate_in = -k.reward[:,k.labels.index("spread")]-immediate_out
        slots = 6*pre+5.25*opened+.5*immediate_in-3.25*reduced-.5*immediate_out
        return np.sum(k.stationary()[k.source]*k.weight*slots)/6

    changes = [dict(p,**change) for p in points for change in (
        {},{"arrival":.21},{"xi":.83},{"exit_admission":.51},{"continuation":.92},
        {"ticket":.5},{"news":3.},*({"fee":s} for s in (.475,.47501,.75,.75001,1.875,1.87501)))]
    return {
        "cash":dict(points=changes,formula=lambda p:calc(p)["m"],
                    reference=lambda p:live(p).cumulants(1)[0]*market(p).decision),
        "variance":dict(points=points,formula=lambda p:calc(p)["V"],
                        reference=lambda p:live(p).cumulants(2)[1]*market(p).decision),
        "clip":dict(points=points,formula=lambda p:calc(p)["m"],
                    reference=lambda p:live(p,2).cumulants(1)[0]*market(p).decision),
        "calendar":dict(points=points,formula=lambda p:calc(p)["occupancy"],reference=calendar),
        "relaxation":dict(points=points,formula=lambda p:-market(p).decision/math.log1p(
                              -market(p).customer_demand.exit_admission),
                          reference=lambda p:live(p).relaxation()),
    }


def verification_cases():
    extra = additional_markets()
    evaluations = {m:{} for m in fw.MODE_NAMES}
    times = []
    for name,env in fw.profile_markets(extra).items():
        for mode in fw.MODE_NAMES:
            evaluations[mode][name] = experiment(env,mode)
        case = evaluations["maker"][name]
        times.extend((case["model"].observe(s,env),env) for s in case["states"])
    return dict(definitions=definitions(),additional_markets=extra,unavailable={},
                evaluations=evaluations,timing={m:times for m in fw.MODE_NAMES},claims=claims())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--common",action="store_true")
    command.add_argument("--profile",action="store_true")
    args = parser.parse_args()
    extra = additional_markets()
    markets = {"Common":fw.market_preset("Common")} if args.common else fw.profile_markets(extra)
    values = {m:{} for m in fw.MODE_NAMES}
    for name,env in markets.items():
        for mode in fw.MODE_NAMES:
            case = experiment(env,mode)
            kernel = fw.compile_policy(case["model"],case["states"],env,mode,policy)
            result = fw.policy_profile(kernel,env.decision,case["capital"],initial=case["initial"],
                                       catalogue_only=args.common,**case["profile_options"])
            if args.common:
                values[mode] = result
            else:
                values[mode][name] = {**fw.core_cells(kernel,result),**supplement(env,mode,policy,result)}
    if args.common:
        print(json.dumps(values,allow_nan=False))
    else:
        print(fw.render_profiles(definitions(),values,{},additional_markets=extra))


if __name__ == "__main__":
    main()
