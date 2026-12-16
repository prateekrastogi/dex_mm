"""M05. One local lot priced against a funded replacement on another book."""

from fractions import Fraction
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw

BOOKS = ("A1", "A2")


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
    legs = fw.funded_pair_views(state, env)
    if legs is None:
        return ()
    grid = env.grid
    local, remote = legs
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


def projection(env, mode, algorithm):
    return fw.FundedPairProjection(env, mode, algorithm, seed=75100001,
                                   supplement=supplemental_cells)


def evaluate_case(job):
    mode, name, task = job
    env = fw.market_preset(name)
    if task == "interventions":
        return mode, name, supplemental_cells(env, mode, policy, None)
    case = projection(env, mode, policy)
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
        rows = fw.funded_pair_rows(
            mode, role, lost="Stale excess loss −Θ(z₀τ Σdᵢpᵢ/H).", rare="Rare staleness",
            interval="Increasing forecast delay raises the discount, initially Θ(d/(Dℓ)) in gap units.")
        rows.update({
            "Edge rate": ("μ=Λ′(0)=z₀τ U/H on the funded cycle. Stale losses d="+loads+".",
                          "For fixed charges, U>0 and μ=+Θ(z₀τ/H). On general books sign the sum of channels.", "numeric"),
            "Time per event": ("Read two reports and test two directions or one hedge.",
                               "+Θ(1) at fixed precision and bounded book prefix.", "exact"),
            "Memory": ("Two statement and ladder prefixes plus one commitment.",
                       "+Θ(1) words at fixed precision.", "exact"),
            "Offline cost": ("Initialize lifetime and two tariffs. No control solve.",
                             "+Θ(1) operations on the declared inputs.", "exact"),
        })
        tables[mode] = rows
    return tables


def verification_cases():
    evaluations = {mode: {name: projection(env, mode, policy).experiment()
                          for name, env in fw.profile_markets().items()} for mode in fw.MODE_NAMES}
    return dict(definitions=profile_definitions(), evaluations=evaluations, unavailable={},
                timing=timing_cases(), claims=claims())


if __name__ == "__main__":
    fw.inventory_profile_cli(__doc__, evaluate_case, profile_definitions)
