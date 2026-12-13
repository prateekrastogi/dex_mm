"""E11. Restore a deleted best only on the evidence of an outside cancellation."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import math
import json
from numbers import Integral, Real
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _r(value):
    return Fraction(str(value))


def policy(state, env, mode, *, clip=1, adverse=.25, margin=.25):
    """One opportunity per removal report. Protect every fill at the delivered prices."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown trading mode")
    if type(clip) is not int or clip<1 or not (0<=adverse<math.inf and 0<margin<math.inf):
        raise ValueError("positive whole-lot size, nonnegative haircut and positive margin required")
    routed = isinstance(state,fw.PortfolioObservation)
    view = state.books.get("P1") if routed else state
    if view is None or view.orders or view.image is None:
        return ()
    image = view.image
    event,book,account = image.removal,image.touch,image.account
    if (not isinstance(event,fw.InsideRemoval) or event.cause!="cancel" or not isinstance(book,fw.Touch)
            or image.own_displayed or not isinstance(account,fw.PrivateAccountImage)
            or account.stopped or account.tier_eligible or account.fee_until is not None
            or env.batch_interval or env.matching!="continuous"):
        return ()
    if (not all(isinstance(t,Real) and not isinstance(t,bool) and math.isfinite(t) for t in
                (event.source,image.source,account.source,view.time,account.message_reset,view.inventory))
            or account.source!=image.source or event.source!=image.source or event.source<0
            or not isinstance(account.message_slots,Integral) or isinstance(account.message_slots,bool)
            or not 0<=account.message_slots<=env.max_messages or account.message_reset<=image.source
            or not image.bids or image.bids[0]!=(book.bid,book.bid_lots)
            or not image.asks or image.asks[0]!=(book.ask,book.ask_lots)
            or min(env.max_orders,env.max_messages)<1
            or (view.time<account.message_reset and account.message_slots<1)):
        return ()
    fields = (event.side,event.tick,event.contra,book.bid,book.ask)
    if not all(isinstance(v,Integral) and not isinstance(v,bool) for v in fields):
        return ()
    e,old,opposite,bid,ask = map(int,fields)
    if e not in (-1,1) or e*(opposite-old)<=0 or not bid<old<ask:
        return ()
    # Only the first timer on or after delivery may spend this opportunity.
    age = _r(view.time)-_r(event.source)-_r(env.observation_delay)
    period = env.vacancy_session.period if env.vacancy_session else env.decision
    cutoff = float(_r(event.source)+3*_r(period)/4)
    if not 0<=age<_r(env.decision) or env.effect_at(view.time)>cutoff:
        return ()
    g = env.grid
    if view.inventory not in (-g.lot,0.,g.lot) or g.lot>env.size_benchmark:
        return ()
    n = min(clip,1-e*int(view.inventory/g.lot))
    if not n:
        return ()
    if n==2 and _r(g.units(2))!=2*_r(g.lot):
        n = 1
    maker,taker = env.trading_fee("maker"),env.trading_fee("taker")
    if (maker.fraction or taker.fraction or taker.per_share<max(0.,maker.per_share)
            or (maker,taker)!=(account.maker_fee,account.taker_fee)):
        return ()
    # Compute in ticks. Fair value for an accepted share is the prior midpoint
    # less the projected move against it. Reserve a further margin before messages.
    allowance = Fraction(e*(opposite-old),2)-_r(adverse)-_r(margin)
    tick = _r(g.tick)
    if _r(maker.per_share)>allowance*tick:
        return ()
    contra = ask if e==1 else bid
    immediate = e*(contra-old)==1 and tick+_r(taker.per_share)<=allowance*tick
    price,fee = (contra,taker) if immediate else (old,maker)
    base,step = g._all_in_grid(e,fee)
    limit = base+price*step
    ticket = fw.mode_order(mode,e,limit,g.units(n),book,g,maker,taker,good_through=cutoff)
    if ticket is None or (ticket.kind=="post_only" and ticket.limit!=old):
        return ()
    intent = fw.QuoteIntent(e,limit,g.units(n),good_through=cutoff)
    return (fw.RoutedIntent("P1",intent),) if routed else (intent,)


