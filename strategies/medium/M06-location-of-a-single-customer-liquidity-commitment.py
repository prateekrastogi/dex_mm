"""M06. Allocate one two-sided spot service interval to one funded location."""

from fractions import Fraction
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from strategies.framework import profile as fw

BOOKS = ("A1", "A2")


def valuations(midpoints, displacement):
    """Same-location midpoint forecasts three reversion half-lives after publication."""
    center = sum(midpoints)/2
    return tuple(center + max(-displacement, min(x-center, displacement))/8 for x in midpoints)


def current_statement(view, env):
    """A publication may be the latest delivered but still predate a confirmed fill."""
    source = view.image.source
    step = fw._decimal(env.decision)
    slot = fw._mesh_index(view.time, step)
    if slot is None or slot < 1:
        return False
    # Timers round each absolute mesh date, including the previous one.
    prior = float((slot-1)*step)
    if fw._delivery_time(source, env) <= prior:
        return False
    return isinstance(view.notices, tuple) and all(
        isinstance(n, fw.OrderNotice) and fw._reported_number(n.source)
        and 0 <= n.source <= source and (n.source < source or source > prior)
        for n in view.notices)


def score_ticket(env, venue, leg, side, value, midpoint, mode, reach, now, adverse):
    """Forecast one paid ticket. Charge on submission even when the trade misses."""
    image, _, inventory, expiry, maker = leg
    if abs(inventory+side) > 1:
        return None
    grid = env.grid
    taker = image.account.taker_fee
    reservation = value-side*fw._band_number(env.half_spread)/8
    order = fw.mode_order(mode, side, reservation, grid.lot, image.touch, grid, maker, taker)
    if order is None:
        return None
    if order.kind == "ioc":
        execution = image.touch.ask if side == 1 else image.touch.bid
        depth = image.touch.ask_lots if side == 1 else image.touch.bid_lots
        # Forecast availability under isolated shocks large enough to exhaust this touch.
        elapsed = env.effect_at(now, venue)-image.source
        erase, _ = env.reached_lots(1, depth-1)
        chance = math.exp(-env.touch_rate*elapsed*erase)
        role, adjustment = taker, 0
    else:
        execution = order.limit
        if reach is None:
            price = fw._band_number(grid.price_origin)+execution*fw._band_number(grid.tick)
            distance = max(-env.half_spread, float(side*(midpoint-price)))
            chance = -math.expm1(-env.decision*env.rate_at(1, distance, 0.))
        else:
            chance = reach[venue-1]
        role, adjustment = maker, adverse

    base, step = grid._all_in_grid(side, role)
    margin = side*(value-base-step*execution)-adjustment
    ticket = env.message_cost("new", venue)
    score = fw._band_number(chance)*fw._band_number(grid.lot)*margin-fw._band_number(ticket)
    if score <= 0:
        return None
    limit = grid.price(order.limit)
    cost = side*fw._posted_cash(grid.lot*limit)+fw._posted_cash(grid.lot*role.at(limit))
    hold = fw._posted_cash(ticket)+max(0, cost)
    intent = fw.QuoteIntent(side, reservation, grid.lot, good_through=expiry)
    return score, hold, order.limit, fw.RoutedIntent(BOOKS[venue-1], intent)


