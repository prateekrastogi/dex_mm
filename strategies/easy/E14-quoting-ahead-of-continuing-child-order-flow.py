"""E14. Quote the residual executable response to a completed signed-volume window."""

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


def _valid(view, env, phase):
    image = fw.new_cohort_image(view,env)
    if image is None or not fw.renewed_fixed_book(image,env):
        return False
    book, acct = image.touch, image.account
    law = env.customer_demand
    if (not isinstance(law,fw.ContinuationSession) or acct.message_slots != 1
            or not fw._reported_number(view.inventory) or book.ask-book.bid != 2):
        return False
    slot = fw._band_number(law.slot)
    source = fw._band_number(image.source)
    return (source % (law.slots*slot) == phase*slot
            and fw._band_number(acct.message_reset) == fw._band_number(float(source+2*slot))
            and law.in_window(image.source, fw._grid_scalar(view.time), env))


def _width(env):
    return Fraction(str(env.half_spread))+1/Fraction(str(env.kappa))


def _offset(view, env, mode):
    """Release the actual lot at the updated book even if the prediction failed."""
    if (not _valid(view,env,4)
            or abs(fw._band_number(view.inventory)) != fw._band_number(env.grid.lot)):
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
    if (not _valid(state,env,2) or state.inventory
            or not isinstance(state.notices,tuple) or state.notices
            or not isinstance(state.scheduled_sweeps,tuple) or len(state.scheduled_sweeps)!=2):
        return wait
    img = state.image
    # The two-tick book has an exact center tick even if the two rounded prices do not average to it.
    if (not law.supports_visit(img.source, phase=2)
            or fw._band_number(img.perp_mark) != (img.touch.bid+1)*fw._band_number(env.grid.tick)
            or env.grid.price_origin or env.kappa<=0):
        return wait
    slot = Fraction(str(law.slot))
    source = Fraction(str(img.source))
    signed = 0
    for trade,size,stamp in zip(state.scheduled_sweeps,(law.first_lots,law.second_lots),
                                (source-slot,source)):
        if (not isinstance(trade,fw.ScheduledSweep) or not fw._reported_number(trade.source)
                or fw._band_number(trade.source) != stamp
                or not fw._integer(trade.taker_side) or trade.taker_side not in (-1,1)
                or not fw._integer(trade.lots) or int(trade.lots)!=size):
            return wait
        signed += size*int(trade.taker_side)
    # Prior notices cleared at slot 5.25. A snapshot can still name an older fill.
    if state.last_fill is not None:
        last = fw.delivered_fill(state.last_fill,state.time,env)
        if last is None or fw._band_number(last.source) >= source-slot:
            return wait
    if not signed:
        return wait
    side = 1 if signed>0 else -1
    shift = (Fraction(str(law.displacement))*Fraction(str(law.continuation))
             * signed/(law.first_lots+law.second_lots))
    price = Fraction(str(img.perp_mark))+shift-side*_width(env)
    if env.grid.lot_count(env.size_benchmark) < 1:
        return wait
    size = env.grid.units(1)  # min(clip, 1) for every positive request.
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
    # Exact cash coefficients for verification. The day and month tables
    # instead use the numerical transform of the same twelve-state law.
    model = fw.ContinuationRound(env.decision,exact_payments=True)
    return fw.compile_policy(model,model.states(env),env,mode,algorithm)


