"""Quote for a completed trade margin until the open lot reaches its service age.

The policy uses one funded linear perpetual, the delivered oracle and displayed
touch, the confirmed position, the latest delivered execution and outstanding
order status. The settlement, FIFO, price, flow, funding and message modules
of the shared framework own all dynamics and cash flows.
"""

from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache
from math import isfinite, nextafter, sqrt
from pathlib import Path
import sys
import math

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


def _ratio(value):
    """Read a decimal price, quantity or time in its supplied venue units."""
    return value if isinstance(value, Fraction) else Fraction(str(value))


@dataclass(frozen=True)
class ServiceTerms:
    """Opening half-band and paired margin in half-spreads, service age in decisions."""
    opening_half_spreads: float = .5
    target_half_spreads: float = 1.
    service_decisions: int = 8

    def __post_init__(self):
        ratios = self.opening_half_spreads, self.target_half_spreads
        if not all(isfinite(x) and x > 0 for x in ratios):
            raise ValueError("opening band and completed margin must be finite and positive")
        if 2 * _ratio(self.opening_half_spreads) < _ratio(self.target_half_spreads):
            raise ValueError("two opposite opening fills must cover the paired margin")
        if type(self.service_decisions) is not int or self.service_decisions < 1:
            raise ValueError("service age must be a positive integer number of decisions")


DEFAULT_TERMS = ServiceTerms()


def _tick_price(grid, tick):
    return _ratio(grid.price_origin) + tick * _ratio(grid.tick)


def _cash_basis(report, grid):
    """Original per-unit purchase cost of a long or net sale proceeds of a short."""
    raw_price = _tick_price(grid, report.tick)
    return raw_price + report.side * _ratio(report.fee_cash) / _ratio(grid.lot)


def age_orders(state, env, mode, terms=DEFAULT_TERMS):
    """Compute the funded P1 tickets from one delivered physical or reduced image."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown mode")
    grid = env.grid
    if grid.lot > env.size_benchmark:
        return ()

    # A decision may use only delivered orders and prices. A reduced experiment
    # supplies its delivered oracle as reference and its external touch as outside.
    now = getattr(state, "time", None)
    if isinstance(state, fw.BookObservation):
        account = None
        oracle, touch = state.reference, state.outside
    else:
        image = fw.new_cohort_image(state, env)
        if image is None:
            return ()
        account = image.account
        oracle, touch = image.oracle, image.touch

    arrival = env.effect_at(now) if now is not None else None
    expiry = float(_ratio(arrival) + _ratio(env.decision)) if arrival is not None else None
    close_side = 0
    risk_exit = False
    if state.inventory != 0:
        if abs(state.inventory) != grid.lot:
            raise ValueError("expected one confirmed open lot")
        opened = getattr(state, "last_fill", None)
        if opened is None:
            return ()
        opened = fw.delivered_fill(opened, now, env)
        if opened is None or opened.fill_lots != 1 or opened.remaining:
            raise ValueError("expected a delivered one-lot execution on a completed ticket")
        if opened.side * grid.lot != state.inventory:
            raise ValueError("latest execution side disagrees with confirmed inventory")
        basis = _cash_basis(opened, grid)
        close_side = -opened.side
        deadline = _ratio(opened.source) + terms.service_decisions * _ratio(env.decision)
        risk_exit = _ratio(now) >= deadline
        if not risk_exit:
            if _ratio(arrival) >= deadline:
                return ()
            # A good-through time is inclusive. Round its float representation
            # down when the exact deadline falls between two representable times.
            if _ratio(expiry) > deadline:
                expiry = float(deadline)
                if _ratio(expiry) > deadline:
                    expiry = nextafter(expiry, float("-inf"))
                if expiry <= arrival:
                    return ()

    maker_fee = env.trading_fee("maker")
    taker_fee = env.trading_fee("taker")
    if (account is not None and account.tier_eligible and account.fee_until is not None
            and expiry < account.fee_until):
        maker_fee = account.maker_fee

    if not close_side:
        if oracle is None or not isfinite(oracle):
            return ()
        center = _ratio(oracle)
        width = _ratio(env.half_spread) * _ratio(terms.opening_half_spreads)
        reservations = ((1, center - width), (-1, center + width))
    elif risk_exit:
        # Protect the delivered opposing touch. A maker must back off one tick.
        # Solve in integer-tick cash units so a fee at equality still crosses.
        contra = touch.ask if close_side == 1 else touch.bid
        tick = contra - close_side if mode == "maker" else contra
        price = _tick_price(grid, tick)
        fee = maker_fee if mode == "maker" else taker_fee
        charge = _ratio(fee.per_share) + _ratio(fee.fraction) * price
        reservations = ((close_side, price + close_side * charge),)
    else:
        margin = _ratio(env.half_spread) * _ratio(terms.target_half_spreads)
        reservations = ((close_side, basis - close_side * margin),)

    intents = []
    for side, boundary in reservations:
        order = fw.mode_order(mode, side, boundary, grid.lot, touch, grid, maker_fee,
                              taker_fee, reduce_only=risk_exit, good_through=expiry)
        if order is not None:
            intents.append(fw.QuoteIntent(side, boundary, grid.lot, good_through=expiry,
                                          reduce_only=risk_exit))
    return tuple(intents)


def policy(state, env, mode):
    """Submit at most one ticket per side, routed only to P1 in a portfolio."""
    if isinstance(state, fw.PortfolioObservation):
        primary = state.decision_book("P1")
        if primary is None:
            return ()
        return tuple(fw.RoutedIntent("P1", order) for order in age_orders(primary, env, mode))
    return age_orders(state, env, mode)

# Physical profile

CHANNELS = ("spread", "fees", "fair_value_basis", "fill_mark", "inventory_mark", "funding",
            "rewards", "messages", "liquidation_penalty", "transfer_cost", "transit_mark")
FIELDS = ("time", "gain", "q", "mark", "age", "target_gap", "committed", "known_orders",
          "dislocation_sign", "basis_sign", "tier", "left_q", "left_basis", "left_stopped",
          "q2_seconds", "basis_cash", "short_seconds", "flat_seconds", "long_seconds") + CHANNELS

def physical_trace(env, mode, algorithm, horizon, seed, *, sample_interval=None):
    step = env.decision
    spacing = step if sample_interval is None else sample_interval
    samples = round(horizon / spacing) + 1
    if not math.isclose((samples - 1) * spacing, horizon):
        raise ValueError("expected a whole number of decision intervals")
    rows = np.zeros((samples, len(FIELDS)))
    delivered = None
    index = 0

    def decide(state, environment, which):
        nonlocal delivered
        book = state.books.get("P1")
        if book is not None:
            delivered = book.last_fill
        return algorithm(state, environment, which)

    def capture(t, view):
        nonlocal index
        book = view["books"]["P1"]
        q = book["q"]
        age = gap = 0.
        if q:
            if abs(q) != env.grid.lot:
                raise ArithmeticError("one-lot physical limit")
            pending = [(n.source, seq, n) for _, seq, n in book["information_in_flight"]
                       if isinstance(n, fw.OrderNotice) and n.fill_lots]
            last = max(pending)[-1] if pending else delivered
            if last is None or last.side * env.grid.lot != q:
                raise ArithmeticError(("missing opening receipt", t, q, pending, delivered))
            age = (t - last.source) / step
            opening_price = env.grid.price(last.tick) + last.side * last.fee_cash / (last.fill_lots * env.grid.lot)
            gap = last.side * (opening_price - book["mark"]) / env.half_spread
            gap += DEFAULT_TERMS.target_half_spreads
        eligible = view["funding_eligibility"]["P1"]
        if t and (eligible is None or not math.isclose(eligible[0], t, abs_tol=1.e-9)):
            raise ArithmeticError(("missing cutoff holdings", t, eligible))
        _, old_q, basis, stopped = eligible or (t, 0., 0., False)
        book_seconds = view["inventory_seconds"]["P1"]
        residence = [book_seconds.get(pos * env.grid.lot, 0.) for pos in (-1, 0, 1)]
        if not math.isclose(sum(residence), t, rel_tol=1.e-10, abs_tol=1.e-8):
            raise ArithmeticError(("omitted residence time", t, book_seconds))
        clock = t, view["gain"], q, book["mark"], age, gap, len(book["holds"]), len(book["private_known_orders"])
        phase = book["sign"]["dislocation"], book["sign"]["basis"], book["previous_volume"]
        rows[index] = (*clock, *phase, old_q, basis, stopped, book["integrated_q2"],
                       book["inventory_basis_mark"], *residence, *(view["channels"].get(k, 0.) for k in CHANNELS))
        index += 1

    result = fw.portfolio_path(env, mode, decide, horizon, seed,
        **portfolio_options(env),
        evaluator=capture, sample_interval=spacing, sample_fields=("gain","channels","books","funding_eligibility","inventory_seconds"),
    )
    if index != samples or not math.isclose(rows[-1,1], sum(result["channels"].values()), abs_tol=1.e-9):
        raise ArithmeticError("physical account gain differs from summed cash channels")
    return rows

F = {name:i for i, name in enumerate(FIELDS)}
START = ("initial",)

def projection_phase(row, level):
    q = float(row[F["q"]])
    if level == "inventory":
        return (q,)
    b = int(row[F["basis_sign"]])
    if level == "mark":
        return q,b
    # Once the time constraint binds, the reservation no longer uses acquisition cost.
    stage = (0 if q == 0. else 3 if row[F["age"]] >= DEFAULT_TERMS.service_decisions else
             1 if row[F["target_gap"]] <= 1. else 2)
    if level == "age":
        return q,b,stage
    if level in ("market", "market_report"):
        market = (q, b, stage, int(row[F["dislocation_sign"]]))
        if level == "market_report":
            return (*market, int(row[F["known_orders"]] > 0))
        return market
    raise ValueError(level)

def match_cycle_mean(env, sheets, src, dst, controls, weights, hour, target):
    """Adjust only within-destination payment weights for a two-period mean."""
    counts = np.bincount(src)
    n = len(counts)
    if hour <= 1 or np.any(dst == 0) or not np.all(counts):
        raise ValueError("expected a transient first step and complete operating rows")
    # Every allowed change preserves the destination counts. Compute the
    # expected visits before each payment once, on the unweighted chain.
    P = np.bincount(src*n + dst, minlength=n*n).reshape(n,n) / counts[:,None]
    visits = np.zeros(n)
    settlements = np.zeros(n)
    law = np.zeros(n)
    law[0] = 1.
    for step in range(1, 2*hour+1):
        visits += law
        if step % hour == 0:
            settlements += law
        law = np.einsum("i,ij->j", law, P)
        law /= law.sum()
    ends = np.vstack([rows[1:] for rows, _ in sheets])
    cash = np.vstack([np.diff(rows[:,F["spread"]:],axis=0) for rows, _ in sheets])
    cash[:,CHANNELS.index("funding")] = 0.
    funding = np.array([eligible_funding(env, row) for row in ends])
    score = (visits[src]*cash.sum(axis=1) + settlements[src]*funding) / counts[src]

    # Project out each destination indicator and both exposure controls in
    # the weighted inner product. Leave the independent inception fit intact.
    direction = np.zeros(len(src))
    for i in range(1,n):
        subset = src == i
        d, w = dst[subset], weights[subset]
        mass = np.bincount(d,w)
        def center(v):
            return v - np.bincount(d,w*v)[d]/mass[d]
        y = center(score[subset])
        x = np.column_stack([center(v) for v in controls[subset].T])
        scale = x.std(axis=0)
        x = x[:,scale > 0] / scale[scale > 0]
        root = np.sqrt(w)
        coef = np.linalg.lstsq(root[:,None]*x,root*y,rcond=1.e-12)[0]
        direction[subset] = y - np.einsum("ij,j->i",x,coef)
    norm = np.sum(weights * direction**2)
    if not norm > 0:
        raise ArithmeticError("no residual variation in operating cash")
    adjustment = (target - np.sum(weights*score)) / norm
    result = weights * (1 + adjustment*direction)
    if not np.isfinite(result).all() or np.any(result <= 0):
        raise ArithmeticError("minimum-change correction produced an invalid weight")
    if (abs(np.sum(result*score)-target) > 1.e-12 or
            np.max(abs(np.bincount(src*n+dst,result-weights))) > 1.e-10):
        raise ArithmeticError("cycle mean or destination constraint missed")
    return result


def eligible_funding(env, row):
    if row[F["left_stopped"]]:
        return 0.
    return env.funding_cash(row[F["left_q"]],row[F["left_basis"]])


def transition_weights(env, sheets, states, F, *, include_start=False, hour=None, target=None):
    """Match the old position's spot martingale integral and predictable bracket."""
    speed, _ = fw.isolated_spot_moments(env)
    idx={key:i for i,key in enumerate(states)}
    xall, src, dst, lengths = [], [], [], []
    for rows, keys in sheets:
        M=np.diff(rows[:,F['inventory_mark']]-rows[:,F['basis_cash']])
        bracket=speed*np.diff(rows[:,F['q2_seconds']])
        xall.append(np.column_stack((M,M*M-bracket)))
        src.extend(idx[key] for key in keys[:-1])
        dst.extend(idx[key] for key in keys[1:])
        lengths.append(len(M))
    xall=np.vstack(xall)
    src,dst=np.asarray(src),np.asarray(dst)
    weights=np.ones(len(src))
    for s,state in enumerate(states):
        if state == START and not include_start:
            continue
        sub=src==s
        weights[sub], _ = fw.balance_exposure(xall[sub],dst[sub])
    if target is not None:
        weights = match_cycle_mean(env,sheets,src,dst,xall,weights,hour,target)
    report=[]
    for s,state in enumerate(states):
        if state == START and not include_start:
            continue
        sub = src == s
        w, x = weights[sub], xall[sub]
        scale = np.sqrt(np.mean(x*x,axis=0))
        active = scale > 0.
        residual = np.mean(w[:,None]*x[:,active],axis=0)/scale[active]
        err = float(np.max(abs(residual),initial=0.))
        if err >= 1.e-10:
            raise ArithmeticError("adjusted weights missed a spot exposure moment")
        report.append(dict(state=state,count=len(w),minimum=float(w.min()),maximum=float(w.max()),
                           effective=float(w.sum()**2/np.dot(w,w)),scaled_residual=err))
    return np.split(weights,np.cumsum(lengths)[:-1]),report



