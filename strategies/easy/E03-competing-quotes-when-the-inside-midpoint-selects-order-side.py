"""Compete on firm inside prices when a scheduled customer's side depends on their midpoint."""

from dataclasses import replace
from fractions import Fraction
import math
import numpy as np
from math import isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _ratio(value):
    return value if isinstance(value, Fraction) else Fraction(str(value))


def customer_expiry(now, env):
    """The next odd slot, only on the last timer able to reach it before matching."""
    terms = env.customer_demand
    if (not isinstance(terms, fw.MidpointCustomer) or len(terms.value_increments) > 4
            or env.batch_interval):
        return None
    t, step, slot = map(_ratio, (now, env.decision, terms.slot))
    if t < 0 or step <= 0 or step > 2 * slot:
        return None
    event = (2 * ((t + slot) // (2 * slot)) + 1) * slot
    if float(event) <= now:
        event += 2*slot
    # The driver publishes each timer from the original epoch. Adding a
    # step to an already rounded timestamp can invent an extra legal timer.
    k = round(t/step)
    next_timer = float((k+1)*step if float(k*step)==now else t+step)
    deadline = float(event)
    if deadline <= now or next_timer <= now or env.effect_at(now) > deadline:
        return None
    if next_timer < deadline and env.effect_at(next_timer) <= deadline:
        return None
    return deadline


def _passive_gain(values, bid, ask, buy, sell, lot, message):
    """Incremental expected marked cash after the customer's private draw."""
    midpoint = (bid + ask) / 2
    gain = -message * (int(buy is not None) + int(sell is not None))
    for value, mass in values:
        if buy is not None and value <= midpoint:
            received = lot * (value - buy)
            gain += mass * (received / 2 if value == midpoint else received)
        if sell is not None and value >= midpoint:
            received = lot * (sell - value)
            gain += mass * (received / 2 if value == midpoint else received)
    return gain


def competing_orders(state, env, mode):
    """Return fee-inclusive instructions for one eligible P1 opportunity."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    if not isinstance(env.customer_demand, fw.MidpointCustomer):
        return ()
    image = fw.new_cohort_image(state, env)
    if image is None or image.perp_mark is None or not isfinite(image.perp_mark):
        return ()
    account = image.account
    expiry = customer_expiry(state.time, env)
    lot = _ratio(env.grid.lot)
    q = _ratio(state.inventory)
    if expiry is None or q not in (-lot, 0, lot) or lot > _ratio(env.size_benchmark):
        return ()

    slots = min(env.max_orders, env.max_messages)
    if state.time < account.message_reset:
        slots = min(slots, account.message_slots)
    if slots < 1:
        return ()
    maker_fee = env.trading_fee("maker")
    if (account.tier_eligible and account.fee_until is not None
            and expiry < account.fee_until):
        maker_fee = account.maker_fee
    taker_fee = env.trading_fee("taker")
    grid, touch = env.grid, image.touch
    if touch.bid_lots < 1 or touch.ask_lots < 1 or touch.bid >= touch.ask:
        return ()
    origin, tick_size = _ratio(grid.price_origin), _ratio(grid.tick)
    bid, ask = origin + touch.bid * tick_size, origin + touch.ask * tick_size
    mark = _ratio(image.perp_mark)
    values = tuple((mark + _ratio(delta), _ratio(p))
                   for delta, p in env.customer_demand.value_increments)
    # The matcher assigns any residual mass to the last atom. Its market
    # constructor allows a small rounding discrepancy in the supplied sum.
    if sum(p for _, p in values) != 1:
        remaining, effective = Fraction(1), []
        for value, mass in values[:-1]:
            weight = min(remaining, mass)
            effective.append((value, weight))
            remaining -= weight
        values = (*effective, (values[-1][0], remaining))
    mean = sum(value * mass for value, mass in values)
    message = _ratio(env.message_cost("new"))

    def ticket(side, tick, kind):
        if side * q >= lot:
            return None
        price = origin + tick * tick_size
        fee = maker_fee if kind == "post_only" else taker_fee
        all_in = price + side * (_ratio(fee.per_share) + _ratio(fee.fraction) * price)
        reduce = side * q < 0
        order = fw.mode_order(mode, side, all_in, grid.lot, touch, grid, maker_fee,
                              taker_fee, reduce_only=reduce, good_through=expiry)
        if order is None or order.kind != kind or order.limit != tick:
            return None
        return fw.QuoteIntent(side, all_in, grid.lot, good_through=expiry, reduce_only=reduce)

    best_gain, selected = 0, ()
    if mode in ("maker", "mixed") and touch.ask - touch.bid > 1:
        buy = ticket(1, touch.bid + 1, "post_only")
        sell = ticket(-1, touch.ask - 1, "post_only")
        for quotes in ((buy,), (sell,), (buy, sell)):
            if None in quotes or len(quotes) > slots:
                continue
            new_bid = bid + tick_size if quotes[0].side == 1 else bid
            new_ask = ask - tick_size if quotes[-1].side == -1 else ask
            if new_bid >= new_ask:
                continue
            buy_value = quotes[0].reservation if quotes[0].side == 1 else None
            sell_value = quotes[-1].reservation if quotes[-1].side == -1 else None
            gain = _passive_gain(values, new_bid, new_ask, buy_value, sell_value, lot, message)
            if gain > best_gain:
                best_gain, selected = gain, quotes

    if mode in ("taker", "mixed"):
        for side, through in ((1, touch.ask), (-1, touch.bid)):
            order = ticket(side, through, "ioc")
            if order is not None:
                gain = lot * side * (mean - order.reservation) - message
                if gain > best_gain:
                    best_gain, selected = gain, (order,)
    return selected


def policy(state, env, mode):
    """Route only P1 in a portfolio; single-book experiments pass its delivered view."""
    if isinstance(state, fw.PortfolioObservation):
        view = state.decision_book("P1")
        if view is None:
            return ()
        return tuple(fw.RoutedIntent("P1", intent) for intent in competing_orders(view, env, mode))
    return competing_orders(state, env, mode)


def _renewal_kernel(env,mode,algorithm):
    model = fw.RivalQuoteRound(env.decision)
    states = model.states(env)
    return fw.compile_policy(model,states,env,mode,algorithm)


def _renewal_convexity(env,mode,algorithm):
    if not any(move and mass for move,mass in env.customer_demand.value_increments):
        return lambda h: {"status":"unavailable","reason":"reference variance is zero"}
    model = fw.RivalQuoteRound(env.decision)
    states = model.states(env)
    kernel = fw.compile_policy(model,states,env,mode,algorithm)
    initial = kernel.stationary()
    # The ticket debit is the only cash flow between decision and order effect.
    tickets = np.zeros((kernel.n,len(kernel.labels)))
    for i,state in enumerate(states):
        orders = algorithm(model.observe(state,env),env,mode)
        tickets[i,kernel.labels.index("messages")] = -len(orders)*env.new_cost
    ids = np.arange(kernel.n)
    debits = fw.AdditiveKernel(kernel.n,ids,ids,np.ones(kernel.n),tickets,np.zeros(kernel.n),
                              labels=kernel.labels,block_seconds=env.decision,inventory=kernel.inventory)
    def regression(horizon):
        steps,remainder = divmod(horizon,env.decision)
        steps = int(steps)
        if remainder >= env.customer_demand.slot or remainder == 0:
            rounds = steps+int(remainder>0)
            return fw.joint_convexity(kernel,rounds*env.decision,initial)
        schedule = ([("round",steps)] if steps else [])+[("sent",1)]
        joint = fw.PeriodicKernel({"round":kernel,"sent":debits},schedule)
        return fw.joint_convexity(joint,(steps+1)*env.decision,initial)
    return regression


def _renewal_edge(env,mode,algorithm):
    """First moment from flat, including a possible absorbing position after a tariff change."""
    k = _renewal_kernel(env,mode,algorithm)
    if np.all(k.zero_cash_increments()):
        return 0.
    # With centered draws and strictly profitable submissions, one-way
    # trading earns only transient cash before the last reachable cap.
    changes = k.inventory[k.destination]-k.inventory[k.source]
    if (not (np.any(changes>0) and np.any(changes<0))
            and not math.fsum(move*mass for move,mass in env.customer_demand.value_increments)):
        return 0.
    # Adding a holding probability preserves the stationary occupation of every
    # class and its probability of being reached. Doubling gives that occupation
    # from the selected initial row even when trading eventually stops at a cap.
    occupation = (k.matrix().real+np.eye(k.n))/2
    for _ in range(48):
        old = occupation
        occupation = old@old
        occupation /= occupation.sum(axis=1,keepdims=True)
        if np.max(np.abs(old-occupation)) < 2.e-14:
            break
    else:
        raise ArithmeticError("renewal mean occupation did not converge")
    return float(occupation[0]@k._reward_rates().sum(axis=1))


def _outer_mass(env,mass):
    mass = _ratio(mass)
    delta = 2*env.grid.tick
    terms = replace(env.customer_demand,value_increments=((-delta,mass/2),(0.,1-mass),(delta,mass/2)))
    return replace(env,customer_demand=terms)


def _renewal_response(env, mode, dp=0, ds=0):
    """Edge limit and directional derivative on the adjacent action cell (§8)."""
    terms = env.customer_demand
    tick = _ratio(env.grid.tick)
    unit = tick*_ratio(env.grid.lot)
    f, t, c = _ratio(env.maker_fee)/tick, _ratio(env.taker_fee)/tick, _ratio(env.new_cost)/unit
    p = sum(_ratio(w) for move,w in terms.value_increments if move)
    if (tuple((b,a) for b,a,_ in terms.rival_quotes) != ((3,7),(-6,2),(0,4),(-5,0))
            or tuple((_ratio(x)/tick,_ratio(w)) for x,w in terms.value_increments)
               != ((-2,p/2),(0,1-p),(2,p/2))
            or (_ratio(env.capital_mark)-_ratio(env.grid.price_origin))%tick != tick/4):
        raise ValueError("renewal sensitivity requires the four rival books and centered three-atom law")
    w1,w2,w3,w4 = (_ratio(w) for _,_,w in terms.rival_quotes)
    # Compare first the exact gain, then the change into the requested
    # side of a tie. In each row keep (gain, slope, fill mass, slope).
    zero = (0,0,0,0)
    def action(weight, margin, hit=1, dh=0):
        value, change = hit*margin-c, dh*margin-hit*ds*t
        if (value,change) <= (0,0):
            return zero
        return tuple(weight*x for x in (value,change,hit,dh))
    bid = sale = ask = buy_ioc = sell_ioc = zero
    if mode != "taker":
        bid = action(w2,Fraction(13,4)-f,p/2,Fraction(dp,2))
        sale = action(w2,Fraction(3,4)-f)
        ask = action(w3,Fraction(3,4)-f,p/2,Fraction(dp,2))
    if mode != "maker":
        buy_ioc = action(w4,Fraction(1,4)-t)
        sell_ioc = action(w1,Fraction(11,4)-t)
    def combine(*rows):
        return tuple(map(sum,zip(*rows)))
    up = combine(bid,buy_ioc)
    down = combine(sale,ask,sell_ioc)
    buy_first = bid[:2] >= sale[:2]
    up0 = up if buy_first else buy_ioc
    down0 = combine(ask,sell_ioc) if buy_first else down
    gains = (up,combine(up0,down0),down)
    def product(a,b):
        return a[2]*b[2], a[3]*b[2]+a[2]*b[3]
    weights = (product(down0,down),product(up,down),product(up,up0))
    total = sum(w for w,_ in weights)
    if not total:
        return 0.,0.
    mean = sum(w*g[0] for (w,_),g in zip(weights,gains))/total
    slope = sum(dw*(g[0]-mean)+w*g[1] for (w,dw),g in zip(weights,gains))/total
    return float(mean*unit/env.decision),float(slope*unit/env.decision)


def _renewal_supplement(env,mode,algorithm,profile):
    measured = {"Time per event":"≤6 actions × 4 private atoms per live timer; one funded book",
                "Memory":"≤4 value atoms, 2 output tickets, 1 signed lot; constant storage",
                "Offline cost":"0 s of policy precomputation"}
    if env.customer_demand is None:
        unchanged = "0 edge throughout: no scheduled customer, elasticity undefined"
        return {**measured,"Capacity":"0 filled lots, 0 marginal edge from any legal size",
                "Volatility sensitivity":unchanged,"Toxicity sensitivity":unchanged,
                "Flow sensitivity":unchanged,"Fee sensitivity":unchanged,
                "Interval sensitivity":unchanged,"Latency class":"none: no profitable interval"}
    mu = profile["edge"]
    terms = env.customer_demand
    lot = env.grid.lot
    p = float(sum(_ratio(w) for move,w in terms.value_increments if move))
    bid_tick = env.grid.tick
    cash_tick = bid_tick*lot
    f,t,c = env.maker_fee/bid_tick,env.taker_fee/bid_tick,env.new_cost/cash_tick
    # Only the improving bid can add a missing direction as p increases.
    # In particular, restoring incidence cannot repair a lost sale.
    if not _renewal_response(_outer_mass(env,1),mode)[0]:
        break_text = "no profitable incidence on 0≤p≤1"
    elif _renewal_response(_outer_mass(env,0),mode)[0]:
        break_text = "positive throughout 0≤p≤1"
    else:
        threshold = 2*_ratio(env.new_cost)/(_ratio(lot)*(_ratio(3.25)*_ratio(bid_tick)-_ratio(env.maker_fee)))
        break_text = f"positive for p>{threshold} (≈{float(threshold):.8g})"
    base = _renewal_response(env,mode)[0]
    if not math.isclose(mu,base,rel_tol=1.e-10):
        raise ArithmeticError("renewal occupation and FIFO edge disagree")
    def response(*, fee=False, rms=False):
        left = _renewal_response(env,mode,ds=-1) if fee else (
            _renewal_response(env,mode,dp=-1) if p else None)
        right = _renewal_response(env,mode,ds=1) if fee else (
            _renewal_response(env,mode,dp=1) if p<1 else None)
        if left and right and (left[0]!=base or right[0]!=base):
            return f"left limit {left[0]:.8g}, right limit {right[0]:.8g} cash/s, no derivative"
        if not fee and not p:
            slope = 0. if rms else right[1]
            return f"elasticity undefined at zero, right slope {slope:.8g} cash/s"
        if left and right and -left[1]!=right[1]:
            scale = math.sqrt(p)/bid_tick if rms else 1.
            return f"left slope {-left[1]*scale:.8g}, right slope {right[1]*scale:.8g} cash/s"
        slope = -left[1] if left else right[1]
        if not base:
            return "zero recurrent edge, slope 0, elasticity undefined"
        if fee:
            return f"E_s={slope/base:.8g}"
        value = (2 if rms else 1)*p*slope/base
        return ("left " if p==1 else "")+f"elasticity {value if value else 0:.8g}"
    if not base:
        trapped = "zero recurrent edge, both slopes 0, elasticity undefined"
        return {**measured,"Capacity":"0→1 lot: zero recurrent increment, elasticity undefined",
                "Volatility sensitivity":f"{response(rms=True)}, {break_text}",
                "Toxicity sensitivity":f"{response()}, {break_text}",
                "Flow sensitivity":trapped,"Fee sensitivity":response(fee=True),
                "Interval sensitivity":trapped,"Latency class":"none: no profitable interval"}
    # At either physical cap only the reducing side is feasible. With a
    # strictly profitable eligible single on each side, the renewed book
    # can recycle that lot. See the admissibility and tariff proof in §8.
    passive_buy = 3.25-f-c/(p/2) if p else -math.inf
    passive_sell = .75-f-c
    immediate_buy = .25-t-c
    immediate_sell = 2.75-t-c
    buy = {"maker":passive_buy,"taker":immediate_buy,"mixed":max(passive_buy,immediate_buy)}[mode]
    sell = {"maker":passive_sell,"taker":immediate_sell,"mixed":max(passive_sell,immediate_sell)}[mode]
    tariff_break = 1+min(buy,sell)/t
    jump_rms = 2*bid_tick*math.sqrt(p)
    L,d = 2*terms.slot,env.effect_delay
    half = (L-d)/L
    return {**measured,"Capacity":f"0→1 lot: {mu/lot:.8g} cash/(s·share); optimum 1 lot at cap",
            "Volatility sensitivity":f"Brownian σ=0; no Brownian scale to vary in this law. "
                        f"Private-increment RMS {jump_rms:.8g} cash/share, {response(rms=True)}; {break_text}",
            "Toxicity sensitivity":f"Outer-pair mass p={p:.8g}, {response()}; {break_text}",
            "Flow sensitivity":f"Compulsory rate 1/{L:g}/s. Slightly slower calendar → {half:.8g}× base edge; "
                       f"higher rate → 0 by the timer gate. Positive for 0<rate≤1/{L:g}; no derivative at lock",
            "Fee sensitivity":f"Common shift (s−1)f_T: {response(fee=True)} at s=1, first zero at s={tariff_break:.8g}",
            "Interval sensitivity":f"Physical calendar fixed: left edge limit {half:.8g}× base; "
                       f"right limit 0. Profitable for 0.001≤Δ≤{L:g} s, no derivative at lock",
            "Latency class":f"min (maximum {L:g} s on the fixed schedule)"}


def renewal_experiment(env,mode):
    model = fw.RivalQuoteRound(env.decision)
    active = isinstance(env.customer_demand,fw.RenewedMidpointCustomer)
    capital = fw.position_capital("perpetual",-env.grid.lot,env.grid.lot,env.capital_mark,env.initial_margin)
    unit = env.grid.lot*env.grid.tick
    if active:
        options = {"convexity_at":_renewal_convexity(env,mode,policy),
                   "roi_options":{d:dict(max_fourier_bins=16384,max_enumeration_ops=5000) for d in (1,30)}}
        start = "flat at the first published rival quote, immediately before the first decision"
    else:
        options = {"tail":{"lower":"bounded","upper":"bounded","constant_wealth_path":True,
                           "basis":"no scheduled customer, no submitted tickets and zero marked position"},
                   "convexity_at":lambda h:{"status":"exact","beta":0.,"gamma":0.}}
        start = "empty flat funded P1 account, no customer and no submitted ticket"
    return dict(kind="finite",model=model,states=model.states(env),initial=0,capital=capital,
                profile_options=options,supplement=_renewal_supplement,
                trial=dict(initial=0,starting_state=start,horizon_seconds=4*env.decision,
                           cash_unit="currency",tilt_unit="1/currency",
                           tilts=tuple(x/unit for x in (-.1,-.05,.05,.1)),
                           paths=65536 if active else 64,seed=374201))


def selection_claims():
    """Independent §8 checks for private-value selection and the self-financing ledger."""
    def unilateral(sp):
        d, w, z, f, c, a, b, t = sp.symbols("d w z f c a b t", positive=True)
        h = w-d-f
        inner = (1-t)/2
        # Ask improvement alone. Both interior atoms buy at the improved ask.
        atom_sum = z*(inner*(h+a) + inner*(h-a) + t*(h-b)/2) - c
        return atom_sum, z*((1-t/2)*h-t*b/2)-c

    def joint(sp):
        d, w, z, f, c, a, b, t = sp.symbols("d w z f c a b t", positive=True)
        h = w-d-f
        inner = (1-t)/2
        # With both prices improved, each negative atom sells to the dealer.
        negative_value = -a
        bid = -(w-d)
        ask = w-d
        atom_sum = z*(inner*(negative_value-bid-f) + inner*(ask-a-f)
                      + t*(-b-bid-f)/2 + t*(ask-b-f)/2) - 2*c
        return atom_sum, z*(h-(1-t)*a-t*b)-2*c

    def marked(sp):
        q, x, s, p, v, f, cash, cost = sp.symbols("q x s p v f cash cost", real=True)
        after = cash - x*p - abs(x)*f - cost + (q+x)*(s+v)
        before = cash + q*s
        return after-before, q*v+x*(s+v-p)-abs(x)*f-cost

    def dilation(point):
        # Unit cycle pays -1 or +2 on a Bernoulli draw. Its cumulants follow
        # by centering the two atoms and removing three variance squares.
        p = point["probability"]
        variance = p*(1-p)
        cumulants = (-1+3*p, 9*variance, 27*variance*(1-2*p),
                     81*variance*(1-6*variance))
        n = point["order"]
        return point["cash"]**n * cumulants[n-1] / point["period"]

    def scaled_kernel(point):
        p, u, period = (point[k] for k in ("probability", "cash", "period"))
        k = fw.AdditiveKernel(1, [0,0], [0,0], [1-p,p], [-u,2*u], block_seconds=period)
        return k.cumulants(4)[point["order"]-1]

    points = [dict(probability=p,cash=u,period=h,order=n)
              for p,u,h in ((.18,.7,4.),(.4,2.,7.),(.66,1.25,13.))
              for n in range(1,5)]

    return {"one-side-selection": {"symbolic": unilateral},
            "joint-selection": {"symbolic": joint},
            "wealth-on-filled-and-unfilled-orders": {"symbolic": marked},
            "cash-and-clock-scaling": {"points": points, "formula": dilation, "reference": scaled_kernel}}


def renewal_claims():
    """Boundary checks on the four published rival books and symmetric three-atom law."""
    def still_trades(env,mode):
        # The payoff of waiting for a centered mark is zero; every selected
        # ticket strictly improves on waiting. Only a recurrent paid ticket
        # can supply positive limiting edge on this finite test market.
        kernel = _renewal_kernel(env,mode,policy)
        links = (kernel.matrix().real>0) | np.eye(kernel.n,dtype=bool)
        reach = np.linalg.matrix_power(links,kernel.n-1)
        closed = reach[0] & np.all(~reach | reach.T,axis=1)
        paid = kernel.reward[:,kernel.labels.index("messages")] < 0
        return int(np.any(closed[kernel.source] & paid))

    def fee_formula(point):
        # Best positive-net reducing bid/ask shift at the two inventory caps.
        f,t,c = map(_ratio,(.03,.07,.05))
        maker = (_ratio(3.25)-f-4*c, _ratio(.75)-f-c)
        taker = (_ratio(.25)-t-c, _ratio(2.75)-t-c)
        pair = {"maker":maker,"taker":taker,"mixed":tuple(map(max,zip(maker,taker)))}[point["mode"]]
        return int(_ratio(point["x"]) < min(pair))

    def fee_reference(point):
        x = _ratio(point["x"])
        env = fw.rival_quote_preset(maker=float(_ratio(.03)+x),taker=float(_ratio(.07)+x))
        mode = point["mode"]
        active = still_trades(env,mode)
        mu = _renewal_edge(env,mode,policy)
        cells = _renewal_supplement(env,mode,policy,{"edge":mu})
        possible = still_trades(_outer_mass(env,1),mode)
        for key in ("Toxicity sensitivity","Volatility sensitivity"):
            if ("no profitable incidence" in cells[key]) == bool(possible):
                raise ArithmeticError("incidence cannot restore an unavailable reducing direction")
        return active

    def incidence_formula(point):
        # v=2 sqrt(p) is the private innovation's RMS in ticks.
        if point["mode"] in ("taker","mixed"):
            # On the stated test books, both opposing IOCs remain profitable
            # throughout the centered support at these tariffs.
            return int(_ratio(.25)-_ratio(.07)>_ratio(point["c"]))
        return int(_ratio(point["v"])**2*(_ratio(3.25)-_ratio(point["f"])) > 8*_ratio(point["c"]))

    def incidence_reference(point):
        p = (_ratio(point["v"])/2)**2
        law = ((-2,float(p/2)),(0,float(1-p)),(2,float(p/2)))
        env = fw.rival_quote_preset(maker=point["f"],message=point["c"],increments=law)
        mode = point["mode"]
        active = still_trades(env,mode)
        if mode=="maker" and p and p*(_ratio(3.25)-_ratio(point["f"]))==2*_ratio(point["c"]):
            mu = _renewal_edge(env,mode,policy)
            cells = _renewal_supplement(env,mode,policy,{"edge":mu})
            if (mu or "left limit 0, right limit" not in cells["Toxicity sensitivity"]
                    or "right limit 0 cash/s" not in cells["Fee sensitivity"]
                    or "no derivative" not in cells["Volatility sensitivity"]):
                raise ArithmeticError("a zero-score bid must lose the tie to withdrawal")
        if p in (0,1):
            mu = _renewal_edge(env,mode,policy)
            cells = _renewal_supplement(env,mode,policy,{"edge":mu})
            fit = _renewal_convexity(env,mode,policy)(env.decision)
            if (mu>0) != bool(active) or fit["status"] != "unavailable":
                raise ArithmeticError("endpoint turnover or decision regression disagrees with support")
            if not p:
                nearby = _renewal_edge(_outer_mass(env,2.**-14),mode,policy)
                if (not math.isclose(nearby,mu,rel_tol=1.e-12)
                        or any("right slope 0" not in cells[key] for key in
                               ("Toxicity sensitivity","Volatility sensitivity"))):
                    raise ArithmeticError("inconsistent zero-incidence limit")
            else:
                # Check the printed left response independently by differentiating
                # the first cumulant with a much smaller, first-order secant.
                h = 2.**-21
                def rate(mass):
                    return _renewal_kernel(_outer_mass(env,mass),mode,policy).cumulants(1)[0]
                end = rate(1.)
                slope = (end-rate(1-h))/h
                for key,multiple in (("Toxicity sensitivity",1),("Volatility sensitivity",2)):
                    value = float(cells[key].split("left elasticity ")[1].split(";")[0])
                    if not math.isclose(value,multiple*slope/end,rel_tol=1.e-6,abs_tol=1.e-8):
                        raise ArithmeticError("endpoint elasticity disagrees with the cash cumulant")
        return active

    def boundary_law(point):
        base = fw.rival_quote_preset(message=point["ticket"])
        return _outer_mass(base,Fraction(point["p"]))

    def boundary_formula(point):
        return _renewal_response(boundary_law(point),point["mode"],dp=point["direction"])[point["order"]]

    def boundary_reference(point):
        env,mode,sign = boundary_law(point),point["mode"],point["direction"]
        if not sign:
            return _renewal_edge(env,mode,policy)
        # Approach the tie within a single action cell. Extrapolate the
        # value or differentiate using three distinct nonzero distances.
        h = Fraction(1,65536)
        a,b,c = (_renewal_edge(_outer_mass(env,Fraction(point["p"])+sign*i*h),mode,policy)
                 for i in (1,2,3))
        if point["order"]:
            return (-5*a+8*b-3*c)/(2*float(h))
        return 3*a-3*b+c

    def orbit_formula(point):
        period,step,delay = point["L"],point["h"],point["d"]
        if step>period:
            return 0.
        gap = math.gcd(period,step)
        phases = step//gap
        first = (Fraction(period,2)-delay)%gap
        attended = 1+math.floor((period-delay-first)/gap)
        return min(phases,max(0,attended))/phases

    def orbit_reference(point):
        period,step,delay = point["L"],point["h"],point["d"]
        base = fw.rival_quote_preset()
        env = replace(base,decision=step,effect_delay=delay,
                      customer_demand=replace(base.customer_demand,slot=period/2))
        repeat = math.lcm(period,step)
        due = [customer_expiry(t,env) for t in range(0,2*repeat,step)]
        attended = [e for e in due if e is not None and repeat<=e<2*repeat]
        if len(attended)!=len(set(attended)):
            raise ArithmeticError("two timers targeted one compulsory customer")
        return len(attended)/(repeat//period)

    def last_timer(point):
        # Assign each timer to the first customer strictly after the timer.
        # Orders sent at an event are processed after the customer.
        h, slot, delay = map(_ratio, (point['h'],point['slot'],point['delay']))
        event = float(point['odd']*slot)
        previous = float((point['odd']-2)*slot)
        dates = [float(n*h) for n in range(1+math.ceil(point['odd']*slot/h))]
        valid = [t for t in dates if previous<=t<event and float(_ratio(t)+delay)<=event]
        return max(valid,default=-1.)

    def timer_reference(point):
        base = fw.rival_quote_preset()
        env = replace(base,decision=point['h'],effect_delay=point['delay'],
                      customer_demand=replace(base.customer_demand,slot=point['slot']))
        target = point['odd']*_ratio(point['slot'])
        dates = [float(n*_ratio(point['h'])) for n in range(1+math.ceil(target/_ratio(point['h'])))]
        winners = [t for t in dates if customer_expiry(t,env)==float(target)]
        if len(winners)>1:
            raise ArithmeticError("duplicate decision at a rounded customer date")
        return winners[0] if winners else -1.

    fee_points = [dict(mode=mode,x=float(_ratio(limit)+_ratio(offset))) for mode,limit in
                  (("maker",.67),("taker",.13),("mixed",2.63)) for offset in (-.000001,0,.000001)]
    incidence_points = [dict(mode="maker",f=f,c=c,v=v) for f,c,v in
                        ((.05,.10,.49),(.05,.10,.50),(.05,.10,.51),
                         (.03,.05,.3),(.03,.05,.4),(.05,.025,.25))]
    incidence_points += [dict(mode=m,f=.03,c=.05,v=v) for m in fw.MODE_NAMES for v in (0,1.,2.)]
    boundaries = [dict(mode=m,ticket=.05,p=p,direction=direction,order=0)
                  for m in ("maker","mixed") for p in ("5/161","5/36","72/161")
                  for direction in (-1,0,1)]
    boundaries += [dict(mode="maker",ticket=0.,p="0",direction=1,order=1)]
    boundaries += [dict(mode="maker",ticket=.05,p=p,direction=1,order=1)
                   for p in ("5/161","5/36","72/161")]
    orbit_points = [dict(L=L,h=h,d=d) for L,h,d in
                    ((60,60,30),(60,59,30),(61,60,30),(59,60,30),
                     (72,60,30),(120,60,30),(60,48,30),(60,60,0))]
    return {"renewal-fee-withdrawal":dict(formula=fee_formula,reference=fee_reference,points=fee_points),
            "renewal-action-limits":dict(formula=boundary_formula,reference=boundary_reference,points=boundaries),
            "renewal-incidence-volatility":dict(formula=incidence_formula,reference=incidence_reference,
                                               points=incidence_points),
            "renewal-timer-orbit":dict(formula=orbit_formula,reference=orbit_reference,points=orbit_points),
            "published-timer":dict(formula=last_timer,reference=timer_reference,
                points=[dict(h=h,slot=s,delay=d,odd=n) for h,s,d in
                        ((30/7,30.,30.),(1/3,1/3,.5),(2/3,1/3,1/3),(60.,30.,30.))
                        for n in (1,3,7,9,15)])}


def competition_claims():
    """Stationary inventory correction and one-opportunity missing-cash comparisons."""
    from functools import lru_cache

    books = ((3,7),(-6,2),(0,4),(-5,0))
    weights = ((.15,.75,.05,.05),(.20,.05,.60,.15),(.15,.40,.10,.35))

    def market(point):
        return fw.rival_quote_preset(decision=1.,quotes=tuple(
            (b,a,w) for (b,a),w in zip(books,point["book_probabilities"])))

    def cash_over_inventory(point):
        env = market(point)
        model = fw.RivalQuoteRound(env.decision)
        rows, gains = {}, {}
        for q in (-1,0,1):
            edges = []
            for i,(_,_,weight) in enumerate(env.customer_demand.rival_quotes):
                state = (q,i)
                mode = point["mode"]
                orders = policy(model.observe(state,env),env,mode)
                for move,mass in env.customer_demand.value_increments:
                    dest,cash = model.settle(state,env,mode,orders,move,1)
                    edges.append((weight*mass,dest,sum(cash)))
            rows[q] = edges
            gains[q] = sum(p*y for p,_,y in edges)
        def transition(q,d):
            return sum(p for p,dest,_ in rows[q] if dest==d)
        left, up = transition(-1,0), transition(0,1)
        down, right = transition(0,-1), transition(1,0)
        balance = {-1:down*right,0:left*right,1:left*up}
        norm = sum(balance.values())
        pi = {q:v/norm for q,v in balance.items()}
        mean = sum(pi[q]*gains[q] for q in pi)
        h = {-1:(gains[-1]-mean)/left,0:0.,1:(gains[1]-mean)/right}
        variance = sum(pi[q]*p*(y-mean+h[dest]-h[q])**2
                       for q in rows for p,dest,y in rows[q])
        return mean/math.sqrt(variance*env.decision)

    def compiled_sharpe(point):
        env = market(point)
        model = fw.RivalQuoteRound(env.decision)
        kernel = fw.compile_policy(model,model.states(env),env,point["mode"],policy)
        mean,variance = kernel.cumulants(2)
        return mean/math.sqrt(variance)

    # The active affine pieces on 3.74 <= H <= 3.76. Their slopes are the
    # probability below H for the minimizing allocation; its sub-hurdle gains
    # fix the intercept. The independent matcher searches every permitted rival.
    pieces = {"E03":(659/400,13/16),"E10":(1441/800,7/8),
              "M18":(2883/1600,13/16),"E01":(1693/800,7/8)}
    def shortfall(point):
        base, slope = pieces[point["rule"]]
        return base+slope*(point["hurdle"]-3.75)

    @lru_cache(None)
    def fifo(hurdle):
        return fw.rival_quote_shortfalls(policy,hurdle)

    def physical_shortfall(point):
        return fifo(point["hurdle"])[point["rule"]]

    def mixture_formula(point):
        eta = point["rare_probability"]
        return (1-eta)*123/800-eta*19/200

    def mixture_reference(point):
        primary = fifo(3.75)
        eta = point["rare_probability"]
        # Give the rivals zero shortfall on the sweep. For E03, charge its
        # actual wealth shortfall on each sweep side and private revelation.
        outcomes = fw.rival_quote_shortfalls(policy, 3.75, sweep_outcomes=True)
        sweep_risk = math.fsum(o["probability"]*o["shortfall"] for o in outcomes.values())
        candidate = (1-eta)*primary["E03"]+eta*sweep_risk
        return min((1-eta)*primary[other]-candidate for other in ("E10","M18","E01"))

    return {
        "competition-sharpe-frontier":dict(formula=cash_over_inventory,reference=compiled_sharpe,
                points=[dict(book_probabilities=w,mode=m) for w in weights for m in fw.MODE_NAMES]),
        "competition-neighbour-shortfalls":dict(formula=shortfall,reference=physical_shortfall,
                points=[dict(hurdle=h,rule=r) for h in (3.74,3.75,3.76) for r in pieces]),
        "competition-mixture-dominance":dict(formula=mixture_formula,reference=mixture_reference,
                points=[dict(rare_probability=p) for p in (.02,.50,.70)])}


def profile_definitions():
    """The active scalings concern a neighbourhood of the specified renewal market."""
    result = {}
    for mode in fw.MODE_NAMES:
        skew_sign = "+" if mode == "mixed" else "−"
        beta = "+Θ(z₀)" if mode == "taker" else "−Θ(z₀)"
        gamma = "0 exactly" if mode == "taker" else "+Θ(z₀/d)"
        gamma_tau = "−Θ(z₀/d)" if mode == "maker" else gamma
        spread = "+" if mode == "maker" else "−"
        fill_mark = "zero" if mode == "taker" else "negative"
        incidence = ("Zero exactly for taker because its protected fills precede the centered draw."
                     if mode == "taker" else
                     "Positive Θ(1) in the active neighbourhood, retaining the change in inventory occupation.")
        roi = ("From the first rival pair and q=0 use log(e₀ᵀM(t)ⁿ1), "
               "n=T/L. Multiply derivative k at zero by (U/C)ᵏ for ROI cumulant k. "
                "Invert the finite law for strict loss and the five quantiles, "
               "and integrate the worst 5%, including fractional cutoff mass.")
        roi_scale = ("At fixed renewal ratios as n grows, mean +Θ(nU/C), SD +Θ(√n U/C), "
                     "skew " + skew_sign + "Θ(n⁻¹ᐟ²), excess +Θ(n⁻¹), strict loss exp[−Θ(n)]. "
                     "The five quantiles and lower ES grow as +Θ(nU/C). Nonmedian quantile "
                     "distances from the mean and the ES discount are Θ(√n U/C). "
                     "At rest ROI=0 with certainty and standardized moments are undefined.")
        result[mode] = {
            "Edge rate": ("μ=U g′(0)/L, with g(t)=log ρ(M(t)) for unit gain Y/U. "
                          "U=d z₀ and L is the customer period.",
                          "+Θ(U/L) at fixed renewal ratios with strictly positive mean. "
                          "No-customer edge is zero.", "exact"),
            "Sources of edge": ("On a fill of signed shares x book x(m−P), x(O−m) and −|x|f. "
                                "The position just before the customer earns q_pre D. A newly passive "
                                "fill earns xD. Each submitted ticket costs c.",
                                "At renewal each nonzero mean channel has magnitude Θ(U/L). "
                                "Spread " + spread + ", book/mark concession positive, fees and messages negative, "
                                "passive fill mark " + fill_mark + ". Centered D gives zero expected "
                                "pre-customer revaluation. All channels vanish at rest.", "exact"),
            "Variance rate": ("s²=U²g″(0)/L, including serial inventory dependence.",
                              "+Θ(U²/L) at nondegenerate renewal. Zero at rest.", "exact"),
            "Sharpe rate": ("g′(0)/√(L g″(0)).",
                            "+Θ(L⁻¹ᐟ²) at positive renewal edge and variance. Undefined at rest.", "exact"),
            "Signed skew time": ("L sgn(g‴)g‴²/g″³, with derivatives at zero.",
                                 skew_sign + "Θ(L) near the renewal inputs. Undefined at rest.", "exact"),
            "Kurtosis time": ("L g⁽⁴⁾(0)/g″(0)².",
                              "+Θ(L) near the renewal inputs. Undefined at rest.", "exact"),
            "Terminal loss exponent": ("−minₜ≤₀ g(t)/L on the reachable operating class.",
                                       "+Θ(1/L) at renewal with positive drift, attainable losses and "
                                       "an interior minimizer. Infinite at rest.", "numeric"),
            "Drawdown exponent": ("−t*/U for the negative nonzero root g(t*)=0. "
                                  "Within-round mark and ticket increments are bounded.",
                                  "+Θ(1/U) at renewal with both gain signs and an interior simple root. "
                                  "Infinite at rest.", "numeric"),
            "Tail class": ("At most one bounded fill, one bounded private move and two tickets per cycle. "
                           "Both wealth tails have finite support at each fixed horizon.",
                           "The endpoints are O((1+T/L)U). For many cycles the upper and lower endpoints "
                           "have orders +Θ(TU/L) and −Θ(TU/L) when a reachable cycle of each sign "
                           "can repeat. Both endpoints are zero at rest.", "exact"),
            "Decision-horizon convexity": ("Starting at a stationary pre-decision epoch, fit ΔW on "
                                           "1, x=ΔS and x²/2 through h=Δ.",
                                           "At renewal β is " + beta + " and Γ is " + gamma + ". "
                                           "On idle physical presets β=Γ=0.", "exact"),
            "Relaxation-horizon convexity": ("At h=−L/log|r₂| count the completed customer events. "
                                             "If a final timer has submitted tickets before the next event, "
                                             "include that debit and the actual mark displacement.",
                                             "At renewal β is " + beta + " and Γ is " + gamma_tau +
                                             ". The idle law has no relaxation horizon.", "exact"),
            "Inventory": ("πP=π. Aggregate both half-cycle holding times at each q. "
                          "RMS=√Eπq², maximum |q|=z₀ at renewal and τ=−L/log|r₂|.",
                          "Renewal RMS and bound +Θ(z₀), τ=+Θ(L) at fixed spectral gap. "
                          "As |r₂|↑1, τ=+Θ(L/(1−|r₂|)). Idle inventory is always zero.", "exact"),
            "Capital": ("C=m_init P₀ z₀ for either signed one-lot commitment on funded P1 "
                        "under the operating-credit convention.",
                        "+Θ(m_init P₀ z₀) in active and idle presets.", "exact"),
            "One-day ROI": (roi, roi_scale, "numeric"),
            "Thirty-day ROI": (roi, roi_scale, "numeric"),
            "Capacity": ("Compare the disabled clip with the permitted one-lot clip. "
                         "Its secant is [μ(z₀)−μ(0)]/z₀. The one-lot cap is the active optimum.",
                         "Positive Θ(U/(L z₀)) per share at renewal. Unit one-sided lot "
                         "elasticity there. Idle marginal gain is zero and elasticity is undefined.", "exact"),
            "Volatility sensitivity": ("The Brownian scale is zero in this renewal. Vary the RMS "
                                       "of its actual private mark increment, v=2d√p, at fixed outer "
                                       "size 2d and fixed clock. E_v=2p μ′(p)/μ(p).",
                                       incidence + " The break has the same p boundary as toxicity. "
                                       "Idle edge stays zero and elasticity is undefined.", "numeric"),
            "Toxicity sensitivity": ("Redistribute mass p equally between ±2d and leave 1−p at zero. "
                                     "E_p=p μ′(p)/μ(p), with policy and stationary law recomputed.",
                                     incidence + " Idle edge stays zero and elasticity is undefined.", "numeric"),
            "Flow sensitivity": ("Vary the compulsory arrival rate 1/L′ at fixed Δ and effect delay ℓ. "
                                 "If α is the long-run fraction of attainable events, μ=α E(Y per attended "
                                 "renewal)/L′. The centered mark still changes on skipped events.",
                                 "For Δ=L and ℓ=L/2 the limits as rate rises to, equals and exceeds "
                                 "1/L are μ₀/2, μ₀, 0. The jump is Θ(U/L), so no local elasticity "
                                 "exists there. Idle edge remains zero.", "exact"),
            "Fee sensitivity": ("Shift both per-share fees by (s−1)f_T. At s=1 inside the action "
                                "cell, ∂ₛμ=−f_T E[filled shares]/L. Recompute choices at every fee break.",
                                "Local elasticity −Θ(f_T E[filled shares]/(Lμ)) at the positive "
                                "renewal tariff. A loss of one reducing opportunity can stop recurrent "
                                "turnover. Idle fee sensitivity has zero slope and undefined elasticity.", "numeric"),
            "Interval sensitivity": ("Hold L and ℓ fixed. An event E can be served if Δ≤L and "
                                     "the earliest timer at or after E−L is at or before E−ℓ. "
                                     "Multiply the per-event edge by the attended fraction and 1/L.",
                                     "As Δ rises to, equals and exceeds L at ℓ=L/2, the edge limits "
                                     "are μ₀/2, μ₀, 0. The discontinuity is Θ(U/L), so the local "
                                     "elasticity is undefined. Idle edge remains zero.", "exact"),
            "Latency class": ("Largest admissible Δ with strictly positive long-run edge on the "
                              "fixed opportunity schedule.",
                              "Maximum L at this renewal, +Θ(L) for the same clock ratios. "
                              "No profitable interval at rest.", "exact"),
            "Time per event": ("Compare at most four private atoms on three passive proposals "
                               "and two protected IOCs, plus withdrawal.",
                               "Θ(1) on a fixed-precision grid with the bounded atom count.", "exact"),
            "Memory": ("Store one signed holding, at most two outstanding tickets and the "
                       "declared law of at most four atoms.",
                       "Θ(1) live policy storage.", "exact"),
            "Offline cost": ("Read the finite law and venue terms. The policy requires no numerical solve.",
                             "Θ(1) initialization and zero offline numerical precomputation.", "exact"),
        }
    return result


def additional_markets():
    env = fw.rival_quote_preset()
    return {env.name: env}


def timing_cases():
    env = fw.rival_quote_preset()
    model = fw.RivalQuoteRound(env.decision)
    all_states = [(model.observe(s, env), env) for s in model.states(env)]
    ordinary = fw.market_preset("Common")
    idle = fw.RivalQuoteRound(ordinary.decision)
    all_states.append((idle.observe((0, 0), ordinary), ordinary))
    return {m: all_states for m in fw.MODE_NAMES}


def verification_cases():
    extra = additional_markets()
    markets = fw.profile_markets(extra)
    return dict(definitions=profile_definitions(), unavailable={}, additional_markets=extra,
                evaluations={m: {name: renewal_experiment(env, m) for name, env in markets.items()}
                             for m in fw.MODE_NAMES}, timing=timing_cases(),
                claims={**selection_claims(), **renewal_claims(), **competition_claims()})


def main():
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--common", action="store_true", help="print the common-market comparison")
    commands.add_argument("--profile", action="store_true", help="print the three complete profile tables")
    args = parser.parse_args()
    extra = additional_markets()
    markets = {"Common": fw.market_preset("Common")} if args.common else fw.profile_markets(extra)
    values = {m: {} for m in fw.MODE_NAMES}
    for mode in fw.MODE_NAMES:
        for name, env in markets.items():
            case = renewal_experiment(env, mode)
            kernel = fw.compile_policy(case["model"], case["states"], env, mode, policy)
            result = fw.policy_profile(kernel, env.decision, case["capital"],
                                       initial=case["initial"], **case["profile_options"])
            if args.common:
                values[mode] = fw.catalogue_headline(result)
            else:
                values[mode][name] = {**fw.core_cells(kernel, result),
                                      **case["supplement"](env, mode, policy, result)}
    if args.common:
        print(json.dumps(values, allow_nan=False))
    else:
        print(fw.render_profiles(profile_definitions(), values, {}, additional_markets=extra))


if __name__ == "__main__":
    main()
