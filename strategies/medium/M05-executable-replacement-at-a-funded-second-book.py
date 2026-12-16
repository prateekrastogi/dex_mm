"""M05. One local lot priced against a funded replacement on another book."""

from fractions import Fraction
import math
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw

BOOKS = ("A1", "A2")


def clean_leg(state, env, venue):
    """Read a current unencumbered statement. Never mark a spot wallet from private equity."""
    view = state.decision_book(BOOKS[venue-1])
    image = fw.new_cohort_image(view, env)
    if (image is None or not fw.current_mesh_image(image.source, view.time, env)
            or not fw._reported_number(view.inventory) or image.touch.bid >= image.touch.ask):
        return None
    account = image.account
    wallet = account.spot_cash
    if (not isinstance(wallet, fw.SpotCashImage)
            or not all(fw._reported_number(x) for x in wallet)
            or wallet.source != image.source or wallet.reserved != 0
            or wallet.free != wallet.balance or wallet.free < 0
            or (not account.message_slots and view.time < account.message_reset)
            or not fw.fixed_share_fee(account.taker_fee, env.trading_fee("taker", venue).per_share)
            or (account.tier_eligible and
                (venue != 1 or not fw._reported_number(account.previous_maker_units)
                 or account.previous_maker_units < 0))
            or (not account.tier_eligible and account.fee_until is not None)
            or not fw.fixed_share_fee(account.maker_fee, env.trading_fee(
                "maker", venue, account.previous_maker_units, account.tier_eligible).per_share)):
        return None
    levels = image.best_two_levels()
    if levels is None:
        return None
    deviation = (fw._band_number(view.inventory)-fw._band_number(env.size_benchmark))/fw._band_number(env.grid.lot)
    if deviation not in (-1, 0, 1):
        return None
    expiry = float(fw._band_number(env.effect_at(view.time, venue))+fw._band_number(env.decision))
    maker = account.maker_fee
    if account.tier_eligible and expiry >= account.fee_until:
        maker = env.trading_fee("maker", venue)
    return image, levels, int(deviation), expiry, maker


def replacement_discount(levels, delay, life, tick, half_spread):
    """Expected per-share shortfall when the touch or both observed prices disappear."""
    (first, depth), (next_price, _) = levels
    miss = delay/(delay + depth*life)
    return miss*(abs(first-next_price)*tick + miss*half_spread)