def policy(state, env, mode, *, reach=None, service_steps=2):
    """Open one service per window. Only a local trade can restore the principal."""
    if mode not in fw.MODE_NAMES:
        raise ValueError("unknown execution mode")
    if not fw._count(service_steps):
        raise ValueError("service length must be positive")
    if reach is not None and (not isinstance(reach, tuple) or len(reach) != 2
                             or not all(fw._band_input(x) and 0 <= x <= 1 for x in reach)):
        raise ValueError("expected two passive reach probabilities")
    if (not isinstance(state, fw.PortfolioObservation) or not fw._reported_number(state.time)
            or state.time < 0 or not fw._reported_number(env.decision) or env.decision < .001):
        return ()
    slot = fw._mesh_index(state.time, fw._decimal(env.decision))
    if slot is None or slot < 1 or (slot-1) % int(service_steps):
        return ()
    legs = fw.funded_pair_views(state, env, require_slots=False)
    if (legs is None or not all(current_statement(state.decision_book(b), env) for b in BOOKS)
            or not all(fw._reported_number(x) and x >= 0 for x in
                       (env.dislocation, env.reversion, env.hit_intercept, env.informed_move, env.kappa))
            or (env.dislocation and not env.reversion)):
        return ()

    mids = tuple(Fraction(leg[0].touch.midpoint(env.grid, exact=True)) for leg in legs)
    fair = valuations(mids, fw._band_number(env.dislocation))
    adverse = env.adverse_move_per_fill(exact=True)
    best, result = 0, ()
    for venue, (leg, value, mid) in enumerate(zip(legs, fair, mids), 1):
        if legs[2-venue][2]:
            continue
        account = leg[0].account
        quota = env.max_messages if state.time >= account.message_reset else account.message_slots
        slots = min(quota, env.max_orders)
        if not slots:
            continue
        cash = fw._posted_cash(account.spot_cash.free)
        pair = []
        for side in (1, -1):
            ticket = score_ticket(env, venue, leg, side, value, mid, mode, reach, state.time, adverse)
            if ticket is not None and ticket[1] <= cash:
                pair.append(ticket)
                if ticket[0] > best:
                    best, result = ticket[0], (ticket[3],)
        if (len(pair) == 2 and slots >= 2 and pair[0][2] < pair[1][2]
                and pair[0][1]+pair[1][1] <= cash and pair[0][0]+pair[1][0] > best):
            best, result = pair[0][0]+pair[1][0], (pair[0][3], pair[1][3])
    return result


def intervention_panel(env, mode, algorithm):
    return fw.FundedPairInterventions(env, mode, algorithm, lambda n: algorithm,
                                      base_lots=1, ceiling=1, seed=77500000, fee_cutoff=None)


def supplemental_cells(env, mode, algorithm, profile):
    cells = intervention_panel(env, mode, algorithm).run()
    cells.update({"Time per event": "2 statements, ≤4 priced sides, ≤6 subsets",
                  "Memory": "2 balances, 2 stocks, ≤8 levels, 2 tickets",
                  "Offline cost": "2 reach laws, 0 numerical solves"})
    return cells