def periodic_fit(env, records, stride, level="age", bin_width=.5, openings=(), *,
                 calibrate=False, calibrate_start=False, target=None):
    B = stride * env.decision
    hour = round(env.funding_period/B)
    epoch = round(env.reward_period/B)
    if (not math.isclose(B*hour, env.funding_period) or
        not math.isclose(B*epoch, env.reward_period) or hour%epoch):
        raise ValueError("funding and programme periods must contain complete fit intervals")
    common_split = env.name == "Common" and epoch > 1
    kinds = ("ordinary", "reward", "funding") if common_split else ("ordinary", "funding")
    sheets = []
    seen = {START}
    for data in records:
        rows = data[::stride]
        if len(data) != (len(rows)-1)*stride+1:
            raise ValueError("path ended between projection boundaries")
        keys = [START] + [projection_phase(row,level) for row in rows[1:]]
        seen.update(keys)
        sheets.append((rows,keys))
    states = (START,*sorted(seen-{START}))
    grids = {kind:fw.SampledPolicyGrid(states,
            [0 if key==START else key[0] for key in states], CHANNELS, B,
            cash_bin=bin_width*env.grid.lot*env.half_spread,price_bin=bin_width*env.half_spread,
            max_groups=300000) for kind in kinds}
    if target is not None and not calibrate_start:
        raise ValueError("matching the two-period mean requires the fitted opening law")
    weight_sheets = sheets
    if calibrate_start:
        if not calibrate or hour <= 1 or common_split:
            raise ValueError("opening calibration requires an ordinary first block and exposure calibration")
        # Both the long histories' first blocks and the independent openings
        # start from the same empty account. Calibrate their marks together.
        openings = tuple(openings)
        weight_sheets = sheets + [
            (rows[[0, -1]], (START, projection_phase(rows[-1], level))) for rows in openings]
    weights = (transition_weights(env, weight_sheets, states, F, include_start=calibrate_start,
                                  hour=hour, target=target)[0]
               if calibrate else [None]*len(sheets))
    for (rows,keys), row_weights in zip(sheets,weights):
        gains = np.diff(rows[:,F["spread"]:],axis=0)
        px = np.diff(rows[:,F["mark"]])
        for j,(src,dst,cash,move) in enumerate(zip(keys, keys[1:], gains, px), start=1):
            weight = 1. if row_weights is None else row_weights[j-1]
            subs = cash[CHANNELS.index("funding")]
            row = rows[j]
            funding = eligible_funding(env,row)
            if not math.isclose(subs,funding if j%hour==0 else 0.,abs_tol=1.e-11):
                raise ArithmeticError("funding differs from its eligible holding")
            base = cash.copy()
            base[CHANNELS.index("funding")] = 0.
            if common_split and j%epoch:
                if cash[CHANNELS.index("rewards")]:
                    raise ArithmeticError("reward away from settlement")
                grids["ordinary"].add(src,dst,base,move,weight=weight)
            else:
                grids["reward" if common_split else "ordinary"].add(src,dst,base,move,weight=weight)
                base[CHANNELS.index("funding")]=funding
                # START is reached only on the first ordinary block. Preserve
                # its hypothetical funding row when calibrating that opening.
                funding_weight = 1. if calibrate_start and src == START else weight
                grids["funding"].add(src,dst,base,move,weight=funding_weight)
    for i, rows in enumerate(openings, start=len(sheets)):
        if not math.isclose(rows[-1,F["time"]],B):
            raise ValueError("nonmatching inception horizon")
        cash = rows[-1,F["spread"]:]-rows[0,F["spread"]:]
        opening_weight = weights[i][0] if calibrate_start else 1.
        grids["ordinary"].add(START,projection_phase(rows[-1],level),cash,
                             rows[-1,F["mark"]]-rows[0,F["mark"]],weight=opening_weight)
    for k in kinds:
        if not grids[k].counts[0]:
            # The unique fresh phase has no incoming edge and never occurs at a later cutoff.
            grids[k].add(START, states[1], np.zeros(len(CHANNELS)), 0.)
    kernels, counts = {}, {}
    for kind, grid in grids.items():
        missing=[key for key,count in zip(states,grid.counts) if not count]
        if missing:
            raise ValueError((kind,"empty empirical source phase",missing))
        kernels[kind],_ = grid.compile()
        counts[kind] = grid.counts.copy()
    schedule=[]
    if common_split:
        for i in range(hour//epoch):
            schedule.extend([("ordinary",epoch-1),("funding" if i==hour//epoch-1 else "reward",1)])
    elif hour>1:
        schedule=[("ordinary",hour-1),("funding",1)]
    else:
        schedule=[("funding",1)]
    return fw.PeriodicKernel(kernels,schedule),states,counts

def capital(e):
    return fw.position_capital("perpetual",-e.grid.lot,e.grid.lot,e.capital_mark,e.initial_margin)

def terminal_regression(e,m,algorithm,h,seed,cycles=2):
    """Rotate through every reward phase; average actual left-limit eligible funding over its orbit."""
    orbit=round(e.funding_period/e.reward_period)
    count=round(e.reward_period/e.decision)
    if not math.isclose(orbit*e.reward_period,e.funding_period):
        raise ValueError("funding orbit for the unconditional regression")
    dy,dx=[],[]
    for i in range(count*cycles):
        before=(2*count+(i%count))*e.decision
        end=before+h
        endpoints={}
        funding=[]
        def capture(t,v):
            if t==before or t==end:
                endpoints[t]=(v["marks"]["P1"],v["gain"]-v["channels"]["funding"])
            if before<t<=end and math.isclose(t/e.reward_period,round(t/e.reward_period),abs_tol=1.e-12):
                due,q,b,stopped=v["funding_eligibility"]["P1"]
                if not math.isclose(t,due):
                    raise ArithmeticError("regression funding exposure from wrong date")
                funding.append(0. if stopped else e.funding_cash(q,b))
        fw.portfolio_path(e,m,algorithm,end,seed+i,
                **portfolio_options(e),
                evaluator=capture,sample_interval=e.decision,
                sample_fields=("gain","marks","channels","funding_eligibility"))
        x,y=endpoints[before]; xx,yy=endpoints[end]
        dx.append(xx-x);dy.append(yy-y+math.fsum(funding)/orbit)
    return fw.fit_convexity(fw.PathSample(np.array(dy),np.array(dx),None))

def profile_inputs(e,m,algorithm,records):
    residence_index=[F[k] for k in ("short_seconds","flat_seconds","long_seconds")]
    mass=np.zeros(3)
    prices,gains=[],[]
    for v in records:
        mid=len(v)//2
        mass += v[-1,residence_index]-v[mid,residence_index]
        prices.append(np.diff(v[mid:,F["mark"]]))
        gains.append(np.diff(v[mid:,F["gain"]]))
    empirical=dict(zip(e.grid.lot*np.arange(-1,2),mass/mass.sum()))
    cache={e.decision:fw.fit_convexity(fw.PathSample(np.concatenate(gains),np.concatenate(prices),None))}
    def convexity(h):
        if h not in cache:
            cache[h]=terminal_regression(e,m,algorithm,h,361000)
        return cache[h]
    tail=dict(lower="exponential (all finite tilts)",upper="exponential (all finite tilts)",
              basis="one lot, bounded tickets and lots per decision, and continuous exposure through a missed offset")
    bins = 16384 if e.name == "Jump-prone" and m == "mixed" else 2048
    if e.name == "Toxic flow" and m == "taker":
        bins = 65536
    # Resolve strict loss on the same side of 5% as the one-day quantile.
    refine_day = e.name == "Slow block" and m in ("maker", "mixed")
    return dict(roi_options={1:dict(max_fourier_bins=131072 if refine_day else bins),
                             30:dict(max_fourier_bins=bins)},tail=tail,
                calendar_inventory=empirical,inventory_extrema=e.grid.lot,convexity_at=convexity)

def portfolio_options(e):
    return dict(books=tuple(fw.PORTFOLIO_BOOKS) if e.name=="Common" else ("P1",),
                funded_books=("P1",),observed_books=("P1",),wallet=False,depth_levels=2,
                book_law="preset",path_cap=100000000)


def funding_cycle_grid(env):
    labels = ("fresh account", "operating account")
    currency = env.half_spread * env.grid.lot
    model = fw.SampledPolicyGrid(labels, (0.,0.), CHANNELS, env.funding_period,
                                cash_bin=.05*currency, price_bin=.05*env.half_spread)
    return labels, model


def whole_cycles(env, records):
    labels, model = funding_cycle_grid(env)
    hour = round(env.funding_period / env.decision)
    observed = []
    for rows in records:
        if len(rows) != 2*hour+1:
            raise ValueError("expected the opening and following full funding periods")
        cash = np.diff(rows[::hour,F["spread"]:],axis=0)
        for source,channels,move in zip(labels,cash,np.diff(rows[::hour,F["mark"]])):
            model.add(source, labels[1], channels, move)
        observed.append(cash.sum(axis=1))
    return model.compile()[0], np.array(observed)


def funding_cycle_weights(env, gain, old_spot, integrated_q2, theta):
    """Retain paid cash and price marks while matching exposure-controlled training moments."""
    variance, exponent = fw.isolated_spot_moments(env, theta*env.grid.lot)
    occupied = integrated_q2 / env.grid.lot**2
    cash_transform = np.expm1(gain[:, None] * theta)
    exposure_control = np.expm1(old_spot[:, None]*theta - occupied[:, None]*exponent)
    # Both the cash mean and its exponential means use unbiased path observations.
    # The actual kernel pays the full gain; the old spot term is a training control.
    constraints = np.column_stack((
        old_spot, old_spot**2 - variance*integrated_q2,
        gain - np.mean(gain-old_spot),
        cash_transform - (cash_transform-exposure_control).mean(axis=0),
    ))
    scale = constraints.std(axis=0)
    if not np.all(scale > 0.) or not np.isfinite(constraints).all():
        raise ArithmeticError("physical funding marks do not span the calibration moments")
    standardized = constraints / scale
    _, singular, axes = np.linalg.svd(standardized-standardized.mean(axis=0), full_matrices=False)
    if singular[-1] <= np.finfo(float).eps * max(standardized.shape) * singular[0]:
        raise ArithmeticError("rank-deficient funding-period calibration moments")
    # Rotate the uncentered equations onto the covariance axes. The invertible
    # transformation preserves the location of the required zero moment vector.
    rotated = np.einsum("ij,kj->ik", standardized, axes) * (math.sqrt(len(gain))/singular)
    weights, _ = fw.balance_exposure(rotated, np.zeros(len(gain), dtype=int))
    if np.max(abs((weights[:, None] * constraints).mean(axis=0)/scale)) > 1.e-8:
        raise ArithmeticError("funding-period weights missed a physical moment")
    return weights


def calibrated_funding_cycles(env, channels, moves, old_spot, q2, collateral):
    """Two paid hours per independent path, including the joint path-deletion uncertainty."""
    gain = channels.sum(axis=2)
    unit = env.grid.lot * env.half_spread * math.sqrt(env.funding_period/env.decision)
    theta = np.array([-.15, -.075, .075, .15]) / unit

    def estimate(keep):
        weights = np.column_stack([
            funding_cycle_weights(env, gain[keep, hour], old_spot[keep, hour], q2[keep, hour], theta)
            for hour in (0, 1)
        ])
        labels, grid = funding_cycle_grid(env)
        for channel_pair, move_pair, mass_pair in zip(channels[keep], moves[keep], weights):
            for source, cash, move, mass in zip(labels, channel_pair, move_pair, mass_pair):
                grid.add(source, labels[1], cash, move, weight=mass)
        return grid.compile()[0]

    indices = np.arange(len(gain))
    full = estimate(indices)
    # Each deletion refits both distributions without either hour of that path.
    replicates = {1: [], 30: []}
    for omitted in indices:
        reduced = estimate(indices != omitted)
        for days, draws in replicates.items():
            cash_cumulants = fw.finite_moments(reduced, days*86400, 0)["cumulants"]
            draws.append(cash_cumulants / collateral**np.arange(1, 5))
    bounds = {}
    for days, draws in replicates.items():
        centered = np.asarray(draws) - np.mean(draws, axis=0)
        bounds[days] = 6*np.sqrt((len(gain)-1)/len(gain) * (centered**2).sum(axis=0))
    return full, bounds


def cycle_precision(env, samples, collateral):
    """Sampling resolution of the two whole-period estimates in powers of ROI."""
    def uncertainty(x):
        n=len(x)
        z=x-np.mean(x)
        v, third = np.mean(z**2), np.mean(z**3)
        influence=np.column_stack((z,z**2,z**3-3*v*z,z**4-6*v*z**2-4*third*z))
        finite_sample=np.array([0.,v,3*v**1.5,9*v*v])/math.sqrt(n)
        return (influence.std(axis=0,ddof=1)+finite_sample)/math.sqrt(n)
    first,operating=(uncertainty(x) for x in samples.T)
    return {d:6*(first+(round(d*86400/env.funding_period)-1)*operating)
            /collateral**np.arange(1,5) for d in (1,30)}


def paired_hours(env, mode, actual_policy, records, physical_batch):
    """Observe both funding periods once on dense and endpoint-only histories."""
    steps = round(env.funding_period/env.decision)
    endpoints = [row[::steps] for row in records]
    seeds = range(9200000, 9201024)
    if physical_batch is None:
        extra = (physical_trace(env, mode, actual_policy, 2*env.funding_period, seed,
                                sample_interval=env.funding_period) for seed in seeds)
    else:
        extra = physical_batch(physical_trace, env, mode, actual_policy, 2*env.funding_period,
                               seeds, sample_interval=env.funding_period)
    endpoints.extend(extra)
    if len(endpoints) != len(records) + len(seeds):
        raise ArithmeticError("missing compact funding histories")
    hours = np.asarray(endpoints)
    channels = np.diff(hours[:, :, F["spread"]:], axis=1)
    moves = np.diff(hours[:, :, F["mark"]], axis=1)
    exposure = hours[:, :, F["inventory_mark"]] - hours[:, :, F["basis_cash"]]
    old_spot = np.diff(exposure, axis=1)
    q2 = np.diff(hours[:, :, F["q2_seconds"]], axis=1)
    return channels, moves, old_spot, q2


class RoundTripProfile:
    def __init__(self,env,mode,actual_policy):
        self.env=env
        self.mode=mode
        self.policy=actual_policy
        self.collateral=capital(env)
        self.profile_options={}
        self.bounds={}
        self.model=None

    def _fit_fine(self,env,mode,actual_policy,*,physical_batch=None):
        """Estimate the policy's reported profile clock and retain its training histories."""
        jump_mixed = env.name == "Jump-prone" and mode == "mixed"
        toxic_taker = env.name == "Toxic flow" and mode == "taker"
        calibrated = jump_mixed or toxic_taker
        level = "market" if calibrated else "age"
        training = list(range(321000,321010))
        starts = list(range(324000,324512))
        if jump_mixed:
            training.extend(range(610000,610064))
            starts.extend(range(611000,612024))
        elif toxic_taker:
            training.extend(range(835000,835064))
            starts.extend(range(836000,840096))
        elif env.name == "Slow block":
            training.extend(range(825000,825256))
            # Outstanding IOCs change how soon the taker can act after a batch.
            level = "market_report" if mode == "taker" else "market"
        elif env.name == "Rebate venue" and mode == "maker":
            training.extend(range(868000,868128))
            level = "market"
        records=[physical_trace(env,mode,actual_policy,2*env.funding_period,s) for s in training]
        opening=(physical_trace(env,mode,actual_policy,12*env.decision,s)[[0,-1]] for s in starts)
        cycles = target = None
        if toxic_taker:
            cycles = paired_hours(env,mode,actual_policy,records,physical_batch)
            channels, _, old_spot, _ = cycles
            # Only prior-position spot gain is centered. Basis, fees and dated
            # funding remain in the two consecutive hours of paid wealth.
            target = float((channels.sum(axis=2)-old_spot).sum(axis=1).mean())
        fine, _, _ = periodic_fit(env,records,12,level=level,openings=opening,target=target,
                                  calibrate=calibrated,calibrate_start=toxic_taker)
        if target is not None and not math.isclose(fine.finite_mean(2*env.funding_period,0),
                                                   target,rel_tol=0.,abs_tol=1.e-12):
            raise ArithmeticError("grouped paid marks missed the two-period mean")
        stats=fine.operating_statistics(0)["cumulants"]
        radius=.55/math.sqrt(stats[1]*env.funding_period)
        fw.check_cauchy_derivatives(fine,(radius,1.4*radius),nodes=32)
        self.profile_options.update(profile_inputs(env,mode,actual_policy,records))
        return fine, records, cycles

    def fit_pair(self,env,mode,actual_policy,*,physical_batch=None):
        """Construct both clocks for the independent funding-period comparison."""
        fine, records, cycles = self._fit_fine(env,mode,actual_policy,physical_batch=physical_batch)
        if cycles is not None:
            coarse, bounds = calibrated_funding_cycles(env, *cycles, self.collateral)
        else:
            coarse, samples = whole_cycles(env, records)
            bounds = cycle_precision(env, samples, self.collateral)
        self.bounds.update(bounds)
        return coarse, fine

    def profile(self, *, catalogue_only=False, physical_batch=None):
        if self.model is None:
            self.model = self._fit_fine(self.env,self.mode,self.policy,physical_batch=physical_batch)[0]
        return fw.policy_profile(self.model,self.env.decision,self.collateral,
                                 initial=0,catalogue_only=catalogue_only,**self.profile_options)

    def experiment(self):
        env=self.env
        def fresh(view):
            book=view["books"]["P1"]
            if book["q"] or book["holds"] or view["gain"]:
                raise ValueError("only the initial flat account maps to the entry phase")
            return 0
        def trial(horizon,seed):
            if env.name == "Toxic flow" and self.mode == "taker":
                # Fresh disjoint blocks for the revised fit and any fourfold retries.
                seed = {330000:235970000,331000:235970100,332000:235970200}[seed]
            u=env.half_spread*env.grid.lot*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="fresh P1 with no delivered image and empty orders",
                        horizon_seconds=horizon,paths=16,seed=seed,tilts=tuple(x/u for x in (-.15,-.075,.075,.15)),
                        cash_unit="settlement currency",tilt_unit="1/settlement currency")
        def timed(horizon,seed):
            return dict(trial(horizon,seed),start_seconds=0.,start_step=0,phase_source="evaluator",
                        phase=fresh,initial_states=[0])
        clock=("reward_period","tier_period","funding_period") if env.name=="Common" else ("funding_period",)
        return dict(kind="projection",initial=0,capital=self.collateral,fit_pair=self.fit_pair,
                    fit=lambda e,m,p:self.fit_pair(e,m,p)[0],trial=trial(env.funding_period,332000),
                    physical=dict(engine="portfolio",product="perpetual",options=portfolio_options(env),initial_phase=fresh),
                    profile_clock="periodic",profile_options=self.profile_options,
                    periodic=dict(fit=lambda e,m,p:self._fit_fine(e,m,p)[0],initial=0,initial_phase=fresh,
                        clock_fields=clock,roi_cumulant_bounds=self.bounds,
                        relation="Whole funding intervals from entry and operation versus a chronological fit resolving the lot and its exit deadline.",
                        intracycle_evidence="Seconds held at each of three signed positions, actual opening receipt and age, and pre-settlement funding holdings.",
                        trials=[timed(12*env.decision,330000),timed(env.funding_period,331000)]))


def paid_mean_claim():
    """An eight-row algebra check with two orthogonal controls and one paid contrast."""
    def multiplier(point):
        import itertools
        env = fw.market_preset("Toxic flow")
        signs = np.array(list(itertools.product((-1.,1.),repeat=3)))
        blocks = point["blocks"]
        rows = np.zeros((10,len(FIELDS)))
        # One empty opening, then eight equally weighted operating records.
        a,b,c = signs.T
        unit = env.grid.lot*env.half_spread
        rows[2:,F["spread"]] = np.cumsum((a+2*b+3*c)*unit)
        rows[2:,F["left_q"]] = env.grid.lot
        rows[2:,F["left_basis"]] = c*env.half_spread
        source = np.array([0]+[1]*8)
        controls = np.vstack((np.zeros(2),signs[:,:2]))
        total = point["shift"]*((2*blocks-1)*3-.25)*unit
        weights = match_cycle_mean(env,[(rows,None)],source,np.ones(9,dtype=int),
                                   controls,np.ones(9),blocks,total)
        return weights[1+point["index"]]

    return {"two-cycle-payment-weights":dict(
        points=[dict(blocks=h,shift=x,index=i) for h,x in ((2,.1),(5,-.25),(600,.02))
                for i in range(8)],
        formula=lambda p:1+p["shift"]*(1 if p["index"]%2 else -1),
        reference=multiplier)}


def service_claims():
    """E02 §8 service formulas and independently executed paid FIFO reference values."""
    points = [
        dict(tick=tick, lot=lot, dt=dt, maker=maker, taker=taker, ticket=ticket,
             cheap=cheap, low=low, stress=stress, weight=weight)
        for tick, lot, dt, maker, taker, ticket, cheap, low, stress, weight in (
            (1., 1., 1., .10, .10, .010, .50, .50, .02, .63),
            (.25, 2., .5, .06, .12, .015, .40, .55, .03, .85),
            (2., .5, 2., .15, .08, .020, .60, .45, .01, .20))]

    def market(d):
        return fw.round_trip_service_preset(tick=d["tick"], lot=d["lot"], decision=d["dt"],
                                            maker_ratio=d["maker"], taker_ratio=d["taker"],
                                            message_ratio=d["ticket"])

    def deadline_cash(d):
        # Fee ratios and fixed paid tickets in units of one tick times one lot.
        reached = d["limit"] >= d["invoice"] + 5
        mark = -5 if d["adverse"] else 1.5
        gross = 5 if reached else mark - d["invoice"]
        return d["tick"]*d["lot"]*(gross-d["taker"]-reached*d["maker"]-3*d["ticket"])

    def deadline_ledger(d):
        trace = fw.round_trip_service_path(market(d), "mixed", policy, "basis", d["invoice"],
                                           d["limit"], d["adverse"], d["reflected"])
        return trace["deadline_gain"]

    def success(env, rows):
        required = 4*env.grid.tick*env.grid.lot
        return sum(row["probability"] for row in rows if row["deadline_gain"] >= required)

    def mixed_success(d):
        return 1-d["weight"]*(1-d["cheap"])*d["low"]

    def physical_success(d):
        env = market(d)
        remainder = 1-d["weight"]
        weights = dict(passive=.4*remainder, basis=d["weight"], immediate=.6*remainder)
        rows = fw.round_trip_service(env,"mixed",policy,weights,d["cheap"],d["low"],d["stress"])["rows"]
        return success(env,rows)

    def fixed_exit(distance):
        # A real competitor buys a full lot on either invoice and posts its signed
        # fixed-price sale. Its inputs are the current book, oracle, clock and holdings.
        def choose(view, env, mode):
            period = env.decision
            if view.time < period:
                side = 1 if view.image.oracle > env.capital_mark else -1
                raw = env.capital_mark + side*env.grid.tick*.4
                return (fw.QuoteIntent(side,raw,env.grid.lot),)
            if view.time < 2*period and view.inventory:
                side = -1 if view.inventory > 0 else 1
                raw = _ratio(env.capital_mark)-side*distance*_ratio(env.grid.tick)
                fee = env.trading_fee("maker").at(float(raw))
                return (fw.QuoteIntent(side,raw+side*_ratio(fee),env.grid.lot),)
            return ()
        return choose

    def physical_rival(d):
        env = market(d)
        weights = dict(passive=0.,basis=1.,immediate=0.)
        chances = []
        for distance in (3,5):
            trial = fw.round_trip_service(env, "mixed", fixed_exit(distance), weights,
                                          d["cheap"],d["low"],0.)
            chances.append(success(env,trial["rows"]))
        return max(chances)

    def sufficient_stress_crossing(d):
        # Give the rival success on every stress. This is the crossing of a bound.
        best = physical_rival(d)
        return (physical_success(dict(d,weight=1.))-best)/(1-best)

    def delayed_gross(d):
        is_passive = d["mode"] == "maker"
        if d["paid_now"]:
            ticks = -7 if is_passive else -10
        else:
            ticks = 9 if is_passive else 6
        return ticks*d["tick"]*d["lot"]

    def delayed_ledger(d):
        env = market(d)
        kind = "passive" if d["mode"] == "maker" else "basis"
        trace = fw.round_trip_service_path(env,d["mode"],policy,kind,0,2,True,d["reflected"],
                                           delayed=8,delayed_take=d["paid_now"])
        first, last = trace["fills"]
        if first[-1] == 0 or last[-1] != 0 or last[1] < first[1]+8*env.decision:
            raise ArithmeticError("late cash needs a real post-cutoff reducing fill")
        return -sum(signed*price for _,_,_,signed,price,_,_ in trace["fills"])

    def deadline_fills(d):
        def one_interval(view, env, mode):
            return age_orders(view, env, mode, ServiceTerms(service_decisions=1))
        mode = "maker" if d["kind"] == "passive" else "mixed"
        trace = fw.round_trip_service_path(market(d), mode, one_interval, d["kind"],
                                           0, 5, False, d["reflected"])
        return sum(fill[0] < 2 for fill in trace["fills"])

    return {
        "inclusive-close": dict(
            points=[dict(points[0],dt=dt,kind=kind,reflected=r)
                    for dt in (.3,.6,1.) for kind in ("passive","basis") for r in (False,True)],
            formula=lambda d: 2 if d["kind"]=="passive" else 1, reference=deadline_fills),
        "unmatched-invoice-cash": dict(
            points=[dict(d,invoice=i,limit=j,adverse=v,reflected=r) for d in points
                    for i,j in ((-2,3),(0,5),(0,3)) for v in (False,True) for r in (False,True)],
            formula=deadline_cash, reference=deadline_ledger),
        "marked-hurdle-frequency": dict(points=points, formula=mixed_success, reference=physical_success),
        "fixed-price-hurdle": dict(points=points, formula=lambda d:max(d["cheap"],1-d["low"]),
                                   reference=physical_rival),
        "hurdle-stress-boundary": dict(points=points, formula=lambda d:min(d["cheap"],1-d["low"]),
                                       reference=sufficient_stress_crossing),
        "overdue-execution-gross": dict(
            points=[dict(d,mode=m,reflected=r,paid_now=a) for d in points for m in fw.MODE_NAMES
                    for r in (False,True) for a in (False,True)],
            formula=delayed_gross, reference=delayed_ledger),
    }


def profile_claims():
    """Check the analytical service profile against dated orders, prices and charges."""
    import math

    priors = dict(passive=.36, basis=.63, immediate=.01)
    points = []
    for tick, lot, dt, maker, taker, ticket, cheap, low, stress, late in (
            (1., 1., 1., .1, .1, .01, .5, .5, .02, .1),
            (.25, 2., .5, .06, .12, .015, .4, .55, .03, .2),
            (2., .5, 2., .15, .08, .02, .6, .45, .01, .05)):
        for mode in fw.MODE_NAMES:
            points.append(dict(tick=tick, lot=lot, dt=dt, maker=maker, taker=taker,
                               ticket=ticket, cheap=cheap, low=low, stress=stress,
                               late=late, mode=mode))

    def env(d):
        return fw.round_trip_service_preset(tick=d['tick'], lot=d['lot'], decision=d['dt'],
                        maker_ratio=d['maker'], taker_ratio=d['taker'], message_ratio=d['ticket'])

    def paths(d):
        return fw.round_trip_service(env(d), d['mode'], policy, priors, d['cheap'],
                                     d['low'], d['stress'])['rows']

    def timed_fills(d):
        # Every filled regular schedule contains a single opening and its actual closing.
        seconds = 0.
        for row in paths(d):
            if row['fills']:
                first, last = row['fills']
                seconds += row['probability'] * (last[1]-first[1])
        return seconds / (4*d['dt'])

    def held_fraction(d):
        P, B, T = priors.values()
        u = (1-d['cheap'])*d['low']
        return {'maker':P+2*B*(1-d['low']), 'taker':2*B+T,
                'mixed':P+B*(2*u+(1-u)*17/16)+T}[d['mode']]/4

    def mark_sensitivity(d):
        u = (1-d['cheap'])*d['low']
        exposure = {'maker':1-d['low'], 'taker':-1., 'mixed':-u}[d['mode']]
        return 6.5*d['tick']*d['lot']*priors['basis']*exposure

    def price_stress(d):
        eps=d['stress']
        return math.fsum(r['deadline_gain']*r['probability'] *
                         (1/eps if r['adverse'] else -1/(1-eps)) for r in paths(d))

    def late_payoffs(d):
        f, t, a = (_ratio(d[k]) for k in ('maker','taker','ticket'))
        ticks={'maker':(9-2*f-14*a,7+2*f+15*a), 'taker':(6-2*t-3*a,10+2*t+2*a),
               'mixed':(6-2*t-13*a,10+2*t+14*a)}[d['mode']]
        return [_ratio(d['tick'])*_ratio(d['lot'])*n for n in ticks]

    def late_outcomes(d):
        market = env(d)
        service = 'passive' if d['mode']=='maker' else 'basis'
        gains, weights = [], []
        for bad in (False, True):
            for reflected in (False, True):
                row=fw.round_trip_service_path(market,d['mode'],policy,service,0,2,True,reflected,
                                               operating_credit=True,delayed=8,delayed_take=bad)
                if row['end_inventory'] or len(row['fills'])!=2:
                    raise ArithmeticError('recurring service requires actual opening and closing')
                # Price the actual fills in the quoted tariff units. Scaling a fee
                # into a float price can erase a one-ulp change in its input ratio.
                cash = -len(row['tickets'])*_ratio(d['ticket'])
                for _,_,role,qty,price,_,_ in row['fills']:
                    lots = _ratio(qty)/_ratio(d['lot'])
                    cash -= lots*_ratio(price)/_ratio(d['tick']) + abs(lots)*_ratio(d[role])
                cash *= _ratio(d['tick'])*_ratio(d['lot'])
                if not math.isclose(cash, row['end_gain'], rel_tol=1.e-12, abs_tol=1.e-12):
                    raise ArithmeticError("repriced orders disagree with paid service cash")
                gains.append(cash)
                weights.append((d['late'] if bad else 1-d['late'])/2)
        kernel = fw.AdditiveKernel(1,[0]*4,[0]*4,weights,gains,block_seconds=12*d['dt'],inventory=[0.])
        return kernel, [cash for cash, w in zip(gains,weights) if w]

    def late_kernel(d):
        return late_outcomes(d)[0]

    def paid_loss(d):
        kernel, gains = late_outcomes(d)
        law = fw._enumerate_block_cash(kernel, d['sessions'], [1.], gains, [Fraction(0)], 150000)
        if law is None:
            raise ArithmeticError("service check exceeded the finite enumeration limit")
        return law.outputs(1.)['loss_probability']

    def loss_exponent(d):
        gain, loss=late_payoffs(d)
        q=gain/(gain+loss)
        p=d['late']
        return (q*math.log(q/p)+(1-q)*math.log((1-q)/(1-p)))/(12*d['dt'])

    def late_moment(d):
        gain,loss=late_payoffs(d)
        distance=gain+loss
        p=d['late']
        variance=p*(1-p)
        cumulants=(gain-p*distance,distance**2*variance,-distance**3*variance*(1-2*p),
                   distance**4*variance*(1-6*variance))
        return cumulants[d['order']-1]/(12*d['dt'])

    def root_check(d):
        R=late_kernel(d).exponents()['drawdown_rate']
        gain,loss=late_payoffs(d)
        p=d['late']
        return (1-p)*math.exp(-R*gain)+p*math.exp(R*loss)

    def losing_sessions(d):
        gain,loss=late_payoffs(d)
        n=d['sessions']
        p=d['late']
        return math.fsum(math.comb(n,j)*p**j*(1-p)**(n-j)
                         for j in range(n+1) if j*(gain+loss)>n*gain)

    # Include exact break-even mass and either side of the ticket cutoff.
    horizon_points = [dict(d,sessions=n) for d in points for n in (4,11)]
    for mode, fm, ft, cost, n in (('maker',.268,.1,.032,4), ('maker',.152,.1,.048,4),
                                  ('taker',.1,.2,.1,3), ('mixed',.1,.2,.02,3)):
        for delta in (-1,0,1):
            charge = _ratio(cost) + Fraction(delta,10**9)
            horizon_points.append(dict(points[0], mode=mode, maker=fm, taker=ft,
                                       ticket=float(charge), sessions=n))
        side = 'maker' if mode=='maker' else 'taker'
        for limit in (-math.inf, math.inf):
            point = dict(points[0], mode=mode, maker=fm, taker=ft, ticket=cost, sessions=n)
            point[side] = nextafter(point[side],limit)
            horizon_points.append(point)
    return {
        'service-held-exposure':dict(points=points, formula=held_fraction, reference=timed_fills),
        'service-deadline-mark':dict(points=points, formula=mark_sensitivity, reference=price_stress),
        'overdue-cumulants':dict(points=[dict(d,order=n) for d in points for n in range(1,5)],
                                formula=late_moment,reference=lambda d:late_kernel(d).cumulants()[d['order']-1]),
        'overdue-loss-rate':dict(points=points,formula=loss_exponent,
                                 reference=lambda d:late_kernel(d).exponents()['loss_rate']),
        'overdue-adjustment-root':dict(points=points,formula=lambda d:1.,reference=root_check),
        'overdue-horizon-loss':dict(points=horizon_points, formula=losing_sessions, reference=paid_loss)}


def service_fee_claims():
    points = []
    for mode in fw.MODE_NAMES:
        for tick, lot, dt, fm, ft, a, vP, vB, alpha, beta in (
                (.25, 2., 2., .08, .18, .015, .36, .63, .30, .55),
                (2., .5, .5, .10, .125, .03, .45, .10, .85, .20),
                (1., 1., 1., .18, .22, .02, .10, .70, .55, .70)):
            points.append(dict(mode=mode,tick=tick,lot=lot,decision=dt,maker=fm,taker=ft,
                               charge=a,vP=vP,vB=vB,alpha=alpha,beta=beta))

    def partials(d):
        vP,vB = d["vP"],d["vB"]
        vT=1.-vP-vB
        miss=(1.-d["alpha"])*d["beta"]
        maker={"maker":2.*(vP+vB*(1.-d["beta"])),"taker":0.,"mixed":2.*vP+vB*(1.-miss)}
        taker={"maker":0.,"taker":2.*(vB+vT),"mixed":vB*(1.+miss)+2.*vT}
        return maker[d["mode"]],taker[d["mode"]]

    def formula(d):
        n_m,n_t=partials(d)
        return -d["taker"]*d["tick"]*d["lot"]*(n_m+n_t)/(4.*d["decision"])

    def reference(d):
        env=fw.round_trip_service_preset(
            tick=d["tick"],lot=d["lot"],price=100*d["tick"],decision=d["decision"],
            maker_ratio=d["maker"],taker_ratio=d["taker"],message_ratio=d["charge"])
        prob={"passive":d["vP"],"basis":d["vB"],"immediate":1.-d["vP"]-d["vB"]}
        def rate(s):
            shift=(s-1.)*env.taker_fee
            altered=replace(env,maker_fee=env.maker_fee+shift,taker_fee=s*env.taker_fee)
            contract=fw.round_trip_service(altered,d["mode"],policy,prob,d["alpha"],d["beta"],.05,
                                           operating_credit=True,regenerate=True)
            return contract["kernel"].cumulants()[0]

        widths=fw.local_sensitivity(rate,1.,.25)["estimates"]
        fine=widths[1]["slope"]
        if abs(widths[0]["slope"]-fine)>1.e-9*abs(fine):
            raise ArithmeticError("fee shift changed the priced execution cell")
        return fine

    return {"service-fee-slope":dict(points=points,formula=formula,reference=reference)}


def first_taker_claim():
    """Enumerate first-decision signs and check one favourable effect with the matcher."""
    presets = ("Calm small-tick", "Toxic flow", "Jump-prone", "Rebate venue", "Funding carry")
    points = [dict(preset=name, phase=phase, event=event) for name in presets
              for phase in (.01, .49, .51, .99) for event in ("order", "sufficient_fill")]

    def formula(d):
        return .5 if d["event"] == "order" else .25*math.exp(-.25)

    def reference(d):
        env = fw.market_preset(d["preset"])
        decision = env.decision
        source, effect = decision-env.observation_delay, env.effect_at(decision)
        spot = env.capital_mark + d["phase"]*env.grid.tick
        count = 0
        for basis in (-1, 1):
            for dislocation in (-1, 1):
                book = fw._ReducedMarketDriver(env, "perpetual", 0, False, 10000, 4096, False)
                book.sign.update(basis=basis, dislocation=dislocation)
                book.spot = spot
                book.now = source
                book.process(["mesh"], "taker", None, effect)
                book.now = decision
                book.process(["mesh", "decision"], "taker", policy, effect)
                orders = tuple(item.order for item in book.known.values())
                if tuple(o.side for o in orders) != ((-basis,) if basis == dislocation else ()):
                    raise ArithmeticError("the first taker order disagrees with the delivered signs")
                if d["event"] == "order":
                    count += len(orders)
                elif orders:
                    # Hold the source signs fixed and move spot in the submitted side's favour.
                    book.spot = spot - orders[0].side*env.grid.tick
                    book.now = effect
                    book.process(["mesh", "effect"], "taker", None, effect)
                    count += book.taker_lots
        probability = count/4
        if d["event"] == "sufficient_fill":
            rates = env.reference_laws()
            for key in ("basis_flip", "dislocation_flip"):
                probability *= math.exp(-rates[key]*(effect-source))
            probability *= .5  # Favourable sign of the continuous symmetric spot increment.
        return probability

    return {"first-taker-activation": dict(points=points, formula=formula, reference=reference)}


def overdue_wait_claim():
    """Check the mean-wait bounds on the six isolated continuous books."""
    points = []
    for name, env in fw.profile_markets().items():
        if name == "Common" or env.batch_interval:
            continue
        law = env.reference_laws()
        for order in ("ioc", "post_only"):
            points.append(dict(
                preset=name, order=order, decision=env.decision, tick=env.grid.tick,
                sigma=env.sigma, kappa=env.kappa, basis=law["basis_flip"],
                dislocation=law["dislocation_flip"], depth=law["depth_flip"], news=env.news_rate,
                visits=env.hit_intercept*math.exp(env.kappa*env.half_spread),
                informed=sum(mass*env.informed_chance(size) for size, mass in env.size_law)))

    def formula(d):
        dt = d["decision"]
        signs = d["basis"] + d["dislocation"]
        if d["order"] == "ioc":
            success = .5*math.exp(-signs*dt/2)
            return (.5 + 1/success)*dt
        visits = d["visits"]
        total = signs + d["depth"] + d["news"] + 2*visits
        quiet = math.exp(-(signs + d["news"] + 2*visits*d["informed"])*dt/2)
        cell = .5*math.erf(d["tick"]/(d["sigma"]*sqrt(dt)))
        first = visits/total * -math.expm1(-total*dt/4)
        reach = math.exp(-d["kappa"]*d["tick"])
        return (.75 + 2/(quiet*cell*first*reach))*dt

    nodes, weights = np.polynomial.legendre.leggauss(64)

    def integrate(function, upper):
        return upper/2 * math.fsum(w*function((x+1)*upper/2) for x, w in zip(nodes, weights))

    def reference(d):
        dt = d["decision"]
        # The sign clocks are independent. For an IOC, symmetry of the
        # conditional spot move supplies a favourable half of its distribution.
        quiet = math.prod(math.exp(-d[key]*dt/2) for key in ("basis", "dislocation"))
        if d["order"] == "ioc":
            success, first_fill, spacing = quiet/2, 1.5*dt, dt
        else:
            # Sum over unmarked visit counts before admission. With n
            # visits, the probability all are uninformed is (1-p)^n.
            mean_visits = 2*d["visits"]*dt/2
            quiet *= math.exp(-d["news"]*dt/2)
            quiet *= math.exp(-mean_visits)*math.fsum(
                (mean_visits*(1-d["informed"]))**n / math.factorial(n) for n in range(80))
            cell = integrate(lambda x: math.exp(-x*x/2)/sqrt(2*math.pi),
                             d["tick"]/(d["sigma"]*sqrt(dt/2)))
            rates = (d["basis"], d["dislocation"], d["depth"], d["news"], d["visits"], d["visits"])
            first = integrate(lambda t: d["visits"]*math.prod(math.exp(-r*t) for r in rates), dt/4)
            reach = 1 - integrate(lambda x: d["kappa"]*math.exp(-d["kappa"]*x), d["tick"])
            success, first_fill, spacing = quiet*cell*first*reach, 2.75*dt, 2*dt
        # Add each subsequent waiting interval weighted by survival to its start.
        misses = math.ceil(math.log(1.e-16)/math.log1p(-success))
        return first_fill + spacing*math.fsum((1-success)**j for j in range(1, misses+1))

    return {"overdue-mean-wait": dict(points=points, formula=formula, reference=reference)}


INTERVENTION_AXES = ("volatility","toxicity","flow","fee","interval")
INTERVENTION_PATHS = 8
INTERVENTION_WINDOW = 48
INTERVENTION_SEED = 17081000


def perturb(base, axis, scale):
    return fw.perturb_perpetual_market(base,axis,scale)


def intervention_scales(env, axis):
    local=(.75,.875,1.,1.125,1.25)
    if axis=="interval":
        return tuple(sorted(set((.5,*local,2.,4.,16./env.decision))))
    if axis=="fee":
        return (0.,*local,2.,4.,8.)
    return (0.,*local,2.,4.)


def scenario_key(axis,scale):
    return "base=1" if scale==1 else f"{axis}={scale:g}"


def intervention_points(env):
    return [("base",1.)]+[(a,s) for a in INTERVENTION_AXES for s in intervention_scales(env,a) if s!=1.]


def collect_edge_windows(fw,env,mode,policy,axis,scale,*,paths=INTERVENTION_PATHS,offset=0,window=INTERVENTION_WINDOW):
    m = perturb(env,axis,scale)
    options=portfolio_options(env)
    start=INTERVENTION_SEED+10000*list(fw.PRESET_ROWS).index(env.name)+offset
    duration = max(m.decision,env.decision)*window
    return [fw.perpetual_edge_windows(m,mode,policy,start+j,duration,options) for j in range(paths)]


LONG_EDGE_PATHS = 24
LONG_EDGE_WINDOW = 96
LONG_EDGE_SEED_OFFSET = 1000
INTERVENTION_METRICS = dict(volatility="Volatility sensitivity", toxicity="Toxicity sensitivity",
               flow="Flow sensitivity", fee="Fee sensitivity", interval="Interval sensitivity")


def later_rates(windows):
    a = np.asarray(windows, dtype=float)
    if a.ndim != 2 or a.shape[0] < 2 or a.shape[1] != 3 or not np.isfinite(a).all():
        raise ValueError("three complete physical clock windows per independent path required")
    return .5*(a[:,1] + a[:,2])


def mean_se(series):
    x = np.asarray(series, dtype=float)
    return float(x.mean()), float(x.std(ddof=1) / sqrt(len(x)))


def three_se_sign(series):
    m,se=mean_se(series)
    return 1 if m>3*se else -1 if m< -3*se else 0


def clock_change(windows):
    a=np.asarray(windows)
    return three_se_sign(a[:,2]-a[:,1])


def supported(windows):
    return 0 if clock_change(windows) else three_se_sign(later_rates(windows))


def opposite(points, values):
    certain=[(s,supported(v)) for s,v in zip(points,values) if supported(v)]
    return [(a,b) for (a,u),(b,v) in zip(certain,certain[1:]) if u != v]


def fee_ceiling(env,mode):
    if mode!="taker" or env.name=="Common" or env.batch_interval or env.taker_fee<=0:
        return None
    opening_half_band=.5*env.half_spread
    return (abs(env.dislocation)+env.grid.tick/2-opening_half_band)/env.taker_fee


def repeat_interventions(env,mode,initial):
    # The local widths for every axis always get a fresh, longer comparison if
    # its shared baseline is uncertain or the two later baseline windows differ.
    baseline=initial["base=1"]
    local=(.75,.875,1.,1.125,1.25)
    selected=set()
    for axis in INTERVENTION_AXES:
        grid=intervention_scales(env,axis)
        evidence=[initial[scenario_key(axis,s)] for s in grid]
        for lo,hi in opposite(grid,evidence):
            selected.update((axis,s) for s in grid if lo<=s<=hi)
            # A general interval midpoint can have a long calendar period.
            # Real powers of two give manageable duration at critical long latencies.
            mid=(lo+hi)/2
            selected.add((axis,mid))
        for s,e in zip(grid,evidence):
            if clock_change(e):
                selected.add((axis,s))
        fine=(later_rates(initial[scenario_key(axis,1.125)])-
              later_rates(initial[scenario_key(axis,.875)]))/.25
        wide=(later_rates(initial[scenario_key(axis,1.25)])-
              later_rates(initial[scenario_key(axis,.75)]))/.5
        if (not supported(baseline) or three_se_sign(fine-wide) or any((axis,s) in selected for s in local)
                or env.name=="Common"):
            selected.update((axis,s) for s in local)
    bound=fee_ceiling(env,mode)
    if bound is not None:
        selected.add(("fee",float(np.ceil(bound))+1.))
    # A fresh check of the baseline also allows the two horizon-specific estimates
    # of the level (independent samples) to be compared on every book.
    return sorted({("base",1.) if s==1 else (a,s) for a,s in selected}|{("base",1.)})


def format_edge_estimate(x):
    return f"{float(x):.3g}"


def grid_value(x):
    """Show the actual tested setting, including an exact dyadic midpoint."""
    return str(float(x)).removesuffix(".0")


def three_se_estimate(series):
    m,s=mean_se(series)
    return f"{format_edge_estimate(m)}±{format_edge_estimate(3*s)}"


def ratio_of_means(a,b):
    return fw.paired_edge_ratio(a,b)


def cohorts_differ(original, longer):
    x,y=later_rates(original),later_rates(longer)
    mx,sex=mean_se(x)
    my,sey=mean_se(y)
    return abs(mx-my)>3*sqrt(sex*sex+sey*sey)


def physical_intervention_cells(fw,env,mode,initial,longer):
    required={scenario_key(a,s) for a,s in intervention_points(env)}
    if set(initial)!=required:
        raise ValueError("incomplete physical panel")
    reviewed={scenario_key(a,s) for a,s in repeat_interventions(env,mode,initial)}
    if set(longer)!=reviewed:
        raise ValueError("incomplete longer-window evidence")
    unit=env.grid.lot*env.half_spread/env.decision
    def evidence(axis,s):
        k=scenario_key(axis,s)
        return longer.get(k,initial.get(k))
    def stable(axis,s,rows):
        k=scenario_key(axis,s)
        return (not clock_change(rows)
                and not(k in longer and k in initial and cohorts_differ(initial[k],longer[k])))
    def rate_sign(axis,s,rows):
        return three_se_sign(later_rates(rows)) if stable(axis,s,rows) else 0

    baseline=longer["base=1"]
    baseline_sign=rate_sign("base",1.,baseline)
    base=later_rates(baseline)
    cap=fw.lot_capacity(lambda n:0. if n==0 else float(base.mean()),(0,1),env.grid.lot)
    if abs(cap["marginal"][0]-base.mean()/env.grid.lot)>1.e-14:
        raise ArithmeticError("one-lot capacity secant mismatch")
    opt="1" if baseline_sign>0 else "0" if baseline_sign<0 else "{0,1} unresolved"
    output={"Capacity":(f"Left marginal {three_se_estimate(base/env.grid.lot)} currency/(s·share), "
                        f"feasible maximizing lots {opt} · left E=1 for nonzero edge, undefined at zero")}
    for axis in INTERVENTION_AXES:
        widths=(.75,.875,1.,1.125,1.25)
        keys=[scenario_key(axis,s) for s in widths]
        # Do not use one seed cohort's baseline with the other cohort's slopes.
        sample=longer if all(k in longer for k in keys) else initial
        A,B,C,D,E=(later_rates(sample[k]) for k in keys)
        wide=(E-A)/.5
        fine=(D-B)/.25
        left=(C-B)/.125
        right=(D-C)/.125
        joined=ratio_of_means(fine,C)
        if joined is None:
            val="E unresolved"
        else:
            r,lo,hi=joined
            val=f"E {format_edge_estimate(r)} [{format_edge_estimate(lo)},{format_edge_estimate(hi)}]"
        val+=f" · narrow/wide slopes per g₀ {three_se_estimate(fine/unit)}/{three_se_estimate(wide/unit)}"
        if three_se_sign(fine-wide) or three_se_sign(right-left):
            val+=f" · step/side change, L/R {three_se_estimate(left/unit)}/{three_se_estimate(right/unit)}"
        if any(not stable(axis,s,sample[k]) or (k in longer and clock_change(longer[k]))
               for s,k in zip(widths,keys)):
            val+=" · rate varies across checked windows/cohorts"
        points=sorted(set(intervention_scales(env,axis))|{s for a,s in repeat_interventions(env,mode,initial) if a==axis})
        groups=[evidence(axis,s) for s in points]
        observed=[(s,rate_sign(axis,s,v)) for s,v in zip(points,groups)]
        certain=[(s,u) for s,u in observed if u]
        changes=[(a,b) for (a,u),(b,v) in zip(certain,certain[1:]) if u!=v]
        dimension=env.decision if axis=="interval" else 1.
        limits=lambda a,b:f"[{grid_value(a*dimension)},{grid_value(b*dimension)}]"
        if changes:
            pairs=[]
            for a,b in changes:
                edges=[three_se_estimate(later_rates(evidence(axis,x))/unit) for x in (a,b)]
                pairs.append(f"{limits(a,b)} (edge/g₀ {edges[0]}/{edges[1]})")
            val+=" · opposite signs "+", ".join(pairs)
        else:
            val+=" · crossing unresolved over tested "+limits(points[0],points[-1])
        val+=" s" if axis=="interval" else " ×"
        if axis=="fee":
            ceiling=fee_ceiling(env,mode)
            if ceiling is not None:
                for s,draws in zip(points,groups):
                    if s>ceiling+1.e-10 and np.any(np.asarray(draws)!=0.):
                        raise ArithmeticError("first-order support proof contradicts actual physical cash")
                val+=f" · edge = 0 for s>sᵢ, sᵢ≈{ceiling:.8g} (§8)"
        if axis=="interval":
            positive=[s*dimension for s,u in observed if u>0]
            if positive:
                last=max(positive)
                bucket="ms" if last<.1 else "s" if last<=10 else "min"
                output["Latency class"]=f"at least {grid_value(last)} s ({bucket}) · upper bound unresolved"
            else:
                output["Latency class"]="positive edge unresolved on tested "+limits(points[0],points[-1])+" s"
        output[INTERVENTION_METRICS[axis]]=val
    return output


def timing_cases():
    cases = {mode: [] for mode in fw.MODE_NAMES}
    for name in ("Common", "Slow block", "Rebate venue"):
        env = fw.market_preset(name)
        center = env.grid.price_index(env.capital_mark, "nearest")
        t = 25. * env.decision
        lot = env.grid.lot
        account = fw.PrivateAccountImage(t-env.observation_delay, 1., False, True, 0, 0., 0.,
                                         fw.Fee(env.maker_fee-env.half_spread/8),
                                         env.trading_fee("taker"), t+4*env.decision, 8, t+100)
        for depth_shift in (-4, 4):
            b = center + depth_shift
            a = b + round(2*env.half_spread/env.grid.tick)
            touch = fw.Touch(b,a,2,2)
            image = fw.MarketImage(t-env.observation_delay,touch,None,None,env.capital_mark,env.capital_mark,
                                   ((b,2),),((a,2),),(),account=account)
            flat = fw.PathObservation(t,image,0.,(),(),(),())
            states = [flat, flat._replace(image=image._replace(account=account._replace(stopped=True)))]
            for side in (-1,1):
                stale = fw.OrderNotice(t-2*env.decision,21,"maker_fill",side,center,1,0,lot*env.maker_fee)
                held = flat._replace(inventory=side*lot, last_fill=stale)
                states.extend((
                    held,
                    held._replace(last_fill=stale._replace(source=t-8*env.decision)),
                    held._replace(last_fill=stale._replace(source=t-8*env.decision+env.effect_delay/2)),
                    held._replace(orders=(fw.KnownOrder(22,t-env.decision,None,1,"pending"),)),
                    held._replace(image=image._replace(own_displayed=((22,-side,b,1),))),
                ))
            for mode in fw.MODE_NAMES:
                for state in states:
                    cases[mode].append((fw.PortfolioObservation(t,{"P1":state},(),(),None),env))
    return cases


def resource_cells():
    return {"Time per event": "≤2 one-lot mode-order evaluations, ≤2 submitted intents per decision",
            "Memory": "1 order-status and position category, 1 opening price, 1 receipt date, ≤2 live tickets",
            "Offline cost": "0 optimization steps, 0 fitted coefficients, 3 fixed parameters"}



@lru_cache(maxsize=24)
def intervention_cells(env, mode, policy):
    def samples(a, s, n, offset, window):
        return collect_edge_windows(fw, env, mode, policy, a, s, paths=n, offset=offset, window=window)
    initial = {scenario_key(a,s):samples(a,s,INTERVENTION_PATHS,0,INTERVENTION_WINDOW) for a,s in intervention_points(env)}
    longer = {scenario_key(a,s):samples(a,s,LONG_EDGE_PATHS,LONG_EDGE_SEED_OFFSET,LONG_EDGE_WINDOW) for a,s in repeat_interventions(env,mode,initial)}
    return physical_intervention_cells(fw, env, mode, initial, longer)


def supplemental_cells(env, mode, actual_policy, profile):
    if not np.isfinite(profile["capital"]) or profile["capital"] <= 0:
        raise ValueError("E02 requires a funded perpetual account")
    return {**intervention_cells(env,mode,actual_policy), **resource_cells()}


def profile_definitions():
    """Signed scaling in the paid 12-window service of §8, with physical preset evaluations."""
    result={}
    for mode in fw.MODE_NAMES:
        convex_sign={"maker":"+","taker":"−","mixed":"−"}[mode]
        # L is one complete delayed service, not one quote's signed lifetime.
        roi_scaling=("For n=T/L fixed and loss-branch probability p↓0, mean +Θ(nUg/C), "
                     "SD +Θ(Ub√(np)/C), skew −Θ((np)⁻¹ᐟ²), excess +Θ((np)⁻¹). "
                     "P(loss)=Θ(p^(⌊ng/b⌋+1)). All five quantiles equal nUg/C once "
                     "P(K≥1)<.01. ES₀.₀₅=nUg/C−Θ(nUbp/C).")
        local_slope=("At a smooth simple break x*, Eₓ~x/(x−x*) for x near x*, so its sign reverses. "
                     "Inside a fixed state/limit cell a locally constant positive edge has zero elasticity. "
                     "At an actual grid jump use the one-sided cash difference.")
        defs={
            "Edge rate":("μ=c₁. In the overdue service μ=U(g−pb)/L, b=g+ℓ. "
                         "Physical calendar μ is the sum of its stationary conditional cash rates.",
                         "+Θ(Ug/L) as p↓0, −Θ(U(b p−g)/L) on the loss side of p=g/b.","numeric"),
            "Sources of edge":("For signed fill v at P, spread v(m−P), fill basis v(S−m), fee −|v|f, "
                               "new-share mark vΔS, old-share revaluation q₋ΔS. Add dated funding, reward and ticket cash.",
                               "In the service, receipts per time are +Θ(U/L) and fee/ticket burdens are −Θ((f+t+c)U/L) "
                               "for positive fixed active tariffs. Risk-exit shortfall costs Θ(pUb/L). "
                               "Carry and rewards are zero there. Physical channel signs are measured separately.","numeric"),
            "Variance rate":("c₂=Λ″(0). Delayed service U²b²p(1−p)/L.","+Θ(U²b²p/L) as p↓0.","numeric"),
            "Sharpe rate":("c₁/√c₂=(g−pb)/(b√(Lp(1−p))) in the delayed service.",
                           "+Θ(g/(b√(Lp))) as p↓0, with sign(g−pb) across the break.","numeric"),
            "Signed skew time":("sgn(c₃)c₃²/c₂³=−sign(1−2p)L(1−2p)²/[p(1−p)] for the delayed service.",
                                "−Θ(L/p) for a rare paid loss. The sign reverses at one half.","numeric"),
            "Kurtosis time":("c₄/c₂²=L[1−6p(1−p)]/[p(1−p)] in that service.",
                             "+Θ(L/p) as p↓0. Excess is negative when p(1−p)>1/6.","numeric"),
            "Terminal loss exponent":("−min_{θ≤0}Λ(θ). For 0<p<g/b, the delayed service gives "
                                      "L⁻¹[q* log(q*/p)+(1−q*) log((1−q*)/(1−p))], q*=g/b.",
                                      "+Θ(q* log(1/p)/L) as p↓0 at fixed g,ℓ>0. "
                                      "Nonpositive mean with attainable typical losses gives zero.","numeric"),
            "Drawdown exponent":("R>0 solves Λ(−R)=0. In the service (1−p)e^(−RUg)+p e^(RUℓ)=1. "
                                 "Physical fits monitor step endpoints.",
                                 "+Θ(log(1/p)/(Uℓ)) as p↓0. A bounded intracycle fall changes the finite-service "
                                 "buffer by a bounded amount. The physical path can move outside its fitted endpoint range.","numeric"),
            "Tail class":("Fixed T: bounded lots and tickets, a bounded-rate count of finite shocks, "
                          "and bounded Brownian variance over T give E exp(t|Y|)<∞ at finite t. "
                          "A held lot can still take an unbounded mark move.",
                          "Physical exponential class on both sides. In a rare-loss service Pr(Y=−Uℓ)=Θ(p) per cycle "
                          "and the finite schedule has bounded support.","exact"),
            "Decision-horizon convexity":("At h=Δ, regress Y on (1,x,x²), x=ΔS. β is the linear coefficient "
                                          "and Γ twice the quadratic coefficient.",
                                          "In the reflected four-window service β=0. From the first to the second "
                                          "checkpoint Γ="+convex_sign+"Θ(z₀/τ) near the illustrative point, from "
                                          "2 Cov(x²,Y)/Var(x²). Signs can differ at the ordinary preset clocks.","numeric"),
            "Relaxation-horizon convexity":("Evaluate the same joint mark/wealth fit at h=−H_F/log|r₂|, where H_F is the funding period in seconds. "
                                            "A singleton independent endpoint has no decaying mode.",
                                            "On separated symmetric |x| bands with squared difference Θ(σ²h), a "
                                            "signed Θ(U) difference in mean gain gives that sign and Θ(U/(σ²h)) "
                                            "curvature. A held q with no fill on a linear mark has β=q and Γ=0.","numeric"),
            "Inventory":("Pr(q=qᵢ) from actual holding seconds, RMS=√Σqᵢ²Pr(qᵢ), reachable bound z₀. "
                         "Relaxation −H_F/log|r₂| for the fitted funding cycle.",
                         "In the four-window service RMS=z₀√(E[occupied seconds]/(4Δ)), "
                         "positive and of this order when the policy trades. As |r₂| tends to one, "
                         "τ_rel=+Θ(H_F/(1−|r₂|)).","numeric"),
            "Capital":("C=m_init P₀ z₀ at the reachable signed one-lot cap on P1. With operating credit, "
                       "removing unused benchmark collateral translates the whole wealth path by a constant.",
                       "+Θ(m_init P₀ z₀). The finite service comparison also funds its declared working reserve.","exact"),
            "Capacity":("Reachable clips on the venue are zero and one lot. The edge difference per share is "
                        "(μ(z₀)−μ(0))/z₀=μ(z₀)/z₀, and the one-sided normalized elasticity is 1 for nonzero μ.",
                        "Marginal cash rate per share has sign(μ) and order Θ(|μ|/z₀). "
                        "The one-lot bound maximizes positive edge. Zero lots maximize negative edge.","numeric"),
            "Volatility sensitivity":("Vary Brownian σ. Compute Eσ=(σ/μ)∂σμ on the same held-and-executed "
                                     "policy and locate zeros of μ. A fixed held lot contributes q²σ² to instantaneous variance.",
                                     local_slope,"numeric"),
            "Toxicity sensitivity":("Vary the signed informed-move amplitude with arrival and size probabilities "
                                    "fixed. A hit changes both the new fill and the old position's value.",
                                    local_slope+" At fixed paid outcomes g,ℓ and a higher bad-exit probability, "
                                    "the contribution to ∂μ is −(Ub/L)∂p.","numeric"),
            "Flow sensitivity":("Vary ordinary opportunity intensity A at fixed size and informed laws. "
                                "Reprice all reservations, missed offsets and the waiting position.",
                                local_slope+" With a fixed profitable paid pair arising with small probability "
                                "v and everything else idle, that pair contributes +Θ(vU/L).","numeric"),
            "Fee sensitivity":("Vary the common per-share tariff shift through f_T(s)=s f_T and f_M(s)=f_M+(s−1)f_T. "
                               "Re-evaluate crossing and the fee-inclusive target.",
                               "Within a regular four-window tick cell ∂sμ=−f_T z₀ E[N]/(4Δ), negative of that "
                               "order at positive f_T and turnover N. Price/participation boundaries can jump.","numeric"),
            "Interval sensitivity":("Vary Δ with feed, effect and venue clocks fixed. The eight-decision deadline HΔ=8Δ moves with Δ. "
                                    "Elasticity Δ∂Δμ/μ and profitable intervals come from physical re-execution.",
                                    local_slope+" A simultaneous dilation of all independent service clocks instead "
                                    "gives μ=Θ(1/Δ) and elasticity −1 at fixed paid branch probabilities.","numeric"),
            "Latency class":("Classify sup{Δ≥1 ms: μ(Δ)>0} using the declared clock perturbation. "
                             "A finite tested positive interval gives a lower bound on that supremum.",
                             "A finite isolated break Δ* sets a latency scale +Θ(Δ*); disjoint positive "
                             "intervals require their largest upper endpoint.","numeric"),
            "Time per event":("Inspect the account gate, one stored execution and at most two fee-inclusive orders.",
                              "+Θ(1) at fixed tick/quantity precision and bounded notice count.","exact"),
            "Memory":("One control category, the opening cash price and date, and capacity for one pending order per side.",
                      "+Θ(1) extra space on one book with one-lot cap.","exact"),
            "Offline cost":("Fix the two concession ratios and service age. Executing the policy requires no numerical fit.",
                            "Θ(1) initialization and zero solver steps; the retrospective profile is a separate computation.","exact"),
        }
        for metric in ("One-day ROI","Thirty-day ROI"):
            defs[metric]=("Use the fixed-start finite gain distribution divided by C. In n independent overdue "
                          "sessions K~Binomial(n,p), ROI=U(ng−bK)/C. Quantiles use the lower inverse and "
                          "signed ES averages the worst exact mass including cutoff atoms.",roi_scaling,"numeric")
        result[mode]=defs
    return result


def verification_cases():
    evaluations={m:{} for m in fw.MODE_NAMES}
    for m in evaluations:
        for name, env in fw.profile_markets().items():
            experiment=RoundTripProfile(env,m,policy).experiment()
            evaluations[m][name]={**experiment,"supplement":supplemental_cells}
    return dict(definitions=profile_definitions(),evaluations=evaluations,unavailable={},
                claims={**paid_mean_claim(),**service_claims(),**profile_claims(),**service_fee_claims(),
                        **overdue_wait_claim(),**first_taker_claim()},
                timing=timing_cases())


def evaluate_cell(task, *, physical_batch=None):
    mode, name, headline = task
    env=fw.market_preset(name)
    case=RoundTripProfile(env,mode,policy)
    result=case.profile(catalogue_only=headline,physical_batch=physical_batch)
    if not headline:
        result={**fw.core_cells(case.model,result),**supplemental_cells(env,mode,policy,result)}
    return mode,name,result


def main():
    import argparse
    import json
    import multiprocessing
    import os
    parser=argparse.ArgumentParser(description=__doc__)
    output=parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--common",action="store_true",help="print the three Common headlines")
    output.add_argument("--profile",action="store_true",help="print the full three-mode profile")
    parser.add_argument("--workers",type=int,choices=range(1,9),
                        default=min(8,max(1,int(os.environ.get("DEX_CHECK_WORKERS","4")))))
    args=parser.parse_args()
    names=("Common",) if args.common else tuple(fw.profile_markets())
    jobs=[(m,n,args.common) for m in fw.MODE_NAMES for n in names]
    if args.workers==1:
        results=list(map(evaluate_cell,jobs))
    else:
        for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS",
                    "VECLIB_MAXIMUM_THREADS","BLIS_NUM_THREADS"):
            os.environ[key]="1"
        with multiprocessing.get_context("spawn").Pool(min(len(jobs),args.workers)) as pool:
            results=[]
            if args.profile:
                # Use the existing pool for the large endpoint panel. Only
                # the parent assembles this case, without a nested worker pool.
                from functools import partial
                def batch(trace, env, mode, algorithm, horizon, seeds, **options):
                    task = partial(trace,env,mode,algorithm,horizon,**options)
                    return pool.map(task,seeds,chunksize=1)
                special = ("taker","Toxic flow",False)
                jobs.remove(special)
                results.append(evaluate_cell(special,physical_batch=batch))
            results.extend(pool.map(evaluate_cell,jobs,chunksize=1))
    if args.common:
        print(json.dumps({m:r for m,_,r in results},allow_nan=False))
    else:
        cells={m:{} for m in fw.MODE_NAMES}
        for m,n,r in results:
            cells[m][n]=r
        print(fw.render_profiles(profile_definitions(),cells,{}))


if __name__=="__main__":
    main()
