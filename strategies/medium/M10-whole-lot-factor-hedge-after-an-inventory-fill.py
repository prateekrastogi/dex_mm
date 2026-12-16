"""M10. One B client lot, followed by an optional whole-lot hedge on the A perpetual."""

from fractions import Fraction
from functools import partial
import math
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw

num = fw._band_number


def _cleared(view, env, book):
    """A new order needs a reconciled feed on each leg, including stops between images."""
    last = view.last_fill
    if last is not None and (not isinstance(last, fw.OrderNotice)
                             or not isinstance(last.status, str)
                             or last.status not in ("maker_fill", "taker_fill")):
        # In particular the venue's liquidation remains the last P fill
        # after its notice has been consumed, until the stopped image arrives.
        return False
    if not isinstance(view.notices, tuple):
        return False
    # Until this order finishes no other client or hedge order can be sent.
    maximum = 1 if book == "B1" else 2
    preceding = None
    for r in view.notices:
        if (not isinstance(r, fw.OrderNotice) or not isinstance(r.status, str)
                or not fw._integer(r.identifier) or r.identifier <= 0
                or not fw._integer(r.side) or r.side not in (-1, 1)
                or not fw._integer(r.fill_lots) or not fw._integer(r.remaining)
                or not 0 <= r.remaining <= maximum or not 0 <= r.fill_lots <= maximum-int(r.remaining)
                or not fw._delivered(r.source, view.time, env)
                or not fw._reported_number(r.fee_cash)
                or not fw._reported_number(r.penalty_cash) or r.penalty_cash):
            return False
        if book == "B1" and r.status in ("reduce_clip", "reduce_cancel"):
            return False
        if preceding is not None and (
                not preceding.remaining or preceding.identifier != r.identifier
                or preceding.side != r.side or fw._decimal(preceding.source) > fw._decimal(r.source)
                or int(r.fill_lots)+int(r.remaining) > preceding.remaining):
            return False
        preceding = r
        if r.status in ("maker_fill", "taker_fill"):
            if not r.fill_lots or not fw._integer(r.tick):
                return False
            # Tier changes between the fill and the image can change the fee.
            # The feed reconciles the exact tier at execution. Reject charges
            # impossible under any eligible tariff even on a matching copy.
            maker = r.status == "maker_fill"
            size = env.grid.units(r.fill_lots)
            charge = size*(env.maker_fee if maker else env.taker_fee)
            if r.fee_cash != charge:
                if not maker or not view.image.account.tier_eligible:
                    return False
                lower = env.trading_fee("maker", 1, 16*env.grid.lot, True)
                if r.fee_cash != size*lower.per_share:
                    return False
        elif r.status in ("live", "reduce_clip"):
            if not r.remaining or r.fill_lots or r.fee_cash:
                return False
        elif (r.status not in ("expired", "cross_reject", "ioc_done", "risk_reject",
                               "unfunded_message", "reduce_cancel")
              or r.remaining or r.fill_lots or r.fee_cash):
            # Includes liquidation_cancel and account_closed on either book.
            return False
    return not view.notices or not view.notices[-1].remaining


def _leg(state, env, book):
    view = state.decision_book(book)
    image = fw.new_cohort_image(view, env)
    if (image is None or not fw._reported_number(view.inventory)
            or not _cleared(view, env, book)):
        return None
    levels = image.best_two_levels()
    if levels is None:
        return None
    a = image.account
    if (not a.message_slots and fw._decimal(view.time) < fw._decimal(a.message_reset)
            or not fw.fixed_share_fee(a.taker_fee, env.taker_fee)
            or a.tier_eligible and (not fw._reported_number(a.previous_maker_units)
                                    or a.previous_maker_units < 0)
            or not a.tier_eligible and a.fee_until is not None
            or not fw.fixed_share_fee(a.maker_fee, env.trading_fee(
                "maker", 1, a.previous_maker_units, a.tier_eligible).per_share)):
        return None
    q = num(view.inventory)/num(env.grid.lot)
    if q.denominator != 1:
        return None
    return view, int(q), levels


def _maker_fee(view, expiry, env):
    account = view.image.account
    if account.tier_eligible and fw._decimal(expiry) >= fw._decimal(account.fee_until):
        return env.trading_fee("maker")
    return account.maker_fee


def _hedge(leg, env, mode, target, charge, cap):
    """Maximize forecast variance saving less the displayed conditional bill."""
    view, n, ladder, expiry, maker = leg
    side = 1 if target > n else -1
    room = -n if side == 1 else cap+n
    gap = side*(target-n)
    # At or inside half a lot even the first lot saves no risk.
    if not room or gap <= Fraction(1, 2):
        return 0, None
    image, grid = view.image, env.grid
    tick, lot = num(grid.tick), num(grid.lot)
    mark = num(image.perp_mark)
    relative = mark-num(grid.price_origin)
    best = (0, None)
    for size in range(1, room+1):
        saving = charge*size*(2*gap-size)
        if saving <= 0:
            break
        units = grid.units(size)
        limit = mark+side*(saving-num(env.new_cost))/(size*lot)
        order = fw.mode_order(mode, side, limit, units, image.touch, grid, maker,
                              image.account.taker_fee, side == 1, expiry)
        if order is None:
            continue
        if order.kind == "ioc":
            # Price a complete protected sweep at the two delivered levels.
            levels = ladder[int(side == 1)]
            left = size
            cost = 0
            for price, depth in levels:
                if side*(price-order.limit) > 0:
                    break
                amount = min(left, depth)
                cost += amount*lot*(side*(tick*price-relative)+num(env.taker_fee))
                left -= amount
                if not left:
                    break
            if left:
                continue
            chance = 1
        else:
            cost = size*lot*(side*(tick*order.limit-relative)+num(maker.per_share))
            chance = Fraction(1, 2)
        score = chance*(saving-cost)-num(env.new_cost)
        if score > best[0]:
            intent = fw.QuoteIntent(side, limit, units, reduce_only=side == 1, good_through=expiry)
            best = score, fw.RoutedIntent("P1", intent)
    return best