def projection(env, mode, algorithm):
    return fw.FundedPairProjection(env, mode, algorithm, seed=77100001,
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


def timing_cases():
    cases = {mode: [] for mode in fw.MODE_NAMES}

    def record(state, env, mode):
        cases[mode].append((state, env))
        return policy(state, env, mode)

    for mode in cases:
        for env in fw.profile_markets().values():
            fw.portfolio_path(env, mode, record, 36*env.decision, 77400001,
                              **fw.funded_pair_options(env, BOOKS))
    return cases


def claims():
    """Reconstruct the paid gains separately from the analytic moments."""

    def forecast(x):
        return valuations((x["one"], x["two"]), x["cap"])[0]

    def conditional_mid(x):
        spread = (x["one"]-x["two"])/2
        displacement = math.copysign(min(abs(spread), x["cap"]), spread)
        unbiased = x["one"]-spread
        # Under the two-state displacement law the sign is unchanged with
        # probability 9/16 after three half-lives, reversed with 7/16.
        return (9*(unbiased+displacement)+7*(unbiased-displacement))/16

    def selection(x):
        r = x["paired"]
        if x["kind"] == "mean":
            return (7.25*r-.75)/2
        one = (1-r)*math.exp(1/32)+r*math.exp(-7/16)
        two = (1-r)*math.exp(1/16)+r*math.exp(-3/8)
        return (one+two)/2 if x["kind"] == "loss" else (1-two)/2

    def service(x):
        avg = 0.
        for site in (1,2):
            for hit in (0,1):
                ticket = site/8
                gain = hit*(102-ticket-98-ticket)-2*ticket
                mass = (x["paired"] if hit else 1-x["paired"])/2
                cost = math.exp(-gain/8)
                if x["kind"] == "mean":
                    avg += mass*gain
                elif x["kind"] == "loss":
                    avg += mass*cost
                elif site == 2:
                    avg += mass*(1-cost)
        return avg

    def cycle(x):
        m, u, g = x["tariff"]
        r, q = x["r"], x["q"]
        passive, active = x["mode"] != "taker", x["mode"] != "maker"
        a = passive*2*(2-m)
        b = -6*active
        mean = passive*(2*(2-m)+2*(2-2*m)-8*g)+active*2*(9-u-g)+a*r+2*b*q
        if x["order"] == 1:
            return mean
        def contribution(z, p):
            c = p*(1-p)
            return (z*z*c, z**3*c*(1-2*p), z**4*c*(1-6*c))[x["order"]-2]
        return contribution(a, r)+2*contribution(b, q)

    def branches(x):
        m, u, g = map(Fraction, x["tariff"])
        r, q = map(lambda v: Fraction(str(v)), (x["r"], x["q"]))
        rows = []
        for mask in range(8):
            cash = Fraction(0)
            prob = Fraction(1)
            for j,p in enumerate((r,q,q)):
                prob *= p if mask & (1 << j) else 1-p
            if x["mode"] != "taker":
                for venue,hit in ((1,1),(1,mask & 1),(2,1)):
                    cash += hit*(102-venue*m-98-venue*m)-2*venue*g
            if x["mode"] != "maker":
                cash += (103 if mask & 4 else 109)-(97 if mask & 2 else 91)-2*(u+g)
            rows.append((prob,cash))
        mean = sum(p*y for p,y in rows)
        def moment(n):
            return sum(p*(y-mean)**n for p,y in rows)
        return (mean,moment(2),moment(3),moment(4)-3*moment(2)**2)[x["order"]-1]

    return {
        "forecast": dict(formula=forecast, reference=conditional_mid,
            points=[dict(one=100+s, two=100-s, cap=c) for s in (-13,-2,0,2,13) for c in (0,4,13)]),
        "selection": dict(formula=selection, reference=service,
            points=[dict(paired=r,kind=k) for r in (.30,.34,.38) for k in ("mean","loss","gain")]),
        "cycle": dict(formula=cycle, reference=branches,
            points=[dict(tariff=fees,mode=mode,r=r,q=q,order=n)
                    for fees in ((1/8,1/4,1/8),(1/16,1/8,1/16),(1/8,3/8,1/16))
                    for mode in fw.MODE_NAMES for r,q in ((.95,.5),(.5,.01),(.5,.05),(.5,.25))
                    for n in range(1,5)])
    }


def profile_definitions():
    tables = {}
    for mode, loads, role in (
            ("maker", "(2(2−m), 0, 0)", "One site posts. Misses pay the ticket."),
            ("taker", "(0, 6, 6)", "IOC only. No maker reward or new-lot informed loss."),
            ("mixed", "(2(2−m), 6, 6)", "Crossing and resting can share a site.")):
        rows = fw.funded_pair_rows(
            mode, role, lost="Cycle loss −Θ(z₀τ Σdᵢpᵢ/H).", rare="Rare missed pairs or worse touches",
            interval="At fixed quote and λ, passive reach 1−exp(−λΔ) is +Θ(λΔ) for λΔ small.")
        rows.update({
            "Edge rate": ("μ=Λ′(0). Five services give z₀τ U/H with debits d="+loads+".",
                          "Fixed tariff, U>0, +Θ(z₀τ/H). Else sign the paid channel sum.", "numeric"),
            "Time per event": ("Test ≤2 sites × 3 nonempty subsets, compare against skipping.",
                               "+Θ(1) at fixed precision and bounded book prefix.", "exact"),
            "Memory": ("Keep two dated wallet and depth reports, two commitments at one site.",
                       "+Θ(1) words for the fixed lot and depth caps.", "exact"),
            "Offline cost": ("Set the service calendar, two reach inputs and both tariffs.",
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
