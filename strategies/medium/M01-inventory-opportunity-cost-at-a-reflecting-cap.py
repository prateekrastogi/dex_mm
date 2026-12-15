"""M01. Price the lost customer opportunity at a bounded inventory, one lot per side."""

from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache, partial
from pathlib import Path
import math
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw


@dataclass(frozen=True)
class InventoryPrices:
    """Offline average-reward solve in units of one near fill, w z0 / 2.

    The customer can always pay one unit and can pay two with probability p.
    A bid or ask changes the signed inventory by one lot. At the cap only
    the inward side remains. See §8 for the ordered switching proof.
    """
    cap: int = 3
    p: Fraction = Fraction(3, 8)
    gain: Fraction = field(init=False)
    opportunity: tuple = field(init=False)
    widths: tuple = field(init=False)

    def __post_init__(self):
        if type(self.cap) is not int or not 2 <= self.cap <= 16:
            raise ValueError("use an inventory limit of 2 to 16 lots")
        p = fw._band_number(self.p)
        if not Fraction(1, 3) <= p <= Fraction(2, 5):
            raise ValueError("far reach must be between 1/3 and 2/5")
        object.__setattr__(self, "p", p)
        cut = (1 - 2*p)/(1 - p)
        # x_i = h_i - h_{i+1}. At the cap x_{Q-1} = 2g - 1.
        # For each possible first wide price, propagate x_i = a + b g
        # down to i=0. The near price at flat then gives g = 1 - x_0.
        for first in range(1, self.cap):
            a, b = Fraction(-1), Fraction(2)
            affine = [(a, b)]
            for i in range(self.cap-1, 0, -1):
                reach, depth = (1, 1) if i < first else (p, 2)
                a, b = -1 - reach*(depth - a), 2 + reach*b
                affine.append((a, b))
            gain = (1-a)/(1+b)
            x = tuple(c + d*gain for c, d in reversed(affine))
            if all((loss <= cut) == (i < first) for i, loss in enumerate(x)):
                break
        else:
            raise ArithmeticError("no consistent inventory schedule")
        if not (0 < x[0] and x[-1] < 1 and all(l < r for l, r in zip(x, x[1:]))):
            raise ArithmeticError("invalid marginal inventory values")
        object.__setattr__(self, "gain", gain)
        object.__setattr__(self, "opportunity", x)
        # Store (half-width, center shift) in units of the market half-spread.
        # An inactive side's dummy near distance is never submitted.
        widths = []
        for i in range(-self.cap, self.cap+1):
            bid = 2 if first <= i < self.cap else 1
            ask = 2 if first <= -i < self.cap else 1
            widths.append((Fraction(bid+ask, 4), Fraction(ask-bid, 4)))
        object.__setattr__(self, "widths", tuple(widths))


DEFAULT = InventoryPrices()


