"""E11. Restore a deleted best only on the evidence of an outside cancellation."""

import argparse
from dataclasses import replace
from fractions import Fraction
from functools import lru_cache, partial
import math
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _r(value):
    return value if isinstance(value, Fraction) else Fraction(str(value))


def _number(value):
    return isinstance(value, Fraction) or fw._reported_number(value)


def policy(state, env, mode, *, clip=1, adverse=.25, margin=.25):
    """One opportunity per removal report. Protect every fill at the delivered prices."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown trading mode")
    if (type(clip) is not int or clip < 1
            or not all(map(_number,(adverse,margin))) or adverse < 0 or margin <= 0):
        raise ValueError("positive whole-lot size, nonnegative haircut and positive margin required")
    routed = isinstance(state,fw.PortfolioObservation)
    view = state.decision_book("P1", exact_dates=True) if routed else state
    if (not isinstance(view, fw.PathObservation) or not isinstance(view.image, fw.MarketImage)
            or not isinstance(view.orders, tuple) or view.orders
            or env.batch_interval or env.matching != "continuous"):
        return ()
    image = view.image
    event,book,account = image.removal,image.touch,image.account
    if (not isinstance(event, fw.InsideRemoval)
            or not isinstance(event.cause, str) or event.cause != "cancel"
            or not isinstance(image.own_displayed, tuple) or image.own_displayed
            or image.best_two_levels() is None or not fw.active_account(image, env, exact_dates=True)
            or account.tier_eligible or account.fee_until is not None
            or not isinstance(account.reward_eligible, (bool,np.bool_)) or account.reward_eligible):
        return ()
    if (not all(map(_number,(event.source,view.time,view.inventory)))
            or _r(event.source) != _r(image.source) or min(env.max_orders,env.max_messages) < 1):
        return ()
    fields = event.side,event.tick,event.contra
    if not all(map(fw._integer,fields)):
        return ()
    e,old,opposite = map(int,fields)
    if e not in (-1,1) or e*(opposite-old) <= 0 or not book.bid < old < book.ask:
        return ()
    # Only the first timer on or after delivery may spend this opportunity.
    now, source = _r(view.time), _r(event.source)
    if now < _r(account.message_reset) and account.message_slots < 1:
        return ()
    age = now-source-_r(env.observation_delay)
    period = env.vacancy_session.period if env.vacancy_session else env.decision
    deadline = source+3*_r(period)/4
    cutoff = float(deadline)
    if (not 0 <= age < _r(env.decision) or now+_r(env.effect_delay) > deadline
            or _r(cutoff) != deadline):
        return ()
    g = env.grid
    lot = _r(g.lot)
    position = _r(view.inventory)/lot
    if position not in (-1,0,1) or lot > _r(env.size_benchmark):
        return ()
    n = min(clip,1-e*int(position))
    if not n:
        return ()
    try:
        size = g.units(1)
    except (ValueError, OverflowError):
        return ()
    if n == 2:
        try:
            size = g.units(2)
        except (ValueError, OverflowError):
            pass  # The single lot above still closes the position.
    maker,taker = env.trading_fee("maker"),env.trading_fee("taker")
    for fee, reported in ((maker, account.maker_fee), (taker, account.taker_fee)):
        if (not isinstance(reported, fw.Fee)
                or not all(map(_number,(fee.per_share,fee.fraction,reported.per_share,reported.fraction)))
                or fee.fraction or reported.fraction or _r(fee.per_share) != _r(reported.per_share)):
            return ()
    if _r(taker.per_share) < max(0, _r(maker.per_share)):
        return ()
    # Compute in ticks. Fair value for an accepted share is the prior midpoint
    # less the projected move against it. Reserve a further margin before messages.
    allowance = Fraction(e*(opposite-old),2)-_r(adverse)-_r(margin)
    tick = _r(g.tick)
    if _r(maker.per_share)>allowance*tick:
        return ()
    contra = book.ask if e==1 else book.bid
    immediate = e*(contra-old)==1 and tick+_r(taker.per_share)<=allowance*tick
    price,fee = (contra,taker) if immediate else (old,maker)
    base,step = g._all_in_grid(e,fee)
    limit = base+price*step
    ticket = fw.mode_order(mode,e,limit,size,book,g,maker,taker,good_through=cutoff)
    if ticket is None or (ticket.kind=="post_only" and ticket.limit!=old):
        return ()
    intent = fw.QuoteIntent(e,limit,size,good_through=cutoff)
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
    h,x = _r(law.cancellation),_r(law.near)
    if 2*_r(env.maker_fee)>3*_r(env.grid.tick):
        return 0,0
    take = h*x if mode!="maker" and 2*_r(env.taker_fee)<=_r(env.grid.tick) else 0
    return (0 if mode=="taker" else h-take),take


def _terms(env):
    """Fee comparisons use published prices. Keep a paid ticket at its supplied amount."""
    law = env.vacancy_session
    tick = _r(env.grid.tick)
    return (_r(law.arrival), _r(law.cancellation), _r(env.informed_probability),
            _r(env.informed_move)/tick, _r(env.news_move)/tick,
            _r(env.maker_fee)/tick, _r(env.taker_fee)/tick,
            Fraction(env.new_cost)/(tick*_r(env.grid.lot)))


def _rates(env,mode):
    """Stationary gain, variance and fill probability from flat, in tick-lots per visit."""
    b,t = _weights(env,mode)
    a,h,p,j,J,maker,taker,c = _terms(env)
    f = b*a+t
    if not f:
        # Flat remains flat. Only a randomly submitted message changes wealth.
        return -b*c,b*(1-b)*c**2,0.
    P,I = 2-maker,1-taker
    k = b*(a*P-c)+t*(I-c)-j*a*p*(b+t)
    d = -k/(3*f)
    D2 = b*(a*(P-c)**2+(1-a)*c*c)+t*(I-c)**2
    DU = a*p*(b*(P-c)+t*(I-c))
    m = 2*k/3
    V = 2*(D2-j*DU+j*j*a*(1-h+h*p)+d*d*f-j*d*a*p*(b+t)+J*J)/3-m*m
    return m,V,f


def _double_mean(env,mode):
    b,t = _weights(env,mode)
    a,_,p,j,_,_,taker,_ = _terms(env)
    m,_,f = _rates(env,mode)
    if not f:
        return m
    held = 2*f/(2*f+b*a)
    extra = 1-taker-a*p*j
    return (1-held/2)*3*m/2+held*t*extra/2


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
    grid = env.grid
    unit = grid.cash_unit
    a,_,p,j,_,maker,taker,c = _terms(env)
    L = law.period
    if m<=0 or not (math.isclose(m*unit,L*profile["edge"],rel_tol=1.e-10) and
                    math.isclose(V*unit**2,L*profile["variance"],rel_tol=1.e-10)):
        raise ArithmeticError("positive-service calculations disagree with FIFO")
    gain = _double_mean(env,mode)-m if t else 0.
    slope = 2*(b*(2-maker)-j*p*(b+t))/3
    flow = "positive on [0,1]"
    if slope:
        root = a-m/slope
        if 0 <= root <= 1:
            flow = f"positive {'above' if slope>0 else 'below'} {float(root):.8g}"
    loss = 2*j*a*p*(b+t)/3
    toxicity = f"zero at move multiplier {float(1+m/loss):.8g}" if loss else "no finite zero"
    follow = f"E={float(a*slope/m):.8g}" if a else f"E undefined at zero, right slope {slope*unit/L:.8g}/s"
    news = "E=0" if env.news_move else "E undefined at zero, right slope 0"
    # Intersect each price cell with its linear profit half-space.
    boundary = Fraction(1,2)-taker
    cutoff = Fraction(3,2)-maker
    high = ""
    if t:
        root = 3*m/(2*f)
        high = f"[0,{float(min(boundary,root)):.8g}"+("]" if boundary<root else ")")
    if mode!="taker" and a:
        start = boundary if t else 0
        end = 2-maker-j*p-c/a
        if end>start:
            suffix = f"{'[' if not high else '('}{float(start):.8g},{float(min(end,cutoff)):.8g}"+(
                "]" if cutoff<end else ")")
            high = f"{high} ∪ {suffix}" if high else suffix
    return {**resources,
            "Capacity":f"1→2 Δμ={gain*unit/L:.8g}/s, E={float(gain/m):.8g}, "
                       f"best {2 if gain>0 else 1} lot(s), flat beyond {2 if t else 1}",
            "Volatility sensitivity":f"J={grid.in_ticks(env.news_move):g} ticks, {news}, no break for integer J≥0",
            "Toxicity sensitivity":f"E={float(-loss/m):.8g}, {toxicity}",
            "Flow sensitivity":f"a={float(a):.8g}, {follow}, {flow}",
            "Fee sensitivity":f"E={float(-2*taker*f/(3*m)):.8g}, positive added ticks {high}",
            "Interval sensitivity":f"at {L:g} s both nearby limits μ/4={m*unit/(4*L):.8g}/s, E undefined, "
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
        shift = (Fraction(*pt["ratio"]) if "ratio" in pt else Fraction(pt.get("shift",0)))
        law = env.vacancy_session
        env = replace(env,vacancy_session=replace(law,arrival=pt.get("a",law.arrival)),
                       new_cost=pt.get("c",env.new_cost),
                       informed_probability=pt.get("p",env.informed_probability),
                       informed_move=pt.get("j",env.informed_move),news_move=pt.get("J",env.news_move))
        if "grid" in pt:
            env = fw.service_grid(env,*pt["grid"])
        change = shift*_r(env.grid.tick)
        return replace(env,maker_fee=_r(env.maker_fee)+change,taker_fee=_r(env.taker_fee)+change)

    @lru_cache(None)
    def fifo(env,mode,clip=1):
        k = _kernel(env,mode,partial(policy,clip=clip))
        if env.grid == fw.Grid(1.):
            # All branch probabilities here are dyadic. Recover the charged
            # tariff from the actual fill: one tick for IOC, two for passive.
            fees = k.labels.index("fees")
            spread = k.labels.index("spread")
            basis = k.labels.index("fair_value_basis")
            paid = k.reward.astype(object)
            for i,j,row in zip(k.source,k.destination,paid):
                size = int(abs(k.inventory[i]-k.inventory[j]))
                if size:
                    price = (row[spread]+row[basis])/size
                    charge = size*(env.taker_fee if price==1 else env.maker_fee)
                    if price not in (1,2) or row[fees] != -float(charge):
                        raise ArithmeticError("unexpected restoration price or fee")
                    row[fees] = -charge
            k = fw.AdditiveKernel(k.n,k.source,k.destination,tuple(map(Fraction,k.weight)),
                                  paid,k.move,labels=k.labels,block_seconds=k.block_seconds,
                                  inventory=k.inventory,endpoint_only=True)
        # At zero fills only the flat class is reachable. When all inward
        # trades reverse two lots the flat state is transient.
        _,reachable = k._reachable_kernel([0])
        if clip==2 and mode=="taker" and np.any(reachable.inventory):
            # The initial geometric wait vanishes in the two long-run rates.
            return reachable._closed_subkernel(np.flatnonzero(reachable.inventory))
        return reachable.long_run_class()[1]

    def per_visit(pt,order,clip=1):
        env = inputs(pt)
        k = fifo(env,pt["mode"],clip)
        if order == 1 and k._exact_atoms:
            # Compare sizes before rounding either stationary mean.
            transition,gain = k._paid_series(1)
            return k._block_inverse(transition)[0] @ gain.sum(axis=1)
        return k.cumulants(order)[order-1]*env.decision

    def double_variance(pt):
        """Second moment of the corrected gain, conditional on flat or held."""
        env, mode = inputs(pt), pt["mode"]
        b,t = _weights(env,mode)
        unit = env.grid
        a,h,p,j,J,maker,taker,c = _terms(env)
        P,I = 2-maker,1-taker
        f = a*b+t
        k = 3*_rates(env,mode)[0]/2
        H = 2*f/(3*f-t)
        d = (t*(I-j*a*p)-k)/(3*f-t)
        def hit(y,prob):
            return y*y-2*y*j*prob+j*j*prob+J*J
        flat = b*((1-a)*c*c+a*hit(P-c+d,p))+t*hit(I-c+d,a*p)
        held = j*j*a*(1-h+h*p)+J*J
        held += b/2*((1-a)*c*c+a*((P-c-d)**2-j*j*p-J*J))
        held += t/2*((2*I-c)**2-2*j*a*p*(2*I-c))
        return ((1-H)*flat+H*held-_double_mean(env,mode)**2)*unit.cash_unit**2

    def attendance(pt):
        L = _r(markets[pt["name"]].decision)
        ratio = _r(pt["spacing"])/L
        allowance = Fraction(1,2)-_r(pt["delay"])/L
        count = 1+math.floor(ratio.denominator*allowance)
        return min(1,max(0,count)/ratio.numerator)

    def orders_on_timers(pt):
        # Translate the first timer for each report to the same far cancellation.
        env = markets[pt["name"]]
        L = _r(env.decision)
        step = _r(pt["spacing"])
        report = fw.VacancyRound(env.decision).observe((0,1,"cancel",False),env)
        env = replace(env,decision=step,effect_delay=pt["delay"])
        visits = (step/L).numerator
        sent = 0
        for n in range(visits):
            lag = math.ceil(n*L/step)*step-n*L
            view = report._replace(time=_r(report.time)+lag)
            sent += bool(policy(view,env,"maker"))
        return sent/visits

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

    def size_gain(pt):
        e,m = inputs(pt),pt["mode"]
        return _double_mean(e,m)-(_rates(e,m)[0] if pt.get("increment") else 0)

    def size_reference(pt):
        return per_visit(pt,1,2)-(per_visit(pt,1) if pt.get("increment") else 0)

    def adjacent(price):
        c = float(price)
        return math.nextafter(c,0.), c, math.nextafter(c,math.inf)

    # Orders do not depend on the placement charge. Price each clip at its
    # own expected gross gain divided by its expected number of tickets.
    single, reverse = [], list(points)
    for pt in points:
        e,m = inputs(pt),pt["mode"]
        for target,rate in ((single,lambda env,mode:_rates(env,mode)[0]),(reverse,_double_mean)):
            gross = rate(replace(e,new_cost=0.),m)
            tickets = gross-rate(replace(e,new_cost=1.),m)
            target.extend(dict(pt,c=c) for c in adjacent(gross/tickets))
        for threshold in (Fraction(1,4),Fraction(11,8)):
            for shift in adjacent(threshold):
                if shift!=threshold:
                    single.append(dict(pt,shift=shift))
    for name,root in (("Intermittent follow-up",Fraction(23,24)),("Rare follow-up",Fraction(1,40))):
        for mode in ("maker","mixed"):
            single.append(dict(name=name,mode=mode,ratio=root.as_integer_ratio()))
            single.extend(dict(name=name,mode=mode,shift=x) for x in adjacent(root))
    for root in (Fraction(379,1856),Fraction(1,4)):
        test = dict(name="Frequent follow-up",mode="mixed",increment=True)
        reverse.append(dict(test,ratio=root.as_integer_ratio()))
        reverse.extend(dict(test,shift=x) for x in adjacent(root) if x!=root)

    interventions = [dict(pt,**change) for pt in points for change in (
        {},{"a":0.},{"a":.5},{"a":1.},{"j":0.},{"j":4.},{"J":3.},
        {"shift":.25},{"shift":.265625},{"shift":1.375},{"shift":1.5})]
    interventions.extend(dict(pt,p=45/64) for pt in points if pt["mode"]=="mixed")
    scaled = [dict(pt,grid=grid,shift=shift) for pt in points
              for grid in ((.01,3.),(.125,.25),(.07,.1)) for shift in (0.,.25)]
    clocks = [dict(name=next(iter(markets)),spacing=d,delay=e)
              for d in (15,45,75,90,120,187.5,240,290,300)
              for e in (29.999,30.,30.001,60.,60.00000000000001)]
    return {
        "attendance":dict(points=clocks,formula=attendance,reference=orders_on_timers),
        "reversal-risk":dict(points=scaled,formula=double_variance,
                             reference=lambda p:per_visit(p,2,2)),
        "scaled-edge":dict(points=scaled,
                           formula=lambda p:_rates(inputs(p),p["mode"])[0]*inputs(p).grid.cash_unit,
                           reference=lambda p:per_visit(p,1)),
        "cash":dict(points=interventions+single,formula=lambda p:_rates(inputs(p),p["mode"])[0],
                    reference=lambda p:per_visit(p,1)),
        "risk":dict(points=interventions,formula=lambda p:_rates(inputs(p),p["mode"])[1],
                    reference=lambda p:per_visit(p,2)),
        "gap":dict(points=points,
                   formula=lambda p:-inputs(p).decision/math.log1p(-_rates(inputs(p),p["mode"])[2]/2),
                   reference=lambda p:fifo(inputs(p),p["mode"]).relaxation()),
        "reversal":dict(points=reverse,formula=size_gain,reference=size_reference),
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