def policy(state, env, mode, *, life_slots=4):
    """Place one local order or work the confirmed residual, never both together."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if not fw._band_input(life_slots) or life_slots <= 0:
        raise ValueError("expected positive lifetime in publication intervals")
    grid = env.grid
    if (not isinstance(state, fw.PortfolioObservation) or state.pending_transfers
            or state.transfers or state.spot_quote is not None
            or grid.minimum_size > grid.lot or grid.minimum_notional
            or not env.max_orders or not env.max_messages or env.passive_priority is not None
            or not all(fw._reported_number(x) and x >= 0 for x in (
                env.observation_delay, env.effect_delay, env.second_effect_delay,
                env.taker_fee, env.new_cost, env.decision, env.size_benchmark, env.half_spread))
            or env.size_benchmark < grid.lot or fw._band_number(env.size_benchmark) % fw._band_number(grid.lot)
            or not grid.can_report_lots(grid.lot_count(env.size_benchmark)+1)
            or env.decision < .001 or env.half_spread <= 0
            or not fw._reported_number(env.maker_fee) or env.maker_fee > env.taker_fee):
        return ()
    local, remote = clean_leg(state, env, 1), clean_leg(state, env, 2)
    if local is None or remote is None or local[0].source != remote[0].source:
        return ()
    lot = fw._band_number(grid.lot)
    q1, q2 = local[2], remote[2]
    imbalance = q1+q2
    if abs(imbalance) > 1:
        return ()
    fee1, fee2 = (fw._band_number(env.message_cost("new", i)) for i in (1, 2))

    def route(venue, side, limit):
        image, _, _, expiry, maker = local if venue == 1 else remote
        taker = image.account.taker_fee
        order = fw.mode_order(mode, side, limit, grid.lot, image.touch, grid, maker, taker)
        if order is None:
            return None
        touch = image.touch.bid if side == 1 else image.touch.ask
        if venue == 1 and side*(order.limit-touch) < 0:
            return None
        fee = maker if order.kind == "post_only" else taker
        price = grid.price(order.limit)
        debit = max(0, side*fw._posted_cash(grid.lot*price)+fw._posted_cash(grid.lot*fee.at(price)))
        if debit+fw._posted_cash(env.message_cost("new", venue)) > fw._posted_cash(image.account.spot_cash.free):
            return None
        return fw.RoutedIntent(BOOKS[venue-1], fw.QuoteIntent(side, limit, grid.lot, good_through=expiry))

    # An offset is a fresh order at the delivered executable bound, not a synthetic fill.
    def replacement(side, levels):
        base, step = grid._all_in_grid(-side, remote[0].account.taker_fee)
        return base+step*levels[0][0]

    if imbalance:
        levels = remote[1][0 if imbalance == 1 else 1]
        ticket = route(2, -imbalance, replacement(imbalance, levels))
        return (ticket,) if ticket else ()

    latest = float(fw._band_number(local[3])+fw._band_number(env.observation_delay)
                   +fw._band_number(env.decision))
    delay = fw._band_number(env.effect_at(latest, 2))-fw._band_number(remote[0].source)
    life = fw._band_number(life_slots)*fw._band_number(env.snapshot_interval)
    best = None
    for side, levels in zip((1, -1), remote[1]):
        if len(levels) < 2 or abs(q1+side) > 1 or abs(q2-side) > 1:
            continue
        exit_price = replacement(side, levels)
        allowance = replacement_discount(levels, delay, life, fw._band_number(grid.tick),
                                         fw._band_number(env.half_spread))
        # Set aside remote cash through the stressed second price and one more half-spread.
        stress = abs(levels[0][0]-levels[1][0])*fw._band_number(grid.tick)+fw._band_number(env.half_spread)
        if fee2+lot*max(0, -side*exit_price+stress) > fw._band_number(remote[0].account.spot_cash.free):
            continue
        reservation = exit_price-side*(allowance+(fee1+fee2)/lot)
        ticket = route(1, side, reservation)
        if ticket:
            base, step = grid._all_in_grid(side, local[4])
            joined = local[0].touch.bid if side == 1 else local[0].touch.ask
            score = side*(reservation-base-step*joined)
            if best is None or (score, side) > best[:2]:
                best = score, side, ticket
    return (best[2],) if best else ()


def intervention_panel(env, mode, algorithm):
    return fw.FundedPairInterventions(env, mode, algorithm, lambda n: algorithm,
                                      base_lots=1, ceiling=1, seed=75500000, fee_cutoff=None)


def supplemental_cells(env, mode, algorithm, profile):
    cells = intervention_panel(env, mode, algorithm).run()
    cells.update({"Time per event": "2 statements, ≤2 discounts, ≤2 order tests",
                  "Memory": "2 balances, 2 stocks, ≤8 levels, 1 ticket",
                  "Offline cost": "1 lifetime, 0 numerical solves"})
    return cells


class ReplacementProfile:
    """Numeric projection at complete fee dates. Retain both inventories and the endowment."""

    def __init__(self, env, mode, algorithm):
        self.env, self.mode, self.algorithm = env, mode, algorithm
        self.capital = 4*env.size_benchmark*env.capital_mark
        self.options = {}
        self.diagnostics = {}

    def fit(self, env, mode, algorithm):
        records = [fw.funded_pair_trace(env, mode, algorithm, 480*env.decision, s)
                   for s in range(75100001, 75100049)]
        return self.project(records)

    def project(self, records):
        env = self.env
        kernel, diagnostic = fw.funded_pair_grid(env, records)
        _, recurring = kernel.long_run_class()
        c = recurring.cumulants()
        radius = .23/math.sqrt(c[1]*kernel.block_seconds)
        derivatives = fw.check_cauchy_derivatives(recurring, (radius, 1.35*radius), nodes=32)
        np.testing.assert_allclose(derivatives, np.tile(c, (2, 1)), rtol=1e-6, atol=0.)
        diagnostic["contour_error"] = float(np.max(abs((np.asarray(derivatives)-c)/c)))
        coarse, auxiliary = fw.funded_pair_grid(env, records, stride=120)
        diagnostic["coarse"] = coarse.long_run_class()[1].cumulants()
        diagnostic["coarse_counts"] = auxiliary["row_counts"]
        self.diagnostics.update(diagnostic)
        time = {}
        increments = []
        for rows, occupancy in records:
            for (x, y), seconds in occupancy.items():
                position = x, y, x+y
                time[position] = time.get(position, 0.)+seconds
            increments.append(np.diff(rows[:, 3:5], axis=0))
        total = math.fsum(time.values())
        price, gain = np.vstack(increments).T
        decision_fit = fw.fit_convexity(fw.PathSample(gain, price, None))

        def regression(h):
            if h == env.decision:
                return decision_fit
            return fw.funded_pair_regression(env, self.mode, self.algorithm, h, 75200001)

        k, lot = env.size_benchmark, env.grid.lot
        tail = "exponential (all finite tilts)"
        self.options.update(inventory_extrema=(k+lot, k+lot, 2*k+lot),
                            calendar_inventory={q: v/total for q, v in time.items()},
                            convexity_at=regression, tail=dict(lower=tail, upper=tail,
                            basis="bounded exposure with repeatable signed informed jumps"),
                            roi_options={1: dict(max_fourier_bins=32768), 30: dict(max_fourier_bins=32768)})
        return kernel

    def experiment(self):
        env = self.env
        def initial(view):
            if (view["gain"] or any(view["inventory"][k] != env.size_benchmark
                                    or view["books"][k]["holds"] for k in BOOKS)):
                raise ValueError("expected two unencumbered endowed wallets")
            return 0
        scale = 2*env.size_benchmark*env.half_spread*math.sqrt(120)
        trial = dict(initial=0, starting_state="equal spot holdings and quote cash, no open orders",
                     horizon_seconds=120*env.decision, paths=48, seed=75300001,
                     cash_unit="settlement currency", tilt_unit="1/settlement currency",
                     tilts=tuple(t/scale for t in (-.06, -.03, .03, .06)))
        return dict(kind="projection", initial=0, capital=self.capital, fit=self.fit,
                    physical=dict(engine="portfolio", initial_phase=initial,
                                  options=fw.funded_pair_options(env, BOOKS)),
                    trial=trial, profile_options=self.options, supplement=supplemental_cells)


def evaluate_case(job):
    mode, name, task = job
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = ReplacementProfile(env, mode, policy)
    kernel = case.fit(env, mode, policy)
    profile = fw.policy_profile(kernel, env.decision, case.capital, initial=0,
                                catalogue_only=task == "headline", **case.options)
    return mode, name, fw.core_cells(kernel, profile) if task == "core" else profile


def claims():
    """Independently price each branch of both comparison laws."""
    def discount(z):
        levels = ((100,z["depth"]),(100-z["gap"],1))
        return replacement_discount(levels, z["delay"], z["life"], 1, z["width"])

    def first_event(z):
        rate = 1/(z["life"]*z["depth"])
        horizon = 1/z["delay"]
        end_first = horizon/(rate+horizon)
        return (1-end_first)*(end_first*z["gap"]+(1-end_first)*(z["gap"]+z["width"]))

    def appointment(z):
        r, p = z["r"], z["p"]
        if z["stat"] == "mean":
            return -(1-r)/8+r*(3.5+4.75*p)
        if z["stat"] == "loss":
            return (1-r)*math.exp(1/64)+r*(p*math.exp(-33/32)+(1-p)*math.exp(11/16))
        return r*((1-p)*(math.exp(-1/8)-math.exp(11/16))+p*(math.exp(-7/8)-math.exp(-33/32)))

    def accounts(z):
        result = 0
        for hit in (0, 1):
            for kept in (0, 1):
                weight = (z["r"] if hit else 1-z["r"])*(z["p"] if kept else 1-z["p"])
                first = -.125-hit*(96+.125)
                balance = first+hit*(-.25+kept*(105-.25))
                q = hit*(1-kept)
                gain = balance+100*q
                loss = math.exp((9*q*q-gain)/8)
                forced = first+hit*(-.25+(104 if kept else 98)-.5)
                comparison = math.exp(-forced/8)-loss
                result += weight*{"mean":gain, "loss":loss, "difference":comparison}[z["stat"]]
        return result

    def cycle(z):
        m,u,g = z["charges"]
        mode = z["mode"]
        clean,d,e = {
            "maker": (2*(5-3*m-4*g), 1+2*g, 0),
            "taker": (2*(6-3*u-3*g), 0, 1+4*g),
            "mixed": (2*(10-m-5*u-6*g), 1+4*g, 1+4*g),
        }[mode]
        p, a = z["passive"], z["active"]
        mean = clean-2*(d*p+e*a)
        var = 2*(d*d*p*(1-p)+e*e*a*(1-a))
        third = -2*(d**3*p*(1-p)*(1-2*p)+e**3*a*(1-a)*(1-2*a))
        fourth = 2*(d**4*p*(1-p)*(1-6*p*(1-p))+e**4*a*(1-a)*(1-6*a*(1-a)))
        return (mean, var, third, fourth)[z["n"]-1]

    def payments(z):
        m,u,g = map(Fraction, z["charges"])
        values = []
        for mask in range(16):
            cash,prob = Fraction(0),Fraction(1)
            for j in range(4):
                stale = bool(mask & (1 << j))
                p = Fraction(str(z["passive" if j<2 else "active"]))
                prob *= p if stale else 1-p
                if j<2 and z["mode"]=="taker":
                    continue
                cash -= g
                if j>=2 and z["mode"]=="maker":
                    continue
                cash += 2-m if j<2 else 4-u
                passive = z["mode"]=="maker"
                cash += (3-2*m if passive else 2-2*u)-int(stale)
                cash -= 2*g*(1+int(stale)*(1 if passive else 2))
            values.append((cash,prob))
        mu = sum(y*p for y,p in values)
        def centered(n):
            return sum(p*(y-mu)**n for y,p in values)
        n = z["n"]
        return (mu if n==1 else centered(n) if n<4 else centered(4)-3*centered(2)**2)

    return {
        "discount": dict(formula=discount, reference=first_event,
            points=[dict(depth=n, gap=a, delay=d, life=t, width=w)
                    for n in (1,4,8) for a in (1,3)
                    for d,t,w in ((1.75,.0625,8),(3.25,1,4),(48,64,1))]),
        "appointment": dict(formula=appointment, reference=accounts,
            points=[dict(r=r, p=p, stat=stat) for r in (.94,.95,.96) for p in (.96,.97,.98)
                    for stat in ("mean","loss","difference")]),
        "cycle": dict(formula=cycle, reference=payments,
            points=[dict(mode=mode, charges=s, passive=p, active=a, n=n)
                    for mode in fw.MODE_NAMES for s in ((1/16,1/8,1/16),(1/32,1/8,1/32),(1/16,3/16,1/16))
                    for p,a in ((.05,.5),(.5,.05),(.5,.5),(.1,.25),(.75,.875)) for n in range(1,5)])
    }


def timing_cases():
    cases = {mode: [] for mode in fw.MODE_NAMES}

    def record(state, env, mode):
        cases[mode].append((state, env))
        return policy(state, env, mode)

    for mode in cases:
        for env in fw.profile_markets().values():
            fw.portfolio_path(env, mode, record, 36*env.decision, 75400001,
                              **fw.funded_pair_options(env, BOOKS))
    return cases


def profile_definitions():
    tables = {}
    for mode, loads, role in (
            ("maker", "(1+2g, 0)", "Both legs wait. Include the cost of expired posts."),
            ("taker", "(0, 1+4g)", "Both legs cross. No maker credit or new-lot informed loss."),
            ("mixed", "(1+4g, 1+4g)", "Local orders may rest. All offsets cross.")):
        rows = {
            "Edge rate": ("μ=Λ′(0)=z₀τ U/H on the funded cycle. Stale losses d="+loads+".",
                          "For fixed charges, U>0 and μ=+Θ(z₀τ/H). On general books sign the sum of channels.", "numeric"),
            "Sources of edge": (
                "Signed fill v at P contributes v(m−P)+v(S−m)−|v|f+vΔS. "
                "Add (q₁+q₂)₋ΔS, paid rewards and all submission debits. "+role,
                "Execution ±Θ(distance × filled volume rate) per venue. Fee −Θ(f × volume), reversed for rebates. "
                "Messages −Θ(charge × submission rate), old marks signed by exposure. "
                "Stale excess loss −Θ(z₀τ Σdᵢpᵢ/H). No funding or transit."+
                ("" if mode=="taker" else " Informed loss −Θ(j_I × informed fill rate), reward +Θ(score share) at fixed pool."),
                "numeric"),
            "Variance rate": ("Λ″(0), (z₀τ)² V/H on cycles.",
                              "As pᵢ=aᵢε↓0, +Θ((z₀τ)² ε/H) at fixed positive aᵢ.", "numeric"),
            "Sharpe rate": ("μ/√c₂, cycle U/√(HV).",
                            "Sign of μ, +Θ((Hε)⁻¹ᐟ²) on cycles at small ε.", "numeric"),
            "Signed skew time": ("c₃|c₃|/c₂³, cycle H L₃|L₃|/V³.",
                                 "Rare staleness −Θ(H/ε). Sign changes with L₃.", "numeric"),
            "Kurtosis time": ("c₄/c₂², cycle H L₄/V².",
                              "Rare staleness +Θ(H/ε). Sign changes with L₄.", "numeric"),
            "Terminal loss exponent": ("ι=−min over θ≤0 of Λ(θ) on the regular branch.",
                                       "Infinite for positive bounded cycles. Near regular positive break-even +Θ(μ²/c₂). "
                                       "Zero for negative edge.", "numeric"),
            "Drawdown exponent": ("Positive solution of Λ(−R*)=0 on the regular branch.",
                                  "Infinite for bounded cycle drawdown. At a regular positive crossing +Θ(μ/c₂). "
                                  "Zero for negative edge.", "numeric"),
            "Tail class": ("Fixed-date physical support and exponential moments, retaining both endowments.",
                           "Both signs −log Pr(±Y_T>u w z₀)=+Θ_T(u log u) on presets. Bounded on the cycle.", "exact"),
            "Inventory": ("Time law of (q₁,q₂,q₁+q₂), componentwise √E q². Phase relaxation −B/log|λ₂|.",
                          "RMS and bounds +Θ(Kz₀) for K≥2, residual at most z₀. Slow phase +Θ(B/(1−|λ₂|)).", "numeric"),
            "Capital": ("Both wallets C=4Kz₀P₀, counting base and purchase cash once each.",
                        "+Θ(Kz₀P₀), including idle reserves.", "exact"),
            "Capacity": ("For request n lots clip to min(n,1). μ₀=0 by fair opening exposure, μₙ=μ₁ at n≥1.",
                         "First marginal sign μ₁ and Θ(|μ₁|), then exactly zero. Elasticities 1 and 0 if μ₁≠0.", "numeric"),
            "Latency class": ("sup{Δ: μ>0} holding external clocks fixed, with tested brackets.",
                              "Finite positive cutoff +Θ(t) under a t-fold dilation of all durations.", "numeric"),
            "Time per event": ("Read two reports and test two directions or one hedge.",
                               "+Θ(1) at fixed precision and bounded book prefix.", "exact"),
            "Memory": ("Two statement and ladder prefixes plus one commitment.",
                       "+Θ(1) words at fixed precision.", "exact"),
            "Offline cost": ("Initialize lifetime and two tariffs. No control solve.",
                             "+Θ(1) operations on the declared inputs.", "exact"),
        }
        for name,clock in (("Decision","Δ"),("Relaxation","−B/log|λ₂|")):
            rows[name+"-horizon convexity"] = (
                f"h={clock}, X=ΔS, Y=ΔW. Let rⱼ be Xʲ residualized on the other columns of (1,X,X²). "
                "β=Cov(Y,r₁)/Var(r₁), Γ=2Cov(Y,r₂)/Var(r₂).",
                "At fixed regular standardized shape, sign ρⱼ=Corr(Y,rⱼ), magnitude Θ(|ρⱼ| SD(Y)/SD(X)ʲ). "
                "Endowed shares add 2Kz₀ to β.", "numeric")
        for name,days in (("One-day",1),("Thirty-day",30)):
            rows[name+" ROI"] = (
                f"Local operating projection only (§8 wallet bounds). T={days}×86400 s. Differentiate log[e₀ᵀM(θ/C)^(T/B)1] for cumulants. Invert for strict "
                "loss, lower quantiles and bottom 5% mean with fractional boundary mass.",
                "Mixing, nonzero rates. Mean sign μ and Θ(T|μ|/C), SD +Θ(√(Tc₂)/C), skew ~sgn(c₃)√(|T₃|/T), "
                "excess ~T₄/T. Q01,Q05,ES05 below and Q95,Q99 above mean by Θ(SD), median within o(SD). "
                "Regular positive edge loss exp(−ιT+o(T)), negative edge loss →1.", "numeric")
        for name,axis,direct in (
                ("Volatility","Brownian scale","Variance contribution +Θ(σ² E(q₁+q₂)²), direct mean zero."),
                ("Toxicity","informed jump","Fixed executions lose Θ(j_I × informed passive volume rate) on new stock."),
                ("Flow","outside intensity","At a fixed cycle law, frequency multiplies edge with sign U."),
                ("Fee","taker scale with equal absolute maker shift at A1, double shifts at A2",
                 "Direct slope −Θ(f_T × weighted execution rate)."),
                ("Interval","decision spacing","Increasing forecast delay raises the discount, initially Θ(d/(Dℓ)) in gap units.")):
            rows[name+" sensitivity"] = (
                "Vary "+axis+". Use paired scale slopes at ±⅛ and ±¼ for xμ′/μ and sign brackets for zeros.",
                direct+" Repricing can change the sign. At smooth simple positive x*, elasticity ~x/(x−x*), Θ(x*/|x−x*|) in magnitude.",
                "numeric")
        tables[mode] = rows
    return tables


def verification_cases():
    evaluations = {mode: {name: ReplacementProfile(env, mode, policy).experiment()
                          for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_case, profile_definitions)