def additional_markets():
    return {name:fw.vacancy_preset(name,cancellation=.75,near=.25,arrival=a,message=.125,news=1.)
            for name,a in (("Frequent follow-up",7/8),("Intermittent follow-up",3/16),
                           ("Rare follow-up",5/64))}


def _kernel(env,mode,algorithm=policy):
    model = fw.VacancyRound(env.decision)
    return fw.compile_policy(model,model.states(env),env,mode,algorithm)


def _weights(env,mode):
    """Post and take probabilities from flat, including both price cutoffs."""
    law = env.vacancy_session
    h,x = law.cancellation,law.near
    if env.maker_fee>1.5*env.grid.tick:
        return 0.,0.
    take = h*x if mode!="maker" and env.taker_fee<=.5*env.grid.tick else 0.
    return (0. if mode=="taker" else h-take),take


def _rates(env,mode):
    """Stationary gain, variance and fill probability from flat, in tick-lots per visit."""
    b,t = _weights(env,mode)
    a,h = env.vacancy_session.arrival,env.vacancy_session.cancellation
    f = b*a+t
    if not f:
        # Flat remains flat. Only a randomly submitted message changes wealth.
        return -b*env.new_cost,b*(1-b)*env.new_cost**2,0.
    c = env.new_cost
    j,p = env.informed_move,env.informed_probability
    P,I = 2-env.maker_fee,1-env.taker_fee
    k = b*(a*P-c)+t*(I-c)-j*a*p*(b+t)
    d = -k/(3*f)
    D2 = b*(a*(P-c)**2+(1-a)*c*c)+t*(I-c)**2
    DU = a*p*(b*(P-c)+t*(I-c))
    m = 2*k/3
    V = 2/3*(D2-j*DU+j*j*a*(1-h+h*p)+d*d*f-j*d*a*p*(b+t)+env.news_move**2)-m*m
    return m,V,f


def _double_mean(env,mode):
    b,t = _weights(env,mode)
    a = env.vacancy_session.arrival
    m,_,f = _rates(env,mode)
    if not f:
        return m
    held = 2*f/(2*f+b*a)
    extra = 1-env.taker_fee-a*env.informed_probability*env.informed_move
    return (1-held/2)*1.5*m+held*t*extra/2


def supplement(env,mode,algorithm,profile):
    resources = {"Time per event":"1 report, ≤1 priced side, ≤1 instruction",
                 "Memory":"1 signed holding and ≤1 unresolved ticket",
                 "Offline cost":"0 s numerical policy preparation"}
    law = env.vacancy_session
    if law is None:
        inactive = "0 gain without a certified removal, elasticity undefined"
        return {**resources,"Capacity":"no eligible lot, marginal gain 0, elasticity undefined",
                "Volatility sensitivity":inactive,"Toxicity sensitivity":inactive,
                "Flow sensitivity":inactive,"Fee sensitivity":inactive,
                "Interval sensitivity":inactive,"Latency class":"none"}

    b,t = _weights(env,mode)
    m,V,f = _rates(env,mode)
    a,p,j,c = law.arrival,env.informed_probability,env.informed_move,env.new_cost
    L = law.period
    if m<=0 or not (math.isclose(m,L*profile["edge"],rel_tol=1.e-10) and
                    math.isclose(V,L*profile["variance"],rel_tol=1.e-10)):
        raise ArithmeticError("positive-service calculations disagree with FIFO")
    gain = _double_mean(env,mode)-m if t else 0.
    slope = 2/3*(b*(2-env.maker_fee)-j*p*(b+t))
    root = a-m/slope
    flow = (f"positive {'above' if slope>0 else 'below'} {root:.8g}" if 0<=root<=1
            else "positive on [0,1]")
    loss = 2/3*j*a*p*(b+t)
    # Intersect each price cell with its linear profit half-space.
    boundary = .5-env.taker_fee
    cutoff = 1.5-env.maker_fee
    high = ""
    if mode!="maker":
        stop = min(boundary,1.5*m/f)
        high = f"[0,{stop:.8g}"+("]" if boundary<1.5*m/f else ")")
    if mode!="taker":
        start = 0. if mode=="maker" else boundary
        end = 2-env.maker_fee-j*p-c/a
        if end>start:
            suffix = f"{'[' if not high else '('}{start:.8g},{min(end,cutoff):.8g}"+(
                "]" if cutoff<end else ")")
            high = f"{high} ∪ {suffix}" if high else suffix
    return {**resources,
            "Capacity":f"1→2 Δμ={gain/L:.8g}/s, E={gain/m:.8g}, "
                       f"best {2 if gain>0 else 1} lot(s), flat beyond {2 if t else 1}",
            "Volatility sensitivity":f"J={env.news_move:g} ticks, E=0, no break for integer J≥0",
            "Toxicity sensitivity":f"E={-loss/m:.8g}, zero at move multiplier {1+m/loss:.8g}",
            "Flow sensitivity":f"a={a:.8g}, E={a*slope/m:.8g}, {flow}",
            "Fee sensitivity":f"E={-2*env.taker_fee*f/(3*m):.8g}, positive added ticks {high}",
            "Interval sensitivity":f"at {L:g} s both nearby limits μ/4={m/(4*L):.8g}/s, E undefined, "
                                   f"effect delay through {L/2:g} s",
            "Latency class":"min, positive through 300 s on rational timers"}


