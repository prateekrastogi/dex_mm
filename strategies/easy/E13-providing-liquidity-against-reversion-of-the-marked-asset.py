"""E13. Price the expected return of the actual perpetual mark toward its anchor."""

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


_number = fw._band_input
_ratio = fw._band_number


def policy(state, env, mode, *, clip=1, speed=None):
    """One decision per publication. Unconfirmed tickets occupy their original capacity."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if type(clip) is not int or clip < 1 or (speed is not None and (not _number(speed) or speed < 0)):
        raise ValueError("positive whole clip and nonnegative reversion speed required")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1", exact_dates=True) if routed else state
    law = env.anchor_session
    if (law is None or not isinstance(view, fw.PathObservation)
            or not isinstance(view.image, fw.MarketImage)
            or env.grid.price_origin or env.batch_interval or env.matching != "continuous"
            or not all(map(_number,(env.kappa,env.half_spread))) or min(env.kappa,env.half_spread) <= 0):
        return ()
    image = view.image
    if (not fw.renewed_fixed_book(image, env)
            or not all(map(_number,(image.source,view.time)))):
        return ()
    touch, mark = image.touch, image.perp_mark
    tick = _ratio(env.grid.tick)
    deviation = _ratio(law.center)-_ratio(mark)
    if (abs(deviation) != law.distance*tick or touch.ask-touch.bid not in (2, 8)
            or (touch.ask+touch.bid)*tick != 2*_ratio(mark)):
        return ()
    source = _ratio(image.source)
    elapsed = _ratio(view.time) - source - _ratio(env.observation_delay)
    cutoff = source + 3*_ratio(law.period)/4
    if not 0 <= elapsed < _ratio(env.decision):
        return ()
    # During delivery the published mark is fixed. Only the next update can revalue the lot.
    if speed is None:
        reduction = 2*_ratio(law.flip)
    else:
        reduction = _ratio(-math.expm1(-float(fw._grid_scalar(speed))*law.period))
    change = reduction*deviation
    width = 1/(_ratio(env.kappa)*_ratio(env.half_spread))

    def sizes(q, cap, observation):
        return min(clip, cap-q), min(clip, cap+q)

    orders = fw.fixed_band_orders(view,env,mode,1,width,sizes,center_shift=change,good_through=cutoff)
    return tuple(fw.RoutedIntent("P1",o) for o in orders) if routed else orders


def additional_markets():
    return {name:fw.anchor_preset(name,narrow=x,arrival=a,informed=xi,inclusion=j,message=c)
            for name,x,a,xi,j,c in (
                ("Wide quotes",1/8,7/8,5/8,7/8,1/8),
                ("Costly submissions",11/16,7/8,9/16,9/16,3/8),
                ("Urgent sales and buys",.84,.995,.005,9/16,1/8))}


def _kernel(env,mode,algorithm=policy):
    model = fw.AnchorRound(env.decision)
    return fw.compile_policy(model,model.states(env),env,mode,algorithm)


def experiment(env,mode):
    if env.anchor_session is not None:
        model = fw.AnchorRound(env.decision)
        states = model.states(env)
        options = model.timing(env,mode,policy)
        options["roi_options"] = {d:dict(max_enumeration_ops=10, max_lattice_bins=bins,
                                          wrap_tolerance=1e-14)
                                  for d,bins in ((1,16384),(30,131072))}
        start = "flat on the narrow book with mark five ticks below the public anchor"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded",upper="bounded",constant_wealth_path=True,
                                 basis="no fixed anchor for the marked instrument"),
                       convexity_at=lambda h:dict(status="exact",beta=0.,gamma=0.))
        start = "flat without an anchored contract, no pending orders"
    lot = env.grid.lot
    capital = fw.position_capital("perpetual",-lot,lot,env.capital_mark,env.initial_margin)
    trial = dict(initial=0,starting_state=start,horizon_seconds=8*env.decision,
                 cash_unit="currency",tilt_unit="1/currency",
                 tilts=(-.08,-.06,-.04,-.02,.02,.04,.06,.08),
                 paths=65536 if env.anchor_session else 64,seed=130061)
    return dict(kind="finite",model=model,states=states,initial=0,capital=capital,
                profile_options=options,supplement=supplement,trial=trial)


def _ticket(env):
    """Actual per-ticket debit in units of one tick on one lot."""
    return Fraction(env.new_cost)/(_ratio(env.grid.tick)*_ratio(env.grid.lot))


def _terms(env,mode,shift=0):
    """Eligible fill and anchor proceeds by width. Shift both fees in ticks."""
    law = env.anchor_session
    tick = _ratio(env.grid.tick)
    maker = _ratio(env.maker_fee)/tick+shift
    taker = _ratio(env.taker_fee)/tick+shift
    x,a,j = map(_ratio,(law.narrow,law.arrival,law.inclusion))
    passive = j*a*(1-_ratio(env.informed_probability))
    for b,w in ((1,x),(4,1-x)):
        cross = mode != "maker" and b+taker <= Fraction(7,2)
        if cross:
            f = j
            gain = law.distance-b-Fraction(env.taker_fee)/tick-shift
        else:
            k = min(b-1,math.floor(Fraction(7,2)-maker))
            f = passive if mode != "taker" and k > -b else 0
            gain = law.distance-k-Fraction(env.maker_fee)/tick-shift
        yield w,f,gain,cross


def _totals(env,mode,shift=0):
    terms = tuple(_terms(env,mode,shift))
    F = sum(w*f for w,f,_,_ in terms)
    G = sum(w*f*g for w,f,g,_ in terms)
    x = sum(w for w,_,_,cross in terms if cross)
    return F,G,x


def _edge(env,mode,shift=0):
    """Mean per visit at the frozen 4.5-tick forecast, starting flat."""
    F,G,x = _totals(env,mode,shift)
    u,c = _ratio(env.anchor_session.flip),_ticket(env)
    if not F:
        return -c*x if mode=="taker" else -2*c
    h = u/(3*u+(1-2*u)*F)
    return 2*h*(G-c*x) if mode=="taker" else 2*h*G-c*(1+h)


def _risk_and_clip(env,mode,clip=1):
    """Eliminate the endpoint term in long-run variance only. Evaluate the two-lot marginal."""
    law = env.anchor_session
    u,c = _ratio(law.flip),_ticket(env)
    F,G,x = _totals(env,mode)
    taking = mode=="taker"
    if not F:
        return (x*(1-x)*c*c if taking else 0),0
    if not u:
        # The first fill aligns forever. Only the opposite post can cost a ticket.
        return 0,0
    h = u/(3*u+(1-2*u)*F)
    m = _edge(env,mode)
    r0 = G-c*(x if taking else 2)
    t = x*_ratio(law.inclusion)/F
    gain = law.distance-1-Fraction(env.taker_fee)/_ratio(env.grid.tick)
    extra = h*t*(m-r0+F*gain)/(1-h*t)
    if clip >= 2:
        m += extra
    else:
        t = 0
    opposed = h/(1-h*t)
    flat = opposed*(1-t)
    H = (m-r0)/F
    d = ((0 if taking else -c)-m)/u
    v = {-1:H-(1-u)*d,0:0,1:H+u*d}
    V = u*(1-u)*d*d*(1-flat)
    for z,pi in ((-1,opposed),(0,flat),(1,1-opposed-flat)):
        for w,f,g,cross in _terms(env,mode):
            f = f if z < 1 else 0
            count = int(cross and z < 1) if taking else 2-abs(z)
            fill = 2 if clip >= 2 and z == -1 and cross else 1
            for lot,mass in ((0,1-f),(fill,f)):
                if mass:
                    after = z+lot
                    r = lot*g-c*count-m+(1-u)*v[after]+u*v[-after]-v[z]
                    V += pi*w*mass*r*r
    return V,extra


def _fee_intervals(env,mode):
    """Reprice through all tick crossings. Each right boundary belongs to its left cell."""
    parts = []
    lo = 0
    for hi in map(_ratio,(.375,1.375,2.25,2.375,3.375,4.375,5.375,6.375)):
        m = _edge(env,mode,hi)
        f = _totals(env,mode,hi)[0]
        u = _ratio(env.anchor_session.flip)
        slope = 2*f*u/(3*u+(1-2*u)*f) if f else 0
        if slope and m+slope*(hi-lo)>0:
            end = min(hi,hi+m/slope)
            if parts and parts[-1][1]==lo and parts[-1][2]:
                parts[-1] = parts[-1][0],end,m>0
            else:
                parts.append((lo,end,m>0))
        lo = hi
    labels = {x:f"{float(x):.8g}" for lo,hi,_ in parts for x in (lo,hi)}
    if len(set(labels.values())) < len(labels):
        labels = {x:str(x) for x in labels}
    return " ∪ ".join(("[" if lo==0 else "(")+f"{labels[lo]},{labels[hi]}"+("]" if closed else ")")
                      for lo,hi,closed in parts) or "none"


def supplement(env,mode,algorithm,profile):
    resources = {"Time per event":"1 image, ≤2 fee and lot tests, ≤2 tickets",
                 "Memory":"1 signed holding, ≤2 pending tickets",
                 "Offline cost":"0 s policy solve"}
    law = env.anchor_session
    if law is None:
        idle = "zero gain, no published anchor, elasticity undefined"
        return {**resources,"Capacity":"no eligible lots, zero increment, undefined elasticity",
                "Volatility sensitivity":idle,"Toxicity sensitivity":idle,"Flow sensitivity":idle,
                "Fee sensitivity":idle,"Interval sensitivity":idle,"Latency class":"none"}
    u,a,j,L = map(_ratio,(law.flip,law.arrival,law.inclusion,law.period))
    xi,c = _ratio(env.informed_probability),_ticket(env)
    taker_ticks = Fraction(env.taker_fee)/_ratio(env.grid.tick)
    U = env.grid.cash_unit
    F,G,x = _totals(env,mode)
    m = _edge(env,mode)
    V,extra = _risk_and_clip(env,mode)
    if not (m>0 and math.isclose(m*U,L*profile["edge"],rel_tol=1e-10)
            and math.isclose(V*U**2,L*profile["variance"],rel_tol=1e-10)):
        raise ArithmeticError("anchor rates disagree with the execution ledger")
    D = 3*u+(1-2*u)*F
    h = u/D
    # Multiplying m by D leaves an affine function of a(1-xi), or of u separately.
    taker = mode=="taker"
    charges = 0 if taker else c
    Gp = G-x*j*(law.distance-1-taker_ticks)
    Fp = F-x*j
    slope = 2*u*Gp-(1-2*u)*Fp*(charges+m)
    flow = slope/(D*m)
    vol = 2*F*(m+charges)/(D*m)
    u_zero = charges*F/(2*G-4*c+2*c*F) if not taker else 0.
    loss = slope+(1-2*u)*Fp*m
    a_break = "none"
    xi_break = "none"
    if loss>0 and m*D<=loss:
        a_break = f"{float(a*(1-m*D/loss)):.8g}"
        xi_break = f"{float(xi+(1-xi)*m*D/loss):.8g}"
    if xi:
        toxicity = f"E={float(-xi*flow/(1-xi) if flow else 0.):.8g}"
    else:
        right = -slope*U/(D*L) if Fp else 0.
        toxicity = f"E undefined at zero, right slope {right:.8g}/s"
    side = "left " if a==1 else ""
    return {**resources,
            "Capacity":f"1→2 Δμ={extra*U/L:.8g}/s, E={float(extra/m):.8g}, plateau at {2 if x else 1} lot(s)",
            "Volatility sensitivity":f"E={float(vol):.8g}, RMS break {2*law.distance*math.sqrt(u_zero):.8g} ticks",
            "Toxicity sensitivity":f"{toxicity}, ξ break {xi_break}",
            "Flow sensitivity":f"{side}E={float(flow):.8g}, a break {a_break}",
            "Fee sensitivity":f"E={float(-taker_ticks*2*h*F/m):.8g}, positive for added ticks {_fee_intervals(env,mode)}",
            "Interval sensitivity":f"at {float(L):g} s E undefined, both limits μ/4={m*U/(4*L):.8g}/s",
            "Latency class":"min, positive through 300 s on rational timers"}


def definitions():
    result = {}
    for mode in fw.MODE_NAMES:
        maker, taker = mode=="maker",mode=="taker"
        roi = ("From flat, positive orientation and narrow book, invert row zero of M(θ)ⁿ1 "
               "on the eighth-tick lattice. Divide order r cash cumulants by Cʳ. "
               "Use strict loss and fractional worst 5%.")
        asymptote = ("As n=T/L grows at fixed active inputs, mean +Θ(nmU/C), SD +Θ(√(nV)U/C), "
                     "skew +Θ(n⁻½), excess ±Θ(n⁻¹) with sign of c₄. Negative log loss +Θ(nLι). "
                     "Outer quantiles and ES05 differ from mean by ±Θ(SD) and −Θ(SD), median by o(SD). "
                     "Idle ROI 0, standardized moments undefined.")
        result[mode] = {
            "Edge rate":("mU/L with m="+("2h(G−cx)." if taker else "2hG−c(1+h)."),
                         "Signed Θ((c*−c)U/L) about the message break at fixed x,F,u. Idle 0.","exact"),
            "Sources of edge":("At each width pay actual spread and fee on 2h f expected lots. "
                               "Mark adds 2hFB. Subtract c EN. No basis, settlement or reward.",
                               "Execution and fees −Θ(FU/L) here, inventory +Θ(BFU/L), "
                               "tickets −Θ(c EN U/L) at fixed positive u. Idle 0.","exact"),
            "Variance rate":("VU²/L using the corrected second moment in §8.",
                             "+Θ(U²/L) near c*, including ticket failures. Idle 0.","exact"),
            "Sharpe rate":("m/√(LV) for V>0.",
                           "Signed Θ((c*−c)/√L) near c*. Idle undefined.","exact"),
            "Signed skew time":("sgn(c₃)c₃²/c₂³, cᵢ from log spectral radius per second.",
                                "+Θ(L) near each active row. Idle undefined.","numeric"),
            "Kurtosis time":("c₄/c₂² using the same marked law.",
                             "Θ(L), positive on Wide, otherwise negative except Costly maker. Idle undefined."
                             if maker else "Θ(L), positive on Wide and negative elsewhere. Idle undefined.","numeric"),
            "Terminal loss exponent":("−min log ρ(M(θ))/L for θ≤0.",
                                      "+Θ(m²/(LV)) as m↓0. Infinite at rest.","numeric"),
            "Drawdown exponent":("Positive R solving ρ(M(−R))=1, current drawdown.",
                                 "+Θ(m/(UV)) as m↓0. Infinite at rest.","numeric"),
            "Tail class":("Finite trades, bounded tickets, two possible mark levels.",
                          "Support endpoints ±Θ(nU) at active inputs. Idle wealth constant.","exact"),
            "Decision-horizon convexity":("Stationary β=0, Γ=E[z+ℓ] z₀/(B tick).",
                                           "Positive Θ(F z₀/(uB tick)) on these rows. Idle both 0.","exact"),
            "Relaxation-horizon convexity":("β=0, Γ=2 Cov(Y,X²)/Var(X²), including any paid prefix.",
                                             "Positive Θ(z₀/tick) near the active points. Idle τ absent.","exact"),
            "Inventory":("Calendar law h at 0 and (1−h)/2 per sign. RMS z₀√(1−h). "
                         "Bound z₀, τ=−L/log(second modulus).",
                         "RMS and cap +Θ(z₀), τ +Θ(L/F) as F↓0 at fixed u. Idle zero, no τ.","exact"),
            "Capital":("C=m_init P₀ z₀ on operating credit.",
                       "+Θ(m_init P₀ z₀) even on an unused account.","exact"),
            "One-day ROI":(roi,asymptote,"numeric"),
            "Thirty-day ROI":(roi,asymptote,"numeric"),
            "Capacity":("Right increment (m₂−m)U/L at fixed position cap. E=(m₂−m)/m.",
                        ("Zero. Single customer takes one." if maker else
                         "Positive Θ(h x j U/L) here, zero beyond two.")+" Idle undefined E.","exact"),
            "Volatility sensitivity":("Vary RMS 2B√u holding the forecast fixed. E=2F(m+c₊)/(Dm).",
                                      ("Positive Θ(F/D), break at zero." if taker else
                                       "Positive Θ(F(1+c/m)/D), break scales with B at fixed u and costs.")+
                                      " Idle E undefined.","exact"),
            "Toxicity sensitivity":("Change informed incidence ξ. E=−ξ Eₐ/(1−ξ).",
                                    ("Zero, no break." if taker else "Negative Θ(ξ Eₐ/(1−ξ)) here. "
                                     "Break at the affine numerator zero if attainable.")+" Idle E undefined.","exact"),
            "Flow sensitivity":("Scale one-customer probability a. Eₐ from §8.",
                                ("Zero, no break." if taker else "Positive Θ(a(1−ξ)/m) near the active rows. "
                                 "Break distance Θ(a/Eₐ) near a simple zero.")+" Idle E undefined.","exact"),
            "Fee sensitivity":("Increase both fees by (s−1)f_T ticks. E=−2hF f_T/m at s=1.",
                               "Negative Θ(F f_T/m), local break distance Θ(m/F) ticks or a price step. Idle E undefined.","exact"),
            "Interval sensitivity":("Count first timers admitted by expiry. At Δ=L compare both limits.",
                                    "Drop −Θ(mU/L) either way, no elasticity. Idle gain 0.","exact"),
            "Latency class":("Largest profitable Δ on rational timers through 300 s with physical clocks fixed.",
                             "Minutes at active inputs, μ at least Θ(mU/Δ) for Δ≥L here. Idle none.","exact"),
            "Time per event":("Two reservation tests plus reconciliation.","Θ(1) on the declared book.","exact"),
            "Memory":("Signed quantity and two outstanding instructions.","Θ(1) beyond the snapshot.","exact"),
            "Offline cost":("Read published contract and clip.","Θ(1) setup, no numerical solve.","exact")}
    return result


def claims():
    markets = additional_markets()
    points = [dict(market=n,mode=m) for n in markets for m in fw.MODE_NAMES]

    def data(p):
        env = markets[p["market"]]
        if "tick" in p:
            env = fw.service_grid(env,p["tick"],p["lot"])
        shift = _ratio(p.get("fee",0))*_ratio(env.grid.tick)
        law = replace(env.anchor_session,**{k:p[k] for k in
                      ("arrival","flip","narrow","inclusion") if k in p})
        return replace(env,anchor_session=law,maker_fee=float(_ratio(env.maker_fee)+shift),
                       taker_fee=float(_ratio(env.taker_fee)+shift),
                       new_cost=p.get("ticket",env.new_cost),
                       informed_probability=p.get("xi",env.informed_probability))

    @lru_cache(None)
    def measured(env,mode,clip):
        # Freeze the forecast when changing the physical switch probability.
        algo = partial(policy,clip=clip,speed=math.log(10)/env.decision)
        k = _kernel(env,mode,algo)
        if env.grid == fw.Grid(1.):
            # Every mass in these small tests lies on a known rational lattice.
            # Recover it from the shared matcher and retain the actual debits.
            law = env.anchor_session
            scale = math.prod(_ratio(p).denominator for p in (
                law.inclusion,law.arrival,env.informed_probability,law.flip,law.narrow))
            masses = [Fraction(round(w*scale),scale) for w in k.weight]
            if scale > 2**38 or any(p <= 0 or abs(p-Fraction(w)) > Fraction(1,2**42)
                                    for p,w in zip(masses,k.weight)):
                raise ArithmeticError("unresolved anchor probability")
            totals = [0]*k.n
            for i,p in zip(k.source,masses):
                totals[i] += p
            if any(p != 1 for p in totals):
                raise ArithmeticError("incomplete anchor mass")
            k = fw.AdditiveKernel(k.n,k.source,k.destination,masses,k.reward,k.move,
                                  labels=k.labels,block_seconds=k.block_seconds,
                                  inventory=k.inventory,endpoint_only=True)
        _,live = k._reachable_kernel([0])
        # Only stationary moments discard a geometric wait for the first fill.
        if not live.irreducible:
            common = set.intersection(*(set(live._reach([i],live._out)) for i in range(live.n)))
            if not common:
                raise ArithmeticError("no unique operating class")
            live = live._closed_subkernel(np.array(sorted(common)))
        return live

    def rate(p,order,clip=1):
        env = data(p)
        return measured(env,p["mode"],clip).cumulants(order)[-1]*env.decision/env.grid.cash_unit**order

    def duration(p):
        env = data(p)
        F = _totals(env,p["mode"])[0]
        rho = 1-2*env.anchor_session.flip
        t = 1-F/2+rho*(1-1.5*F)
        return -env.decision/math.log((t+math.sqrt(t*t-4*rho*(1-F)**2))/2)

    def curvature(p):
        env = data(p)
        u = env.anchor_session.flip
        F = _totals(env,p["mode"])[0]
        return F/((3*u+(1-2*u)*F)*env.anchor_session.distance)

    def projection(p):
        k = measured(data(p),p["mode"],1)
        return fw.joint_convexity(k,k.block_seconds,k.stationary())["gamma"]

    changes = [dict(p,**change) for p in points for change in (
        {},{"arrival":.55},{"arrival":1.},{"xi":0.},{"xi":.32},{"xi":.83},{"flip":.18},{"flip":.49},
        *({"fee":fee} for fee in (.125,.375,.37501,1.375,2.25,2.25001,2.375,3.375,
                                   3.37501,4.375,5.375,6.375,6.37501)))]
    scaled = points + [dict(p,tick=tick,lot=lot) for p in points
                       for tick,lot in ((.1,.7),(.003,.01),(.01,10.))]
    limits = [dict(p,**change) for p in points for change in (
        {"inclusion":0.},{"arrival":0.},{"xi":1.},{"narrow":0.},{"narrow":1.},
        {"flip":0.},{"flip":0.,"inclusion":0.})]
    def double(env,mode):
        return _edge(env,mode)+_risk_and_clip(env,mode)[1]

    single,reverse = [],[]
    for p in points:
        env,mode = data(p),p["mode"]
        for group,mean in ((single,_edge),(reverse,double)):
            gross = mean(replace(env,new_cost=0),mode)
            after = mean(replace(env,new_cost=1),mode)
            c = float(gross/(gross-after))
            group.extend(dict(p,ticket=z) for z in
                         (math.nextafter(c,0.),c,math.nextafter(c,math.inf)))
    # Exactly zero at 3/8, positive again after retreating a tick.
    gap = dict(market="Wide quotes",mode="maker",narrow=109/128,arrival=.75,
               xi=.125,inclusion=3/8,ticket=63/128)
    single.extend(dict(gap,fee=z) for z in (.374,.375,.376))
    return {
        "cash":dict(points=changes+scaled[len(points):]+limits+single,
                    formula=lambda p:_edge(data(p),p["mode"]),reference=lambda p:rate(p,1)),
        "variance":dict(points=scaled+limits+single,formula=lambda p:_risk_and_clip(data(p),p["mode"])[0],
                        reference=lambda p:rate(p,2)),
        "reversal":dict(points=scaled+limits+reverse,formula=lambda p:_risk_and_clip(data(p),p["mode"],2)[0],
                        reference=lambda p:rate(p,2,2)),
        "clip":dict(points=scaled+limits+reverse,formula=lambda p:double(data(p),p["mode"]),
                    reference=lambda p:rate(p,1,2)),
        "relaxation":dict(points=points,formula=duration,
                          reference=lambda p:measured(data(p),p["mode"],1).relaxation()),
        "curvature":dict(points=points,formula=curvature,reference=projection),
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