def experiment(env,mode):
    active = isinstance(env.customer_demand,fw.ContinuationSession)
    lot = env.grid.lot
    if active:
        model = fw.ContinuationRound(env.decision)
        states = model.states(env)
        law = _rates(env,mode)
        occ = float(law["occupancy"])
        options = dict(calendar_inventory={-lot:occ/2,0:1-occ,lot:occ/2},inventory_extrema=lot,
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
    unit = env.grid.cash_unit if active else 1.
    capital = fw.position_capital("perpetual",-lot,lot,env.capital_mark,env.initial_margin)
    trial = dict(initial=0,starting_state=start,horizon_seconds=8*env.decision,
                 cash_unit="currency",tilt_unit="1/currency",
                 tilts=tuple(t/unit for t in (-.04,-.03,-.02,-.01,.01,.02,.03,.04)),
                 paths=65536 if active else 64,seed=140061)
    return dict(kind="finite",model=model,states=states,initial=0,capital=capital,
                profile_options=options,supplement=supplement,trial=trial)


def _rates(env,mode,shift=0):
    """Stationary identities in ticks. Add the same rational shift to both fees."""
    law = env.customer_demand
    ratio = fw._band_number
    a,xi,j,rho = map(ratio,(law.arrival,env.informed_probability,law.exit_admission,law.continuation))
    grid = env.grid
    tick,lot = ratio(grid.tick),ratio(grid.lot)
    forecast = ratio(law.displacement)/tick
    # The matcher converts a grid spread and a basis amount to cash after
    # subtracting prices. Fees and inventory news use one matched lot.
    unit = tick*lot
    d = Fraction(float(ratio(law.displacement)*lot))/unit
    c = Fraction(env.new_cost)/unit
    maker = Fraction(env.maker_fee*grid.lot)/unit+shift
    taker = Fraction(env.taker_fee*grid.lot)/unit+shift
    take = Fraction(grid.cash_unit)/unit+taker
    post_limit = _width(env)/tick+ratio(env.maker_fee)/tick+shift
    take_limit = _width(env)/tick+1+ratio(env.taker_fee)/tick+shift
    b = maker if mode=="maker" else take
    w2 = (Fraction(env.news_move*grid.lot)/unit)**2/2
    F = immediate = orders = u0 = s0 = l0 = Fraction(0)
    # Derivatives of F and D*m with respect to arrival and informed incidence.
    fa = na = fi = ni = Fraction(0)
    weak = Fraction(abs(law.first_lots-law.second_lots),law.first_lots+law.second_lots)
    for z in (Fraction(1),weak):
        if not z:
            continue  # The two signed groups cancel. No entry ticket is sent.
        p = rho*z
        h = (1+p)/2
        cross = mode!="maker" and take_limit<=forecast*p
        sent = cross or mode!="taker"
        bill = c if sent else 0
        if cross:
            f,g,e = Fraction(1),p,take
            immediate += Fraction(1,2)
        elif sent and post_limit<=forecast*p:
            df,dg = 1-xi*h,p-xi*h
            f,g,e = a*df,a*dg,maker
            fa += df/2
            fi -= a*h/2
            na += (j*j*d*dg-(j*(e+b)+c)*df)/2
            ni -= (j*(j*d-e-b)-c)*a*h/2
        else:
            f = g = e = Fraction(0)
        F += f/2
        orders += Fraction(sent,2)
        A = bill+e+c
        u0 += (-bill*(1-f)-A*f+j*(d*g-b*f))/2
        s0 += (bill**2*(1-f)+(A*A+w2)*f+j*((d*d+b*b+2*A*b)*f-2*d*(A+b)*g))/2
        l0 -= (1-j)*A*f/2
    u1,s1 = -c-j*b,w2+c*c+j*(d*d+b*b+2*c*b)
    D = j+(1-j)*F
    flat,held = j/D,(1-j)*F/D
    mean = flat*u0+held*u1
    v = (u1-u0)/D
    var = flat*s0+held*s1-mean*mean+2*v*(flat*l0+held*j*(c+b))+2*v*v*j*held
    occ = held+flat*(immediate/2+(2 if mode=="maker" else Fraction(3,2))*F)/6
    return dict(m=mean,V=var,occupancy=occ,F=F,D=D,fa=fa,fi=fi,na=na,ni=ni,
                fills=flat*F,tickets=(j*orders+F)/D,c=c,taker=taker)


def _fee_ranges(env,mode):
    """Strict profit intervals. At a switch the cheaper action still executes."""
    law = env.customer_demand
    ratio = fw._band_number
    tick = ratio(env.grid.tick)
    shift = ratio(law.continuation)*ratio(law.displacement)
    weak = Fraction(abs(law.first_lots-law.second_lots),law.first_lots+law.second_lots)
    post = _width(env)+ratio(env.maker_fee)
    take = _width(env)+tick+ratio(env.taker_fee)
    if not post <= weak*shift < take <= shift:
        raise ValueError("fee frontier needs the strong-only crossing region")
    parts = []
    lo = 0
    for step in sorted({weak*shift-post,shift-take,shift-post}):
        hi = step/tick
        rates = _rates(env,mode,hi)
        m,slope = rates["m"],2*rates["fills"]
        # The value at hi and the limiting value just above lo use the same fills.
        if m+slope*(hi-lo)>0:
            end = hi if m>0 else hi+m/slope
            if parts and parts[-1][1]==lo and parts[-1][3]:
                left,_,included,_ = parts.pop()
            else:
                left,included = lo,lo==0 and _rates(env,mode)["m"]>0
            parts.append((left,end,included,m>0))
        lo = hi
    return parts


def _fee_intervals(env,mode):
    parts = _fee_ranges(env,mode)
    labels = {x:f"{float(x):.8g}" for lo,hi,_,_ in parts for x in (lo,hi)}
    if len(set(labels.values())) < len(labels):
        labels = {x:str(x) for x in labels}
    return " ∪ ".join(("[" if first else "(")+f"{labels[lo]},{labels[hi]}"+("]" if last else ")")
                      for lo,hi,first,last in parts) or "none"


def _probability_response(x, j, rates, df, dn):
    """Signed derivative and zero of the affine numerator D*m at fixed actions."""
    m,D = rates["m"],rates["D"]
    x,j = map(fw._band_number,(x,j))
    slope = (dn-(1-j)*m*df)/D
    zero = x-D*m/dn if dn else None
    return slope, zero if zero is not None and 0<=zero<=1 else None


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
    unit = env.grid.cash_unit
    if not (m>0 and math.isclose(m*unit,profile["edge"]*L,rel_tol=1e-10)
            and math.isclose(rates["V"]*unit**2,profile["variance"]*L,rel_tol=1e-10)):
        raise ArithmeticError("continuation moments disagree with the settled FIFO law")
    a,j,xi = law.arrival,law.exit_admission,env.informed_probability
    def response(symbol,x,df,dn):
        slope,zero = _probability_response(x,j,rates,df,dn)
        threshold = "none" if zero is None else f"{float(zero):.8g}"
        value = f"E={float(fw._band_number(x)*slope/m):.8g}" if x else f"E undefined at zero, right slope {slope*unit/L:.8g}/s"
        return f"{value}, {symbol} break {threshold}"
    news = "E=0" if env.news_move else "E undefined at zero, right slope 0"
    fee = -2*rates["taker"]*rates["fills"]/m
    ticket = rates["c"]+m/rates["tickets"]
    return {**resources,
            "Capacity":"1→2 Δμ=0/s, E=0, plateau at 1 lot",
            "Volatility sensitivity":news+", no break in news amplitude",
            "Toxicity sensitivity":response("ξ",xi,rates["fi"],rates["ni"]),
            "Flow sensitivity":response("a",a,rates["fa"],rates["na"]),
            "Fee sensitivity":f"E={float(fee):.8g}, positive for added ticks {_fee_intervals(env,mode)}, "
                              f"separate ticket break {float(ticket):.8g} tick-lots",
            "Interval sensitivity":f"at {L:g} s E undefined, both limits μ/12={m*unit/(12*L):.8g}/s",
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
        law = replace(e.customer_demand,**{s:p[s] for s in ("exit_admission","arrival","continuation","first_lots","second_lots")
                                         if s in p})
        bump = fw._band_number(p.get("fee",0))
        env = replace(e,customer_demand=law,size_at_depth=max(e.size_at_depth,law.first_lots+law.second_lots+1),
                      maker_fee=float(fw._band_number(e.maker_fee)+bump),
                      taker_fee=float(fw._band_number(p.get("taker",e.taker_fee))+bump),
                      new_cost=p.get("ticket",e.new_cost),news_move=p.get("news",e.news_move),
                      informed_probability=p.get("xi",e.informed_probability))
        return fw.service_grid(env,*p["grid"]) if "grid" in p else env

    @lru_cache(None)
    def measured(env,mode,clip):
        k = _kernel(env,mode,partial(policy,clip=clip))
        return k._reachable_kernel([0])[1]

    def live(p,clip=1):
        return measured(market(p),p["mode"],clip)

    def calc(p):
        return _rates(market(p),p["mode"])

    def arrival_zero(p):
        env = market(p)
        law = env.customer_demand
        rows = calc(p)
        return _probability_response(law.arrival,law.exit_admission,rows,rows["fa"],rows["na"])[1]

    def fifo_zero(p):
        # Recover R = m / Pr(flat) from two separately matched service laws.
        def gain(a):
            kernel = live(dict(p,arrival=a))
            flat = kernel.stationary()[kernel.inventory==0].sum()
            return kernel.cumulants(1)[0]*market(p).decision/flat
        low,high = gain(1/4),gain(7/8)
        return 1/4-(7/8-1/4)*low/(high-low)

    def calendar(p):
        # Infer the times of both executions from settled spread, ticket and position channels.
        k = live(p)
        env = market(p)
        pre = abs(k.inventory[k.source])/env.grid.lot
        end = abs(k.inventory[k.destination])/env.grid.lot
        count = -k.reward[:,k.labels.index("messages")]/env.new_cost
        opened = (pre==0)&(count==2)
        reduced = pre+opened-end
        immediate_out = reduced*(p["mode"]!="maker")
        immediate_in = -k.reward[:,k.labels.index("spread")]/env.grid.cash_unit-immediate_out
        slots = 6*pre+5.25*opened+.5*immediate_in-3.25*reduced-.5*immediate_out
        return np.sum(k.stationary()[k.source]*k.weight*slots)/6

    def endpoint(p):
        n,mode = p["visits"],p["mode"]
        if p["sign"] == -1:
            return n*(10.5 if mode=="maker" else 12.75)
        return {"maker":9.5*n, "taker":7.25*n, "mixed":8.375*n-1.125}[mode]

    def settled_endpoint(p):
        # Maximize signed gain over positive-mass paths from the two-buy row.
        k = live(p)
        value = np.full(k.n, -np.inf)
        value[0] = 0.
        for _ in range(p["visits"]):
            gains = value[k.source] + p["sign"]*k.gain
            value.fill(-np.inf)
            np.maximum.at(value, k.destination, gains)
        return value.max()

    def relaxation(p):
        j = market(p).customer_demand.exit_admission
        return 0. if j == 1 or calc(p)["F"] == 0 else -market(p).decision/math.log1p(-j)

    scaled = [dict(p,grid=g) for p,g in zip(points[::4],((.5,2.),(.1,.3),(2.,3.)))]
    ties = [dict(p,grid=(.07,.3),fee=bump) for p in points[:3]
            for bump in (.475,.75,1.875)]
    changes = [dict(p,**change) for p in points for change in (
        {},{"arrival":.21},{"xi":.83},{"xi":0.},{"news":0.},{"exit_admission":.51},{"continuation":.92},
        {"ticket":.5},{"news":3.},*({"fee":s} for s in (.475,.47501,.75,.75001,1.875,1.87501)))]
    resets = [dict(p,exit_admission=1.) for p in points] + [
        dict(p,arrival=0.) for p in points if p["mode"]=="maker"]
    balanced = [dict(p,first_lots=n,second_lots=n) for p in points for n in (1,6)]
    edges = []
    for p in points:
        for j in (7/8,1.):
            case = dict(p,exit_admission=j)
            r = calc(case)
            c = float(r["c"]+r["m"]/r["tickets"])
            edges.extend(dict(case,ticket=x) for x in
                         (math.nextafter(c,0.),c,math.nextafter(c,math.inf)))
        edges.extend(dict(p,exit_admission=j) for j in (math.nextafter(1.,0.),2**-20))
    mixed = dict(market="Frequent early service",mode="mixed")
    edges.extend(dict(mixed,exit_admission=.75,ticket=c,fee=x)
                 for c in (.375,.375+2**-54) for x in (.749,.75,.751))
    edges.extend(dict(mixed,exit_admission=.5,xi=.875,continuation=205/256,fee=x)
                 for x in (0.,1/1024,13/128))
    edges.extend(dict(mixed,mode="taker",taker=1.,fee=x) for x in (0.,1/1024,.25))
    return {
        "support":dict(points=[dict(p,sign=s,visits=n) for p in points
                               for s in (-1,1) for n in (1,2,8)],
                       formula=endpoint,reference=settled_endpoint),
        "arrival-zero":dict(points=[dict(market="Sparse early service",mode="mixed",
                                         exit_admission=.5,xi=x) for x in (7/8,15/16,31/32)],
                            formula=arrival_zero,reference=fifo_zero),
        "cash":dict(points=changes+scaled+ties+balanced+edges,
                    formula=lambda p:calc(p)["m"]*market(p).grid.cash_unit,
                    reference=lambda p:live(p).cumulants(1)[0]*market(p).decision),
        "variance":dict(points=points+scaled+balanced+edges,formula=lambda p:calc(p)["V"]*market(p).grid.cash_unit**2,
                        reference=lambda p:live(p).cumulants(2)[1]*market(p).decision),
        "clip":dict(points=points,formula=lambda p:calc(p)["m"],
                    reference=lambda p:live(p,2).cumulants(1)[0]*market(p).decision),
        "calendar":dict(points=points+scaled,formula=lambda p:calc(p)["occupancy"],reference=calendar),
        "relaxation":dict(points=points+resets,formula=relaxation,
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