def policy(state, env, mode, *, prices=DEFAULT, clip=1):
    """Use only confirmed P1 inventory and the delivered contract mark and book."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if type(clip) is not int or clip <= 0:
        raise ValueError("the clip must be a positive whole number of lots")
    routed = isinstance(state, fw.PortfolioObservation)
    view = state.decision_book("P1") if routed else state
    if not isinstance(view, (fw.PathObservation, fw.BookObservation)) or not fw._reported_number(view.inventory):
        return ()
    cap = prices.cap
    if env.grid.lot_count(env.size_benchmark) < cap:
        return ()
    held = fw._band_number(view.inventory)/fw._band_number(env.grid.lot)
    if held.denominator != 1 or abs(held) > cap:
        return ()
    width, shift = prices.widths[int(held)+cap]

    def quantities(i, bound, _):
        return min(clip, bound-i), min(clip, bound+i)

    orders = fw.fixed_band_orders(view, env, mode, cap, width, quantities,
                                  center_shift=shift*fw._band_number(env.half_spread))
    return tuple(fw.RoutedIntent("P1", o) for o in orders) if routed else orders


def inventory_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    return fw.inventory_trace(env, mode, policy, horizon, seed, cap_lots=DEFAULT.cap,
                              sample_interval=sample_interval)


def intervention_panel(env, mode, actual_policy):
    return fw.PerpetualInterventions(
        env, mode, actual_policy, lambda n: partial(policy, clip=n),
        base_lots=1, ceiling=2*DEFAULT.cap, seed=61000000,
        fee_cutoff=fw.taker_fee_ceiling(env, .5))


def resource_cells():
    return {"Time per event": "1 signed lookup, ≤2 order evaluations, ≤2 tickets",
            "Memory": "7 price pairs, 3 marginal values, 1 balance, ≤2 tickets",
            "Offline cost": "2 switch candidates, 4 affine updates at Q=3 and p=3/8"}


@lru_cache(maxsize=24)
def cached_supplement(env, mode, actual_policy):
    cells = intervention_panel(env, mode, actual_policy).run()
    cells.update(resource_cells())
    return cells


def supplemental_cells(env, mode, actual_policy, profile):
    return cached_supplement(env, mode, actual_policy)


class OpportunityProfile(fw.InventoryProfile):
    """Physical P1 cash under operating credit. The offline service is a separate control law."""

    def __init__(self, env, mode, policy):
        super().__init__(env, mode, policy, DEFAULT.cap)
        if self.cap_lots != DEFAULT.cap:
            raise ValueError("the physical account must fund the whole solved inventory grid")
        if mode == "taker" and env.name == "Calm small-tick":
            cutoff = fw.taker_fee_ceiling(env, .5)
            if cutoff is None or cutoff >= 1:
                raise ValueError("the inactive reduction requires a strict first-IOC exclusion")
            self.inactive = True
            self.options.update(tail=dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                basis="no delivered first IOC from flat, hence no tickets, exposure or payments"),
                                convexity_at=lambda h: dict(status="exact", beta=0., gamma=0.))

    @staticmethod
    def samples(env, mode, policy, horizon, seeds, step, batch):
        if batch is not None:
            return batch(inventory_trace, env, mode, policy, horizon, seeds, sample_interval=step)
        return [inventory_trace(env, mode, policy, horizon, seed, sample_interval=step) for seed in seeds]

    def load_histories(self, env, mode, policy, physical_batch=None):
        horizon = 2*env.funding_period
        records = self.samples(env, mode, policy, horizon, range(60100001, 60100025),
                               env.decision, physical_batch)
        if env.name == "Slow block":
            first = 62200001 if mode == "taker" else 63300001
        elif env.name == "Funding carry":
            first = 63000001
        elif env.name == "Jump-prone" and mode != "taker":
            first = 63400001
        else:
            return records
        records.extend(self.samples(env, mode, policy, horizon, range(first, first+192),
                                    12*env.decision, physical_batch))
        return records

    def match_exposure(self):
        return self.mode == "taker" and self.env.name in ("Toxic flow", "Slow block")

    def openings(self, env, mode, policy, physical_batch=None):
        step = 12*env.decision
        starts = self.samples(env, mode, policy, step, range(60200001, 60200513), step, physical_batch)
        if env.name == "Calm small-tick" or (env.name == "Toxic flow" and mode == "taker"):
            first = 62300001 if env.name == "Calm small-tick" else 62400001
            starts.extend(self.samples(env, mode, policy, step, range(first, first+3584), step, physical_batch))
        return starts

    def fitted(self, env, mode, policy, records, physical_batch=None):
        openings = self.openings(env, mode, policy, physical_batch)
        kernel = self.project(records, openings, policy, split=("basis", "dislocation"),
                              regression_seed=60600001, calibrate=self.match_exposure(),
                              refine_loss=env.name in ("Slow block", "Jump-prone") and mode != "taker")
        # On Jump-prone a third outward IOC requires a single tick-phase
        # equality at a positive clock time. Capital still funds Q=3.
        if env == fw.market_preset("Jump-prone") and mode == "taker":
            limit = 2*env.grid.lot
            mass = self.options["calendar_inventory"]
            if any(weight and abs(q) > limit for q, weight in mass.items()):
                raise ArithmeticError("unreachable third Jump-prone lot in a physical history")
            self.options["calendar_inventory"] = {q: w for q, w in mass.items() if abs(q) <= limit}
            self.options["inventory_extrema"] = limit
        return kernel

    def fit_pair(self, env, mode, policy, *, physical_batch=None):
        records = self.load_histories(env, mode, policy, physical_batch)
        coarse, bounds = fw.measured_cycles(env, records, self.capital, calibrate=self.match_exposure())
        self.bounds.update(bounds)
        return coarse, self.fitted(env, mode, policy, records, physical_batch)

    def experiment(self):
        env = self.env
        # Set the test arguments before generating a path. This single-book
        # volatility scale does not replace realized variation on Common.
        incidence = sum(p*env.informed_chance(k) for k, p in env.size_law)
        hazard = 2*env.hit_intercept*math.exp(env.kappa*env.half_spread)*incidence
        v = env.sigma**2 + env.news_rate*env.news_move**2 + hazard*env.informed_move**2
        unit = env.grid.lot * max(env.half_spread, math.sqrt(env.decision*v))

        def trial(horizon, seed, paths):
            scale = unit*math.sqrt(horizon/env.decision)
            return dict(initial=0, starting_state="fresh flat P1 before delivery, no orders or prior volume",
                        horizon_seconds=horizon, seed=seed, paths=paths,
                        cash_unit="settlement currency", tilt_unit="1/settlement currency",
                        tilts=tuple(x/scale for x in (-.15, -.075, .075, .15)))

        if self.inactive:
            return dict(kind="finite", model=fw.InactivePerpetualAccount(env.decision),
                        states=(0,), initial=0, capital=self.capital, profile_options=self.options,
                        trial=trial(4*env.decision, 60700001, 128))
        return self.projection_experiment(trial(env.funding_period, 60300001, 24),
                                          trial(12*env.decision, 60400001, 256),
                                          trial(env.funding_period, 60500001, 24))


def evaluate_inventory_case(job):
    mode, name, task = job
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, cached_supplement(env, mode, policy)
    case = OpportunityProfile(env, mode, policy)
    value = case.profile(catalogue_only=task == "headline")
    if task == "core":
        value = fw.core_cells(case.kernel, value)
    return mode, name, value


def grid_claim():
    """Verify the gains and all marginal values by solving the signed balance equations."""
    import numpy as np

    @lru_cache(None)
    def check(cap, reach):
        grid = InventoryPrices(cap, Fraction(reach))
        states = range(-cap, cap+1)
        # Recover both executable depths from the stored reservation pairs.
        # Pin h(0)=0 by using its column for the unknown gain per visit.
        A = np.zeros((len(states), len(states)))
        b = np.zeros(len(states))
        for i, q in enumerate(states):
            width, shift = grid.widths[i]
            for e in (1, -1):
                if q+e not in states:
                    continue
                depth = 2*(width-e*shift)
                hit = (1 if depth == 1 else float(grid.p))/2
                A[i, i] += hit
                A[i, i+e] -= hit
                b[i] += hit*float(depth)
        A[:, cap] = 1.
        h = np.linalg.solve(A, b)
        gain, h[cap] = h[cap], 0.
        # A check against a fixed policy alone would miss a wrong switch.
        for i, q in enumerate(states):
            best = 0.
            for e in (-1, 1):
                if q+e in states:
                    v = h[i+e]-h[i]
                    best += max(0., 1+v, float(grid.p)*(2+v))/2
            if abs(best-gain) > 1.e-11:
                raise ArithmeticError("signed Bellman improvement is still possible")
        return (grid.gain, *grid.opportunity), (gain, *(-np.diff(h[cap:])))

    def item(point, index):
        return check(point["cap"], point["reach"])[index][point["component"]]

    points = [dict(cap=q, reach=str(Fraction(1, 3)+Fraction(i, 240)), component=k)
              for q in range(2, 17) for i in range(17) for k in range(q+1)]
    return dict(formula=lambda x: item(x, 0), reference=lambda x: item(x, 1), points=points)


def visit_moments(mode, reach, dislocation, followup, jump, cost):
    """Fold the signed price service by reflection. Return μ, c₂, Sharpe and RMS.

    Near and far each have three *unconditional* raw moments (hit mass,
    paid cash and cash squared) on being the customer's side. A failed
    posted order still pays its submission charge.
    """
    p, d, r, c = map(Fraction, (reach, dislocation, followup, cost))
    ticket = 0 if mode == "taker" else c
    near, far = [], []
    for k in (0, 1, 2):
        center = 0 if mode == "taker" else 1-d
        shifted = d*r*4**k if mode == "maker" else d*(Fraction(23, 8)+ticket-c)**k
        near.append(center+shifted)
        far.append(center*p*2**k+shifted)
    F, a, _ = near
    H, b, _ = far
    ratio = H/F
    weights = 1, 2, 2, 2*ratio
    normalizer = sum(weights)
    mean = ((4+ratio)*a+b-(10+2*ratio)*ticket)/normalizer
    # Differences of the centered Poisson solution between adjacent absolute balances.
    u = (mean-a+2*ticket)/F
    v = 2*(a/2-ticket-mean)/F
    correction = (u, 3*u, v)
    variance = 0
    for i, mass in enumerate(weights):
        debit = mean+(2-int(i == 3))*ticket
        moment = debit**2+i*i*jump**2
        for side in (-1, 1):
            if i == 3 and side == 1:
                continue
            diff = correction[i] if not i or side == 1 else -correction[i-1]
            hit, first, second = far if i*side == 2 else near
            moment += (second+2*(diff-debit)*first+diff*(diff-2*debit)*hit)/2
        variance += mass*moment/normalizer
    rms = math.sqrt((10+18*ratio)/normalizer)
    return mean, variance, float(mean)/math.sqrt(variance), rms


def frontier_claim():
    """Compare the four-state variance identity with the seven signed FIFO states."""
    @lru_cache(None)
    def measured(mode, reach, dislocation, followup, jump, cost):
        kernel = fw.inventory_price_service(policy, mode, reach, dislocation, followup, jump, cost)
        mu, variance = kernel.cumulants(2)
        return mu, variance, mu/math.sqrt(variance), kernel.inventory_stats()["rms"]

    def get(fn, point):
        k = point.pop("metric")
        return fn(**point)[k]

    points = [dict(mode=m, reach=p, dislocation=d, followup=r, jump=j, cost=c, metric=i)
              for m in fw.MODE_NAMES for p, d, r, j, c in (
                  (.375, .5, .5, 2, .125), (.375, .5, 1., 2, .125), (.375, .5, .5, 2, .5),
                  (.375, .5, 0., 2, .5), (.35, .125, .25, 1, .0625), (.4, .875, .75, 3, .25))
              for i in range(4)]
    return dict(formula=lambda x: get(visit_moments, x), reference=lambda x: get(measured, x), points=points)


def price_calendar_minimum(terminal):
    """Exact lower bound over 4⁸ price calendars with discretionary withdrawal.

    The terminal vector gives costs at absolute holdings 0..3. Keep signed
    states here because bid and ask commitments may differ. One backward
    step multiplies the common denominator by 2 × 5 × 100 (side, reach,
    payment). At the cap, an impossible ticket is equivalent to withdrawal.
    """
    denominator = math.lcm(*(z.denominator for z in terminal))
    initial = tuple(int(denominator*terminal[abs(i)]) for i in range(-3, 4))

    def sides(value, e):
        near, far = [], []
        for i, v in enumerate(value):
            idle = 500*v
            if 0 <= i+e < 7:
                next_value = value[i+e]
                near.append(min(idle, 450*next_value))
                far.append(min(idle, 300*v+162*next_value))
            else:
                near.append(idle)
                far.append(idle)
        return near, far

    def visit(value, left):
        if not left:
            return value[3]
        buys, sells = sides(value, 1), sides(value, -1)
        return min(visit(tuple(a+b for a, b in zip(u, v)), left-1) for u in buys for v in sells)

    return Fraction(visit(initial, 8), denominator*1000**8)


def service_risk(terminal, select, reaches):
    """Bound the four reflected exponential costs of eight centered visits."""
    t = Fraction(9, 10)
    a, b, c, d = terminal
    for _ in range(8):
        outward = select((1-p)*c+p*t*t*d for p in reaches)
        a, b, c, d = t*b, t*(a+c)/2, (t*b+outward)/2, (t*c+d)/2
    return a


def risk_claim():
    """Compare exact backward costs with powers of the signed FIFO tilt."""
    import numpy as np
    t = Fraction(9, 10)
    ends = (Fraction(1, 3), Fraction(2, 5))

    def terminal(j):
        return tuple((t**(i*j)+t**(-i*j))/2 for i in range(4))

    @lru_cache(None)
    def kernel(mode, p):
        return fw.inventory_price_service(policy, mode, p, 0, 0, 0, 0)

    def formula(point):
        j, case = point["jump"], point["reach"]
        costs = terminal(j)
        if case == "calendar":
            tangent = tuple(1+i*i*(costs[1]-1) for i in range(4))
            lower = price_calendar_minimum(tangent)
            upper = service_risk(costs, max, ends)
            if lower-upper <= Fraction(1568, 10**7):
                raise ArithmeticError("uniform calendar gap lost")
            return lower
        return service_risk(costs, max, [Fraction(case)])

    def reference(point):
        j, case = point["jump"], point["reach"]
        if case == "calendar":
            # Witness attaining the minimum at these tangent endpoints.
            # The all-near offer fills on either allowed side for one tick.
            x = (float(t)**j+float(t)**-j)/2
            value = 1.+np.arange(-3, 4)**2*(x-1.)
            for _ in range(8):
                left = np.r_[value[0], .9*value[:-1]]
                right = np.r_[.9*value[1:], value[-1]]
                value = (np.minimum(left, value)+np.minimum(right, value))/2
            return value[3]
        k = kernel(point["mode"], Fraction(case))
        cash = np.linalg.matrix_power(k.matrix(math.log(float(t))), 8)
        return cash[3] @ np.cosh(j*math.log(float(t))*k.inventory)

    points = [dict(reach=p, mode=m, jump=j) for p in ("1/3", "3/8", "2/5")
              for m in ("maker", "mixed") for j in range(5)]
    points.extend(dict(reach="calendar", jump=j) for j in (0, 2, 3))
    return dict(formula=formula, reference=reference, points=points)


def timing_cases():
    cases = {mode: [] for mode in fw.MODE_NAMES}
    for name in ("Common", "Slow block", "Rebate venue"):
        env = fw.market_preset(name)
        now = 20*env.decision
        source = now-env.observation_delay
        mark = env.capital_mark+env.half_spread
        account = fw.PrivateAccountImage(source, 500., False, False, 0, 0., 0.,
                                         env.trading_fee("maker"), env.trading_fee("taker"),
                                         None, env.max_messages, now+env.message_window)
        views = []
        for sign in (-1, 0, 1):
            touch = env.outside_book(mark, sign*env.dislocation, 1)
            image = fw.MarketImage(source, touch, None, None, env.capital_mark, mark,
                                   ((touch.bid, touch.bid_lots),), ((touch.ask, touch.ask_lots),),
                                   (), account=account)
            for q in range(-DEFAULT.cap, DEFAULT.cap+1):
                views.append(fw.PathObservation(now, image, env.grid.shares(q), (), (), (), ()))
        outward = views[-2]
        expiry = env.effect_at(now)+env.decision
        for owner in (account._replace(stopped=True), account._replace(message_slots=0),
                      account._replace(message_slots=1),
                      account._replace(tier_eligible=True, fee_until=expiry, maker_fee=fw.Fee(-env.grid.tick)),
                      account._replace(tier_eligible=True, fee_until=expiry+env.decision,
                                       maker_fee=fw.Fee(-env.grid.tick))):
            views.append(outward._replace(image=image._replace(account=owner)))
        views.extend((outward._replace(image=image._replace(perp_mark=None)),
                      outward._replace(orders=(fw.KnownOrder(1, now-env.decision, None, 1, "pending"),)),
                      outward._replace(image=image._replace(own_displayed=((1, 1, touch.bid, 1),))), None))

        def record(state, market, role):
            cases[role].append((state, market))
            return policy(state, market, role)

        for mode in cases:
            cases[mode].extend((fw.PortfolioObservation(now, {"P1": v}, (), (), None), env) for v in views)
            fw.perpetual_path_call(env, mode, record, 24*env.decision, 60800001)
    return cases


def order_claim():
    """Use direct tick inequalities, including exact IOC ties, on both sides of the cap."""
    from dataclasses import replace

    def formula(x):
        i, side, mode = x["position"], x["side"], x["mode"]
        if i*side == 3:
            return 0
        depth = 1+int(i*side == 2)
        # Express the opposing price as a signed number of ticks below
        # the mark on buys and above it on sells. A tie qualifies.
        level = x["level"]
        can_take = level >= depth+x["fee"]
        if mode == "taker" and not can_take:
            return 0
        lots = min(3-i*side, x["clip"])
        if mode != "maker" and can_take:
            return -lots*(depth+x["fee"])
        return lots*max(math.ceil(depth+x["maker_fee"]), level+1)

    def reference(x):
        env = replace(fw._inventory_service_market(), maker_fee=x["maker_fee"], taker_fee=x["fee"])
        side, level = x["side"], x["level"]
        touch = fw.Touch(90, 100-level, 6, 6) if side == 1 else fw.Touch(100+level, 110, 6, 6)
        state = fw.BookObservation(x["position"], touch, 100., env.decision)
        for intent in policy(state, env, x["mode"], clip=x["clip"]):
            if intent.side == side:
                order = fw.mode_order(x["mode"], side, intent.reservation, intent.size, touch, env.grid,
                                      env.trading_fee("maker"), env.trading_fee("taker"))
                sign = -1 if order.kind == "ioc" else 1
                return sign*order.lots*side*(100-order.limit)
        return 0

    points = [dict(position=i, side=e, level=k, clip=n, mode=m, fee=f, maker_fee=g)
              for i in range(-3, 4) for e in (-1, 1) for k in range(5)
              for n in (1, 2, 6, 7) for m in fw.MODE_NAMES for f, g in ((0., -.125), (1., .125))]
    return dict(formula=formula, reference=reference, points=points)


def shock_claim():
    """Payment-law interpolation against fresh FIFO kernels away from the three knots."""
    @lru_cache(None)
    def values(mode, jump):
        return fw.inventory_price_service(policy, mode, Fraction(3, 8), .5, .5, jump, .125).cumulants()

    def formula(point):
        mode = point["mode"]
        k = point["order"]-1
        x = point["jump"]**2
        a, b, d = (values(mode, j)[k] for j in range(3))
        if k == 0:
            return a
        return a+(b-a)*x+(d-4*b+3*a)*x*(x-1)/12*(k == 3)

    def reference(point):
        return values(point["mode"], point["jump"])[point["order"]-1]

    points = [dict(mode=m, jump=j, order=k) for m in fw.MODE_NAMES
              for j in (3, 4, 8) for k in range(1, 5)]
    return dict(formula=formula, reference=reference, points=points)


def fee_claim():
    """Resolve adjacent binary charges even when ordinary summation gives a false tie."""
    def cost_at(mode, d, r, offset):
        if mode == "taker":
            limit = Fraction(23, 8)
        else:
            F = 1-d+d*r if mode == "maker" else 1
            H = (1-d)*Fraction(3, 8)+(d*r if mode == "maker" else d)
            displaced = 4*d*r if mode == "maker" else d*Fraction(23, 8)
            gross = (4+H/F)*(1-d+displaced)+(1-d)*Fraction(3, 4)+displaced
            limit = gross/(10+2*H/F)
        if offset:
            return Fraction(math.nextafter(float(limit), math.copysign(math.inf, offset)))
        return limit

    def point_values(point):
        mode = point["mode"]
        d, r = Fraction(point["dislocation"]), Fraction(point["followup"])
        return mode, d, r, cost_at(mode, d, r, point["offset"])

    def formula(point):
        mode, d, r, c = point_values(point)
        return visit_moments(mode, Fraction(3, 8), d, r, 2, c)[0]

    def reference(point):
        mode, d, r, c = point_values(point)
        return fw.inventory_price_service(policy, mode, Fraction(3, 8), d, r, 2, c).cumulants(1)[0]

    points = [dict(mode=m, dislocation=d, followup=r, offset=s) for m in fw.MODE_NAMES
              for d, r in ((.125, .25), (.5, .5), (.875, 1.)) for s in (-1, 0, 1)]
    return dict(formula=formula, reference=reference, points=points)


def capacity_claim():
    """First stationary size increment with prices held fixed, including missed tickets."""
    def formula(x):
        mode, p, c = x["mode"], Fraction(x["reach"]), Fraction(x["cost"])
        if mode == "maker":
            return 0
        if mode == "taker":
            return Fraction(207, 224)+3*c/56
        return (9928+4301*p+391*p*p+32*c*(40+5*p-5*p*p))/(32*(6+p)*(56+15*p))

    def reference(x):
        import numpy as np
        means = []
        for n in (1, 2):
            k = fw.inventory_price_service(partial(policy, clip=n), x["mode"],
                                           Fraction(x["reach"]), .5, .5, 2, Fraction(x["cost"]))
            if n == 2 and x["mode"] == "taker":
                # The long-run mean uses only odd holdings. From flat,
                # repeated displacements hit a wall almost surely.
                k = k._closed_subkernel(np.flatnonzero(k.inventory % 2))
            means.append(k.cumulants(1)[0])
        return means[1]-means[0]

    points = [dict(mode=m, reach=p, cost=c) for m in fw.MODE_NAMES
              for p in ("1/3", "3/8", "2/5") for c in (0., .125, 1.5)]
    return dict(formula=formula, reference=reference, points=points)


def profile_definitions():
    """The eight markets use actual P1 orders. The signed limits use the visit law of §6."""
    result = {}
    for mode in fw.MODE_NAMES:
        index = fw.MODE_NAMES.index(mode)
        def choose(maker, taker, mixed):
            return (maker, taker, mixed)[index]

        bill = choose("67/37", "3/7", "91/51")
        threshold = choose("99/134", "23/8", "2789/2912")
        skew = choose("−2.708209", "−12.501276", "−3.676151")
        excess = choose("11.155265", "17.392857", "6.576761")
        rows = {
            "Edge rate": ("μ=Λ′(0), the sum of paid channel rates. In §6, "
                          "μ=((4+u)a+b−(10+2u)ℓ)/(5+2u).",
                          f"At the visit baseline except ticket price, μ=({bill})(c*−c), c*={threshold}. "
                          "Signed Θ(|c−c*|), positive below c*.", "numeric"),
            "Sources of edge": ("Signed fill z at P earns z(m−P)+z(S−m)−|z|f. Add zΔS at a simultaneous "
                                "shock, q₋ΔS on old shares, funding, rewards and all submission charges.",
                                f"Visits pay positive gross Θ(wz₀ times filled lots/s) and −({bill})c in tickets. "
                                "Direct fee −Θ(f times shares/s) for f>0, reversed on rebate, mean mark change zero. "
                                "Physical informed fills lose Θ(j_I times informed shares/s). Signed funding scales as "
                                "Θ(|q|P₀|F(b)|) per cutoff. "+
                                ("No maker rewards." if mode == "taker" else
                                 "Common rewards are positive in proportion to the earned pool share."), "numeric"),
            "Variance rate": ("c₂=Λ″(0). In §8 the corrected payment variance plus J² E[i²] includes serial dependence.",
                              "At fixed visit probabilities, +Θ(J²) as J grows. Coefficient (10+18u)/(5+2u).", "numeric"),
            "Sharpe rate": ("μ/√c₂ where c₂>0. Compare signed rates before squaring.",
                            "Sign μ and magnitude Θ(|μ|/J) on the large-shock ray. Undefined for constant wealth.", "numeric"),
            "Signed skew time": ("T₃=c₃|c₃|/c₂³, cₖ=Λ⁽ᵏ⁾(0). In §8, c₃ is affine in J².",
                                 f"At p=3/8, d=r=1/2, c=1/8, −Θ(J⁻²) seconds, J²T₃ → {skew} to displayed precision.", "numeric"),
            "Kurtosis time": ("T₄=c₄/c₂². In §8, c₄ is quadratic in J².",
                              f"At p=3/8, d=r=1/2, c=1/8, +Θ(1) seconds, T₄ → {excess} to displayed precision.", "numeric"),
            "Terminal loss exponent": ("ι=−min_{θ≤0}Λ(θ) for regular accessible loss. Strict loss is impossible on an idle account.",
                                       "At positive fixed μ and large J, ι ~ μ²/(2J² E[i²]), +Θ(J⁻²). Negative drift gives zero.", "numeric"),
            "Drawdown exponent": ("Λ(−R*)=0 at the regular positive root for a buffer breach. Monitor fitted step endpoints.",
                                  "Positive fixed μ gives R* ~ 2μ/(J² E[i²]), +Θ(J⁻²) for large J. Negative drift gives zero.", "numeric"),
            "Tail class": ("Support of fixed-date cash and domain of its transform. Both active tails admit all finite tilts.",
                           "At a day or month, −log Pr(±Y_T>xwz₀)=+Θ_T(x log x) on active presets. "
                           "Calm taker and fixed-horizon FIFO visits have bounded gains.", "exact"),
            "Inventory": ("Residence law πᵢ on signed lots, RMS=z₀√Σi²πᵢ, bound Qz₀ or tighter. "
                          "Fitted relaxation −H_F/log|r₂| on the reachable operating cycle.",
                          "Visit RMS=z₀√((10+18u)/(5+2u)), +Θ(z₀). "
                          + ("F=1 and relaxation is +Θ(1) visits uniformly in u∈[1/3,1]." if mode == "mixed" else
                             "At fixed attainable H/F, relaxation is +Θ(1/F) visits as F↓0. Flat throughout means no decay mode."), "numeric"),
            "Capital": ("C=m_init P₀ Q z₀, committed even if the last outward limit cannot cross.",
                        "+Θ(Q) at fixed lot, notional and margin. Operating credit covers further variation.", "exact"),
            "Capacity": ("Change the clip n alone. At n=1, L/R elasticities are 1 and (μ₂−μ₁)/μ₁ for μ₁≠0. "
                         "Compare every integer marginal through 2Q.",
                         choose("On the visit law the first lot exhausts passive demand. All later increments vanish.",
                                "Visit increments 2, 3 and 6 are +Θ(1+c), 4 and 5 are positive constants, then zero.",
                                "Visit increments 2 through 6 are +Θ(1+c), then zero.")+
                         " On P1, n≥2Q yields identical orders.", "numeric"),
            "Latency class": ("Supremum of decision intervals Δ with μ(Δ)>0 at fixed venue and transit clocks. "
                              "Supported grid points give lower bounds.",
                              "Dilating every physical clock by k at fixed per-event law gives μ′(kΔ)=μ(Δ)/k. "
                              "A positive finite last crossing then scales as +Θ(k) seconds.", "numeric"),
            "Time per event": ("Update signed fills or look up one pair and test at most two eligible sides.",
                               "+Θ(1) operations for bounded-precision ticks and a fixed ticket count.", "exact"),
            "Memory": ("2Q+1 signed price pairs, Q marginal values and constant live account state.",
                       "+Θ(Q) words including the table. +Θ(1) additional live words.", "exact"),
            "Offline cost": ("For first wide index m, evaluate m(Q−1) affine updates and at most mQ consistency tests.",
                             "+Θ(mQ) rational operations through the accepted switch, O(Q²) worst case. "
                             "No market simulation during preparation.", "exact"),
        }
        for label, clock in (("Decision", "Δ"), ("Relaxation", "τ_rel")):
            rows[label+"-horizon convexity"] = (
                f"At h={clock}, let y=ΔW, x=ΔS. Residualize x and x² on the remaining columns of (1,x,x²) "
                "to give r₁,r₂. β=Cov(y,r₁)/Var(r₁), Γ=2Cov(y,r₂)/Var(r₂) when identified.",
                "With nondegenerate fixed standardized price shape and residual correlations ρₖ, signs follow ρₖ. "
                "Magnitudes Θ(|ρ₁| SD(y)/SD(x)) and Θ(|ρ₂| SD(y)/Var(x)). Constant wealth gives zero where identified.", "numeric")
        for label, days in (("One-day", 1), ("Thirty-day", 30)):
            rows[label+" ROI"] = (
                f"T={days}×86400 s. Use derivatives of log[e₀ᵀ∏Mⱼ(θ/C)1] and invert the same fixed-start law "
                "for strict loss, five lower quantiles and signed bottom 5% mean.",
                "At positive visit edge and large T, mean +Θ(μT/C), SD +Θ(√(c₂T)/C), skew ~sgn(T₃)√(|T₃|/T), "
                "excess ~T₄/T for nonzero coefficients. Q01, Q05 and ES05 lie Θ(SD) below mean, "
                "Q95 and Q99 Θ(SD) above, median within o(SD). Regular loss probability exp(−ιT+o(T)). "
                "Negative drift sends it to one.", "numeric")
        interventions = {
            "Volatility": ("Brownian σ", "Predictable spot gains have zero mean. Brownian variance rate +Θ(σ² E[q²])."),
            "Toxicity": ("informed move j_I", "At fixed executions, new-share loss is −Θ(j_I times informed shares/s)."),
            "Flow": ("arrival intercept", "Fixed positive per-share margin g contributes +Θ(gz₀ times executed lots/s)."),
            "Fee": ("s with both fees shifted by (s−1)f_T",
                    "Within an unchanged execution region the direct slope is −f_T times paid shares/s. "
                    "At an eligibility change compare both sides and equality."),
            "Interval": ("Δ alone with expiry one decision after effect",
                         "A common dilation of the visit clock gives elasticity −1. Moving only decisions can change eligibility.")
        }
        for key, (axis, scale) in interventions.items():
            rows[key+" sensitivity"] = (
                "Vary "+axis+". Estimate x∂ₓμ/μ by paired ±⅛ and ±¼ secants. Report supported sign changes.",
                scale+" Occupancy and selection can reverse total slopes. At a smooth simple zero x*>0, "
                "elasticity ~x/(x−x*), magnitude Θ(x*/|x−x*|).", "numeric")
        result[mode] = rows
    return result


def verification_cases():
    evaluations = {mode: {
        name: dict(OpportunityProfile(env, mode, policy).experiment(), supplement=supplemental_cells)
        for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    claims = dict(switch=grid_claim(), orders=order_claim(), frontier=frontier_claim(),
                  ticket=fee_claim(), shock=shock_claim(), calendar=risk_claim(),
                  capacity=capacity_claim())
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), prepare=partial(InventoryPrices, cap=16), claims=claims)


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_inventory_case, profile_definitions)