def experiment(env,mode):
    active = env.vacancy_session is not None
    if active:
        model = fw.VacancyRound(env.decision)
        states = model.states(env)
        options = model.timing(env,mode,policy)
        # Bound the omitted mass before inverting. Including remote, effectively
        # empty bins amplifies roundoff in the lower-tail cash sum.
        options["roi_options"] = {
            d:dict(max_enumeration_ops=10,max_lattice_bins=bins,wrap_tolerance=1e-14)
            for d,bins in ((1,16384),(30,131072))}
        start = "flat, bid deleted by cancellation, opposite unchanged, before first submission"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded",upper="bounded",constant_wealth_path=True,
                                 basis="no certified outside removal reaches a decision"),
                       convexity_at=lambda h:dict(status="exact",beta=0.,gamma=0.))
        start = "flat P1 account, empty ledger, no sequenced removal report"
    lot = env.grid.lot
    capital = fw.position_capital("perpetual",-lot,lot,env.capital_mark,env.initial_margin)
    trial = dict(initial=0,starting_state=start,horizon_seconds=8*env.decision,
                 cash_unit="currency",tilt_unit="1/currency",
                 tilts=(-.08,-.06,-.04,-.02,.02,.04,.06,.08),
                 paths=65536 if active else 64,seed=941011)
    return dict(kind="finite",model=model,states=states,initial=0,capital=capital,
                profile_options=options,supplement=supplement,trial=trial)


