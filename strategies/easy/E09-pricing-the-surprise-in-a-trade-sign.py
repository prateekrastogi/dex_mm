"""Charge each signed fill for the innovation relative to the last outside trade."""

import argparse
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
import json
import math
from numbers import Real
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _ratio(x):
    return x if isinstance(x,Fraction) else Fraction(str(x))


def sign_orders(state, env, mode, *, clip=1, margin=.5):
    """One cohort from the delivered P1 mark and last grouped aggressor sign."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown trading mode")
    law = env.trade_sign_response
    if (not isinstance(law,fw.TradeSignResponse) or not isinstance(state,fw.PathObservation)
            or not isinstance(state.orders, tuple) or state.orders or not isinstance(state.image,fw.MarketImage)):
        return ()
    image = state.image
    scheduled = isinstance(law,fw.SignSession)
    # Only a scheduled opening grants two fresh slots without a private report.
    account = image.account
    fees = env.trading_fee("maker"),env.trading_fee("taker")
    if scheduled:
        if account is not None and (
                not fw.active_account(image,env,exact_dates=True) or account.tier_eligible
                or not isinstance(account.reward_eligible,(bool,np.bool_)) or account.reward_eligible
                or (account.maker_fee,account.taker_fee) != fees):
            return ()
    elif fw.new_cohort_image(state,env) is None:
        return ()
    if (not isinstance(image.own_displayed, tuple) or image.own_displayed or image.best_two_levels() is None
            or not all(isinstance(v,Real) and not isinstance(v,bool) and math.isfinite(v)
                       for v in (image.perp_mark,image.source,state.time,state.inventory))
            or not isinstance(image.last_signed_sweep,tuple) or len(image.last_signed_sweep) != 3
            or image.source < 0):
        return ()
    time, sign, lots = image.last_signed_sweep
    if (not isinstance(sign,(int,np.integer)) or isinstance(sign,bool) or sign not in (-1,1)
            or not isinstance(time,Real) or isinstance(time,bool) or not math.isfinite(time)
            or not 0 <= _ratio(time) <= _ratio(image.source)
            or not isinstance(lots,(int,np.integer)) or isinstance(lots,(bool,np.bool_)) or lots < 1):
        return ()
    lot = _ratio(env.grid.lot)
    q = _ratio(state.inventory)/lot
    if q not in (-1,0,1) or lot > _ratio(env.size_benchmark):
        return ()
    g = _ratio(law.impact)
    center = _ratio(image.perp_mark)-g*_ratio(law.persistence)*int(sign)
    tick = _ratio(env.grid.tick)
    if scheduled:
        book = image.touch
        midpoint = _ratio(env.grid.price_origin)+tick*(book.bid+book.ask)/2
        if (not isinstance(image.oracle,Real) or isinstance(image.oracle,bool)
                or not math.isfinite(image.oracle) or _ratio(image.oracle) != _ratio(image.perp_mark)
                or lots != 1 or (book.bid_lots,book.ask_lots) != (6,6) or env.size_at_depth != 6
                or book.ask-book.bid != 6 or _ratio(env.half_spread) != 3*tick
                or env.grid.minimum_size > env.grid.lot or env.grid.minimum_notional
                or not env.grid.can_report_lots(2)
                or abs(midpoint-center) not in (tick,law.far_ticks*tick)):
            return ()
        # Use the last timer that can reach this session, even on a faster clock.
        source, now = _ratio(image.source), _ratio(state.time)
        cutoff = source + _ratio(law.period)/2
        expiry = float(cutoff)
        last_send = cutoff - _ratio(env.effect_delay)
        if (source+_ratio(env.observation_delay) > now or _ratio(expiry) != cutoff
                or not now <= last_send < now+_ratio(env.decision)):
            return ()
    else:
        if not fw.current_mesh_image(image.source, state.time, env):
            return ()
        expiry = float(_ratio(env.effect_at(state.time))+_ratio(env.decision))
    slots = min(env.max_messages,env.max_orders)
    if account is not None and _ratio(state.time) < _ratio(account.message_reset):
        slots = min(slots,account.message_slots)
    if slots <= 0:
        return ()
    width = g+_ratio(margin)*tick
    orders = []
    for side in (1,-1):
        quantity = env.grid.units(min(clip,1-side*int(q)))
        if not quantity:
            continue
        price = center-side*width
        ticket = fw.mode_order(mode,side,price,quantity,image.touch,env.grid,*fees,good_through=expiry)
        if ticket is not None:
            orders.append((ticket.kind,fw.QuoteIntent(side,price,quantity,good_through=expiry)))
    # A crossing has precedence. Preserve bid-first order for two passive orders.
    return tuple(intent for _,intent in sorted(orders,key=lambda pair:pair[0])[:slots])


def policy(state, env, mode):
    if isinstance(state,fw.PortfolioObservation):
        exact = isinstance(env.trade_sign_response,fw.SignSession)
        orders = sign_orders(state.decision_book("P1",exact_dates=exact),env,mode)
        return tuple(fw.RoutedIntent("P1",intent) for intent in orders)
    return sign_orders(state,env,mode)


def additional_markets():
    markets = (
        fw.sign_session_preset("Sign persistence",displaced=.05,arrival=.875,message=1/32,news=1),
        fw.sign_session_preset("Costly tickets",displaced=.95,arrival=.75,message=.5,news=1),
        fw.sign_session_preset("Wide displacement",displaced=.5,arrival=.99,message=1/32,
                               news=8,far_ticks=16,taker=10.25),
    )
    return {env.name:env for env in markets}


def _kernel(env,mode,algorithm=policy):
    model = fw.SignRound(env.decision)
    return fw.compile_policy(model,model.states(env),env,mode,algorithm)



def _visit_values(env, mode, shift=0):
    """Derived stationary means in tick-lots, including fee cells outside the base policy."""
    law = env.trade_sign_response
    if ((law.persistence, law.impact, env.grid.tick, env.grid.lot) != (.5, 2., 1., 1.)
            or env.half_spread != 3 or env.size_at_depth != 6 or law.far_ticks < 8):
        raise ValueError("scheduled price cells require the six-tick book and sign law of section 2")
    a,x = map(_ratio,(law.arrival,law.displaced))
    c = Fraction(env.new_cost)
    far = law.far_ticks
    shift = Fraction(shift)
    fm,ft = Fraction(env.maker_fee)+shift,Fraction(env.taker_fee)+shift
    n = math.ceil(Fraction(5,2)+fm)
    immediate = mode != "maker" and ft <= far-Fraction(11,2)
    t = x if immediate else Fraction(0)
    normal = 1-x if mode != "taker" and n <= 3 else 0
    wide = x if mode != "taker" and not immediate and n <= far+2 else 0
    A = a*(normal+wide)
    G = t+A/2
    if not G:
        return (0 if mode=="taker" else -2*c),0,0,0
    b = (1-a/2)*(1-t/2)
    ell = -(2*A/3)/(2*(1-b)+A/4+A*A/(24*G))
    F = Fraction(2,3)-A*ell/(12*G)
    R = a*(normal*(n-2-fm)+wide*(max(n,far-2)-2-fm))
    g0 = R/2+t*(far-3-ft)-c*(t if mode=="taker" else 2)
    g1 = R/8-t/2
    m = g0*(1-F/2)+g1*ell
    paid_lots = G*(1-F/2)+A*ell/8
    return m,paid_lots,F,F+t*(1-Fraction(3,2)*F)/4


def _fee_cells(env,mode):
    """At each (left, right] return the mean at right and the paid lots throughout."""
    far = env.trade_sign_response.far_ticks
    cuts = {Fraction(0),far-Fraction(11,2)-Fraction(env.taker_fee)}
    cuts.update(n-Fraction(5,2)-Fraction(env.maker_fee) for n in range(3,far+3))
    cuts = sorted(c for c in cuts if c >= 0)
    for left,right in zip(cuts,cuts[1:]):
        m,lots,_,_ = _visit_values(env,mode,right)
        yield left,right,m,lots


def _fee_regions(env,mode):
    """Positive fee shifts, including endpoint flags for strict profit at a price cut."""
    # Zero may itself be the last point before a priority or IOC change.
    intervals = [(0,0,True,True)] if _visit_values(env,mode)[0] > 0 else []
    for left,right,m,lots in _fee_cells(env,mode):
        if not lots or m+(right-left)*lots <= 0:
            continue
        stop = right if m>0 else right+m/lots
        closed_left = False
        if intervals and intervals[-1][1] == left and intervals[-1][3]:
            left,_,closed_left,_ = intervals.pop()
        intervals.append((left,stop,closed_left,m>0))
    return intervals


def _fee_sensitivity(env,mode):
    m,lots,_,_ = _visit_values(env,mode)
    _,right,value,count = next(_fee_cells(env,mode))
    limit = value+right*count
    if limit != m or count != lots:
        elasticity = "0" if not env.taker_fee and m else "undefined"
        local = (f"E={elasticity}, m(0+)={float(limit):.8g}, "
                 f"left/right cell slopes {-float(lots):.8g}/{-float(count):.8g}")
    elif not env.taker_fee or not m:
        elasticity = "0" if m else "undefined"
        local = f"E={elasticity}, slope {-float(lots):.8g} per tick"
    else:
        local = f"E={-float(lots/m)*env.taker_fee:.8g}"
    regions = _fee_regions(env,mode)
    labels = {z:f"{float(z):.8g}" for l,r,_,_ in regions for z in (l,r)}
    if len(set(labels.values())) < len(labels):
        labels = {z:str(z) for z in labels}
    intervals = " ∪ ".join(
        f"{'[' if lc else '('}{labels[l]},{labels[r]}{']' if rc else ')'}"
        for l,r,lc,rc in regions)
    return f"{local}, profitable added ticks {intervals or 'none'}"


def _double_clip(env,mode):
    # At zero arrival the last sign stays fixed. With only IOC fills, the
    # first trade leaves flat forever, including in mixed on a silent tape.
    kernel = _kernel(env,mode,lambda s,e,m: sign_orders(s,e,m,clip=2))
    _,kernel = kernel._reachable_kernel([0])
    held = kernel.inventory != 0
    if held.any() and not np.any(held[kernel.source] & ~held[kernel.destination]):
        kernel = kernel._closed_subkernel(np.flatnonzero(held))
    return float(kernel.cumulants()[0])


def _sparse_gain(env, mode):
    """Limiting tick-lots per attended visit as the gap between visits grows."""
    law = env.trade_sign_response
    x, a, far = law.displaced, law.arrival, law.far_ticks
    ordinary = a*(1-x)*(1-env.maker_fee)/2
    if mode == "maker":
        flat = ordinary + a*x*(far-4-env.maker_fee)/2 - 2*env.new_cost
    else:
        cross = x*(far-3-env.taker_fee)
        flat = cross-x*env.new_cost if mode == "taker" else ordinary+cross-2*env.new_cost
    return 2*flat/3


def supplement(env,mode,algorithm,profile):
    resources = {"Time per event":"≤2 side tests and ≤2 tickets per timer",
                 "Memory":"1 signed holding and ≤2 pending tickets. Previous sign in snapshot",
                 "Offline cost":"0 s of numerical policy preparation"}
    if env.trade_sign_response is None:
        idle = "0 edge at all inputs while the sign feed is absent, elasticity undefined"
        return {**resources,"Capacity":"0 fills, zero marginal edge, elasticity undefined",
                "Volatility sensitivity":idle,"Toxicity sensitivity":idle,"Flow sensitivity":idle,
                "Fee sensitivity":idle,"Interval sensitivity":idle,"Latency class":"none"}
    law = env.trade_sign_response
    x,a,D,L = law.displaced,law.arrival,law.far_ticks,law.period
    mu = profile["edge"]
    m = _visit_values(env,mode)[0]
    if not math.isclose(float(m),mu*L,rel_tol=1.e-11) or mu<=0:
        raise ArithmeticError("stationary cash does not match the priced FIFO policy")
    gain = 0. if mode=="maker" else _double_clip(env,mode)-mu
    opt = "1 lot, plateau" if mode=="maker" else ("2 lots" if gain>0 else "1 lot")
    mark = profile["channels"]["fill_mark"]
    toxicity = (f"E={mark/mu:.8g}, first zero at impact multiple {1-mu/mark:.8g}"
                if mark else "E=0, positive at every impact multiple")
    def mean_at(value):
        market = replace(env, trade_sign_response=replace(law, arrival=value))
        return float(_visit_values(market, mode)[0])

    flow = fw.local_sensitivity(mean_at, a, 1.e-4, lower=0., upper=1.)
    elasticity = flow["estimates"][-1]["elasticity"]
    flow_label = "undefined" if elasticity is None else f"{elasticity:.8g}"
    flow_break = "positive throughout 0≤a≤1"
    if mode == "maker":
        flow_break = f"positive above a={5*env.new_cost/(1-env.maker_fee+x*(D-5)):.8g}"
    elif mode == "mixed" and mean_at(0.) <= 0:
        # On the initial price cell the numerator has at most one positive
        # root in this case. The current service has strictly positive edge.
        bounds = fw.edge_boundaries(mean_at, [0., a], continuous=True, xtol=1.e-14)
        if bounds["zeros"].size:
            root = bounds["zeros"][0]
        else:
            (left, right, _, _), = bounds["crossings"]
            root = (left+right)/2
        flow_break = f"positive above a={root:.8g}"
    return {**resources,
            "Capacity":f"1→2 lots Δμ={gain:.8g}/s, E={gain/mu:.8g}, optimum {opt}, saturated at 2",
            "Volatility sensitivity":f"J={env.news_move:g} ticks, E=0, no break for integer J≥0",
            "Toxicity sensitivity":toxicity,
            "Flow sensitivity":f"a={a:.8g}, E={flow_label}, {flow_break}",
            "Fee sensitivity":_fee_sensitivity(env,mode),
            "Interval sensitivity":f"Both limits μ/4={mu/4:.8g}/s, derivative undefined, no break",
            "Latency class":("min, no finite upper break on the rational clock, "
                             f"slow limit {_sparse_gain(env,mode):.8g} tick-lots per attended visit")}



def experiment(env,mode):
    active = isinstance(env.trade_sign_response,fw.SignSession)
    if not active and env.trade_sign_response is not None:
        raise ValueError("a continuous signed tape requires the continuous FIFO path")
    if active:
        model = fw.SignRound(env.decision)
        states = model.states(env)
        options = model.timing(env,mode,policy)
        options["roi_options"] = {d:dict(max_enumeration_ops=10,max_lattice_bins=2097152) for d in (1,30)}
        start = "flat with previous buy and +1 tick opening displacement, before submission"
    else:
        model = fw.InactivePerpetualAccount(env.decision)
        states = (0,)
        options = dict(tail=dict(lower="bounded",upper="bounded",constant_wealth_path=True,
                                 basis="no signed response law, so the funded flat account never submits"),
                       convexity_at=lambda h:dict(status="exact",beta=0.,gamma=0.))
        start = "empty flat P1 account with no grouped sign law"
    lot = env.grid.lot
    capital = fw.position_capital("perpetual",-lot,lot,env.capital_mark,env.initial_margin)
    scale = (3+env.news_move) if active else 1.
    trial = dict(initial=0,starting_state=start,horizon_seconds=8*env.decision,cash_unit="currency",
                 tilt_unit="1/currency",tilts=tuple(v/scale for v in (-.10,-.05,.05,.10)),
                 paths=65536 if active else 64,seed=940009)
    return dict(kind="finite",model=model,states=states,initial=0,capital=capital,
                profile_options=options,supplement=supplement,trial=trial)


def definitions():
    result = {}
    roi = ("At n=T/L use the flat-start row of M(θ)ⁿ1. Divide cash cumulants by Cʲ. "
           "Invert the finite lattice transform for strict loss, five lower quantiles and fractional ES05.")
    roi_scale = ("For fixed m>0, large n, mean +Θ(nmU/C), SD +Θ(√(nV)U/C). Signed skew and excess "
                 "follow c₃,c₄ at orders n^−½ and n^−1 off zeros. −log loss +Θ(nLι). "
                 "Outer quantiles about the mean ±Θ(SD), median o(SD) from it, ES05 lower by Θ(SD). "
                 "At rest zero return and undefined standardized moments.")
    for mode in fw.MODE_NAMES:
        taking = mode=="taker"
        curvature = ("β=Γ=0 by independence and reflection." if taking else
                     "β=0 by reflection. Γ has the fitted covariance sign and order Θ(z₀/tick) "
                     "at fixed regime away from zeros.")
        result[mode] = {
            "Edge rate": ("mU/L from the signed inventory law in §8, U=tick × lot.",
                          "At the ticket break m=N̄(c*−c), hence signed Θ(N̄·abs(c*−c)U/L). Idle 0.","exact"),
            "Sources of edge": ("Stationary expected spread, fees, mark minus midpoint, "
                                "fill move, old holding move and messages divided by L. Funding and rewards zero.",
                                "Each nonzero fill channel signed Θ(ℓU/L) at fixed tick ratios off cancellations. "
                                "Old holding mean 0, tickets −Θ(cN̄U/L). Idle 0.","exact"),
            "Variance rate": ("VU²/L from corrected gains plus independent marked exposure FJ².",
                              "+Θ(FJ²U²/L) at large J. At the ticket break +Θ(U²/L), idle 0.","exact"),
            "Sharpe rate": ("m/√(LV) for V>0.",
                            "Signed Θ(N̄·abs(c*−c)/√L) near break, undefined at rest.","exact"),
            "Signed skew time": ("sgn(c₃)c₃²/c₂³ from log ρ(M)/L.",
                                 "Sign c₃, Θ(L) off its zeros at fixed regime. Undefined at rest.","numeric"),
            "Kurtosis time": ("c₄/c₂² from log ρ(M)/L.",
                              "Sign c₄, Θ(L) off its zeros at fixed regime. Undefined at rest.","numeric"),
            "Terminal loss exponent": ("−min over θ≤0 of log ρ(M(θ))/L, strict loss.",
                                       "+Θ(m²/(LV)) approaching break from above in edge. Infinite at rest.","numeric"),
            "Drawdown exponent": ("Positive R solving ρ(M(−R))=1 for stationary current drawdown.",
                                  "+Θ(m/(UV)) as m↓0. Infinite at rest.","numeric"),
            "Tail class": ("Finite increments and a bounded number of visits at fixed T.",
                           "Both support endpoints ±Θ(nU) along repeatable signed cycles, idle zero.","exact"),
            "Decision-horizon convexity": ("Fit gain on 1, ΔS, (ΔS)²/2 over L from stationary pre-decision.",
                                           curvature+" Idle β=Γ=0.","exact"),
            "Relaxation-horizon convexity": ("Same joint fit at τ, including partial ticket and IOC cash.",
                                             curvature+" No idle mixing horizon.","exact"),
            "Inventory": ("Boundary P(q=±1)=F/2 each. Calendar second moment F_c in §8. "
                          "RMS=z₀√F_c, τ=−L/log abs(r₂) on the full chain.",
                          "Positive RMS and cap Θ(z₀). τ=+Θ(L/(1−abs(r₂))) near persistence. Idle 0, no τ.","exact"),
            "Capital": ("C=m_init P₀ z₀ covering both signed extremes under operating credit.",
                        "+Θ(m_init P₀ z₀) including the flat account.","exact"),
            "One-day ROI": (roi,roi_scale,"numeric"),
            "Thirty-day ROI": (roi,roi_scale,"numeric"),
            "Capacity": ("Lot elasticity (μ₂−μ₁)/μ₁ under the same one-lot position cap.",
                         {"maker": "Maker has zero marginal gain.",
                          "taker": "Second lot +Θ(x(2B_T+c)U/L).",
                          "mixed": "Second lot +Θ((xB_T+c x/(x+A))U/L), A=a(1−x), x>0."}[mode]
                         +" Zero beyond two and at rest.","exact"),
            "Volatility sensitivity": ("Vary independent news RMS J ticks at zero Brownian volatility.",
                                       "Mean slope and elasticity 0 for positive edge. No break, idle elasticity undefined.","exact"),
            "Toxicity sensitivity": ("Freeze the quoted law, multiply physical innovation by a random integer "
                                     "of mean y. E at 1 is the fill-mark channel divided by μ.",
                                     ("Zero mean slope, no break." if taking else
                                      "Negative Θ(ℓ_passive/m) and positive break distance Θ(m/ℓ_passive).")
                                     +" Undefined at rest.","exact"),
            "Flow sensitivity": ("E=a∂ₐm/m for sweep probability a, using two central differences in §8.",
                                 ("E=0." if taking else "Sign of ∂ₐm, Θ(a/m) off slope zeros at positive edge.")
                                 +" Idle undefined.","numeric"),
            "Fee sensitivity": ("Add (s−1)f_T to both fees. At an interior point with m≠0 use E=−f_Tℓ/m. "
                                "Recompute all improving-price and crossing cells.",
                                "For m,f_T>0 inside a cell, negative Θ(f_Tℓ/m). Break distance in an unchanged cell +Θ(m/ℓ) "
                                "ticks, otherwise test the next cell. Idle undefined.","exact"),
            "Interval sensitivity": ("Keep the 60 s clock. Act on the last timer reaching the sweep. "
                                     "At Δ=L all visits qualify, both nearby limits give μ/4.",
                                     "Downward departure of order Θ(mU/L), no derivative. Zero cash change at rest.","exact"),
            "Latency class": ("Supremum over profitable rational Δ at fixed L and L/4 effect delay. For slow timers, μ ∼ f(2g₀/3)U/L.",
                              "At fixed active inputs +Θ(U/Δ) for large Δ. Idle has no profitable interval.","exact"),
            "Time per event": ("Check two fee-inclusive reservations on a fixed-precision grid.","Θ(1) per event.","exact"),
            "Memory": ("Bounded reports and outstanding commitments on one contract.","Θ(1) live space.","exact"),
            "Offline cost": ("Read the two sign-law parameters and venue terms.","Θ(1) setup, zero solver work.","exact"),
        }
    return result


def compute_case(job):
    name,env,mode = job
    case = experiment(env,mode)
    kernel = fw.compile_policy(case["model"],case["states"],env,mode,policy)
    result = fw.policy_profile(kernel,env.decision,case["capital"],**case["profile_options"])
    return name,mode,{**fw.core_cells(kernel,result),**supplement(env,mode,policy,result)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--common",action="store_true")
    commands.add_argument("--profile",action="store_true")
    args = parser.parse_args()
    if args.common:
        env = fw.market_preset("Common")
        values = {}
        for mode in fw.MODE_NAMES:
            case = experiment(env,mode)
            k = fw.compile_policy(case["model"],case["states"],env,mode,policy)
            values[mode] = fw.policy_profile(k,env.decision,case["capital"],catalogue_only=True,
                                             **case["profile_options"])
        print(json.dumps(values,allow_nan=False))
        return
    import multiprocessing
    import os
    workers = min(8,max(1,int(os.environ.get("DEX_CHECK_WORKERS","4"))))
    markets = additional_markets()
    jobs = [(name,market,mode) for name,market in fw.profile_markets(markets).items()
            for mode in fw.MODE_NAMES]
    table = {mode:{} for mode in fw.MODE_NAMES}
    with multiprocessing.get_context("spawn").Pool(workers) as pool:
        for name,mode,cells in pool.map(compute_case,jobs,chunksize=1):
            table[mode][name] = cells
    print(fw.render_profiles(definitions(),table,{},additional_markets=markets))



def claims():
    markets = additional_markets()
    points = [dict(name=name,mode=m) for name in markets for m in fw.MODE_NAMES]

    def surprise(sp):
        r,g,s = sp.symbols("r g s",real=True)
        gain = sum((1+j*r*s)*g*(j-r*s)/2 for j in (-1,1))
        return gain,sp.Integer(0)

    def paid_visit(e,mode,shift=0):
        # The shared FIFO model determines orders, fills and every transition.
        # Keep its finite decimal probabilities and channel payments separate
        # through the stationary sum, including a visit without a customer.
        law = e.trade_sign_response
        law = replace(law,arrival=Decimal(str(law.arrival)),displaced=Decimal(str(law.displaced)),
                      persistence=Decimal(str(law.persistence)))
        env = replace(e,trade_sign_response=law,maker_fee=Fraction(e.maker_fee)+shift,
                      taker_fee=Fraction(e.taker_fee)+shift)
        model = fw.SignRound(env.decision)
        ids = {s:i for i,s in enumerate(model.states(env))}
        fees = model.channels.index("fees")
        joint = model.channels.index("fill_mark")
        messages = model.channels.index("messages")
        edges = []
        for state,i in ids.items():
            orders = policy(model.observe(state,env),env,mode)
            tickets = len(orders)*Fraction(env.new_cost)
            for event in model.branches(state,env,mode,orders):
                # At most one unit executes. Only a passive fill has a joint
                # mark. Price its actual role at the exact intervened tariff.
                cash = list(event.cash)
                if cash[messages] != -float(tickets):
                    raise ArithmeticError("signed visit ticket charge does not match submissions")
                cash[messages] = -tickets
                if event.next_state[0] != state[0]:
                    bill = env.maker_fee if cash[joint] else env.taker_fee
                    if cash[fees] != -float(bill):
                        raise ArithmeticError("signed visit fee does not match execution")
                    cash[fees] = -bill
                edges.append((i,ids[event.next_state],Fraction(event.weight),cash))
        k = fw.AdditiveKernel(len(ids),*zip(*edges),labels=model.channels,block_seconds=env.decision)
        _,reachable = k._reachable_kernel([0])
        return reachable.cumulants(1)[0]*e.decision

    def fee_reference(pt):
        e = markets[pt["name"]] if "name" in pt else fee_origin(pt)
        return paid_visit(e,pt["mode"],Fraction(pt["shift"]))

    def fee_formula(pt):
        e = markets[pt["name"]] if "name" in pt else fee_origin(pt)
        return _visit_values(e,pt["mode"],pt["shift"])[0]

    def fee_origin(pt):
        e = markets["Sign persistence"]
        law = replace(e.trade_sign_response,**pt.get("law",{}))
        return replace(e,trade_sign_response=law,maker_fee=pt["maker"],
                       taker_fee=pt["taker"],new_cost=Fraction(pt["cost"]))

    def region_membership(pt):
        d = Fraction(pt["shift"])
        return any((l<d or lc and l==d) and (d<r or rc and d==r)
                   for l,r,lc,rc in _fee_regions(fee_origin(pt),pt["mode"]))

    def profitable_fifo(pt):
        return fee_reference(pt)>0

    def mixed_market(pt):
        env = markets["Sign persistence"]
        law = replace(env.trade_sign_response, arrival=pt["a"])
        return replace(env, trade_sign_response=law, new_cost=Fraction(pt["cost"]))

    def mixed_numerator(pt):
        env = mixed_market(pt)
        law = env.trade_sign_response
        a, x = _ratio(law.arrival), _ratio(law.displaced)
        W = x*(law.far_ticks-3-Fraction(env.taker_fee))-2*Fraction(env.new_cost)
        A = a*(1-x)
        return (x+a*(1-x/2))*(W+A*(1-Fraction(env.maker_fee))/2)+A*(W/4+x/2)

    def mixed_reference(pt):
        env = mixed_market(pt)
        law = env.trade_sign_response
        a, x = law.arrival, law.displaced
        A = a*(1-x)
        D = 2*(1-(1-a/2)*(1-x/2))+A/4+A*A/(24*(x+A/2))
        return 1.5*D*paid_visit(env,"mixed")

    def square_reference(pt):
        e = markets[pt["name"]]
        model = fw.SignRound(e.decision)
        law = model.timing(e,pt["mode"],policy)["calendar_inventory"]
        return sum(q*q*prob for q,prob in law.items())

    def impact_reference(pt):
        e = markets[pt["name"]]
        model = fw.SignRound(e.decision,pt["multiple"])
        k = fw.compile_policy(model,model.states(e),e,pt["mode"],policy)
        return k.cumulants()[0]

    def impact_formula(pt):
        e = markets[pt["name"]]
        k = _kernel(e,pt["mode"])
        return k.cumulants()[0]+(pt["multiple"]-1)*k.mean_channels()["fill_mark"]

    def sparse_reference(pt):
        # Equal starting mass on the three inventories, independent of the tape.
        env = markets[pt["name"]]
        k = _kernel(env,pt["mode"])
        weights = dict(env.trade_sign_response.displacements())
        states = fw.SignRound(env.decision).states(env)
        initial = np.array([weights[d]/6 for q,s,d in states])
        return math.fsum(initial[k.source]*k.weight*k.gain)

    def clip_market(pt):
        env = markets[pt["name"]]
        if "arrival" in pt:
            env = replace(env,trade_sign_response=replace(env.trade_sign_response,arrival=pt["arrival"]))
        return env

    def second_lot(pt):
        env = clip_market(pt)
        law = env.trade_sign_response
        x, A = law.displaced, law.arrival*(1-law.displaced)
        B = law.far_ticks-3-env.taker_fee
        c = env.new_cost
        if pt["mode"] == "taker":
            return x*(B-c/2)
        H = 8*x*x+11*A*x+4*A*A
        F = (8*x*x+9*A*x+3*A*A)/H
        I = -2*A*(x+A)/H
        return (1-env.maker_fee)*A*(.5-F/4+I/8)+x*(B-I)-c*(2-F)

    def first_market(pt):
        return fw.sign_session_preset("First signed visit",displaced=.05,arrival=pt["a"],
                                      message=pt["cost"],news=pt["J"])

    def first_risk(pt):
        env = first_market(pt)
        g, a = pt["gamma"], pt["a"]
        K = math.cosh(g*env.news_move)
        def held(ticks):
            return K*math.exp(-g*ticks)
        normal = 1+a*(held(1-env.maker_fee)-1)/2
        if pt["mode"] == "maker":
            far = 1+a*(held(4-env.maker_fee)-1)/2
        else:
            trade = (held(3-env.taker_fee)+held(7-env.taker_fee))/2
            silence = (held(4-env.taker_fee)+held(6-env.taker_fee))/2
            far = a*trade+(1-a)*silence
        return math.exp(2*g*env.new_cost)*(.95*normal+.05*far)

    def priced_risk(pt):
        env = first_market(pt)
        model = fw.SignRound(env.decision)
        k = _kernel(env,pt["mode"])
        # Start flat. Draw the last sign symmetrically and the current book independently.
        weights = dict(env.trade_sign_response.displacements())
        initial = np.array([weights[d]/2 if q==0 else 0. for q,s,d in model.states(env)])
        return initial @ k.matrix(-pt["gamma"]) @ np.ones(k.n)

    near_break = [
        dict(mode="maker",maker=1/16,taker=1/16,cost=c,shift=d,law=dict(displaced=.5,arrival=.5))
        for c in (math.nextafter(.2375,0),.2375,math.nextafter(.2375,1))
        for d in (1/16,1/16+2**-54,1/16+2**-53)
    ]
    near_break.extend(dict(mode="maker",maker=f,taker=1/16,cost=c,shift=0)
                      for f,c in ((.5,.11375),(1/32,.19578125)))
    near_break.extend(dict(mode=m,maker=1/32,taker=1/16,cost=1/32,shift=d)
                      for m in fw.MODE_NAMES for cut in (.46875,2.4375)
                      for d in (math.nextafter(cut,0),cut,math.nextafter(cut,3)))
    ties = [dict(mode="maker",maker=f,taker=1/16,cost=c,shift=0)
            for f,c in ((.5,"91/800"),(1/32,"1253/6400"))]
    narrow = [dict(mode="maker",maker=0,taker=1/16,cost=23/32-2**-34,shift=d,
                   law=dict(displaced=.5,arrival=9/16,far_ticks=16))
              for d in (.5,.5+2**-31,.5+2**-30)]
    fee_checks = near_break+ties+narrow
    return {
        "sign-martingale":dict(symbolic=surprise),
        "mixed-flow":dict(formula=mixed_numerator, reference=mixed_reference,
                          points=[dict(cost=c,a=a) for c in (1/32,.1234375,"79/640",.14,.1875)
                                  for a in (0.,.03125,.125,.875)]),
        "signed-prices":dict(formula=fee_formula,reference=fee_reference,
            points=[dict(pt,shift=d) for pt in points for d in (0,.25,.46875,.5,1.,2.4375,2.5,8.,16.)]+fee_checks),
        "fee-boundary":dict(formula=region_membership,reference=profitable_fifo,
            points=[dict(mode=m,maker=fm,taker=ft,cost=c,shift=d) for m,fm,ft,c in
                    (("maker",.5,1/16,1/16),("taker",1/32,2.5,1/32),("mixed",.5,2.5,1/16))
                    for d in (0,1/256,.5,1.)]+fee_checks),
        "holding-time":dict(formula=lambda pt:_visit_values(markets[pt["name"]],pt["mode"])[3],
                            reference=square_reference,points=points),
        "joint-mark":dict(formula=impact_formula,reference=impact_reference,
                          points=[dict(pt,multiple=k) for pt in points for k in (0,2,5)]),
        "sparse-visit":dict(formula=lambda p:_sparse_gain(markets[p["name"]],p["mode"]),
                            reference=sparse_reference,points=points),
        "second-lot":dict(formula=second_lot,
                          reference=lambda p:markets[p["name"]].decision*_double_clip(clip_market(p),p["mode"]),
                          points=[t for p in points if p["mode"]!="maker" for t in (p,dict(p,arrival=0.))]),
        "first-visit":dict(formula=first_risk,reference=priced_risk,
                           points=[dict(mode=m,gamma=g,a=a,J=j,cost=c)
                                   for m in ("maker","mixed") for g in (.1,.2,.3)
                                   for a,j,c in ((1.,0,1/256),(.875,1,1/32),(.5,1,1/32),(.875,3,1/32))]),
    }


def verification_cases():
    extra = additional_markets()
    all_markets = fw.profile_markets(extra)
    times = []
    experiments = {m:{} for m in fw.MODE_NAMES}
    for name,e in all_markets.items():
        for m in fw.MODE_NAMES:
            experiments[m][name] = experiment(e,m)
        case = experiments["maker"][name]
        times.extend((case["model"].observe(state,e),e) for state in case["states"])
    return dict(definitions=definitions(),additional_markets=extra,unavailable={},
                evaluations=experiments,timing={m:times for m in fw.MODE_NAMES},claims=claims())


if __name__=="__main__":
    main()
