"""E13. Price the expected return of the actual perpetual mark toward its anchor."""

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


def _finite(x):
    return isinstance(x, Real) and not isinstance(x, bool) and math.isfinite(x)


@lru_cache(maxsize=64,typed=True)
def _ratio(x):
    return Fraction(str(x))


def policy(state, env, mode, *, clip=1, speed=None):
    """One decision per publication. Unconfirmed tickets occupy their original capacity."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if type(clip) is not int or clip < 1 or (speed is not None and (not _finite(speed) or speed < 0)):
        raise ValueError("positive whole clip and nonnegative reversion speed required")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.books.get("P1") if routed else state
    law = env.anchor_session
    if law is None or view is None or view.orders or view.image is None:
        return ()
    image = view.image
    account, touch, mark = image.account, image.touch, image.perp_mark
    if (not isinstance(account, fw.PrivateAccountImage) or account.stopped or account.tier_eligible
            or account.fee_until is not None or not isinstance(touch, fw.Touch) or image.own_displayed
            or any(not isinstance(n, Integral) or isinstance(n, bool) for n in (touch.bid,touch.ask))
            or not all(map(_finite, (mark, view.inventory, image.source, view.time, account.source,
                                     account.message_reset, env.kappa, env.half_spread)))
            or not 0 <= image.source == account.source < account.message_reset
            or not isinstance(account.message_slots, Integral) or isinstance(account.message_slots, bool)
            or not 0 <= account.message_slots <= env.max_messages
            or (account.maker_fee, account.taker_fee) != (env.trading_fee("maker"), env.trading_fee("taker"))
            or min(env.kappa,env.half_spread) <= 0 or env.batch_interval or env.matching != "continuous"
            or not image.bids or image.bids[0] != (touch.bid,touch.bid_lots)
            or not image.asks or image.asks[0] != (touch.ask,touch.ask_lots)):
        return ()
    elapsed = _ratio(view.time) - _ratio(image.source) - _ratio(env.observation_delay)
    cutoff = float(_ratio(image.source) + 3*_ratio(law.period)/4)
    if not 0 <= elapsed < _ratio(env.decision):
        return ()
    # During delivery the published mark is fixed. Only the next update can revalue the lot.
    reduction = 2*_ratio(law.flip) if speed is None else _ratio(-math.expm1(-speed*law.period))
    change = reduction*(_ratio(law.center)-_ratio(mark))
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


def _terms(env,mode):
    """Probability and anchor-valued proceeds conditional on room to trade, by width."""
    law = env.anchor_session
    for b,w in law.widths():
        cross = mode != "maker" and b+env.taker_fee <= 3.5
        if cross:
            f = law.inclusion
            gain = law.distance-b-env.taker_fee
        else:
            k = min(b-1,math.floor(_ratio(3.5)-_ratio(env.maker_fee)))
            f = (law.inclusion*law.arrival*(1-env.informed_probability)
                 if mode != "taker" and k > -b else 0.)
            gain = law.distance-k-env.maker_fee
        yield w,f,gain,cross


def _totals(env,mode):
    terms = tuple(_terms(env,mode))
    F = sum(w*f for w,f,_,_ in terms)
    G = sum(w*f*g for w,f,g,_ in terms)
    x = sum(w for w,_,_,cross in terms if cross)
    return F,G,x


def _edge(env,mode):
    """Mean per visit in the 4.5-tick forecast cell, at any nonnegative common fee bump."""
    F,G,x = _totals(env,mode)
    u,c = env.anchor_session.flip,env.new_cost
    if F == 0:
        return 0. if mode == "taker" else -2*c
    h = u/(3*u+(1-2*u)*F)
    return 2*h*(G-c*x) if mode=="taker" else 2*h*G-c*(1+h)


def _risk_and_clip(env,mode):
    """Eliminate the endpoint term in long-run variance only. Evaluate the two-lot marginal."""
    law = env.anchor_session
    u,c = law.flip,env.new_cost
    F,G,x = _totals(env,mode)
    h = u/(3*u+(1-2*u)*F)
    m = _edge(env,mode)
    taking = mode=="taker"
    H = (m-G+c*(x if taking else 2))/F
    d = ((0 if taking else -c)-m)/u
    v = {-1:H-(1-u)*d,0:0.,1:H+u*d}
    V = u*(1-u)*d*d*(1-h)
    for z,pi in ((-1,h),(0,h),(1,1-2*h)):
        for w,f,g,cross in _terms(env,mode):
            f = f if z < 1 else 0.
            count = int(cross and z < 1) if taking else 2-abs(z)
            for lot,mass in ((0,1-f),(1,f)):
                if mass:
                    after = z+lot
                    r = lot*g-c*count-m+(1-u)*v[after]+u*v[-after]-v[z]
                    V += pi*w*mass*r*r
    t = x*law.inclusion/F
    extra = h*t*F*(H+law.distance-1-env.taker_fee)/(1-h*t)
    return V,extra


def _fee_intervals(env,mode):
    """Reprice through all tick crossings. Each right boundary belongs to its left cell."""
    parts = []
    lo = 0.
    for hi in (.375,1.375,2.25,2.375,3.375,4.375,5.375,6.375):
        e = replace(env,maker_fee=env.maker_fee+hi,taker_fee=env.taker_fee+hi)
        m = _edge(e,mode)
        f = _totals(e,mode)[0]
        u = e.anchor_session.flip
        slope = 2*f*u/(3*u+(1-2*u)*f)
        if slope and m+slope*(hi-lo)>0:
            end = min(hi,hi+m/slope)
            if parts and parts[-1][1]==lo and parts[-1][2]:
                parts[-1] = parts[-1][0],end,m>0
            else:
                parts.append((lo,end,m>0))
        lo = hi
    return " ∪ ".join(("[" if lo==0 else "(")+f"{lo:.8g},{hi:.8g}"+("]" if closed else ")")
                      for lo,hi,closed in parts)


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
    u,a,j,L = law.flip,law.arrival,law.inclusion,law.period
    xi,c = env.informed_probability,env.new_cost
    F,G,x = _totals(env,mode)
    m = _edge(env,mode)
    V,extra = _risk_and_clip(env,mode)
    if not (m>0 and math.isclose(m,L*profile["edge"],rel_tol=1e-10)
            and math.isclose(V,L*profile["variance"],rel_tol=1e-10)):
        raise ArithmeticError("anchor rates disagree with the execution ledger")
    D = 3*u+(1-2*u)*F
    h = u/D
    # Multiplying m by D leaves an affine function of a(1-xi), or of u separately.
    taker = mode=="taker"
    charges = 0. if taker else c
    Gp = G-x*j*(law.distance-1-env.taker_fee)
    Fp = F-x*j
    slope = 2*u*Gp-(1-2*u)*Fp*(charges+m)
    flow = slope/(D*m)
    vol = 2*F*(m+charges)/(D*m)
    u_zero = charges*F/(2*G-4*c+2*c*F) if not taker else 0.
    loss = slope+(1-2*u)*Fp*m
    a_break = "none"
    xi_break = "none"
    if loss>0 and m*D<=loss:
        a_break = f"{max(0.,a*(1-m*D/loss)):.8g}"
        xi_break = f"{min(1.,xi+(1-xi)*m*D/loss):.8g}"
    toxicity = -xi*flow/(1-xi) if flow else 0.
    return {**resources,
            "Capacity":f"1→2 Δμ={extra/L:.8g}/s, E={extra/m:.8g}, plateau at {2 if x else 1} lot(s)",
            "Volatility sensitivity":f"E={vol:.8g}, RMS break {2*law.distance*math.sqrt(u_zero):.8g} ticks",
            "Toxicity sensitivity":f"E={toxicity:.8g}, ξ break {xi_break}",
            "Flow sensitivity":f"E={flow:.8g}, a break {a_break}",
            "Fee sensitivity":f"E={-env.taker_fee*2*h*F/m:.8g}, positive for added ticks {_fee_intervals(env,mode)}",
            "Interval sensitivity":f"at {L:g} s E undefined, both limits μ/4={m/(4*L):.8g}/s",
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
        d = p.get("fee",0.)
        law = replace(env.anchor_session,**{k:p[k] for k in ("arrival","flip") if k in p})
        return replace(env,anchor_session=law,maker_fee=env.maker_fee+d,taker_fee=env.taker_fee+d,
                       informed_probability=p.get("xi",env.informed_probability))

    @lru_cache(None)
    def measured(env,mode,clip):
        # For the volatility intervention quote the original estimate throughout.
        algo = partial(policy,clip=clip,speed=math.log(10)/env.decision)
        k = _kernel(env,mode,algo)
        _,live = k._reachable_kernel([0])
        if clip==2 and mode=="taker":
            live = live._closed_subkernel(np.flatnonzero(live.inventory))
        return live

    def rate(p,order,clip=1):
        env = data(p)
        return measured(env,p["mode"],clip).cumulants(order)[-1]*env.decision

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
        {},{"arrival":.55},{"arrival":1.},{"xi":.32},{"xi":.83},{"flip":.18},{"flip":.49},
        *({"fee":fee} for fee in (.125,.375,.37501,1.375,2.25,2.25001,2.375,3.375,
                                   3.37501,4.375,5.375,6.375,6.37501)))]
    return {
        "cash":dict(points=changes,formula=lambda p:_edge(data(p),p["mode"]),
                    reference=lambda p:rate(p,1)),
        "variance":dict(points=points,formula=lambda p:_risk_and_clip(data(p),p["mode"])[0],
                        reference=lambda p:rate(p,2)),
        "clip":dict(points=points,formula=lambda p:(_edge(data(p),p["mode"])
                    +_risk_and_clip(data(p),p["mode"])[1]),reference=lambda p:rate(p,1,2)),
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