def _reference(view, env):
    """Last new public B trade in the current image interval or the outside midpoint."""
    if not isinstance(view.trades, tuple):
        return None
    if view.trades:
        trade = view.trades[-1]
        if (not isinstance(trade, fw.PublicTrade) or not fw._integer(trade.tick)
                or not fw._integer(trade.lots) or trade.lots <= 0
                or not fw._integer(trade.taker_side) or trade.taker_side not in (-1, 1)
                or not fw._reported_number(trade.source)
                or not fw._delivered(trade.source, view.time, env)):
            return None
        if num(view.image.source)-num(env.decision) < num(trade.source) <= num(view.image.source):
            return num(env.grid.price_origin)+int(trade.tick)*num(env.grid.tick)
    book = view.image.touch
    return Fraction(book.midpoint(env.grid, exact=True))


def policy(state, env, mode, *, loading=None, variance=1, risk=Fraction(1, 4)):
    """Hedge only on a new confirmed B fill. Otherwise offer at most one client lot."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    loading = env.correlation if loading is None else loading
    if (not all(map(fw._band_input, (loading, variance, risk)))
            or num(variance) < num(loading)**2 or loading < 0 or risk <= 0):
        raise ValueError("require positive risk charge and a nonnegative common loading with valid covariance")
    grid = env.grid
    if (not isinstance(state, fw.PortfolioObservation) or state.transfers != () or state.pending_transfers != ()
            or state.spot_quote is not None or env.passive_priority is not None
            or grid.minimum_size > grid.lot or grid.minimum_notional or not env.max_orders
            or not env.max_messages or not all(map(fw._reported_number, (
                env.decision, env.half_spread, env.size_benchmark, env.new_cost,
                env.maker_fee, env.taker_fee, env.effect_delay, env.observation_delay)))
            or min(env.effect_delay, env.observation_delay) < 0 or env.decision < .001 or env.half_spread <= 0
            or env.maker_fee > env.taker_fee or env.taker_fee < 0 or env.new_cost < 0):
        return ()
    client = _leg(state, env, "B1")
    if client is None:
        return ()
    spot, q, _ = client
    if not fw.current_mesh_image(spot.image.source, state.time, env):
        return ()
    hedge = _leg(state, env, "P1")
    if hedge is None:
        return ()
    perp, n, _ = hedge
    lot = num(grid.lot)
    K = num(env.size_benchmark)/lot
    cap = min(2, int(K))
    wallet = spot.image.account.spot_cash
    if (K.denominator != 1 or K < 1 or not grid.can_report_lots(int(K)+1)
            or abs(q-K) > 1 or not -cap <= n <= 0
            or fw._decimal(spot.image.source) != fw._decimal(perp.image.source)
            or not fw._reported_number(perp.image.perp_mark)
            or not fw._reported_number(perp.image.account.margin_equity)
            or not isinstance(wallet, fw.SpotCashImage) or not all(map(fw._reported_number, wallet))
            or fw._decimal(wallet.source) != fw._decimal(spot.image.source)
            or wallet.reserved or num(wallet.free) != max(0, num(wallet.balance))):
        return ()
    # Both legs are on venue 1 with the same decision and publication clocks.
    expiry = float(num(env.effect_at(state.time))+num(env.decision))
    maker = _maker_fee(spot, expiry, env)
    hedge = (*hedge, expiry, _maker_fee(perp, expiry, env))
    charge = num(risk)*lot*num(env.half_spread)
    rho = num(loading)
    if spot.notices:
        report = spot.notices[-1]
        if report.fill_lots:
            fill = fw.delivered_fill(report, state.time, env)
            if (fill is None or fill.fill_lots != 1 or fill.remaining
                    or not fw._reported_number(fill.penalty_cash) or fill.penalty_cash
                    or not fw._same_receipt(spot.last_fill, fill)
                    or abs(q-fill.side-K) > 1
                    or fw._decimal(fill.source) < fw._decimal(env.effect_at(env.observation_delay))
                    or mode == "maker" and fill.status != "maker_fill"
                    or mode == "taker" and fill.status != "taker_fill"):
                return ()
            _, ticket = _hedge(hedge, env, mode, -rho*q, charge, cap)
            if ticket:
                return (ticket,)
    value = _reference(spot, env)
    if value is None:
        return ()
    best = None
    for side in (1, -1):
        after = q+side
        if abs(after-K) > 1:
            continue
        increment = charge*(num(variance)*(1+2*q*side)+2*rho*n*side)
        relief, _ = _hedge(hedge, env, mode, -rho*after, charge, cap)
        # A hypothetical profitable sale of A cannot subsidize client service.
        credit = min(relief, charge*(rho*after+n)**2) if relief else 0
        reserve = num(env.half_spread)/4+(increment-credit+num(env.new_cost))/lot
        limit = value-side*reserve
        image = spot.image
        order = fw.mode_order(mode, side, limit, grid.lot, image.touch, grid, maker,
                              image.account.taker_fee, good_through=expiry)
        if order is None:
            continue
        join = image.touch.bid if side == 1 else image.touch.ask
        merit = side*(limit-num(grid.price_origin)-num(grid.tick)*join)
        if best is None or (merit, side) > best[:2]:
            intent = fw.QuoteIntent(side, limit, grid.lot, good_through=expiry)
            best = merit, side, fw.RoutedIntent("B1", intent)
    return (best[2],) if best else ()


MEMORY_CELL = "2 positions, ≤8 levels, 1 print, 2 last fills and 1 commitment"


def supplemental_cells(env, mode, algorithm, profile):
    panel = fw.FactorInterventions(env, mode, algorithm, lambda n: algorithm,
                                   base_lots=1, ceiling=1, seed=80500001, fee_cutoff=None)
    cells = panel.run()
    cells.update({"Time per event": "2 reports, ≤2 B sides, ≤6 P clips, ≤1 message",
                  "Memory": MEMORY_CELL,
                  "Offline cost": "3 dimensionless inputs, 0 numerical solves"})
    return cells


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.factor_trace(env, mode, policy, horizon, seed, sample_interval=sample_interval)


class FactorProfile(fw.InventoryProfile):
    """Match funded cycles to the joint inventory chain and keep actual residence."""

    def __init__(self, env, mode, algorithm):
        super().__init__(env, mode, algorithm, 2)
        self.capital = (2+env.initial_margin)*env.size_benchmark*env.capital_mark
        # Use the complete diagnostic cohorts for both clocks. None of
        # their first hours supplies a continuing hour or a holdout.
        self.extra_hours = ()
        self.match_marks = mode == "taker" and env.name in ("Jump-prone", "Funding carry")
        if (env.name, mode) == ("Funding carry", "taker"):
            self.extra_hours = (range(81500001, 81500385), range(81600001, 81601537))
        elif (env.name, mode) in {
                ("Calm small-tick", "mixed"), ("Common", "taker"), ("Large-tick", "mixed")}:
            self.extra_hours = (range(81000001, 81000097),)

    @staticmethod
    def _sample(env, mode, algorithm, horizon, seeds, step, *, physical_batch):
        if physical_batch is not None:
            return physical_batch(inventory_trace, env, mode, algorithm, horizon, seeds,
                                  sample_interval=step)
        return [inventory_trace(env, mode, algorithm, horizon, s, sample_interval=step)
                for s in seeds]

    def load_histories(self, env, mode, algorithm, physical_batch=None):
        sample = partial(self._sample, env, mode, algorithm, physical_batch=physical_batch)
        cycles = sample(2*env.funding_period, range(80100001, 80100025), env.decision)
        # Continue all pilot paths ending in an otherwise unobserved source
        # or in the period-two unhedged class on the Slow settlement clock.
        extended = {("Jump-prone", "taker"): (80700209, 80700346),
                    ("Slow block", "mixed"): (80700084, 80700164, 80700250, 80700488),
                    ("Funding carry", "maker"): (80700473,)}.get((env.name, mode), ())
        seeds = range(80700001, 80700513)
        regular = [s for s in seeds if s not in extended]
        step = 60*env.decision
        starts = dict(zip(regular, sample(2*step, regular, step)))
        if extended:
            starts.update(zip(extended, sample(3*step, extended, step)))
        records = cycles + [starts[s] for s in seeds]
        for cohort in self.extra_hours:
            records.extend(sample(env.funding_period, cohort, step))
        return records

    def fitted(self, env, mode, algorithm, records):
        fine, detail = fw.periodic_inventory_law(env, records, [], stride=60, split=(),
                                                width=1.e-9, joint=True, ordered_cycles=True,
                                                calibrate=self.match_marks)
        stats = fine.operating_statistics(0)
        rates = stats["cumulants"]
        radius = .5/math.sqrt(rates[1]*env.funding_period)
        contour = fw.check_cauchy_derivatives(fine, (radius, 1.4*radius), nodes=32)
        detail["cauchy_error"] = float(np.max(abs(np.asarray(contour)/rates-1)))
        detail["cycles"] = stats["cycle_classes"]
        detail["rates"] = rates
        weights = detail.pop("residence_weights", None)
        self.diagnostics.update(detail)
        # Weight the duration spent at each position by the boundary law,
        # including positions opened and closed between recorded endpoints.
        cols = len(fw.INVENTORY_COLUMNS)
        times = np.zeros((fine.n, len(fw.factor_positions(env))))
        ids = {s:i for i,s in enumerate(detail["states"])}
        increments = []
        for i, rows in enumerate(records):
            points = fw.observations_on_grid(rows, 60*env.decision)
            starts = [ids[key] for key in fw.factor_states(points[1:-1])]
            residence = np.diff(points[1:,cols+1:], axis=0)
            if weights is not None:
                residence *= weights[i][1:,None]
            np.add.at(times, starts, residence)
            if rows[-1,0] == 2*env.funding_period:
                increments.append(np.diff(rows[len(rows)//2:, 2:4], axis=0))
        pi = stats["inventory"]["stationary"]
        time = times.sum(axis=1)
        if np.any((pi > 0) & (time == 0)):
            raise ArithmeticError("operating position without a duration observation")
        occupancy = np.einsum("i,ij->j", np.divide(pi, time, out=np.zeros_like(pi), where=time > 0), times)
        calendar = {fw.factor_coordinates(env, *q):float(p)
                    for q,p in zip(fw.factor_positions(env), occupancy)}
        price, gain = np.vstack(increments).T
        decision_fit = fw.fit_convexity(fw.PathSample(gain, price, None))

        def regression(h):
            if h == env.decision:
                return decision_fit
            return fw.actual_relaxation_fit(env, mode, algorithm, h, 80600001, draws=24, joint=True)

        k, lot = env.size_benchmark, env.grid.lot
        tail = "exponential (all finite tilts)"
        self.options.update(calendar_inventory=calendar,
                            inventory_extrema=(k+lot,2*lot,max((k+lot)*env.correlation,2*lot)),
                            convexity_at=regression, tail=dict(lower=tail, upper=tail,
                            basis="bounded decisions and holdings, nonzero B exposure to signed jumps"),
                            roi_options={d:dict(max_fourier_bins=32768) for d in (1,30)})
        return fine

    def fit_pair(self, env, mode, algorithm, *, physical_batch=None):
        records = self.load_histories(env, mode, algorithm, physical_batch)
        cycles = [r for r in records if r[-1,0] == 2*env.funding_period]
        extra = [r for r in records if r[-1,0] == env.funding_period]
        if (env.name, mode) == ("Jump-prone", "taker"):
            # Only the complete-hour approximation failed its independent test.
            # Both failed cohorts are now for estimation only. Retain the
            # original sample on the 60-decision grid and for convexity.
            cycles.extend(self._sample(env, mode, algorithm, 2*env.funding_period,
                                       range(82400001, 82400481), env.funding_period,
                                       physical_batch=physical_batch))
        coarse, bounds = fw.measured_cycles(env, cycles, self.capital, extra_starts=extra,
                                            calibrate=self.match_marks, joint=True)
        self.bounds.update(bounds)
        return coarse, self.fitted(env, mode, algorithm, records)

    def experiment(self):
        env = self.env
        def trial(horizon, count, seed):
            scale = env.half_spread*env.size_benchmark*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="endowed B1 spot, P1 flat and no commitments",
                        horizon_seconds=horizon, seed=seed, paths=count,
                        cash_unit="settlement currency", tilt_unit="1/settlement currency",
                        tilts=tuple(x/scale for x in (-.06, -.045, -.03, -.015, .015, .03, .045, .06)))

        physical = dict(engine="portfolio", options=fw.factor_path_options(env),
                        initial_phase=partial(fw.factor_initial, env=env))
        coarse, opening, full = ((81100001, 81200001, 81300001) if self.extra_hours else
                                 (80200001, 80800001, 80400001))
        if self.match_marks:
            coarse, opening, full = 82100001, 82200001, 82300001
        count = 96 if self.match_marks else 24
        return self.projection_experiment(trial(env.funding_period, count, coarse),
                                          trial(60*env.decision, 96, opening),
                                          trial(env.funding_period, count, full), physical=physical)


def prepare_jobs(jobs, pool):
    """Use spare workers for Common. Start longer histories first on the full run."""
    def batch(trace, env, mode, algorithm, horizon, seeds, **options):
        return pool.map(partial(trace, env, mode, algorithm, horizon, **options), seeds, chunksize=1)

    def work(job):
        mode, name, task = job[:3]
        if task != "core":
            return 0
        env = fw.market_preset(name)
        case = FactorProfile(env, mode, policy)
        return (48+sum(map(len, case.extra_hours)))*env.funding_period/env.decision

    prepared = []
    for job in jobs:
        mode, name, task = job
        if task == "headline":
            env = fw.market_preset(name)
            case = FactorProfile(env, mode, policy)
            job = (*job, case.load_histories(env, mode, policy, batch))
        prepared.append(job)
    return sorted(prepared, key=work, reverse=True)


def evaluate_case(job):
    mode, name, task = job[:3]
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = FactorProfile(env, mode, policy)
    if len(job) == 4:
        case.fine = case.fitted(env, mode, policy, job[3])
    profile = case.profile(catalogue_only=task=="headline")
    return mode, name, fw.core_cells(case.kernel, profile) if task=="core" else profile


def timing_cases(mode):
    cases = []

    def record(state, env, role):
        cases.append((state, env))
        return policy(state, env, role)

    for env in fw.profile_markets().values():
        fw.portfolio_path(env, mode, record, 36*env.decision, 80900001,
                          **fw.factor_path_options(env))
    return cases


def policy_claims():
    from dataclasses import replace

    def square(sp):
        q, n, r, v = sp.symbols("q n r v")
        return v*q**2+2*r*q*n+n**2, (v-r**2)*q**2+(n+r*q)**2

    def marginal(sp):
        q, n, r, v, d, k = sp.symbols("q n r v d k")
        def cost(b):
            return k*((v-r**2)*b**2+(n+r*b)**2)
        return cost(q+d)-cost(q), k*d*(v*(2*q+d)+2*r*n)

    def saving(sp):
        q, n, r, u, k = sp.symbols("q n r u k")
        return k*((n+r*q)**2-(n+u+r*q)**2), k*u*(-2*(r*q+n)-u)

    def partial_fill(sp):
        # Zero, one or two lots. p1 and p2 are probabilities of exact filled sizes.
        p1, p2, k, g, c1, c2, f = sp.symbols("p1 p2 k g c1 c2 f")
        first = k*(g**2-(g-1)**2)-c1
        both = k*(g**2-(g-2)**2)-c1-c2
        return (p1*first+p2*both-f,
                (p1+p2)*(k*(2*g-1)-c1)+p2*(k*(2*g-3)-c2)-f)

    # Exact controls in tick units. Initial inventory K=3. All B prints and
    # the P mark are 100. A report changes B by one lot into the given q.
    # name: (q, n, fresh B fill, B bid, P bid, P bid lots, P second bid)
    visits = {
        "full": (4, 0, True, 110, 99, 2, 98),
        "thin": (4, 0, True, 110, 99, 1, 98),
        "gap": (4, 0, True, 110, 99, 1, 96),
        "deep": (4, 0, True, 110, 100, 1, 99),
        "passive": (4, 0, True, 110, 90, 2, 89),
        "partial": (4, -1, False, 110, 99, 1, 96),
        "cover": (2, -2, True, 80, 99, 2, 98),
        "equal": (3, 0, True, 80, 100, 2, 99),
        "rebate": (3, -1, True, 80, 110, 2, 109),
        "purchase": (2, 0, False, 80, 99, 1, 98),
        "sale": (4, 0, False, 110, 99, 1, 98),
        "cap": (3, 0, False, 80, 110, 2, 109),
        "side-tie": (3, 0, False, 87, 99, 2, 98),
    }

    def expected(p):
        # Book, signed lots, reservation before fee and tick rounding.
        name = p["case"]
        post = p["mode"] == "maker"
        if name == "partial":
            return "B1", -1, 100+2-12+.125
        if name == "passive" and p["mode"] == "taker":
            return "B1", -1, 100+2-14+.125
        if name in ("full", "thin", "gap", "deep", "passive"):
            if post or name in ("full", "deep", "passive"):
                return "P1", -2, 100-(8-.125)/2
            return "P1", -1, 100-(6-.125)
        if name == "cover":
            return "P1", 1, 100+2-.125
        if name == "equal":
            return ("P1", -2, 100-(4-.125)/2) if post else ("P1", -1, 100-4+.125)
        if name == "rebate":
            return "B1", 1, 100-2-12-.125+2
        if name == "cap":
            return "B1", 1, 100-2-14-.125+8
        if name == "side-tie":
            return (None, 0, 0) if p["mode"] == "taker" else ("B1", 1, 100-2-14-.125)
        relief = (4-.125)/2-.125 if post else 4-1.25-.125
        if name == "purchase":
            return "B1", 1, 100-2-10-.125+relief
        return "B1", -1, 100+2-14+.125-relief

    def actual(p):
        mode, name = p["mode"], p["case"]
        tick, lot, origin = p["grid"]
        q, n, fill, b, a, depth, second = visits[name]
        grid = fw.Grid(tick, lot, origin*tick, minimum_size=lot)
        maker = -.125 if name == "rebate" else .125
        taker = 0 if name == "equal" else .25
        if name == "equal":
            maker = 0
        env = replace(fw.market_preset("Common"), grid=grid, half_spread=8*tick, size_benchmark=3*lot,
                      maker_fee=maker*tick, taker_fee=taker*tick, new_cost=lot*tick/8,
                      correlation=0 if name == "side-tie" else .5, capital_mark=100*tick)

        def view(spot):
            bid, size, next_bid = (b, 2, b-1) if spot else (a, depth, second)
            bid -= origin
            touch = fw.Touch(bid, bid+2, size, 2)
            cash = fw.SpotCashImage(2., 300*lot*tick, 0., 300*lot*tick) if spot else None
            mark = None if spot else 100*tick
            account = fw.PrivateAccountImage(2., None if spot else 100*lot*tick, False, False, 0,
                                             0., 0., env.trading_fee("maker"), env.trading_fee("taker"),
                                             None, env.max_messages, 3., spot_cash=cash)
            image = fw.MarketImage(2., touch, None, None, mark, mark,
                                   ((bid, size), (next_bid-origin, 2)), ((bid+2, 2), (bid+3, 2)),
                                   (), account=account)
            report, notices = None, ()
            if spot and fill:
                role = "maker" if mode == "maker" else "taker"
                report = fw.OrderNotice(1.5, 1, role+"_fill", -1 if q == 2 else 1,
                                        100-origin, 1, 0, env.trading_fee(role).per_share*lot)
                notices = (report,)
            if not spot and name == "partial":
                # One of two sold, then the rest expired or the IOC terminated.
                post = mode == "maker"
                role = "maker" if post else "taker"
                report = fw.OrderNotice(1.375 if post else 1.5, 1, role+"_fill", -1,
                                        (100 if post else 99)-origin, 1, 1, env.trading_fee(role).per_share*lot)
                notices = (report, fw.OrderNotice(1.5, 1, "expired" if post else "ioc_done", -1, None, 0, 0))
            trades = (fw.PublicTrade(2., 1, 100-origin, 1),) if spot else ()
            return fw.PathObservation(2.25, image, (q if spot else n)*lot, (),
                                      notices, trades, (), last_fill=report)

        books = {"B1":view(True), "P1":view(False)}
        state = fw.PortfolioObservation(2.25, books, (), (), None)
        out = policy(state, env, mode)
        if name == "full":
            # Numeric equality alone can equate different publication times.
            spot = books["B1"]
            receipt = spot.last_fill._replace(source=1.)
            narrow = receipt._replace(source=np.float32(1.3))
            account = spot.image.account
            stale = account.spot_cash._replace(source=2.00000001)
            shifted = spot.image._replace(source=np.float32(2.),
                account=account._replace(spot_cash=stale))
            for bad in (spot._replace(notices=(receipt,), last_fill=receipt._replace(source=True)),
                        spot._replace(notices=(narrow,), last_fill=narrow._replace(source=float(narrow.source))),
                        spot._replace(image=shifted)):
                if policy(state._replace(books=dict(books, B1=bad)), env, mode):
                    raise ArithmeticError("inconsistent report triggered an order")
            impossible = spot.last_fill._replace(fee_cash=20.*lot*tick)
            bad = spot._replace(notices=(impossible,), last_fill=impossible)
            if policy(state._replace(books=dict(books, B1=bad)), env, mode):
                raise ArithmeticError("impossible fee passed on matching copies")
            perp = books["P1"]
            forced = fw.OrderNotice(2., 0, "liquidation_fill", 1, 101-origin, 1, 0,
                                    env.taker_fee*lot, env.half_spread*lot)
            for notices in ((forced,), ()):
                stale = perp._replace(notices=notices, last_fill=forced)
                if policy(state._replace(books=dict(books, P1=stale)), env, mode):
                    raise ArithmeticError("new order after a reported liquidation")
        book, signed, price = expected(p)
        if book is None:
            if out:
                raise ArithmeticError("crossed an out-of-range touch")
            return 0
        route, = out
        intent = route.intent
        side = 1 if signed > 0 else -1
        image = books[book].image
        order = fw.mode_order(mode, intent.side, intent.reservation, intent.size, image.touch, grid,
                              image.account.maker_fee, image.account.taker_fee, intent.reduce_only,
                              intent.good_through)
        post = mode == "maker" or mode == "mixed" and name in ("side-tie", "passive")
        limit = side*math.floor(side*price-(maker if post else taker))-origin
        if post:
            limit = min(limit, image.touch.ask-1) if side == 1 else max(limit, image.touch.bid+1)
        if (route.book != book or order is None or order.side*order.lots != signed
                or order.kind != ("post_only" if post else "ioc") or order.limit != limit
                or order.reduce_only != (book == "P1" and side > 0) or order.good_through != 3.5):
            raise ArithmeticError(f"incorrect whole-lot route or price at {p}: {out} {order}")
        return intent.reservation/num(tick)

    points = [dict(case=name, mode=mode, grid=grid) for name in visits for mode in fw.MODE_NAMES
              for grid in ((1., 1., 0), (.125, 2., -7), (.5, .25, 5))]
    return {"factor-square": dict(symbolic=square), "client-increment": dict(symbolic=marginal),
            "hedge-saving": dict(symbolic=saving), "partial-fill": dict(symbolic=partial_fill),
            "protected-lots": dict(points=points, formula=lambda p: expected(p)[2], reference=actual)}


def _frontier_claim():
    """Condition on execution before the two signs, then compare to the FIFO ledger."""
    laws = [(255/256, 1/16, 15/16), (.5, 1/16, 1/16), (.5, .25, 15/16), (.01, .25, 15/16)]
    for offset in (-1.e-6, 1.e-6):
        laws += [(.5, 1/16, .346567108835865+offset), (.982671555915342+offset, 1/16, 15/16)]
    points = [dict(mode=mode, r=r, c=c, p=p, j=j)
              for r, c, p in laws for mode in fw.MODE_NAMES for j in range(8)]
    kernels = {}
    tilts = (-.125, -.0625, .0625, .125)

    def reference(point):
        key = tuple(point[k] for k in ("mode", "r", "c", "p"))
        if key not in kernels:
            test = partial(policy, loading=.375, variance=10/64, risk=1)
            kernels[key] = fw.factor_service(test, *key)
        k, j = kernels[key], point["j"]
        return 4*k.cumulants()[j] if j < 4 else k.finite(4., tilts[j-4])

    def formula(point):
        r, c, p = (num(point[k]) for k in ("r", "c", "p"))
        rows = {"maker": ((1-r, -.5, 3, 1), (r*(1-p), 20.25, 6, 2),
                          (r*p*c, 20, -2, 2), (r*p*(1-c), 17, -2, 2)),
                "taker": ((1-c, 18.25, 6, 2), (c, 15.5, -2, 2)),
                "mixed": ((c, 15.5, -2, 2), ((1-c)*(1-p), 18, 6, 2),
                          ((1-c)*p, 13.625, -2, 2))}[point["mode"]]
        j = point["j"]
        if j >= 4:
            t = tilts[j-4]
            return sum(w*math.exp(a*t)*math.cosh(b*t)*math.cosh(d*t) for w, a, b, d in rows)
        mean = sum(w*num(a) for w, a, b, d in rows)
        v = k3 = k4 = 0
        for w, a, b, d in rows:
            h, s = num(a)-mean, b*b+d*d
            v += w*(h*h+s)
            k3 += w*h*(h*h+3*s)
            k4 += w*(h**4+6*h*h*s+s*s+4*b*b*d*d)
        return (mean, v, k3, k4-3*v*v)[j]

    return dict(points=points, formula=formula, reference=reference)


def _preferred_claim():
    from itertools import product
    outcomes = {}
    points = [dict(b=b, r=r, p=p, competitor=i) for b, r, p, i in
              product((4.25, 4.5, 4.75), (.2, .225, .25), (.18, .2, .25), range(3))]

    def formula(point):
        b, r, p, i = (point[key] for key in ("b", "r", "p", "competitor"))
        F = math.cosh(2*b/8)*math.cosh(2/8)
        G = math.cosh((2*b-8)/8)*math.cosh(2/8)
        return (math.exp(-7.25/8)*G,
                ((1-r)*math.exp(-9/8)+r*math.exp(-10/8))*((1-p)*F+p*math.exp(-1/8)),
                1-p+p*math.exp(-1/8))[i]

    def reference(point):
        b, r, p, i = (point[key] for key in ("b", "r", "p", "competitor"))
        if b not in outcomes:
            test = partial(policy, loading=b/8, variance=(b*b+1)/64)
            outcomes[b] = [(h, t, (fw.factor_client_gain(test, b, h, t, x, z),
                                    9+h+(1 if t else 2*(b*x+z)), t))
                           for h, t, x, z in product((0, 1), (0, 1), (-1, 1), (-1, 1))]
        return math.fsum((r if h else 1-r)*(p if t else 1-p)*math.exp(-g[i]/8)/4
                         for h, t, g in outcomes[b])

    return dict(points=points, formula=formula, reference=reference)


def profile_definitions():
    """Common units on the operating presets and signed limits under service rescaling."""
    result = {}
    for mode in fw.MODE_NAMES:
        mean, t3, t4 = {
            "maker": ("r[20.75−p(3.25−3c)]−.5", "−", "+"),
            "taker": ("18.25−2.75c", "+", "−"),
            "mixed": ("15.5c+(1−c)(18−4.375p)", "+", "+"),
        }[mode]
        taker = mode == "taker"
        rows = {
            "Edge rate": ("μ=Λ′(0). On the four appointments μ=U m/L with m="+mean+".",
                          ("Positive above r=.5/[20.75−p(3.25−3c)], negative below."
                           if mode=="maker" else "Strictly positive on the appointment law.")+
                          " Magnitude Θ(U/L) for fixed nonzero m.", "numeric"),
            "Sources of edge": ("Per signed fill z add z(mid−P)+z(mark−mid)−fee, simultaneous fill mark "
                                "and old-position marks. Add actual cutoff cash, rewards and message debits.",
                                "Under service scaling the nonzero terms are Θ(U/L) with their own signs. "
                                "Customer spread is positive on successful passive trades, paying through depth costs spread. "
                                "Each ticket costs Θ(U), sign shocks have zero mean. "+
                                ("No passive rewards." if taker else "Positive reward proportional to pool share on Common.")+
                                " Signed funding is −q_P P₀ Fₙ at each cutoff for the eligible P shares q_P.", "numeric"),
            "Variance rate": ("c₂=Λ″(0). Appointment law U²V/L includes conditional mark variance and "
                              "variance of conditional means.", "+Θ(U²/L), since V≥8.", "numeric"),
            "Sharpe rate": ("μ/√c₂, or m/√(LV) on appointments.", "Sign m, Θ(L⁻¹ᐟ²) at fixed m≠0.", "numeric"),
            "Signed skew time": ("c₃|c₃|/c₂³ = L k₃|k₃|/V³ on appointments.",
                                 t3+"Θ(L) in this mode’s winning example, zero at symmetry.", "numeric"),
            "Kurtosis time": ("c₄/c₂² = L k₄/V² on appointments.",
                              t4+"Θ(L) in this mode’s winning example. Zero at k₄=0.", "numeric"),
            "Terminal loss exponent": ("ι=−min_{t≤0} Λ₀(t) for accessible strict loss with the regularity in §8.",
                                       ("Positive Θ(1/L) for m>0 and r<1 on appointments. Zero for m≤0, infinite at r=1."
                                        if mode=="maker" else
                                        "Infinite on appointments. In a regular losing-tail family near zero positive edge, +Θ(μ²/c₂). Negative drift gives zero."), "numeric"),
            "Drawdown exponent": ("Initial buffer at grid dates uses the positive R* solving Λ₀(−R*)=0. "
                                  "Stationary drawdown uses the recurrent class.",
                                  ("Positive Θ(1/U) for m>0 and r<1 on appointments. Zero for m≤0, infinite at r=1."
                                   if mode=="maker" else
                                   "Infinite on appointments. At regular small positive edge, +Θ(μ/c₂). Negative drift gives zero."), "numeric"),
            "Tail class": ("Both signs from the physical jump support and finite-tilt domain.",
                           "On each preset −log Pr(±Y_T>xwz₀)=+Θ_T(x log x) at fixed day or month. "
                           "Four-appointment gains are bounded at fixed T.", "exact"),
            "Inventory": ("Calendar occupation of (B,P,P+ρB) from conditional holding seconds with RMS per coordinate. "
                          "Bound by the physical caps, τ=−H_F/log|r₂| on the reachable hour chain.",
                          "RMS and bounds +Θ(z₀) per active coordinate at fixed lot counts. "
                          "With fixed transition law and 0<|r₂|<1, relaxation +Θ(H_F).", "numeric"),
            "Capital": ("C=(2+m_init)Kz₀P₀, B stock plus cash and separate perpetual collateral.",
                        "+Θ(Kz₀P₀) at fixed margin fraction. Operating credit absorbs variation.", "exact"),
            "Capacity": ("Clip n authorizes min(n,1) B lots. At 1, left and right elasticities 1 and 0 for μ≠0.",
                         "First increment has sign μ and magnitude Θ(U/L) in the service law for m≠0. "
                         "Further lots have identically zero marginal value.", "numeric"),
            "Latency class": ("Supremum of profitable decision intervals at fixed physical clocks. "
                              "Supported positive points give lower bounds.",
                              "If all clocks dilate by d with the event law fixed, μ scales as 1/d. "
                              "Any positive finite last crossing scales as +Θ(d).", "numeric"),
            "Time per event": ("Two account checks, up to two client tests and three hedge menus of at most two sizes.",
                               "+Θ(1) bounded-precision operations.", "exact"),
            "Memory": ("Two level pairs per side across the two books, dated cash and position reports, both last fills and the last B trade.",
                       "+Θ(1) live words at fixed precision.", "exact"),
            "Offline cost": ("Set the variance ratio, loading and risk coefficient. No policy grid.",
                             "+Θ(1) work and storage from supplied inputs.", "exact"),
        }
        for label, clock in (("Decision", "Δ"), ("Relaxation", "τ")):
            rows[label+"-horizon convexity"] = (
                f"At h={clock}, y=ΔW, x=ΔS_B. Residualize x and x² against the other columns of (1,x,x²) "
                "to obtain d₁,d₂. β=Cov(y,d₁)/Var(d₁), Γ=2Cov(y,d₂)/Var(d₂).",
                "Signs follow the partial covariances. At fixed standardized nondegenerate shape, nonzero β has "
                "magnitude Θ(z₀), nonzero Γ magnitude Θ(z₀/w).", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Differentiate log(e₀ᵀ∏Mⱼ(t/C)1) and invert the fixed-start law "
                "for strict loss, five lower quantiles and signed lower ES.",
                "For large T, mean has sign μ and magnitude Θ(|μ|T/C) at μ≠0, SD +Θ(√(c₂T)/C). "
                "Skew ~sgn(c₃)√(|T₃|/T) and excess ~T₄/T for nonzero coefficients. Q01, Q05 and ES05 "
                "are Θ(SD) below mean, Q95 and Q99 Θ(SD) above. Median within o(SD). "
                "Regular positive-edge loss exp(−ιT+o(T)), tending to one at negative drift.", "numeric")
        for axis, change, direct in (
            ("Volatility", "σ", "At fixed exposures continuous variance is +Θ(σ²) and Brownian gain has zero mean."),
            ("Toxicity", "informed price move", "New informed shares lose Θ(j_I) each with executions fixed."),
            ("Flow", "hit intercept", "At fixed positive paid margin g, +Θ(g times executed shares/s)."),
            ("Fee", "common fee shift (x−1)f_T", "Fixed executions give slope −f_T times total paid shares/s."),
            ("Interval", "decision spacing alone", "Joint clock dilation has elasticity −1. A decision change alone can switch the hedge role."),
        ):
            rows[axis+" sensitivity"] = (
                "Change "+change+". Measure x∂ₓμ/μ by paired ±⅛ and ±¼ secants and locate supported sign changes.",
                direct+" Selection can reverse total effects. Near a simple positive zero x*, elasticity "
                "~x/(x−x*) of magnitude Θ(x*/|x−x*|).", "numeric")
        result[mode] = rows
    return result


def verification_cases():
    evaluations = {mode: {name: dict(FactorProfile(env, mode, policy).experiment(),
                                     supplement=supplemental_cells)
                          for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), unavailable={}, evaluations=evaluations,
                timing={mode: timing_cases(mode) for mode in fw.MODE_NAMES},
                claims=dict(policy_claims(), frontier=_frontier_claim(), preferred=_preferred_claim()))


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_case, profile_definitions, prepare_jobs=prepare_jobs)