def definitions():
    tables = {}
    roi = ("Start flat on the far bid cancellation. At n=T/L use M(θ)ⁿ1 in that row. "
           "Scale cash cumulants by C⁻ʳ and invert the eighth-tick lattice for strict loss, "
           "quantiles and signed fractional ES05.")
    scale = ("At fixed positive m and large n, mean +Θ(nmU/C), SD +Θ(√(nV)U/C). "
             "Skew −Θ(n⁻½), excess +Θ(n⁻¹) on the three active rows. "
             "−log loss +Θ(nLι). Outer quantiles differ from mean by ±Θ(SD), median by o(SD), "
             "ES05 by −Θ(SD). Idle return 0, standardized moments undefined.")
    for mode in fw.MODE_NAMES:
        taking = mode=="taker"
        lot = ("Zero increment. One outside customer can take only one." if mode=="maker"
               else "Positive Θ(U/L) increment at two on these rows, zero thereafter.")
        tables[mode] = {
            "Edge rate":("2kU/(3L) from §8. U is one tick-lot.",
                         "Signed Θ(h·abs(c*−c)U/L) at fixed near share. Idle 0.","exact"),
            "Sources of edge":("Split each actual execution at the outside midpoint, "
                               "charge fees, messages, fill and carried marks. No funding or reward.",
                               "Spread ±Θ(fU/L) away from zeros, basis +Θ(fU/L), fees −Θ(fU/L) at fixed tariffs. "
                               "Mark loss −Θ(jK U/L), tickets −Θ((b+t)cU/L). Idle 0.","exact"),
            "Variance rate":("VU²/L, including the inventory correction and independent closing news.",
                             "+Θ(J²U²/L) at large news. +Θ(U²/L) at the ticket break. Idle 0.","exact"),
            "Sharpe rate":("m/√(LV) when V>0.",
                           "Signed Θ(h·abs(c*−c)/√L) near the break at fixed positive news. Idle undefined.","exact"),
            "Signed skew time":("sgn(c₃)c₃²/c₂³, cᵢ from log ρ(M)/L.",
                                 "−Θ(L) near these active inputs. Sign follows c₃. Idle undefined.","numeric"),
            "Kurtosis time":("c₄/c₂² from the same fixed policy.",
                             "+Θ(L) near these inputs. Sign follows c₄. Idle undefined.","numeric"),
            "Terminal loss exponent":("−min over θ≤0 of log ρ(M(θ))/L for strict loss.",
                                      "+Θ(m²/(LV)) as m↓0, infinite at rest.","numeric"),
            "Drawdown exponent":("Positive root of ρ(M(−R))=1 for stationary current drawdown.",
                                 "+Θ(m/(UV)) as m↓0, infinite at rest.","numeric"),
            "Tail class":("Finite support per visit and finitely many visits by T.",
                          "Repeatable news at a held lot gives endpoints ±Θ(nU). Idle 0.","exact"),
            "Decision-horizon convexity":("Stationary β=0, Γ=2 Cov(Y,X²)/Var(X²) over L.",
                                           "Γ negative Θ(lot/tick) near the three presets. Idle both 0.","exact"),
            "Relaxation-horizon convexity":("Same fit at τ with actual charges and partial fills through τ.",
                                             "β=0, Γ negative here, −Θ(lot/(n·tick)) over many visits at fixed inputs. "
                                             "No idle relaxation horizon.","exact"),
            "Inventory":("Uniform on −1,0,1 lots at every stage. RMS √(2/3) lots, τ=−L/log(1−f/2).",
                         "RMS and cap +Θ(lot), τ=+Θ(L/f) as f↓0. Idle 0 and no τ.","exact"),
            "Capital":("C=m_init P₀ z₀ for one funded lot on operating credit.",
                       "+Θ(m_init P₀ z₀) including at rest.","exact"),
            "One-day ROI":(roi,scale,"numeric"),
            "Thirty-day ROI":(roi,scale,"numeric"),
            "Capacity":("Δμ=μ₂−μ₁ on an unchanged signed cap, E=Δμ/μ₁. See §8.",
                        lot+" Idle 0.","exact"),
            "Volatility sensitivity":("Change independent closing RMS J in ticks. Brownian scale zero.",
                                      "Zero slope and elasticity, no break on active rows. Idle undefined.","exact"),
            "Toxicity sensitivity":("Multiply the physical adverse move by mean y with the policy frozen. "
                                    "E=−2jK/(3m) at y=1.",
                                    "−Θ(jK/m), break distance +Θ(m/(jK)). Idle undefined.","exact"),
            "Flow sensitivity":("E=a∂ₐk/k at fixed cancellation and near shares.",
                                ("Negative Θ(a/k)" if taking else "Positive Θ(a/k)")+
                                " near these inputs. Test the affine zero in [0,1]. Idle undefined.","exact"),
            "Fee sensitivity":("Add (s−1)f_T ticks to both tariffs. E=−2f_T f/(3m) at s=1.",
                               "−Θ(f_T f/m) locally, break +Θ(m/f) ticks inside cell, otherwise reprice. Idle undefined.","exact"),
            "Interval sensitivity":("Keep public renewal and delivery fixed. Use first eligible timer per removal.",
                                    "Drop −Θ(mU/L) in either limit at Δ=L. Idle 0.","exact"),
            "Latency class":("Supremum of profitable rational timer intervals, holding physical clocks fixed.",
                             "Positive through the minutes range. Idle has no profitable interval.","exact"),
            "Time per event":("Check one removal, two best prices, quota and cap.",
                              "Θ(1) on the fixed grid.","exact"),
            "Memory":("Signed holding and one commitment beyond the dated snapshot.",
                      "Θ(1) live storage.","exact"),
            "Offline cost":("Load the charge and buffer. No policy solve.",
                            "Θ(1) setup, zero numerical preparation.","exact")}
    return tables


def claims():
    """Check visit identities against independently priced, dated FIFO executions."""
    markets = additional_markets()
    points = [dict(name=name,mode=m) for name in markets for m in fw.MODE_NAMES]

    def inputs(pt):
        env = markets[pt["name"]]
        shift = pt.get("shift",0.)
        law = env.vacancy_session
        return replace(env,vacancy_session=replace(law,arrival=pt.get("a",law.arrival)),
                       maker_fee=env.maker_fee+shift,taker_fee=env.taker_fee+shift,
                       informed_move=pt.get("j",env.informed_move),news_move=pt.get("J",env.news_move))

    @lru_cache(None)
    def fifo(env,mode,clip=1):
        k = _kernel(env,mode,partial(policy,clip=clip))
        # At zero fills only the flat class is reachable. When all inward
        # trades reverse two lots the flat state is transient.
        _,reachable = k._reachable_kernel([0])
        if clip==2 and mode=="taker" and np.any(reachable.inventory):
            # The first IOC occurs almost surely. Capacity uses only mean
            # gain, so its finite expected waiting time vanishes in the rate.
            return reachable._closed_subkernel(np.flatnonzero(reachable.inventory))
        return reachable.long_run_class()[1]

    def per_visit(pt,order,clip=1):
        env = inputs(pt)
        return fifo(env,pt["mode"],clip).cumulants()[order-1]*env.decision

    def flat_risk(pt):
        env = inputs(pt)
        h,a,p = env.vacancy_session.cancellation,env.vacancy_session.arrival,env.informed_probability
        g = pt["gamma"]
        hit = math.cosh(g*env.news_move)*math.exp(-g*(2-env.maker_fee-env.new_cost))
        return 1-h+h*((1-a)*math.exp(g*env.new_cost)+a*hit*(1-p+p*math.exp(g*env.informed_move)))

    def initial_transform(pt):
        env = inputs(pt)
        model = fw.VacancyRound(env.decision)
        weights = dict(env.vacancy_session.openings())
        pi = np.array([weights[s[1:]] if s[0]==0 else 0. for s in model.states(env)])
        k = _kernel(env,"maker")
        return pi @ k.matrix(-pt["gamma"]) @ np.ones(k.n)

    interventions = [dict(pt,**change) for pt in points for change in (
        {},{"a":0.},{"a":.5},{"a":1.},{"j":0.},{"j":4.},{"J":3.},
        {"shift":.25},{"shift":.265625},{"shift":1.375},{"shift":1.5})]
    return {
        "cash":dict(points=interventions,formula=lambda p:_rates(inputs(p),p["mode"])[0],
                    reference=lambda p:per_visit(p,1)),
        "risk":dict(points=interventions,formula=lambda p:_rates(inputs(p),p["mode"])[1],
                    reference=lambda p:per_visit(p,2)),
        "gap":dict(points=points,
                   formula=lambda p:-inputs(p).decision/math.log1p(-_rates(inputs(p),p["mode"])[2]/2),
                   reference=lambda p:fifo(inputs(p),p["mode"]).relaxation()),
        "reversal":dict(points=points,formula=lambda p:_double_mean(inputs(p),p["mode"]),
                        reference=lambda p:per_visit(p,1,2)),
        "restoration":dict(points=[dict(name=name,gamma=g) for name in markets for g in (.05,.1,.2)],
                           formula=flat_risk,reference=initial_transform),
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
