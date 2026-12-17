"""Shared CLOB market modules, fixed-policy calculator and simulator.

See environment.md for market laws and metrics.md for definitions and units.
"""
import argparse
import math
import numpy as np
import sys
import time
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from decimal import Decimal, DecimalException, ROUND_CEILING, ROUND_FLOOR, localcontext
from fractions import Fraction
from functools import lru_cache
from heapq import heapify, heappop, heappush
from math import comb, erfc, exp, expm1, isfinite, log, pi, sqrt, ulp
from pathlib import Path
from statistics import NormalDist
from types import MappingProxyType
from typing import Callable, NamedTuple, Optional, Union


# Venue configuration, order matching and settlement


def _decimal(value):
    """Preserve the user's decimal grid, including nonzero origins."""
    return Decimal(str(value))


def _grid_scalar(value):
    """Use signed integer arithmetic and the published decimal of a short float."""
    if isinstance(value, np.timedelta64):
        raise ValueError("a duration cannot specify a grid unit")
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, (np.float16, np.float32)):
        return float(str(value))
    return value


def _add_units(quantity, change):
    """Apply a signed asset movement in the same decimal units on both ledgers."""
    return float(_decimal(quantity) + _decimal(change))


def _covers(available, required):
    # Bound rounding error in cash sums by floating-point precision in its own units.
    return available >= required or required-available <= 8*max(ulp(available), ulp(required))


def _posted_cash(value):
    """Exact value of a posted amount, including short NumPy scalars."""
    if isinstance(value,Fraction):
        return value
    return Fraction(value.item() if isinstance(value,np.generic) else value)


def _side(value):
    if value not in (1, -1):
        raise ValueError("side must be +1 (buy) or -1 (sell)")
    return value


def _integer(value):
    return isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.timedelta64))


def _count(value):
    if not _integer(value) or value < 0:
        raise ValueError("expected a nonnegative integer lot count")
    return int(value)


@dataclass(frozen=True)
class Fee:
    """Per-share cash charge plus a signed fraction of executed notional."""
    per_share: float = 0.0
    fraction: float = 0.0

    def __post_init__(self):
        if not isfinite(self.per_share) or not -1 < self.fraction < 1:
            raise ValueError("fee must give monotone all-in purchase and sale prices")

    def at(self, price):
        return self.per_share + self.fraction * price


@dataclass(frozen=True)
class Grid:
    tick: float
    lot: float = 1.0
    price_origin: float = 0.0
    minimum_size: float = 1.0
    minimum_notional: float = 0.0

    def __post_init__(self):
        for field in ("tick", "lot", "price_origin", "minimum_size", "minimum_notional"):
            value = _grid_scalar(getattr(self, field))
            if isinstance(value, (bool, np.bool_)) or not isfinite(value):
                raise ValueError(f"order grid requires finite numerical {field}")
            object.__setattr__(self, field, value)
        if self.tick <= 0 or self.lot <= 0 or min(self.minimum_size, self.minimum_notional) < 0:
            raise ValueError("invalid order grid")

    def price(self, tick_index):
        return float(_decimal(self.price_origin) + int(tick_index) * _decimal(self.tick))

    def units(self, lots):
        return self.shares(_count(lots))

    def shares(self, lots):
        """Signed position in shares. Order sizes still use nonnegative units()."""
        if not _integer(lots):
            raise ValueError("expected a signed integer lot count")
        exact = _decimal(self.lot) * int(lots)
        size = float(exact)
        if not isfinite(size) or _decimal(size) != exact:
            raise ValueError("lot quantity cannot round-trip through the share ledger")
        return size

    @property
    def cash_unit(self):
        """Cash gained by one lot on a one-tick price increase."""
        return float(_decimal(self.tick) * _decimal(self.lot))

    def in_ticks(self, distance):
        """Price difference or fee per share, without index rounding or origin."""
        return float(_decimal(distance) / _decimal(self.tick))

    def in_tick_lots(self, cash):
        return float(_decimal(cash) / (_decimal(self.tick) * _decimal(self.lot)))

    def can_report_lots(self, maximum):
        """Sufficient precision for every partial fill and signed holding through maximum."""
        step = _decimal(self.lot).normalize()
        peak = float(step * maximum)
        return isfinite(peak) and ulp(peak) < float(Decimal(1).scaleb(step.as_tuple().exponent))

    def can_report_half_ticks(self, bound):
        """Sufficient float precision through the largest absolute price on a visit."""
        half = (_decimal(self.tick)/2).normalize()
        return isfinite(float(bound)) and ulp(float(bound)) < float(Decimal(1).scaleb(half.as_tuple().exponent))

    def lot_count(self, size):
        return max(0, int((_decimal(size) / _decimal(self.lot)).to_integral_value(rounding=ROUND_FLOOR)))

    def price_index(self, price, rounding):
        relative = (_decimal(price) - _decimal(self.price_origin)) / _decimal(self.tick)
        if rounding == "nearest":
            # At a half tick choose the lower index, including at negative prices.
            return int((relative - Decimal("0.5")).to_integral_value(rounding=ROUND_CEILING))
        return int(relative.to_integral_value(rounding={"floor": ROUND_FLOOR, "ceil": ROUND_CEILING}[rounding]))

    def _all_in_grid(self, side, fee):
        """Key on the same decimal strings used in the fee comparison."""
        return self._fee_line(int(side), str(self.price_origin), str(self.tick),
                              str(fee.per_share), str(fee.fraction))

    @staticmethod
    @lru_cache(maxsize=256)
    def _fee_line(side, origin, tick, charge, fraction):
        slope = 1 + side * Fraction(fraction)
        return slope * Fraction(origin) + side * Fraction(charge), slope * Fraction(tick)

    def fee_bound(self, side, reservation, fee):
        side = _side(side)
        base, step = self._all_in_grid(side, fee)
        value = reservation if isinstance(reservation, Fraction) else Fraction(_decimal(reservation))
        index = (value - base) / step
        return math.floor(index) if side == 1 else math.ceil(index)

    def admits(self, lots, tick_index):
        if _count(lots) == 0:
            return False
        size = _decimal(self.lot) * lots
        price = _decimal(self.price_origin) + _decimal(self.tick) * tick_index
        return size >= _decimal(self.minimum_size) and (
            self.minimum_notional == 0 or size * price >= _decimal(self.minimum_notional)
        )


# Columns are decision seconds, u_s, u_g, nu, u_sigma, u_a, u_fM, u_fT,
# u_c, u_F, d_D/w, lambda_J*Delta, j_J/w, and matching clock.
PRESET_ROWS = {
    "Common":          (1, .0002, .25, .35, .40, .12, .08, .24, .05, .01, 2, .01, 2, "continuous"),
    "Calm small-tick": (.25, .0001, .05, .20, .10, .02, .04, .16, .02, 0, 1.5, 0, 0, "continuous"),
    "Large-tick":      (1, .0002, 1, .60, .22, .08, .03, .18, .04, 0, 2, 0, 0, "continuous"),
    "Toxic flow":      (.5, .0003, .25, .75, .65, 1.10, .05, .30, .04, 0, 2.5, .02, 2, "continuous"),
    "Jump-prone":      (2, .0003, .20, .30, .45, .30, .06, .20, .05, 0, 2, .12, 5, "continuous"),
    "Slow block":      (5, .0004, .50, .50, 1.20, .35, .10, .35, .30, 0, 3, .04, 3, "sequential batch"),
    "Rebate venue":    (1, .0002, .50, .80, .30, .18, -.18, .40, .10, 0, 2, .01, 2, "continuous"),
    "Funding carry":   (4, .0003, .25, .25, .40, .15, .04, .20, .06, .30, 2, .02, 2, "continuous"),
}


@dataclass(frozen=True)
class PassivePriority:
    """Specialized non-outcome perpetual, singleton ALO submissions, fixed token mark."""
    token_units: float
    token_mark: float
    rival_rate: int = 0
    window: float = .4

    def __post_init__(self):
        if (not np.isfinite([self.token_units,self.token_mark,self.window]).all() or
                self.token_units<0 or self.token_mark<=0 or self.window<=0):
            raise ValueError("invalid stake, conversion or priority window")
        if _count(self.rival_rate)>100_000_000:
            raise ValueError("priority fraction exceeds one")


class PriorityStake:
    def __init__(self, programme):
        self.terms=programme
        self.initial=self.units=programme.token_units
        self.pending={}

    def value(self):
        return self.units*self.terms.token_mark

    def reserve(self, identifier, order, grid):
        if not order.priority_rate:
            return True
        if identifier in self.pending:
            raise ValueError("duplicate priority-fee reservation")
        px=grid.price(order.limit)
        if px<=0:
            return False
        units=float(_decimal(px)*_decimal(grid.units(order.lots))*int(order.priority_rate)
                    /100_000_000/_decimal(self.terms.token_mark))
        if not _covers(self.units,sum(self.pending.values())+units):
            return False
        self.pending[identifier]=units
        return True

    def release(self, identifier):
        self.pending.pop(identifier,None)

    def charge(self, identifier):
        units=self.pending.pop(identifier)
        self.units=max(0.,_add_units(self.units,-units))
        return units*self.terms.token_mark

    def statement(self, now):
        return (now,self.units,sum(self.pending.values()),self.terms.token_mark)


@dataclass(frozen=True)
class MidpointCustomer:
    """One compulsory one-lot trade at each odd slot and a common mark revelation."""
    slot: float
    value_increments: tuple   # (currency/share, probability), relative to the pre-event legal mark

    def __post_init__(self):
        object.__setattr__(self,"value_increments",tuple((x,p) for x,p in self.value_increments))
        if not isfinite(self.slot) or self.slot<=0 or not self.value_increments:
            raise ValueError("positive customer slot and a nonempty private value law required")
        if any(not isfinite(x) or not 0<=p<=1 for x,p in self.value_increments):
            raise ValueError("invalid terminal value law")
        if abs(sum(p for x,p in self.value_increments)-1.)>1e-12:
            raise ValueError("value law must have unit mass")

    def side(self, grid, touch, mark, move, tie_side):
        value = _decimal(mark) + _decimal(move)
        midpoint = (_decimal(grid.price(touch.ask)) + _decimal(grid.price(touch.bid))) / 2
        if value == midpoint:
            return _side(tie_side)
        return 1 if value > midpoint else -1


@dataclass(frozen=True)
class RenewedMidpointCustomer(MidpointCustomer):
    """After each expiry rivals publish a fresh funded FIFO pair for the next round."""
    rival_quotes: tuple   # (bid offset, ask offset in ticks from floor(mark), probability)

    def __post_init__(self):
        super().__post_init__()
        quotes = tuple(tuple(row) for row in self.rival_quotes)
        if (not quotes or any(type(bid) is not int or type(ask) is not int or bid >= ask
                              or not 0 < prob <= 1 for bid,ask,prob in quotes)
                or abs(math.fsum(p for _,_,p in quotes)-1) > 1.e-12):
            raise ValueError("expected ordered rival ticks with a probability law")
        object.__setattr__(self, "rival_quotes", quotes)

    def touch(self,grid,mark,quote_index,depth):
        anchor = grid.price_index(mark,"floor")
        bid,ask,_ = self.rival_quotes[quote_index]
        return Touch(anchor+bid,anchor+ask,depth,depth)


@dataclass(frozen=True)
class WholeOrderCustomer:
    """Public low/high service class at each even slot; a possible protected FOK in the next."""
    slot: float
    lots: int
    side: int
    signed_limit_offset: float
    low_probability: float
    high_probability: float

    def __post_init__(self):
        _side(self.side)
        if not (_count(self.lots)>0 and isfinite(self.slot) and self.slot>0 and isfinite(self.signed_limit_offset)):
            raise ValueError("invalid whole-customer order")
        if not 0<=self.low_probability<=self.high_probability<=1:
            raise ValueError("invalid public low/high arrival chances")


@dataclass(frozen=True)
class ResponsiveCustomer:
    """Voluntary price-limited customer on a four-slot clock, with delayed revelation."""
    slot: float
    lots: int
    side: int
    low_offset: float
    high_offset: float
    accuracy: float
    revelation: float

    def __post_init__(self):
        _side(self.side)
        values=(self.slot,self.low_offset,self.high_offset,self.accuracy,self.revelation)
        if (not all(isfinite(x) for x in values) or self.slot<.001 or not _count(self.lots) or
                self.low_offset>=self.high_offset or not 0<=self.accuracy<=1 or self.revelation<0):
            raise ValueError("invalid responsive customer limits, slot, likelihood or revelation")


@dataclass(frozen=True)
class HedgeDepthRecovery:
    """All-or-nothing return of eligible swept outside depth on the spot A1 book."""
    interval: float
    probability: float

    def __post_init__(self):
        if not isfinite(self.interval) or self.interval<.001 or not 0<self.probability<=1:
            raise ValueError("recovery needs a legal sampling clock and probability in (0,1]")


@dataclass(frozen=True)
class PairedCustomer:
    """Inside four-slot cycles, opposite customers trade early or late."""
    slots = 4
    slot: float
    lots: int
    alignment: float
    persistence: float
    late_move: float

    def __post_init__(self):
        if not isfinite(self.slot) or self.slot<=0 or not _count(self.lots):
            raise ValueError("invalid paired-customer clock or size")
        if not .5<self.alignment<1 or not 0<=self.persistence<=1:
            raise ValueError("invalid paired-customer orientation law")
        if not isfinite(self.late_move) or self.late_move<=0:
            raise ValueError("late mark move must be positive and finite")


@dataclass(frozen=True)
class SweepRecoveryCustomer:
    """External depth depletion, optional early resolution, ordinary follow-on orders."""
    slots = 5
    slot: float
    pulse_lots: int
    follow_lots: int
    exit_lots: int
    recovery_probability: float
    continuation_move: float
    early_probability: float = 0.
    retention: float = 1.

    def __post_init__(self):
        if not isfinite(self.slot) or self.slot<=0 or not all(
                _count(x)>0 for x in (self.pulse_lots,self.follow_lots,self.exit_lots)):
            raise ValueError("invalid sweep-recovery clock or size")
        if not all(0<=p<=1 for p in (self.recovery_probability,self.early_probability,self.retention)):
            raise ValueError("invalid sweep-recovery probabilities or retained fraction")
        if not isfinite(self.continuation_move) or self.continuation_move<0:
            raise ValueError("invalid continuation move")


@dataclass(frozen=True)
class ContinuingCustomer:
    """Two earlier child orders, then one more order and a local quote response."""
    slots = 6
    slot: float
    first_lots: int
    second_lots: int
    continuation: float
    displacement: float

    def __post_init__(self):
        for name in ("slot", "continuation", "displacement"):
            x = getattr(self, name)
            if not _reported_number(x):
                raise ValueError("finite continuation inputs required")
            object.__setattr__(self, name, _grid_scalar(x))
        for name in ("first_lots", "second_lots"):
            object.__setattr__(self, name, _count(getattr(self, name)))
        if self.slot < .001:
            raise ValueError("slot must be at least one millisecond")
        if min(self.first_lots, self.second_lots) < 1:
            raise ValueError("both early orders need positive lot counts")
        if not 0 <= self.continuation <= 1 or self.displacement < 0:
            raise ValueError("invalid continuation probability or quote displacement")

    def buy_probability(self, signed_lots, *, exact=False):
        total = self.first_lots + self.second_lots
        rho = _band_number(self.continuation) if exact else self.continuation
        return (1 + rho * _grid_scalar(signed_lots) / total) / 2


class _ServiceClock:
    """Exact dated appointments shared by the scheduled FIFO services."""
    cutoff_quarters = 4

    def at(self, slot):
        return float(_decimal(self.slot)*_decimal(slot))

    def supports_visit(self, source, phase=0):
        """Can the timestamp representation distinguish this visit's quarter slots?"""
        step = _decimal(self.slot)/4
        origin = _decimal(source)-4*phase*step
        count = 4*self.slots
        if origin < 0:
            return False
        if step == int(step) and origin == int(origin) and origin+count*step <= 2**53:
            return True
        previous = -1.
        for k in range(count+1):
            when = origin+k*step
            stamp = float(when)
            if stamp <= previous or _decimal(stamp) != when:
                return False
            previous = stamp
        return True

    def in_window(self, source, now, env):
        """Use the feed and matcher timestamps, including equality at either boundary."""
        t = _decimal(source)
        delivery = float(t + _decimal(env.observation_delay))
        end = t + _decimal(self.slot)*self.cutoff_quarters/4
        return (0 <= float(t) < delivery <= now <= float(end - _decimal(env.effect_delay))
                and env.effect_at(now) <= float(end))

    def supports_lag(self, env, lag, phases, origin=0):
        """Reserve every callback with the same original lag, before risking a fill."""
        if (not _reported_number(lag) or lag < 0
                or _band_number(lag) + _band_number(env.effect_delay)
                > (self.cutoff_quarters-1)*_band_number(self.slot)/4):
            return False
        def at(k):
            return _add_units(origin, self.at(k)) if origin else self.at(k)
        return all(self.in_window(at(k), _add_units(at(k+.25), lag), env) for k in phases)

    def _check_clock(self, visits=1):
        if any(not self.supports_visit(self.at(i*self.slots)) for i in range(visits)):
            raise ValueError("calendar timestamps must preserve the quarter-slot grid")


@dataclass(frozen=True)
class ContinuationSession(ContinuingCustomer, _ServiceClock):
    """Two service windows around the follow-on. The second admits reductions only."""
    arrival: float
    exit_admission: float

    def __post_init__(self):
        super().__post_init__()
        for name in ("arrival", "exit_admission"):
            value = getattr(self, name)
            if not _reported_number(value):
                raise ValueError("finite service probabilities required")
            object.__setattr__(self, name, _grid_scalar(value))
        if not (0 <= self.arrival <= 1 and 0 < self.exit_admission <= 1):
            raise ValueError("invalid customer probability or exit admission")
        self._check_clock()


class ScheduledSweep(NamedTuple):
    """An anonymous completed external sweep on the named service calendar."""
    source: float
    taker_side: int
    lots: int


class _TimedCustomerFlow:
    def __init__(self,terms):
        self.terms=terms
        self.slots=terms.slots
        self.signed_lots=0
        self.orientation=0
        self.side=0
        self.late=False
        self.local_shift=0.
        self.unresolved=False

    @staticmethod
    def sweep(d,side,lots):
        # Take the actual contra queue once. A dealer can intercept part or all
        # of the incoming order before it removes any outside touch liquidity.
        outside=d.book.outside()
        mid=outside.midpoint(d.env.grid, exact=d.exact_mark)
        first=outside.ask if side==1 else outside.bid
        remaining=d.sweep_volume(side,lots,None,False,d.outer_execution(side,mid))
        if remaining:
            raise ArithmeticError("unprotected outside sweep could not complete")
        after=d.book.outside_best(-side)
        d.normalize_book()
        d.publish(ScheduledSweep(d.now,side,lots))
        d.record("scheduled_sweep",side,lots)
        return float((after-first)*_decimal(d.env.grid.tick))

    def step(self,d,index):
        if isinstance(self.terms,PairedCustomer):
            self.pair(d,index%self.slots)
        elif isinstance(self.terms,ContinuingCustomer):
            self.continued(d,index%self.slots)
        else:
            self.pulse(d,index%self.slots)

    def continued(self,d,phase):
        law = self.terms
        if phase == 0:
            self.signed_lots = 0
            self.local_shift = 0.
            self.restore_target(d)
        elif phase in (1, 2):
            side = 1 if d.customer_rng.random() < .5 else -1
            lots = law.first_lots if phase == 1 else law.second_lots
            self.sweep(d,side,lots)
            self.signed_lots += side * lots
        elif phase == 4:
            side = 1 if d.customer_rng.random() < law.buy_probability(self.signed_lots) else -1
            self.sweep(d,side,1)
            self.local_shift = side * law.displacement
            self.restore_target(d)

    def pair(self,d,phase):
        law=self.terms
        if phase==0:
            u=d.customer_rng.random()
            if self.orientation==0:
                self.orientation=1 if u<.5 else -1
            elif u>=law.persistence:
                self.orientation*=-1
            self.side=0
            self.late=False
        elif phase==1:
            # side is the dealer's signed exposure on the opening trade.
            self.side=1 if d.customer_rng.random()<.5 else -1
            self.sweep(d,-self.side,law.lots)
        elif phase==2:
            k=law.alignment if self.side==self.orientation else 1-law.alignment
            self.late=d.customer_rng.random()>=k
            self.pair_cutoff(d,self.side,not self.late,k)
        elif self.late:
            self.sweep(d,self.side,law.lots)

    def pair_cutoff(self,d,side,timely,k):
        """Sweep first on a timely arrival. Mark only the actual residual position."""
        before = d.account.quantity
        change = -side*self.terms.late_move
        if timely:
            self.sweep(d,side,self.terms.lots)
            # An exact rational k preserves whole-tick marks on a finite renewal grid.
            change = float(side*Fraction(str(self.terms.late_move))*(1-k)/k)
        d.sweep_mark_move(before,change)
        d.record("paired_mark",change)

    def resolve(self,d,*,good=None):
        if good is None:
            good=d.customer_rng.random()<self.terms.recovery_probability
        self.local_shift=0.
        self.unresolved=False
        # The common news is drawn independently of dealer orders. A more
        # aggressive dealer cannot manufacture a common move by moving its bid.
        if not good:
            d.sweep_mark_move(d.account.quantity,self.side*self.terms.continuation_move)
        self.restore_target(d)
        d.record("sweep_resolution",good)

    @staticmethod
    def restore_target(d):
        d.refresh_book()
        # A reference revision may use up its incoming size while crossing
        # stale interest. At resolution, outside suppliers submit one further
        # limit per deficient target side, still subject to price/time priority.
        target=d.project()
        for side,tick in ((1,target.bid),(-1,target.ask)):
            size=max(0,d.env.size_at_depth-d.book.external(side,tick))
            if size:
                mid=d.book.outside().midpoint(d.env.grid, exact=d.exact_mark)
                rest=d.sweep_volume(side,size,tick,False,d.outer_execution(side,mid))
                if rest:
                    d.book.join(side,tick,0,rest)
                    d.publish(PublicBookEvent(d.now,"add",side,tick,rest))

    def pulse(self,d,phase):
        law=self.terms
        if phase==1:
            self.side=1 if d.customer_rng.random()<.5 else -1
            self.local_shift=self.sweep(d,self.side,law.pulse_lots)
            self.unresolved=True
        elif phase==2:
            if d.customer_rng.random()<law.early_probability:
                self.resolve(d)
            elif law.retention!=1:
                self.local_shift*=law.retention
                d.refresh_book()
            self.sweep(d,self.side,law.follow_lots)
        elif phase==3 and self.unresolved:
            self.resolve(d)
        elif phase==4:
            self.sweep(d,-self.side,law.exit_lots)

    def evaluator_state(self):
        if isinstance(self.terms,ContinuingCustomer):
            return (self.signed_lots,self.local_shift)
        return (self.orientation,self.side,self.late,self.local_shift,self.unresolved)


class CustomerWindow(NamedTuple):
    """Public announcement, issued before the potential customer arrival."""
    announced: float
    match_time: float
    arrival_probability: float
    side: Optional[int] = None


@dataclass(frozen=True)
class TradeSignResponse:
    """First-order external trade signs and an innovation in the common mark."""
    persistence: float
    impact: float

    def __post_init__(self):
        if not -1 < self.persistence < 1 or not isfinite(self.impact) or self.impact <= 0:
            raise ValueError("sign persistence must be inside (-1,1) and price impact positive")


@dataclass(frozen=True)
class SignSession(TradeSignResponse):
    """One possible external trade per period, with independent opening displacement."""
    period: float
    arrival: float
    displaced: float
    far_ticks: int

    def __post_init__(self):
        super().__post_init__()
        if not isfinite(self.period) or self.period <= 0:
            raise ValueError("positive visit period required")
        if not (0 <= self.arrival <= 1 and 0 <= self.displaced <= 1):
            raise ValueError("arrival and displacement masses must be probabilities")
        if _count(self.far_ticks) <= 1:
            raise ValueError("far displacement must exceed one tick")
        object.__setattr__(self, "far_ticks", int(self.far_ticks))

    def innovation(self, side, last, multiple=1):
        return float(_count(multiple)*_decimal(self.impact)*(int(side)-_decimal(self.persistence)*int(last)))

    def displacements(self):
        x = self.displaced
        return ((1,(1-x)/2),(-1,(1-x)/2),(self.far_ticks,x/2),(-self.far_ticks,x/2))


@dataclass(frozen=True)
class VacancySession(_ServiceClock):
    """Renewal clock, cause of inside removal and subsequent protected demand."""
    period: float
    cancellation: float
    near: float
    arrival: float

    def __post_init__(self):
        if not isfinite(self.period) or self.period < .001:
            raise ValueError("a vacancy visit needs a legal decision interval")
        if not all(0 <= p <= 1 for p in (self.cancellation, self.near, self.arrival)):
            raise ValueError("vacancy probabilities must lie in [0,1]")

    slots = 1

    @property
    def slot(self):
        return self.period

    def openings(self):
        h, x = self.cancellation, self.near
        for cause, near, p in (("cancel",False,h*(1-x)), ("cancel",True,h*x),
                               ("trade",False,1-h)):
            if p:
                for side in (1,-1):
                    yield (side,cause,near), p/2


@dataclass(frozen=True)
class DisplayedSupplyResponse:
    """Acceptance of an outside placement as a function of visible same-side lots."""
    depth_scale_lots: int
    floor: float

    def __post_init__(self):
        if not _count(self.depth_scale_lots) or not 0<self.floor<=1:
            raise ValueError("supply response needs positive depth scale and floor at most one")

    def probability(self, shown_lots, *, exact=False):
        n=_count(shown_lots)
        d=int(self.depth_scale_lots)
        if exact:
            floor = _band_number(self.floor)
            return floor+(1-floor)*Fraction(d, d+n)
        return self.floor+(1-self.floor)*(d/(d+n))


@dataclass(frozen=True)
class AnchorSession(_ServiceClock):
    """Public level in price units, half excursion in ticks and probabilities per visit."""
    period: float
    center: float
    distance: int
    flip: float
    narrow: float
    arrival: float
    inclusion: float

    slots = 1

    @property
    def slot(self):
        return self.period

    def __post_init__(self):
        for name in ("period", "center", "flip", "narrow", "arrival", "inclusion"):
            value = getattr(self, name)
            if not _reported_number(value):
                raise ValueError("anchor parameters must be finite numbers")
            object.__setattr__(self, name, _grid_scalar(value))
        object.__setattr__(self, "distance", _count(self.distance))
        if self.period < .001:
            raise ValueError("finite anchor and legal update period required")
        if not self.distance or not 0 <= self.flip < .5:
            raise ValueError("use a positive tick excursion and nonnegative persistence")
        if not all(0 <= p <= 1 for p in (self.narrow,self.arrival,self.inclusion)):
            raise ValueError("anchor probabilities must lie in [0,1]")

    def widths(self):
        return ((1,self.narrow),(4,1-self.narrow))


@dataclass(frozen=True)
class Market:
    """Dimensional, immutable inputs. All rates use seconds."""
    name: str
    decision: float
    capital_mark: float
    half_spread: float
    grid: Grid
    size_benchmark: float
    hit_intercept: float
    kappa: float
    sigma: float
    informed_probability: float
    informed_move: float
    maker_fee: float
    taker_fee: float
    new_cost: float
    cancel_cost: float
    funding_period: float
    funding_base: float
    funding_slope: float
    funding_cap: float
    dislocation: float
    reversion: float
    signal_rate: float
    drift_amplitude: float
    news_rate: float
    news_move: float
    matching: str
    batch_interval: float
    observation_delay: float
    effect_delay: float
    snapshot_interval: float
    second_effect_delay: float
    transfer_mean: float
    reward_period: float
    liquidation_rate: float
    stress_switch_rate: float
    hawkes_decay_rate: float
    tier_period: float
    message_window: float
    max_messages: int = 16
    max_orders: int = 8
    initial_margin: float = .2
    maintenance_margin: float = .1
    size_law: tuple = ((1, .5), (2, .25), (4, .25))
    size_at_depth: int = 8
    depth_imbalance: int = 4
    correlation: float = .5
    hawkes_branching: float = .25
    shared_venue1_spot_quote: bool = True
    spot_bid_escrow_fraction: float = 1.
    informed_by_size: tuple = ()
    passive_priority: Optional[PassivePriority] = None
    customer_demand: object = None
    trade_sign_response: Optional[TradeSignResponse] = None
    hedge_depth_recovery: Optional[HedgeDepthRecovery] = None
    displayed_supply: Optional[DisplayedSupplyResponse] = None
    vacancy_session: Optional[VacancySession] = None
    anchor_session: Optional[AnchorSession] = None

    def __post_init__(self):
        # Normalize charges and flow inputs before signed arithmetic, probability sums
        # and caching. A short NumPy float and its binary64 expansion can
        # compare equal despite having different printed decimal values.
        for name in ("maker_fee", "taker_fee", "new_cost", "cancel_cost",
                     "size_benchmark", "half_spread", "kappa", "hit_intercept",
                     "informed_probability", "informed_move", "liquidation_rate", "stress_switch_rate"):
            object.__setattr__(self, name, _grid_scalar(getattr(self, name)))
        for name in ("max_messages", "max_orders"):
            object.__setattr__(self, name, _count(getattr(self, name)))
        for name in ("size_law", "informed_by_size"):
            law = tuple((_grid_scalar(k), _grid_scalar(p)) for k, p in getattr(self, name))
            object.__setattr__(self, name, law)
        if self.anchor_session is not None or isinstance(
                self.customer_demand, (ContinuationSession, _ScheduledFIFO)):
            # The clock, cash debits and probability masses must use the
            # same published decimals as the policy, also on replacement.
            for name in ("decision", "snapshot_interval", "message_window", "effect_delay",
                         "observation_delay", "informed_probability", "maker_fee", "taker_fee",
                         "new_cost", "half_spread", "capital_mark", "size_benchmark", "news_move", "kappa"):
                value = getattr(self, name)
                if (name in ("decision", "kappa") or name == "informed_probability" and
                        isinstance(self.customer_demand, _ScheduledFIFO)) and isinstance(value, Fraction):
                    continue
                if not _reported_number(value):
                    raise ValueError("scheduled market requires finite numerical inputs")
                object.__setattr__(self, name, _grid_scalar(value))
            object.__setattr__(self, "size_at_depth", _count(self.size_at_depth))
        if self.anchor_session is not None:
            if not isinstance(self.anchor_session,AnchorSession) or any((
                    self.vacancy_session, self.customer_demand, self.trade_sign_response,
                    self.passive_priority, self.hedge_depth_recovery, self.displayed_supply)):
                raise ValueError("use the anchored perpetual as a separate FIFO market")
        if self.vacancy_session is not None:
            if not isinstance(self.vacancy_session,VacancySession) or any((
                    self.customer_demand, self.trade_sign_response, self.passive_priority,
                    self.hedge_depth_recovery, self.displayed_supply)):
                raise ValueError("use the vacancy session as a separate FIFO market")
        if self.customer_demand is not None and not isinstance(self.customer_demand, (
                MidpointCustomer, WholeOrderCustomer, ResponsiveCustomer, PairedCustomer,
                SweepRecoveryCustomer, ContinuingCustomer, _ScheduledFIFO)):
            raise ValueError("unsupported scheduled customer law")
        if self.hedge_depth_recovery is not None and not isinstance(self.hedge_depth_recovery,HedgeDepthRecovery):
            raise ValueError("invalid hedge depth recovery contract")
        if self.trade_sign_response is not None:
            if not isinstance(self.trade_sign_response,TradeSignResponse):
                raise ValueError("use TradeSignResponse for the external sign law")
            if self.customer_demand is not None:
                raise ValueError("the trade-sign experiment uses a single ordinary customer stream")
        if self.displayed_supply is not None:
            if not isinstance(self.displayed_supply,DisplayedSupplyResponse):
                raise ValueError("use DisplayedSupplyResponse for outside placements")
            proposal_rate=2*self.touch_rate
            if not isfinite(proposal_rate) or self.displayed_supply.floor*proposal_rate<=0:
                raise ValueError("a responsive placement experiment needs a positive finite proposal rate")
        sizes = set()
        total = 0.
        for lots, probability in self.size_law:
            if (not _band_input(lots) or lots < 1 or int(lots) != lots
                    or not _band_input(probability) or not 0. <= probability <= 1.):
                raise ValueError("size law needs positive integer lot counts and probabilities")
            sizes.add(lots)
            total += probability
        if (abs(total-1.) > 1.e-12 or not _band_input(self.informed_probability)
                or not 0. <= self.informed_probability <= 1.):
            raise ValueError("invalid size mass or baseline informed probability")
        specified = set()
        for lots, chance in self.informed_by_size:
            if (_count(lots) not in sizes or lots in specified
                    or not _band_input(chance) or not 0. <= chance <= 1.):
                raise ValueError("conditional informed probabilities must identify distinct supported sizes")
            specified.add(lots)

    def informed_chance(self, incoming_lots):
        for lots, chance in self.informed_by_size:
            if incoming_lots == lots:
                return chance
        return self.informed_probability

    def reached_lots(self, live_lots, ahead_lots, *, exact=False):
        """Expected total and informed dealer lots per ordinary sweep of the opposite side."""
        live_lots, ahead_lots = _count(live_lots), _count(ahead_lots)
        volume = informed_volume = 0
        for incoming, probability in self.size_law:
            filled = min(live_lots, max(0, int(incoming)-ahead_lots))
            chance = self.informed_chance(incoming)
            if exact:
                probability, chance = _band_number(probability), _band_number(chance)
            weight = probability*int(filled)
            volume += weight
            informed_volume += weight*chance
        return volume, informed_volume

    def adverse_move_per_fill(self, live_lots=1, ahead_lots=0, *, exact=False):
        """Conditional mark per executed share. Use decimal ratios for sizing ties."""
        volume, informed_volume = self.reached_lots(live_lots, ahead_lots, exact=exact)
        move = Fraction(str(self.informed_move)) if exact else self.informed_move
        return move*informed_volume/volume if volume else None

    @property
    def touch_rate(self):
        return self.hit_intercept * exp(-self.kappa * self.half_spread)

    def reference_laws(self, catalogue_common=False):
        """Preset module switches and dimensional primitives for shared market builders."""
        if catalogue_common and self.name != "Common":
            raise ValueError("catalogue-wide Common uses the Common preset")
        return dict(
            use_public_drift=catalogue_common, couple_drift_to_depth=catalogue_common,
            use_activity=catalogue_common, use_volatility=catalogue_common,
            use_perpetual_forced_flow=catalogue_common, use_touch_queue=catalogue_common,
            use_venue1_rewards=catalogue_common, use_venue1_tiers=catalogue_common,
            dislocation_flip=self.reversion/2, dislocation_ou_vol=self.dislocation*sqrt(2*self.reversion),
            basis_amplitude=0. if isinstance(self.customer_demand, (RenewedMidpointCustomer,
                              ContinuationSession, PairedSession, TransmissionSession, FundingSession,
                              MarginSession, TierSession, PoolSession, QuotaSession, ExpirySession,
                              DepthSession, DisposalSession, RefillSession, SuffixSession, ReplacementSession,
                              DrawdownSession)) else self.half_spread,
            basis_flip=self.reversion/2,
            depth_flip=self.signal_rate, volatility_flip=self.signal_rate, activity_flip=self.signal_rate,
            volatility_scales=(.75,1.25), activity_scales=(.5,1.5),
            add_rate=2*self.touch_rate, cancel_rate=self.touch_rate, remove_rate=self.touch_rate,
            force_lots=4, shift_lag=1, lead_lag_slot=self.decision, lead_lag_correlation=.5,
            hawkes_baseline=(1-self.hawkes_branching)*self.hit_intercept*exp(self.kappa*self.half_spread),
        )

    def regimes(self,product="spot"):
        if product not in ("spot","perpetual"):
            raise ValueError("unknown product for regime numbers")
        w, h, p, z = self.half_spread, self.decision, self.capital_mark, self.grid.lot
        nu = self.touch_rate * h
        gross = 2 * self.touch_rate * z * w
        probability = -expm1(-nu)
        expected_news = self.news_rate*h
        displacement = self.dislocation
        adverse = self.adverse_move_per_fill()
        if product=="perpetual" and isinstance(self.customer_demand,PairedSession):
            law = self.customer_demand
            if h != law.at(law.slots):
                raise ValueError("paired numbers use a full service cycle")
            # One opening customer, equiprobable sides. Only the first two slots
            # have a displaced book. The paired cutoff move is separate from news.
            nu = probability = .5
            gross = 2*nu*z*w/h
            expected_news = .5 if self.news_move else 0.
            displacement *= sqrt(law.displacement_probability/2)
        if product=="perpetual" and isinstance(self.customer_demand,ContinuationSession):
            law = self.customer_demand
            if h != law.at(law.slots):
                raise ValueError("continuation numbers use a full service cycle")
            # A fresh front order on one specified side in the opening window.
            nu = probability = law.arrival*(1-self.informed_probability/2)
            gross = 2*nu*z*w/h
            expected_news = .5
            displacement = law.displacement/sqrt(3)
        if product=="perpetual" and self.anchor_session is not None:
            law = self.anchor_session
            if h != law.period:
                raise ValueError("anchored regime numbers use a complete visit")
            nu = probability = law.arrival/2
            gross = 2*nu*z*w/h
            expected_news = law.flip
        if product=="perpetual" and self.vacancy_session is not None:
            law = self.vacancy_session
            if h != law.period:
                raise ValueError("vacancy regime numbers use a complete visit")
            nu = probability = law.arrival/2
            gross = 2*nu*z*w/h
            expected_news = 1.
            displacement = self.grid.tick*sqrt(1+5.25*law.cancellation*law.near)
        if product=="perpetual" and self.trade_sign_response is not None:
            law = self.trade_sign_response
            adverse = law.impact*(1-law.persistence**2)
            if isinstance(law,SignSession):
                if h != law.period:
                    raise ValueError("scheduled regime numbers use one complete visit")
                nu = probability = law.arrival/2
                gross = 2*nu*z*w/h
                expected_news = 1.
                displacement = self.grid.tick*sqrt(1-law.displaced+law.displaced*law.far_ticks**2)
        move = (2*self.anchor_session.distance*self.grid.tick if product=="perpetual"
                and self.anchor_session is not None else self.news_move)
        if product=="perpetual" and isinstance(self.customer_demand,CapacitySession):
            law = self.customer_demand
            if h != law.at(6):
                raise ValueError("capacity numbers use the whole visit clock")
            nu = probability = .5
            gross = z*w/h
            expected_news = .5 if move else 0.
            adverse = (self.informed_probability-.5)*move
            displacement = law.distance*self.grid.tick
        if product=="perpetual" and isinstance(self.customer_demand,TurnoverSession):
            # Absolute opening dislocation is two or three ticks. A fresh
            # first-in-line lot faces one opening customer of equiprobable sign.
            nu = probability = .5
            gross = z*w/h
            expected_news = .5
            adverse = self.informed_probability*move/2
            displacement = sqrt(6.5)*self.grid.tick
        if product=="perpetual" and isinstance(self.customer_demand,RecoverySession):
            law = self.customer_demand
            if h != law.at(law.slots):
                raise ValueError("recovery numbers use a full service cycle")
            # One same-side customer in the opening window, each sign equally likely.
            nu = probability = .5
            gross = 2*nu*z*w/h
            expected_news = sum(p*self.informed_chance(n) for n,p in self.size_law)
            move = law.continuation_move
            adverse = expected_news*move
            displacement = (law.pulse_lots//self.size_at_depth)*self.grid.tick
        if product=="perpetual" and isinstance(self.customer_demand, (TransmissionSession, FundingSession)):
            law = self.customer_demand
            if h != law.at(law.slots):
                raise ValueError("scheduled numbers use a complete visit")
            nu = probability = float(law.contra) if isinstance(law, FundingSession) else .5
            gross = 2*nu*z*w/h
            expected_news = float(law.active)
            move = self.news_move
        if product=="perpetual" and isinstance(self.customer_demand, MarginSession):
            law = self.customer_demand
            if h != law.at(4):
                raise ValueError("margin numbers require a whole visit")
            nu = probability = float(law.contra)
            gross = 2*nu*z*w/h
            expected_news = float(law.active)
            move = self.news_move
            adverse = move*float(law.active*law.response)
            displacement = self.grid.tick*sqrt(4+5*float(law.far))
        if product == "spot" and isinstance(self.customer_demand, LocalPriceSession):
            law = self.customer_demand
            if h != law.at(law.slots):
                raise ValueError("local numbers require a full visit")
            nu = probability = float(7*law.activity/16)
            gross = 2*nu*z*w/h
            displacement = law.gap*self.grid.tick
            expected_news = 1. if self.news_move else 0.
            move, adverse = self.news_move, self.informed_move
        if product == "spot" and isinstance(self.customer_demand, SplitSession):
            law = self.customer_demand
            nu = probability = float(law.activity*law.offer/2)
            gross = 2*nu*z*w/h
            displacement = (law.premium+1)*self.grid.tick
            expected_news = 1. if self.news_move else 0.
            adverse = self.informed_move
        if product == "spot" and isinstance(self.customer_demand, DeliverySession):
            law = self.customer_demand
            nu = probability = float(law.activity/2)
            gross = 2*nu*z*w/h
            displacement = (law.premiums[0]+2)*self.grid.tick
            expected_news = 1. if self.news_move else 0.
            move, adverse = self.news_move, self.informed_move
        if product == "perpetual" and isinstance(self.customer_demand, DrawdownSession):
            law = self.customer_demand
            # Average per side per appointment, for an eligible passive single lot.
            nu = probability = float(law.arrival*(2*law.follow+1)/6)
            gross = 2*nu*z*w/h
            expected_news = 1. if self.news_move else 0.
            adverse = self.informed_move
            displacement = self.grid.tick*sqrt(6)
        return dict(u_s=w/p, u_g=self.grid.tick/(2*w), nu=nu, u_k=self.kappa*w,
                    u_sigma=self.sigma*sqrt(h)/w, u_a=adverse/w,
                    u_fM=self.maker_fee/w, u_fT=self.taker_fee/w,
                    u_c=(self.new_cost+self.cancel_cost)/(z*w*probability) if nu else None,
                    u_q=self.size_benchmark*self.sigma*sqrt(h)/(gross*h) if gross else None,
                    u_F=self.size_benchmark*p*self.funding_base/(self.funding_period*gross) if gross else None,
                    dislocation_half_spreads=displacement/w,
                    news_events_per_decision=expected_news, news_half_spreads=move/w)

    def _tariff_multiple(self, venue):
        return 1 if isinstance(self.customer_demand, DeliverySession) else venue

    def trading_fee(self, kind, venue=1, previous_maker_volume=0, tier_enabled=False):
        if venue not in (1, 2) or kind not in ("maker", "taker"):
            raise ValueError("unknown fee schedule")
        charge = self.maker_fee if kind == "maker" else self.taker_fee
        if kind == "maker" and venue == 1 and tier_enabled and previous_maker_volume >= 16*self.grid.lot:
            charge -= self.half_spread/8
        return Fee(charge * self._tariff_multiple(venue))

    def message_cost(self, kind, venue=1):
        if venue not in (1, 2) or kind not in ("new", "cancel"):
            raise ValueError("unknown message schedule")
        return self._tariff_multiple(venue) * (self.new_cost if kind == "new" else self.cancel_cost)

    def effect_at(self, submitted, venue=1):
        if venue not in (1, 2):
            raise ValueError("unknown venue")
        arrival = _decimal(submitted) + _decimal(self.effect_delay if venue == 1 else self.second_effect_delay)
        if self.batch_interval:
            block = _decimal(self.batch_interval)
            arrival = (arrival / block).to_integral_value(rounding=ROUND_CEILING) * block
        return float(arrival)

    def rate_at(self, side, outside_mid, limit_price, activity_scale=1.0):
        """Small-dealer passive quote reach, conditional on the outside midpoint."""
        distance = _side(side) * (outside_mid - limit_price)
        return activity_scale * self.hit_intercept * exp(-self.kappa * distance)

    def passive_marks(self, side, remaining_lots):
        """Conditional joint law (filled lots, synchronous reference shock, mass)."""
        side = _side(side)
        n = _count(remaining_lots)
        if not n:
            return ()
        outcomes = {}
        for u, p_size in self.size_law:
            informed = self.informed_chance(u)
            for shock, prob in ((0., 1-informed), (-side*self.informed_move, informed)):
                key = min(u, n), shock
                outcomes[key] = outcomes.get(key, 0.) + p_size*prob
        return tuple((z, d, p) for (z, d), p in outcomes.items() if p > 0)

    def funding_rate(self, observed_basis):
        base, slope, mark, cap = self.funding_base, self.funding_slope, self.capital_mark, self.funding_cap
        if isinstance(self.customer_demand, FundingSession):
            base, slope, mark, cap, observed_basis = map(_band_number, (base, slope, mark, cap, observed_basis))
        return max(-cap, min(cap, base + slope * observed_basis / mark))

    def funding_cash(self, held_units, observed_basis):
        units, mark = held_units, self.capital_mark
        if isinstance(self.customer_demand, FundingSession):
            units, mark = map(_band_number, (units, mark))
        return -units * mark * self.funding_rate(observed_basis)

    def reward(self, maker_volume, other_score=None):
        if other_score is None:
            other_score = 32*self.grid.lot
        if min(maker_volume, other_score) < 0:
            raise ValueError("scores must be nonnegative")
        total = maker_volume + other_score
        if isinstance(maker_volume, Fraction) and isinstance(other_score, Fraction):
            # Retain the grid of paid cash even for nonterminating shares.
            pool = 4*_band_number(self.grid.lot)*_band_number(self.half_spread)
            return pool*maker_volume/total if total else Fraction(0)
        pool = 4*self.grid.lot*self.half_spread
        return pool*maker_volume/total if total else 0.

    def route_cost(self, delivered):
        if delivered < 0:
            raise ValueError("negative delivery")
        return self.grid.lot*self.half_spread/8 + delivered*self.half_spread/16 if delivered else 0.

    def outside_book(self, mark, dislocation, depth_sign):
        width_ticks = round(2*self.half_spread/self.grid.tick)
        if abs(width_ticks*self.grid.tick - 2*self.half_spread) > 1.e-12*self.half_spread:
            raise ValueError("spread must contain an integer number of ticks")
        unrounded = _decimal(mark) + _decimal(dislocation) - _decimal(self.half_spread)
        bid = self.grid.price_index(unrounded, "nearest")
        tilt = self.depth_imbalance*_side(depth_sign)
        return Touch(bid, bid+width_ticks, self.size_at_depth+tilt, self.size_at_depth-tilt)


def market_preset(name):
    h, u_s, u_g, nu, u_sigma, u_a, u_m, u_t, u_c, u_f, d, lam, jump, matching = PRESET_ROWS[name]
    p, z, h_f = 1., 1., 3600.
    w = p*u_s
    # Build the decimal lattice before converting its step to a float.
    tick = float(2*_decimal(w)*_decimal(u_g))
    cost = u_c*z*w*(-expm1(-nu))/2
    gross = 2*nu*z*w/h
    f0 = u_f*h_f*gross/(3*z*p)
    return Market(name=name, decision=h, capital_mark=p, half_spread=w, grid=Grid(tick, z, minimum_size=z),
                  size_benchmark=3*z, hit_intercept=nu*exp(1.)/h, kappa=1./w,
                  sigma=w*u_sigma/sqrt(h), informed_probability=.25, informed_move=4*w*u_a,
                  maker_fee=w*u_m, taker_fee=w*u_t, new_cost=cost, cancel_cost=cost,
                  funding_period=h_f, funding_base=f0, funding_slope=1/8, funding_cap=2*abs(f0)+w/p,
                  dislocation=w*d, reversion=.5/h, signal_rate=.25/h, drift_amplitude=w/(4*h),
                  news_rate=lam/h, news_move=w*jump, matching=matching,
                  batch_interval=h if matching=="sequential batch" else 0.,
                  observation_delay=h/4, effect_delay=h/4, snapshot_interval=h/4, second_effect_delay=h/2,
                  transfer_mean=8*h, reward_period=60*h, liquidation_rate=1/(16*h),
                  stress_switch_rate=1/(8*h), hawkes_decay_rate=1/h, tier_period=60*h, message_window=h)


def profile_markets(additional_markets=None):
    """Fixed comparison presets followed by any explicitly declared mechanism experiments."""
    markets = {name: market_preset(name) for name in PRESET_ROWS}
    for name, env in (additional_markets or {}).items():
        if (not isinstance(env, Market) or not isinstance(name, str) or not name.strip()
                or name != env.name or name in markets):
            raise ValueError("an additional market needs a distinct name matching its Market definition")
        markets[name] = env
    return markets


@dataclass(frozen=True)
class Touch:
    bid: int
    ask: int
    bid_lots: int
    ask_lots: int

    def __post_init__(self):
        # Subtracting unsigned ticks or adding narrow lot counts can wrap.
        # Convert at the feed boundary, before any spread or size arithmetic.
        for name in ("bid", "ask", "bid_lots", "ask_lots"):
            value = getattr(self, name)
            if not _integer(value):
                raise ValueError("outside touch requires integer ticks and lots")
            if isinstance(value, np.integer):
                object.__setattr__(self, name, int(value))
        if self.bid >= self.ask or min(self.bid_lots, self.ask_lots) < 1:
            raise ValueError("outside touch must have positive depth and spread")

    def midpoint(self, grid, *, exact=False):
        if exact:
            return _decimal(grid.price_origin) + (self.bid+self.ask)*_decimal(grid.tick)/2
        return .5*(grid.price(self.bid)+grid.price(self.ask))

    def weighted_mid(self, grid):
        return (self.bid_lots*grid.price(self.ask)+self.ask_lots*grid.price(self.bid))/(self.bid_lots+self.ask_lots)

    def ladder(self, taker_side, max_lots, deeper_lots):
        """External slices in price priority, bounded by requested quantity."""
        side = _side(taker_side)
        needed = _count(max_lots)
        depth = self.ask_lots if side == 1 else self.bid_lots
        tick = self.ask if side == 1 else self.bid
        if _count(deeper_lots) == 0:
            raise ValueError("deeper ladder must supply positive depth")
        while needed > 0:
            yield tick, depth, False
            needed -= depth
            depth = deeper_lots
            tick += side


@dataclass(frozen=True)
class Instruction:
    side: int
    kind: str
    limit: int
    lots: int
    reduce_only: bool = False
    good_through: Optional[float] = None
    expiry_clock: str = "time"
    priority_rate: int = 0

    def __post_init__(self):
        _side(self.side)
        if (_count(self.priority_rate)>100_000_000 or
                self.priority_rate and (self.kind!="post_only" or self.reduce_only)):
            raise ValueError("paid passive priority requires an eligible non-reduce-only ALO")
        if self.kind not in ("post_only", "ioc") or not _count(self.lots):
            raise ValueError("unsupported or empty order")
        if not isinstance(self.limit, (int, np.integer)):
            raise ValueError("limit must be an integer tick index")
        if self.expiry_clock not in ("time","height"):
            raise ValueError("unknown expiry clock")
        if self.good_through is not None and (not isfinite(self.good_through) or self.good_through < 0):
            raise ValueError("invalid expiry boundary")
        if self.expiry_clock=="height" and self.good_through is not None and self.good_through!=int(self.good_through):
            raise ValueError("block-height expiry must be integral")

    def expired(self, time=None, height=None):
        if self.good_through is None:
            return False
        clock = time if self.expiry_clock == "time" else height
        if clock is None:
            raise ValueError("an expiry clock is required for this order")
        return clock > self.good_through


def public_touch(outside, live_limits):
    """Construct the displayed touch including live dealer volume at the best prices.

    live_limits holds (side, tick, remaining lots) after settling any crosses.
    Exclude in-flight/rejected orders. Keep outside for exogenous reach.
    """
    bids = {outside.bid: outside.bid_lots}
    asks = {outside.ask: outside.ask_lots}
    for side, tick, lots in live_limits:
        active = bids if _side(side)==1 else asks
        if _count(lots):
            active[tick] = active.get(tick,0)+lots
    bid, ask = max(bids), min(asks)
    return Touch(bid, ask, bids[bid], asks[ask])


def shifted_touch(outside, exhausted_side, remaining_outside, initial_depth):
    """One-level depletion shift. Key surviving outside depths by (side,tick).

    Store dealer orders and ranks by their original (side,tick) throughout the
    shift. Only a newly exposed outside level draws the initial depth.
    """
    shift = -_side(exhausted_side)
    bid, ask = outside.bid+shift, outside.ask+shift
    return Touch(bid, ask, remaining_outside.get((1,bid),initial_depth),
                 remaining_outside.get((-1,ask),initial_depth))


def mode_order(mode, side, reservation, size, book, grid, maker_fee, taker_fee, reduce_only=False,
               good_through=None, expiry_clock="time"):
    """Build one side of the mode branch using the snapshot available to the policy."""
    if mode not in ("maker", "taker", "mixed"):
        raise ValueError("unknown mode")
    side = _side(side)
    lots = grid.lot_count(size)
    contra = book.ask if side == 1 else book.bid
    taker_bound = grid.fee_bound(side, reservation, taker_fee)
    crossing = side*(taker_bound-contra) >= 0
    if mode != "maker" and crossing:
        kind, limit = "ioc", taker_bound
    elif mode == "taker":
        return None
    else:
        bound = grid.fee_bound(side, reservation, maker_fee)
        passive = contra-side
        kind = "post_only"
        limit = min(bound, passive) if side == 1 else max(bound, passive)
    if not grid.admits(lots, limit):
        return None
    return Instruction(side, kind, limit, lots, reduce_only, good_through, expiry_clock)


def match_at_effect(order, contra_slices, *, current_position_lots=0, time=None, height=None):
    """Return (external fills, resting lots) at the effective book, in price/rank order.

    Supply (tick, lots, own) slices, including any priority-blocking own depth.
    Crossing post-only rejects. At a self-match an IOC cancels its remainder.
    A reduce-only instruction is clipped to the current reducible quantity at effect.
    """
    if order.expired(time,height):
        return (), 0
    remaining = order.lots
    if order.reduce_only:
        remaining = min(remaining, max(0, -order.side*current_position_lots))
    if not remaining:
        return (), 0
    fills = []
    prior_tick = None
    for tick, lots, own in contra_slices:
        if not _count(lots):
            continue
        if prior_tick is not None and order.side*(tick-prior_tick) < 0:
            raise ValueError("contra depth is out of price priority")
        prior_tick = tick
        if order.side*(order.limit-tick) < 0:
            break
        if order.kind == "post_only":
            return (), 0
        if own:
            break
        take = min(remaining, lots)
        fills.append((tick, take))
        remaining -= take
        if not remaining:
            break
    return tuple(fills), remaining if order.kind == "post_only" else 0


def allocate_lots(sizes, incoming, allocation="fifo"):
    """Same price, sizes in arrival order, allocation in the same order."""
    sizes = tuple(_count(size) for size in sizes)
    total = sum(sizes)
    executed = min(_count(incoming), total)
    if allocation not in ("fifo", "pro_rata"):
        raise ValueError("unknown allocation")
    if not executed:
        return (0,)*len(sizes)
    if allocation == "fifo":
        fills = []
        remaining = executed
        for size in sizes:
            fill = min(size, remaining)
            fills.append(fill)
            remaining -= fill
    else:
        parts = [divmod(executed*size, total) for size in sizes]
        fills = [whole for whole, _ in parts]
        # Exact integer remainders, stable arrival order for ties.
        by_remainder = sorted(range(len(sizes)), key=lambda i: -parts[i][1])
        for i in by_remainder[:executed-sum(fills)]:
            fills[i] += 1
    return tuple(fills)


@dataclass(frozen=True)
class TaggedQueue:
    ahead: int
    own: int
    behind: int

    def __post_init__(self):
        for value in (self.ahead, self.own, self.behind):
            _count(value)

    def add_outside(self, lots):
        return TaggedQueue(self.ahead, self.own, self.behind + _count(lots))

    def consume(self, lots):
        filled = allocate_lots((self.ahead, self.own, self.behind), lots, "fifo")
        after = TaggedQueue(self.ahead-filled[0], self.own-filled[1], self.behind-filled[2])
        return after, filled[1], lots-sum(filled)

    def cancel_distribution(self, lots):
        """Uniform outside cancellation, without selecting our tagged order."""
        outside = self.ahead+self.behind
        draws = min(_count(lots), outside)
        denominator = comb(outside, draws)
        result = []
        for a in range(max(0, draws-self.behind), min(draws, self.ahead)+1):
            b = draws-a
            probability = comb(self.ahead,a)*comb(self.behind,b)/denominator
            result.append((TaggedQueue(self.ahead-a, self.own, self.behind-b), probability))
        return tuple(result)


def call_auction(bids, asks, last_tick, allocation="fifo"):
    """Uniform-price call. Input lists of (limit tick, lots) are in arrival order.

    Returns price, executed lots, and per-order fills on each side. The eligible
    clearing set is the tick lattice, including empty ticks between order prices.
    Use only orders admitted for the auction after its ownership and risk checks.
    """
    bids, asks = tuple(bids), tuple(asks)
    for _, size in bids+asks:
        _count(size)
    prices = sorted({price for price, size in bids+asks if size})
    if not prices:
        return last_tick, 0, (0,)*len(bids), (0,)*len(asks)
    # Both cumulative curves are constant between adjacent order limits.
    lo, hi = prices[0], prices[-1]
    candidates = {max(lo, min(hi, last_tick))}
    for p in prices:
        candidates.update((max(lo, p-1), p, min(hi, p+1)))
    stats = []
    for p in candidates:
        demand = sum(n for limit, n in bids if limit >= p)
        supply = sum(n for limit, n in asks if limit <= p)
        stats.append((min(demand,supply), demand-supply, p))
    volume = max(row[0] for row in stats)
    if not volume:
        return last_tick, 0, (0,)*len(bids), (0,)*len(asks)
    imbalance = min(abs(d) for v, d, _ in stats if v == volume)
    choices = [(d,p) for v,d,p in stats if v == volume and abs(d)==imbalance]
    if all(d > 0 for d,_ in choices):
        price = max(p for _,p in choices)
    elif all(d < 0 for d,_ in choices):
        price = min(p for _,p in choices)
    else:
        price = min((p for _,p in choices), key=lambda p: (abs(p-last_tick), p))

    def side_fills(orders, side):
        fill = [0]*len(orders)
        remaining = volume
        for level in sorted({l for l,n in orders if n and side*(l-price)>=0}, reverse=side==1):
            group = [i for i,(l,n) in enumerate(orders) if l==level and n]
            shares = allocate_lots([orders[i][1] for i in group], remaining, allocation)
            for i,n in zip(group,shares):
                fill[i] = n
            remaining -= sum(shares)
            if not remaining:
                break
        return tuple(fill)

    return price, volume, side_fills(bids, 1), side_fills(asks, -1)


def sequential_batch(messages):
    """Sort (kind, arrival_sequence, payload) by synthetic execution priority."""
    priority = {"cancel": 0, "post_only": 1, "outside_aggressive": 2, "ioc": 3}
    return tuple(sorted(messages, key=lambda m: (priority[m[0]],m[1])))


def sign_transition_probability(flip_rate, elapsed):
    """Exact probability that a symmetric CTMC has opposite sign after elapsed."""
    flip_rate, elapsed = _grid_scalar(flip_rate), _grid_scalar(elapsed)
    if min(flip_rate, elapsed) < 0:
        raise ValueError("negative rate/time")
    return -.5*expm1(-2*(flip_rate*elapsed))


def expected_signal_move(sign, drift, flip_rate, elapsed):
    """Conditional integrated drift, including possible unobserved sign flips."""
    odds = sign_transition_probability(flip_rate, elapsed)
    return _side(sign)*drift*(odds/flip_rate if flip_rate else elapsed)


def ou_step_law(level, anchor, reversion, volatility, elapsed):
    """Return conditional Gaussian mean and variance (also at zero reversion)."""
    if min(reversion, volatility, elapsed) < 0:
        raise ValueError("negative mean-reversion input, volatility or time")
    if not reversion:
        return level, volatility**2*elapsed
    mean = anchor+(level-anchor)*exp(-reversion*elapsed)
    return mean, volatility**2 * (-expm1(-2*reversion*elapsed))/(2*reversion)


def price_increment(rng, elapsed, drift, loading, news_rate=0., news_moves=None):
    """Conditional on factors fixed for this segment. One vector per common news shock."""
    if elapsed < 0 or news_rate < 0:
        raise ValueError("negative event intensity or time")
    loading = np.atleast_2d(np.asarray(loading,dtype=float))
    drift = np.atleast_1d(np.asarray(drift,dtype=float))
    if loading.shape[0] != len(drift):
        raise ValueError("drift and Brownian loadings differ in asset count")
    result = elapsed*drift + sqrt(elapsed)*loading.dot(rng.standard_normal(loading.shape[1]))
    if news_rate:
        moves = np.atleast_1d(np.asarray(news_moves,dtype=float))
        if moves.shape != result.shape or not np.isfinite(moves).all():
            raise ValueError("supply one signed magnitude per asset for a shared news shock")
        net = rng.poisson(.5*news_rate*elapsed) - rng.poisson(.5*news_rate*elapsed)
        result += net*moves
    return result


def lead_lag_step(rng, history, elapsed, sigma_a, sigma_b, rho):
    """history is the k independent leader innovations from earliest to latest."""
    if elapsed < 0 or min(sigma_a,sigma_b)<0 or abs(rho)>=1:
        raise ValueError("invalid lead-lag parameters")
    xi, zeta = rng.standard_normal(2)
    lagged = history[0] if len(history) else xi
    moves = (sigma_a*sqrt(elapsed)*xi, sigma_b*sqrt(elapsed)*(rho*lagged+sqrt(1-rho*rho)*zeta))
    return moves, tuple(history[1:])+(xi,) if len(history) else ()


def hawkes_wait(rng, baseline, excitation, decay, branching):
    """Sample the next arrival from independent immigrant and residual excitation hazards."""
    if min(baseline, excitation)<0 or decay<=0 or not 0<=branching<1:
        raise ValueError("invalid exponential Hawkes law")
    # Min of an independent immigrant clock and the first child of the decaying past.
    immigrant = rng.exponential(1/baseline) if baseline else float("inf")
    hazard = rng.exponential()
    child = float("inf")
    if excitation and hazard < excitation/decay:
        child = -np.log1p(-hazard*decay/excitation)/decay
    elapsed = min(immigrant,child)
    if not isfinite(elapsed):
        return elapsed, 0.
    return elapsed, excitation*exp(-decay*elapsed)+branching*decay


def hawkes_reach(distance, half_spread, kappa):
    """Thin the common external arrival clock for one passive quote."""
    if kappa<0 or distance < -half_spread:
        raise ValueError("reach law requires passive distance >= -half-spread")
    return exp(-kappa*(distance+half_spread))


def _notional_parts(quantity, price):
    """Keep the rounding residual when a large grid principal will be offset at the mark."""
    exact = _decimal(quantity)*_decimal(price)
    value = float(exact)
    return value, float(exact - Decimal.from_float(value))


def fill_attribution(old_position, signed_size, execution_price, midpoint, mark, mark_move, fee_per_share,
                     *, decimal_bill=False):
    """Elementary same-event wealth increments; positive entries add to wealth."""
    if decimal_bill:
        # A declared decimal bill settles the actual matched quantity at the
        # printed price and fee. Retain that unit through split executions.
        old_position, signed_size, execution_price, midpoint, mark, mark_move, fee_per_share = map(
            _band_number, (old_position, signed_size, execution_price, midpoint, mark, mark_move, fee_per_share))
    if isinstance(midpoint, Decimal):
        # For a scheduled visit subtract grid prices before conversion to
        # binary cash. Reflected executions can have identical concessions.
        spread = float(_decimal(signed_size)*(midpoint-_decimal(execution_price)))
        basis = float(_decimal(signed_size)*(_decimal(mark)-midpoint))
    else:
        spread = signed_size*(midpoint-execution_price)
        basis = signed_size*(mark-midpoint)
    return {"spread": spread,
            "fair_value_basis": basis,
            "inventory_mark": old_position*mark_move,
            "fill_mark": signed_size*mark_move,
            "fees": -abs(signed_size)*fee_per_share}


def position_capital(product, lower, upper, mark, initial_fraction=1., reserves=0.):
    """Capital at the reference price in one independently collateralized account.

    Prefunded, unborrowed spot holds the upper-bound quantity's reference
    value (in base and/or replacement cash), with no credit for future sales.
    The perpetual formula reserves gross margin, not execution principal.
    Sum account requirements across accounts without legal offsets.
    """
    if not lower<=upper or mark<=0 or reserves<0 or not 0<=initial_fraction<=1:
        raise ValueError("invalid capital terms")
    if product == "spot":
        if lower<0:
            raise ValueError("negative spot holdings require a financed borrowing model")
        return upper*mark+reserves
    if product == "perpetual":
        return initial_fraction*max(abs(lower),abs(upper))*mark+reserves
    raise ValueError("unknown capital account")


def spot_payment(grid, side, price, charge, lots):
    """Actual signed payment. A split fill posts the same principal and fee per lot."""
    return _count(lots)*(int(_side(side))*_posted_cash(grid.lot*price) + _posted_cash(grid.lot*charge))


@dataclass(frozen=True)
class Hold:
    order: Instruction
    remaining: int
    fee_bound: Fee


@dataclass
class MarketAccount:
    """One asset/account bucket. Cash is synthetic for a linear perpetual.

    Account equity at a margin mark incorporates variation P&L. Never use
    the synthetic derivative cash coordinate as a wallet transfer balance.
    """
    asset: str
    product: str
    grid: Grid
    lower: float
    upper: float
    quantity: float
    cash: float
    initial_margin: float = .2
    maintenance_margin: float = .1
    max_orders: int = 8
    check_wallet: bool = True
    holds: dict = field(default_factory=dict, init=False)
    incoming: float = field(default=0., init=False)
    stopped: bool = field(default=False, init=False)
    shared_quote: object = field(default=None, init=False, repr=False, compare=False)

    priority_stake: object = field(default=None,init=False,repr=False,compare=False)
    cash_residual: Union[float,Fraction] = field(default=0.,init=False,repr=False,compare=False)

    def __post_init__(self):
        if self.product not in ("spot","perpetual") or not self.lower<=self.quantity<=self.upper:
            raise ValueError("invalid instrument or starting position")
        if self.product=="spot" and self.lower<0:
            raise ValueError("prefunded spot cannot borrow")
        if not 0<=self.maintenance_margin<=self.initial_margin<=1 or self.max_orders<0:
            raise ValueError("invalid margin or live order bounds")

    def equity(self, mark):
        stake=self.priority_stake.value() if self.priority_stake is not None else 0.
        return self.cash+self.quantity*mark+stake

    def add_cash(self, *amounts):
        if not any(amounts):
            return
        if self._funded_spot():
            settled = self._spot_balance() + sum(map(_posted_cash,amounts))
            self.cash = float(settled)
            self.cash_residual = settled - Fraction(self.cash)
            return
        old = self.cash
        residual = self.cash_residual
        total = math.fsum((old, residual, *amounts))
        self.cash_residual = math.fsum((old, residual, *amounts, -total))
        self.cash = total

    def grid_equity(self, mark, *, relative_to=0.):
        """Include the starting balance in the sum to preserve small gains."""
        return math.fsum((self.cash, self.cash_residual, -relative_to,
                          *_notional_parts(self.quantity, mark)))

    def trading_equity(self,mark):
        return self.cash+self.quantity*mark

    def _funded_spot(self):
        return self.product == "spot" and (self.check_wallet or self.shared_quote is not None)

    def _spot_balance(self):
        return _posted_cash(self.cash) + _posted_cash(self.cash_residual)

    def _spot_commitments(self):
        bids = sales = 0
        for h in self.holds.values():
            side = h.order.side
            price = self.grid.price(h.order.limit)
            cost = spot_payment(self.grid,side,price,h.fee_bound.at(price),h.remaining)
            if side == 1:
                bids += max(0,cost)
            else:
                sales += max(0,cost)
        return bids,sales

    def _spot_covers(self, debit):
        return self._spot_balance() >= sum(self._spot_commitments()) + _posted_cash(debit)

    def reserved_spot_cash(self):
        """Worst buy principal/fee and any positive cash needed by sales."""
        if self._funded_spot():
            return tuple(map(float,self._spot_commitments()))
        gross_bids = cash_for_sales = 0.
        for h in self.holds.values():
            order = h.order
            px = self.grid.price(order.limit)
            charge = h.fee_bound.at(px)
            size = self.grid.units(h.remaining)
            if order.side == 1:
                gross_bids += size*max(0.,px+charge)
            else:
                cash_for_sales += size*max(0.,charge-px)
        return gross_bids,cash_for_sales

    def collateral_required(self, margin_mark):
        """Reserve at admission for the worst permitted side, including in-flight orders."""
        if self.product=="perpetual" and margin_mark<=0:
            raise ValueError("margin tests require a positive legal mark")
        buy_lots = sell_lots = 0
        # Maximize m*P*|q'| + execution losses over all possible partial fills.
        # For each of the two signs of the absolute value the objective is affine,
        # so each pending order either fills entirely or contributes nothing.
        m_price = self.initial_margin*margin_mark
        margin_at_sign = [-m_price*self.quantity, m_price*self.quantity]
        for hold in self.holds.values():
            order = hold.order
            size = self.grid.units(hold.remaining)
            p = self.grid.price(order.limit)
            fee = hold.fee_bound.at(p)
            if order.side==1:
                buy_lots += hold.remaining
            else:
                sell_lots += hold.remaining
            loss = order.side*(p-margin_mark)+fee
            for index, sign in enumerate((-1,1)):
                margin_at_sign[index] += size*max(0., loss + sign*m_price*order.side)
        lot = _decimal(self.grid.lot)
        longest = float(_decimal(self.quantity) + lot*buy_lots + _decimal(self.incoming))
        shortest = float(_decimal(self.quantity) - lot*sell_lots)
        required = sum(self.reserved_spot_cash()) if self.product=="spot" else max(margin_at_sign)
        return shortest, longest, required

    def can_reserve(self, order_id, order, fee_bound, margin_mark):
        if self.stopped or order_id in self.holds or len(self.holds)>=self.max_orders:
            return False
        if not self.grid.admits(order.lots, order.limit):
            return False
        if order.reduce_only and (self.product!="perpetual" or -order.side*self.quantity<self.grid.units(order.lots)):
            return False
        self.holds[order_id] = Hold(order, order.lots, fee_bound)
        try:
            short, long, required = self.collateral_required(margin_mark)
            if self.shared_quote is not None:
                return short>=self.lower and long<=self.upper and self.shared_quote.can_spend(0.)
            if self._funded_spot():
                return short>=self.lower and long<=self.upper and self._spot_covers(0.)
            available = self.cash if self.product=="spot" else self.trading_equity(margin_mark)
            return (short >= self.lower and long <= self.upper and
                    (not self.check_wallet or _covers(available,required)))
        finally:
            del self.holds[order_id]

    def reserve(self, order_id, order, fee_bound, margin_mark):
        if not self.can_reserve(order_id, order, fee_bound, margin_mark):
            return False
        self.holds[order_id] = Hold(order, order.lots, fee_bound)
        return True

    def release(self, order_id):
        """Call only at effective cancellation, expiry, rejection or IOC completion."""
        if self.priority_stake is not None:
            self.priority_stake.release(order_id)
        return self.holds.pop(order_id, None)

    def fill(self, order_id, price_tick, lots, fee, midpoint, mark, mark_move=0., *, decimal_bill=False):
        hold = self.holds[order_id]
        side = hold.order.side
        size = self.grid.units(lots)
        if not lots or lots>hold.remaining or side*(price_tick-hold.order.limit)>0:
            raise ValueError("fill exceeds reservation")
        if hold.order.reduce_only and not _covers(-side*self.quantity,size):
            raise ValueError("reduce-only cannot reverse or open a position")
        if hold.order.kind=="post_only" and price_tick!=hold.order.limit:
            raise ValueError("reference passive fill must use its resting price")
        price = self.grid.price(price_tick)
        actual_fee = fee.at(price)
        fee_limit = hold.fee_bound.at(price)
        funded = self._funded_spot()
        covered = actual_fee <= fee_limit if funded else _covers(fee_limit,actual_fee)
        if not covered:
            raise ValueError("effective fee exceeds the admission schedule bound")
        signed = size*side
        pieces = fill_attribution(self.quantity,signed,price,midpoint,mark,mark_move,actual_fee,
                                  decimal_bill=decimal_bill)
        if funded:
            payment = spot_payment(self.grid,side,price,actual_fee,lots)
            if payment > 0 and price_tick != hold.order.limit:
                # Near a unit ad valorem rate, separately rounded lot bills
                # can reverse price improvement on a very fine grid.
                limit = self.grid.price(hold.order.limit)
                bound = spot_payment(self.grid,side,limit,hold.fee_bound.at(limit),lots)
                if payment > bound:
                    raise ArithmeticError("spot tick precision reverses the reserved payment bound")
            posted = -int(lots)*_posted_cash(self.grid.lot*actual_fee)
            pieces["fees"] = posted if decimal_bill else float(posted)
            self.add_cash(-payment)
        elif isinstance(midpoint, Decimal):
            self.add_cash(*_notional_parts(-signed, price), -size*actual_fee)
        else:
            self.add_cash(-signed*price, -size*actual_fee)
        self.quantity = _add_units(self.quantity, signed)
        if lots==hold.remaining:
            del self.holds[order_id]
        else:
            self.holds[order_id] = Hold(hold.order,hold.remaining-lots,hold.fee_bound)
        return pieces

    def apply_funding(self, market, basis):
        if self.product!="perpetual":
            raise ValueError("a spot account does not settle perpetual funding")
        payment = market.funding_cash(self.quantity,basis)
        self.add_cash(payment)
        return payment

    def breached(self, margin_mark):
        if self.product != "perpetual" or self.stopped:
            return False
        # Compare the posted balance before canceling a short's principal.
        # The mark, position and margin fraction are quoted in decimal.
        q = _band_number(self.quantity)
        required = (_band_number(self.maintenance_margin)*abs(q)-q)*_band_number(margin_mark)
        return _posted_cash(self.cash) + _posted_cash(self.cash_residual) < required

    def liquidate(self, market, touch, margin_mark, fee):
        """Venue-authorized cancellation and full on-book close using preset ladder."""
        if not self.breached(margin_mark):
            return (), 0.
        side = -1 if self.quantity>0 else 1
        lots = self.grid.lot_count(abs(self.quantity))
        if self.grid.units(lots)!=abs(self.quantity):
            raise ValueError("synthetic liquidation requires a whole-lot position")
        fills = []
        remaining = lots
        for tick, available, _ in touch.ladder(side,lots,market.size_at_depth):
            take = min(remaining, available)
            fills.append((tick,take))
            remaining -= take
        cash_delta = sum(-side*self.grid.units(take)*self.grid.price(tick)
                         -self.grid.units(take)*(fee.at(self.grid.price(tick))+market.half_spread)
                         for tick,take in fills)
        self.add_cash(cash_delta)
        for identifier in tuple(self.holds):
            self.release(identifier)
        self.quantity = 0.
        self.stopped = True
        return tuple(fills), max(0.,-self.cash)


def capital_by_bucket(obligations):
    """Maximum feasible requirement per immobile collateral bucket across states.

    Each mapping already includes the netting/margin rules legally applicable
    within its bucket in that state. An absent bucket requires zero there.
    """
    required = {}
    for state in obligations:
        for bucket, amount in state.items():
            if not isfinite(amount) or amount<0:
                raise ValueError("invalid collateral requirement")
            required[bucket] = max(required.get(bucket,0.), amount)
    return required, sum(required.values())


@dataclass(frozen=True)
class SpotQuoteImage:
    """Private, dated currency statement for one custody manager."""
    source: float
    balance: float
    reserved: float
    bid_reserved: float
    bid_cap: float
    free_for_bids: float
    holds: tuple


class SharedSpotQuote:
    """One quote-currency wallet for two co-located funded spot instruments.

    Member cash coordinates book each instrument's actual cash flows. Their sum
    alone is spendable. The opening bid tranche earmarks existing cash; the rest
    of the wallet still counts toward committed capital. Base stays segregated.
    """
    def __init__(self,members,bid_fraction):
        if len(members)<2 or not 0<bid_fraction<=1:
            raise ValueError("a common quote wallet needs at least two accounts and a bid fraction in (0,1]")
        if any(a.product!="spot" or a.shared_quote is not None for a in members.values()):
            raise ValueError("quote wallet members must be distinct unpooled spot accounts")
        if len({id(a) for a in members.values()})!=len(members):
            raise ValueError("duplicate wallet member")
        self.members=dict(members)
        deposits = {k: a._spot_balance() for k,a in members.items()}
        opening = sum(deposits.values())
        self.opening_by_book = {k: float(x) for k,x in deposits.items()}
        self.opening = float(opening)
        self.bid_cap = opening * _posted_cash(bid_fraction)
        for a in self.members.values():
            a.shared_quote=self

    def totals(self):
        cash=bids=reserved=0
        for a in self.members.values():
            cash+=a._spot_balance()
            buy,sale=a._spot_commitments()
            bids+=buy
            reserved+=buy+sale
        return cash,bids,reserved

    def can_spend(self,additional_cash):
        if not isfinite(additional_cash) or additional_cash<0:
            raise ValueError("invalid common-wallet debit")
        cash,bids,reserved=self.totals()
        return cash >= reserved + _posted_cash(additional_cash) and self.bid_cap >= bids

    def statement(self,now):
        cash,bids,reserved=self.totals()
        holds=tuple((book,i,h.order.side,h.order.limit,h.remaining)
                    for book,a in self.members.items() for i,h in a.holds.items())
        # Round available amounts down and outstanding bills up. A sender
        # using the displayed inequalities cannot spend a hidden residual.
        def rounded(x, *, obligation=False):
            value = float(x)
            if obligation and value < x:
                return math.nextafter(value, math.inf)
            if not obligation and value > x:
                return math.nextafter(value, -math.inf)
            return value
        free = max(0, min(cash-reserved, self.bid_cap-bids))
        return SpotQuoteImage(now, rounded(cash), rounded(reserved, obligation=True),
                              rounded(bids, obligation=True), rounded(self.bid_cap), rounded(free), holds)


@dataclass(frozen=True)
class Delivery:
    source: MarketAccount
    destination: MarketAccount
    units: float
    arrives: float


@dataclass
class TransferBook:
    outstanding: dict = field(default_factory=dict)

    @staticmethod
    def _balance(value):
        """A dispatch must not disappear when recorded on either share ledger."""
        try:
            amount = float(value)
        except OverflowError as exc:
            raise ValueError("transfer exceeds ledger range") from exc
        if not isfinite(amount) or _band_number(amount) != value:
            raise ValueError("transfer cannot round-trip through the ledger")
        return amount

    def send(self, identifier, source, destination, units, submitted, delay, *, fee_cash=0., fee_base=0.):
        """Commit an asset and route fees. Returns False on an unavailable balance."""
        if identifier in self.outstanding:
            raise ValueError("duplicate outstanding transfer")
        if source is destination or source.product!="spot" or destination.product!="spot":
            raise ValueError("transfer requires two distinct spot balance buckets")
        for x in (units, submitted, delay, fee_cash, fee_base):
            if not (_band_input(x) or isinstance(x, Decimal) and x.is_finite()):
                raise ValueError("expected finite numerical transfer inputs")
            if x < 0 or x > sys.float_info.max:
                raise ValueError("transfer input outside ledger range")
        if source.asset!=destination.asset or units==0:
            raise ValueError("invalid transfer or asset conversion")
        # Convert before negation to avoid unsigned wrap and Decimal context rounding.
        fee_cash = _posted_cash(fee_cash)
        z, start, lag, base = map(_band_number, (units, submitted, delay, fee_base))
        units = self._balance(z)
        for account in (source, destination):
            if (z / _band_number(account.grid.lot)).denominator != 1:
                raise ValueError("delivery requires whole lots on both books")
        start = self._balance(start)
        arrival = float(_decimal(start)+_decimal(float(lag)))
        if not isfinite(arrival) or (lag and arrival <= start):
            raise ValueError("delivery timestamp outside the clock")
        # Spot collateral calculation uses executable prices, independent of the margin mark.
        source_floor, _, reserved_cash = source.collateral_required(1.)
        _, dest_max, _ = destination.collateral_required(1.)
        if source.shared_quote is not None:
            cash_available = source.shared_quote.can_spend(fee_cash)
        elif source._funded_spot():
            cash_available = source._spot_covers(fee_cash)
        else:
            required = reserved_cash + float(fee_cash)
            cash_available = isfinite(required) and _covers(source.cash, required)
        if (source.stopped or destination.stopped or _band_number(source_floor)-z-base < _band_number(source.lower) or
                not cash_available or
                _band_number(dest_max)+z > _band_number(destination.upper)):
            return False
        remaining = self._balance(_band_number(source.quantity)-z-base)
        incoming = self._balance(_band_number(destination.incoming)+z)
        self._balance(_band_number(destination.quantity)+z)
        self._balance(_band_number(destination.quantity)+_band_number(incoming))
        source.add_cash(-fee_cash)
        self.outstanding[identifier] = Delivery(source,destination,units,arrival)
        source.quantity = remaining
        destination.incoming = incoming
        return True

    def settle(self, now):
        completed = []
        for identifier, delivery in list(self.outstanding.items()):
            if delivery.arrives<=now:
                dest = delivery.destination
                dest.incoming = float(_decimal(dest.incoming)-_decimal(delivery.units))
                dest.quantity = _add_units(dest.quantity, delivery.units)
                completed.append(identifier)
                del self.outstanding[identifier]
        return tuple(completed)

    def value(self, asset_marks):
        """Unsettled principal for the consolidated NAV. Destination incoming is a hold only."""
        return sum(d.units*asset_marks[d.source.asset] for d in self.outstanding.values())


@dataclass
class IncentiveClock:
    """Reference completed-period rule for venue 1, with independent enable flags."""
    market: Market
    reward_enabled: bool
    tier_enabled: bool
    epoch: int = 0
    maker_volume: float = 0.
    previous_volume: float = 0.

    def advance(self, now):
        if self.market.reward_period!=self.market.tier_period:
            raise ValueError("use independent clocks for unequal reward/tier periods")
        phase, _ = MessageWindow(self.market.reward_period, 1).bounds(now)
        return self._rotate(phase)

    def _rotate(self, phase, other_score=None):
        if phase<self.epoch:
            raise ValueError("epoch clock cannot move backwards")
        if phase==self.epoch:
            return 0.
        volume = self.maker_volume if other_score is None else _band_number(self.maker_volume)
        credit = self.market.reward(volume, other_score) if self.reward_enabled else 0.
        self.previous_volume = self.maker_volume if phase==self.epoch+1 else 0.
        self.maker_volume = 0.
        self.epoch = phase
        return credit

    def record_maker_fill(self, now, units):
        if units<0:
            raise ValueError("maker volume uses unsigned executed shares")
        credit = self.advance(now)
        self.maker_volume += units
        return credit

    def fee(self, kind):
        return self.market.trading_fee(kind, previous_maker_volume=self.previous_volume,
                                       tier_enabled=self.tier_enabled)


@dataclass
class MessageWindow:
    """Admission capacity, independent of any money charged for an attempted message."""
    duration: float
    allowance: int
    window: int = -1
    used: int = 0

    def bounds(self, now):
        """Identify the window from its published reset, also used for admission."""
        step = _decimal(self.duration)
        index = int((_decimal(now)/step).to_integral_value(rounding=ROUND_FLOOR))
        reset = float((index+1)*step)
        # A boundary can round down when the clock publishes it. The quota
        # renews at that timestamp, including a message submitted at equality.
        if reset <= now:
            index += 1
            reset = float((index+1)*step)
            if reset <= now:
                raise ValueError("message window cannot advance at this precision")
        return index, reset

    def admit(self, now, weight=1):
        if self.duration<=0 or _count(self.allowance)<1 or _count(weight)<1:
            raise ValueError("invalid message allowance, duration or weight")
        window, _ = self.bounds(now)
        if window<self.window:
            raise ValueError("message clock cannot move backwards")
        if window!=self.window:
            self.window, self.used = window, 0
        if self.used+weight>self.allowance:
            return False
        self.used += weight
        return True


class PoolClock(IncentiveClock):
    """One dated maker pool, settled with a realized outside score in whole lots."""

    def advance(self, now, rival=None):
        phase, _ = MessageWindow(self.market.reward_period, 1).bounds(now)
        if (not self.reward_enabled or self.tier_enabled or rival is None
                or not 1 <= phase <= self.epoch+1 or now != float(phase*_decimal(self.market.reward_period))):
            raise ValueError("pool payment requires each dated rival statement in sequence")
        return self._rotate(phase, _count(rival)*_band_number(self.market.grid.lot))

    def record_maker_fill(self, now, units):
        grid = self.market.grid
        if (now < 0 or MessageWindow(self.market.reward_period, 1).bounds(now)[0] != self.epoch
                or not _reported_number(units) or units < 0 or grid.units(grid.lot_count(units)) != units):
            raise ValueError("only settled whole lots before cutoff qualify")
        self.maker_volume = _add_units(self.maker_volume, units)
        return 0.


@dataclass
class TierClock(IncentiveClock):
    """Both execution roles earn lots toward next period's fees. No reward pool."""
    lots: int = 0
    previous_lots: int = 0

    def __post_init__(self):
        if (self.reward_enabled or not self.tier_enabled
                or not isfinite(self.market.tier_period) or self.market.tier_period <= 0):
            raise ValueError("expected a positive fee period with rewards disabled")
        self.lots, self.previous_lots = _count(self.lots), _count(self.previous_lots)

    def advance(self, now):
        phase, _ = MessageWindow(self.market.tier_period, 1).bounds(now)
        elapsed = phase - self.epoch
        self._rotate(phase)
        if elapsed:
            self.previous_lots = self.lots if elapsed == 1 else 0
            self.lots = 0
        return 0.

    def record_fill(self, role, lots):
        """Count only settled lots after advancing to the execution timestamp."""
        n = _count(lots)
        if role == "maker":
            self.maker_volume = _add_units(self.maker_volume, self.market.grid.units(n))
        elif role != "taker":
            raise ValueError("unknown execution role")
        self.lots += n

    def record_maker_fill(self, now, units):
        n = self.market.grid.lot_count(units)
        if self.market.grid.units(n) != units:
            raise ValueError("maker volume must represent whole unsigned lots")
        self.advance(now)
        self.record_fill("maker", n)
        return 0.

    def fee(self, kind):
        return self.market.customer_demand.fee(self.market, kind, self.previous_lots)


def preset_account(market, asset, product, *, check_wallet=True, reserves=0.):
    """Construct one requested leg, keeping unused venues out of its capital."""
    cap = market.size_benchmark
    if product=="spot":
        lower, upper, q = 0., 2*cap, cap
    elif product=="perpetual":
        lower, upper, q = -cap, cap, 0.
    else:
        raise ValueError("unknown instrument")
    terms = lower, upper, market.capital_mark, market.initial_margin, reserves
    if isinstance(market.customer_demand, _ScheduledFIFO):
        # Set the opening balance in the same decimal units as the payments.
        terms = tuple(map(_band_number, terms))
    total = float(position_capital(product, *terms))
    return MarketAccount(asset,product,market.grid,lower,upper,q,total-q*market.capital_mark,
                         market.initial_margin,market.maintenance_margin,market.max_orders,check_wallet)


# Finite-state additive kernels


def _checked_product(left, right):
    """Multiply finite real/complex arrays and check the returned values.

    Some BLAS implementations set invalid/division/overflow status flags on
    bounded dense products whose entries agree with direct scalar contractions.
    Ignore ONLY status flags on the backend call, then check every output entry.
    A subnormal result may round to zero; a strictly positive transform must
    additionally check its final mass, or work on a rescaled/logarithmic kernel.
    Zero entries themselves are valid for sparse or cancelling transitions.
    """
    with np.errstate(divide="ignore", invalid="ignore", over="ignore", under="ignore"):
        result = np.matmul(left, right)
    if not np.isfinite(result).all():
        raise FloatingPointError("matrix product is nonfinite; rescale the operands")
    return result


def _checked_power(matrix, exponent):
    """Whole nonnegative power with checked products, including batched matrices."""
    if isinstance(exponent, (bool, np.bool_)) or not isinstance(exponent, (int, np.integer)) or exponent < 0:
        raise ValueError("matrix power needs a nonnegative integer")
    base = np.asarray(matrix)
    if base.ndim < 2 or base.shape[-2] != base.shape[-1]:
        raise ValueError("expected square matrices")
    if not np.isfinite(base).all():
        raise FloatingPointError("nonfinite matrix power input")
    if exponent == 0:
        return np.broadcast_to(np.eye(base.shape[-1], dtype=base.dtype), base.shape)
    power = int(exponent)
    result = None
    while power:
        if power & 1:
            result = base if result is None else _checked_product(result, base)
        power >>= 1
        if power:
            base = _checked_product(base, base)
    return result


def _matrix_exponential(A):
    """Dense scaling and squaring, Taylor series on a one-norm <= 1/2 disk.

    Uses no eigenvector decomposition and therefore permits defective matrices.
    """
    size = np.linalg.norm(A, 1)
    if not np.isfinite(size):
        raise FloatingPointError("non-finite matrix exponential argument")
    squarings = max(0, math.ceil(math.log2(size) + 1)) if size else 0
    H = A * 2.0**(-squarings)
    term = np.eye(len(A), dtype=A.dtype)
    result = term.copy()
    for k in range(1, 49):
        term = (_checked_product(term, H)) / k
        result += term
        if np.linalg.norm(term, 1) < 2.0e-17:
            break
    for _ in range(squarings):
        result = _checked_product(result, result)
    if not np.isfinite(result).all():
        raise FloatingPointError("unrepresentable matrix exponential; rescale")
    return result


def _dense_budget(n, dim=1):
    estimate = 16 * 16 * (dim*n)**2
    if estimate > 8 * 1024**3:
        raise MemoryError("dense workspace estimate exceeds 8 GiB; reduce grid or simulate")


def _values(x, shape, label):
    a = np.array(x, dtype=float, copy=True)
    if a.shape != shape or not np.isfinite(a).all():
        raise ValueError(f"{label} must have shape {shape} and finite entries")
    return a


def _per_channel(x, n, channels, label):
    if x is None:
        return np.zeros((n, channels))
    arr = np.asarray(x)
    if channels == 1 and arr.shape == (n,):
        arr = arr[:, None]
    return _values(arr, (n, channels), label)


def _net_block_cash(seconds, source, drift, gain):
    """Combine each boundary payment with its preceding holding accrual once."""
    if seconds is None or not np.any(drift):
        return gain
    B = Fraction(seconds)
    holding = [B*Fraction(float(a)) for a in drift]
    return np.fromiter((float(holding[i]+Fraction(float(v))) for i,v in zip(source,gain)),
                       dtype=float, count=len(gain))


class AdditiveKernel:
    _reflection = None

    def __init__(self, n_states, source, destination, weight, reward, price_move=None,
                 *, block_seconds=None, labels=("wealth",), drift=None, price_drift=None,
                 covariance=None, inventory=None, endpoint_only=False, sampled_gain_bounds=None):
        if not isinstance(n_states, (int, np.integer)) or n_states < 1:
            raise ValueError("n_states must be a positive integer")
        self.n = int(n_states)
        self.endpoint_only = endpoint_only
        if endpoint_only and block_seconds is None:
            raise ValueError("an endpoint-only law needs a block clock")
        self.labels = tuple(labels)
        if not self.labels or len(set(self.labels)) != len(self.labels):
            raise ValueError("reward labels must be nonempty and unique")
        self.block_seconds = None if block_seconds is None else float(block_seconds)
        if self.block_seconds is not None and not (0 < self.block_seconds < np.inf):
            raise ValueError("block_seconds must be finite and positive")
        source = np.asarray(source)
        dest = np.asarray(destination)
        if source.ndim != 1 or dest.shape != source.shape:
            raise ValueError("source and destination must be equally sized vectors")
        for a in (source, dest):
            if a.size and (a.dtype.kind not in "iu" or a.min() < 0 or a.max() >= self.n):
                raise ValueError("invalid state index")
        w = _values(weight, source.shape, "weight")
        if (w < 0).any():
            raise ValueError("weights must be nonnegative")
        keep = w > 0
        self.source = source[keep].astype(np.intp)
        self.destination = dest[keep].astype(np.intp)
        self.weight = w[keep]
        self.reward = _per_channel(reward, len(w), len(self.labels), "reward")[keep]
        self.move = (np.zeros(len(w)) if price_move is None
                     else _values(price_move, w.shape, "price_move"))[keep]
        self.gain = self.reward.sum(axis=1)
        # Explicit rational branch weights designate an enumerated cash law.
        # Keep its channel payments through clock composition and simulation.
        self._exact_atoms = None
        if (self.block_seconds is not None and len(w)
                and all(isinstance(p, Fraction) for p in weight)):
            amounts = np.asarray(reward, dtype=object).reshape(len(w), len(self.labels))
            if any((p > 0) != ok or p < 0 for p, ok in zip(weight, keep)):
                raise ValueError("unrepresentable block probability")
            self._exact_atoms = tuple((p, tuple(map(Fraction, row)))
                                      for p, row in zip(weight, amounts) if p > 0)
            self.gain = np.array([float(sum(row)) for _, row in self._exact_atoms])
        self.sampled_gain_bounds = None
        if sampled_gain_bounds is not None:
            bounds = _values(sampled_gain_bounds, (len(w), 2), "sampled_gain_bounds")[keep]
            if np.any(bounds[:, 0] > self.gain) or np.any(bounds[:, 1] < self.gain):
                raise ValueError("sampled cash endpoints must bound each representative")
            self.sampled_gain_bounds = bounds
        self.drift = _per_channel(drift, self.n, len(self.labels), "drift")
        self.wealth_drift = self.drift.sum(axis=1)
        if self._exact_atoms:
            self.wealth_drift = np.array([math.fsum(row) for row in self.drift])
        self.price_drift = (np.zeros(self.n) if price_drift is None
                            else _values(price_drift, (self.n,), "price_drift"))
        cov = np.zeros((self.n, 2, 2)) if covariance is None else np.asarray(covariance)
        if cov.shape == (2, 2):
            cov = np.broadcast_to(cov, (self.n, 2, 2))
        self.cov = _values(cov, (self.n, 2, 2), "covariance")
        scale = np.maximum(np.abs(self.cov).max(axis=(1,2)), np.finfo(float).tiny)
        cov_tol = 128*np.finfo(float).eps*scale
        if (np.abs(self.cov[:,0,1] - self.cov[:,1,0]) > cov_tol).any():
            raise ValueError("covariance must be symmetric")
        self.cov = (self.cov + self.cov.transpose((0,2,1)))/2
        if ((self.cov[:,0,0] < 0).any() or (self.cov[:,1,1] < 0).any()
                or (np.linalg.eigvalsh(self.cov)[:,0] < -cov_tol).any()
                or ((self.cov[:,0,0] == 0) & (self.cov[:,0,1] != 0)).any()
                or ((self.cov[:,1,1] == 0) & (self.cov[:,0,1] != 0)).any()):
            raise ValueError("covariance must be positive semidefinite")
        if inventory is None:
            self.inventory = None
        else:
            q = np.asarray(inventory, dtype=float)
            if q.ndim not in (1, 2) or len(q) != self.n or not np.isfinite(q).all():
                raise ValueError("inventory must be an array with one row per phase")
            self.inventory = q.copy()
        self.row_weight = np.bincount(self.source, self.weight, minlength=self.n)
        if self.block_seconds is not None:
            row_tolerance = 2e-13
            if np.any(self.weight > 1 + row_tolerance):
                raise ValueError("block probabilities must sum to one in every row")
            # Positive terms near total mass one can accumulate about n times
            # machine epsilon of error. Recheck either side of the threshold.
            counts = np.bincount(self.source, minlength=self.n)
            error = abs(self.row_weight - 1.)
            ambiguous = error + counts * np.finfo(float).eps >= row_tolerance
            for i in np.flatnonzero(ambiguous):
                total = math.fsum(self.weight[self.source == i])
                if abs(total - 1.) > row_tolerance:
                    raise ValueError("block probabilities must sum to one in every row")
                # Keep the existing normalizer when it already meets the
                # published accuracy, including for historical profiles.
                if error[i] > row_tolerance or abs(total-self.row_weight[i]) > row_tolerance:
                    self.row_weight[i] = total
            self.weight /= self.row_weight[self.source]
            self.row_weight.fill(1.)
        # A fixed payment and its holding cost can cancel to within one
        # rounding step. Preserve the binary inputs until the final sum.
        self._fixed_step = None
        if self._exact_atoms:
            _, steps, _ = _exact_block_cash(self, self.block_seconds)
            self._block_cash = np.array([float(x) for x in steps])
        else:
            self._block_cash = _net_block_cash(self.block_seconds, self.source, self.wealth_drift, self.gain)
        if self.block_seconds is not None and self.cov[0,0,0] == 0 and _normal_law(self):
            self._fixed_step = (steps[0] if self._exact_atoms else
                                Fraction(self.block_seconds)*Fraction(float(self.wealth_drift[0]))
                                + Fraction(float(self.gain[0])))
        self._out = [[] for _ in range(self.n)]
        self._incoming = [[] for _ in range(self.n)]
        for i,j in zip(self.source, self.destination):
            if i != j:
                self._out[i].append(j)
                self._incoming[j].append(i)
        self.irreducible = (len(self._reach((0,), self._out)) == self.n
                            and len(self._reach((0,), self._incoming)) == self.n)

    @staticmethod
    def _reach(starts, adjacency):
        found = set(starts)
        pending = list(found)
        while pending:
            for j in adjacency[pending.pop()]:
                if j not in found:
                    found.add(j)
                    pending.append(j)
        return sorted(found)

    def _reachable_kernel(self, starts):
        """Restrict all physical and marked transitions to the starting support.

        Returns the original state IDs and a kernel in that order. Reachable
        transient states are retained, including their chance of long survival.
        """
        ids = np.arange(self.n)
        if self.irreducible:
            return ids, self
        ids = np.asarray(self._reach(starts, self._out))
        return ids, self._closed_subkernel(ids)

    def _closed_subkernel(self, ids):
        """Restriction to an ordered state set which contains its successors."""
        if len(ids) == self.n:
            return self
        selected = np.isin(self.source, ids)
        weight, reward = self.weight[selected], self.reward[selected]
        if self._exact_atoms:
            weight, reward = zip(*(self._exact_atoms[i] for i in np.flatnonzero(selected)))
        projected = AdditiveKernel(
            len(ids), np.searchsorted(ids, self.source[selected]),
            np.searchsorted(ids, self.destination[selected]), weight,
            reward, self.move[selected], labels=self.labels,
            block_seconds=self.block_seconds, endpoint_only=self.endpoint_only, drift=self.drift[ids],
            price_drift=self.price_drift[ids], covariance=self.cov[ids],
            inventory=None if self.inventory is None else self.inventory[ids],
            sampled_gain_bounds=(None if self.sampled_gain_bounds is None else self.sampled_gain_bounds[selected]),
        )
        return projected

    def long_run_class(self):
        """Remove only bounded-duration transient prefixes from a block chain.

        Removing zero-indegree vertices exhausts every acyclic transient path.
        If a transient cycle can survive arbitrarily long, its tilted growth
        can change downside exponents even if a single recurrent class exists.
        """
        ids = np.arange(self.n)
        if self.irreducible:
            return ids, self
        if self.block_seconds is None:
            self._unique_class()
        degree = np.bincount(self.destination, minlength=self.n)
        queue = list(np.flatnonzero(degree == 0))
        for i in queue:
            for target in self._out[i]:
                degree[target] -= 1
                if degree[target] == 0:
                    queue.append(target)
        ids = np.flatnonzero(degree)
        closed = self._closed_subkernel(ids)
        if not closed.irreducible:
            raise ValueError("cyclic transient or multiple closed classes reachable; "
                             "evaluate their competing tilted rates for this initial law")
        return ids, closed

    def _unique_class(self):
        if not self.irreducible:
            raise ValueError("reducible support; select a closed communicating class "
                             "for stationary/asymptotic metrics; finite transforms allow any start")

    def _aggregate(self, values):
        _dense_budget(self.n)
        matrix = np.zeros((self.n,self.n), dtype=values.dtype)
        np.add.at(matrix, (self.source,self.destination), values)
        return matrix

    def _parts(self, theta, phi):
        z, v = theta, phi
        if not (np.isfinite(z) and np.isfinite(v)):
            raise ValueError("tilts must be finite")
        other = v*self.price_drift + .5*(z*z*self.cov[:,0,0]+2*z*v*self.cov[:,0,1]+v*v*self.cov[:,1,1])
        g = z*self.wealth_drift + other
        d = self.wealth_drift+z*self.cov[:,0,0]+v*self.cov[:,0,1]
        mark = z*self._block_cash+v*self.move
        if self.block_seconds is not None:
            mark = mark + self.block_seconds*other[self.source]
        return g, d, mark

    def _block_slope(self, theta, phi):
        return self._block_cash + self.block_seconds*(theta*self.cov[:,0,0]+phi*self.cov[:,0,1])[self.source]

    def _tilted(self, theta, phi, derivative=False):
        g, d, mark = self._parts(theta,phi)
        with np.errstate(over="raise",invalid="raise",under="ignore"):
            if self.block_seconds is None:
                return self._continuous(g, d, mark, range(self.n), derivative)
            else:
                edge = self.weight*np.exp(mark)
                mat = self._aggregate(edge)
                if derivative:
                    first = self._aggregate(edge*self._block_slope(theta, phi))
        return (mat, first) if derivative else mat

    def _continuous(self, g, d, mark, ids, derivative):
        # Subtract off-state rates only and use expm1 for diagonal self marks.
        # Large null-event clocks must leave the generator and all tilts intact.
        ids = np.asarray(ids if not isinstance(ids,range) else list(ids))
        _dense_budget(len(ids))
        take = np.isin(self.source,ids)
        i = np.searchsorted(ids,self.source[take])
        j = np.searchsorted(ids,self.destination[take])
        w, x, u = self.weight[take], mark[take], self.gain[take]
        same = i == j
        move = ~same
        H = np.zeros((len(ids),len(ids)), dtype=np.result_type(g,x,float))
        H[np.diag_indices(len(ids))] = g[ids]
        with np.errstate(over="raise",invalid="raise",under="ignore"):
            np.add.at(H,(i[move],j[move]),w[move]*np.exp(x[move]))
            np.add.at(H,(i[move],i[move]),-w[move])
            np.add.at(H,(i[same],i[same]),w[same]*np.expm1(x[same]))
            if derivative:
                F = np.zeros_like(H)
                F[np.diag_indices(len(ids))] = d[ids]
                np.add.at(F,(i,j),w*np.exp(x)*u)
                return H,F
        return H

    def matrix(self, theta=0., price_tilt=0.):
        """K or M under the joint wealth/price tilt, including self marks."""
        return self._tilted(theta, price_tilt)

    def _scaled_block(self, theta, phi, derivative):
        _,d,z = self._parts(theta,phi)
        logs = np.log(self.weight)+z
        scale = float(np.max(np.real(logs)))
        with np.errstate(over="raise",invalid="raise",under="ignore"):
            edges = np.exp(logs-scale)
            mat = self._aggregate(edges)
            first = (self._aggregate(edges*self._block_slope(theta, phi))
                     if derivative else None)
        return mat, first, scale

    def spectral_rate(self, theta):
        """Real fixed-policy log-MGF rate, per second."""
        self._unique_class()
        if not np.isreal(theta):
            raise ValueError("spectral_rate requires a real tilt")
        if theta == 0:
            return 0.
        if self._fixed_step is not None:
            if not np.isfinite(theta):
                raise ValueError("tilts must be finite")
            return float(theta)*float(self._fixed_step/Fraction(self.block_seconds))
        if self.block_seconds is None:
            return float(np.linalg.eigvals(self.matrix(float(theta))).real.max())
        mat, _, scale = self._scaled_block(float(theta),0.,False)
        radius = max(abs(np.linalg.eigvals(mat)))
        if radius == 0:
            raise FloatingPointError("underflow in tilted spectral radius")
        return float((scale + np.log(radius))/self.block_seconds)

    def _block_time(self, horizon):
        ratio = horizon/self.block_seconds
        nearest = int(round(ratio))
        if abs(nearest-ratio) <= 8*np.finfo(float).eps*max(1,abs(ratio)):
            return nearest,0.
        if self.endpoint_only:
            raise ValueError("intra-block marks were not observed; supply a whole-block horizon")
        steps = math.floor(ratio)
        return steps,horizon-steps*self.block_seconds

    def _fixed_cash(self, horizon):
        steps, residual = self._block_time(horizon)
        return steps*self._fixed_step + _partial_cash(self, horizon, steps, residual)

    def zero_cash_increments(self):
        """Every realized cash increment is exactly zero under this kernel."""
        return not (np.any(self.gain) or np.any(self.wealth_drift) or np.any(self.cov[:, 0, 0]))

    def finite(self, horizon, theta=0., price_tilt=0., *, initial=0,
               derivative=False, log=False):
        """Fixed-start transform, optionally paired with its wealth-tilt derivative.

        With log=True returns log(MGF), paired with its log derivative if requested.
        A fractional block accrues only the final phase's continuous holding law.
        Complex tilts are supported for transforms; unwrapped complex log is undefined.
        """
        T = float(horizon)
        if not 0 <= T < np.inf:
            raise ValueError("horizon must be finite and nonnegative")
        if not isinstance(initial,(int,np.integer)) or not 0 <= initial < self.n:
            raise ValueError("initial must be a state index")
        if log and (np.iscomplexobj(theta) or np.iscomplexobj(price_tilt)):
            raise ValueError("log=True is defined for real tilts only")
        if T == 0:
            value = 0. if log else 1.
            return (value,0.) if derivative else value
        if self._fixed_step is not None and price_tilt == 0:
            if not np.isfinite(theta):
                raise ValueError("tilts must be finite")
            cash = float(self._fixed_cash(T))
            with np.errstate(over="raise", invalid="raise", under="ignore"):
                value = theta*cash if log else np.exp(theta*cash)
            return (value, cash if log else cash*value) if derivative else value
        if theta == 0 and price_tilt == 0:
            value = 0. if log else 1.
            return (value, self.finite_mean(T,initial)) if derivative else value
        ids = list(range(self.n)) if self.irreducible else self._reach((initial,), self._out)
        loc = ids.index(initial)
        n = len(ids)
        _dense_budget(n, 2 if derivative else 1)
        terminal = np.ones(n)
        terminal_first = np.zeros(n)
        if self.block_seconds is None:
            g, d, marks = self._parts(theta,price_tilt)
            if derivative:
                kernel, first = self._continuous(g,d,marks,ids,True)
            else:
                kernel = self._continuous(g,d,marks,ids,False)
            shift = float(np.linalg.eigvals(kernel).real.max())
            kernel = kernel - shift*np.eye(n)
            log_factor = shift*T
        else:
            steps, residual = self._block_time(T)
            # Accrue the known in-block holding evolution; a transition only occurs
            # at a full block boundary. Its first derivative contributes separately.
            g, d, marks = self._parts(theta,price_tilt)
            if steps == 0:
                lgm = T*g[initial]
                with np.errstate(over="raise",invalid="raise",under="ignore"):
                    value = lgm if log else np.exp(lgm)
                scalar = T*d[initial]*(1. if log else value)
                return (value,scalar) if derivative else value
            end_log = residual*g[ids]
            end_scale = max(np.real(end_log))
            terminal = np.exp(end_log-end_scale)
            terminal_first = terminal*(residual*d[ids])
            # Use the reachable subgraph for scaling as well as for matrix powers.
            mask = np.isin(self.source,ids)
            logs = np.log(self.weight[mask])+marks[mask]
            shift = float(np.max(np.real(logs)))
            with np.errstate(over="raise",invalid="raise",under="ignore"):
                edges = np.exp(logs-shift)
            cs=np.searchsorted(ids,self.source[mask])
            cd=np.searchsorted(ids,self.destination[mask])
            kernel=np.zeros((n,n),dtype=edges.dtype)
            np.add.at(kernel,(cs,cd),edges)
            if derivative:
                first=np.zeros_like(kernel)
                np.add.at(first,(cs,cd),edges*self._block_slope(theta,price_tilt)[mask])
            radius = max(abs(np.linalg.eigvals(kernel)))
            if radius == 0 and np.iscomplexobj(kernel):
                # A signed Fourier kernel can be nilpotent at a particular tilt.
                radius = max(1.,float(np.linalg.norm(kernel,1)))
            if radius == 0:
                raise FloatingPointError("underflow in reachable block spectrum")
            kernel /= radius
            if derivative:
                first /= radius
            log_factor = (shift+np.log(radius))*steps+end_scale
        if derivative:
            kernel = np.block([[kernel,first],[np.zeros_like(kernel), kernel]])
        with np.errstate(over="raise",invalid="raise",under="ignore"):
            op = (_matrix_exponential(T*kernel) if self.block_seconds is None
                  else _checked_power(kernel,steps))
            mass = _checked_product(op[loc,:n], terminal)
            slope = ((_checked_product(op[loc,n:], terminal) + _checked_product(op[loc,:n], terminal_first))
                     if derivative else None)
            if log:
                if mass <= 0:
                    raise FloatingPointError("positive transform underflowed")
                value = np.log(mass) + log_factor
                return (value,slope/mass) if derivative else value
            if np.iscomplexobj(mass):
                if mass != 0:
                    value = np.exp(log_factor+np.log(abs(mass)))*mass/abs(mass)
                else:
                    value = 0j
                if derivative:
                    deriv = (np.exp(log_factor+np.log(abs(slope)))*slope/abs(slope)
                             if slope != 0 else 0j)
            else:
                if mass <= 0:
                    raise FloatingPointError("positive transform underflowed")
                value = np.exp(log_factor+np.log(mass))
                if derivative:
                    deriv = (np.sign(slope)*np.exp(log_factor+np.log(abs(slope)))
                             if slope != 0 else 0.)
        return (value,deriv) if derivative else value

    def _reward_rates(self):
        if self.block_seconds is not None and np.any(self.drift):
            cash = np.zeros_like(self.drift)
            for col in range(len(self.labels)):
                net = _net_block_cash(self.block_seconds, self.source, self.drift[:,col], self.reward[:,col])
                np.add.at(cash[:,col], self.source, self.weight*net)
            return cash/self.block_seconds
        cash = np.zeros_like(self.drift)
        np.add.at(cash, self.source, self.weight[:,None]*self.reward)
        return self.drift + cash/(self.block_seconds or 1.)

    def finite_mean(self, horizon, initial=0):
        """First derivative at zero, in money, including the boundary/start effect."""
        T = float(horizon)
        if not 0 <= T < np.inf:
            raise ValueError("horizon must be finite and nonnegative")
        if not isinstance(initial,(int,np.integer)) or not 0 <= initial < self.n:
            raise ValueError("invalid initial state")
        if T == 0:
            return 0.
        if self._fixed_step is not None:
            return float(self._fixed_cash(T))
        if self._exact_atoms:
            if self.n == 1 or T == self.block_seconds:
                return float(self._single_block_cumulants(1, T, initial)[0])
            return float(self._finite_paid_cumulants(T, _start(self, initial), 1)[0])
        n = self.n
        _dense_budget(n+1)
        H = np.zeros((n+1,n+1))
        H[:n,:n] = self.matrix()
        H[:n,-1] = self._reward_rates().sum(axis=1)*(self.block_seconds or 1.)
        if self.block_seconds is None:
            result = _matrix_exponential(T*H)
        else:
            H[-1,-1] = 1
            blocks,residual = self._block_time(T)
            result = _checked_power(H,blocks)
            return float(result[initial,-1] + residual*(_checked_product(result[initial,:n], self.wealth_drift)))
        return float(result[initial,-1])

    def stationary(self):
        self._unique_class()
        if self._exact_atoms and self.n > 1:
            pi = np.array(self._block_inverse()[0], dtype=float)
            if (pi <= 0).any():
                raise FloatingPointError("stationary mass outside floating point range")
            return pi
        Q = self.matrix().copy()
        if self.block_seconds is not None:
            Q -= np.eye(self.n)
        A = Q.T.copy()
        A[-1,:] = 1.
        rhs = np.zeros(self.n)
        rhs[-1] = 1.
        pi = np.linalg.solve(A,rhs)
        if (pi <= 0).any() or np.linalg.norm(_checked_product(pi, Q),ord=1) > 1e-10*max(1.,np.linalg.norm(Q,ord=1)):
            raise FloatingPointError("stationary solve ill-conditioned on this grid")
        if self._reflection is not None:
            pi = (pi+pi[self._reflection])/2
        return pi/pi.sum()

    def mean_channels(self):
        if self._reflection is not None:
            return dict.fromkeys(self.labels, 0.)
        if self._exact_atoms:
            pi = (Fraction(1),) if self.n == 1 else self._block_inverse()[0]
            dt = Fraction(self.block_seconds)
            total = [sum(p*Fraction(d) for p,d in zip(pi, row)) for row in self.drift.T]
            mass = [0]*self.n
            for i,(p,_) in zip(self.source, self._exact_atoms):
                mass[i] += p
            for i,(p,row) in zip(self.source, self._exact_atoms):
                weight = pi[i]*p/(mass[i]*dt)
                for j,amount in enumerate(row):
                    total[j] += weight*amount
            return dict(zip(self.labels, map(float, total)))
        return dict(zip(self.labels, _checked_product(self.stationary(), self._reward_rates())))

    def relaxation(self):
        """Exponential e-fold time of the full phase chain in seconds."""
        self._unique_class()
        if self.n == 1:
            return 0.
        matrix = self.matrix()
        if self.block_seconds is not None and (np.all(matrix == matrix[:1])
                                               or np.all(matrix == matrix[:, :1])):
            # State-independent or uniform redraw. No nonzero mode survives
            # one step, even if row sums differ by rounding in aggregation.
            return 0.
        eig = np.linalg.eigvals(matrix)
        if self.block_seconds is None:
            keep = np.delete(eig, np.argmin(abs(eig)))
            gap = -float(max(keep.real))
            if gap <= 0:
                raise FloatingPointError("unresolved nonstationary spectral gap")
            return 1./gap
        keep = np.delete(eig,np.argmin(abs(1.-eig)))
        radius = float(max(abs(keep)))
        if radius >= 1-32*self.n*np.finfo(float).eps:
            return np.inf
        return -self.block_seconds/np.log(radius) if radius > 0 else 0.

    def inventory_stats(self):
        if self.inventory is None:
            raise ValueError("inventory coordinates were not supplied")
        pi = self.stationary()
        return {"rms":np.sqrt(_checked_product(pi, self.inventory**2)),
                "bound":np.max(abs(self.inventory),axis=0),
                "relaxation_seconds":self.relaxation(), "stationary":pi}

    def _block_first_moment(self):
        # Opposite shocks can cancel after a channel sum has already lost a
        # smaller fee or profit. Rebuild affected entries before rounding.
        if self._exact_atoms:
            _, paid, _ = _exact_block_cash(self, self.block_seconds)
            totals = {}
            for i,j,(p,_),cash in zip(self.source, self.destination, self._exact_atoms, paid):
                totals[i,j] = totals.get((i,j), 0) + p*cash
            first = np.zeros((self.n, self.n))
            for pair, amount in totals.items():
                first[pair] = float(amount)
            return first
        first = self._aggregate(self.weight*self._block_cash)
        dt = self.block_seconds
        scale = np.abs(self.reward).sum(axis=1) + dt*np.abs(self.drift).sum(axis=1)[self.source]
        gross = self._aggregate(self.weight*scale)
        small = np.abs(first) < math.sqrt(np.finfo(float).eps)*gross
        if np.any(small):
            totals = {}
            for k in np.flatnonzero(small[self.source, self.destination]):
                i, j = self.source[k], self.destination[k]
                cash = sum(map(Fraction, self.reward[k])) + Fraction(dt)*sum(map(Fraction, self.drift[i]))
                totals[i,j] = totals.get((i,j), 0) + Fraction(self.weight[k])*cash
            for pair, amount in totals.items():
                first[pair] = float(amount)
        return first

    def _jets(self, order):
        matrices = [self.matrix()]
        if self.block_seconds is None:
            coeff = np.ones_like(self.weight)
            for k in range(1,order+1):
                coeff *= self.gain/k
                mat = self._aggregate(self.weight*coeff)
                if k == 1:
                    mat[np.diag_indices(self.n)] += self.wealth_drift
                if k == 2:
                    mat[np.diag_indices(self.n)] += self.cov[:,0,0]/2
                matrices.append(mat)
        else:
            mean = self._block_cash
            var = self.block_seconds*self.cov[self.source,0,0]
            prev, current = np.zeros_like(mean), np.ones_like(mean)
            for k in range(1,order+1):
                prev, current = current, (mean*current+var*prev)/k
                matrices.append(self._block_first_moment() if k == 1
                                else self._aggregate(self.weight*current))
        return matrices

    def _paid_series(self, order):
        """Coefficients of the enumerated block transform through the requested order."""
        _dense_budget(self.n, order+1)
        series = np.zeros((order+1, self.n, self.n), dtype=object)
        dt = Fraction(self.block_seconds)
        var = [dt*Fraction(x) for x in self.cov[:,0,0]]
        _, steps, _ = _exact_block_cash(self, self.block_seconds)
        for i,j,(mass,_),y in zip(self.source, self.destination, self._exact_atoms, steps):
            prev, cur = 0, mass
            series[0,i,j] += mass
            for k in range(1,order+1):
                prev, cur = cur, (y*cur+var[i]*prev)/k
                series[k,i,j] += cur
        return series / series[0].sum(axis=1)[None,:,None]

    def _block_inverse(self, transition=None):
        """Inverse of I - P + 1 e0'. Its first row is the stationary law."""
        self._unique_class()
        if transition is None:
            transition = self._paid_series(0)[0]
        eye = np.eye(self.n, dtype=object)
        rows = np.hstack((eye-transition, eye))
        rows[:,0] += 1
        for i in range(self.n):
            pivot = next(j for j in range(i, self.n) if rows[j,i])
            rows[[i,pivot]] = rows[[pivot,i]]
            rows[i] /= Fraction(rows[i,i])
            for j in range(self.n):
                if j != i and rows[j,i]:
                    rows[j] -= rows[j,i]*rows[i]
        return rows[:,self.n:]

    def _paid_cumulants(self, order):
        # Solve the same coefficient equations as _eigen_cumulants, anchoring
        # the right eigenvector at state zero instead of its stationary mean.
        series = self._paid_series(order)
        solve = self._block_inverse(series[0])
        h = [np.ones(self.n, dtype=object)]
        root = [1]
        for k in range(1,order+1):
            b = sum(series[j] @ h[k-j] for j in range(1,k+1))
            b -= sum(root[j]*h[k-j] for j in range(1,k))
            root.append(solve[0] @ b)
            if k < order:
                h.append(solve @ (b-root[k]))
        return _log_derivatives(root, Fraction(self.block_seconds))

    def _finite_paid_cumulants(self, horizon, initial, order=4):
        """Propagate the vector of cash coefficients for the specified starting law."""
        steps, part = self._block_time(horizon)
        series = self._paid_series(order)
        width = order+1
        v = np.zeros((width,self.n), dtype=object)
        v[0] = [Fraction(x) for x in initial]
        v[0] /= sum(v[0])
        def product(a, b):
            return np.array([sum(a[k-j] @ b[j] for j in range(k+1))
                             for k in range(width)], dtype=object)

        # When the next vector difference vanishes, multiplying by the
        # same transfer keeps it zero. Newton's polynomial is then exact.
        diffs = [v]
        for t in range(1,steps+1):
            v = product(v, series)
            if t == steps:
                break
            diffs = [v] + diffs[:width]
            for j in range(1,len(diffs)):
                diffs[j] = diffs[j-1] - diffs[j]
            if len(diffs) > width and not diffs[width].any():
                v = sum(comb(steps-t+j-1,j)*diffs[j] for j in range(width))
                break
            if t == 2*width:
                # A persistent phase can retain a geometric transient.
                # Power the remaining truncated transform without extrapolation.
                remaining = steps-t
                # On a common lattice every entry can share one denominator
                # per step. Carry integer coefficients through the power, so
                # the inner products need no repeated fraction reductions.
                # Avoid expanding unrelated denominators on large grids.
                den = 1
                for x in series.flat:
                    den = math.lcm(den, x.denominator)
                    if den.bit_length()*remaining*series.size > 8*64*1024**2:
                        v = product(v, _repeat_product(series, remaining, product))
                        break
                else:
                    start, nums = _cash_integers(v.ravel())
                    base = np.array([x.numerator*(den//x.denominator) for x in series.flat],
                                    dtype=object).reshape(series.shape)
                    initial_row = np.array(nums, dtype=object).reshape(v.shape)
                    raw = product(initial_row, _repeat_product(base, remaining, product))
                    scale = start*den**remaining
                    v = np.array([Fraction(x, scale) for x in raw.flat], dtype=object).reshape(v.shape)
                break
        if part:
            dt = Fraction(horizon)-steps*Fraction(self.block_seconds)
            for i in range(self.n):
                mean = dt*sum(map(Fraction, self.drift[i]))
                variance = dt*Fraction(self.cov[i,0,0])
                prev, cur = 0, 1
                start = v[:,i].copy()
                for k in range(1,width):
                    prev, cur = cur, (mean*cur+variance*prev)/k
                    v[k:,i] += cur*start[:-k]
        return _log_derivatives(v.sum(axis=1), 1)

    def _single_block_cumulants(self, order, horizon=None, initial=0):
        """One given row for a single step, or repeated steps in a one-state chain."""
        dt = Fraction(self.block_seconds)
        raw = [0]*(order+1)
        atoms = self._exact_atoms or zip(self.weight, self.reward)
        if self.n > 1:
            if horizon != self.block_seconds:
                raise ValueError("independent steps require a single state")
            atoms = (self._exact_atoms[i] for i in np.flatnonzero(self.source == initial))
        for probability, channels in atoms:
            moment, amount = Fraction(probability), sum(map(Fraction, channels))
            raw[0] += moment
            for j in range(1, order+1):
                moment *= amount
                raw[j] += moment
        # The row was normalized in floating point. Normalize its exact
        # stored weights together before calculating the centered moments.
        for j in range(1, order+1):
            raw[j] /= raw[0]
        # Per second use 1/dt independent payments. At a finite horizon
        # count only completed blocks, with holding drift over the remainder.
        count, elapsed = 1/dt, 1
        if horizon is not None:
            count, remaining = self._block_time(horizon)
            elapsed = Fraction(horizon) if remaining else count*dt
        rates = [raw[1]*count + elapsed*sum(map(Fraction, self.drift[initial]))]
        if order >= 2:
            variance = raw[2]-raw[1]**2
            rates.append(variance*count + elapsed*Fraction(self.cov[initial,0,0]))
        if order >= 3:
            rates.append((raw[3]-3*raw[1]*raw[2]+2*raw[1]**3)*count)
        if order >= 4:
            central = raw[4]-4*raw[1]*raw[3]+6*raw[1]**2*raw[2]-3*raw[1]**4
            rates.append((central-3*variance**2)*count)
        return rates

    def cumulants(self, order=4):
        """First one to four clock-time cumulants by direct moments or eigenpair perturbation."""
        if order not in (1,2,3,4):
            raise ValueError("order must be between 1 and 4")
        if self.n == 1 and self.block_seconds is not None:
            return np.array(self._single_block_cumulants(order), dtype=float)
        if self._exact_atoms:
            return self._paid_cumulants(order)
        if _normal_law(self):
            # The same conditional cash law in every state makes the
            # one-step transform a scalar times the transition matrix.
            self._unique_class()
            rate = self.wealth_drift[0]
            if self._fixed_step is not None:
                rate = float(self._fixed_step/Fraction(self.block_seconds))
            elif self.block_seconds is not None:
                rate += self.gain[0]/self.block_seconds
            if not isfinite(rate):
                raise FloatingPointError("cumulants cannot be represented")
            return np.array([rate, self.cov[0,0,0], 0., 0.])[:order]
        result = _eigen_cumulants(self._jets(order), self.stationary(), self.block_seconds)
        if self._reflection is not None:
            result[::2] = 0.
        return result

    def _paid_redraw(self):
        """Detect Y=G+h(destination)−h(source) with (G,destination) freshly drawn.

        The minimum payment on row i equals a common minimum minus h(i).
        Test the entire joint law after removing this candidate difference.
        """
        if self.n < 2 or not self._exact_atoms or self.cov[:,0,0].any():
            return None
        _, cash, _ = _exact_block_cash(self, self.block_seconds)
        minimum = [None]*self.n
        for i, y in zip(self.source, cash):
            if minimum[i] is None or y < minimum[i]:
                minimum[i] = y
        if len(set(minimum)) == 1:
            return None
        h = tuple(minimum[0]-m for m in minimum)
        rows = [{} for _ in h]
        for i, j, (p, _), y in zip(self.source, self.destination, self._exact_atoms, cash):
            key = j, y+h[i]-h[j]
            rows[i][key] = rows[i].get(key, 0)+p
        for row in rows:
            total = sum(row.values())
            if total != 1:
                for key in row:
                    row[key] /= total
        if any(row != rows[0] for row in rows[1:]):
            return None
        return h, rows[0]

    def _paid_rate(self):
        """Bound the tilted radius by the row ratios for a positive test vector."""
        def decimal(x):
            return Decimal(x.numerator)/Decimal(x.denominator)
        redraw = self._paid_redraw()
        if redraw is not None:
            # The tilt is diagonally similar to a matrix with equal rows.
            # Avoid powering tiny entries against large endpoint revaluations.
            _, row = redraw
            masses = {}
            for (_, g), p in row.items():
                masses[g] = masses.get(g, 0)+p
            total = sum(masses.values())
            values = [(decimal(g), decimal(p/total)) for g, p in masses.items()]
            def scalar(theta):
                arg = Decimal(float(theta))
                shift = max(arg*g for g, _ in values)
                mass = sum(p*(arg*g-shift).exp() for g, p in values)
                return (shift+mass.ln())/Decimal(self.block_seconds)
            return scalar
        _, cash, _ = _exact_block_cash(self, self.block_seconds)
        atoms = {}
        totals = [0]*self.n
        for i,j,(p,_),y in zip(self.source, self.destination, self._exact_atoms, cash):
            atoms[i,j,y] = atoms.get((i,j,y),0)+p
            totals[i] += p
        values = {y: decimal(y) for y in set(cash)}
        edges = [(i,j,y,decimal(p/totals[i])) for (i,j,y),p in atoms.items()]
        dt = Decimal(self.block_seconds)

        def evaluate(theta):
            arg = Decimal(float(theta))
            shift = max(arg*y for y in values.values())
            factors = {y:(arg*v-shift).exp() for y,v in values.items()}
            if self.n == 1:
                mass = sum(p*factors[y] for i,j,y,p in edges)
                return (shift+mass.ln())/dt
            mat = np.zeros((self.n,self.n),dtype=object)
            for i,j,y,p in edges:
                mat[i,j] += p*factors[y]
            v = np.full(self.n, Decimal(1), dtype=object)
            # Accelerate the test vector only. Always enclose the radius
            # of the original matrix, even when the chain is periodic.
            for step in range(256):
                w = mat @ v
                ratios = w/v
                lo, hi = min(ratios), max(ratios)
                if lo <= 0:
                    break
                if hi-lo <= hi*Decimal('1e-68'):
                    return (shift+((lo+hi)/2).ln())/dt
                if step == 0:
                    power = mat.copy()
                    # The geometric mean is the radius on a single cycle,
                    # even with large offsetting changes in endpoint value.
                    shift_rate = (sum(r.ln() for r in ratios)/self.n).exp()
                    power[np.diag_indices(self.n)] += shift_rate
                else:
                    power = power @ power
                    power /= max(power.flat)
                v = power.sum(axis=1)
                if min(v) <= 0:
                    break
            raise FloatingPointError("unable to enclose tilted radius")
        return evaluate

    def _downside(self):
        """Classify repeated arbitrarily deep downside or a provable path lower bound."""
        if self._fixed_step is not None:
            return "unbounded" if self._fixed_step < 0 else "monotone"
        if (self.cov[:,0,0] > 0).any():
            return "unbounded"
        cost = self._block_cash
        if self.block_seconds is None:
            if (self.wealth_drift < 0).any():
                return "unbounded"
        redraw = self._paid_redraw()
        if redraw is not None:
            # A negative G repeats on a self-loop at its own destination.
            # With G≥0 only the bounded endpoint difference can lose.
            least = min(g for _, g in redraw[1])
            if least < 0:
                return "unbounded"
            if least > 0:
                return "eventually_positive"
            return "bounded"
        if np.all(cost >= 0):
            return "monotone"
        if np.any((self.source == self.destination) & (cost < 0)):
            return "unbounded"  # A negative self-loop can always repeat.
        # A negative closed walk can be repeated; without one, potentials give
        # a finite lower bound to the sum over every finite path.
        d = np.zeros(self.n)
        has_cycle = False
        for _ in range(self.n):
            nxt = d.copy()
            np.minimum.at(nxt,self.destination,d[self.source]+cost)
            change = max(d-nxt)
            if change == 0:
                break
            d = nxt
        else:
            tol = 32*self.n*np.finfo(float).eps*max(np.max(abs(cost)),np.max(abs(d)))
            if change > tol:
                has_cycle = True
            else:
                return "uncertain"
        if has_cycle:
            return "unbounded"
        if self.block_seconds is None:
            return "eventually_positive" if min(self.wealth_drift)>0 else "bounded"
        slack = cost + d[self.source]-d[self.destination]
        tol = 32*self.n*np.finfo(float).eps*max(np.max(abs(cost)),np.max(abs(d)))
        zero = slack <= tol
        incoming = np.bincount(self.destination[zero], minlength=self.n)
        nxt = [[] for _ in range(self.n)]
        for i,j in zip(self.source[zero], self.destination[zero]):
            nxt[i].append(j)
        queue = list(np.flatnonzero(incoming==0))
        removed = 0
        while queue:
            i = queue.pop()
            removed += 1
            for j in nxt[i]:
                incoming[j] -= 1
                if not incoming[j]:
                    queue.append(j)
        return "eventually_positive" if removed == self.n else "bounded"

    def exponents(self):
        """Strict terminal loss and initial-capital breach, with assessed conditions.

        Infinity for the breach rate denotes bounded attainable depth, not a
        finite Cramér root. None means the assumptions or numerics are unresolved.
        """
        self._unique_class()
        situation = self._downside()
        def result(loss, root, status):
            return {"loss_rate":loss,"drawdown_rate":root,"status":status}
        if situation in ("monotone","eventually_positive"):
            return result(np.inf,np.inf,situation)
        if situation == "bounded":
            return result(None,np.inf,"bounded loss depth; strict terminal boundary needs initial-state analysis")
        if situation == "uncertain":
            return result(None,None,"near-zero cycle cost is numerically unresolved")
        if self._fixed_step is not None:
            return result(0.,0.,"negative fixed block payment")
        mu, var = self.cumulants(2)
        if self._exact_atoms and not self.cov[:,0,0].any():
            # Exact drift sign. Retain precision when a cash atom or the
            # spectral minimum is close to zero relative to paid amounts.
            with localcontext() as context:
                context.prec = 80
                return _cash_exponents(mu, var, 0., self.n, self._paid_rate())
        with np.errstate(over="raise",invalid="raise"):
            absolute_flow = np.bincount(self.source, self.weight*abs(self.gain),
                                        minlength=self.n)/(self.block_seconds or 1.)
            scale = float(_checked_product(self.stationary(), abs(self.wealth_drift)+absolute_flow))
        return _cash_exponents(mu, var, scale, self.n, self.spectral_rate)


def _log_derivatives(root, duration):
    """Convert ordinary transform coefficients to log derivatives per unit time."""
    coeff = [0, root[1]]
    for k in range(2, len(root)):
        coeff.append(root[k]-sum(j*coeff[j]*root[k-j] for j in range(1,k))/k)
    return np.asarray([math.factorial(k)*v/duration for k,v in enumerate(coeff[1:], 1)], dtype=float)


def _eigen_cumulants(K, pi, block_seconds):
    """Differentiate a simple stationary eigenpair, retaining its phase response."""
    order = len(K)-1
    discrete = block_seconds is not None
    system = K[0] - (np.eye(len(pi)) if discrete else 0.)
    constrained = system.copy()
    constrained[-1,:] = pi
    h = [np.ones(len(pi))]
    root = [float(discrete)]
    for k in range(1,order+1):
        b = sum(_checked_product(K[j], h[k-j]) for j in range(1,k+1))
        b -= sum((root[j]*h[k-j] for j in range(1,k)), start=np.zeros(len(pi)))
        rk = float(_checked_product(pi, b))
        root.append(rk)
        if k < order:
            rhs = rk-b
            rhs[-1] = 0
            h.append(np.linalg.solve(constrained,rhs))
    if discrete:
        log_coeff=[0.]
        for k in range(1,order+1):
            log_coeff.append(root[k]-sum(j*log_coeff[j]*root[k-j]
                                         for j in range(1,k))/k)
        values = np.asarray(log_coeff[1:])/block_seconds
    else:
        values = np.asarray(root[1:])
    values *= [math.factorial(k) for k in range(1,order+1)]
    if not np.isfinite(values).all():
        raise FloatingPointError("cumulants cannot be represented")
    return values


def _cash_exponents(mu, var, scale, n, spectral_rate):
    """Resolve strict loss and buffer rates on a light-tailed operating class."""
    def result(loss, root, status):
        return {"loss_rate":loss, "drawdown_rate":root, "status":status}
    if mu and abs(mu) <= 64*n*np.finfo(float).eps*scale:
        return result(None,None,"drift sign too small relative to opposing cash flows")
    if mu < 0:
        return result(0.,0.,"negative drift")
    if mu == 0:
        return (result(0.,0.,"zero drift, positive asymptotic variance") if var > 0
                else result(None,None,"zero drift and unresolved variance"))
    if var <= 0:
        return result(None,None,"positive drift with inconsistent nonpositive variance")
    # The positive drift and an unbounded-downside cycle or diffusion give
    # an interior negative minimum for this finite-atom/Gaussian kernel.
    guess = mu/var
    if not (0 < guess < np.inf):
        return result(None,None,"initial bracket cannot be represented")
    def f(x): return spectral_rate(-x)
    hi = guess
    try:
        for _ in range(100):
            if f(hi) > 0:
                break
            hi *= 2
        else:
            return result(None,None,"no numerical bracket resolved")
        a,b = 0.,hi
        ratio = (np.sqrt(5.)-1)/2
        left, right = b-ratio*(b-a), a+ratio*(b-a)
        fl,fr = f(left), f(right)
        for _ in range(192):
            if fl <= fr:
                b,right,fr = right,left,fl
                left = b-ratio*(b-a)
                fl = f(left)
            else:
                a,left,fl = left,right,fr
                right = a+ratio*(b-a)
                fr = f(right)
            if b-a < 1e-11*max(abs(left),np.finfo(float).tiny):
                break
        xmin = (a+b)/2
        loss = -f(xmin)
        if loss <= 0:
            return result(None,None,"negative spectral minimum is not resolved")
        lo = xmin
        for _ in range(110):
            mid=(lo+hi)/2
            if f(mid) > 0:
                hi=mid
            else:
                lo=mid
            if hi-lo < 1e-12*max(abs(hi),np.finfo(float).tiny):
                break
        return dict(result(float(loss),(lo+hi)/2,"interior light-tailed roots"), minimizing_tilt=-xmin)
    except (FloatingPointError,np.linalg.LinAlgError,OverflowError,DecimalException):
        return result(None,None,"tilted arithmetic exceeded usable range")


# Independent fixed-policy paths and moment checks


@dataclass
class PathSample:
    wealth: np.ndarray
    price: np.ndarray
    final_state: np.ndarray


class _BranchSampler:
    """Sparse categorical search within each current state's own branch list."""
    def __init__(self, kernel):
        self.order = np.argsort(kernel.source, kind="stable")
        counts = np.bincount(kernel.source, minlength=kernel.n)
        self.starts = np.concatenate(([0], np.cumsum(counts)))
        self.cdf = np.empty(len(self.order))
        for row in np.flatnonzero(counts):
            lo, hi = self.starts[row:row+2]
            mass = np.cumsum(kernel.weight[self.order[lo:hi]])
            self.cdf[lo:hi] = mass / mass[-1]
        self.wealth_sd = np.sqrt(kernel.cov[:, 0, 0])
        self.price_sd = np.sqrt(kernel.cov[:, 1, 1])
        self.correlation = np.zeros(kernel.n)
        positive = (self.wealth_sd > 0) & (self.price_sd > 0)
        self.correlation[positive] = (kernel.cov[positive, 0, 1] /
                                      self.wealth_sd[positive] / self.price_sd[positive])
        np.clip(self.correlation, -1, 1, out=self.correlation)
        # Roundoff in the two square roots and division can push the unit
        # correlation of a single Brownian driver inward by a few ulps.
        singular = np.abs(self.correlation) >= 1 - 3*np.finfo(float).eps
        self.correlation[singular] = np.sign(self.correlation[singular])
        self.orthogonal = np.sqrt((1-self.correlation)*(1+self.correlation))

    def branches(self, states, rng):
        lo = self.starts[states].copy()
        hi = self.starts[states+1]-1
        u = rng.random(len(states))
        while np.any(lo < hi):
            mid = (lo+hi)//2
            higher = (lo < hi) & (u >= self.cdf[mid])
            lo = np.where(higher, mid+1, lo)
            hi = np.where(higher, hi, mid)
        return self.order[lo]

    def accrue(self, kernel, states, elapsed, rng, *, full_block=False):
        """Conditional Gaussian pair, including zero/singular covariance exactly."""
        z1, z2 = rng.standard_normal((2, len(states)))
        root = np.sqrt(elapsed)
        wealth = self.wealth_sd[states]*root*z1
        if not full_block:
            wealth += kernel.wealth_drift[states]*elapsed
        price = (kernel.price_drift[states]*elapsed + self.price_sd[states]*root
                 * (self.correlation[states]*z1 + self.orthogonal[states]*z2))
        return wealth, price


def _initial_condition(kernel, initial):
    if isinstance(initial, (int, np.integer)):
        if not 0 <= initial < kernel.n:
            raise ValueError("initial state index is outside the grid")
        return int(initial)
    if isinstance(initial, str):
        if initial != "stationary":
            raise ValueError("unknown starting law")
        return kernel.stationary()
    p = np.asarray(initial, dtype=float)
    if (p.shape != (kernel.n,) or not np.isfinite(p).all() or (p < 0).any()
            or abs(p.sum()-1) > 2e-13):
        raise ValueError("supply an initial state or a probability vector over states")
    return p/p.sum()


def _cash_integers(amounts):
    """Represent signed payments in a common unit before adding or comparing."""
    den = math.lcm(*(x.denominator for x in amounts))
    return den, [x.numerator * (den // x.denominator) for x in amounts]


def _run_batch(kernel, table, horizon, initial, count, rng):
    state = (np.full(count, initial, dtype=np.intp) if isinstance(initial, int)
             else rng.choice(kernel.n, count, p=initial))
    wealth = np.zeros(count)
    price = np.zeros(count)
    if kernel.block_seconds is not None:
        # Brownian accrual uses old inventory. All realized marks take effect at
        # the boundary, including those that leave the phase unchanged.
        steps, remainder = kernel._block_time(horizon)
        # Exact payments can be close to zero only after several blocks.
        # Choose a width safe even when all sampled gains have the same sign.
        exact = kernel._exact_atoms is not None and kernel._fixed_step is None and not np.any(kernel.cov[:,0,0])
        if exact:
            _, cash, terminal = _exact_block_cash(kernel, horizon)
            den, units = _cash_integers(cash + terminal)
            bound = max(map(abs, units[:-kernel.n]))*max(1, steps) + max(map(abs, units[-kernel.n:]))
            dtype = np.int64 if bound <= np.iinfo(np.int64).max else object
            payments = np.asarray(units[:-kernel.n], dtype=dtype)
            terminal_units = np.asarray(units[-kernel.n:], dtype=dtype)
            total = np.zeros(count, dtype=dtype)
        for _ in range(steps):
            dw, ds = table.accrue(kernel, state, kernel.block_seconds, rng, full_block=True)
            edge = table.branches(state, rng)
            if exact:
                total += payments[edge]
            elif kernel._fixed_step is None:
                wealth += dw + kernel._block_cash[edge]
            price += ds + kernel.move[edge]
            state = kernel.destination[edge]
        if remainder:
            dw, ds = table.accrue(kernel, state, remainder, rng)
            wealth += dw
            price += ds
        if exact:
            total += terminal_units[state]
            wealth[:] = np.fromiter((int(x)/den for x in total), dtype=float, count=count)
        elif kernel._fixed_step is not None:
            wealth.fill(float(kernel._fixed_cash(horizon)))
    else:
        active = np.arange(count, dtype=np.intp)
        remaining = np.full(count, horizon)
        while active.size and horizon:
            here = state[active]
            rates = kernel.row_weight[here]
            waiting = np.full(len(active), np.inf)
            movable = rates > 0
            waiting[movable] = rng.standard_exponential(movable.sum()) / rates[movable]
            elapsed = np.minimum(waiting, remaining)
            dw, ds = table.accrue(kernel, here, elapsed, rng)
            wealth[active] += dw
            price[active] += ds
            occurs = waiting < remaining
            active = active[occurs]
            if active.size:
                edge = table.branches(here[occurs], rng)
                wealth[active] += kernel.gain[edge]
                price[active] += kernel.move[edge]
                state[active] = kernel.destination[edge]
            remaining = remaining[occurs]-elapsed[occurs]
    if not (np.isfinite(wealth).all() and np.isfinite(price).all()):
        raise FloatingPointError("path increments exceeded the numeric range")
    return PathSample(wealth, price, state)


def simulate_paths(kernel, horizon, paths, *, seed=0, initial=0, batch_size=65536):
    """Return net wealth and reference-price changes from a fixed state or start law.

    Block paths start immediately after a boundary, accrue the old state's joint
    Gaussian holding increments, and apply sampled edge marks at the next boundary.
    A fractional final block carries holding increments only. No time mesh is
    used for a continuous clock. The row's full event rate includes self marks.
    """
    if not np.isfinite(horizon) or horizon < 0:
        raise ValueError("horizon must be finite and nonnegative")
    if (not isinstance(paths, (int, np.integer)) or paths < 1
            or not isinstance(batch_size, (int, np.integer)) or batch_size < 1):
        raise ValueError("paths and batch_size must be positive integers")
    initial = _initial_condition(kernel, initial)
    table = _BranchSampler(kernel)
    rng = np.random.default_rng(seed)
    sample = PathSample(np.empty(paths), np.empty(paths), np.empty(paths, dtype=np.intp))
    for start in range(0, paths, batch_size):
        end = min(start+batch_size, paths)
        part = _run_batch(kernel, table, float(horizon), initial, end-start, rng)
        sample.wealth[start:end] = part.wealth
        sample.price[start:end] = part.price
        sample.final_state[start:end] = part.final_state
    return sample


def fit_convexity(sample):
    """OLS on 1, price change, price change squared; gamma is the curvature.

    Center and scale the regressor, then convert the coefficients back to raw
    price-change units. A rank-deficient design returns an explicit status.
    """
    y, x = sample.wealth, sample.price
    center = float(np.mean(x))
    scale = float(np.std(x))
    if len(x) < 3 or scale == 0:
        return {"status":"unidentified", "intercept":None, "beta":None, "gamma":None}
    z = (x-center)/scale
    design = np.column_stack((np.ones(len(x)), z, z*z))
    coef, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    if rank < 3:
        return {"status":"unidentified", "intercept":None, "beta":None, "gamma":None}
    quadratic = coef[2]/scale**2
    beta = coef[1]/scale-2*center*quadratic
    intercept = coef[0]-coef[1]*center/scale+quadratic*center**2
    return dict(status="identified", intercept=float(intercept), beta=float(beta),
                gamma=float(2*quadratic))


@dataclass
class AgreementCheck:
    name: str
    estimate: float
    target: float
    standard_error: float

    @property
    def passed(self):
        return abs(self.estimate-self.target) <= 3*self.standard_error

    @property
    def signed_errors(self):
        if self.standard_error == 0:
            return 0. if self.estimate == self.target else math.copysign(math.inf, self.estimate-self.target)
        return (self.estimate-self.target)/self.standard_error


def _mean_check(name, sample, target):
    return AgreementCheck(name, float(np.mean(sample)), float(target),
                          float(np.std(sample, ddof=1)/math.sqrt(len(sample))))


def _mgf_check(name, log_sample, log_target):
    # A common positive scale preserves both the discrepancy and the SE test.
    # Use raw units where safe, otherwise expose the applied scale in the label.
    largest = max(float(np.max(log_sample)), float(log_target))
    smallest = min(float(np.max(log_sample)), float(log_target))
    shift = largest if largest > 300 or smallest < -300 else 0.
    with np.errstate(under="ignore", over="raise"):
        values = np.exp(log_sample-shift)
        target = np.exp(log_target-shift)
    return _mean_check(name if shift == 0 else f"{name} / exp({shift:.8g})", values, target)


def validate_finite(kernel, horizon, initial, tilts, *, paths=131072, seed=17401,
                    joint_tilts=(), strict_loss_targets=(), tabulated_mgfs=()):
    """Check a fixed-start law from independent paths; retry once at four times N.

    Each tabulated MGF is (wealth tilt, value). Strict loss uses wealth < 0;
    an atom at zero contributes nothing. joint_tilts adds wealth/price pairs.
    Returns every attempt, including any failed first run. A failed second run
    returns passed=False with the measured estimates and errors.
    """
    if not isinstance(initial,(int,np.integer)):
        raise ValueError("finite-horizon agreement requires a fixed initial state")
    if not isinstance(paths,(int,np.integer)) or paths<2:
        raise ValueError("need two or more paths for sample standard errors")
    tilts = tuple(sorted(set(float(t) for t in tilts)))
    if len([t for t in tilts if t != 0])<4 or not (min(tilts)<0<max(tilts)):
        raise ValueError("use at least four distinct nonzero wealth tilts spanning both signs")
    pairs = tuple(dict.fromkeys([(t,0.) for t in tilts]+list(joint_tilts)))
    targets = [(t,p,kernel.finite(horizon,t,p,initial=initial,log=True)) for t,p in pairs]
    mean = kernel.finite_mean(horizon,initial)
    attempts = []
    for count, used_seed in ((paths,seed),(4*paths,seed+1)):
        sample = simulate_paths(kernel,horizon,count,initial=initial,seed=used_seed)
        checks = [_mean_check("mean wealth",sample.wealth,mean)]
        for t,p,log_target in targets:
            checks.append(_mgf_check(f"MGF({t:g},{p:g})",t*sample.wealth+p*sample.price,log_target))
        for t,value in tabulated_mgfs:
            checks.append(_mgf_check(f"tabulated MGF({t:g})",t*sample.wealth,math.log(value)))
        for name,value in strict_loss_targets:
            checks.append(_mean_check(name,sample.wealth<0,value))
        attempts.append({"paths":count,"seed":used_seed,"checks":checks})
        if all(c.passed for c in checks):
            return {"passed":True,"attempts":attempts}
    return {"passed":False,"attempts":attempts}


# Mathematical verification contracts


def acceptance_kernel():
    """Seven-state continuous reference fixture in environment.md."""
    positions = np.arange(-3, 4)
    sources, destinations, rates, amounts, moves = [], [], [], [], []
    channels = ("spread", "fees", "fill_mark", "inventory_mark")
    for i, q in enumerate(positions):
        for side in (-1, 1):
            new_q = q + side
            if not positions[0] <= new_q <= positions[-1]:
                continue
            distance = 0.5 + side * 0.08 * q
            mark_move = -0.05 * side
            ledger = fill_attribution(q, side, -side*distance, 0., 0., mark_move, 0.)
            sources.append(i)
            destinations.append(i + side)
            rates.append(2 * exp(-1.5 * distance))
            amounts.append([ledger[name] for name in channels])
            moves.append(mark_move)
    loading = 0.6 * np.column_stack((positions, np.ones(len(positions))))
    covariance = loading[:, :, None] * loading[:, None, :]
    return AdditiveKernel(len(positions), sources, destinations, rates, amounts,
                          moves, labels=channels, covariance=covariance, inventory=positions)


@dataclass(frozen=True)
class GaussianBlockMaker:
    """Synthetic Gaussian block contract, with inputs from environment.md."""
    interval: float = 60.
    offered_flow: float = 1/60
    posted: float = 24.
    offset: float = .265
    fee: float = .025
    toxicity: float = .030
    age_cost: float = .10
    noise: float = 1.5/sqrt(60)
    size_cost: float = .001
    persistence: float = exp(-1/2.5)
    capital_mark: float = 10000.
    margin: float = .20

    @property
    def fraction(self):
        arrivals = self.offered_flow * self.interval
        return arrivals/(1 + arrivals)

    @property
    def filled(self):
        return self.posted * self.fraction

    @property
    def inventory(self):
        return self.filled/2

    @property
    def adverse(self):
        return self.toxicity + self.age_cost*self.noise*sqrt(self.interval) + self.size_cost*self.posted

    @property
    def net(self):
        return self.offset - self.adverse - self.fee

    @property
    def capital(self):
        return self.margin*self.capital_mark*(self.posted + self.inventory)

    def kernel(self):
        inventory = np.array([-self.inventory, self.inventory])
        channels = ("spread", "fees", "fair_value_basis")
        sources, dests, probabilities, rewards = [], [], [], []
        for i, q in enumerate(inventory):
            for j, new_q in enumerate(inventory):
                buy = (self.filled + new_q - q)/2
                sell = self.filled - buy
                if min(buy, sell) < 0 or max(buy, sell) > self.posted:
                    raise ValueError("joint sweep exceeds posted volume")
                # Each documented subevent has its own executable peg reference.
                bid = fill_attribution(q, buy, self.adverse-self.offset, self.adverse, 0., 0., self.fee)
                ask = fill_attribution(q, -sell, -self.adverse+self.offset, -self.adverse, 0., 0., self.fee)
                sources.append(i)
                dests.append(j)
                probabilities.append((1 + (1 if i == j else -1)*self.persistence)/2)
                rewards.append([bid[k] + ask[k] for k in channels])
        loading = self.noise * np.column_stack((inventory, np.ones(len(inventory))))
        cov = loading[:, :, None] * loading[:, None, :]
        return AdditiveKernel(2, sources, dests, probabilities, rewards,
                              labels=channels, block_seconds=self.interval,
                              covariance=cov, inventory=inventory)

    def closed(self):
        """Original verification solution, independent of the eigenvalue routine."""
        z, dt = self.posted, self.interval
        g, u, sig = self.net, self.inventory, self.noise
        mu = self.filled * g/dt
        variance = (u*sig)**2
        tau = -dt/log(self.persistence)

        def beta(h):
            n = int(h//dt)
            return u*(dt*(1-self.persistence**n)/(1-self.persistence)
                      + (h-n*dt)*self.persistence**n)/h

        elasticities = {
            "size": 1-self.size_cost*z/g,
            "vol": -self.age_cost*sig*sqrt(dt)/g,
            "toxicity": -self.toxicity/g,
            "flow": 1-self.fraction,
            "fees": -self.fee/g,
            "interval": -self.fraction-self.age_cost*sig*sqrt(dt)/(2*g),
        }
        cap_before_size = self.offset - self.fee - self.toxicity - self.age_cost*sig*sqrt(dt)
        cap_before_age = self.offset - self.fee - self.toxicity - self.size_cost*z
        breaks = {
            "size_marginal": cap_before_size/(2*self.size_cost),
            "vol": cap_before_age/(self.age_cost*sqrt(dt)),
            "toxicity": self.toxicity+g,
            "flow": 0. if g > 0 else None,
            "fees": self.fee+g,
            "interval": (cap_before_age/(self.age_cost*sig))**2 if cap_before_age>0 else None,
        }
        return dict(mu=mu, variance=variance, sharpe=mu/sqrt(variance), skew_time=0.,
                    kurtosis_time=0., loss_rate=mu**2/(2*variance) if mu>0 else 0.,
                    drawdown_rate=2*mu/variance if mu>0 else 0., rms=u, bound=u,
                    relaxation=tau, beta_fixed=(beta(dt), beta(tau)), beta_stationary=(0.,0.),
                    gamma=(0.,0.), capital=self.capital, elasticity=elasticities, breaks=breaks)

    def exact_roi(self, seconds):
        periods = int(seconds//self.interval)
        mean = periods*self.filled*self.net/self.capital
        sd = self.inventory*self.noise*sqrt(seconds)/self.capital
        return gaussian_roi(mean, sd)


def gaussian_roi(mean, sd):
    probabilities = (.01, .05, .50, .95, .99)
    if sd == 0:
        return dict(mean=mean, sd=sd, skew=None, excess=None, loss=float(mean<0),
                    quantiles=[mean]*len(probabilities), es05=mean)
    if sd < 0:
        raise ValueError("standard deviation must be nonnegative")
    normal = NormalDist()
    quantiles = [mean + sd*normal.inv_cdf(p) for p in probabilities]
    es = mean - sd*exp(-normal.inv_cdf(.05)**2/2)/(sqrt(2*pi)*.05)
    return dict(mean=mean, sd=sd, skew=0., excess=0., loss=.5*erfc(mean/(sqrt(2)*sd)),
                quantiles=quantiles, es05=es)


# Closed-form verification


def check_cauchy_derivatives(kernel, radii, nodes=96, *, initial=0):
    """Independent eigenvalue-contour check on an isolated branch around zero."""
    center = 1. if kernel.block_seconds else 0.
    periodic = isinstance(kernel, PeriodicKernel)
    if periodic:
        statistics = kernel.operating_statistics(initial)
        expected = statistics["cumulants"]
    else:
        expected = kernel.cumulants()
    measured = []
    radii = tuple(radii)
    for radius in radii:
        angles = 2*np.pi*np.arange(nodes)/nodes
        rates = []
        for theta in radius*np.exp(1j*angles):
            if periodic:
                rates.append(statistics["spectral_rate"](theta))
                continue
            eig = np.linalg.eigvals(kernel.matrix(theta))
            order = np.argsort(abs(eig-center))
            if len(order)>1 and abs(eig[order[0]]-center) >= abs(eig[order[1]]-center)/2:
                raise ValueError("Cauchy radius does not isolate the eigenvalue")
            branch = eig[order[0]]
            rates.append(np.log(branch)/kernel.block_seconds if kernel.block_seconds else branch)
        derivatives = np.array([math.factorial(k)*np.mean(rates*np.exp(-1j*k*angles))/radius**k
                                for k in range(1,5)])
        measured.append(derivatives)
    for radius, derivatives in zip(radii, measured):
        if periodic:
            # Exact zero cumulants have no relative error. Scale their
            # absolute residual by the cash units of the contour calculation.
            duration = kernel.block_seconds*kernel.period
            atol = np.where(expected == 0., 1.e-8/(duration*radius**np.arange(1,5)), 0.)
            if np.any(abs(derivatives-expected) > 1.e-6*abs(expected)+atol):
                raise ArithmeticError(f"periodic contour derivatives disagree: {derivatives}, expected {expected}")
        else:
            np.testing.assert_allclose(derivatives, expected, rtol=1.e-6, atol=2.e-8)
    return measured


def verify_acceptance():
    kernel = acceptance_kernel()
    cumulants = kernel.cumulants()
    inv = kernel.inventory_stats()
    tails = kernel.exponents()
    values = [*cumulants, tails["loss_rate"], tails["drawdown_rate"],
              float(inv["rms"]), inv["relaxation_seconds"]]
    for value, target in zip(values, [.7967,1.3430,-.3162,8.529,.1961,.7388,1.654,3.062]):
        tolerance = .5 * 10**(math.floor(math.log10(abs(target)))-2)
        if abs(value-target) > tolerance:
            raise AssertionError(f"seven-state target {target} failed: {value}")
    np.testing.assert_allclose(sum(kernel.mean_channels().values()), cumulants[0], rtol=1e-12)
    derivatives = check_cauchy_derivatives(kernel, (.05,.09))
    sim = validate_finite(kernel, 4., 3, (-.6,-.45,-.3,-.15,.15,.3,.45,.6),
                          paths=500000, seed=20261211,
                          strict_loss_targets=(("tabulated strict loss",.0437),),
                          tabulated_mgfs=((-.6,.3065),(.6,16.958)))
    if not sim["passed"]:
        raise AssertionError(f"seven-state simulation failed on retry: {sim['attempts'][-1]}")
    return values, derivatives, sim


def validate_worked():
    from dataclasses import replace
    maker = GaussianBlockMaker()
    for point in (maker, replace(maker, posted=16., noise=.12, fee=.02),
                  replace(maker, posted=45., offset=.8, interval=20., noise=.3, fee=-.008)):
        closed = point.closed()
        kernel = point.kernel()
        raw = kernel.cumulants()
        np.testing.assert_allclose(raw[:2], [closed["mu"],closed["variance"]], rtol=1e-10)
        # Higher Gaussian cumulants vanish; compare to the natural cash scale
        # of each raw moment rather than dividing by a zero target.
        scale = sqrt(closed["variance"]*point.interval) + abs(closed["mu"]*point.interval)
        for k in (3,4):
            np.testing.assert_allclose(raw[k-1]*point.interval/scale**k, 0., atol=1e-12)
        for h in (point.interval, 2.5*point.interval):
            for tilt in (-.03,-.015,.015,.03):
                target = tilt*math.floor(h/point.interval)*point.filled*point.net
                target += .5*h*closed["variance"]*tilt**2
                np.testing.assert_allclose(kernel.finite(h,tilt,initial=1,log=True),
                                           target, atol=1e-11, rtol=1e-11)
        roots = kernel.exponents()
        for field in ("loss_rate","drawdown_rate"):
            np.testing.assert_allclose(roots[field],closed[field],rtol=1e-7)
        for name,field in dict(size="posted",vol="noise",toxicity="toxicity",
                               flow="offered_flow",fees="fee",interval="interval").items():
            primitive = getattr(point, field)
            change = 1e-5
            plus = replace(point, **{field:primitive*(1+change)}).kernel().mean_channels()
            minus = replace(point, **{field:primitive*(1-change)}).kernel().mean_channels()
            actual = (sum(plus.values()) - sum(minus.values()))/(2*change*closed["mu"])
            np.testing.assert_allclose(actual,closed["elasticity"][name],rtol=1e-7,atol=1e-9)
    sim = validate_finite(maker.kernel(), 6*maker.interval, 1,
                          (-.03,-.0225,-.015,-.0075,.0075,.015,.0225,.03),
                          paths=350000,seed=74251)
    if not sim["passed"]:
        raise AssertionError(f"Gaussian-block simulation failed on retry: {sim['attempts'][-1]}")
    return sim


def verify_observation_clock():
    """A shared decision clock admits delayed feeds and rejects future reports."""
    for period, n in ((.1, 3), (2/3, 7), (1/3, 9)):
        window = MessageWindow(period, 1)
        reset = float(n*_decimal(period))
        early = math.nextafter(reset, -math.inf)
        if (window.bounds(early) != (n-1,reset) or not window.admit(early)
                or window.admit(early) or window.bounds(reset) != (n,float((n+1)*_decimal(period)))
                or not window.admit(reset) or window.admit(math.nextafter(reset,math.inf))):
            raise ArithmeticError("message capacity did not renew exactly at the published boundary")
    delayed = replace(market_preset("Common"), snapshot_interval=.1,
                      observation_delay=math.nextafter(.1, math.inf))
    if (current_mesh_image(0., .2, delayed) or not current_mesh_image(.1, .2, delayed)
            or current_mesh_image(.1, math.nextafter(.2, 0.), delayed)):
        raise ArithmeticError("the selected snapshot disagrees with the delivery queue")
    env = replace(market_preset("Common"), observation_delay=.1)
    for source, now in ((.2, .3), (.7, .8), (1.1, 1.2)):
        ledger = PrivateAccountImage(source, 100., False, False, 0, 0., 0.,
                                     env.trading_fee("maker"), env.trading_fee("taker"),
                                     None, env.max_messages, 2.)
        image = MarketImage(source, Touch(99, 101, 1, 1), None, None, 100., 100.,
                            ((99, 1),), ((101, 1),), (), account=ledger)
        for side, price in (("bids", 99), ("asks", 101)):
            def changed(levels):
                return image._replace(**{side: levels}).best_two_levels()
            for invalid in ((), ((price, 2),), ((price, 1), (price, 1)),
                            ((price, 1), (100, 2)), ((price, 1), (2*price-100, 0))):
                if changed(invalid) is not None:
                    raise ArithmeticError("inconsistent outside depth passed the two-level check")
            pair = changed(((np.uint8(price), 1), (np.uint8(2*price-100), 2)))
            first, second = pair[0 if side == "bids" else 1]
            if first[0] - second[0] != 100-price:
                raise ArithmeticError("outside depth lost its signed price priority")
        fill = OrderNotice(source, 1, "maker_fill", 1, 99, 1, 0)
        narrow = fill._replace(side=np.uint8(1), tick=np.uint8(99),
                               fill_lots=np.uint8(1), remaining=np.uint8(0))
        sweep = TouchDepletion(source, np.uint8(1))
        signed = delivered_fill(narrow, now, env)
        if (signed != fill or -signed.side != -1 or signed.remaining - signed.fill_lots != -1
                or -delivered_depletion_side(sweep, now, env) != -1):
            raise ArithmeticError("an unsigned report changed the side or remaining exposure")
        book = PathObservation(now, image, env.grid.lot, (), (fill,), (), (), last_fill=fill)
        portfolio = PortfolioObservation(now, {"P1": book}, (), (), None)
        early = math.nextafter(now, -math.inf)
        if (portfolio.decision_book("P1") is not book or new_cohort_image(book, env) is not image
                or not delivered_fill(fill, now, env)):
            raise ArithmeticError("a delivered ledger or execution was dropped at equality")
        if (portfolio._replace(time=early).decision_book("P1") is not None
                or new_cohort_image(book._replace(time=early), env) is not None
                or delivered_fill(fill, early, env)
                or delivered_depletion_side(sweep, early, env) is not None
                or delivered_depletion_side(sweep._replace(taker_side=True), now, env) is not None
                or delivered_fill(fill._replace(status="expired"), now, env)):
            raise ArithmeticError("a mismatched clock or undelivered execution was admitted")
        for invalid in (book._replace(orders=None), book._replace(inventory=float("nan")),
                        book._replace(image=image._replace(own_displayed=None)),
                        book._replace(image=image._replace(perp_mark=True))):
            if fixed_band_orders(invalid, env, "maker", 3, .5, lambda *_: (1, 1)):
                raise ArithmeticError("an incomplete report or unusable value admitted a quote")
        for account in (None, ledger._replace(source=now), ledger._replace(stopped=True),
                        ledger._replace(stopped=None), ledger._replace(tier_eligible=None),
                        ledger._replace(message_reset=source), ledger._replace(message_reset=float('nan')),
                        ledger._replace(message_slots=True), ledger._replace(message_slots=-1),
                        ledger._replace(message_slots=env.max_messages+1),
                        ledger._replace(tier_eligible=True), ledger._replace(tier_eligible=True, fee_until=source),
                        ledger._replace(tier_eligible=True, fee_until=2., maker_fee=None)):
            if new_cohort_image(book._replace(image=image._replace(account=account)), env) is not None:
                raise ArithmeticError("an unavailable or inconsistent account admitted a new order")


def verify_service_clock():
    """Check the dated appointment grid and two distinct forms of rounding at a cutoff."""
    for law, slot in ((ContinuationSession(20., 9, 1, .875, 8., .875, .875), 1/18),
                      (PairedSession(30., 1, .9, .94, 9., .75), 1/38),
                      (RecoverySession(24., 16, 5, 5, .875, 6.), 1/3),
                      (TurnoverSession(20., .25), 1/3),
                      (TransmissionSession(40., .75, .875, .92), 1/3),
                      (FundingSession(60., .5, .75), 1/3),
                      (CapacitySession(20., 3, .25, 1/16, 15/16), 1/3)):
        try:
            replace(law, slot=slot)
        except ValueError as exc:
            if "quarter-slot" not in str(exc):
                raise
        else:
            raise ArithmeticError("a rounded service calendar permitted entry")
        fractional = replace(law, slot=.004)
        if not fractional.supports_visit(fractional.at(law.slots*21599)):
            raise ArithmeticError("a millisecond delivery grid was lost at a later visit")

    # Decimal subtraction of the rounded callback gives an apparent overrun.
    # Both tickets actually reach the matcher at their inclusive deadlines.
    env = replace(recovery_preset("check", long_probability=.25, slot=1.),
                  effect_delay=.6010929262432151)
    if not env.customer_demand.supports_lag(env, .1489070737567849, (1, 3)):
        raise ArithmeticError("a valid reduction at the cutoff was dropped")

    # Both transmission appointments must reach their three-quarter cutoff.
    # In the second case only the closing callback rounds past its deadline.
    env = replace(transmission_preset("check", slot=10., loading=.92), effect_delay=3.000000000000001)
    if not env.customer_demand.supports_lag(env, 1.999999999999999, (1, 2)):
        raise ArithmeticError("transmission reduction at exact matcher equality was dropped")
    env = replace(transmission_preset("check", loading=.92), effect_delay=6.00400000000001)
    lag = 13.99599999999999
    if (not env.customer_demand.supports_lag(env, lag, (1,))
            or env.customer_demand.supports_lag(env, lag, (1, 2))):
        raise ArithmeticError("the transmission opening ignored an infeasible reduction")

    # No slack remains even when a positive lag rounds away at dispatch.
    env = replace(continuation_preset("check", arrival=.875), effect_delay=15.)
    law = env.customer_demand
    if (not law.supports_lag(env, 0., (2, 4))
            or law.supports_lag(env, math.nextafter(0., 1.), (2, 4))):
        raise ArithmeticError("reservation lost a positive lag at the service deadline")

    # The first two calls fit but the last effect rounds past the cutoff.
    env = replace(capacity_preset("check", distance=4, regular=.25),
                  effect_delay=10.217893381640712)
    law = env.customer_demand
    lag = 4.782106618359288
    if (not law.supports_lag(env, lag, (0, 2)) or law.supports_lag(env, lag, (0, 2, 4))
            or not law.supports_lag(env, 4.78, (0, 2, 4))):
        raise ArithmeticError("the last service reservation used the wrong effect date")


def verify_policy_execution():
    """A fee-adjusted limit meets a displaced book in a single reduced batch.

    Compare fixed-start gains and next inventories to a direct cash ledger.
    Reflecting the book interchanges the buy and sell roles. There is sufficient
    contra depth for the one-lot IOC, even when the outside event arrives first.
    """
    from dataclasses import replace

    if _integer(np.timedelta64(1, "ns")) or _reported_number(np.timedelta64(0, "s")):
        raise ArithmeticError("market quantities cannot be NumPy duration objects")
    decimal_grid = Grid(np.uint8(64), np.float32(.1), minimum_size=np.float16(.1))
    for field in ("tick", "lot", "price_origin", "minimum_size", "minimum_notional"):
        for value in (math.nan, math.inf, -math.inf, True, np.bool_(False)):
            try:
                replace(decimal_grid, **{field: value})
            except ValueError:
                continue
            raise ArithmeticError(f"invalid grid {field} accepted")
    small = replace(market_preset("Common"), grid=decimal_grid, size_benchmark=np.float16(.1),
                    half_spread=128., depth_imbalance=0)
    touch = small.outside_book(6400., 0., 1)
    if ((touch.bid, touch.ask) != (98, 102) or small.size_benchmark != .1
            or decimal_grid.lot != .1 or not decimal_grid.admits(1, 98)):
        raise ArithmeticError("grid representation changed the spread or the one-lot minimum")
    for invalid in (dict(max_orders=1.5), dict(max_messages=None), dict(size_law=((True, 1.),)),
                    dict(size_law=((1, True),)), dict(informed_probability=True),
                    dict(informed_by_size=((1, np.bool_(True)),))):
        try:
            replace(small, **invalid)
        except ValueError:
            continue
        raise ArithmeticError(f"invalid capacity or flow law accepted: {invalid}")
    typed = replace(small, half_spread=np.float16(.2), hit_intercept=np.float32(.7),
                    kappa=np.uint8(1), stress_switch_rate=np.uint8(1),
                    size_law=((1, np.float32(.3)), (2, np.float32(.7))),
                    informed_by_size=((2, np.float16(.4)),), informed_probability=np.float16(.1))
    if (typed.touch_rate != .7*exp(-.2)
            or typed.reached_lots(2, 0, exact=True) != (Fraction(17, 10), Fraction(59, 100))
            or sign_transition_probability(np.uint8(1), np.float32(.2)) != -.5*expm1(-.4)):
        raise ArithmeticError("flow rates or reached shares changed under narrow numeric inputs")
    narrow = Touch(np.uint8(96), np.uint8(104), np.uint8(200), np.uint8(200))
    if narrow.weighted_mid(Grid(1.)) != 100. or narrow.bid - narrow.ask != -8:
        raise ArithmeticError("narrow outside levels changed tick or size arithmetic")

    # A partial payment reduces both settled cash and the bid commitment.
    # The released lot cannot also finance the other asset's outstanding bid.
    a, b = (MarketAccount(k, "spot", Grid(.25), 0., 4., 0., .5) for k in ("A","B"))
    wallet = SharedSpotQuote({"A1": a, "B1": b}, 1.)
    if not a.reserve(1, Instruction(1,"post_only",1,2), Fee(.125), 1.):
        raise ArithmeticError("funded shared bid was rejected")
    a.fill(1,1,1,Fee(.125),1.,1.)
    bid = Instruction(1,"post_only",1,1)
    b.add_cash(-2.**-70)
    if wallet.statement(1.).free_for_bids >= .25 or b.can_reserve(1,bid,Fee(),1.):
        raise ArithmeticError("a rounded balance financed an uncovered second bid")
    b.add_cash(2.**-70)
    if not b.reserve(1,bid,Fee(),1.) or wallet.can_spend(2.**-70):
        raise ArithmeticError("shared bid did not consume exactly the last free cash")

    # Two shorts require exactly 255.75 in cash at this mark. The next
    # smaller funding transfer differs only in the residual after posting.
    tie = -.019375
    for rate in (math.nextafter(tie, -math.inf), tie, math.nextafter(tie, math.inf)):
        market = replace(market_preset("Common"), capital_mark=100.,
                         funding_base=rate, funding_cap=.0273)
        account = MarketAccount("A", "perpetual", Grid(1.), -3., 3., -2., 259.625)
        account.apply_funding(market, 0.)
        if account.breached(116.25) != (rate < tie):
            raise ArithmeticError("funding at the maintenance boundary changed the stop")

    # A terminal report can precede a new statement even with no forced fill.
    for status in ("risk_reject", "account_closed", "liquidation_cancel"):
        market = replace(market_preset("Common"), observation_delay=.125)
        path = _MarketDriver(market, "perpetual", 0, True, 128, 64, False)
        path.publish_image()
        path.publish(OrderNotice(.0625, 1, status, -1, None, 0, 0))
        for now in (.125, .1875, .21875):
            path.now = now
            view = path.observation()
            stopped = now >= .1875 and status != "risk_reject"
            if (view.image.account.stopped or view.last_fill is not None
                    or len(view.notices) != int(now == .1875)
                    or (delivered_account_image(view, market) is None) != stopped):
                raise ArithmeticError("lost or anticipated a private stop between statements")

    def reservations(snapshot, env, mode):
        return Reservations(snapshot.reference, snapshot.reference, 1., 1.)

    for tick, slope, duration in ((.25, .8, 1.), (.125, .6, .5), (.5, 1.4, 2.)):
        spread = 2 * tick
        price = 16 * tick
        intercept = .4 / duration
        cost = tick / 32
        env = replace(market_preset("Common"), name="Reduced one-visit check",
                      grid=Grid(tick), half_spread=spread, capital_mark=price,
                      hit_intercept=intercept, kappa=slope, sigma=0., informed_move=0.,
                      maker_fee=tick/4, taker_fee=tick/2, new_cost=cost,
                      dislocation=2*spread, reversion=0., decision=duration,
                      observation_delay=duration/4, effect_delay=duration/4)
        model = BatchOpportunity(duration, 0, 2, subdivisions=1)
        states = model.states()
        side_visit = -expm1(-2 * intercept * exp(slope * spread) * duration) / 2
        # Distance to effective best on the two sides is seven ticks and
        # one tick, respectively, measured from the opposite outside touch.
        deep_hit = side_visit * exp(-7 * slope * tick)
        inside_hit = side_visit * exp(-slope * tick)
        for sign in (-1, 1):
            start = states.index((1, sign, 0))
            # In the high book the inside quote sells; in the low book it buys.
            deep_gain = tick - env.maker_fee
            inside_gain = 3 * tick - env.maker_fee
            cross_gain = spread - env.taker_fee
            outcomes = {
                "maker": ((deep_hit, sign, deep_gain),
                          (inside_hit, -sign, inside_gain),
                          (1-deep_hit-inside_hit, 0, 0.)),
                "taker": ((1., -sign, cross_gain),),
                "mixed": ((deep_hit, 0, cross_gain + deep_gain),
                          (1-deep_hit, -sign, cross_gain)),
            }
            for mode, branches in outcomes.items():
                kernel = compile_policy(model, states, env, mode, reservations)
                charge = cost if mode == "taker" else 2 * cost
                law = np.zeros(len(states))
                for probability, position_change, gain in branches:
                    law[states.index((1 + position_change, sign, 0))] += probability
                np.testing.assert_allclose(kernel.matrix()[start], law, atol=1e-14)
                direct = sum(prob * (gain-charge) for prob, _, gain in branches)
                np.testing.assert_allclose(kernel.finite_mean(duration, start), direct, atol=1e-14)
                for tilt in (-1., -.4, .4, 1.):
                    target = sum(prob * exp(tilt*(gain-charge)) for prob, _, gain in branches)
                    actual = kernel.finite(duration, tilt, initial=start)
                    np.testing.assert_allclose(actual, target, rtol=1e-12)


# Finite-horizon distributions and joint moments


_QUANTILES = (.01, .05, .50, .95, .99)
_DAY = 86400.
_KEYS = ((0, 0), (1, 0), (0, 1), (2, 0), (1, 1), (0, 2), (3, 0), (1, 2), (0, 3), (4, 0), (0, 4))
_SPLITS = {key: [(a, (key[0] - a[0], key[1] - a[1])) for a in _KEYS
                if a[0] <= key[0] and a[1] <= key[1] and
                (key[0] - a[0], key[1] - a[1]) in _KEYS] for key in _KEYS}


def _start(kernel, initial):
    if isinstance(initial, str):
        if initial != 'stationary':
            raise ValueError("unknown initial law")
        return kernel.stationary()
    if isinstance(initial, (int, np.integer)):
        if not 0 <= initial < kernel.n:
            raise ValueError("invalid initial state")
        p = np.zeros(kernel.n)
        p[initial] = 1
        return p
    p = np.asarray(initial, dtype=float)
    if (p.shape != (kernel.n,) or not np.isfinite(p).all() or min(p) < 0 or
            not np.isclose(p.sum(), 1, rtol=0, atol=1e-13)):
        raise ValueError("initial law must be a probability vector")
    return p / p.sum()





def _means(k, T, p):
    n = k.n
    a = np.column_stack((k.wealth_drift, k.price_drift))
    y = np.column_stack((k._block_cash, k.move))
    local = np.zeros_like(a)
    np.add.at(local, k.source, k.weight[:, None] * y)
    if k.block_seconds is not None:
        # Full-step cash already includes the old phase's holding drift.
        # A partial final step accrues both components of a separately.
        local[:,1] += k.block_seconds*k.price_drift
    if k.irreducible:
        P = k.matrix()
        pi = k.stationary()
        if k.block_seconds is None:
            rate = a + local
            mu = _checked_product(pi, rate)
            Q = P.copy()
            Q[-1, :] = pi
            rhs = mu - rate
            rhs[-1] = 0.
            h = np.linalg.solve(Q, rhs)
            if T >= k.relaxation():
                return T * mu + _checked_product(p, h) - _checked_product(_checked_product(p, _matrix_exponential(T * P)), h)
        else:
            N, part = k._block_time(T)
            step = local
            mu = _checked_product(pi, step)
            Q = np.eye(n) - P
            Q[-1, :] = pi
            rhs = step - mu
            rhs[-1] = 0.
            h = np.linalg.solve(Q, rhs)
            if N >= 2:
                return N * mu + _checked_product(p, h) + _checked_product(_checked_product(p, _checked_power(P, N)), part * a - h)
    A = np.zeros((n + 2, n + 2))
    A[:n, :n] = k.matrix()
    if k.block_seconds is None:
        A[:n, n:] = a + local
        return _checked_product(p, _matrix_exponential(T * A)[:n, n:])
    N, part = k._block_time(T)
    A[:n, n:] = local
    A[n:, n:] = np.eye(2)
    op = _checked_power(A, N)
    return _checked_product(p, op[:n, n:] + _checked_product(part * op[:n, :n], a))


def _coeff(means, cov):
    """Coefficients of the bivariate joint Gaussian MGF for each row or edge."""
    out = {(0, 0): np.ones(len(means))}
    for i, j in _KEYS[1:]:
        if i:
            v = means[:, 0] * out[i - 1, j]
            if i > 1:
                v += cov[:, 0, 0] * out[i - 2, j]
            if j:
                v += cov[:, 0, 1] * out[i - 1, j - 1]
            out[i, j] = v / i
        else:
            v = means[:, 1] * out[0, j - 1]
            if j > 1:
                v += cov[:, 1, 1] * out[0, j - 2]
            out[0, j] = v / j
    return out


def _multiply(A, B):
    return {k: sum((_checked_product(A[a], B[b]) for a, b in _SPLITS[k])) for k in _KEYS}


def _normalized(A):
    # Jointly rescale each conditional MGF by its computed zero-tilt mass.
    base = A[0, 0].sum(axis=1)
    if np.any(base <= 0) or not np.isfinite(base).all():
        raise FloatingPointError("moment kernel lost stochastic mass")
    return {k: v / base[:, None] for k, v in A.items()}


def _identity(n):
    out = {k: np.zeros((n, n)) for k in _KEYS}
    out[0, 0] = np.eye(n)
    return out


def _semigroup(K, T, continuous):
    n = len(K[0, 0])
    result = _identity(n)
    if continuous:
        size = T * sum(np.linalg.norm(v, 1) for v in K.values())
        if not np.isfinite(size):
            raise FloatingPointError("unrepresentable jet generator")
        squares = max(0, math.ceil(math.log2(size) + 1)) if size else 0
        H = {k: v * T * 2.**(-squares) for k, v in K.items()}
        term = _identity(n)
        for j in range(1, 48):
            term = {k: v / j for k, v in _multiply(term, H).items()}
            for k in _KEYS:
                result[k] += term[k]
            if sum(np.linalg.norm(v, 1) for v in term.values()) < 2e-17:
                break
        result = _normalized(result)
        for _ in range(squares):
            result = _normalized(_multiply(result, result))
    else:
        H = K
        steps = int(T)
        while steps:
            if steps & 1:
                result = _normalized(_multiply(result, H))
            steps //= 2
            if steps:
                H = _normalized(_multiply(H, H))
    return result



def _repeat_product(value, count, multiply):
    """Compose a positive number of identical run segments."""
    if count < 1:
        raise ValueError("positive run length required")
    result = None
    while count:
        if count & 1:
            result = value if result is None else multiply(result, value)
        count //= 2
        if count:
            value = multiply(value, value)
    return result


def _log_matrix_product(a, b):
    """Multiply positive operators whose entries are stored as logarithms."""
    out = np.full_like(a, -np.inf)
    with np.errstate(over="raise", invalid="raise", under="ignore"):
        for j in range(a.shape[1]):
            np.logaddexp(out, a[:, j, None] + b[None, j, :], out=out)
    return out


def _ordered_cycle_classes(transition, accessible):
    """Cyclic communicating classes in path order on the reachable cycle boundary."""
    # Positive-length reachability omits singleton vertices without a return.
    reach = transition[np.ix_(accessible, accessible)] > 0.
    for k in range(len(reach)):
        reach |= reach[:, k, None] & reach[None, k, :]
    groups = []
    for i in np.flatnonzero(np.diag(reach)):
        group = np.flatnonzero(reach[i] & reach[:, i])
        if group[0] == i:
            groups.append(group)
    # If every pair can occur on one path, the earlier class can reach
    # strictly more vertices. Incomparable branches need separate loss bounds.
    groups.sort(key=lambda g: -np.count_nonzero(reach[g[0]]))
    if any(not reach[a[0], b[0]] for a, b in zip(groups, groups[1:])):
        raise ValueError("incomparable cyclic classes need separate loss bounds")
    return tuple(accessible[g] for g in groups)


class PeriodicKernel:
    """Finite-horizon composition of block AdditiveKernels on one labelled grid.

    The schedule repeats (phase key, number of equal-duration steps) in order.
    start_step is the zero-based index of the first step. The caller derives
    each conditional physical law, including the paid cash at its boundary.
    """

    def __init__(self, kernels, schedule, *, start_step=0, ordered_cycles=False):
        if not isinstance(ordered_cycles, bool):
            raise TypeError("ordered_cycles must be a boolean")
        self.ordered_cycles = ordered_cycles
        self.kernels = dict(kernels)
        if not self.kernels or not all(isinstance(k, AdditiveKernel) for k in self.kernels.values()):
            raise ValueError("provide at least one labelled block AdditiveKernel")
        self.first = next(iter(self.kernels.values()))
        self.n, self.block_seconds, self.labels = self.first.n, self.first.block_seconds, self.first.labels
        if self.block_seconds is None or any(
                (k.n, k.block_seconds, k.labels) != (self.n, self.block_seconds, self.labels)
                for k in self.kernels.values()):
            raise ValueError("phases need common state indices, channel labels and positive step duration")
        runs = []
        for key, length in schedule:
            if (isinstance(length, (bool, np.bool_)) or not isinstance(length, (int, np.integer))
                    or length < 1 or key not in self.kernels):
                raise ValueError("use declared phase keys and positive integer run lengths")
            if runs and runs[-1][0] == key:
                runs[-1] = (key, runs[-1][1] + int(length))
            else:
                runs.append((key, int(length)))
        if {key for key, length in runs} != set(self.kernels):
            raise ValueError("every phase must occur in the schedule")
        _dense_budget(self.n + 2)
        self.runs = tuple(runs)
        self.period = sum(length for key, length in runs)
        if isinstance(start_step, (bool, np.bool_)) or not isinstance(start_step, (int, np.integer)):
            raise ValueError("start_step must be an integer clock offset")
        self.start_step = int(start_step) % self.period
        self._fixed_cycle = None
        if all(k._fixed_step is not None for k in self.kernels.values()):
            self._fixed_cycle = sum(length*self.kernels[key]._fixed_step for key,length in self.runs)

        self._independent_atoms = self.n == 1 and all(k._exact_atoms for k in self.kernels.values())

    def _calendar_cumulants(self, horizon, steps, residual, end):
        """Singleton phases. Add paid cumulants before rounding offsetting visits."""
        total = self._ordered(steps, np.zeros(4, dtype=object),
                lambda k: np.array(k._single_block_cumulants(4, k.block_seconds), dtype=object),
                lambda x,y:x+y, lambda x,n:x*n, 256)
        if residual:
            total[0] += _partial_cash(end, horizon, steps, residual)
            total[1] += (Fraction(horizon)-steps*Fraction(self.block_seconds))*Fraction(end.cov[0,0,0])
        return np.array(total, dtype=float)

    def _fixed_cash(self, horizon, steps, residual, end):
        total = self._ordered(steps, Fraction(0), lambda k:k._fixed_step,
                              lambda a,b:a+b, lambda value,n:value*n, 64)
        return total + _partial_cash(end, horizon, steps, residual)

    def _clock(self, horizon, initial):
        if isinstance(initial, str):
            raise ValueError("supply a state or a phase-specific initial distribution")
        p = _start(self.first, initial)
        T = float(horizon)
        if not 0 <= T < np.inf:
            raise ValueError("horizon must be finite and nonnegative")
        # A partial step belongs to the phase following all completed steps.
        index = (self.start_step + math.floor(T/self.block_seconds)) % self.period
        for key, length in self.runs:
            if index < length:
                end = self.kernels[key]
                break
            index -= length
        steps, residual = end._block_time(T)
        return p, steps, residual, end

    def _ordered(self, steps, identity, matrix, product, power, bytes_per_matrix):
        # The prefix and tail can create at most two split runs apiece.
        cache_size = len(set(self.runs)) + 4
        if (cache_size + 16) * bytes_per_matrix > 8 * 1024**3:
            raise MemoryError("periodic dense workspace exceeds 8 GiB; reduce the phase grid")
        if power is None:
            power = lambda value, count: _repeat_product(value, count, product)
        cache = {}

        def span(lo, hi):
            cursor, value = 0, None
            for key, length in self.runs:
                repeat = min(cursor + length, hi) - max(cursor, lo)
                if repeat > 0:
                    pair = (key, repeat)
                    if pair not in cache:
                        cache[pair] = power(matrix(self.kernels[key]), repeat)
                    value = cache[pair] if value is None else product(value, cache[pair])
                cursor += length
                if cursor >= hi:
                    break
            return value

        first = min(steps, self.period-self.start_step) if self.start_step else 0
        value = span(self.start_step, self.start_step+first) if first else None
        cycles, tail = divmod(steps-first, self.period)
        if cycles:
            full = power(span(0, self.period), cycles)
            value = full if value is None else product(value, full)
        if tail:
            last = span(0, tail)
            value = last if value is None else product(value, last)
        return identity if value is None else value

    def finite(self, horizon, theta=0., price_tilt=0., *, initial=0, terminal=None, log=False):
        """Finite marked transform with an optional terminal weight by state.

        For a real tilt use nonnegative ordinary terminal weights. Log-space
        propagation retains rare endpoint mass and excludes unreachable states.
        Complex transforms use ordinary checked matrices, e.g. for a Fourier
        inversion. This method supplies no asymptotic or intrastep passage law.
        """
        p, steps, residual, end = self._clock(horizon, initial)
        if not (np.isfinite(theta) and np.isfinite(price_tilt)):
            raise ValueError("tilts must be finite")
        real = not (np.iscomplexobj(theta) or np.iscomplexobj(price_tilt))
        weights = np.ones(self.n) if terminal is None else np.asarray(terminal)
        if weights.shape != (self.n,) or not np.isfinite(weights).all():
            raise ValueError("terminal weights must be finite, one per state")
        if real and (np.iscomplexobj(weights) or np.any(weights < 0)):
            raise ValueError("a real tilt requires nonnegative real terminal weights")
        if log and not real:
            raise ValueError("a complex transform has no unwrapped real logarithm")
        if self._fixed_cycle is not None and price_tilt == 0 and np.all(weights == 1):
            cash = float(self._fixed_cash(horizon, steps, residual, end))
            with np.errstate(over="raise", invalid="raise", under="ignore"):
                return theta*cash if log else np.exp(theta*cash)
        if price_tilt == 0 and np.all(weights == 1):
            if theta == 0 or all(k.zero_cash_increments() for k in self.kernels.values()):
                return 0. if log else 1.
        _dense_budget(self.n)
        end_growth = residual * end._parts(theta, price_tilt)[0] if residual else 0.
        if real:
            def marked(k):
                _, _, marks = k._parts(theta, price_tilt)
                values = np.log(k.weight) + marks
                if not np.isfinite(values).all():
                    raise FloatingPointError("unrepresentable phase log weights")
                out = np.full((self.n, self.n), -np.inf)
                np.logaddexp.at(out, (k.source, k.destination), values)
                return out

            identity = np.full((self.n, self.n), -np.inf)
            np.fill_diagonal(identity, 0.)
            op = self._ordered(steps, identity, marked, _log_matrix_product, None, identity.nbytes)
            with np.errstate(divide="ignore", under="ignore", over="raise", invalid="raise"):
                left = np.logaddexp.reduce(np.log(p)[:, None] + op, axis=0)
                result = np.logaddexp.reduce(left + np.log(weights) + end_growth)
                if log:
                    return float(result)
                value = float(np.exp(result))
                if value == 0. and np.isfinite(result):
                    raise FloatingPointError("positive transform underflowed; request log=True")
                return value

        identity = np.eye(self.n, dtype=complex)
        op = self._ordered(steps, identity, lambda k: k.matrix(theta, price_tilt),
                           _checked_product, _checked_power, identity.nbytes)
        with np.errstate(over="raise", under="ignore", invalid="raise"):
            return _checked_product(_checked_product(p, op), weights * np.exp(end_growth))

    @property
    def inventory(self):
        return self.first.inventory

    def _scaled_product(self, steps, matrix, dimension):
        """Multiply calendar-ordered matrices, separating a common logarithmic scale."""
        def normalize(value, shift):
            norm = float(np.max(np.abs(value), initial=0.))
            if norm == 0.:
                return value, 0.
            return value / norm, shift + math.log(norm)

        def product(left, right):
            a, x = left
            b, y = right
            return normalize(_checked_product(a, b), x+y)

        def power(item, count):
            return _repeat_product(normalize(*item), count, product)

        unit = np.eye(dimension)
        return self._ordered(steps, (unit, 0.), matrix, product, power, 2*unit.nbytes)

    def operating_statistics(self, initial):
        """Cumulants and channel/inventory rates of an accessible repeated cycle.

        Each step retains its own jointly marked transition law. The zero-tilt
        product selects the accessible class at the declared cycle boundary.
        An acyclic entry prefix stays in fixed-start finite-horizon calculations.
        With ordered_cycles, retain earlier cyclic components in initial
        loss rates and the mixing time, even when their ordinary mass decays.
        """
        if self.inventory is None or any(not np.array_equal(k.inventory, self.inventory)
                                        for k in self.kernels.values()):
            raise ValueError("periodic phases must share the same inventory coordinates")
        n, width = self.n, len(self.labels)
        duration = self.period*self.block_seconds
        start = _start(self.first, initial)
        # The upper-right block accumulates occupation and cash on each step.
        size = 2*n + width + 1
        eye = np.eye(size)
        def rewards(k):
            op = eye.copy()
            op[:n, :n] = k.matrix()
            op[:n, n:2*n] = np.eye(n)*k.block_seconds
            op[:n, 2*n:-1] = k._reward_rates()*k.block_seconds
            variation = np.bincount(k.source, weights=k.weight*abs(k.gain), minlength=n)
            op[:n, -1] = variation + k.block_seconds*abs(k.wealth_drift)
            return op
        cycle = self._ordered(self.period, eye, rewards, _checked_product,
                              _checked_power, eye.nbytes)
        transition = cycle[:n, :n]
        rows = transition.sum(axis=1)
        if not np.allclose(rows, 1., rtol=0., atol=1.e-10):
            raise FloatingPointError("zero-tilt cycle lost transition mass")
        transition = transition / rows[:, None]
        i, j = np.nonzero(transition)
        boundary = AdditiveKernel(n, i, j, transition[i,j], np.zeros(len(i)),
                                  np.zeros(len(i)), block_seconds=duration, inventory=self.inventory)
        accessible, sub = boundary._reachable_kernel(np.flatnonzero(start))
        # A path can vanish below floating-point range even when all row
        # sums round to one. Check both endpoint and intracycle support.
        observed = cycle[accessible, :2*n] > 0.
        if not observed.all():
            unit = np.eye(n, dtype=bool)

            def support(k):
                return k.matrix() > 0., unit

            def compose(left, right):
                end, seen = left
                return end @ right[0], seen | (end @ right[1])

            endpoints, visits = self._ordered(self.period, (unit, np.zeros_like(unit)),
                                              support, compose, None, 2*unit.nbytes)
            if (not np.array_equal(endpoints[accessible], observed[:, :n])
                    or not np.array_equal(visits[accessible], observed[:, n:])):
                raise FloatingPointError("cycle lost a reachable transition or inventory state")
        if self.ordered_cycles:
            groups = _ordered_cycle_classes(transition, accessible)
            ids = groups[-1]
            closed = boundary._closed_subkernel(ids)
        else:
            recurrent, closed = sub.long_run_class()
            ids = accessible[recurrent]
            groups = (ids,)
        pi = closed.stationary()
        occupation = _checked_product(pi, cycle[ids, n:2*n])/duration
        rates = _checked_product(pi, cycle[ids, 2*n:-1])/duration
        absolute_rate = _checked_product(pi, cycle[ids, -1])/duration
        mean = math.fsum(rates)
        if self._fixed_cycle is not None:
            mean = float(self._fixed_cycle/(self.period*Fraction(self.block_seconds)))
            if width == 1:
                rates[0] = mean
        if abs(occupation.sum()-1.) > 1.e-10:
            raise FloatingPointError("cycle residence times do not sum to its duration")
        occupation /= occupation.sum()
        # Center cash before taking fourth powers to avoid cancellation of
        # large powers of the deterministic mean earned during a long cycle.
        def jets(k):
            cash = k._block_cash - k.block_seconds*mean
            if self._fixed_cycle is not None:
                # The total centered gain over a whole cycle is zero.
                cash.fill(0.)
            variance = k.block_seconds*k.cov[k.source,0,0]
            coeff = [np.ones_like(cash), cash]
            for degree in range(2,5):
                coeff.append((cash*coeff[-1]+variance*coeff[-2])/degree)
            return [k._aggregate(k.weight*x) for x in coeff]
        def jet_product(a,b):
            return [sum(_checked_product(a[h], b[d-h]) for h in range(d+1)) for d in range(5)]
        identity = [np.eye(n)] + [np.zeros((n,n)) for _ in range(4)]
        jet = self._ordered(self.period, identity, jets, jet_product, None, 5*n*n*8)
        restricted = [matrix[np.ix_(ids,ids)] for matrix in jet]
        # The eigenpair recurrence assumes a unit zero-tilt row sum. A
        # long product can accumulate rounding errors that dominate a
        # small fourth cumulant. Normalize all coefficients together.
        mass = restricted[0].sum(axis=1, keepdims=True)
        if not np.allclose(mass, 1., rtol=0., atol=1.e-10):
            raise FloatingPointError("zero-tilt cycle moment product lost transition mass")
        for coefficient in restricted:
            coefficient /= mass
        cumulants = _eigen_cumulants(restricted, pi, duration)
        if abs(cumulants[0]) > 1.e-10*max(absolute_rate, np.finfo(float).tiny):
            raise ArithmeticError("periodic centered edge disagrees with its cash channels")
        cumulants[0] += mean
        if all(_normal_law(k) for k in self.kernels.values()):
            # Each conditional law is the same Gaussian across its states.
            # Its variance adds across steps; higher cumulants vanish exactly.
            cumulants[1] = math.fsum(length*self.kernels[key].cov[0,0,0]
                                     for key,length in self.runs)/self.period
            cumulants[2:] = 0.

        if self._independent_atoms:
            cumulants = self._calendar_cumulants(duration, self.period, 0., self.first)/duration
            mean = cumulants[0]

        def tilted_product(theta):
            def tilted(k):
                mat, _, shift = k._scaled_block(theta, 0., False)
                # Keep the complex eigenbranch near one when a cycle earns
                # many spreads. Restore the deterministic drift after the log.
                if np.iscomplexobj(theta):
                    mat *= np.exp(-1j*theta.imag*k.block_seconds*mean)
                    shift -= theta.real*k.block_seconds*mean
                return mat, shift
            return self._scaled_product(self.period, tilted, n)

        def cycle_rates(theta):
            """Real tilted growth of each component, including survival in that component."""
            mat, scale = (transition, 0.) if theta == 0 else tilted_product(theta)
            rates = []
            for group in groups:
                radius = max(abs(np.linalg.eigvals(mat[np.ix_(group,group)])))
                if radius <= 0. or not np.isfinite(radius):
                    raise FloatingPointError("unresolved cyclic component radius")
                rates.append((scale + math.log(radius))/duration)
            if theta == 0:
                rates[-1] = 0.
            return tuple(rates)

        def spectral_rate(theta):
            if theta == 0.:
                return 0.
            if self._fixed_cycle is not None:
                if not np.isfinite(theta):
                    raise ValueError("tilts must be finite")
                return theta*mean
            if len(groups)>1 and not np.iscomplexobj(theta):
                return max(cycle_rates(theta))
            # The unique closed class supplies the analytic branch at zero.
            mat, scale = tilted_product(theta)
            eigenvalues = np.linalg.eigvals(mat[np.ix_(ids,ids)])
            ordered = np.argsort(abs(eigenvalues))
            root = eigenvalues[ordered[-1]]
            radius = abs(root)
            if radius <= 0. or not np.isfinite(radius):
                raise FloatingPointError("unresolved periodic tilted radius")
            if np.iscomplexobj(theta):
                if ((len(ids)>1 and abs(eigenvalues[ordered[-2]]) >= .95*radius)
                        or abs(np.angle(root)) > np.pi/2):
                    raise ValueError("contour does not isolate the centered periodic eigenvalue")
                return theta*mean + (scale + np.log(complex(root)))/duration
            return (scale+math.log(radius))/duration

        # Remove the stationary component *before* multiplying long runs.
        # For every zero-sum row x, the first n-1 components of xP evolve
        # with P[:-1,:-1]-P[-1,:-1]. This avoids subtracting nearly equal
        # rows of an already mixed hour-long transition matrix.
        relaxation = 0.
        if len(ids) > 1:
            def contrast(k):
                P = k.matrix()
                return P[:-1,:-1] - P[-1,:-1], 0.
            diff, scale = self._scaled_product(self.period, contrast, n-1)
            injection = np.eye(n)[ids[:-1]] - np.eye(n)[ids[-1]]
            projected = _checked_product(injection[:,:-1], diff)
            projected = np.column_stack((projected, -projected.sum(axis=1)))[:,ids[:-1]]
            radius = max(abs(np.linalg.eigvals(projected)))
            if radius:
                log_radius = scale + math.log(radius)
                relaxation = -duration/log_radius if log_radius < -32*n*np.finfo(float).eps else np.inf
        if len(groups)>1:
            decay = max(cycle_rates(0.)[:-1])
            if not decay < 0.:
                raise FloatingPointError("unresolved decay of a transient component")
            relaxation = max(relaxation, -1./decay)
        # Include intermediate states in any accessible cycle, even if the
        # strategy always returns flat at the observation boundary.
        visited = observed[:, n:].any(axis=0)
        inventory = dict(rms=np.sqrt(_checked_product(occupation, self.inventory**2)),
                         bound=np.max(abs(self.inventory[visited]),axis=0),
                         stationary=occupation, state_ids=np.arange(n), relaxation_seconds=relaxation)
        boundary_stationary = np.zeros(n)
        boundary_stationary[ids] = pi
        return dict(boundary_stationary=boundary_stationary,
                    cumulants=cumulants, channels=dict(zip(self.labels,rates)),
                    spectral_rate=spectral_rate, inventory=inventory, absolute_rate=absolute_rate,
                    cycle_classes=groups, cycle_rates=cycle_rates)

    def _means(self, p, steps, residual, end):
        n = self.n
        identity = np.eye(n+2)
        def marked(k):
            value = identity.copy()
            value[:n, :n] = k.matrix()
            local = np.zeros((n,2))
            local[:,1] = k.block_seconds*k.price_drift
            np.add.at(local, k.source, k.weight[:, None] * np.column_stack((k._block_cash, k.move)))
            value[:n, n:] = local
            return value
        op = self._ordered(steps, identity, marked, _checked_product, _checked_power, identity.nbytes)
        remaining = residual * np.column_stack((end.wealth_drift, end.price_drift))
        return _checked_product(p, op[:n, n:] + _checked_product(op[:n, :n], remaining))

    def finite_mean(self, horizon, initial=0):
        clock = self._clock(horizon, initial)
        if self._fixed_cycle is not None:
            return float(self._fixed_cash(horizon, *clock[1:]))
        if self._independent_atoms:
            return self._calendar_cumulants(float(horizon), *clock[1:])[0]
        return float(self._means(*clock)[0])

    def moments(self, horizon, initial=0):
        """Finite centered joint cash/price moments on the declared clock."""
        horizon = float(horizon)
        p, steps, residual, end = self._clock(horizon, initial)
        if horizon == 0:
            return finite_moments(self.first, 0., initial)
        means = self._means(p, steps, residual, end)
        if self._fixed_cycle is not None:
            means[0] = float(self._fixed_cash(horizon, steps, residual, end))
        center = means / horizon
        B = self.block_seconds
        scale = np.zeros(2)
        def centered_step(k):
            cash = k._block_cash - B*center[0]
            price = k.move + B*(k.price_drift[k.source]-center[1])
            if self._fixed_cycle is not None:
                cash.fill(0.)
            return np.column_stack((cash,price))
        for k in self.kernels.values():
            # Characteristic one-step size is only a change of numerical units.
            scale = np.maximum(scale, np.max(abs(centered_step(k)), axis=0))
            scale = np.maximum(scale, np.sqrt(B*np.diagonal(k.cov, axis1=1, axis2=2)).max(axis=0))
        scale = np.where(scale > 0, scale * np.sqrt(max(1., horizon/B)), 1.)

        def marked(k):
            means_step = centered_step(k) / scale
            cov = B * k.cov[k.source] / (scale[:, None] * scale)
            return {key: k._aggregate(k.weight * value) for key, value in _coeff(means_step, cov).items()}

        _dense_budget(self.n, 4)
        identity = _identity(self.n)
        op = self._ordered(steps, identity, marked, lambda a, b: _normalized(_multiply(a, b)),
                           lambda a, n: a if n == 1 else _semigroup(a, n, False),
                           len(_KEYS)*self.n**2*8)
        if residual:
            a = (np.column_stack((end.wealth_drift, end.price_drift)) - center) / scale
            if self._fixed_cycle is not None:
                a[:,0] = 0.
            terminal = _coeff(residual*a, residual*end.cov/(scale[:, None]*scale))
            op = {key: sum(op[l] * terminal[r][None, :] for l, r in _SPLITS[key])
                  for key in _KEYS}
        out = _finish_finite_moments(op, p, means, scale)
        if self._independent_atoms:
            _cash_marginal(out, self._calendar_cumulants(horizon, steps, residual, end))
        return out


def _independent_moments(k, horizon):
    """Exact one-state joint moments for independent enumerated payments."""
    n, part = k._block_time(horizon)
    elapsed = Fraction(horizon) if part else n*Fraction(k.block_seconds)
    atoms = [(p, sum(channels), Fraction(float(x)))
             for (p, channels), x in zip(k._exact_atoms, k.move)]
    mass = sum(p for p,y,x in atoms)
    my = sum(p*y for p,y,x in atoms)/mass
    mx = sum(p*x for p,y,x in atoms)/mass

    def price(j):
        return sum(p*(x-mx)**j for p,y,x in atoms)/mass

    def joint(j):
        return n*sum(p*(y-my)*(x-mx)**j for p,y,x in atoms)/mass

    # The mixed second and third cumulants add over independent visits.
    # Continuous covariance accrues during the final incomplete step too.
    m = k._single_block_cumulants(4, horizon)
    v = price(2)
    variance = n*v+elapsed*Fraction(k.cov[0,1,1])
    central = {(0,0): 1., (1,0): 0., (0,1): 0.,
               (2,0): float(m[1]), (3,0): float(m[2]), (4,0): float(m[3]+3*m[1]**2),
               (1,1): float(joint(1)+elapsed*Fraction(k.cov[0,0,1])),
               (1,2): float(joint(2)), (0,2): float(variance), (0,3): float(n*price(3)),
               (0,4): float(n*(price(4)-3*v**2)+3*variance**2)}
    means = np.array([m[0], n*mx+elapsed*Fraction(k.price_drift[0])], dtype=float)
    return dict(means=means, central=central, cumulants=np.array(m,dtype=float),
                numeric_residual=np.zeros(2))


def finite_moments(kernel, horizon, initial=0):
    """Finite cash/price means; variances and mixed central moments through W X²."""
    if isinstance(kernel, PeriodicKernel):
        return kernel.moments(horizon, initial)
    k = kernel
    T = float(horizon)
    if not 0 <= T < np.inf:
        raise ValueError("horizon must be finite and nonnegative")
    if 12 * 11 * 8 * k.n**2 > 8 * 1024**3:
        raise MemoryError("joint finite-moment dense workspace exceeds 8 GiB")
    p = _start(k, initial)
    if T == 0:
        return {'means': np.zeros(2), 'central': {key: float(key == (0, 0)) for key in _KEYS},
                'cumulants': np.zeros(4), 'numeric_residual': np.zeros(2)}
    if k.n == 1 and k._exact_atoms:
        return _independent_moments(k, T)
    means = _means(k, T, p)
    a = np.column_stack((k.wealth_drift, k.price_drift)) - means / T
    marks = np.column_stack((k._block_cash, k.move))
    normal = _normal_law(k)
    if normal:
        # Remove deterministic cash before taking powers. Keep all the
        # diffusion and its joint covariance with the price process.
        means[0] = T*k.wealth_drift[0]
        if k._fixed_step is not None:
            means[0] = float(k._fixed_cash(T))
        elif k.block_seconds is not None:
            count, _ = k._block_time(T)
            means[0] += count*k.gain[0]
        a[:,0] = 0.
        marks[:,0] = 0.
    elif k.block_seconds is not None:
        a[:,0] = -means[0]/T
    local2 = np.zeros_like(a)
    np.add.at(local2, k.source, k.weight[:, None] * marks**2)
    local2 /= k.block_seconds or 1.
    # With centered variables and per-coordinate units, long-clock terms remain
    # representable even when raw fourth moments would be almost all mean^4.
    local2 += np.diagonal(k.cov, axis1=1, axis2=2)
    tau = min(T, k.relaxation()) if k.irreducible else T
    scale = (np.sqrt(T * local2.max(axis=0)) + np.sqrt(T * tau) * abs(a).max(axis=0)
           + (np.max(abs(marks), axis=0) if len(marks) else 0))
    if k._exact_atoms and not normal:
        # A tiny net step may include a large accrual offset at settlement.
        # A final partial period retains that accrual without the payment.
        _, remaining = k._block_time(T)
        scale[0] += remaining*np.max(abs(k.wealth_drift))
    scale = np.where(scale > 0, scale, 1.)
    a = a / scale
    marks = marks / scale
    cov = k.cov / (scale[None, :, None] * scale[None, None, :])
    B = k.block_seconds
    if B is None:
        ec = _coeff(marks, np.zeros((len(marks), 2, 2)))
        K = {(0, 0): k.matrix()}
        for key in _KEYS[1:]:
            K[key] = k._aggregate(k.weight * ec[key])
        diag = np.diag_indices(k.n)
        for key, v in [((1, 0), a[:, 0]), ((0, 1), a[:, 1]), ((2, 0), cov[:, 0, 0] / 2),
                      ((1, 1), cov[:, 0, 1]), ((0, 2), cov[:, 1, 1] / 2)]:
            K[key][diag] += v
        result = _semigroup(K, T, True)
    else:
        ec = _coeff(marks + B * a[k.source], B * cov[k.source])
        K = {key: k._aggregate(k.weight * ec[key]) for key in _KEYS}
        n, part = k._block_time(T)
        result = _semigroup(K, n, False)
        if part:
            if not normal:
                a[:,0] += k.wealth_drift/scale[0]
            end = _coeff(part * a, part * cov)
            result = {key: sum(result[l] * end[r][None, :] for l, r in _SPLITS[key])
                    for key in _KEYS}
    out = _finish_finite_moments(result, p, means, scale)
    if _symmetric_start(k, p):
        out["means"][:] = 0.
        out["cumulants"][::2] = 0.
        for i,j in out["central"]:
            if (i+j) % 2:
                out["central"][i,j] = 0.
    if k._exact_atoms:
        if T == B and np.count_nonzero(p) == 1:
            _cash_marginal(out, k._single_block_cumulants(4, T, int(np.argmax(p))))
        else:
            start = k._block_inverse()[0] if isinstance(initial, str) else p
            _cash_marginal(out, k._finite_paid_cumulants(T, start))
    return out


def _cash_marginal(out, cumulants):
    """Retain the joint projection for price terms and use the independent cash law."""
    out['cumulants'] = np.asarray(cumulants, dtype=float)
    m, v, c3, c4 = out['cumulants']
    out['means'][0] = m
    out['central'].update({(2, 0): v, (3, 0): c3, (4, 0): c4+3*v*v})


def _finish_finite_moments(result, p, means, scale):
    raw = {(i, j): float(_checked_product(p, v.sum(axis=1))) * math.factorial(i) * math.factorial(j)
         for (i, j), v in result.items()}
    # Recenter the small numerical residual in the independent initial mean.
    d = np.array([raw[1, 0], raw[0, 1]])
    central = {}
    for i, j in _KEYS:
        central[i, j] = sum(math.comb(i, h) * math.comb(j, l) * (-d[0])**(i - h) *
                         (-d[1])**(j - l) * raw[h, l] for h in range(i + 1)
                         for l in range(j + 1)) * scale[0]**i * scale[1]**j
    means = means + d * scale
    var = central[2, 0]
    if var < 0:
        if abs(var) > 2e-12 * scale[0]**2:
            raise FloatingPointError("negative numerical wealth variance")
        var = central[2, 0] = 0.
    fourth = central[4, 0] - 3 * var * var
    if abs(fourth) < 64 * np.finfo(float).eps * (abs(central[4, 0]) + 3 * var * var):
        fourth = 0.
    return {'means': means, 'central': central,
            'cumulants': np.array([means[0], var, central[3, 0], fourth]),
            'numeric_residual': d * scale}


def joint_convexity(kernel, horizon, initial=0):
    """Population regression W=a+beta*X+Gamma*X²/2 over the actual finite horizon."""
    if not np.isfinite(horizon):
        return {'status': 'unavailable', 'reason': 'no finite relaxation horizon'}
    m = finite_moments(kernel, horizon, initial)
    c = m['central']
    v = c[0, 2]
    if v <= 0:
        return {'status': 'unavailable', 'reason': 'reference variance is zero'}
    sx = np.sqrt(v)
    G = np.array([[1, c[0, 3] / sx**3], [c[0, 3] / sx**3, c[0, 4] / v**2 - 1.]])
    eig = np.linalg.eigvalsh(G)
    if eig[0] <= 128 * np.finfo(float).eps * max(1, eig[-1]):
        return {'status': 'unavailable', 'reason': 'quadratic regression lacks rank', 'gram_eigenvalues': eig}
    bw, quad = np.linalg.solve(G, [c[1, 1] / sx, c[1, 2] / v])
    ey, ex = m['means']
    Gamma = 2 * quad / v
    beta = bw / sx - Gamma * ex
    return {'beta': float(beta), 'gamma': float(Gamma),
            'intercept': float(ey - beta * ex - .5 * Gamma * (v + ex**2)),
            'status': 'numeric', 'method': 'exact finite joint-moment projection',
            'gram_condition': float(eig[-1] / eig[0])}


def convexity_profile(kernel, decision_seconds, initial='stationary'):
    return {name: joint_convexity(kernel, h, initial) for name, h in
            [('decision', decision_seconds), ('relaxation', kernel.relaxation())]}


class _Table:
    """Finite atoms plus piecewise-uniform continuous bin masses in cash units."""
    def __init__(self, values=(), probabilities=(), edges=(), masses=()):
        values = np.asarray(values, dtype=float)
        probabilities = np.asarray(probabilities, dtype=float)
        edges = np.asarray(edges, dtype=float)
        masses = np.asarray(masses, dtype=float)
        if values.shape != probabilities.shape or np.any(probabilities < 0) or np.any(masses < 0):
            raise ValueError("invalid distribution mass")
        self.values, rev = np.unique(values, return_inverse=True)
        self.prob = np.bincount(rev, weights=probabilities, minlength=len(self.values)).astype(float)
        self.edges = edges
        self.masses = masses
        total = self.prob.sum() + masses.sum()
        if not np.isclose(total, 1., rtol=0, atol=2e-9):
            raise ValueError("distribution has missing probability mass")
        self.prob /= total
        self.masses = self.masses / total
        self.ap = np.r_[0., np.cumsum(self.prob)]
        self.am = np.r_[0., np.cumsum(self.prob * self.values)]
        self.bp = np.r_[0., np.cumsum(self.masses)]
        self.bm = np.r_[0., np.cumsum(self.masses * (edges[1:] + edges[:-1]) / 2)] if len(masses) else np.array([0.])

    def below(self, x, strict=True):
        i = np.searchsorted(self.values, x, side='left' if strict else 'right')
        p = self.ap[i]
        m = self.am[i]
        if len(self.masses):
            j = int(np.clip(np.searchsorted(self.edges, x, side='right') - 1, 0, len(self.masses)))
            p += self.bp[j]
            m += self.bm[j]
            if j < len(self.masses) and x > self.edges[j]:
                part = self.masses[j] * (x - self.edges[j]) / (self.edges[j + 1] - self.edges[j])
                p += part
                m += part * (x + self.edges[j]) / 2
        return float(p), float(m)

    def quantile(self, p):
        if len(self.masses) == 0:
            # Accumulation error matters for exact generalized-inverse boundaries.
            i = int(np.searchsorted(self.ap[1:], p, side='left'))
            return float(self.values[min(len(self.values) - 1, i)])
        lo = min(self.edges[0], self.values.min(initial=np.inf))
        hi = max(self.edges[-1], self.values.max(initial=-np.inf))
        for x in self.values:
            left, _ = self.below(x)
            right, _ = self.below(x, False)
            if left < p <= right:
                return float(x)
        for _ in range(70):
            mid = (lo + hi) / 2
            if self.below(mid, False)[0] >= p:
                hi = mid
            else:
                lo = mid
        return float(hi)

    def outputs(self, capital):
        cash_quant = {p: self.quantile(p) for p in _QUANTILES}
        quant = {p: v / capital for p, v in cash_quant.items()}
        v = cash_quant[.05]
        p, m = self.below(v)
        result = {'loss_probability': self.below(0)[0], 'quantiles': quant,
                'es05': (m + v * (.05 - p)) / (.05 * capital)}
        if not len(self.masses):
            right = float(self.prob[self.values >= 0].sum())
            if right > 0:
                result['log_nonloss_probability'] = math.log(right)
        return result


def _normal_logtail(z):
    """log Phi(-z) for z>=0, including values below floating-point probability."""
    if z < 0:
        raise ValueError("tail argument must be nonnegative")
    if z < 36:
        return math.log(.5 * math.erfc(z / math.sqrt(2)))
    # Repeated integration by parts: 1-1/z²+3/z⁴-15/z⁶+105/z⁸ ...
    corr = 1.
    term = 1.
    for j in range(1, 9):
        term *= -(2 * j - 1) / (z * z)
        corr += term
    return -.5 * z * z - math.log(z) - .5 * math.log(2 * math.pi) + math.log(corr)


def _tail_logs(log_rare, rare_is_loss):
    """Strict loss and inclusive nonloss, both preserved in log space."""
    log_common = math.log(-math.expm1(log_rare)) if log_rare > -.7 and log_rare < 0 else (
        math.log1p(-math.exp(log_rare)) if log_rare < 0 else -np.inf)
    return {'log_loss_probability': log_rare if rare_is_loss else log_common,
            'log_nonloss_probability': log_common if rare_is_loss else log_rare}


def _normal_outputs(mean, sd, capital):
    if sd == 0:
        result = _Table([mean], [1]).outputs(capital)
        result.update(_tail_logs(-np.inf, mean >= 0))
        return result
    nd = NormalDist()
    q = {p: (mean + sd * nd.inv_cdf(p)) / capital for p in _QUANTILES}
    z = -mean / sd
    logtail = _normal_logtail(abs(z))
    loss = math.exp(logtail) if z < 0 else -math.expm1(logtail)
    return dict(_tail_logs(logtail, z < 0), loss_probability=loss, quantiles=q,
                es05=(mean - sd * nd.pdf(nd.inv_cdf(.05)) / .05) / capital)


def _partial_cash(k, horizon, steps, residual):
    """State-independent holding cash after the last completed cutoff."""
    if not residual:
        return Fraction(0)
    remaining = Fraction(float(horizon)) - steps*Fraction(k.block_seconds)
    return remaining*(sum(map(Fraction, k.drift[0])) if k._exact_atoms else Fraction(float(k.wealth_drift[0])))


def _exact_block_cash(k, T):
    """Exact binary-rational model cash, with holding and boundary terms distinct."""
    N, remainder = k._block_time(T)
    B = Fraction.from_float(k.block_seconds)
    part = Fraction.from_float(float(T)) - N * B if remainder else Fraction(0)
    if k._exact_atoms:
        drift = [sum(map(Fraction, row)) for row in k.drift]
        marks = [sum(row) for _, row in k._exact_atoms]
    else:
        drift = [Fraction.from_float(float(v)) for v in k.wealth_drift]
        marks = [Fraction.from_float(float(v)) for v in k.gain]
    return N, [B * drift[i] + v for i, v in zip(k.source, marks)], [part * a for a in drift]


def _normal_law(k):
    if np.any(k.cov[:, 0, 0] != k.cov[0, 0, 0]):
        return False
    if k.block_seconds is None:
        return bool(np.all(k.gain == 0) and np.all(k.wealth_drift == k.wealth_drift[0]))
    if np.any(k.wealth_drift != k.wealth_drift[0]):
        return False
    if k._exact_atoms:
        drift = sum(map(Fraction, k.drift[0]))
        if any(sum(map(Fraction, row)) != drift for row in k.drift[1:]):
            return False
        first = sum(k._exact_atoms[0][1])
        return all(sum(row) == first for _, row in k._exact_atoms)
    return bool(np.all(k.gain == k.gain[0]))


def _finite_block_law(k, T, p, max_ops):
    """Exact finite branching on binary input marks; caps enumeration work."""
    if k.block_seconds is None or np.any(k.cov[:, 0, 0] > 0):
        return None
    N, part = k._block_time(T)
    if N * len(k.weight) > max_ops:
        if len(k.weight) > max_ops:
            return None
        redraw = k._paid_redraw()
        if redraw is None or any(g for _, g in redraw[1]):
            return None
        # N>=2 and only the final redraw and the opening value remain.
        N = 1
    _, steps, terminal = _exact_block_cash(k, T)
    return _enumerate_block_cash(k, N, p, steps, terminal, max_ops)


def _enumerate_block_cash(k, N, p, steps, terminal, max_ops):
    """Convolve exact one-step cash. Convert each total only after the last payment."""
    tables = [({Fraction(0): float(prob)} if prob else {}) for prob in p]
    ops = 0
    for _ in range(N):
        out = [{} for _ in p]
        for i, j, w, d in zip(k.source, k.destination, k.weight, steps):
            ops += len(tables[i])
            if ops > max_ops:
                return None
            for v, prob in tables[i].items():
                result = v + d
                out[j][result] = out[j].get(result, 0.) + w * prob
        tables = out
    law = {}
    for i, states in enumerate(tables):
        for v, prob in states.items():
            x = v + terminal[i]
            law[x] = law.get(x, 0.) + prob
    return _Table([float(v) for v in law], list(law.values()))


def _mixed_transform(k, T, p, t, derivative=False):
    vals = [(math.log(p[i]), k.finite(T, t, initial=int(i), derivative=derivative, log=True))
          for i in np.flatnonzero(p)]
    log_terms = np.array([v + (m[0] if derivative else m) for v, m in vals])
    scale = max(log_terms)
    weight = np.exp(log_terms - scale)
    logm = scale + math.log(weight.sum())
    return (logm, float(_checked_product(weight, [m[1] for _, m in vals]) / weight.sum())) if derivative else logm


def _char(k, T, p, u):
    if u == 0:
        return 1. + 0j
    H = k.matrix(1j * u)
    if k.block_seconds is not None:
        N, rem = k._block_time(T)
        end = np.exp(rem * (1j * u * k.wealth_drift - .5 * u * u * k.cov[:, 0, 0]))
        return _checked_product(_checked_product(p, _checked_power(H, N)), end)
    values, U = np.linalg.eig(H)
    if np.linalg.cond(U) < 1e6:
        # The characteristic semigroup is contractive in the maximum norm.
        ev = np.minimum(values.real, 0.) + 1j * values.imag
        return _checked_product(_checked_product(p, U), np.exp(T * ev) * np.linalg.solve(U, np.ones(k.n)))
    return _checked_product(_checked_product(p, _matrix_exponential(T * H)), np.ones(k.n))


def _interval(k, T, p, mean, sd, tol=1e-9, base_tilt=0., *, log_mgf=None):
    # Each pair is a simultaneous bound on outside mass and its cash first moment.
    # E[(Z-r)+] <= E[exp(tZ)]exp(-tr)/t by integrating Markov's inequality.
    tests = []
    if log_mgf is None:
        log_mgf = lambda theta: _mixed_transform(k, T, p, theta)
    norm = log_mgf(base_tilt) if base_tilt else 0.
    for sign in (-1, 1):
        entries = []
        for b in (1., 2., 4., 6.):
            t = b * sign / sd
            try:
                ell = log_mgf(base_tilt+t) - norm - mean*t
            except (FloatingPointError, np.linalg.LinAlgError, OverflowError):
                continue
            if np.isfinite(ell):
                entries.append((ell, b))
        if not entries:
            raise FloatingPointError("no finite exponential-moment interval bound")
        tests.append(entries)
    R = 9.
    for _ in range(18):
        bounds = []
        overs = []
        for entries in tests:
            u, b = min(entries, key=lambda a:a[0] - a[1] * R)
            logb = u - b * R
            bound = math.exp(min(0., logb))
            bounds.append(bound)
            overs.append(math.exp(min(0., logb)) / b)
        if sum(bounds) <= tol:
            return R, {'outside_mass_bound': sum(bounds),
                      'outside_abs_cash_bound': sum(bounds) * (abs(mean) + R * sd) + sd * sum(overs)}
        R *= 1.45
    raise FloatingPointError("transform interval cannot be certified to requested mass tolerance")


def _block_atoms(k, T, p, tilt, log_norm):
    # An atom requires all holding intervals with positive length to be noiseless.
    # Allow a final boundary jump into a diffusing phase if its holding time is zero.
    steps, rem = k._block_time(T)
    zero = k.cov[:, 0, 0] == 0
    ids = np.flatnonzero(zero)
    if steps == 0:
        values = T * k.wealth_drift[ids]
        probs = p[ids]
        live = probs > 0
        return list(values[live]), list(np.exp(np.log(probs[live]) + tilt * values[live] - log_norm))
    internal = zero[k.source] & zero[k.destination]
    costs = k._block_cash
    base = costs[internal][0] if internal.any() else 0.
    if not np.any(p[ids]):
        return [], []
    if steps > 1 and np.any(costs[internal] != base):
        return None
    if steps == 1:
        phase = p[ids]
        log_scale = 0.
    else:
        P = k.matrix()[np.ix_(ids, ids)]
        r = max(abs(np.linalg.eigvals(P)))
        if r == 0:
            if steps - 1 >= len(ids):
                return [], []
            phase = _checked_product(p[ids], _checked_power(P, steps - 1))
            log_scale = 0.
        else:
            phase = _checked_product(p[ids], _checked_power(P / r, steps - 1))
            log_scale = (steps - 1) * math.log(r)
    expanded = np.zeros(k.n)
    expanded[ids] = phase
    live = zero[k.source] & ((rem == 0) | zero[k.destination]) & (expanded[k.source] > 0)
    val = (steps - 1) * base + costs[live] + rem * k.wealth_drift[k.destination[live]]
    with np.errstate(under="ignore"):
        pr = np.exp(log_scale + np.log(expanded[k.source[live]]) + np.log(k.weight[live]) +
                  tilt * val - log_norm)
    unique, rev = np.unique(val, return_inverse=True)
    prob = np.bincount(rev, pr, minlength=len(unique)).astype(float)
    live = prob > 0
    return list(unique[live]), list(prob[live])


def _ct_atoms(k, T, p, tilt=0., log_norm=0.):
    """Complete atoms when all equal-drift transitions among zero-diffusion phases have zero cash mark."""
    if np.all(k.cov[:, 0, 0] > 0):
        return [], []
    if k.block_seconds is not None:
        return _block_atoms(k, T, p, tilt, log_norm)
    mask = k.cov[:, 0, 0] == 0
    Q = k.matrix()
    vals = []
    probs = []
    for d in np.unique(k.wealth_drift[mask]):
        sel = mask & (k.wealth_drift == d)
        ids = np.flatnonzero(sel)
        if np.all(p[ids] == 0):
            continue
        internal = sel[k.source] & sel[k.destination]
        if np.any(k.gain[internal] != 0):
            return None
        H = Q[np.ix_(ids, ids)]
        arg = T * H + (T * tilt * d - log_norm) * np.eye(len(ids))
        prob = float(_checked_product(_checked_product(p[ids], _matrix_exponential(arg)), np.ones(len(ids))))
        if prob > 0:
            vals.append(float(d * T))
            probs.append(prob)
    return vals, probs


def _atomic_interval(k, T, p, center, sd, tolerance, tilt=0.):
    """Use finite block support if a rare tilted atom makes variance a poor scale."""
    if k.block_seconds is not None and not np.any(k.cov[:, 0, 0]):
        N, step, residual = _exact_block_cash(k, T)
        low = float(N * min(step) + min(residual))
        high = float(N * max(step) + max(residual))
        support = max(abs(center - low), abs(center - high)) / sd
        # A deterministic window is preferable when already of modest width.
        if support <= 20:
            return max(1., support), {'outside_mass_bound': 0., 'outside_abs_cash_bound': 0.}
        try:
            R, error = _interval(k, T, p, center, sd, tolerance, base_tilt=tilt)
            if R < support:
                return R, error
        except (FloatingPointError, ValueError, OverflowError, np.linalg.LinAlgError):
            pass
        return support, {'outside_mass_bound': 0., 'outside_abs_cash_bound': 0.}
    return _interval(k, T, p, center, sd, tolerance, base_tilt=tilt)


def _uniform_log_mgf(argument, count):
    r = abs(argument) / count
    if r < 1e-3:
        return count * (r * r / 6 - r**4 / 180 + r**6 / 2835)
    return count * (r + math.log(-math.expm1(-2 * r)) - math.log(2 * r))


def _continuous_table(k, T, p, mean, sd, R, atoms, n, cache):
    av = np.asarray(atoms[0], dtype=float)
    ap = np.asarray(atoms[1], dtype=float)
    az = (av - mean) / sd
    width = 2 * R
    start = -R
    dx = width / n
    modes = np.arange(0, n // 2 + 1)
    freq = modes * (2 * np.pi / width)
    for j, u in zip(modes, freq):
        if j not in cache:
            phi = _char(k, T, p, u / sd) * np.exp(-1j * u * mean / sd)
            cache[j] = phi - (_checked_product(ap, np.exp(1j * u * az)) if len(ap) else 0.)
    # Integrate a wrapped, weakly Gaussian-smoothed continuous density over each bin.
    # h=2.8 bin widths makes the unresolved Nyquist window smaller than 2e-17.
    chi = np.array([cache[j] for j in modes])
    phase = np.exp(-1j * freq * (start + .5 * dx))
    F = chi * np.sinc(freq * dx / (2 * np.pi)) * np.exp(-.5 * (2.8 * dx * freq)**2) * phase
    positive = F.copy()
    positive[-1] = positive[-1].real
    coeff = np.r_[positive, np.conj(positive[-2:0:-1])]
    masses = np.fft.fft(coeff).real / n
    neg = -float(np.minimum(masses, 0).sum())
    if neg > 2e-8:
        raise FloatingPointError("Fourier inversion failed positivity check")
    masses = np.maximum(masses, 0.)
    cont = max(0., 1 - ap.sum())
    if cont > 0:
        masses *= cont / masses.sum()
    edges = mean + sd * (start + dx * np.arange(n + 1))
    return _Table(av, ap, edges, masses), {'smoothing_cash_sd': 2.8 * dx * sd, 'negative_mass_clipped': neg}


def _infer_tick(values):
    """Positive exact rational gcd; units can be arbitrarily small."""
    values = [x if isinstance(x, Fraction) else Fraction.from_float(float(x)) for x in values if x]
    if not values:
        return None
    den, units = _cash_integers(values)
    numerator = math.gcd(*units)
    return Fraction(numerator, den)


def _lattice_values(offset, tick, lo, count):
    # Anchor at the exact first nonnegative lattice point. The preceding point
    # and that point can be much smaller than one ULP of the original offset.
    first = math.ceil(-offset / tick)
    remainder = offset + first * tick
    relative = lo - first
    vals = float(remainder) + (relative + np.arange(count, dtype=float)) * float(tick)
    for j in (first - 1, first):
        if lo <= j < lo + count:
            vals[j - lo] = float(offset + j * tick)
    return vals


def _lattice_fourier(k, T, p, n, lo, jumps, tail, tilt=0., tick=1.):
    """DFT of lattice residues, from bounded-size batches of phase matrices.

    All phases are computed from integer residues to avoid subtracting a large
    30-day deterministic shift from an equally large Fourier argument.
    """
    nstate = k.n
    batch = max(1, min(512, (64 * 1024**2) // (16 * max(1, 6 * nstate**2 + 3 * len(jumps)))))
    J = np.fromiter((a % n for a in jumps), dtype=np.int64)
    end = np.fromiter((a % n for a in tail), dtype=np.int64)
    ns = n // 2 + 1
    out = np.empty(ns, dtype=complex)
    scale = 2j * np.pi / n
    B = k.block_seconds
    N = k._block_time(T)[0] if B is not None else None
    # A real tilt around a deep-loss endpoint leaves Fourier calculations centered.
    weight = k.weight * np.exp(tilt * np.array([float(tick * j) for j in jumps])) if tilt else k.weight
    terminal = np.exp(tilt * np.array([float(tick * j) for j in tail])) if tilt else np.ones(nstate)
    ct_shift = 0.
    if tilt:
        base = k._aggregate(weight)
        if B is None:
            base -= np.diag(k.row_weight)
            ct_shift = float(np.linalg.eigvals(base).real.max())
        else:
            radius = max(abs(np.linalg.eigvals(base)))
            weight = weight / radius
    for start in range(0, ns, batch):
        modes = np.arange(start, min(ns, start + batch), dtype=np.int64)
        phase = scale * ((modes[:, None] * J[None, :]) % n)
        A = np.zeros((len(modes), nstate, nstate), dtype=complex)
        if B is None:
            for j, (src, dst, w) in enumerate(zip(k.source, k.destination, weight)):
                if src == dst:
                    A[:, src, src] += (w * np.expm1(phase[:, j]) + (w - k.weight[j]))
                else:
                    A[:, src, src] -= k.weight[j]
                    A[:, src, dst] += w * np.exp(phase[:, j])
            if ct_shift:
                A[:, np.arange(nstate), np.arange(nstate)] -= ct_shift
            if nstate == 1:
                raw = np.exp(T * A[:, 0, 0])
            else:
                eig, U = np.linalg.eig(A)
                cond = np.linalg.cond(U)
                use = cond < 1e6
                raw = np.empty(len(A), dtype=complex)
                if np.any(use):
                    eu = eig[use]
                    modes_exp = np.exp(T * (np.minimum(eu.real, 0.) + 1j * eu.imag))
                    rhs = np.ones((int(use.sum()), nstate, 1))
                    sol = np.linalg.solve(U[use], rhs).squeeze(-1)
                    raw[use] = ((_checked_product(p, U[use])) * modes_exp * sol).sum(axis=1)
                for j in np.flatnonzero(~use):
                    raw[j] = _checked_product(_checked_product(p, _matrix_exponential(T * A[j])), np.ones(nstate))
        else:
            for j, (src, dst, w) in enumerate(zip(k.source, k.destination, weight)):
                A[:, src, dst] += w * np.exp(phase[:, j])
            endphase = terminal[None, :] * np.exp(scale * ((modes[:, None] * end[None, :]) % n))
            raw = ((_checked_product(p, _checked_power(A, N))) * endphase).sum(axis=1)
        out[modes] = raw * np.exp(-scale * ((modes * (lo % n)) % n))
    norm = out[0].real
    if norm <= 0 or not np.isfinite(norm):
        raise FloatingPointError("tilted lattice normalization failed")
    return out / norm


def _lattice_table(k, T, p, mean, sd, atol, max_bins, tick=None):
    if np.any(k.cov[:, 0, 0] > 0):
        return None
    finite_bounds = None
    if k.block_seconds is None:
        if np.any(k.wealth_drift != k.wealth_drift[0]):
            return None
        step_part = [Fraction.from_float(float(x)) for x in k.gain]
        last_part = [Fraction(0)] * k.n
        offset = Fraction.from_float(float(k.wealth_drift[0])) * Fraction.from_float(float(T))
    else:
        N, steps, partial = _exact_block_cash(k, T)
        step_part = [a - steps[0] for a in steps]
        last_part = [a - partial[0] for a in partial]
        offset = N * steps[0] + partial[0]
    vals = step_part + last_part
    if tick is not None and (not np.isfinite(float(tick)) or tick <= 0):
        raise ValueError("lattice tick must be finite and positive")
    tick = _infer_tick(vals) if tick is None else Fraction.from_float(float(tick))
    if tick is None or not float(tick):
        return None
    units = [x / tick for x in vals]
    if any(x.denominator != 1 for x in units):
        # A nonzero remainder cannot be rounded to zero at a strict loss boundary.
        return None
    jumps = [int(x) for x in units[:len(step_part)]]
    tail = [int(x) for x in units[len(step_part):]]
    full = False
    if k.block_seconds is not None:
        low = N * min(jumps) + min(tail)
        high = N * max(jumps) + max(tail)
        length = high - low + 1
        full = length <= max_bins
    if full:
        R = 0.
        err = {'outside_mass_bound': 0., 'outside_abs_cash_bound': 0.}
        lo = low
    else:
        R, err = _interval(k, T, p, mean, sd, atol)
        if 2 * R * sd > float(tick) * max(0, max_bins - 5):
            return None
        length = math.ceil(2 * R * sd / float(tick)) + 5
        lo = math.floor((Fraction.from_float(mean - R * sd) - offset) / tick) - 2
    n = 1<<(max(2, length) - 1).bit_length()
    if n > max_bins:
        return None
    phi = _lattice_fourier(k, T, p, n, lo, jumps, tail)
    phi[-1] = phi[-1].real
    prob = np.fft.fft(np.r_[phi, np.conj(phi[-2:0:-1])]).real / n
    neg = -np.minimum(prob, 0.).sum()
    if neg > max(1e-8, atol):
        raise FloatingPointError("lattice inversion lost positivity")
    prob = np.maximum(prob, 0.)
    if full:
        prob = prob[:length]
    prob /= prob.sum()
    vals = _lattice_values(offset, tick, lo, len(prob))
    return _Table(vals, prob), (offset, jumps, tail, tick), dict(err, method='full-support lattice DFT' if full else 'lattice DFT with bounded wrap mass',
                                  tick=float(tick), roundoff_neg_mass=float(neg), bins=n, R=R,
                                  lower=float(vals.min()), upper=float(vals.max()))


def _saddle_loss(k, T, p, mean, var, lattice=None):
    """Finite-horizon rare-tail estimate from a Gaussian *under the endpoint tilt*.

    Also returns the rigorous Chernoff bound, since a Gaussian tilt approximation
    alone is not a certified extreme-tail probability.
    """
    if mean == 0 or var <= 0:
        return None
    sign = -1. if mean > 0 else 1.
    target = 0.
    if lattice is not None:
        origin, tick = lattice
        idx = math.ceil(-origin / tick)
        target = float(origin + (idx - 1 if sign < 0 else idx) * tick)
        tick = float(tick)
    hi = min(abs(mean) / var, 1 / math.sqrt(var))
    lo = 0.
    try:
        for _ in range(90):
            ell, d = _mixed_transform(k, T, p, sign * hi, True)
            if sign * (d - target) >= 0:
                break
            hi *= 2
        else:
            return None
        for _ in range(60):
            mid = (hi + lo) / 2
            ell, d = _mixed_transform(k, T, p, sign * mid, True)
            if sign * (d - target) >= 0:
                hi = mid
            else:
                lo = mid
            if hi - lo < 1e-10 * max(hi, 1e-16):
                break
        t = sign * (hi + lo) / 2
        ell = _mixed_transform(k, T, p, t)
        h = max(.025 / math.sqrt(var), 16 * np.finfo(float).eps * abs(t))
        def slope(x):
            return _mixed_transform(k, T, p, x, True)[1]
        v = (slope(t + h) - slope(t - h)) / (2 * h)
        v2 = (slope(t + h / 2) - slope(t - h / 2)) / h
        if v <= 0 or v2 <= 0 or abs(v2 / v - 1) > .03:
            return None
        r = abs(t) * np.sqrt(v2)
        if r > 36:
            # Evaluate exp(r²/2) Phi(−r) without cancelling its quadratic term.
            z = 1 / (r * r)
            ratio = 1 - z + 3 * z * z - 15 * z**3 + 105 * z**4
            correction = -math.log(r) - .5 * math.log(2 * math.pi) + math.log(ratio)
        else:
            correction = .5 * r * r + _normal_logtail(r)
        mode = "finite endpoint exponential tilt with Gaussian approximation"
        if lattice is not None:
            step = tick / math.sqrt(v2)
            # Sum tilted normal cell masses at the actual strict/inclusive boundary.
            stops = min(40 / max(abs(t) * tick, 1e-300), 11 / max(step, 1e-300))
            if stops < 100000:
                j = np.arange(int(math.ceil(stops)) + 1)
                approx = step * np.exp(-abs(t) * tick * j - .5 * (j * step)**2).sum() / math.sqrt(2 * math.pi)
                if not 0 < approx < 1.05:
                    return None
                correction = math.log(min(1., approx))
            else:
                # Euler boundary term for an almost continuous local lattice.
                correction = math.log(math.exp(correction) + .5 * step / math.sqrt(2 * math.pi))
            mode = "finite endpoint exponential tilt with lattice local-normal approximation"
        log_bound = ell - t * target
        lp = min(0., log_bound + correction)
        return {'loss_probability': math.exp(lp) if sign < 0 else -math.expm1(lp),
                'log_rare_side_probability': lp, 'log_loss_probability': lp if sign < 0 else math.log(-math.expm1(lp)),
                'log_chernoff_bound_for_rare_side': float(min(0., log_bound)),
                'rare_side': 'loss' if sign < 0 else 'nonloss',
                'method': mode, 'strict_boundary': float(target),
                'tilt': float(t), 'tilted_variance': float(v2)}
    except (FloatingPointError, OverflowError, np.linalg.LinAlgError, ValueError):
        return None


def _tilted_lattice_loss(k, T, p, proposal, parts, tick, max_bins):
    t = proposal['tilt']
    target = proposal['strict_boundary']
    v = proposal['tilted_variance']
    offset, jumps, tail, tick = parts
    try:
        R, bound = _interval(k, T, p, target, math.sqrt(v), 1e-13, base_tilt=t)
        width = R * math.sqrt(v)
        if 2 * width > float(tick) * max(0, max_bins - 5):
            return None
        n = 1<<(max(2, math.ceil(2 * width / float(tick)) + 5) - 1).bit_length()
        if n > max_bins:
            return None
        lo = math.floor((Fraction.from_float(target - width) - offset) / tick) - 2
        F = _lattice_fourier(k, T, p, n, lo, jumps, tail, t, tick)
        F[-1] = F[-1].real
        pp = np.fft.fft(np.r_[F, np.conj(F[-2:0:-1])]).real / n
        negative = -np.minimum(pp, 0.).sum()
        if negative > 2e-8:
            return None
        pp = np.maximum(pp, 0.)
        pp /= pp.sum()
        x = _lattice_values(offset, tick, lo, n)
        first = math.ceil(-offset / tick) - lo
        active = (np.arange(n) < first) if t < 0 else (np.arange(n) >= first)
        factor = np.sum(pp[active] * np.exp(-t * (x[active] - target)))
        if factor <= 0:
            return None
        ell = _mixed_transform(k, T, p, t)
        lp = min(0., ell - t * target + math.log(factor))
        return {'loss_probability': math.exp(lp) if t < 0 else -math.expm1(lp),
                'log_rare_side_probability': lp, 'log_loss_probability': lp if t < 0 else math.log(-math.expm1(lp)),
                'method': 'endpoint-tilted finite lattice inversion', 'tilt': t,
                'rare_side': proposal['rare_side'], 'strict_boundary': target,
                'log_chernoff_bound_for_rare_side': ell - t * target,
                'outside_tilted_mass_bound': bound['outside_mass_bound'],
                'negative_mass_clipped': float(negative),
                'conditional_factor': factor, 'bins': n}
    except (FloatingPointError, OverflowError, ValueError, np.linalg.LinAlgError):
        return None


def _tilted_cf(k, T, p, t):
    """Normalized E[exp((t+iu)Y)]/E[exp(tY)] without forming huge real MGFs."""
    B = k.block_seconds
    a = k.wealth_drift
    v = k.cov[:, 0, 0]
    if B is None:
        K = k.matrix(t)
        shift = float(np.linalg.eigvals(K).real.max())
        base = K - shift * np.eye(k.n)
        w = k.weight * np.exp(t * k.gain)
        def raw(u):
            H = base.astype(complex)
            np.add.at(H, (k.source, k.destination), w * np.expm1(1j * u * k.gain))
            H[np.diag_indices(k.n)] += 1j * u * (a + t * v) - .5 * u * u * v
            eig, U = np.linalg.eig(H)
            if np.linalg.cond(U) < 1e6:
                ex = np.exp(T * (np.minimum(eig.real, 0.) + 1j * eig.imag))
                return _checked_product(_checked_product(p, U), ex * np.linalg.solve(U, np.ones(k.n)))
            return _checked_product(_checked_product(p, _matrix_exponential(T * H)), np.ones(k.n))
    else:
        N, rem = k._block_time(T)
        mean = k.gain + B * a[k.source]
        variance = B * v[k.source]
        logw = np.log(k.weight) + t * mean + .5 * t * t * variance
        wm = np.exp(logw - max(logw))
        M = k._aggregate(wm)
        wm /= max(abs(np.linalg.eigvals(M)))
        endlog = rem * (t * a + .5 * t * t * v)
        end = np.exp(endlog - max(endlog))
        def raw(u):
            H = k._aggregate(wm * np.exp(1j * u * (mean + t * variance) - .5 * u * u * variance))
            endpoint = end * np.exp(rem * (1j * u * (a + t * v) - .5 * u * u * v))
            return _checked_product(_checked_product(p, _checked_power(H, N)), endpoint)
    norm = raw(0).real
    if not np.isfinite(norm) or norm <= 0:
        raise FloatingPointError("real tilted norm unresolved")
    return lambda u:raw(u) / norm


def _tilted_continuous_loss(k, T, p, proposal, atoms, automatic):
    t = proposal['tilt']
    sd = math.sqrt(proposal['tilted_variance'])
    # Reflect the upper tail to a lower tail; include a zero atom for nonloss only.
    sign = 1. if t < 0 else -1.
    a = abs(t) * sd
    if a < .05:
        return None
    try:
        ell = _mixed_transform(k, T, p, t)
        phi = _tilted_cf(k, T, p, t)
        if automatic:
            tilted_atoms = _ct_atoms(k, T, p, t, ell)
            if tilted_atoms is None:
                return None
            ay, ap = map(np.asarray, tilted_atoms)
        else:
            ay, base = map(np.asarray, atoms)
            nonzero = base > 0
            ay = ay[nonzero]
            base = base[nonzero]
            ap = np.exp(np.log(base) + t * ay - ell)
        az = sign * ay / sd
        take = (az < 0) if sign > 0 else (az <= 0)
        af = float(_checked_product(ap[take], np.exp(a * az[take]))) if len(ap) else 0.
        cache = {}
        def eval_u(u):
            if u not in cache:
                ch = phi(sign * u / sd) - (_checked_product(ap, np.exp(1j * u * az)) if len(ap) else 0.)
                cache[u] = float((ch / (a - 1j * u)).real) / math.pi
            return cache[u]
        nodes, w = np.polynomial.legendre.leggauss(10)
        total = 0.
        prev = None
        check = 0
        start = 0
        for bound in (12, 24, 48, 96, 192, 384, 768):
            for i in range(start, bound, 2):
                points = i + 1 + nodes
                total += sum(weight * eval_u(u) for u, weight in zip(points, w))
            factor = total + af
            change = abs(factor - prev) if prev is not None else np.inf
            if factor > 0 and change < max(2e-12, 3e-6 * factor):
                check += 1
            else:
                check = 0
            if check == 2:
                break
            prev = factor
            start = bound
        else:
            return None
        lp = min(0., ell + math.log(factor))
        return {'loss_probability': math.exp(lp) if sign > 0 else -math.expm1(lp),
                'log_rare_side_probability': lp, 'log_loss_probability': lp if sign > 0 else math.log(-math.expm1(lp)),
                'method': 'endpoint-tilted finite Fourier integral with atoms restored',
                'rare_side': proposal['rare_side'], 'log_chernoff_bound_for_rare_side': ell,
                'tilt': t, 'conditional_factor': factor, 'last_integral_change': change,
                'cutoff_standardized_frequency': bound, 'tilted_atom_probability': float(ap.sum())}
    except (FloatingPointError, OverflowError, ValueError, np.linalg.LinAlgError):
        return None


def _empirical_outputs(samples, capital):
    a = np.asarray(samples.wealth if hasattr(samples, 'wealth') else samples, dtype=float)
    if a.ndim != 1 or len(a) < 2 or not np.isfinite(a).all():
        raise ValueError("need finite independent cash paths")
    n = len(a)
    s = np.sort(a)
    index = lambda p: max(0, min(n - 1, math.ceil(n * p) - 1))
    q = {p: float(s[index(p)] / capital) for p in _QUANTILES}
    v = s[index(.05)]
    influence = (v + np.minimum(a - v, 0) / .05) / capital
    loss = float(np.mean(a < 0))
    ranks = {p: (float(s[index(max(0, p - 3 * math.sqrt(p * (1 - p) / n)))] / capital),
              float(s[index(min(1, p + 3 * math.sqrt(p * (1 - p) / n)))] / capital)) for p in _QUANTILES}
    return {'quantiles': q, 'es05': float(influence.mean()), 'loss_probability': loss,
            'diagnostics': {'method': 'empirical from supplied independent finite-horizon paths', 'paths': n,
                           'loss_standard_error': math.sqrt(loss * (1 - loss) / (n - 1)),
                           'zero_observed_loss_upper_95': -math.expm1(math.log(.05) / n) if loss == 0 else None,
                           'es05_standard_error': float(influence.std(ddof=1) / math.sqrt(n)),
                           'quantile_rank_ranges_approx_3se': ranks}}


def _half_block_outputs(k, T, p, capital, budget):
    """Finite atomic CDF/ES by conditioning between two enumerated subpaths.

    Each double input mark is taken as its exact binary rational, so support
    comparisons at zero and at an atom need no invented fixed cash quantum.
    """
    if k.block_seconds is None or np.any(k.cov[:, 0, 0] > 0):
        return None
    N, rem = k._block_time(T)
    if N < 2 or N * len(k.weight) > budget:
        return None
    _, cash, terminal = _exact_block_cash(k, T)
    den, integers = _cash_integers(cash + terminal)
    step, tail = integers[:len(cash)], integers[len(cash):]
    # Aggregate indistinguishable branches before extending a partial path.
    branches = [{} for _ in p]
    for i, j, w, value in zip(k.source, k.destination, k.weight, step):
        key = (int(j), value)
        branches[i][key] = branches[i].get(key, 0.) + w
    work = 0
    def propagate(dist, count):
        nonlocal work
        for _ in range(count):
            out = [{} for _ in p]
            for i, prior in enumerate(dist):
                work += len(prior) * len(branches[i])
                if work > budget:
                    return None
                for (j, gain), rate in branches[i].items():
                    dest = out[j]
                    for x, prob in prior.items():
                        new = x + gain
                        dest[new] = dest.get(new, 0.) + rate * prob
            dist = out
        return dist

    left_steps = N // 2
    prefix = propagate([({0: float(prob)} if prob else {}) for prob in p], left_steps)
    if prefix is None:
        return None
    halves = []
    for j, prefix_law in enumerate(prefix):
        if not prefix_law:
            continue
        start = [{} for _ in p]
        start[j][0] = 1.
        suffix = propagate(start, N - left_steps)
        if suffix is None:
            return None
        joint = {}
        for end, d in enumerate(suffix):
            for g, weight in d.items():
                v = g + tail[end]
                joint[v] = joint.get(v, 0.) + weight
        x = sorted(prefix_law)
        y = sorted(joint)
        wx = np.array([prefix_law[u] for u in x])
        py = np.array([joint[v] for v in y])
        py /= py.sum()
        # Integer vectorized search can safely use int64 only if adding or
        # subtracting a bracket point cannot overflow. Otherwise use Python ints.
        span = max(map(abs, (x[0], x[-1], y[0], y[-1])))
        dtype = np.int64 if span <= (2**62 - 1) // 3 else object
        xa = np.array(x, dtype=dtype)
        ya = np.array(y, dtype=dtype)
        xc = np.array([u / den for u in x])
        yc = np.array([v / den for v in y])
        pc = np.r_[0., np.cumsum(py)]
        mc = np.r_[0., np.cumsum(py * yc)]
        survival = np.r_[np.cumsum(py[::-1])[::-1], 0.]
        halves.append((xa, wx, xc, ya, pc, mc, survival))

    low = min(int(x[0]) + int(y[0]) for x, _, _, y, _, _, _ in halves)
    high = max(int(x[-1]) + int(y[-1]) for x, _, _, y, _, _, _ in halves)
    total = sum(wx.sum() for _, wx, _, _, _, _, _ in halves)
    def below(bound, inclusive, need_moment=False, complement=False):
        prob = first = 0.
        for x, wx, xc, y, pc, mc, survival in halves:
            at = np.searchsorted(y, bound - x, side='right' if inclusive else 'left')
            local = survival[at] if complement else pc[at]
            prob += np.sum(wx * local)
            if need_moment:
                first += np.sum(wx * (xc * local + mc[at]))
        return float(prob / total), float(first / total)
    def inverse(alpha):
        l, h = low, high
        while l < h:
            mid = (l + h) // 2
            if below(mid, True)[0] >= alpha:
                h = mid
            else:
                l = mid + 1
        return h
    quant = {alpha: inverse(alpha) for alpha in _QUANTILES}
    cut = quant[.05]
    prob, first = below(cut, False, True)
    nonloss = below(0, False, complement=True)[0]
    return {'log_nonloss_probability': math.log(nonloss) if nonloss else -np.inf,
            'loss_probability': below(0, False)[0],
            'quantiles': {alpha: v / den / capital for alpha, v in quant.items()},
            'es05': (first + (cut / den) * (.05 - prob)) / (.05 * capital),
            'distribution_status': 'exact',
            'diagnostics': {'method': 'finite conditional half-path sums', 'branch_extensions': work,
                           'support_low': low / den, 'support_high': high / den,
                           'prefix_entries': sum(len(t[0]) for t in halves),
                           'suffix_entries': sum(len(t[3]) for t in halves)}}


def _bounded_histogram(characteristic, center, sd, half_width, n, cache):
    """Periodic cell probabilities after adding a sum of eight bounded uniforms."""
    order = 8
    width = 2 * half_width * sd
    dx = width / n
    epsilon = 16 * dx
    start = center - width / 2
    modes = np.arange(n // 2 + 1)
    u = modes * (2 * np.pi / width)
    for index, frequency in zip(modes, u):
        if index not in cache:
            cache[index] = characteristic(frequency) * np.exp(-1j * frequency * center)
    coeff = np.array([cache[i] for i in modes])
    window = np.sinc(u * epsilon / (order * np.pi))**order
    cell = np.sinc(u * dx / (2 * np.pi))
    F = coeff * window * cell * np.exp(1j * u * (width / 2 - dx / 2))
    F[-1] = F[-1].real
    mass = np.fft.fft(np.r_[F, np.conj(F[-2:0:-1])]).real / n
    negative = -float(np.minimum(mass, 0.).sum())
    if negative > 3e-5:
        raise FloatingPointError("bounded-jitter Fourier inversion lost positivity")
    mass = np.maximum(mass, 0.)
    mass /= mass.sum()
    edges = start + np.arange(n + 1) * dx
    cutoff = n // 2
    factor = (order * width / (2 * np.pi * epsilon * cutoff))**order
    fourier_bound = (2 / (np.pi * order) + 2 / (np.pi * cutoff)) * factor
    return _Table((), (), edges, mass), {
        'jitter_cash_bound': epsilon, 'cell_cash_width': dx,
        'fourier_cdf_truncation_bound': fourier_bound, 'clipped_negative_mass': negative,
        'jitter_uniform_count': order, 'bins': n,
    }


def _cash_band(table, diagnostic, outside, cash_first, capital):
    eps = diagnostic['jitter_cash_bound']
    dx = diagnostic['cell_cash_width']
    eta = min(1., outside + diagnostic['fourier_cdf_truncation_bound'] +
              2 * diagnostic['clipped_negative_mass'] + 32 * np.finfo(float).eps)
    D = eps + dx
    left, right = table.edges[0], table.edges[-1]
    quantile_ranges = {}
    for q in _QUANTILES:
        qlo = table.quantile(q - eta) - D if q > eta else -np.inf
        qhi = table.quantile(q + eta) + D if q + eta < 1 else np.inf
        quantile_ranges[q] = (qlo / capital, qhi / capital)
    strict = (max(0., table.below(-D)[0] - eta), min(1., table.below(D)[0] + eta))
    es = table.outputs(capital)['es05']
    transport = ((right - left) * eta + cash_first +
                 (max(abs(left), abs(right)) + eps) * outside)
    es_error = (D + transport / .05) / capital
    return {'cdf_error_at_bin_edges': eta, 'strict_loss_bounds': strict,
            'quantile_bounds_roi': quantile_ranges,
            'es05_bounds_roi': (es - es_error, es + es_error)}


def _truncated_weight(table, rate, stop):
    """Integral of exp(rate*(x-stop)) on x<stop against a uniform-bin histogram."""
    lo, hi = table.edges[:-1], table.edges[1:]
    upper = np.minimum(hi, stop)
    width = np.maximum(upper - lo, 0.)
    use = (width > 0) & (table.masses > 0)
    if not np.any(use):
        return 0.
    # Since upper<=stop, neither exponential grows at a far-loss endpoint.
    value = (table.masses[use] * np.exp(rate * (upper[use] - stop)) *
             (-np.expm1(-rate * width[use])) / (rate * (hi[use] - lo[use])))
    return float(np.sum(value))


def _atomic_numeric(k, T, p, mean, sd, capital, max_bins, wrap_tolerance):
    """Bounded-jitter approximation when atomic support is too large or incommensurate."""
    R, wrap = _atomic_interval(k, T, p, mean, sd, wrap_tolerance)
    radius = 1.25 * R
    # For n>=256, radius minus the maximum perturbation is >=R.
    cache = {}
    previous = None
    n = 256
    while n <= max_bins:
        table, diag = _bounded_histogram(lambda u: _char(k, T, p, u), mean, sd, radius, n, cache)
        current = table.outputs(capital)
        diff = (np.inf if previous is None else
                max(abs(current['quantiles'][q] - previous['quantiles'][q]) for q in _QUANTILES))
        if 2 * n > max_bins:
            break
        previous = current
        n *= 2
    band = _cash_band(table, diag, wrap['outside_mass_bound'],
                      wrap['outside_abs_cash_bound'], capital)
    current['distribution_status'] = 'numeric'
    current['diagnostics'] = dict(diag, **band, **wrap,
                                  method='bounded terminal jitter on an unresolved atomic support',
                                  quantile_grid_change_roi=diff)
    # A one-sided perturbation excludes the zero atom from strict loss, even
    # in the refinement limit. A centered CDF would count half of that atom.
    current['loss_probability'] = table.below(-diag['jitter_cash_bound'])[0]
    loss = current['loss_probability']
    lo, hi = band['strict_loss_bounds']
    if lo <= loss <= hi and min(loss, 1 - loss) >= 1e-6 and abs(mean) < radius * sd:
        return current
    if k._downside() == 'monotone':
        current['loss_probability'] = 0.
        current['diagnostics']['loss_method'] = 'pathwise nondecreasing'
        current['diagnostics']['strict_loss_bounds'] = (0., 0.)
        return current
    proposal = _saddle_loss(k, T, p, mean, sd * sd)
    if proposal is None:
        current['loss_probability'] = None
        current['diagnostics']['loss_method'] = 'strict probability bracket only'
        return current
    t = proposal['tilt']
    sign = 1. if t < 0 else -1.
    st = math.sqrt(proposal['tilted_variance'])
    ell = _mixed_transform(k, T, p, t)
    try:
        R, tail_wrap = _atomic_interval(k, T, p, 0., st, min(1e-12, wrap_tolerance), tilt=t)
        phi = _tilted_cf(k, T, p, t)
        U, info = _bounded_histogram(lambda u: phi(sign * u), 0., st, 1.25 * R, n, {})
        D = info['jitter_cash_bound'] + info['cell_cash_width']
        eps_cdf = (tail_wrap['outside_mass_bound'] + info['fourier_cdf_truncation_bound']
                   + 2 * info['clipped_negative_mass'] + 32 * np.finfo(float).eps)
        a = abs(t)
        left = max(0., _truncated_weight(U, a, -D) - 2 * eps_cdf)
        right = min(1., _truncated_weight(U, a, D) + 2 * eps_cdf)
        lower_log = ell - 2 * a * D + math.log(left) if left else -np.inf
        upper_log = min(ell, ell + 2 * a * D + math.log(right)) if right else ell
        if sign < 0:
            lower_log = max(lower_log, _zero_path_log(k, T, p, require_nonpositive=False))
        # V=Y<0 for loss, V=-Y<=0 for inclusive nonloss.
        boundary = -D if sign > 0 else D
        factor = _truncated_weight(U, a, boundary)
        if factor <= 0:
            raise FloatingPointError("unresolved conditional tail")
        log_device = _uniform_log_mgf(a * info['jitter_cash_bound'], info['jitter_uniform_count'])
        log_factor = a * boundary + math.log(factor) - log_device
        lp = float(np.clip(ell + log_factor, lower_log, upper_log))
        current['loss_probability'] = math.exp(lp) if sign > 0 else -math.expm1(lp)
        current['log_loss_probability'] = lp if sign > 0 else math.log(-math.expm1(lp))
        current.update(_tail_logs(lp, sign > 0))
        current['loss_status'] = 'numeric'
        current['diagnostics']['loss_tail'] = {
            'method': 'finite endpoint tilt with bounded terminal jitter',
            'rare_side': 'loss' if sign > 0 else 'nonloss',
            'log_rare_side_probability': lp, 'log_rare_side_bounds': (lower_log, upper_log),
            'log_chernoff_bound_for_rare_side': ell, 'tilt': t,
            'log_conditional_factor': log_factor, 'cash_bound': D, 'bins': n,
            'conditional_cdf_error_at_bin_edges': eps_cdf,
        }
        if lower_log > -700:
            lpr, upr = math.exp(lower_log), math.exp(upper_log)
            current['diagnostics']['strict_loss_bounds'] = ((lpr, upr) if sign > 0
                                                            else (1 - upr, 1 - lpr))
    except (FloatingPointError, OverflowError, ValueError, np.linalg.LinAlgError):
        current['loss_probability'] = proposal.pop('loss_probability')
        current['log_loss_probability'] = proposal.pop('log_loss_probability')
        current.update(_tail_logs(proposal['log_rare_side_probability'], proposal['rare_side'] == 'loss'))
        current['loss_status'] = 'leading order'
        current['diagnostics']['loss_tail'] = proposal
    return current


def _zero_path_log(k, T, p, *, require_nonpositive):
    """Log mass of paths with zero cash in every holding interval and at every mark.

    If all attainable increments are nonpositive, these paths exhaust nonloss.
    For a signed kernel their probability supplies a lower bound on inclusive nonloss.
    """
    ids = list(range(k.n)) if k.irreducible else k._reach(np.flatnonzero(p), k._out)
    reachable = np.zeros(k.n, dtype=bool)
    reachable[ids] = True
    usable = reachable[k.source]
    if require_nonpositive and np.any(k.cov[ids, 0, 0] > 0):
        return None
    if k.block_seconds is None:
        if require_nonpositive and (np.any(k.gain[usable] > 0) or np.any(k.wealth_drift[ids] > 0)):
            return None
        zero = reachable & (k.wealth_drift == 0) & (k.cov[:, 0, 0] == 0)
        start = np.flatnonzero(zero & (p > 0))
        if not len(start):
            return -np.inf
        adjacency = [[] for _ in range(k.n)]
        keep = zero[k.source] & zero[k.destination] & (k.gain == 0)
        for i, j in zip(k.source[keep], k.destination[keep]):
            if i != j:
                adjacency[i].append(j)
        allowed = k._reach(start, adjacency)
        generator = np.zeros((k.n, k.n))
        off = k.source != k.destination
        kill_or_move = off | (k.gain != 0)
        np.add.at(generator, (k.source[kill_or_move], k.source[kill_or_move]), -k.weight[kill_or_move])
        move = off & keep
        np.add.at(generator, (k.source[move], k.destination[move]), k.weight[move])
        G = generator[np.ix_(allowed, allowed)]
        shift = float(np.linalg.eigvals(G).real.max())
        mass = float(_checked_product(_checked_product(p[allowed], _matrix_exponential(T * (G - shift * np.eye(len(G))))), np.ones(len(G))))
        if mass <= 0:
            raise FloatingPointError("zero-cash survival is numerically unresolved")
        return min(0., T * shift + math.log(mass))
    N, remainder = k._block_time(T)
    if require_nonpositive and np.any(k._block_cash[usable] > 0):
        return None
    if require_nonpositive and remainder and np.any(k.wealth_drift[ids] > 0):
        return None
    _, step, residual = _exact_block_cash(k, T)
    if require_nonpositive and any(u > 0 for i, u in zip(k.source, step) if reachable[i]):
        return None
    edges = np.array([u == 0 for u in step]) & (k.cov[k.source, 0, 0] == 0)
    A = k._aggregate(k.weight * edges)
    # Nonnegative log-semiring powers retain arbitrarily small endpoint mass.
    logP = np.full_like(A, -np.inf)
    logP[A > 0] = np.log(A[A > 0])
    row = np.full(k.n, -np.inf)
    row[p > 0] = np.log(p[p > 0])
    while N:
        if N & 1:
            row = np.logaddexp.reduce(row[:, None] + logP, axis=0)
        N //= 2
        if N:
            squared = np.full_like(logP, -np.inf)
            for i in range(k.n):
                squared = np.logaddexp(squared, logP[:, i, None] + logP[None, i, :])
            logP = squared
    terminal = np.array([u == 0 for u in residual]) & ((remainder == 0) | (k.cov[:, 0, 0] == 0))
    return min(0., float(np.logaddexp.reduce(row[terminal]))) if terminal.any() else -np.inf


def _nonnegative_prefixes(k, T, p):
    """Certify every completed block prefix from this start, including terminal ties."""
    if not k._exact_atoms or k._block_time(T)[1] or np.any(k.cov[:,0,0]):
        return False
    steps, cash, _ = _exact_block_cash(k, T)
    low = [0 if mass else math.inf for mass in p]
    for _ in range(min(k.n, steps)):
        nxt = low.copy()
        for i, j, y in zip(k.source, k.destination, cash):
            nxt[j] = min(nxt[j], low[i]+y)
        if min(nxt) < 0:
            return False
        if nxt == low:
            return True
        low = nxt
    return steps <= k.n


def _complete_loss(k, T, p, result):
    # A strict loss excludes the zero atom; its complement includes all of it.
    loss = result.get('loss_probability')
    if loss is None and _nonnegative_prefixes(k, T, p):
        result.update(loss_probability=0., loss_status='exact', **_tail_logs(-np.inf, True))
        result['diagnostics']['loss_method'] = 'nonnegative reachable block prefixes'
        return result
    if T > 0 and (loss is None or loss > .99):
        zero_log = _zero_path_log(k, T, p, require_nonpositive=True)
        if zero_log is not None:
            result['loss_probability'] = -math.expm1(zero_log)
            result.update(_tail_logs(zero_log, False))
            result['diagnostics']['loss_method'] = 'exact nonpositive-path zero-cash survival'
            result['loss_status'] = 'exact'
    loss = result.get('loss_probability')
    if loss is not None and 0 < loss < 1:
        result.setdefault('log_loss_probability', math.log(loss))
        result.setdefault('log_nonloss_probability', math.log1p(-loss))
    return result


def _periodic_cash_support(kernel, steps, residual, end):
    """Enclose terminal cash by summing exact binary-rational extrema per run."""
    if any(np.any(k.cov[:, 0, 0]) for k in kernel.kernels.values()):
        return None
    bounds = {}
    def phase(k):
        if id(k) not in bounds:
            if k._exact_atoms or np.any(k.wealth_drift):
                _, values, _ = _exact_block_cash(k, k.block_seconds)
                bounds[id(k)] = min(values), max(values)
            else:
                bounds[id(k)] = tuple(Fraction.from_float(float(f(k.gain))) for f in (min, max))
        return bounds[id(k)]
    low, high = kernel._ordered(steps, (Fraction(0), Fraction(0)), phase,
                    lambda a,b:(a[0]+b[0], a[1]+b[1]),
                    lambda a,n:(a[0]*n, a[1]*n), 64)
    if residual:
        r = Fraction(residual)
        low += r * Fraction.from_float(float(min(end.wealth_drift)))
        high += r * Fraction.from_float(float(max(end.wealth_drift)))
    return low, high


def _periodic_atom_law(kernel, p, steps, residual, end, max_ops):
    """Convolve small atomic row laws in calendar order with log masses and exact cash."""
    if not max_ops or any(np.any(k.cov[:,0,0]) or len(k.weight) > min(max_ops,4096)
                          for k in kernel.kernels.values()):
        return None
    class WorkLimit(Exception):
        pass
    used = 0
    def charge(operations):
        nonlocal used
        used += operations
        if used > max_ops:
            raise WorkLimit
    def add(out, key, value):
        old = out.get(key)
        out[key] = value if old is None else float(np.logaddexp(old, value))
    identity = [{(i,Fraction(0)):0.} for i in range(kernel.n)]
    def marked(k):
        charge(len(k.weight))
        _, values, _ = _exact_block_cash(k, k.block_seconds)
        rows = [{} for _ in p]
        for i,j,x,prob in zip(k.source,k.destination,values,k.weight):
            add(rows[i], (int(j),x), math.log(prob))
        return rows
    def compose(a,b):
        result = [{} for _ in p]
        for i, row in enumerate(a):
            for (j,x), u in row.items():
                charge(len(b[j]))
                for (h,y), v in b[j].items():
                    add(result[i], (h,x+y), u+v)
        return result
    try:
        rows = kernel._ordered(steps,identity,marked,compose,None,8*kernel.n)
        law = {}
        tail = [Fraction(residual)*Fraction.from_float(float(d)) for d in end.wealth_drift]
        for i in np.flatnonzero(p):
            charge(len(rows[i]))
            for (j,x),lw in rows[i].items():
                add(law, x+tail[j], math.log(p[i])+lw)
    except WorkLimit:
        return None
    norm = float(np.logaddexp.reduce(list(law.values())))
    logs = {x:v-norm for x,v in law.items()}
    return logs, used


def _periodic_underflow(kernel, steps, frequencies):
    """Fourier modes below half the smallest positive double by row contraction."""
    omit = np.zeros(len(frequencies), dtype=bool)
    phase_steps = dict.fromkeys(kernel.kernels, 0)
    for key, length in kernel.runs:
        phase_steps[key] += length
    label = max(phase_steps, key=phase_steps.get)
    count = (steps // kernel.period) * phase_steps[label] - 1
    k = kernel.kernels[label]
    # On short runs or large arguments use the full batched calculation.
    if (len(frequencies) <= 1025 or len(frequencies) > 65537 or count < 1800
            or steps > 10**8 or len(k.weight) > 300000 or np.any(k.cov)
            or np.any(k.wealth_drift) or not np.isfinite(frequencies).all()
            or not np.max(abs(frequencies)) * np.max(abs(k.gain)) <= 5.e5):
        return omit
    # After the first step only destination states can be reached.
    states = set()
    for a in kernel.kernels.values():
        if np.max(np.bincount(a.source, weights=a.weight)) > 1 + 1.e-12:
            return omit
        states.update(np.unique(a.destination))
    threshold = -math.expm1(-760. / count) + 1.e-7
    omit[:] = True
    for src in states:
        # Pair large masses within each destination. The absolute row sum
        # loses at least the sum of these disjoint triangle deficits.
        idx = np.flatnonzero(k.source == src)
        idx = idx[np.lexsort((-k.weight[idx], k.destination[idx]))]
        groups = np.split(idx, np.flatnonzero(np.diff(k.destination[idx])) + 1)
        pairs = np.concatenate([g[:len(g) // 2 * 2] for g in groups]).reshape(-1, 2)
        p, q = k.weight[pairs].T
        if 2 * np.minimum(p, q).sum() < threshold:
            return np.zeros_like(omit)
        order = np.argsort(-np.minimum(p, q))
        p, q = p[order], q[order]
        x, y = k.gain[pairs[order]].T
        candidates = np.flatnonzero(omit)
        deficit = np.zeros(len(candidates))
        for j in range(0, len(order), 64):
            if not len(candidates):
                break
            b = slice(j, j + 64)
            phase = frequencies[candidates, None] * (.5*x[b] - .5*y[b])
            magnitude = np.sqrt((p[b]-q[b])**2 + 4*p[b]*q[b]*np.cos(phase)**2)
            deficit += np.sum(p[b]+q[b]-magnitude, axis=1)
            check = ~(deficit >= threshold)
            candidates, deficit = candidates[check], deficit[check]
        omit[candidates] = False
        if not np.any(omit):
            break
    return omit


def _periodic_characteristics(kernel, p, steps, residual, end, frequencies, batch_size):
    """Evaluate ordinary fixed-start characteristic values in bounded frequency batches."""
    B, n = kernel.block_seconds, kernel.n
    largest = max(len(k.weight) for k in kernel.kernels.values())
    # Grouped cash/variance outer products, complex phases and all cached run powers.
    memory_per_frequency = 80*largest + 16*n*n*(len(set(kernel.runs))+28)
    batch = min(batch_size, max(1,(256*1024**2)//max(1,memory_per_frequency)))
    if memory_per_frequency > 1024**3:
        raise MemoryError("reduce the projected state/mark grid before Fourier inversion")
    args = {}
    for k in kernel.kernels.values():
        args[id(k)] = (k.source*n+k.destination, k.gain+B*k.wealth_drift[k.source],
                       B*k.cov[k.source,0,0])
    output = []
    for lo in range(0,len(frequencies),batch):
        u = frequencies[lo:lo+batch]
        def marked(k):
            pairs, cash, variance = args[id(k)]
            exponent = 1j * u[:, None] * cash
            if variance.any():
                exponent -= .5 * (u[:,None]**2)*variance
            with np.errstate(under="ignore"):
                terms = np.exp(exponent) * k.weight
            matrices = np.empty((len(u),n,n), dtype=complex)
            for j, values in enumerate(terms):
                matrices[j].real = np.bincount(pairs,weights=values.real,minlength=n*n).reshape(n,n)
                matrices[j].imag = np.bincount(pairs,weights=values.imag,minlength=n*n).reshape(n,n)
            return matrices
        ident = np.broadcast_to(np.eye(n,dtype=complex),(len(u),n,n))
        op = kernel._ordered(steps,ident,marked,_checked_product,_checked_power,ident.nbytes)
        last = np.exp(residual*(1j*u[:,None]*end.wealth_drift-.5*u[:,None]**2*end.cov[:,0,0]))
        value = np.einsum('i,fij,fj->f',p,op,last,optimize=False)
        if not np.isfinite(value).all() or np.max(abs(value)) > 1 + 2e-7:
            raise FloatingPointError("unstable periodic characteristic function")
        output.extend(value)
    return np.asarray(output)


def _periodic_maximum_atom(kernel,p,steps,residual,end):
    """Log probability of realizing each run's cash upper endpoint, even on rare paths."""
    n=kernel.n
    identity=np.full((n,n),-np.inf)
    np.fill_diagonal(identity,0.)
    def marked(k):
        if k._exact_atoms or np.any(k.wealth_drift):
            _,cash,_=_exact_block_cash(k,k.block_seconds)
            maximum=max(cash)
            at=np.array([v==maximum for v in cash])
        else:
            at=k.gain==np.max(k.gain)
        out=np.full((n,n),-np.inf)
        np.logaddexp.at(out,(k.source[at],k.destination[at]),np.log(k.weight[at]))
        return out
    op=kernel._ordered(steps,identity,marked,_log_matrix_product,None,identity.nbytes)
    active=np.ones(n,dtype=bool) if not residual else end.wealth_drift==max(end.wealth_drift)
    start=np.flatnonzero(p)
    return min(0.,float(np.logaddexp.reduce((np.log(p[start])[:,None]+op[start][:,active]).ravel())))


def _periodic_rare_bounds(log_mgf, mean, sd):
    """Log bounds for the strict negative or inclusive nonnegative finite-horizon tail.

    For oriented Z with positive mean let g(t)=log E exp(-t Z). Any t>=0 gives
    the upper bound exp(g(t)). Under that tilt the mass in [-L,0) is at least
    1-exp(g(t-h)-g(t))-exp(g(t+h)-g(t)-hL). Undo the tilt on that interval.
    """
    sign = 1 if mean >= 0 else -1
    def g(t):
        return log_mgf(-sign*t)
    scale = max(1./sd,abs(mean)/sd**2)
    upper, lower = 0., -np.inf
    def probe(t):
        nonlocal upper
        result = g(t)
        if not math.isfinite(result):
            raise FloatingPointError("unrepresentable finite log transform")
        upper = min(upper,result)
        return result
    try:
        right=scale
        for _ in range(20):
            if probe(right) >= probe(right/2):
                break
            right*=2.
        left=0.
        # Locate a useful tilt; every certificate below uses the actual transform
        # and remains valid even if this numerical minimizer is imprecise.
        ratio=(math.sqrt(5.)-1)/2
        x,y=right-ratio*(right-left),left+ratio*(right-left)
        fx,fy=probe(x),probe(y)
        for _ in range(23):
            if fx < fy:
                right,y,fy=y,x,fx
                x=right-ratio*(right-left)
                fx=probe(x)
            else:
                left,x,fx=x,y,fy
                y=left+ratio*(right-left)
                fy=probe(y)
        t0=(left+right)/2
        h0=min(t0/2,max(.25/sd,1e-5*t0))
        if not h0:
            return sign,lower,upper
        curvature=(probe(t0+h0)-2*probe(t0)+probe(t0-h0))/h0**2
        spread=1/math.sqrt(curvature) if curvature>0 else 1/sd
        for shift,step in ((1.75,1.5),(2.,2.),(2.5,2.),(4.,3.)):
            t=t0+shift*spread
            h=min(t,step*spread)
            center,low,high=probe(t),probe(t-h),probe(t+h)
            if low-center < math.log(.75):
                radius=max(0.,(high-center+math.log(4))/h)
                mass=.75-math.exp(low-center)
                lower=max(lower,center-t*radius+math.log(mass))
    except (ValueError, OverflowError, FloatingPointError):
        pass
    return sign, lower, upper


def periodic_roi(kernel, horizon, capital, *, initial=0, max_enumeration_ops=50000,
                 max_fourier_bins=2048, wrap_tolerance=1e-9, frequency_batch=16,
                 moments_only=False):
    """Fixed-calendar ROI. moments_only stops before nontrivial distribution inversion."""
    if not isinstance(kernel,PeriodicKernel):
        raise TypeError("expected a PeriodicKernel")
    T, C = float(horizon),float(capital)
    if not (math.isfinite(C) and C>0 and 0<wrap_tolerance<.01 and
            type(max_fourier_bins) is int and max_fourier_bins>=256 and
            type(frequency_batch) is int and frequency_batch>0 and
            type(max_enumeration_ops) is int and max_enumeration_ops>=0):
        raise ValueError("invalid periodic ROI capital, tolerance or quadrature budget")
    p, steps, residual, end = kernel._clock(T,initial)
    m = kernel.moments(T,p)
    mean,var,k3,k4 = m['cumulants']
    sd = math.sqrt(var)
    out = dict(horizon_seconds=T, capital=C, mean=mean/C, sd=sd/C,
               skew=k3/sd**3 if sd else None, excess_kurtosis=k4/var**2 if sd else None,
               cash_cumulants=m['cumulants'], mean_residual_cash=m['numeric_residual'][0],
               moment_method='centered finite-clock transform coefficients')
    exact_residual=(Fraction.from_float(T)-steps*Fraction.from_float(kernel.block_seconds)
                    if residual else Fraction(0))
    support = _periodic_cash_support(kernel,steps,exact_residual,end)
    if T==0 or (support is not None and support[0]==support[1]):
        value = 0. if T==0 else float(support[0])
        out.update(_normal_outputs(value,0.,C),mean=value/C,sd=0.,skew=None,excess_kurtosis=None,
                   es05=value/C,cash_cumulants=np.array([value,0.,0.,0.]),distribution_status='exact',
                   diagnostics={'method':'deterministic periodic cash'})
        negative = T>0 and support is not None and support[0]<0
        out.update(loss_probability=float(negative),**_tail_logs(-np.inf,not negative))
        return out
    if moments_only:
        return out
    if all(_normal_law(k) for k in kernel.kernels.values()):
        out.update(_normal_outputs(mean,sd,C),distribution_status='exact',
                   diagnostics={'method':'state-independent Gaussian calendar increments'},
                   skew=0. if sd else None,excess_kurtosis=0. if sd else None)
        return out
    atomic = _periodic_atom_law(kernel,p,steps,exact_residual,end,max_enumeration_ops)
    if atomic is not None:
        mass,work = atomic
        def logmass(predicate):
            group = [v for x,v in mass.items() if predicate(x)]
            return min(0.,float(np.logaddexp.reduce(group))) if group else -np.inf
        negative = logmass(lambda x:x<0)
        nonnegative = logmass(lambda x:x>=0)
        table = _Table([float(x) for x in mass],[math.exp(v) for v in mass.values()])
        out.update(table.outputs(C), loss_probability=math.exp(negative) if negative<-.7 else -math.expm1(nonnegative),
                   log_loss_probability=negative, log_nonloss_probability=nonnegative,
                   distribution_status='exact',diagnostics={'method':'exact calendar cash support',
                   'atoms':len(mass),'branch_extensions':work})
        return out
    if sd==0:
        raise ArithmeticError("zero numerical variance without an established deterministic cash law")
    transforms = {0.:0.}
    def log_mgf(t):
        if t not in transforms:
            transforms[t] = kernel.finite(T,t,initial=p,log=True)
        return transforms[t]
    bound = (max(abs(float(support[0])-mean),abs(float(support[1])-mean))/sd
             if support is not None else np.inf)
    if bound <= 20:
        radius = max(1.,bound)
        wrap = {'outside_mass_bound':0.,'outside_abs_cash_bound':0.}
    else:
        radius,wrap = _interval(kernel,T,p,mean,sd,wrap_tolerance,log_mgf=log_mgf)
        if bound<radius:
            radius = max(1.,bound)
            wrap = {'outside_mass_bound':0.,'outside_abs_cash_bound':0.}
    radius *= 1.25
    n = 1 << (max_fourier_bins.bit_length()-1)
    u = np.arange(n//2+1)*np.pi/(radius*sd)
    omit = _periodic_underflow(kernel, steps, u)
    phi = np.zeros(len(u), dtype=complex)
    phi[~omit] = _periodic_characteristics(kernel,p,steps,residual,end,u[~omit],frequency_batch)
    phi[0] = 1.
    cache = dict(enumerate(phi*np.exp(-1j*u*mean)))
    table,diag = _bounded_histogram(None,mean,sd,radius,n,cache)
    result = table.outputs(C)
    band = _cash_band(table,diag,wrap['outside_mass_bound'],wrap['outside_abs_cash_bound'],C)
    out.update(result,distribution_status='numeric')
    diagnostic = dict(diag,**band,**wrap,method='bounded terminal jitter, finite calendar transform',
                      start_step=kernel.start_step,completed_steps=steps)
    out['diagnostics'] = diagnostic
    lo,hi = band['strict_loss_bounds']
    if support is not None and (support[0]>=0 or support[1]<0):
        loss = float(support[1]<0)
        out.update(loss_probability=loss,loss_status='exact',**_tail_logs(-np.inf,not loss))
        diagnostic['strict_loss_bounds']=(loss,loss)
        return out
    if support is not None and support[1]==0:
        log_nonloss=_periodic_maximum_atom(kernel,p,steps,residual,end)
        loss=-math.expm1(log_nonloss)
        out.update(loss_probability=loss,loss_status='exact',**_tail_logs(log_nonloss,False))
        diagnostic.pop('strict_loss_bounds',None)
        diagnostic['loss_tail']={'rare_side':'nonloss','log_rare_side_probability':log_nonloss,
                                 'log_rare_side_bounds':(log_nonloss,log_nonloss)}
        diagnostic['loss_method']='periodic upper endpoint zero, exact survival at that atom'
        return out
    if 0 < lo and hi < 1 and min(lo,1-hi)>1e-6:
        loss = float(np.clip(table.below(-diag['jitter_cash_bound'])[0],lo,hi))
        out.update(loss_probability=loss,loss_status='numeric',
                   log_loss_probability=math.log(loss),log_nonloss_probability=math.log1p(-loss))
        return out
    sign, lower, upper = _periodic_rare_bounds(log_mgf,mean,sd)
    if sign>0 and lo>0: lower=max(lower,math.log(lo))
    if sign<0 and hi<1: lower=max(lower,math.log1p(-hi))
    if sign>0 and hi>0: upper=min(upper,math.log(hi))
    if sign<0 and lo<1: upper=min(upper,math.log1p(-lo))
    if lower>upper+2e-7:
        raise ArithmeticError("finite loss bounds disagree")
    sides = (math.exp(lower),math.exp(upper)) if sign>0 else (-math.expm1(upper),-math.expm1(lower))
    # Float endpoints round outwards even when exp(upper) is subnormal or
    # 1-exp(upper) rounds to one. The log interval carries the actual scale.
    diagnostic['strict_loss_bounds']=(max(0.,lo,math.nextafter(sides[0],-np.inf)),
                                       min(1.,hi,math.nextafter(sides[1],np.inf)))
    diagnostic['loss_tail']={'method':'finite Chernoff upper and tilted-interval lower bound',
                             'rare_side':'loss' if sign>0 else 'nonloss',
                             'log_rare_side_bounds':(lower,upper)}
    out.update(loss_probability=None,loss_status='numeric')
    return out


def _conditional_cash_kernel(k, p, mixtures):
    """Reduce a discrete cash law only when every gain restores the specified mixtures."""
    if (k.block_seconds is None or k.endpoint_only or np.any(k.wealth_drift)
            or np.any(k.cov[:, 0, 0])):
        raise ValueError("cash reduction requires an exact block kernel with atomic gains")
    L = np.asarray(mixtures, dtype=float)
    if (L.ndim != 2 or L.shape[1] != k.n or not np.all(np.isfinite(L)) or np.any(L < 0)
            or np.any((L > 0).sum(axis=0) != 1)
            or not np.allclose(L.sum(axis=1), 1., rtol=1e-14, atol=0.)):
        raise ValueError("supply conditional probabilities on a partition of the states")
    group = np.argmax(L, axis=0)
    start = np.bincount(group, weights=p, minlength=len(L))
    if not np.allclose(start @ L, p, rtol=1e-13, atol=0.):
        raise ValueError("initial law violates the cash partition")
    # For each gain y, require L P_y = A_y L. This includes zero probabilities.
    atoms = {}
    gains, masses, dtype = k.gain, k.weight, float
    exact_partition = False
    if k._exact_atoms:
        # Group by the payment before rounding. Two indistinguishable
        # printed gains may give different signs after the next payment.
        _, gains, _ = _exact_block_cash(k, k.block_seconds)
        masses = (w for w, _ in k._exact_atoms)
        dtype = object
        exact_partition = all(isinstance(w, (int, Fraction)) for row in mixtures for w in row)
        L = np.array([[Fraction(w) for w in row] for row in mixtures], dtype=object)
        L = L / L.sum(axis=1)[:, None]
    for src, dst, gain, mass in zip(k.source, k.destination, gains, masses):
        i = group[src]
        if (i, gain) not in atoms:
            atoms[i, gain] = np.zeros(k.n, dtype=dtype)
        atoms[i, gain][dst] += L[i, src]*mass
    edges = []
    for (i, gain), row in atoms.items():
        reduced = np.zeros(len(L), dtype=dtype)
        np.add.at(reduced, group, row)
        restored = reduced @ L
        if exact_partition:
            valid = np.array_equal(restored, row)
        else:
            valid = (np.array_equal(restored != 0, row != 0) and
                     np.allclose(np.asarray(restored, float), np.asarray(row, float), rtol=1e-13, atol=0.))
        if not valid:
            raise ValueError("a cash observation changes a conditional state mixture")
        edges.extend((i, j, w, gain) for j, w in enumerate(reduced) if w)
    return AdditiveKernel(len(L), *zip(*edges), block_seconds=k.block_seconds), start


def _lumped_cash_kernel(k, p):
    """Refine by exact joint laws of gain and next class before numerical finite powers."""
    if (not k._exact_atoms or k.endpoint_only or np.any(k.wealth_drift) or np.any(k.cov[:,0,0])):
        raise ValueError("cash lumping requires enumerated payments without holding gains")
    group = [0]*k.n
    while True:
        rows = [{} for _ in group]
        for i, j, (weight, channels) in zip(k.source, k.destination, k._exact_atoms):
            key = group[j], sum(channels)
            rows[i][key] = rows[i].get(key, 0)+weight
        classes = {}
        refined = []
        for row in rows:
            if sum(row.values()) != 1:
                raise ValueError("exact cash weights must sum to one")
            refined.append(classes.setdefault(frozenset(row.items()), len(classes)))
        if group == refined:
            break
        group = refined
    edges = []
    for i in range(len(classes)):
        for (j, gain), weight in rows[group.index(i)].items():
            if Fraction(float(gain)) != gain or not float(weight):
                raise ValueError("numerical cash reduction would lose a lattice point or branch")
            edges.append((i, j, float(weight), float(gain)))
    start = np.bincount(group, weights=p, minlength=len(classes))
    return AdditiveKernel(len(classes), *zip(*edges), block_seconds=k.block_seconds), start


def roi_horizon(kernel, horizon, capital, *, initial=0, samples=None, atoms=None, cash_mixtures=None,
                lump_cash=False,
                lattice_tick=None, max_enumeration_ops=150000, max_lattice_bins=262144,
                max_fourier_bins=8192, wrap_tolerance=1e-9, lattice_loss_cutoff=5e-9):
    """Finite-horizon ROI profile. Capital and all cash-support inputs are in quote currency.

    Optional atoms=(cash_values, probabilities) certifies the complete atomic component.
    Supplied samples are independent terminal cash, or a simulator PathSample, at this
    exact horizon and initial law. Sampling avoids generic inversion when requested.
    Increase lattice_loss_cutoff when cancellation in the unweighted Fourier
    sum compromises a small tail. Extra refinements require a resolved inversion.
    """
    if not _reported_number(lattice_loss_cutoff) or not 5e-9 <= lattice_loss_cutoff <= .5:
        raise ValueError("lattice loss cutoff must be in [5e-9, .5]")
    k = kernel
    T = float(horizon)
    C = float(capital)
    p = _start(k, initial)
    if lump_cash:
        if cash_mixtures is not None:
            raise ValueError("select one cash reduction")
        k, p = _lumped_cash_kernel(k, p)
    if cash_mixtures is not None:
        k, p = _conditional_cash_kernel(k, p, cash_mixtures)
    if not (np.isfinite(C) and C > 0):
        raise ValueError("capital must be positive and finite")
    if not (0 < wrap_tolerance < .01):
        raise ValueError("invalid inversion error target")
    if max_fourier_bins < 256:
        raise ValueError("Fourier grid needs at least 256 cells")
    automatic_atoms = atoms is None
    start = initial if k._exact_atoms and cash_mixtures is None and isinstance(initial, str) else p
    m = finite_moments(k, T, start)
    mean, var, k3, k4 = m['cumulants']
    sd = math.sqrt(var)
    ans = {'horizon_seconds': T, 'capital': C, 'mean': float(mean / C), 'sd': sd / C,
         'skew': float(k3 / sd**3) if sd > 0 else None,
         'excess_kurtosis': float(k4 / var**2) if sd > 0 else None,
         'cash_cumulants': m['cumulants'], 'moment_method': 'finite centered transform coefficients',
         'mean_residual_cash': m['numeric_residual'][0]}
    if sd == 0 or _normal_law(k):
        ans.update(_normal_outputs(mean, sd, C))
        ans['distribution_status'] = 'exact'
        ans['diagnostics'] = {'method': 'degenerate atom' if sd == 0 else 'Gaussian finite law'}
        return _complete_loss(k, T, p, ans)
    if samples is not None:
        ans.update(_empirical_outputs(samples, C))
        ans['distribution_status'] = 'numeric'
        return _complete_loss(k, T, p, ans)
    table = _finite_block_law(k, T, p, max_enumeration_ops)
    if table is not None:
        ans.update(table.outputs(C))
        ans['distribution_status'] = 'exact'
        ans['diagnostics'] = {'method': 'finite discrete enumeration', 'atoms': len(table.values)}
        _complete_loss(k, T, p, ans)
        lp = ans['loss_probability']
        rare_missing = ((lp == 0 and min(table.values) < 0 and 'log_loss_probability' not in ans)
                      or (lp == 1 and max(table.values) >= 0 and
                          (not np.isfinite(ans.get('log_nonloss_probability', -np.inf)))))
        if not rare_missing:
            return ans
    halves = _half_block_outputs(k, T, p, C, 8 * max_enumeration_ops)
    if halves is not None:
        ans.update(halves)
        _complete_loss(k, T, p, ans)
        lp = ans['loss_probability']
        rare_missing = ((lp == 0 and halves['diagnostics']['support_low'] < 0 and
                       'log_loss_probability' not in ans) or
                      (lp == 1 and halves['diagnostics']['support_high'] >= 0 and
                       not np.isfinite(ans.get('log_nonloss_probability', -np.inf))))
        if not rare_missing:
            return ans
    lat = _lattice_table(k, T, p, mean, sd, wrap_tolerance, max_lattice_bins, lattice_tick)
    lattice = None
    if lat:
        table, lattice_spec, diag = lat
        ans.update(table.outputs(C))
        ans['diagnostics'] = diag
        ans['distribution_status'] = 'numeric'
        lattice = lattice_spec[0], lattice_spec[3]
        outside = (0 < table.values[0] or 0 > table.values[-1])
        complete = (diag['method'] == 'full-support lattice DFT')
        if complete and min(ans['loss_probability'], 1 - ans['loss_probability']) >= lattice_loss_cutoff:
            return _complete_loss(k, T, p, ans)
        if complete and table.values[0] >= 0:
            ans['loss_probability'] = 0.
            ans['diagnostics']['loss_method'] = 'finite lower support'
            return _complete_loss(k, T, p, ans)
        if complete and table.values[-1] < 0:
            ans['loss_probability'] = 1.
            ans['diagnostics']['loss_method'] = 'finite upper support'
            return _complete_loss(k, T, p, ans)
    else:
        if atoms is None:
            atoms = _ct_atoms(k, T, p)
        if atoms is None:
            ans.update(_atomic_numeric(k, T, p, mean, sd, C, max_fourier_bins, wrap_tolerance))
            return _complete_loss(k, T, p, ans)
        av, ap = np.asarray(atoms[0], dtype=float), np.asarray(atoms[1], dtype=float)
        if (av.shape != ap.shape or av.ndim != 1 or not np.isfinite(av).all() or
                not np.isfinite(ap).all() or np.any(ap < 0) or ap.sum() > 1 + 2e-12):
            raise ValueError("invalid atoms")
        if ap.sum() >= 1.:
            ans.update(_Table(av, ap / ap.sum()).outputs(C))
            ans['distribution_status'] = 'exact'
            ans['diagnostics'] = {'method': 'specified atomic law'}
            return _complete_loss(k, T, p, ans)
        R, bounds = _interval(k, T, p, mean, sd, wrap_tolerance)
        cache = {}
        prev = None
        n = 256
        while n <= max_fourier_bins:
            table, diag = _continuous_table(k, T, p, mean, sd, R, (av, ap), n, cache)
            current = table.outputs(C)
            dq = de = dl = None
            if prev is not None:
                dq = max(abs(current['quantiles'][q] - prev['quantiles'][q]) for q in _QUANTILES)
                de = abs(current['es05'] - prev['es05'])
                dl = abs(current['loss_probability'] - prev['loss_probability'])
            converged = (prev is not None and max(dq, de) < 8e-4 * sd / C and dl < 2e-5)
            if converged or 2 * n > max_fourier_bins:
                break
            prev = current
            n *= 2
        ans.update(current)
        ans['distribution_status'] = 'numeric'
        ans['diagnostics'] = dict(bounds, **diag, method='finite characteristic inversion, known atoms restored',
                                bins=n, half_width_sd=R, atom_count=len(av), atom_probability=float(ap.sum()),
                                converged=converged, quantile_grid_change_roi=dq,
                                es05_grid_change_roi=de, loss_grid_change=dl)
        if _symmetric_start(k, p) and automatic_atoms:
            ans["quantiles"][.5] = 0.
            ans["loss_probability"] = .5
            ans["loss_status"] = "exact"
            ans["diagnostics"]["loss_method"] = "reflection symmetry with positive diffusion"
        outside = (abs(mean) > R * sd)
    rare_mass = min(ans['loss_probability'], 1 - ans['loss_probability'])
    refine = lattice is not None and 5e-9 <= rare_mass < lattice_loss_cutoff
    if outside or refine or rare_mass < 5e-9 or (
            lattice is None and len(atoms[0]) > 0 and mean != 0):
        if k._downside() == 'monotone':
            ans['loss_probability'] = 0.
            ans['diagnostics']['loss_method'] = 'pathwise nondecreasing'
        else:
            tail = _saddle_loss(k, T, p, mean, var, lattice)
            estimated = True
            if tail is not None and lattice is not None:
                exact_tail = _tilted_lattice_loss(k, T, p, tail, lattice_spec, lattice[1], max_lattice_bins)
                if exact_tail is not None:
                    tail = exact_tail
                    estimated = False
            if refine and estimated:
                raise ArithmeticError("requested tilted lattice loss did not resolve")
            if tail is not None and lattice is None:
                ev = _tilted_continuous_loss(k, T, p, tail, atoms, automatic_atoms)
                if ev is not None:
                    tail = ev
                    estimated = False
                elif not outside and min(ans['loss_probability'], 1 - ans['loss_probability']) >= 5e-9:
                    # For a central threshold retain the integrated grid estimate.
                    return _complete_loss(k, T, p, ans)
            if tail is not None:
                ans['loss_probability'] = tail.pop('loss_probability')
                ans['log_loss_probability'] = tail.pop('log_loss_probability')
                ans.update(_tail_logs(tail['log_rare_side_probability'], tail['rare_side'] == 'loss'))
                ans['diagnostics']['loss_tail'] = tail
                ans['loss_status'] = 'leading order' if estimated else 'numeric'
            else:
                ans['loss_probability'] = None
                ans['diagnostics']['loss_method'] = 'rare side unresolved; see wrap-mass bound'
    return _complete_loss(k, T, p, ans)


def roi_profile(kernel, capital, *, initial=0, **options):
    """One day and thirty days using the actual transient law at each horizon."""
    if 'samples' in options:
        raise ValueError("use roi_horizon for horizon-specific path samples")
    return {d: roi_horizon(kernel, d * _DAY, capital, initial=initial, **options) for d in (1, 30)}


# Policies on finite market grids


class MarketBranch(NamedTuple):
    """Atomic event or block branch. Cash is in the owning model's channel order."""
    next_state: object
    weight: float
    cash: tuple
    price_move: float


def compile_policy(model, states, env, mode, policy):
    """Apply policy(observation, env, mode) to the shared model on a declared grid.

    A state must be hashable. All positive-weight successors must be declared.
    The model owns observation filtering, execution, exogenous transitions and
    the joint cash/price holding coefficients. A policy only produces controls.
    """
    if mode not in ("maker", "taker", "mixed"):
        raise ValueError("mode must be maker, taker or mixed")
    states = tuple(states)
    ids = {s:i for i,s in enumerate(states)}
    if not states or len(ids) != len(states):
        raise ValueError("empty or duplicate physical states")
    sources, destinations, weights, rewards, moves = [], [], [], [], []
    drifts, price_drifts, covariances, inventories = [], [], [], []
    for i, state in enumerate(states):
        decision = policy(model.observe(state, env), env, mode)
        drift, price_drift, covariance, inventory = model.holding(state, env, decision)
        drifts.append(drift)
        price_drifts.append(price_drift)
        covariances.append(covariance)
        inventories.append(inventory)
        for branch in model.branches(state, env, mode, decision):
            if branch.weight == 0:
                continue
            if branch.next_state not in ids:
                raise ValueError(f"transition outside declared state grid: {state} -> {branch.next_state}")
            sources.append(i)
            destinations.append(ids[branch.next_state])
            weights.append(branch.weight)
            rewards.append(branch.cash)
            moves.append(branch.price_move)
    cash = np.asarray(rewards).reshape(len(rewards), len(model.channels))
    kernel = AdditiveKernel(len(states), sources, destinations, weights, cash, moves,
                            labels=model.channels, block_seconds=model.block_seconds,
                            drift=drifts, price_drift=price_drifts, covariance=covariances,
                            inventory=inventories)
    reflect = getattr(model, "price_reflection", None)
    if reflect is not None:
        kernel._reflection = _continuous_reflection(kernel, [ids[reflect(s)] for s in states])
    return kernel


@dataclass(frozen=True)
class Reservations:
    """Max all-in buy, minimum net sale, side sizes in base, expressed at decision."""
    buy: float
    sell: float
    buy_size: float
    sell_size: float

    def __post_init__(self):
        if not all(isfinite(v) for v in (self.buy,self.sell,self.buy_size,self.sell_size)):
            raise ValueError("nonfinite reservation or quantity")
        if min(self.buy_size,self.sell_size) < 0:
            raise ValueError("negative offered size")


class BookObservation(NamedTuple):
    inventory: float
    outside: Touch
    reference: float
    decision_interval: float


@dataclass(frozen=True)
class BatchOpportunity:
    """Reduced fixed-period, one-external-order batch with absolute limit prices.

    The public snapshot at the end of the last batch is the decision input.
    All orders expire after their eligible batch. An independent outside order
    has side/size/reach marks. A batch's price innovation precedes trading at
    that batch. Price increments in the market law are discretized by normal
    bin probabilities. No future signal is supplied to the policy.
    """
    block_seconds: float
    lower_lots: int
    upper_lots: int
    subdivisions: int = 2
    sigma_cutoff: float = 6.
    channels = ("spread","fees","fair_value_basis","fill_mark","inventory_mark","messages")

    def __post_init__(self):
        if not isfinite(self.block_seconds) or self.block_seconds < .001:
            raise ValueError("invalid decision interval")
        if any(not isinstance(k,int) for k in (self.lower_lots,self.upper_lots,self.subdivisions)):
            raise ValueError("integer grid required")
        if self.lower_lots >= self.upper_lots or self.subdivisions<1 or self.sigma_cutoff<2:
            raise ValueError("invalid inventory bounds or price projection")

    def states(self):
        return [(q,sign,phase) for q in range(self.lower_lots,self.upper_lots+1)
                for sign in (-1,1) for phase in range(self.subdivisions)]

    def _mark(self, env, phase):
        anchor = env.grid.price_index(env.capital_mark,"floor")
        return env.grid.price(anchor) + phase*env.grid.tick/self.subdivisions

    def _touch(self, env, mark, sign):
        snapshot = env.outside_book(mark, sign*env.dislocation, 1)
        return Touch(snapshot.bid,snapshot.ask,env.size_at_depth,env.size_at_depth)

    def observe(self, state, env):
        q, sign, phase = state
        mark = self._mark(env,phase)
        return BookObservation(q*env.grid.lot,self._touch(env,mark,sign),mark,self.block_seconds)

    def holding(self, state, env, decision):
        # Diffusive endpoint increments are integrated as joint marked branches.
        return (0.,)*len(self.channels), 0., np.zeros((2,2)), state[0]*env.grid.lot

    def _price_steps(self, env):
        sd = env.sigma*sqrt(self.block_seconds)
        if sd==0:
            return [(0,1.)]
        spacing = env.grid.tick/self.subdivisions
        if not isfinite(sd) or sd < 0:
            raise ValueError("invalid Brownian scale")
        extent = max(1,int(math.ceil(self.sigma_cutoff*sd/spacing)))
        steps = []
        for k in range(-extent,extent+1):
            # erfc at positive arguments gives small tail masses without 1-CDF cancellation.
            lo = max(0.,(abs(k)-.5)*spacing/sd)
            hi = (abs(k)+.5)*spacing/sd
            right_tail = 0. if abs(k)==extent else .5*erfc(hi/sqrt(2))
            mass = .5*erfc(lo/sqrt(2))-right_tail
            if k==0:
                mass *= 2
            if mass>0:
                steps.append((k,mass))
        return steps

    def _orders(self, state, env, mode, decision):
        if isinstance(decision, Reservations):
            decision = (QuoteIntent(1,decision.buy,decision.buy_size),
                        QuoteIntent(-1,decision.sell,decision.sell_size))
        q = state[0]
        snap = self.observe(state,env)
        capacity = {1:self.upper_lots-q, -1:q-self.lower_lots}
        orders = []
        for intent in (() if decision is None else decision):
            if not isinstance(intent,QuoteIntent):
                raise TypeError("one-visit orders must be fee-inclusive quote intents")
            if intent.good_through is not None or intent.priority_rate or intent.reduce_only:
                raise ValueError("one-visit verification uses ordinary orders expiring after clearing")
            side = _side(intent.side)
            if not isfinite(intent.size) or intent.size < 0 or not isfinite(intent.reservation):
                raise ValueError("invalid tranche size or reservation")
            size = min(intent.size,env.grid.units(capacity[side]))
            order = mode_order(mode,side,intent.reservation,size,snap.outside,
                               env.grid, Fee(env.maker_fee), Fee(env.taker_fee))
            if order is not None:
                if len(orders) >= min(env.max_orders,env.max_messages):
                    raise ValueError("one-visit fixture requires sufficient message and pending-order slots")
                orders.append(order)
                capacity[side] -= order.lots
        return orders

    def _reachable_passive(self, orders, touch, env):
        resting = []
        for order in orders:
            if order.kind != "post_only":
                continue
            contra = list(touch.ladder(order.side,order.lots,env.size_at_depth))
            contra.extend((other.limit,other.lots,True) for other in resting if other.side==-order.side)
            contra.sort(key=lambda level:order.side*level[0])
            _, remainder = match_at_effect(order,contra)
            if remainder:
                resting.append(order)
        return resting

    def _passive_events(self, live, touch, env):
        """Joint fills at nested price thresholds for one signed customer visit."""
        rate = env.hit_intercept*exp(env.kappa*env.half_spread)
        side_visit = -.5*expm1(-2*rate*self.block_seconds)
        midpoint = touch.midpoint(env.grid)
        miss_mass = 1.
        for side in (1,-1):
            ranked = sorted((i for i,o in enumerate(live) if o.side==side),
                            key=lambda i:-side*live[i].limit)
            reaches = [hawkes_reach(side*(midpoint-env.grid.price(live[i].limit)),
                                    env.half_spread,env.kappa) for i in ranked]
            if not reaches:
                continue
            miss_mass -= side_visit*reaches[0]
            reaches.append(0.)
            outcomes = {}
            for last,(outer,inner) in enumerate(zip(reaches,reaches[1:])):
                # Every crossed better price participates, including all earlier
                # orders at an equal price. Their combined fills use one size draw.
                prefix_mass = side_visit*(outer-inner)
                if not prefix_mass:
                    continue
                for incoming,probability in env.size_law:
                    remaining = int(incoming)
                    fills = []
                    for idx in ranked[:last+1]:
                        lots = min(live[idx].lots,remaining)
                        fills.append((idx,lots))
                        remaining -= lots
                        if not remaining:
                            break
                    informed = env.informed_chance(incoming)
                    for shock,weight in ((False,1-informed),(True,informed)):
                        mass = prefix_mass*probability*weight
                        if mass:
                            key = tuple(fills),shock
                            outcomes[key] = outcomes.get(key,0.)+mass
            for (fills,shock),mass in outcomes.items():
                yield fills,shock,mass
        if miss_mass > 0:
            yield (),False,miss_mass

    def _ioc_fills(self, orders, live, passive_fills, book, env, inventory):
        """Walk each side's single replenished ladder through all protected IOCs."""
        immediate = [o for o in orders if o.kind=="ioc"]
        if not immediate:
            return
        outside = {}
        filled_at = dict(passive_fills)
        for side in (1,-1):
            requested = sum(o.lots for o in immediate if o.side==side)
            outside[side] = {tick:lots for tick,lots,_ in
                             book.ladder(side,requested,env.size_at_depth)}
        for order in immediate:
            depth = outside[order.side]
            contra = [(tick,lots,False) for tick,lots in depth.items() if lots]
            for i,resting in enumerate(live):
                leftover = resting.lots-filled_at.get(i,0)
                if resting.side==-order.side and leftover:
                    contra.append((resting.limit,leftover,True))
            # External size precedes our surviving resting size at a tie.
            contra.sort(key=lambda level:order.side*level[0])
            executions,_ = match_at_effect(order,contra,current_position_lots=inventory)
            for tick,lots in executions:
                depth[tick] -= lots
                inventory += order.side*lots
                yield order.side,tick,lots

    def branches(self, state, env, mode, decision):
        if env.observation_delay+env.effect_delay > self.block_seconds:
            raise ValueError("instruction cannot reach this batch from the previous public snapshot")
        q, sign, phase = state
        orders = self._orders(state,env,mode,decision)
        initial_mark = self._mark(env,phase)
        spacing = env.grid.tick/self.subdivisions
        flip = sign_transition_probability(env.reversion/2,self.block_seconds)
        # Amount at chance of informed hit is stochastically rounded to the
        # price grid, preserving conditional signed mean at every refinement.
        informed_units = env.informed_move/spacing
        low = math.floor(informed_units)
        rem = informed_units-low
        jump_law = [(low,1-rem),(low+1,rem)]
        for steps, step_mass in self._price_steps(env):
            mark = initial_mark+steps*spacing
            for end_sign, sign_mass in ((sign,1-flip),(-sign,flip)):
                book = self._touch(env,mark,end_sign)
                live = self._reachable_passive(orders,book,env)
                for fills,informed,fill_mass in self._passive_events(live,book,env):
                    if fill_mass == 0:
                        continue
                    for magnitude, mark_mass in (jump_law if informed else [(0,1.)]):
                        if mark_mass == 0:
                            continue
                        signed_jump = -live[fills[0][0]].side*magnitude if fills else 0
                        jump = signed_jump*spacing
                        cash = dict.fromkeys(self.channels,0.)
                        cash["messages"] = -env.new_cost*len(orders)
                        cash["inventory_mark"] = q*env.grid.lot*(steps*spacing+jump)
                        new_q = q
                        mid = book.midpoint(env.grid)
                        for i,lots in fills:
                            filled = live[i]
                            qty = filled.side*env.grid.units(lots)
                            # Old inventory already owns the one whole-sweep shock.
                            passive = fill_attribution(0.,qty,env.grid.price(filled.limit),
                                                       mid,mark,jump,env.maker_fee)
                            for label,value in passive.items():
                                cash[label] += value
                            new_q += filled.side*lots
                        for side,tick,lots in self._ioc_fills(orders,live,fills,book,env,new_q):
                            qty = side*env.grid.units(lots)
                            active = fill_attribution(new_q*env.grid.lot,qty,env.grid.price(tick),
                                                      mid,mark+jump,0.,env.taker_fee)
                            for label,value in active.items():
                                cash[label] += value
                            new_q += side*lots
                        if not self.lower_lots<=new_q<=self.upper_lots:
                            raise ArithmeticError("inventory limit violated")
                        nxt = (new_q,end_sign,(phase+steps+signed_jump)%self.subdivisions)
                        yield MarketBranch(nxt,step_mass*sign_mass*fill_mass*mark_mass,
                                           tuple(cash[k] for k in self.channels),(steps+signed_jump)*spacing)


# FIFO path simulation on the illustrative primary venue


@dataclass(frozen=True)
class QuoteIntent:
    """Signed side, fee-inclusive reservation and quantity in shares."""
    side: int
    reservation: Union[float, Decimal, Fraction]
    size: float
    good_through: Optional[float] = None
    expiry_clock: str = "time"
    reduce_only: bool = False
    priority_rate: int = 0


@dataclass(frozen=True)
class CancelIntent:
    identifier: int


class OrderNotice(NamedTuple):
    source: float
    identifier: int
    status: str
    side: int
    tick: Optional[int]
    fill_lots: int
    remaining: int
    fee_cash: float = 0.
    penalty_cash: float = 0.


class PublicTrade(NamedTuple):
    source: float
    taker_side: int
    tick: int
    lots: int


class TouchDepletion(NamedTuple):
    """One outside aggressor consumed the last outside lot at its initial touch."""
    source: float
    taker_side: int


class PublicBookEvent(NamedTuple):
    source: float
    kind: str
    side: int
    tick: int
    lots: int


class SpotCashImage(NamedTuple):
    """Settled currency in one unpooled spot wallet at publication time."""
    source: float
    balance: float
    reserved: float
    free: float


class PrivateAccountImage(NamedTuple):
    source: float
    margin_equity: Optional[float]
    reward_eligible: bool
    tier_eligible: bool
    programme_epoch: int
    maker_units: float
    previous_maker_units: float
    maker_fee: object
    taker_fee: object
    fee_until: Optional[float]
    message_slots: int
    message_reset: float
    stopped: bool = False
    spot_cash: Optional[SpotCashImage] = None


class InsideRemoval(NamedTuple):
    """Verified final outside lot at the best, with its immediately preceding contra."""
    source: float
    cause: str
    side: int
    tick: int
    contra: int


class MarketImage(NamedTuple):
    source: float
    touch: object
    direction: Optional[int]
    stress: Optional[int]
    oracle: Optional[float]
    perp_mark: Optional[float]
    bids: tuple
    asks: tuple
    own_displayed: tuple
    priority_stake: Optional[tuple] = None
    account: Optional[PrivateAccountImage] = None
    customer_window: Optional[CustomerWindow] = None
    last_signed_sweep: Optional[tuple] = None
    removal: Optional[InsideRemoval] = None
    external_fifo: bool = False

    def best_two_levels(self):
        """Return occupied bid and ask prefixes, or None for a contradictory image."""
        touch = self.touch
        if not isinstance(touch, Touch):
            return None
        result = []
        for side, levels, price, size in ((1, self.bids, touch.bid, touch.bid_lots),
                                          (-1, self.asks, touch.ask, touch.ask_lots)):
            if not isinstance(levels, tuple) or not levels:
                return None
            prefix = []
            for row in levels[:2]:
                if (not isinstance(row, tuple) or len(row) != 2
                        or not _integer(row[0]) or not _integer(row[1]) or row[1] <= 0):
                    return None
                tick, lots = int(row[0]), int(row[1])
                if not prefix and (tick, lots) != (price, size):
                    return None
                if prefix and side * (price - tick) <= 0:
                    return None
                prefix.append((tick, lots))
            result.append(tuple(prefix))
        return tuple(result)


def fixed_share_fee(fee, quoted=None):
    """Validate a per-share quote and, when specified, its published amount."""
    return (isinstance(fee, Fee) and _band_input(fee.fraction) and not fee.fraction
            and _band_input(fee.per_share)
            and (quoted is None or _band_number(fee.per_share) == _band_number(quoted)))


def renewed_fixed_book(image, env, *, touch_only=False):
    """Check a fresh FIFO ladder with fixed charges and no incentive programmes."""
    account = image.account
    if (not isinstance(account, PrivateAccountImage)
            or not isinstance(account.tier_eligible, (bool,np.bool_)) or account.tier_eligible
            or not isinstance(account.reward_eligible, (bool,np.bool_)) or account.reward_eligible
            or account.fee_until is not None or not _reported_number(image.perp_mark)):
        return False
    if (not fixed_share_fee(account.maker_fee, env.maker_fee)
            or not fixed_share_fee(account.taker_fee, env.taker_fee)):
        return False
    levels = image.best_two_levels()
    if levels is None:
        return False
    for side, rows in zip((1,-1), levels):
        if touch_only:
            rows = rows[:1]
        if any(lots != env.size_at_depth or tick != rows[0][0]-side*i
               for i,(tick,lots) in enumerate(rows)):
            return False
    return True


def visible_disposal_score(image, side, clip_lots, cap_ticks):
    """Capped outside-depth shortfall and guaranteed prefix lots at image.source.

    A self-match cancels an incoming residual. Aggregate size at a mixed level
    does not establish the outside lots ahead, so stop before its first own
    share. Charge unobserved/unavailable lots the scoring cap only.
    """
    side=_side(side)
    clip_lots,cap_ticks=_count(clip_lots),_count(cap_ticks)
    if not clip_lots or not cap_ticks:
        raise ValueError("clip and shortfall cap must be positive")
    own={}
    for _,resting,tick,n in image.own_displayed:
        if resting==-side:
            own[tick]=own.get(tick,0)+n
    levels=image.asks if side==1 else image.bids
    if any(own.get(tick,0)>n for tick,n in levels):
        raise ValueError("private quantity exceeds the same-date displayed size")
    touch=next((tick for tick,n in levels if n>own.get(tick,0)),None)
    matched=shortfall=0
    if touch is not None:
        for tick,n in levels:
            steps=side*(tick-touch)
            if own.get(tick) or steps>cap_ticks:
                break
            take=min(clip_lots-matched,n)
            matched+=take
            shortfall+=take*steps
            if matched==clip_lots:
                break
    return (shortfall+(clip_lots-matched)*cap_ticks)/(clip_lots*cap_ticks),matched


class KnownOrder(NamedTuple):
    identifier: int
    submitted: float
    order: object
    remaining: int
    status: str
    cancel_due: Optional[float] = None


class PathObservation(NamedTuple):
    time: float
    image: MarketImage
    inventory: float
    orders: tuple
    notices: tuple
    trades: tuple
    book_events: tuple
    scheduled_sweeps: tuple = ()
    last_fill: Optional[OrderNotice] = None
    last_depletion: Optional[TouchDepletion] = None
    prior_marks: tuple = ()
    previous: Optional["TurnoverWindow"] = None
    lag: Optional[float] = None
    confirmed_stop: bool = False


@lru_cache(maxsize=128, typed=True)
def _band_number(value):
    """Reuse exact price, size and date ratios on the fixed-band order path."""
    return value if isinstance(value, Fraction) else Fraction(str(value))


def _reported_number(value):
    try:
        return (_integer(value) or isinstance(value, (float, np.floating))) and isfinite(value)
    except OverflowError:
        # An integral report can exceed the range of the execution clock.
        return False


def _band_input(value):
    """An exact ratio or a finite numerical feed value."""
    return isinstance(value, Fraction) or _reported_number(value)


def _report_date(value, exact):
    if exact and isinstance(value, Fraction):
        return value
    return _decimal(value) if _reported_number(value) else None


def _delivery_time(source, env):
    return float(_decimal(source) + _decimal(env.observation_delay))


def _delivered(source, now, env):
    """Use the publication clock of the shared delivery queue."""
    return (_reported_number(source) and source >= 0 and _reported_number(now)
            and _reported_number(env.observation_delay) and env.observation_delay >= 0
            and _decimal(_delivery_time(source, env)) <= _decimal(now))


def _mesh_index(source, step):
    """Invert the rounded publication clock, rejecting off-mesh sources."""
    if not _reported_number(source) or source < 0:
        return None
    date = _decimal(source)
    index = round(date/step)
    return index if _decimal(float(index*step)) == date else None


def current_mesh_image(source, now, env, *, history=0):
    """A delivered publication, with the following delivery still in transit."""
    if (not _reported_number(env.snapshot_interval) or env.snapshot_interval <= 0
            or not _delivered(source, now, env)):
        return False
    step = _decimal(env.snapshot_interval)
    index = _mesh_index(source, step)
    return (index is not None and index >= history
            and _decimal(now) < _decimal(_delivery_time(float((index+1)*step), env)))


def delivered_fill(report, now, env):
    """Return the reconciled fill with full-width integers, or None if invalid."""
    if (not isinstance(report, OrderNotice) or report.status not in ("maker_fill", "taker_fill")
            or not _reported_number(report.fee_cash) or not _delivered(report.source, now, env)):
        return None
    fields = report.identifier, report.side, report.tick, report.fill_lots, report.remaining
    if (not all(map(_integer, fields)) or report.identifier <= 0 or report.side not in (-1, 1)
            or report.fill_lots <= 0 or report.remaining < 0):
        return None
    if all(type(value) is int for value in fields):
        return report
    return report._replace(identifier=int(report.identifier), side=int(report.side),
                           tick=int(report.tick), fill_lots=int(report.fill_lots),
                           remaining=int(report.remaining))


def delivered_depletion_side(event, now, env):
    """Return the aggressor sign in signed arithmetic, or None for an unusable event."""
    if (isinstance(event, TouchDepletion) and _integer(event.taker_side)
            and event.taker_side in (-1, 1) and _delivered(event.source, now, env)):
        return int(event.taker_side)
    return None


def delivered_account_image(state, env, *, exact_dates=False):
    """A synchronized active account can support cancellation with orders still live."""
    if (not isinstance(state, PathObservation) or state.confirmed_stop is not False
            or not isinstance(state.orders, tuple)):
        return None
    image = state.image
    if not isinstance(image, MarketImage) or not active_account(image, env, exact_dates=exact_dates):
        return None
    if exact_dates:
        if (not _band_input(env.observation_delay) or env.observation_delay < 0 or
                _report_date(state.time, True) is None or
                _band_number(state.time) < _band_number(image.source) + _band_number(env.observation_delay)):
            return None
    elif not _delivered(image.source, state.time, env):
        return None
    return image


def active_account(image, env, *, exact_dates=False):
    """Check ledger dates and allowances independently of the publication clock."""
    account = image.account
    if (not isinstance(account, PrivateAccountImage)
            or not isinstance(account.stopped, (bool, np.bool_)) or account.stopped
            or not isinstance(account.tier_eligible, (bool, np.bool_))
            or not _integer(account.message_slots) or not 0 <= account.message_slots <= env.max_messages):
        return False
    source = _report_date(image.source, exact_dates)
    reset = _report_date(account.message_reset, exact_dates)
    if (source is None or source < 0 or _report_date(account.source, exact_dates) != source
            or reset is None or reset <= source):
        return False
    if account.tier_eligible:
        end = _report_date(account.fee_until, exact_dates)
        return isinstance(account.maker_fee, Fee) and end is not None and end > source
    return True


def new_cohort_image(state, env, *, exact_dates=False):
    """Return a delivered book and matching active ledger with no previous commitments."""
    image = delivered_account_image(state, env, exact_dates=exact_dates)
    if (image is None or state.orders or not isinstance(image.own_displayed, tuple)
            or image.own_displayed or not isinstance(image.touch, Touch)):
        return None
    return image


def current_band_image(view, env, *, history=0):
    """Current mark, outside book and fixed per-share terms for a fresh cohort."""
    image = new_cohort_image(view, env)
    return current_pricing_image(image, view, env, history=history)


def current_pricing_image(image, view, env, *, history=0):
    """Validate prices and fees after checking the delivered account, also during review."""
    if (image is None or not current_mesh_image(image.source, view.time, env, history=history)
            or image.best_two_levels() is None or not _band_input(image.perp_mark)
            or not _reported_number(view.inventory)
            or not _reported_number(env.half_spread) or env.half_spread <= 0):
        return None
    account = image.account
    if (not fixed_share_fee(account.taker_fee, env.taker_fee)
            or not fixed_share_fee(account.maker_fee, None if account.tier_eligible else env.maker_fee)
            or (not account.tier_eligible and account.fee_until is not None)
            or _band_number(account.maker_fee.per_share) > _band_number(env.maker_fee)):
        return None
    return image


def fixed_band_orders(state, env, mode, cap_lots, band_ratio, quantities, *, use_oracle=False,
                      lifetime_steps=1, size_at_price=None, center_shift=0, good_through=None):
    """Price a new pair only after the previous tickets have been reconciled.

    quantities(i, cap, state) returns intended bid and ask lots. The policy
    chooses sizes, reference and any center shift in price units.
    This function enforces the shared limits,
    message slots, fee bounds, expiration and mode on the delivered book.
    An optional size_at_price(order, fee) can reduce that feasible clip at
    its actual tick. Recheck the minimum before consuming a message slot.
    A scheduled visit may give a fixed time cutoff instead of a decision count.
    """
    if mode not in MODE_NAMES:
        raise ValueError("unknown mode")
    if not isinstance(state, (BookObservation, PathObservation)) or not _reported_number(state.inventory):
        return ()
    grid = env.grid
    lot = _band_number(grid.lot)
    q = _band_number(state.inventory) / lot
    cap = min(cap_lots, grid.lot_count(env.size_benchmark))
    if q.denominator != 1 or abs(q) > cap or not cap or not grid.can_report_lots(2*cap):
        return ()
    q = int(q)
    expiry = good_through
    slots = min(env.max_orders, env.max_messages)
    maker_fee = env.trading_fee("maker")
    taker_fee = env.trading_fee("taker")
    if isinstance(state, BookObservation):
        # A shared one-visit experiment exposes an empty owner book, with expiry
        # and any marketable quantity handled by that experiment's batch law.
        if good_through is not None:
            raise ValueError("absolute expiry requires a dated book observation")
        if not isinstance(state.outside, Touch):
            return ()
        mark, touch = state.reference, state.outside
    else:
        image = new_cohort_image(state, env, exact_dates=expiry is not None)
        if image is None:
            return ()
        account = image.account
        mark = image.oracle if use_oracle else image.perp_mark
        touch = image.touch
        if expiry is not None:
            # Compare the exact effect date before encoding an inclusive deadline.
            deadline = _band_number(expiry)
            arrival = _band_number(state.time) + _band_number(env.effect_delay)
            if env.batch_interval:
                batch = _band_number(env.batch_interval)
                arrival = math.ceil(arrival/batch)*batch
            expiry = float(deadline)
            if not isfinite(expiry) or _band_number(expiry) != deadline or arrival > deadline:
                return ()
        else:
            arrival = env.effect_at(state.time)
            if not _count(lifetime_steps):
                raise ValueError("quote lifetime must be a positive number of decisions")
            expiry = float(_band_number(arrival) + lifetime_steps * _band_number(env.decision))
        date = _band_number if good_through is not None else _decimal
        if date(state.time) < date(account.message_reset):
            slots = min(slots, account.message_slots)
        if account.tier_eligible and date(expiry) < date(account.fee_until):
            maker_fee = account.maker_fee
    if not _band_input(mark) or slots < 1:
        return ()
    center = _band_number(mark) + _band_number(center_shift)
    width = _band_number(env.half_spread) * _band_number(band_ratio)
    bid, ask = quantities(q, cap, state)
    # Prefer the side which initially reduces exposure if a remaining slot can
    # serve only one side. At flat inventory give the first slot to the bid.
    sides = (-1, 1) if q > 0 else (1, -1)
    orders = []
    for side in sides:
        lots = _count(bid if side == 1 else ask)
        if lots > cap - side*q:
            raise ValueError("order exceeds the funded side limit")
        if lots:
            shares = grid.units(lots)
            reservation = center - side * width
            order = mode_order(mode, side, reservation, shares, touch, grid, maker_fee,
                                  taker_fee, good_through=expiry)
            if order is not None:
                if size_at_price is not None:
                    fee = taker_fee if order.kind == "ioc" else maker_fee
                    chosen = _count(size_at_price(order, fee))
                    if chosen > lots:
                        raise ValueError("price-dependent sizing exceeds the reserved quantity")
                    if not grid.admits(chosen, order.limit):
                        continue
                    shares = grid.units(chosen)
                orders.append(QuoteIntent(side, reservation, shares, good_through=expiry))
                if len(orders) == slots:
                    break
    return tuple(orders)


class _PathQueueBook:
    """Infinite default-depth outside ladder plus sparse deviations and ordered own slices.

    owner 0 means external lots. Anchors delimit the two outside half-lines.
    Empty overrides are real depleted levels until retired by the reference.
    """
    def __init__(self, touch, depth, level_cap):
        self.anchors = {1:touch.bid, -1:touch.ask}
        self.depth = depth
        self.levels = {}
        self.level_cap = level_cap
        self.store(1,touch.bid,[(0,touch.bid_lots)])
        self.store(-1,touch.ask,[(0,touch.ask_lots)])

    def row(self, side, tick):
        level = self.levels.get((side,tick))
        if level is not None:
            return level
        return [(0,self.depth)] if side*(self.anchors[side]-tick)>=0 else []

    def store(self, side, tick, row):
        compact = []
        for owner, size in row:
            if size:
                if not owner and compact and not compact[-1][0]:
                    compact[-1] = (0,compact[-1][1]+size)
                else:
                    compact.append((owner,size))
        default = [(0,self.depth)] if side*(self.anchors[side]-tick)>=0 else []
        if compact==default:
            self.levels.pop((side,tick),None)
        else:
            self.levels[side,tick] = compact
        if len(self.levels)>self.level_cap:
            raise RuntimeError("FIFO level cap exceeded; increase level_cap")

    def external(self, side, tick):
        volume = 0
        for owner, lots in self.row(side, tick):
            if not owner:
                volume += lots
        return volume

    def outside_best(self, side):
        tick = self.anchors[side]
        while not self.external(side,tick):
            tick -= side
        return tick

    def normalization_shift(self):
        return sum(self.outside_best(side)-self.anchors[side] for side in (1, -1))

    def outside(self):
        bid,ask = self.outside_best(1),self.outside_best(-1)
        return Touch(bid,ask,self.external(1,bid),self.external(-1,ask))

    def best(self, side):
        tick = self.outside_best(side)
        for (level_side,price), row in self.levels.items():
            if level_side==side and side*(price-tick)>0 and row:
                tick = price
        return tick

    def occupied_levels(self,side):
        tick = self.best(side)
        while True:
            row = self.row(side,tick)
            if row:
                yield tick,row
            # An isolated improving dealer price can be far from the implicit
            # outside ladder. Jump over empty ticks in that gap.
            outside = self.outside_best(side)
            if side*(tick-outside)>0:
                tick = max((p for (s,p),r in self.levels.items()
                            if s==side and r and side*outside<side*p<side*tick),
                           key=lambda p:side*p,default=outside)
            else:
                tick -= side

    def displayed_levels(self, side, count):
        levels=[]
        if count>0:
            for tick,row in self.occupied_levels(side):
                levels.append((tick,sum(n for _,n in row)))
                if len(levels)==count:
                    break
        return tuple(levels)

    def displayed(self):
        bid,ask = self.best(1),self.best(-1)
        return Touch(bid,ask,sum(n for _,n in self.row(1,bid)),sum(n for _,n in self.row(-1,ask)))

    def join(self, side, tick, owner, lots):
        self.store(side,tick,[*self.row(side,tick),(owner,lots)])

    def delete(self, side, tick, owner):
        self.store(side,tick,[(o,n) for o,n in self.row(side,tick) if o!=owner])

    def cancel_outside(self, side, tick, lots, rng):
        row = self.row(side,tick)
        population = self.external(side,tick)
        draws = min(population,lots)
        new = []
        for owner,n in row:
            removed = 0
            if not owner:
                if draws:
                    removed = draws if population==n else int(rng.hypergeometric(n,population-n,draws))
                    draws -= removed
                population -= n
            new.append((owner,n-removed))
        self.store(side,tick,new)

    def sweep(self, taker_side, lots, limit, own_aggressor, execute, reducible):
        """Execute one incoming sweep. execute(owner,tick,n) receives each physical slice.

        A reduce-only passive order can shrink at the instant it is reached.
        Its ineligible residual is canceled without consuming aggressor volume.
        """
        side = -taker_side
        while lots:
            tick = self.best(side)
            if limit is not None and taker_side*(limit-tick)<0:
                break
            row = self.row(side,tick)
            new = []
            for j,(owner,n) in enumerate(row):
                if owner and own_aggressor:
                    self.store(side,tick,new+row[j:])
                    return lots
                eligible = reducible(owner,n) if owner else n
                fill = min(eligible,lots)
                if fill:
                    execute(owner,tick,fill)
                    lots -= fill
                if eligible>fill:
                    new.append((owner,eligible-fill))
                if not lots:
                    new.extend(row[j+1:])
                    break
            self.store(side,tick,new)
        return lots

    def renew_rival_quotes(self, bid, ask, execute, reducible):
        """Replace external levels at the default depth, preserving older firm orders."""
        incumbents = {(side, tick): [(oid, n) for oid, n in row if oid]
                      for (side, tick), row in self.levels.items() if any(oid for oid, _ in row)}
        if not incumbents:
            self.anchors = {1: bid, -1: ask}
            self.levels.clear()
            return
        # Outside the union of the old firm orders and the new inside prices,
        # the default deep ladder cannot execute against an incumbent.
        limits = [tick for _, tick in incumbents] + [bid, ask]
        self.anchors = {1: min(limits) - 1, -1: max(limits) + 1}
        self.levels = incumbents
        self.reanchor(bid, ask, execute, reducible)

    def reanchor(self, bid, ask, execute, reducible, new_depth=None):
        """Incoming new levels cross the old queue in price/time order, with one volume each.

        A crossed outside level and a dealer at the same price compete for that one
        volume. The leftover goes behind any dealer already resting at the new level.
        Retiring a level withdraws external interest; dealer limits never shift.
        """
        for side,target in ((1,bid),(-1,ask)):
            old = self.anchors[side]
            if side*(target-old)<=0:
                continue
            volume=(lambda tick:self.depth) if new_depth is None else (lambda tick:new_depth(side,tick))
            # If no old contra order is marketable, all implicit levels have default
            # depth. Only an existing tagged row needs an explicit outside tail.
            nearest = self.best(-side)
            start_cross = max(side*(old+side),side*nearest)
            for (s,tick),row in list(self.levels.items()):
                if s==side and side*old<side*tick<min(side*target+1,start_cross):
                    self.store(side,tick,[*row,(0,volume(tick))])
            if new_depth is not None and side*target<start_cross and (side,target) not in self.levels:
                self.store(side,target,[(0,volume(target))])
            if side*target-start_cross>self.level_cap:
                raise RuntimeError("reference jump exceeds level_cap")
            for signed_tick in range(start_cross,side*target+1):
                tick = side*signed_tick
                residual = self.sweep(side,volume(tick),tick,False,execute,reducible)
                self.store(side,tick,[*self.row(side,tick),(0,residual)])
                # An all-consumed new level is empty inside the new outside band.
                if not residual and (side,tick) not in self.levels:
                    self.levels[side,tick] = []
            self.anchors[side]=target
        # Retire old contra liquidity after the arriving sweep(s) have competed
        # against its ranks. Surviving levels retain their complete FIFO slices.
        for side,target in ((1,bid),(-1,ask)):
            self.anchors[side]=target
            for (s,tick),row in list(self.levels.items()):
                if s==side:
                    if side*(tick-target)>0:
                        row = [(o,n) for o,n in row if o]
                    self.store(side,tick,row)

class _PriorityTag(int):
    """Owner ID plus the physical placement record retained during partial fills."""
    def __new__(cls, owner, when, rate, protected=False):
        tag=int.__new__(cls,owner)
        tag.when,tag.rate,tag.protected=when,rate,protected
        return tag


class _PriorityQueueBook(_PathQueueBook):
    """FIFO outside a single price's current unlocked ALO suffix."""
    def __init__(self,touch,depth,level_cap,now,terms):
        self.now,self.terms=now,terms
        self.seeding=True
        self.legacy=_PriorityTag(0,float("-inf"),0,True)
        super().__init__(touch,depth,level_cap)
        self.seeding=False

    def _protect(self,row):
        end=0
        for i,(tag,n) in enumerate(row):
            if tag.protected or self.now()>=float(_decimal(tag.when)+_decimal(self.terms.window)):
                end=i+1
        for tag,n in row[:end]:
            tag.protected=True
        return row

    def row(self,side,tick):
        row=self.levels.get((side,tick))
        if row is None:
            return [(self.legacy,self.depth)] if side*(self.anchors[side]-tick)>=0 else []
        return self._protect(row)

    def store(self,side,tick,row):
        key=(side,tick)
        self._protect(self.levels.get(key,()))
        compact=[]
        for owner,size in row:
            if not size:
                continue
            if isinstance(owner,_PriorityTag):
                tag=owner
            elif self.seeding:
                tag=self.legacy
            else:
                tag=_PriorityTag(owner,self.now(),0)
            # Removing an old anchor's outside liquidity never unlocks a surviving prefix.
            if not tag and compact and not compact[-1][0]:
                before,n=compact[-1]
                if (before.protected and tag.protected or
                    (before.when,before.rate,before.protected)==(tag.when,tag.rate,tag.protected)):
                    compact[-1]=(before,n+size)
                    continue
            compact.append((tag,size))
        inside=side*(self.anchors[side]-tick)>=0
        if (not inside and not compact or inside and len(compact)==1 and
                not compact[0][0] and compact[0][0].protected and compact[0][1]==self.depth):
            self.levels.pop(key,None)
        else:
            self.levels[key]=compact
        if len(self.levels)>self.level_cap:
            raise RuntimeError("priority level cap exceeded; increase level_cap")

    def renew_rival_quotes(self, bid, ask, execute, reducible):
        """Preserve earned locks and timestamp both sides of a new outside pair."""
        # Removing an aged rival can leave a younger dealer in the locked prefix.
        for row in self.levels.values():
            self._protect(row)
        super().renew_rival_quotes(bid, ask, execute, reducible)
        if not self.levels:
            # The plain FIFO fast path represents a fresh pair as implicit depth.
            # Here implicit depth predates the priority window.
            self.store(1, bid, [(0, self.depth)])
            self.store(-1, ask, [(0, self.depth)])

    def join(self,side,tick,owner,lots,rate=0):
        if not lots:
            return
        row=self.row(side,tick)
        position=len(row)
        while position:
            prior=row[position-1][0]
            if prior.protected or prior.rate>=rate:
                break
            position-=1
        tag=_PriorityTag(owner,self.now(),rate)
        self.store(side,tick,[*row[:position],(tag,lots),*row[position:]])

    def sweep(self,taker_side,lots,limit,own_aggressor,execute,reducible):
        # Internal queue tags carry rival-dependent locks. A public tape or
        # private fill notice receives only the original scalar identifier.
        return super().sweep(taker_side,lots,limit,own_aggressor,
            lambda owner,tick,n:execute(int(owner),tick,n),lambda owner,n:reducible(int(owner),n))

    def reanchor(self,bid,ask,execute,reducible,new_depth=None):
        # FIFO implicitly seeds new prices. Young zero-rate liquidity at *every*
        # newly arrived level needs a timestamp in the specialized market.
        for side,target in ((1,bid),(-1,ask)):
            old=self.anchors[side]
            width=side*(target-old)
            if width>self.level_cap:
                raise RuntimeError("priority reference jump exceeds level_cap")
            for i in range(1,width+1):
                self.levels.setdefault((side,old+side*i),[])
        super().reanchor(bid,ask,execute,reducible,new_depth)


class _MarketDriver:
    external_fifo = True

    def __init__(self, env, product, seed, wallet, path_cap, level_cap, trace, depth_levels=5):
        self.env = env
        self.product = product
        self.trade_sign_response = env.trade_sign_response if product=="perpetual" else None
        self.last_signed_sweep = None
        self.supply_rng=None
        if product=="perpetual" and env.displayed_supply is not None:
            if env.name=="Common" or env.batch_interval:
                raise ValueError("display-sensitive supply requires a separate continuous FIFO experiment")
            self.supply_rng=np.random.default_rng(np.random.SeedSequence(seed,spawn_key=(13,)))
        if self.trade_sign_response is not None and (env.name=="Common" or env.batch_interval):
            raise ValueError("use a separate continuous FIFO scenario for trade-sign innovations")
        self.timed_flow=None
        self.exact_mark = (isinstance(self.trade_sign_response, SignSession) or
                           product=="perpetual" and isinstance(env.customer_demand, _ServiceClock))
        if product=="perpetual" and isinstance(env.customer_demand,(PairedCustomer,SweepRecoveryCustomer,ContinuingCustomer)):
            if self.trade_sign_response is not None:
                raise ValueError("scheduled sweeps require a separate market from trade-sign innovations")
            self.timed_flow=_TimedCustomerFlow(env.customer_demand)
        self.customer_window=None
        self.customer_trial=None
        self.customer_rng=None
        self.rival_law = env.customer_demand if (
            product == "perpetual" and isinstance(env.customer_demand, RenewedMidpointCustomer)
        ) else None
        self.rival_index = 0
        self.rival_rng = (np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(14,)))
                          if self.rival_law is not None else None)
        self.depth_debt=None
        self.recovery_rng=None
        if product=="spot" and env.hedge_depth_recovery is not None:
            if env.name=="Common" or env.batch_interval:
                raise ValueError("hedge recovery requires a separate continuous FIFO experiment")
            self.depth_debt={}
            self.recovery_rng=np.random.default_rng(np.random.SeedSequence(seed,spawn_key=(12,)))
        if product=="perpetual" and env.customer_demand is not None:
            if env.name=="Common" or env.batch_interval:
                raise ValueError("scheduled demand requires a separate continuous FIFO experiment")
            self.customer_rng=np.random.default_rng(np.random.SeedSequence(seed).spawn(6)[5])
        self.depth_levels = _count(depth_levels)
        if not 1<=self.depth_levels<=level_cap:
            raise ValueError("displayed depth must be positive and within level_cap")
        self.publish_enabled = True
        self.has_account = True
        self.direction = None
        self.on_spot_move = None
        self.path_cap = _count(path_cap)
        self.trace = [] if trace else None
        self.events = 0
        # Fixed independent streams keep exogenous trade times and marks the same
        # across policies. Queue-cancel allocations can depend on actual occupancy.
        streams = np.random.SeedSequence(seed).spawn(5)
        self.calendar_rng,self.mark_rng,self.price_rng,self.rank_rng,self.sign_rng = (
            np.random.default_rng(s) for s in streams)
        self.common = env.name=="Common"
        self.law = env.reference_laws(catalogue_common=self.common)
        self.sign = {k:int(self.sign_rng.choice((-1,1))) for k in
                     ("depth","dislocation","activity","volatility","basis","stress")}
        self.spot = env.capital_mark
        self.account = preset_account(env,"A",product,check_wallet=wallet)
        self.wallet = wallet
        self.deficit = 0.
        self.priority=env.passive_priority if product=="perpetual" else None
        if self.priority is not None:
            if self.common or env.batch_interval:
                raise ValueError("use a specialized continuous FIFO scenario for passive priority")
            self.account.priority_stake=PriorityStake(self.priority)
        self.initial_mark = self.mark()
        self.initial_nav = self.account.equity(self.initial_mark)
        self.initial_spot = self.spot
        base = self.project()
        self.book = _PathQueueBook(Touch(base.bid,base.ask,env.size_at_depth,env.size_at_depth),
                                   env.size_at_depth,level_cap)
        if self.priority is not None:
            self.book=_PriorityQueueBook(Touch(base.bid,base.ask,env.size_at_depth,env.size_at_depth),
                                         env.size_at_depth,level_cap,lambda:self.now,self.priority)
        self.incentives = IncentiveClock(env,self.common,self.common)
        self.window = MessageWindow(env.message_window,env.max_messages)
        self.now = 0.
        self.sequence = 0
        self.messages = {}
        self.resting = {}
        self.tape = []
        self.image = None
        self.prior_marks = ()
        self.known = {}
        self.cancel_attempts = {}
        self.confirmed_q = self.account.quantity
        self.confirmed_stop = False
        self.last_fill = None
        self.last_depletion = None
        self.channel_residuals = {}
        self.decimal_bills = isinstance(env.customer_demand, _ScheduledFIFO)
        self.flows = dict.fromkeys(("spread","fees","fair_value_basis","fill_mark","inventory_mark",
                                   "funding","rewards","messages","liquidation_penalty"),0.)
        if self.priority is not None:
            self.flows["priority_fees"]=0.
        self.counts = {}
        self.min_q=self.max_q=self.account.quantity
        self.integral_q2 = 0.
        self.inventory_basis_mark = 0.
        self.inventory_seconds = {}
        self.funding_eligibility = None
        self.maker_lots=self.taker_lots=0
        self.waiting = []
        self.tape_seq = 0
        self.pending_seq = 0
        self.expiries = []
        self.calendar = []
        self.clock_rates = {}
        self.fixed_steps = {}
        self.clock_n = {}

    def mark(self):
        if self.exact_mark:
            return _add_units(self.spot,self.basis())
        return self.spot+self.basis()

    def basis(self):
        return self.sign["basis"]*self.law["basis_amplitude"] if self.product=="perpetual" else 0.

    def project(self):
        if self.rival_law is not None:
            return self.rival_law.touch(self.env.grid, self.mark(), self.rival_index, self.env.size_at_depth)
        displacement = self.sign["dislocation"]*self.env.dislocation
        if self.timed_flow is not None:
            displacement+=self.timed_flow.local_shift
        if self.last_signed_sweep is not None:
            law = self.trade_sign_response
            displacement -= law.impact*law.persistence*self.last_signed_sweep[1]
        return self.env.outside_book(self.mark(),displacement,self.sign["depth"])

    def record(self, kind, *values):
        self.counts[kind] = self.counts.get(kind,0)+1
        if self.trace is not None:
            if len(self.trace)>=self.path_cap:
                raise RuntimeError("trace cap exceeded; increase path_cap or disable the trace")
            self.trace.append((self.now,kind,*values))

    def publish(self, value):
        if not self.publish_enabled:
            return
        self.tape_seq += 1
        timestamp = value.source
        heappush(self.tape,(_delivery_time(timestamp, self.env),
                            self.tape_seq,value))

    def notice(self, identifier, status, order, tick=None, fill=0, remaining=0, source=None, fee_cash=0.):
        self.publish(OrderNotice(self.now if source is None else source,identifier,status,
                                 order.side,tick,fill,remaining,fee_cash))
        self.record(status,identifier,tick,fill,remaining)

    def end_order(self, identifier, status, source=None):
        order = self.account.release(identifier)
        live = self.resting.pop(identifier,None)
        if live:
            if order is not None:
                self.publish(PublicBookEvent(self.now if source is None else source,"cancel",live.side,
                                             live.limit,order.remaining))
            self.book.delete(live.side,live.limit,identifier)
        if order is not None:
            self.notice(identifier,status,order.order,source=source)

    def observation(self):
        notices,trades,events,sweeps = [],[],[],[]
        while self.tape and self.tape[0][0]<=self.now:
            _,_,v = heappop(self.tape)
            if isinstance(v,MarketImage):
                # Process every delivered publication, including unchanged marks
                # between decisions. Repeating a source time adds no increment.
                old = self.image
                if old is not None:
                    step = self.fixed_steps.get("mesh") or _decimal(self.env.snapshot_interval)
                    index = _mesh_index(v.source, step)
                    previous = _mesh_index(old.source, step)
                    if (index is None or previous is None or not _band_input(old.perp_mark)
                            or not _band_input(v.perp_mark)):
                        self.prior_marks = ()
                    elif index == previous:
                        if _band_number(v.perp_mark) != _band_number(old.perp_mark):
                            self.prior_marks = ()
                    elif index == previous + 1:
                        self.prior_marks = (*self.prior_marks[-1:], old.perp_mark)
                    else:
                        self.prior_marks = ()
                self.image=v
                if v.account is not None and v.account.stopped:
                    self.confirmed_stop = True
            elif isinstance(v,PublicTrade):
                trades.append(v)
            elif isinstance(v,PublicBookEvent):
                events.append(v)
            elif isinstance(v,ScheduledSweep):
                sweeps.append(v)
            elif isinstance(v,TouchDepletion):
                self.last_depletion = v
            else:
                notices.append(v)
                # Retain the dealer's knowledge without backdating a statement.
                if v.status in ("liquidation_fill", "liquidation_cancel", "account_closed"):
                    self.confirmed_stop = True
                if v.fill_lots:
                    self.confirmed_q = _add_units(self.confirmed_q, v.side*self.env.grid.units(v.fill_lots))
                    self.last_fill = v
                if v.identifier in self.known:
                    known = self.known[v.identifier]
                    if not v.remaining:
                        self.known.pop(v.identifier)
                        self.cancel_attempts.pop(v.identifier, None)
                    elif v.status == "unfunded_message":
                        # A rejected cancel cannot undo a partial fill or a
                        # different attempt, even in the same matching batch.
                        attempts = self.cancel_attempts[v.identifier]
                        attempts.remove(self.env.effect_at(v.source))
                        self.known[v.identifier] = known._replace(cancel_due=attempts[-1] if attempts else None)
                    else:
                        self.known[v.identifier] = known._replace(remaining=v.remaining,status=v.status)
        if self.image is None:
            return
        return PathObservation(self.now,self.image,self.confirmed_q,tuple(self.known.values()),
                               tuple(notices),tuple(trades),tuple(events),tuple(sweeps),self.last_fill,
                               self.last_depletion,self.prior_marks,confirmed_stop=self.confirmed_stop)

    def deliver(self, policy, mode):
        observation = self.observation()
        if observation is None:
            return
        self.dispatch(policy(observation,self.env,mode),mode)

    def dispatch(self, intents, mode):
        if isinstance(intents,Reservations):
            intents = (QuoteIntent(1,intents.buy,intents.buy_size),QuoteIntent(-1,intents.sell,intents.sell_size))
        if intents is None:
            return
        for j,intent in enumerate(intents):
            if j>=self.path_cap:
                raise RuntimeError("policy command cap exceeded")
            self.submit(intent,mode)

    def order_fee_bound(self, intent, role):
        # An IOC can fill only at effect. A post may also fill at its
        # inclusive expiry. Neither can rely on a discount at the reset.
        fallback=self.env.trading_fee(role)
        if ((role=="taker" and not isinstance(self.incentives, TierClock)) or
                (role=="maker" and intent.good_through is None)):
            return fallback
        image=self.image.account
        if image is None or not image.tier_eligible or image.fee_until is None:
            return fallback
        if self.env.effect_at(self.now)>=image.fee_until:
            return fallback
        if role=="taker":
            return image.taker_fee
        expiry=_decimal(intent.good_through)
        if intent.expiry_clock=="height":
            expiry*=_decimal(self.env.batch_interval)
        return image.maker_fee if expiry<_decimal(image.fee_until) else fallback

    def maker_fee_bound(self,intent):
        return self.order_fee_bound(intent, "maker")

    def submit(self, intent, mode):
        if self.confirmed_stop or (self.image is not None and self.image.account is not None
                                   and self.image.account.stopped):
            return
        if isinstance(intent,CancelIntent):
            if intent.identifier not in self.known:
                return
            identifier = intent.identifier
            kind = "cancel"
            order = self.known[identifier].order
        elif isinstance(intent,QuoteIntent):
            if not isfinite(intent.reservation) or not isfinite(intent.size) or intent.size < 0:
                raise ValueError("invalid reservation or size")
            if intent.reduce_only and self.product!="perpetual":
                raise ValueError("reduce-only requires a perpetual")
            if intent.expiry_clock=="height" and not self.env.batch_interval:
                raise ValueError("height expiry requires block matching")
            maker_fee=self.maker_fee_bound(intent)
            taker_fee=self.order_fee_bound(intent, "taker")
            order = mode_order(mode,intent.side,intent.reservation,intent.size,self.image.touch,
                               self.env.grid,maker_fee,taker_fee,
                               intent.reduce_only,intent.good_through,intent.expiry_clock)
            rate=_count(intent.priority_rate)
            if rate and (self.priority is None or intent.reduce_only or mode=="taker"):
                raise ValueError("priority is available only for an eligible non-reduce-only passive order")
            if order is None:
                return
            if rate:
                order=replace(order,priority_rate=rate)
            self.sequence+=1
            identifier=self.sequence
            kind=order.kind
        else:
            raise TypeError("expected QuoteIntent or CancelIntent")
        if not self.window.admit(self.now):
            self.record("throttled",identifier)
            return
        # The sender knows what it sent. The venue's solvency and stop
        # decisions may depend on an execution that has not been reported.
        due = self.env.effect_at(self.now)
        if kind == "cancel":
            self.cancel_attempts.setdefault(identifier, []).append(due)
            self.known[identifier] = self.known[identifier]._replace(cancel_due=due)
        else:
            self.known[identifier] = KnownOrder(identifier,self.now,order,order.lots,"pending")
        if self.account.stopped:
            self.notice(identifier,"account_closed",order)
            return
        cost = self.env.message_cost("cancel" if kind=="cancel" else "new")
        funded = True
        if self.account.shared_quote is not None:
            funded = self.account.shared_quote.can_spend(cost)
        elif self.account._funded_spot() and cost:
            # A requested cancellation cannot spend the hold it hopes to release.
            funded = self.account._spot_covers(cost)
        if not funded:
            hold=self.account.holds.get(identifier)
            remaining=hold.remaining if hold is not None else 0
            self.notice(identifier,"unfunded_message",order,remaining=remaining)
            return
        self.account.add_cash(-cost)
        self.add_flow("messages", -_posted_cash(cost) if self.decimal_bills and self.account._funded_spot() else -cost)
        if kind!="cancel":
            expiry = order.good_through
            if expiry is not None and order.expiry_clock=="height":
                expiry = float(_decimal(expiry)*_decimal(self.env.batch_interval))
            if expiry is not None and expiry<self.now:
                self.notice(identifier,"expired",order)
                return
            fee=taker_fee if kind=="ioc" else maker_fee
            mark=self.mark() if self.wallet else self.env.capital_mark
            if not self.account.reserve(identifier,order,fee,mark):
                self.notice(identifier,"risk_reject",order)
                return
            if order.priority_rate and not self.account.priority_stake.reserve(identifier,order,self.env.grid):
                self.end_order(identifier,"stake_reject")
                return
            if expiry is not None:
                heappush(self.expiries,(expiry,identifier))
        self.pending_seq+=1
        self.messages.setdefault(due,[]).append((kind,self.pending_seq,identifier))
        self.record("submit",identifier,kind,due)

    def reducible(self, owner, n):
        hold=self.account.holds[owner]
        if not hold.order.reduce_only:
            return n
        eligible=min(n,self.env.grid.lot_count(max(0.,-hold.order.side*self.account.quantity)))
        if eligible<n:
            if eligible:
                if owner in self.resting:
                    self.publish(PublicBookEvent(self.now,"cancel",hold.order.side,hold.order.limit,n-eligible))
                self.account.holds[owner]=Hold(hold.order,eligible,hold.fee_bound)
                self.notice(owner,"reduce_clip",hold.order,remaining=eligible)
            else:
                if owner in self.resting:
                    self.publish(PublicBookEvent(self.now,"cancel",hold.order.side,hold.order.limit,n))
                self.account.release(owner)
                self.resting.pop(owner,None)
                self.notice(owner,"reduce_cancel",hold.order)
        return eligible

    def fill(self, owner,tick,n,midpoint):
        hold = self.account.holds[owner]
        order = hold.order
        role = "maker" if order.kind=="post_only" else "taker"
        if isinstance(self.incentives, TierClock):
            self.incentives.advance(self.now)
        pieces = self.account.fill(owner,tick,n,self.incentives.fee(role),midpoint,self.mark(),
                                   decimal_bill=self.decimal_bills)
        for k,v in pieces.items():
            self.add_flow(k, v)
        self.min_q=min(self.min_q,self.account.quantity)
        self.max_q=max(self.max_q,self.account.quantity)
        if role=="maker":
            self.maker_lots+=n
        else:
            self.taker_lots+=n
        if isinstance(self.incentives, TierClock):
            self.incentives.record_fill(role, n)
        elif role=="maker":
            credit=self.incentives.record_maker_fill(self.now,self.env.grid.units(n))
            self.add_flow("rewards", credit)
            self.account.add_cash(credit)
        remain=hold.remaining-n
        if not remain:
            self.resting.pop(owner,None)
        self.notice(owner,role+"_fill",order,tick,n,remain,fee_cash=float(-pieces["fees"]))

    def outer_execution(self, sign, mid):
        def execute(owner,tick,n):
            self.publish(PublicTrade(self.now,sign,tick,n))
            if owner:
                self.fill(owner,tick,n,mid)
        return execute

    def move_anchors(self,bid,ask):
        side=1 if bid>self.book.anchors[1] else -1
        mid=self.book.outside().midpoint(self.env.grid, exact=self.exact_mark)
        self.book.reanchor(bid,ask,self.outer_execution(side,mid),self.reducible)

    def normalize_book(self):
        if self.depth_debt is not None:
            # Removing an external ask widens that side only. The price
            # projection can still move the unaffected book at its own clock.
            return
        shift = self.book.normalization_shift()
        if shift:
            self.move_anchors(self.book.anchors[1]+shift,self.book.anchors[-1]+shift)

    def sweep_volume(self, side, lots, limit, own_aggressor, execute):
        """A real market/IOC order removes only the outside slices it reaches."""
        if self.depth_debt is None:
            return self.book.sweep(side,lots,limit,own_aggressor,execute,self.reducible)
        def remove(owner,tick,n):
            execute(owner,tick,n)
            if not owner:
                key=(-side,tick)
                self.depth_debt[key]=self.depth_debt.get(key,0)+n
                if len(self.depth_debt)>self.book.level_cap:
                    raise RuntimeError("outside recovery records exceed level_cap")
        return self.book.sweep(side,lots,limit,own_aggressor,remove,self.reducible)

    def restore_swept_depth(self):
        """Returning outside limits cross standing orders before joining behind."""
        if self.recovery_rng.random()>=self.env.hedge_depth_recovery.probability:
            return
        # Old bids enter best first, then old asks best first. A returning
        # limit does not itself originate a new recovery debt.
        keys=sorted(self.depth_debt,key=lambda k:(-k[0],-k[0]*k[1]))
        for side,tick in keys:
            lots=self.depth_debt.pop((side,tick))
            # Retired levels lose their old promise when the reference moves.
            if side*(tick-self.book.anchors[side])>0:
                continue
            mid=self.book.outside().midpoint(self.env.grid)
            remain=self.book.sweep(side,lots,tick,False,self.outer_execution(side,mid),self.reducible)
            if remain:
                self.book.join(side,tick,0,remain)
                self.publish(PublicBookEvent(self.now,"add",side,tick,remain))

    def execute(self, kind, identifier):
        if kind=="outside_aggressive":
            self.external_sweep(*identifier)
            return
        if kind=="cancel":
            self.end_order(identifier,"canceled")
            return
        hold=self.account.holds.get(identifier)
        if hold is None:
            return
        order=hold.order
        mid=self.book.outside().midpoint(self.env.grid, exact=self.exact_mark)
        first=self.book.best(-order.side)
        if kind=="post_only":
            crossed=order.side*(order.limit-first)>=0
            if crossed:
                self.end_order(identifier,"cross_reject")
            else:
                n=self.reducible(identifier,hold.remaining)
                if n:
                    self.resting[identifier]=order
                    if self.priority is None:
                        self.book.join(order.side,order.limit,identifier,n)
                    else:
                        if order.priority_rate:
                            cash=self.account.priority_stake.charge(identifier)
                            self.add_flow("priority_fees", -(cash))
                            self.record("priority_charge",identifier,cash)
                        self.book.join(order.side,order.limit,identifier,n,order.priority_rate)
                    self.publish(PublicBookEvent(self.now,"add",order.side,order.limit,n))
                    self.notice(identifier,"live",order,remaining=n)
            return
        remaining=self.reducible(identifier,hold.remaining)
        def trade(owner,tick,n):
            self.fill(identifier,tick,n,mid)
            self.publish(PublicTrade(self.now,order.side,tick,n))
        self.sweep_volume(order.side,remaining,order.limit,True,trade)
        self.end_order(identifier,"ioc_done")
        # A protected customer sees the remaining depth before the refresh.
        # CapacityRound.finish_window normalizes after matching and expiry.
        if not isinstance(self.env.customer_demand, CapacitySession):
            self.normalize_book()

    def whole_order_possible(self,side,lots,limit):
        # Test the exact current contra queue without mutating the account.
        # Earlier ordinary fills can exhaust the reducing capacity of another
        # resting reduce-only slice even when all displayed sizes look enough.
        remaining=lots
        q=self.account.quantity
        for tick,row in self.book.occupied_levels(-side):
            if side*(limit-tick)<0:
                return False
            for owner,n in row:
                if owner:
                    if self.resting[owner].reduce_only:
                        n=min(n,self.env.grid.lot_count(max(0.,side*q)))
                    n=min(n,remaining)
                    q=_add_units(q,-side*self.env.grid.units(n))
                remaining-=min(n,remaining)
                if not remaining:
                    return True
        return False

    def execute_whole_order(self, side, lots, signed_offset, *, normalize=True):
        """Apply one price-protected full-size customer instruction to the actual ladder."""
        grid = self.env.grid
        raw = _decimal(self.mark())+side*_decimal(signed_offset)
        limit = grid.price_index(raw, "floor" if side == 1 else "ceil")
        if not self.whole_order_possible(side, lots, limit):
            self.record("whole_no_match", side, lots, limit)
            return False
        mid = self.book.outside().midpoint(grid, exact=self.exact_mark)
        remaining = self.book.sweep(side, lots, limit, False,
                                    self.outer_execution(side, mid), self.reducible)
        if remaining:
            raise ArithmeticError("atomic depth check disagrees with execution")
        if normalize:
            self.normalize_book()
        self.record("whole_customer", side, lots, limit)
        return True

    def responsive_phase(self, terms, phase):
        if phase==0:
            # The same outside-option value and future innovation exist even
            # if the dealer is idle. The customer can see this source-time
            # displayed touch only at the following slot.
            sign=1 if self.customer_rng.random()<.5 else -1
            high=terms.accuracy if sign==1 else 1-terms.accuracy
            offset=terms.high_offset if self.customer_rng.random()<high else terms.low_offset
            raw=_decimal(self.mark())+terms.side*_decimal(offset)
            limit=self.env.grid.price_index(raw,"floor" if terms.side==1 else "ceil")
            self.customer_trial=(sign,limit,self.book.best(-terms.side),False)
            return
        sign,limit,source_touch,sent=self.customer_trial
        if phase==1:
            self.customer_trial=(sign,limit,source_touch,terms.side*(limit-source_touch)>=0)
        elif phase==2 and sent:
            outside_mid=self.book.outside().midpoint(self.env.grid)
            remaining=self.sweep_volume(terms.side,terms.lots,limit,False,
                                        self.outer_execution(terms.side,outside_mid))
            self.normalize_book()
            self.record("responsive_customer",terms.side,terms.lots-remaining,limit)
        elif phase==3:
            # All previous probe fills now enter the old marked holding.
            self.sweep_mark_move(self.account.quantity,sign*terms.revelation)
            self.customer_trial=None

    def customer_phase(self):
        if self.timed_flow is not None:
            self.timed_flow.step(self,self.clock_n["customer_phase"]-1)
            return
        terms=self.env.customer_demand
        if isinstance(terms,ResponsiveCustomer):
            self.responsive_phase(terms,(self.clock_n["customer_phase"]-1)%4)
            return
        phase=(self.clock_n["customer_phase"]-1)%2
        if phase==0:
            if isinstance(terms,WholeOrderCustomer):
                chance=(terms.high_probability if self.customer_rng.random()<.5 else terms.low_probability)
                due=float(_decimal(self.now)+_decimal(terms.slot))
                self.customer_window=CustomerWindow(self.now,due,chance)
            return
        if isinstance(terms,MidpointCustomer):
            # Draw the common terminal innovation even when the dealer is idle.
            # Reserve an independent fair tie coin on every arrival.
            u,tie=self.customer_rng.random(2)
            change=terms.value_increments[-1][0]
            cdf=0.
            for delta,probability in terms.value_increments:
                cdf+=probability
                if u<cdf:
                    change=delta
                    break
            side = terms.side(self.env.grid, self.book.displayed(), self.mark(), change, 1 if tie < .5 else -1)
            before=self.account.quantity
            outside_mid=self.book.outside().midpoint(self.env.grid)
            self.book.sweep(side,1,None,False,self.outer_execution(side,outside_mid),self.reducible)
            self.sweep_mark_move(before, change)
            self.normalize_book()
            self.record("midpoint_customer",side,change)
        else:
            chance=self.customer_window.arrival_probability
            self.customer_window=None
            if self.customer_rng.random()>=chance:
                return
            self.execute_whole_order(terms.side, terms.lots, terms.signed_limit_offset)

    def sweep_mark_move(self, prior_position, change):
        previous_spot=self.spot
        self.spot = (_add_units(self.spot, change) if self.rival_law is not None or self.exact_mark
                     else self.spot + change)
        actual_move = _add_units(self.spot,-previous_spot) if self.exact_mark else self.spot-previous_spot
        position = self.account.quantity
        if self.decimal_bills:
            prior_position, position, actual_move = map(_band_number, (prior_position, position, actual_move))
        self.add_flow("inventory_mark", prior_position*actual_move)
        self.add_flow("fill_mark", (position-prior_position)*actual_move)
        if self.on_spot_move is not None:
            self.on_spot_move(change)

    def report_depletion(self, side, outside):
        # Inspect a single completed instruction before normalization can
        # replenish it. Several unrelated orders can share one clearing time.
        tick = outside.ask if side == 1 else outside.bid
        if self.publish_enabled and not self.book.external(-side, tick):
            self.publish(TouchDepletion(self.now, side))

    def external_sweep(self, side, lots, informed, *, impact_multiple=1, expire_at_cutoff=False):
        outside=self.book.outside()
        mid=outside.midpoint(self.env.grid, exact=self.exact_mark)
        prev=self.account.quantity
        self.sweep_volume(side,lots,None,False,self.outer_execution(side,mid))
        self.report_depletion(side, outside)
        if self.trade_sign_response is not None:
            last_side = self.last_signed_sweep[1] if self.last_signed_sweep is not None else 0
            law = self.trade_sign_response
            move = (law.innovation(side, last_side, impact_multiple) if isinstance(law, SignSession)
                    else impact_multiple*law.impact*(side-law.persistence*last_side))
            self.sweep_mark_move(prev, move)
            self.last_signed_sweep = (self.now,side,lots)
        elif informed:
            self.sweep_mark_move(prev, side*self.env.informed_move)
        if expire_at_cutoff:
            # At an inclusive cutoff no residual should trade against the synthetic refresh.
            self.expire_to(self.now, True)
        self.normalize_book()
        self.record("sweep",side,lots,informed)

    def settle_liquidation(self):
        if not self.wallet or not self.account.breached(self.mark()):
            return
        for oid in list(self.account.holds):
            self.end_order(oid,"liquidation_cancel")
        self.messages.clear()
        q=self.account.quantity
        tick_qty=self.env.grid.lot_count(abs(q))
        if self.env.grid.units(tick_qty)!=abs(q):
            raise ValueError("liquidation requires whole lots")
        side=-1 if q>0 else 1
        mid=self.book.outside().midpoint(self.env.grid)
        fee=self.incentives.fee("taker")
        def close(owner,tick,n):
            if owner:
                raise ArithmeticError("liquidation left a resting order")
            qty=side*self.env.grid.units(n)
            px=self.env.grid.price(tick)
            f=fee.at(px)
            for k,v in fill_attribution(self.account.quantity,qty,px,mid,self.mark(),0.,f).items():
                self.add_flow(k, v)
            penalty=abs(qty)*self.env.half_spread
            self.add_flow("liquidation_penalty", -(penalty))
            self.account.add_cash(-qty*px, -abs(qty)*f, -penalty)
            self.account.quantity = _add_units(self.account.quantity, qty)
            self.publish(PublicTrade(self.now,side,tick,n))
            # Zero is reserved for venue-initiated fills. These change the
            # confirmed position through the same delayed tape as owner fills.
            self.publish(OrderNotice(self.now,0,"liquidation_fill",side,tick,n,0,
                                     abs(qty)*f,penalty))
            self.taker_lots+=n
        self.sweep_volume(side,tick_qty,None,False,close)
        self.normalize_book()
        self.account.stopped=True
        self.deficit=max(0.,-self.account.cash)
        self.record("liquidation",self.deficit)

    def add_clock(self, key, rate):
        if not isfinite(rate) or rate<0:
            raise ValueError("invalid event clock")
        if rate>0:
            self.clock_rates[key]=rate
            heappush(self.calendar,(self.now+self.calendar_rng.exponential(1/rate),key))

    def fixed_clock(self, key, step, start_n=1):
        if not isfinite(step) or step<=0:
            raise ValueError("invalid periodic clock")
        self.clock_n[key]=start_n
        self.fixed_steps[key]=_decimal(step)
        heappush(self.calendar,(float(start_n*self.fixed_steps[key]),key))

    def install(self, horizon):
        e=self.env
        if self.customer_rng is not None:
            self.fixed_clock("customer_phase",e.customer_demand.slot,0)
        if self.depth_debt is not None:
            self.fixed_clock("depth_recovery",e.hedge_depth_recovery.interval)
        self.fixed_clock("mesh",e.snapshot_interval,0)
        self.fixed_clock("decision",e.decision,0)
        if e.batch_interval:
            self.fixed_clock("block",e.batch_interval,0)
        else:
            # The exogenous price skeleton contains every possible command
            # effect, even for an idle policy. Optional expiry and delivery
            # times only change local order state, not Brownian partitions.
            self.clock_n["effect"]=0
            self.fixed_steps["effect"]=_decimal(e.decision)
            heappush(self.calendar,(e.effect_at(0.),"effect"))
        if self.product=="perpetual":
            self.fixed_clock("funding",e.funding_period)
            self.add_clock("basis",self.law["basis_flip"])
        if self.common:
            self.fixed_clock("incentive",e.reward_period)
            self.add_clock("activity",self.law["activity_flip"])
            self.add_clock("volatility",self.law["volatility_flip"])
            if self.product=="perpetual":
                self.add_clock("stress",e.stress_switch_rate)
                self.add_clock("forced",e.liquidation_rate)
        self.add_clock("dislocation",self.law["dislocation_flip"])
        self.add_clock("depth",self.law["depth_flip"])
        self.add_clock("news",e.news_rate)
        for s in ("bid","ask"):
            self.add_clock(s+"_add",self.law["add_rate"])
            self.add_clock(s+"_cancel",self.law["cancel_rate"])
            scale=self.law["activity_scales"][1] if self.common else 1.
            self.add_clock(s+"_take",self.law["remove_rate"]*scale)
        heappush(self.calendar,(horizon,"end"))

    def accrue_inventory(self, duration):
        """Record time at the position held before the next dated event."""
        if duration > 0:
            q = self.account.quantity
            self.inventory_seconds[q] = self.inventory_seconds.get(q, 0.) + duration
            self.integral_q2 += duration*q**2

    def advance_price(self, now):
        dt=now-self.now
        if dt>0:
            e=self.env
            scale=self.law["volatility_scales"][int(self.sign["volatility"]==1)] if self.common else 1.
            drift=self.sign["depth"]*e.drift_amplitude if self.common else 0.
            move=float(price_increment(self.price_rng,dt,drift,e.sigma*scale)[0])
            previous_spot=self.spot
            self.spot+=move
            actual_move=self.spot-previous_spot
            self.add_flow("inventory_mark", self.account.quantity*actual_move)
            self.accrue_inventory(dt)
        self.now=now

    def size_mark(self):
        u=self.mark_rng.random()
        mass=0.
        for lots,p in self.env.size_law:
            mass+=p
            if u<mass:
                return int(lots)
        raise ValueError("size law probabilities must sum to one")

    def stochastic(self,key):
        if key in self.sign:
            delta_before=self.basis()
            self.sign[key]*=-1
            basis_gain = self.account.quantity*(self.basis()-delta_before)
            self.inventory_basis_mark += basis_gain
            self.add_flow("inventory_mark", basis_gain)
        elif key=="news":
            move=self.env.news_move*(1 if self.mark_rng.random()<.5 else -1)
            previous_spot=self.spot
            self.spot+=move
            actual_move=self.spot-previous_spot
            self.add_flow("inventory_mark", self.account.quantity*actual_move)
            if self.on_spot_move is not None:
                self.on_spot_move(move)
        elif key=="forced":
            self.aggress(self.sign["stress"],self.law["force_lots"],False)
        else:
            side,kind=key.split("_")
            resting_side=1 if side=="bid" else -1
            n=self.size_mark()
            if kind=="take":
                # Both acceptance and informed uniforms are drawn irrespective of
                # whether this policy has a live order or whether activity admits it.
                u,mark=self.mark_rng.random(2)
                scale=self.law["activity_scales"][int(self.sign["activity"]==1)] if self.common else 1.
                upper=self.law["activity_scales"][1] if self.common else 1.
                if u*upper<scale:
                    if self.trade_sign_response is None:
                        self.aggress(-resting_side,n,mark<self.env.informed_chance(n))
                    else:
                        last_side = self.last_signed_sweep[1] if self.last_signed_sweep else 0
                        forecast = self.trade_sign_response.persistence*last_side
                        side = 1 if mark < (1+forecast)/2 else -1
                        self.external_sweep(side,n,False)
            elif kind=="add" and self.supply_rng is not None:
                # These are proposals on the ordinary external clock. The
                # current two public price levels include only effective size.
                shown=sum(lots for _,lots in self.book.displayed_levels(resting_side,2))
                if self.supply_rng.random()<self.env.displayed_supply.probability(shown):
                    self.depth_change(kind,resting_side,n)
            elif self.env.batch_interval:
                self.pending_seq+=1
                self.waiting.append((kind,self.pending_seq,(resting_side,n)))
            else:
                self.depth_change(kind,resting_side,n)

    def depth_change(self,kind,side,n):
        tick=self.book.outside_best(side)
        if kind=="add":
            if self.priority is None:
                self.book.join(side,tick,0,n)
            else:
                self.book.join(side,tick,0,n,self.priority.rival_rate)
            self.publish(PublicBookEvent(self.now,"add",side,tick,n))
        else:
            actual=min(n,self.book.external(side,tick))
            self.book.cancel_outside(side,tick,n,self.rank_rng)
            if actual:
                self.publish(PublicBookEvent(self.now,"cancel",side,tick,actual))
            self.normalize_book()

    def aggress(self,side,n,informed):
        if self.env.batch_interval:
            self.pending_seq+=1
            self.waiting.append(("outside_aggressive",self.pending_seq,(side,n,informed)))
        else:
            self.external_sweep(side,n,informed)

    def expire_to(self, t, inclusive):
        while self.expiries and (self.expiries[0][0]<t or inclusive and self.expiries[0][0]==t):
            boundary,identifier=heappop(self.expiries)
            self.end_order(identifier,"expired",source=boundary)

    def refresh_book(self):
        projection=self.project()
        self.move_anchors(projection.bid,projection.ask)
        if self.depth_debt:
            # Once an old price is retired, a later re-entry is fresh depth.
            self.depth_debt={k:n for k,n in self.depth_debt.items()
                             if k[0]*(k[1]-self.book.anchors[k[0]])<=0}

    def renew_rivals(self):
        weights = [p for _, _, p in self.rival_law.rival_quotes]
        self.rival_index = int(self.rival_rng.choice(len(weights), p=weights))
        touch = self.project()
        def execute(owner, tick, lots):
            # Only a surviving older dealer limit can cross the fresh rival pair.
            side = -self.resting[owner].side
            self.outer_execution(side, touch.midpoint(self.env.grid))(owner, tick, lots)
        self.book.renew_rival_quotes(touch.bid, touch.ask, execute, self.reducible)
        self.record("rival_renewal", touch.bid, touch.ask)

    def funding_boundary(self, basis, due):
        """Take the left-limit balance before any order or publication at this date."""
        self.funding_eligibility = (self.now, self.account.quantity, basis, self.account.stopped)
        if due and not self.account.stopped:
            cash = self.account.apply_funding(self.env, basis)
            self.add_flow("funding", cash)
            self.record("funding", self.account.quantity, basis, cash)

    def process(self, keys, mode, policy, horizon, *, publish_mesh=True):
        e=self.env
        if self.product == "perpetual" and ("mesh" in keys or "funding" in keys):
            self.funding_boundary(self.basis(), "funding" in keys)
        if "incentive" in keys and not self.account.stopped:
            credit=self.incentives.advance(self.now)
            self.account.add_cash(credit)
            self.add_flow("rewards", credit)
            self.record("incentive",credit,self.incentives.previous_volume)
        self.expire_to(self.now,False)
        for k in keys:
            if k in self.clock_rates:
                self.stochastic(k)
        block="block" in keys
        refresh=block if e.batch_interval else "mesh" in keys
        if refresh and self.rival_law is None:
            self.refresh_book()
        if "depth_recovery" in keys:
            self.restore_swept_depth()
        if block:
            incoming=self.messages.pop(self.now,[])
            # Cancels and new passive outside quantity are part of their
            # respective groups, with FIFO by the ingress sequence.
            groups={"cancel":0,"cancel_outside":0,"post_only":1,"add":1,"outside_aggressive":2,"ioc":3}
            for kind,seq,data in self.waiting:
                incoming.append(("cancel_outside" if kind=="cancel" else kind,seq,data))
            self.waiting=[]
            for kind,seq,data in sorted(incoming,key=lambda item:(groups[item[0]],item[1])):
                if kind in ("cancel_outside","add"):
                    self.depth_change("cancel" if kind=="cancel_outside" else "add",*data)
                else:
                    self.execute(kind,data)
        else:
            self.execute_due()
        if "customer_phase" in keys:
            self.customer_phase()
        self.settle_liquidation()
        self.expire_to(self.now,True)
        if self.rival_law is not None and "customer_phase" in keys and self.clock_n["customer_phase"] % 2 == 0:
            self.renew_rivals()
        if publish_mesh and "mesh" in keys:
            self.publish_image()
        if policy is not None and "decision" in keys and self.now<horizon:
            self.deliver(policy,mode)
            # With zero effect delay a newly admitted action can act after older
            # messages at this timestamp. Preserve batch ordering for those actions.
            self.immediate(block)

    def private_account_image(self):
        if not self.has_account:
            return None
        c=self.incentives
        if isinstance(c, TierClock):
            c.advance(self.now)
        current,reset=self.window.bounds(self.now)
        spent=self.window.used if self.window.window==current else 0
        fee_until=float((c.epoch+1)*_decimal(self.env.tier_period)) if c.tier_enabled else None
        # Spot equity at a latent mark would disclose that mark when q != 0.
        # Perpetual collateral uses the published legal mark and excludes
        # restricted staking tokens, if any are held in a separate account.
        collateral=(self.account.cash+self.account.quantity*self.mark()) if self.product=="perpetual" else None
        spot_cash = None
        if self.product == "spot" and self.account.shared_quote is None:
            balance = self.account.cash
            if self.account.check_wallet:
                reserved = sum(self.account._spot_commitments())
                free = self.account._spot_balance()-reserved
            else:
                reserved = sum(self.account.reserved_spot_cash())
                free = balance-reserved
            spot_cash = SpotCashImage(self.now,balance,float(reserved),max(0.,float(free)))
        return PrivateAccountImage(self.now,collateral,c.reward_enabled,c.tier_enabled,c.epoch,
                c.maker_volume if (c.tier_enabled or c.reward_enabled) else 0.,
                c.previous_volume if (c.tier_enabled or c.reward_enabled) else 0.,
                c.fee("maker"),c.fee("taker"),fee_until,self.window.allowance-spent,reset,
                self.account.stopped,spot_cash)

    def publish_image(self, removal=None):
        if not self.publish_enabled:
            return
        perpetual=self.product=="perpetual"
        own=tuple((oid,order.side,order.limit,self.account.holds[oid].remaining)
                  for oid,order in self.resting.items())
        self.publish(MarketImage(self.now,self.book.displayed(),
                                 self.direction if self.direction is not None else
                                 (self.sign["depth"] if self.common else None),
                                 self.sign["stress"] if perpetual and self.common else None,
                                 self.spot if perpetual else None,self.mark() if perpetual else None,
                                 self.book.displayed_levels(1,self.depth_levels),
                                 self.book.displayed_levels(-1,self.depth_levels),own,
                                 self.account.priority_stake.statement(self.now) if self.has_account and self.account.priority_stake else None,
                                 self.private_account_image(),self.customer_window,self.last_signed_sweep,
                                 removal, self.external_fifo and self.priority is None))

    def execute_due(self, block=False):
        """Apply due messages, leaving inclusive expiry to the last event at this time."""
        fresh=self.messages.pop(self.now,[])
        for kind,_,data in (sequential_batch(fresh) if block else fresh):
            self.execute(kind,data)

    def immediate(self, block):
        self.execute_due(block)
        self.expire_to(self.now,True)
        self.settle_liquidation()

    def paid_channels(self, channels):
        """Keep the compensated part of each bill in enumerated settlements."""
        return tuple(Fraction(self.flows[key]) + Fraction(self.channel_residuals[key])
                     if self.channel_residuals.get(key) else self.flows[key]
                     for key in channels)

    def add_flow(self, name, amount):
        if not amount:
            return
        old = self.flows[name]
        if self.decimal_bills:
            self.flows[name] = _band_number(old) + _band_number(amount)
            return
        residual = self.channel_residuals.get(name, 0.)
        value = math.fsum((old, residual, amount))
        self.channel_residuals[name] = math.fsum((old, residual, amount, -value))
        self.flows[name] = value

    def evaluator_book(self):
        marks=self.env
        def until(period):
            if not period:
                return None
            time=_decimal(self.now)
            step=_decimal(period)
            return float(step-time%step)
        clock={label:until(getattr(marks,key)) for label,key in (
            ("funding","funding_period"),("reward","reward_period"),("tier","tier_period"),("batch","batch_interval"),
            ("decision","decision"),("mesh","snapshot_interval"),("messages","message_window"))}
        if self.customer_rng is not None:
            clock["customer_phase"]=until(self.env.customer_demand.slot)
            slots=4 if isinstance(self.env.customer_demand,ResponsiveCustomer) else 2
            if self.timed_flow is not None:
                slots=self.timed_flow.slots
            clock["customer_cycle"]=until(slots*self.env.customer_demand.slot)
        if self.depth_debt is not None:
            clock["depth_recovery"]=until(marks.hedge_depth_recovery.interval)
        positions=tuple((oid,h.order,h.remaining,"live" if oid in self.resting else "pending")
                        for oid,h in self.account.holds.items())
        messages=tuple((due,kind,seq,oid) for due,group in self.messages.items() for kind,seq,oid in group)
        ranks=tuple((s,t,tuple((int(o),n) for o,n in row)) for (s,t),row in self.book.levels.items())
        priority_queue=None
        if self.priority:
            priority_queue=tuple((s,t,tuple((int(o),n,o.when,o.rate,o.protected)
                                  for o,n in self.book.row(s,t))) for (s,t) in self.book.levels)
        return MappingProxyType(dict(spot=self.spot,mark=self.mark(),equity=self.account.equity(self.mark()),
            cash=self.account.cash,q=self.account.quantity,holds=positions,pending_messages=messages,
            timed_customer=self.timed_flow.evaluator_state() if self.timed_flow is not None else None,
            priority_queue=priority_queue,
            **({"customer_trial":self.customer_trial} if isinstance(marks.customer_demand,ResponsiveCustomer)
               and self.product=="perpetual" else {}),
            **({"swept_depth":tuple(sorted(self.depth_debt.items()))} if self.depth_debt is not None else {}),
            priority_stake=self.account.priority_stake.statement(self.now) if self.account.priority_stake else None,
            sign=MappingProxyType(dict(self.sign)),clock=MappingProxyType(clock),basis=self.basis(),
            maker_volume=self.incentives.maker_volume,previous_volume=self.incentives.previous_volume,
            stopped=self.account.stopped,anchors=MappingProxyType(dict(self.book.anchors)),queue=ranks,
            customer_window=self.customer_window,last_signed_sweep=self.last_signed_sweep,
            pending_batch=tuple(self.waiting),message_used=self.window.used,information_in_flight=tuple(self.tape),
            private_known_orders=tuple(self.known.values()),delivered_image=self.image,
            confirmed_inventory=self.confirmed_q, last_fill=self.last_fill,
            last_depletion=self.last_depletion,
            integrated_q2=self.integral_q2, inventory_basis_mark=self.inventory_basis_mark,
            in_transit_to_account=self.account.incoming))

    def pop_due(self,t):
        keys=[]
        while self.calendar and self.calendar[0][0]==t:
            _,key=heappop(self.calendar)
            keys.append(key)
            if key in self.fixed_steps:
                self.clock_n[key]+=1
                occurrence=float(self.clock_n[key]*self.fixed_steps[key])
                if key=="effect":
                    occurrence=self.env.effect_at(occurrence)
                if occurrence<=t:
                    raise ValueError("periodic clock cannot advance at this precision")
                heappush(self.calendar,(occurrence,key))
            elif key in self.clock_rates:
                heappush(self.calendar,(t+self.calendar_rng.exponential(1/self.clock_rates[key]),key))
        return keys

    def simulate(self, horizon, mode, policy, tap=None):
        self.install(horizon)
        while self.calendar:
            t=self.calendar[0][0]
            keys=self.pop_due(t)
            self.events+=len(keys)
            if self.events>self.path_cap:
                raise RuntimeError("event cap exceeded; increase path_cap or shorten horizon")
            self.advance_price(t)
            self.process(keys,mode,None,horizon)
            if tap is not None and tap.due(t,horizon):
                name="P1" if self.product=="perpetual" else "A1"
                tap.capture(t,{name:self},self.initial_nav,self.flows,(),0.)
            if "decision" in keys and t<horizon:
                self.deliver(policy,mode)
                self.immediate("block" in keys)
            if "end" in keys:
                break
        nav=self.account.equity(self.mark())
        return dict(gain=nav-self.initial_nav,channels=dict(self.flows),initial_nav=self.initial_nav,
                    final_nav=nav,mark_increment=self.mark()-self.initial_mark,
                    spot_increment=self.spot-self.initial_spot,final_cash=self.account.cash,
                    priority_stake=self.account.priority_stake.statement(horizon) if self.account.priority_stake else None,
                    final_inventory=self.account.quantity,min_inventory=self.min_q,max_inventory=self.max_q,
                    integral_inventory_squared=self.integral_q2,inventory_seconds=dict(self.inventory_seconds),
                    stopped=self.account.stopped,deficit=self.deficit,
                    maker_lots=self.maker_lots,taker_lots=self.taker_lots,counts=dict(self.counts),
                    events=self.events,trace=tuple(self.trace) if self.trace is not None else None)


def common_path(env, product, mode, policy, horizon, seed, *, wallet=False, trace=False,
                path_cap=1000000, level_cap=4096, depth_levels=5, evaluator=None,
                sample_interval=None, sample_fields=None):
    """One synthetic path on the primary venue's spot A or linear perpetual on A.

    Common activates all its single-book factors and FIFO reach. Using another
    preset runs the explicitly named FIFO comparison at that preset's primitives,
    not its default reduced Poisson-hit law. The driver always uses one external
    market sweep clock per side, including when the dealer has no live orders.
    Public sweeps can walk deeper levels and draw one adverse mark per sweep.
    Forced orders do not receive a second independent informed shock.

    Sign coordinates are independent fair at inception. The initial t=0 image
    is delivered after feed latency. No order can use a book before it arrives.
    New decisions are taken on [0,horizon), while already due events settle at
    the endpoint. Policy returns Reservations, a sequence of QuoteIntent and
    CancelIntent, or None. Each new quote is GTC unless an expiry is supplied.
    Order IDs are assigned in sending order, visible through observation.orders.
    Posting a replacement does not implicitly cancel an old quote.

    Public directional/stress flags are disseminated explicitly on the snapshot
    mesh. Trade reports are ordered and delayed by the same feed latency. Only
    the perpetual exposes its published oracle and contract mark. The snapshot
    between sequential blocks is the last executable standing book. Mark changes
    continue between blocks. Own interest is included in the displayed touch.

    Without wallet checks the operating capital/position-cap convention applies.
    wallet=True tests margin on event dates, including diffusion sampled on the
    event mesh; it does not continuously monitor Brownian paths between events.
    Each venue image includes its first depth_levels occupied displayed prices per
    side plus the private, same-source-time list of confirmed standing order IDs,
    prices and remaining lots. Anonymous order-entry/cancel volume and the trade
    tape carry the matcher event time and arrive after feed delay. A reference
    projection changes the mesh image; it is not attributed to a private order.
    At t=0, each chosen sample and the terminal endpoint, evaluator(t, view)
    samples after eligible old orders, exogenous events, settlement, expiry and
    source-time images, but before the new local decision and all of its effects.
    Thus its first wealth is W0, and adjacent sampled gains sum to W_H-W0.
    Event, trace and sparse-level limits raise errors rather than dropping data.
    """
    _validate_path(env,product,mode,horizon)
    driver=_MarketDriver(env,product,seed,wallet,path_cap,level_cap,trace,depth_levels)
    tap=_EvaluationTap(env,evaluator,sample_interval,sample_fields) if evaluator is not None else None
    return driver.simulate(horizon,mode,policy,tap)

class _EvaluationTap:
    """Post-matching, pre-decision physical snapshots delivered only to the evaluator."""
    fields=frozenset(("equity","gain","channels","marks","inventory","integral_q2","inventory_seconds","funding_eligibility",
                      "books","transfers"))

    def __init__(self,env,evaluator,interval,fields):
        if not callable(evaluator):
            raise TypeError("evaluator must be callable")
        self.callback=evaluator
        self.interval=_decimal(env.decision if interval is None else interval)
        if self.interval<=0 or (self.interval!=_decimal(env.decision) and
                                    self.interval%_decimal(env.snapshot_interval)!=0):
            raise ValueError("sample interval must be the decision period or a positive multiple of the snapshot mesh")
        self.selected=self.fields if fields is None else frozenset(fields)
        if not self.selected<=self.fields | {"joint_inventory_seconds","inventory_basis_mark"}:
            raise ValueError("unknown evaluation snapshot field")
        self.next=0

    def due(self,t,horizon):
        if t==float(self.next*self.interval):
            self.next+=1
            return True
        return t==horizon

    def capture(self,t,books,initial,channels,transfers,in_transit,joint=None):
        fields={}
        if "joint_inventory_seconds" in self.selected:
            if joint is None:
                raise ValueError("joint inventory requires portfolio_path with joint_residence=True")
            fields["joint_inventory_seconds"] = MappingProxyType(dict(joint))
        if self.selected & {"equity","gain"}:
            nav=sum(d.account.equity(d.mark()) for d in books.values())+in_transit
            fields.update(equity=nav,gain=nav-initial)
        if "channels" in self.selected:
            fields["channels"]=MappingProxyType(dict(channels))
        for key,lookup in (("marks",lambda d:d.mark()),("inventory",lambda d:d.account.quantity),
                           ("integral_q2",lambda d:d.integral_q2),
                           ("inventory_basis_mark",lambda d:d.inventory_basis_mark),
                           ("inventory_seconds",lambda d:MappingProxyType(dict(d.inventory_seconds))),
                           ("funding_eligibility",lambda d:d.funding_eligibility),
                           ("books",lambda d:d.evaluator_book())):
            if key in self.selected:
                fields[key]=MappingProxyType({k:lookup(d) for k,d in books.items()})
        if "transfers" in self.selected:
            fields["transfers"]=tuple(transfers)
        self.callback(t,MappingProxyType({k:v for k,v in fields.items() if k in self.selected}))


def _validate_path(env,product,mode,horizon):
    if isinstance(env.customer_demand,MarginSession):
        raise ValueError("use MarginRound for the isolated maintenance calendar")
    if isinstance(env.customer_demand,FundingSession):
        raise ValueError("use FundingRound for the published fixing and eligible balance")
    if isinstance(env.customer_demand,TransmissionSession):
        raise ValueError("use TransmissionRound for the delayed follower move")
    if isinstance(env.customer_demand,CapacitySession):
        raise ValueError("use CapacityRound for the whole-order calendar")
    if isinstance(env.customer_demand,TurnoverSession):
        raise ValueError("use TurnoverRound for the block and release windows")
    if isinstance(env.customer_demand,RecoverySession):
        raise ValueError("use RecoveryRound for the renewed sweep market")
    if isinstance(env.customer_demand,PairedSession):
        raise ValueError("use PairedRound for the renewed paired-customer market")
    if isinstance(env.customer_demand,ContinuationSession):
        raise ValueError("use ContinuationRound for the two-window customer law")
    if env.anchor_session is not None:
        raise ValueError("use AnchorRound for the scheduled anchor market")
    if env.vacancy_session is not None:
        raise ValueError("use VacancyRound for the scheduled inside-removal market")
    if isinstance(env.trade_sign_response, SignSession):
        raise ValueError("use SignRound for the scheduled sign market, not continuous arrivals")
    if mode not in ("maker","taker","mixed") or product not in ("spot","perpetual"):
        raise ValueError("unknown execution mode or instrument")
    if not isfinite(horizon) or horizon<=0 or env.decision<.001:
        raise ValueError("positive finite horizon and legal decision interval required")
    if min(env.observation_delay,env.effect_delay)<0:
        raise ValueError("negative feed or effect latency")
    if env.matching not in ("continuous","sequential batch") or (
            (env.matching=="continuous")!= (env.batch_interval==0)):
        raise ValueError("unsupported matching clock")


# Distance-dependent flow on the other illustrative presets


class _ReducedMarketDriver(_MarketDriver):
    # Reduced reach absorbs outside depth in a random price threshold.
    external_fifo = False

    def __init__(self,env,product,seed,wallet,path_cap,level_cap,trace,depth_levels=5):
        super().__init__(env,product,seed,wallet,path_cap,level_cap,trace,depth_levels)
        if self.trade_sign_response is not None:
            raise ValueError("trade-sign innovations need executed external sweeps on a FIFO book")
        if self.customer_rng is not None or self.depth_debt is not None:
            raise ValueError("scheduled demand and hedge recovery require the explicit FIFO queue")
        if self.supply_rng is not None:
            raise ValueError("display-sensitive supply requires the explicit FIFO queue")
        if self.priority is not None:
            raise ValueError("paid priority requires the explicit FIFO queue")
        self.common=False
        self.law=env.reference_laws(catalogue_common=False)
        self.incentives=IncentiveClock(env,False,False)
        touch = self.project()
        # Market.outside_book has a fixed spread. Other projection laws may vary it.
        self.fixed_spread_ticks = (touch.ask - touch.bid
                                   if type(env) is Market and type(self) is _ReducedMarketDriver else None)
        self.book = _PathQueueBook(touch, env.size_at_depth, level_cap)
        self.opportunity_rate=env.hit_intercept*exp(env.kappa*env.half_spread)

    def add_clock(self,key,rate):
        if key.endswith("_add") or key.endswith("_cancel"):
            return
        super().add_clock(key,self.opportunity_rate if key.endswith("_take") else rate)

    def stochastic(self,key):
        if not key.endswith("_take"):
            return super().stochastic(key)
        taker_side=-1 if key=="bid_take" else 1
        n=self.size_mark()
        informed=self.mark_rng.random()<self.env.informed_chance(n)
        distance=(-self.env.half_spread+self.mark_rng.exponential(1/self.env.kappa)
                  if self.env.kappa else float("inf"))
        if self.env.batch_interval:
            self.pending_seq+=1
            self.waiting.append(("outside_aggressive",self.pending_seq,(taker_side,n,informed,distance)))
        else:
            self.external_sweep(taker_side,n,informed,distance)

    def refresh_book(self):
        projection=self.project()
        old=dict(self.book.anchors)
        side=1 if projection.bid>old[1] else -1
        mid=self.book.outside().midpoint(self.env.grid)
        def target_volume(s,tick):
            if s==1 and tick==projection.bid:
                return projection.bid_lots
            if s==-1 and tick==projection.ask:
                return projection.ask_lots
            return self.env.size_at_depth
        self.book.reanchor(projection.bid,projection.ask,self.outer_execution(side,mid),
                           self.reducible,target_volume)
        # At surviving levels the mesh redraws the external quantity. Preserve
        # surviving ranks: increases join behind, decreases remove only outside.
        # Newly incoming levels have already spent their crossing volume.
        for s,touch in ((1,projection.bid),(-1,projection.ask)):
            occupied={t for (level_side,t) in self.book.levels if level_side==s}
            for tick in occupied|{touch}:
                if s*(tick-touch)>0 or s*(tick-old[s])>0:
                    continue
                desired=target_volume(s,tick)
                outside=self.book.external(s,tick)
                if outside<desired:
                    delta=desired-outside
                    contra=self.book.best(-s)
                    if s*(tick-contra)>=0:
                        delta=self.book.sweep(s,delta,tick,False,self.outer_execution(s,mid),self.reducible)
                    if delta:
                        self.book.join(s,tick,0,delta)
                elif outside>desired:
                    self.book.cancel_outside(s,tick,outside-desired,self.rank_rng)

        self.complete_spread(projection)

    def normalize_book(self):
        super().normalize_book()
        if self.fixed_spread_ticks is not None:
            width = self.book.outside_best(-1) - self.book.outside_best(1)
            if width == self.fixed_spread_ticks:
                return
        self.complete_spread(self.project())

    def complete_spread(self,projection):
        """A depleted incoming quote translates the paired outside snapshot.

        The new far side can join at an existing dealer level, behind its rank.
        No extra incoming volume is allowed to trade on the crossing update.
        """
        outside=self.book.outside()
        width=projection.ask-projection.bid
        if outside.ask-outside.bid==width:
            return
        bids=[o.limit for o in self.resting.values() if o.side==1]
        asks=[o.limit for o in self.resting.values() if o.side==-1]
        lo=max(outside.bid,max(bids,default=outside.bid-1)+1-width)
        hi=min(outside.ask-width,min(asks,default=outside.ask+1)-1)
        if lo>hi:
            raise ArithmeticError("no uncrossed paired snapshot within the two existing outside prices")
        bid=min(hi,max(lo,projection.bid))
        ask=bid+width
        self.move_anchors(bid,ask)
        for side,tick,depth in ((1,bid,projection.bid_lots),(-1,ask,projection.ask_lots)):
            if not self.book.external(side,tick):
                self.book.join(side,tick,0,depth)

    def external_sweep(self,side,lots,informed,distance):
        outside=self.book.outside()
        mid=outside.midpoint(self.env.grid)
        before=self.account.quantity
        # A threshold represents reach through other traders' queued volume.
        # Among this participant's eligible orders keep price/time priority.
        # A second active quote cannot reuse already allocated customer volume.
        eligible=[]
        for oid,o in self.resting.items():
            if o.side==-side:
                x=o.side*(mid-self.env.grid.price(o.limit))
                if x < -self.env.half_spread-16*max(ulp(mid),ulp(self.env.half_spread)):
                    raise ValueError("live quote outside the passive reduced reach domain")
                if x<=distance:
                    eligible.append((side*o.limit,oid))
        remaining=lots
        for _,oid in sorted(eligible):
            if not remaining:
                break
            hold=self.account.holds[oid]
            o=hold.order
            available=self.reducible(oid,hold.remaining)
            take=min(remaining,available)
            row=self.book.row(o.side,o.limit)
            if take:
                self.fill(oid,o.limit,take,mid)
                self.publish(PublicTrade(self.now,side,o.limit,take))
                remaining-=take
            self.book.store(o.side,o.limit,[(owner,available-take if owner==oid else n) for owner,n in row])
        # The residual can trade with the displayed outside book when the same
        # threshold reaches it. If no dealer or outside price is reached the
        # latent opportunity produces no fabricated public print.
        if remaining:
            limit=(None if not isfinite(distance) else
                   self.env.grid.price_index(mid+side*distance,"floor" if side==1 else "ceil"))
            self.book.sweep(side,remaining,limit,False,self.outer_execution(side,mid),self.reducible)
            self.report_depletion(side, outside)
        if informed:
            self.sweep_mark_move(before,side*self.env.informed_move)
        self.normalize_book()
        self.record("opportunity",side,lots,informed,distance)


def reduced_path(env, product, mode, policy, horizon, seed, *, wallet=False,trace=False,
                 path_cap=1000000,level_cap=4096,depth_levels=5,evaluator=None,
                 sample_interval=None,sample_fields=None):
    """Reduced snapshot law with an actual delayed policy and partially executable orders.

    Each side has an exogenous opportunity clock L=A exp(kappa*w). A threshold
    X=-w+Exp(kappa) reaches a passive price at distance x from the outside
    midpoint iff X>=x. Thus the isolated quote's opportunity rate is
    L Pr(X>=x)=A exp(-kappa*x), on x>=-w. At kappa=0 the rate is A and the
    threshold unbounded. Size is shared across reached orders, price then
    FIFO, truncating to remaining size; competing orders can reduce deeper
    fills. The threshold already includes the outside queue's effect.
    Applying a second external queue-ahead test would duplicate reach.

    A single informed flag is drawn on the external opportunity. It causes one
    signed fundamental shock even when the dealer is absent. This specifies the
    otherwise undetermined off-fill price law and keeps the exogenous price tape
    common across policies. It adds 2*L*p_inf*j_inf^2 to unconditional reference
    variance per second; the markout conditional on an isolated fill remains
    p_inf*j_inf per share. A candidate below every displayed price produces no
    public print. New depth images use the preset's thick/thin touch; IOCs
    deplete actual displayed quantity. When an incoming level spends its entire
    refresh volume before clearing a displaced dealer, its paired quote follows
    the nearest noncrossing fixed-width outside band inside the resulting gap.
    Newly exposed outside depth joins behind any surviving own rank. Thus
    currently passive prices remain in the stated support x>=-w and the incoming
    volume is never reused to manufacture another dealer fill. Scheduled matching, legal limits,
    expiries, delayed observations, funding and accounting use the shared driver.

    On Common this is a reduced experiment, not the full FIFO comparison.
    Use the same pre-decision tap and evaluator keywords as common_path.
    """
    _validate_path(env,product,mode,horizon)
    driver=_ReducedMarketDriver(env,product,seed,wallet,path_cap,level_cap,trace,depth_levels)
    tap=_EvaluationTap(env,evaluator,sample_interval,sample_fields) if evaluator is not None else None
    return driver.simulate(horizon,mode,policy,tap)


def preset_engine(env, product):
    """Use the FIFO book for Common and for mechanisms that require its actual queues."""
    if env.name == "Common":
        return common_path
    if product == "perpetual" and any(law is not None for law in
            (env.passive_priority, env.customer_demand, env.trade_sign_response, env.displayed_supply)):
        return common_path
    if product == "spot" and env.hedge_depth_recovery is not None:
        return common_path
    return reduced_path


def preset_path(env,product,mode,policy,horizon,seed,**options):
    """Simulate the applicable physical one-book law with the shared account and feed."""
    return preset_engine(env, product)(env,product,mode,policy,horizon,seed,**options)


# Correlated books, hedging and transfers


# The names fix an instrument, venue and custody account. The order fixes the
# tie rule across books after each book's own class-ordered matching.
PORTFOLIO_BOOKS={"A1":("A",1,"spot"),"A2":("A",2,"spot"),
                 "B1":("B",1,"spot"),"P1":("A",1,"perpetual")}


class RoutedIntent(NamedTuple):
    book: str
    intent: object


class TransferIntent(NamedTuple):
    source: str
    destination: str
    lots: int


class TransferReport(NamedTuple):
    source_time: float
    identifier: int
    source: str
    destination: str
    units: float
    status: str


class PortfolioObservation(NamedTuple):
    time: float
    books: object
    transfers: tuple
    pending_transfers: tuple
    spot_quote: object

    def decision_book(self, name, *, exact_dates=False):
        """Use the same decision time on each leg, even when feed ages differ."""
        now = _report_date(self.time, exact_dates)
        if not isinstance(self.books, Mapping) or now is None or now < 0:
            return None
        view = self.books.get(name)
        if (not isinstance(view, PathObservation) or not isinstance(view.image, MarketImage)
                or _report_date(view.time, exact_dates) != now):
            return None
        return view


class _PortfolioDriver:
    def __init__(self,env,universe,seed,wallet,path_cap,level_cap,trace,depth_levels,lead_lag,funded_books,observed_books,book_law):
        self.env=env
        if book_law not in ("fifo","reduced","preset"):
            raise ValueError("choose FIFO, reduced or preset book_law")
        ordered=tuple(k for k in PORTFOLIO_BOOKS if k in universe)
        if not ordered or len(ordered)!=len(universe):
            raise ValueError("book universe must contain distinct names from PORTFOLIO_BOOKS")
        self.funded=frozenset(ordered if funded_books is None else funded_books)
        self.observed=frozenset(self.funded if observed_books is None else observed_books)
        if not self.funded<=self.observed<=set(ordered):
            raise ValueError("funded books must be observable; every observed book must be in the physical universe")
        self.path_cap=_count(path_cap)
        self.books={}
        self.assets={k:PORTFOLIO_BOOKS[k][0] for k in ordered}
        self.leaders={a:next(k for k in ordered if self.assets[k]==a) for a in set(self.assets.values())}
        self.primary=self.leaders.get("A",ordered[0])
        self.lead_lag=lead_lag
        if lead_lag and set(self.leaders)!={"A","B"}:
            raise ValueError("lag requires two distinct underlying assets")
        # An isolated primary book reuses precisely its single-book seed.
        streams=np.random.SeedSequence(seed).spawn(8)
        self.route_rng=np.random.default_rng(streams[4])
        self.bridge_rng=np.random.default_rng(streams[5])
        self.lag_rng=np.random.default_rng(streams[6])
        self.history=(self.lag_rng.standard_normal(),) if lead_lag else ()
        for idx,k in enumerate(ordered):
            asset,venue,product=PORTFOLIO_BOOKS[k]
            local=env if venue==1 else replace(env,effect_delay=env.second_effect_delay,
                       maker_fee=env.trading_fee("maker",2).per_share,
                       taker_fee=env.trading_fee("taker",2).per_share,
                       new_cost=env.message_cost("new",2),cancel_cost=env.message_cost("cancel",2))
            if k!="A1" and local.hedge_depth_recovery is not None:
                local=replace(local,hedge_depth_recovery=None)
            use_reduced = (book_law == "reduced" or
                           book_law == "preset" and preset_engine(local, product) is reduced_path)
            driver_type = _ReducedMarketDriver if use_reduced else _MarketDriver
            child_seed=seed if k==self.primary else int(streams[idx].generate_state(1)[0])
            d=driver_type(local,product,child_seed,wallet,path_cap,level_cap,trace,depth_levels)
            d.account.asset=asset
            d.publish_enabled=k in self.observed
            if k not in self.funded:
                d.has_account=False
                # The book, its competitors and its price shocks still exist.
                # A hypothetical dealer account there has zero assets and rights.
                d.account.lower=d.account.upper=0.
                d.account.cash=d.account.quantity=d.initial_nav=0.
                d.confirmed_q=d.min_q=d.max_q=0.
                d.account.max_orders=0
                if d.account.priority_stake:
                    d.account.priority_stake.initial=d.account.priority_stake.units=0.
            if venue==2:
                d.incentives=IncentiveClock(local,False,False)
            d.on_spot_move=lambda delta,key=k:self.shared_jump(key,delta)
            self.books[k]=d
        primary = self.books[self.primary]
        assets = tuple(a for a in ("A", "B") if a in self.leaders)
        self.asset_books = {a: tuple(d for k,d in self.books.items() if self.assets[k] == a)
                            for a in assets}
        scales = primary.law["volatility_scales"] if primary.common else (1.,)
        factors = (np.array([[1., 0.], [env.correlation, sqrt(1.-env.correlation**2)]])
                   if len(assets) == 2 else np.ones((1, 1)))
        self.price_loadings = tuple(env.sigma * scale * factors for scale in scales)
        self.price_drifts = {sign: np.array([sign*env.drift_amplitude if primary.common and a=="A" else 0.
                                             for a in assets]) for sign in (-1, 1)}
        self.spot_quote=None
        if env.shared_venue1_spot_quote and {"A1","B1"}<=self.funded:
            members={k:self.books[k].account for k in ("A1","B1")}
            self.spot_quote=SharedSpotQuote(members,env.spot_bid_escrow_fraction)
        self.wallet_images=[]
        self.confirmed_spot_quote=None
        self.transfers=TransferBook()
        self.transfer_meta={}
        self.transfer_seq=0
        self.transfer_tape=[]
        self.delivery_heap=[]
        self.receipt_seq=0
        self.known_transfers={}
        self.route_channels={"transfer_cost":0.,"transit_mark":0.}
        self.transfer_log=[] if trace else None
        self.now=0.
        self.capital_by_book={k:d.initial_nav for k,d in self.books.items() if k in self.funded}
        self.initial=sum(self.capital_by_book.values())
        self.start_marks={k:d.mark() for k,d in self.books.items()}
        self.joint_seconds=None
        self.events=0
        self._sync_public_sign()

    def _sync_public_sign(self):
        if not self.books[self.primary].common:
            return
        for k,d in self.books.items():
            d.direction=self.books[self.leaders[self.assets[k]]].sign["depth"]
            if k!=self.primary:
                d.sign["activity"]=self.books[self.primary].sign["activity"]
                d.sign["volatility"]=self.books[self.primary].sign["volatility"]

    def shared_jump(self, origin, delta):
        """A single order/news shock propagates to every claim on its asset."""
        for k,d in self.books.items():
            if k!=origin and self.assets[k]==self.assets[origin]:
                previous_spot=d.spot
                d.spot = _add_units(d.spot, delta) if self.books[origin].rival_law is not None else d.spot + delta
                actual_move=d.spot-previous_spot
                d.add_flow("inventory_mark", d.account.quantity*actual_move)
        self.transit_move(self.assets[origin],delta)

    def transit_move(self, asset, delta):
        if self.transfers.outstanding:
            units = sum(t.units for t in self.transfers.outstanding.values() if t.source.asset == asset)
            self.route_channels["transit_mark"] += units*delta

    def move(self, asset, delta):
        for book in self.asset_books[asset]:
            previous = book.spot
            book.spot += delta
            book.add_flow("inventory_mark", book.account.quantity*(book.spot-previous))
        self.transit_move(asset, delta)

    def install(self,horizon):
        """Use one clock for each shared shock, and one per actual venue order stream."""
        for k,d in self.books.items():
            d.install(horizon)
            drop=set()
            if k!=self.primary:
                drop.update(("activity","volatility"))
            if k!=self.leaders[self.assets[k]]:
                drop.add("news")
            # Clock random draws already allocated during construction; a removed
            # clock never fires. Each remaining rate then renews on its own book.
            for key in drop:
                d.clock_rates.pop(key,None)
            d.calendar=[(t,x) for t,x in d.calendar if x not in drop]
            heapify(d.calendar)
        if self.lead_lag:
            d=self.books[self.primary]
            d.fixed_clock("lag_slot",d.law["lead_lag_slot"])

    def advance(self, t):
        dt = t-self.now
        if dt < 0:
            raise ArithmeticError("portfolio clock moved backwards")
        if dt:
            primary = self.books[self.primary]
            loading = self.price_loadings[int(primary.common and primary.sign["volatility"] == 1)]
            drift = self.price_drifts[primary.sign["depth"]]
            # Fix the shared exogenous endpoint before bridging any policy-dependent transfers.
            if self.lead_lag:
                endpoint = drift*dt
            else:
                endpoint = price_increment(primary.price_rng, dt, drift, loading)
            cursor = self.now

            def accrue(when, moves):
                duration = when-cursor
                if self.joint_seconds is not None and duration > 0:
                    positions = tuple(d.account.quantity for k,d in self.books.items() if k in self.funded)
                    self.joint_seconds[positions] = self.joint_seconds.get(positions, 0.) + duration
                for book in self.books.values():
                    book.accrue_inventory(duration)
                    book.now = when
                for asset, move in zip(self.asset_books, moves):
                    self.move(asset, float(move))

            if self.delivery_heap and self.delivery_heap[0][0] < t:
                initial = {a:self.books[self.leaders[a]].spot for a in self.asset_books}
                remaining = endpoint.copy()
                # Lead/lag arrives at its scheduled slot, including on a route with transfers.
                bridge_loading = np.zeros_like(loading) if self.lead_lag else loading
                while self.delivery_heap and self.delivery_heap[0][0] < t:
                    when = self.delivery_heap[0][0]
                    fraction = (when-cursor)/(t-cursor)
                    bridge_sd = sqrt(max(0., (when-cursor)*(1-fraction)))
                    piece = fraction*remaining + bridge_sd*bridge_loading.dot(self.bridge_rng.standard_normal(len(drift)))
                    accrue(when, piece)
                    remaining -= piece
                    cursor = when
                    self.settle_transfers(when)
                accrue(t, remaining)
                for a, increment in zip(self.asset_books, endpoint):
                    desired = initial[a]+float(increment)
                    self.move(a, desired-self.books[self.leaders[a]].spot)
            else:
                # Each book adds the unsplit increment once to its own starting level.
                # On the leader this is already precisely the required endpoint.
                accrue(t, endpoint)
        self.now = t
        for book in self.books.values():
            book.now = t

    def lag_step(self):
        d=self.books[self.primary]
        moves,self.history=lead_lag_step(self.lag_rng,self.history,d.law["lead_lag_slot"],
                          self.env.sigma,self.env.sigma,d.law["lead_lag_correlation"])
        for a,move in zip(("A","B"),moves):
            self.move(a,move)

    def transfer_report(self,source_time,ident,status):
        src,dst,units=self.transfer_meta[ident]
        report=TransferReport(source_time,ident,src,dst,units,status)
        self.receipt_seq+=1
        heappush(self.transfer_tape,(float(_decimal(source_time)+_decimal(self.env.observation_delay)),
                                    self.receipt_seq,report))
        if self.transfer_log is not None:
            if len(self.transfer_log)>=self.path_cap:
                raise RuntimeError("transfer trace cap exceeded")
            self.transfer_log.append(report)

    def send(self,intent):
        src,dst=intent.source,intent.destination
        if src not in self.funded or dst not in self.funded:
            raise ValueError("transfer requires two funded locations")
        if src not in self.books or dst not in self.books or not _count(intent.lots):
            raise ValueError("a route needs two active books and positive whole lots")
        a,b=self.books[src],self.books[dst]
        if src==dst or a.product!="spot" or b.product!="spot" or self.assets[src]!=self.assets[dst]:
            raise ValueError("only the same deliverable can transfer between distinct spot buckets")
        self.transfer_seq+=1
        ident=self.transfer_seq
        units=self.env.grid.units(intent.lots)
        cost=self.env.route_cost(units)
        self.transfer_meta[ident]=(src,dst,units)
        delay=self.route_rng.exponential(self.env.transfer_mean)
        accepted=self.transfers.send(ident,a.account,b.account,units,self.now,delay,fee_cash=cost)
        # Locally submitted intent is known immediately. Acceptance, debit and
        # destination arrival are revealed only by delayed account confirmations.
        self.known_transfers[ident]=(src,dst,units,"pending")
        if accepted:
            a.min_q=min(a.min_q,a.account.quantity)
            self.route_channels["transfer_cost"]-=cost
            heappush(self.delivery_heap,(self.transfers.outstanding[ident].arrives,ident))
        self.transfer_report(self.now,ident,"sent" if accepted else "rejected")

    def settle_transfers(self,t):
        while self.delivery_heap and self.delivery_heap[0][0]<=t:
            when,_=self.delivery_heap[0]
            for ident in self.transfers.settle(when):
                dst=self.books[self.transfer_meta[ident][1]]
                dst.max_q=max(dst.max_q,dst.account.quantity)
                self.transfer_report(when,ident,"arrived")
            while self.delivery_heap and self.delivery_heap[0][0]==when:
                heappop(self.delivery_heap)

    def transfer_observations(self):
        notices=[]
        while self.transfer_tape and self.transfer_tape[0][0]<=self.now:
            _,_,r=heappop(self.transfer_tape)
            notices.append(r)
            if r.status=="sent":
                source = self.books[r.source]
                source.confirmed_q = _add_units(source.confirmed_q, -r.units)
                self.known_transfers[r.identifier]=(r.source,r.destination,r.units,"in_transit")
            else:
                if r.status=="arrived":
                    destination = self.books[r.destination]
                    destination.confirmed_q = _add_units(destination.confirmed_q, r.units)
                del self.known_transfers[r.identifier]
                del self.transfer_meta[r.identifier]
        return tuple(notices)

    def decide(self,mode,policy,block):
        reports=self.transfer_observations()
        snapshots={k:d.observation() for k,d in self.books.items() if k in self.observed}
        if not any(v is not None for v in snapshots.values()):
            return
        while self.wallet_images and self.wallet_images[0][0]<=self.now:
            _,self.confirmed_spot_quote=heappop(self.wallet_images)
        view=PortfolioObservation(self.now,MappingProxyType(snapshots),reports,
                                  tuple((i,*v) for i,v in self.known_transfers.items()),
                                  self.confirmed_spot_quote)
        actions=policy(view,self.env,mode)
        if actions is None:
            return
        for n,action in enumerate(actions):
            if n>=self.path_cap:
                raise RuntimeError("portfolio policy command cap exceeded")
            if isinstance(action,TransferIntent):
                self.send(action)
            elif isinstance(action,RoutedIntent):
                if action.book not in self.funded:
                    raise ValueError("order targets an unfunded book")
                if snapshots[action.book] is None:
                    continue
                d=self.books[action.book]
                if isinstance(action.intent,Reservations):
                    d.dispatch(action.intent,mode)
                else:
                    d.submit(action.intent,mode)
            else:
                raise TypeError("expected RoutedIntent or TransferIntent")
        for k,d in self.books.items():
            d.immediate(block[k])

    def channels(self):
        totals=dict(self.route_channels)
        for d in self.books.values():
            for k,v in d.flows.items():
                totals[k]=totals.get(k,0.)+v
        return totals

    def transit_value(self):
        return self.transfers.value({a:self.books[k].spot for a,k in self.leaders.items()})

    def true_transfers(self):
        return tuple((i,*self.transfer_meta[i],v.arrives) for i,v in self.transfers.outstanding.items())

    def simulate(self,horizon,mode,policy,tap,*,joint_residence=False):
        if joint_residence:
            self.joint_seconds={}
        self.install(horizon)
        while True:
            t=min(d.calendar[0][0] for d in self.books.values())
            keys={}
            for k,d in self.books.items():
                due=d.pop_due(t)
                keys[k]=due
                self.events+=len(due)
            if self.events>self.path_cap:
                raise RuntimeError("portfolio event cap exceeded")
            self.advance(t)
            self.settle_transfers(t)
            if "lag_slot" in keys[self.primary]:
                self.lag_step()
            for k,d in self.books.items():
                if keys[k]:
                    d.process(keys[k],mode,None,horizon,publish_mesh=False)
                else:
                    d.expire_to(t,True)
                if k==self.primary:
                    self._sync_public_sign()
            # Same-time funding on each left-limit holdings precedes decisions.
            # A shared mark jump can also trigger another bucket's margin stop.
            for k,d in self.books.items():
                d.settle_liquidation()
                if "mesh" in keys[k]:
                    d.publish_image()
            if self.spot_quote is not None and "mesh" in keys["A1"]:
                arrival=float(_decimal(t)+_decimal(self.env.observation_delay))
                heappush(self.wallet_images,(arrival,self.spot_quote.statement(t)))
            block={k:"block" in due for k,due in keys.items()}
            if tap is not None and tap.due(t,horizon):
                tap.capture(t,self.books,self.initial,self.channels(),self.true_transfers(),
                            self.transit_value(),self.joint_seconds)
            if any("decision" in due for due in keys.values()) and t<horizon:
                self.decide(mode,policy,block)
            if t==horizon:
                break
        nav=sum(d.account.equity(d.mark()) for d in self.books.values())+self.transit_value()
        # Historical deposits per book explain the initial contributions. A
        # shared cash wallet is counted exactly once in the custody breakdown.
        capital_buckets=dict(self.capital_by_book)
        if self.spot_quote is not None:
            for k,deposit in self.spot_quote.opening_by_book.items():
                capital_buckets[k]=self.capital_by_book[k]-deposit
            capital_buckets["venue1_spot_quote"]=self.spot_quote.opening
        if "P1" in self.funded:
            stake=self.books["P1"].account.priority_stake
            if stake is not None:
                pledged=stake.initial*stake.terms.token_mark
                capital_buckets["P1"]-=pledged
                capital_buckets["P1_priority_stake"]=pledged
        return dict(gain=nav-self.initial,channels=self.channels(),initial_nav=self.initial,
            joint_inventory_seconds=self.joint_seconds,
            capital_by_bucket=capital_buckets,spot_quote=self.spot_quote.statement(horizon) if self.spot_quote else None,
            capital=self.initial,capital_by_book=dict(self.capital_by_book),
            funded_inventory={k:d.account.quantity for k,d in self.books.items() if k in self.funded},
            exposure_by_asset={a:sum(d.account.quantity for k,d in self.books.items() if self.assets[k]==a)
                               +sum(v.units for v in self.transfers.outstanding.values() if v.source.asset==a)
                               for a in self.leaders},
            final_nav=nav,in_transit=self.true_transfers(),in_transit_value=self.transit_value(),
            transfers=tuple(self.transfer_log) if self.transfer_log is not None else None,events=self.events,
            books={k:dict(final_cash=d.account.cash,
                    priority_stake=d.account.priority_stake.statement(horizon) if d.account.priority_stake else None,
                    initial_nav=d.initial_nav,final_nav=d.account.equity(d.mark()),
                    final_inventory=d.account.quantity,mark_increment=d.mark()-self.start_marks[k],
                    spot_increment=d.spot-d.initial_spot,min_inventory=d.min_q,max_inventory=d.max_q,
                    integral_inventory_squared=d.integral_q2,inventory_seconds=dict(d.inventory_seconds),
                    maker_lots=d.maker_lots,taker_lots=d.taker_lots,
                    counts=dict(d.counts),trace=tuple(d.trace) if d.trace is not None else None,
                    stopped=d.account.stopped,deficit=d.deficit) for k,d in self.books.items()})


def portfolio_path(env, mode, policy, horizon, seed, *, books=("A1","A2","B1","P1"), funded_books=None, observed_books=None, lead_lag=False, book_law="fifo",
                   wallet=False, trace=False, path_cap=1000000, level_cap=4096, depth_levels=5,
                   evaluator=None, sample_interval=None, sample_fields=None, joint_residence=False):
    """Joint FIFO comparison across named primary, secondary and derivative books.

    'A1' and 'A2' share the same deliverable. 'B1' is asset B; 'P1' is a
    linear perpetual on A. The physical book universe must be held fixed
    across policies. funded_books defaults to the full physical universe. An
    unfunded location contributes zero capital, stock and trading rights.
    observed_books defaults to the funded subset; add a view-only location to
    publish its delayed images without opening an account there. The universe
    determines which exogenous incoming trades can cause
    a common price shock. B has its own independent news and informed jumps.
    Common's activity and volatility signs are shared across books. The public
    drift of A uses its leader's published sign; B has zero directional drift.
    All venues have their own books, local flow clocks, dislocation, balance
    base inventory and tier/reward account. If both spot A1 and B1 are funded
    with shared_venue1_spot_quote, their existing quote cash is one physical
    wallet, subject to spot_bid_escrow_fraction of its opening balance for
    pending and resting bid commitments. Their individual cash coordinates
    are attribution entries. This grants no perpetual margin netting.
    Only venue 1 books earn the enabled rewards/tier credit.

    With joint_residence, joint_inventory_seconds records seconds at each
    tuple of settled holdings on funded books in PORTFOLIO_BOOKS order.
    An in-transit balance is separate from this custody statistic.

    By default the instantaneous Brownian correlation between A and B is the
    preset value. lead_lag=True replaces this Brownian column with equal-slot
    finite increments, a one-slot lag, stationary independent prehistory and
    the preset reference volatilities (no intra-slot diffusive interpolation).
    Scheduled funding remains a cash settlement using the left-limit position.
    book_law="fifo" uses FIFO queues on all books. book_law="preset" applies
    the single-book preset law to each local product, using FIFO on Common
    and for mechanisms requiring queue execution. book_law="reduced" requests
    the reduced model on every book and requires compatible mechanisms.

    The policy receives PortfolioObservation. Each book maps to its own
    delayed PathObservation or None when there is no accessible image.
    Use decision_book(name) for a leg at this timer. The common clock is
    the decision time. Each delivered image retains its own source time.
    spot_quote is its latest delivered private common-wallet statement with a
    source timestamp, opening bid cap, all committed cash and remaining bid
    authority. A new statement is issued on the snapshot mesh. Current
    unconfirmed order effects are never supplied to the policy.
    A funded unpooled spot account reports image.account.spot_cash on the same
    mesh. With wallet=True, existing holds and the new message charge must fit
    settled cash before the venue can debit it, including for a cancel.
    Actions are RoutedIntent(book, QuoteIntent/CancelIntent/Reservations) or
    TransferIntent(from_book,to_book,whole_lots). A transfer cannot deliver
    a different asset, use reserved base or exceed the receiver's physical
    cap. Sending and arrival each emit a delayed private confirmation. The
    evaluator arguments and pre-decision observation boundary match common_path.
    New instructions, transfers and all immediate effects belong to the following
    sample interval. The evaluator is never passed to the policy.
    """
    _validate_path(env,"spot",mode,horizon)
    p=_PortfolioDriver(env,tuple(books),seed,wallet,path_cap,level_cap,trace,depth_levels,lead_lag,
                       funded_books,observed_books,book_law)
    tap=_EvaluationTap(env,evaluator,sample_interval,sample_fields) if evaluator is not None else None
    return p.simulate(horizon,mode,policy,tap,joint_residence=joint_residence)


# Fixed-clock estimation on simulated paths


@dataclass
class _SampledMark:
    count: float  # Total sample weight in this group. Unit weights count visits.
    cash: np.ndarray
    price: float
    min_gain: float
    max_gain: float
    min_move: float
    max_move: float

    def add(self, cash, move, gain, weight=1.):
        combined = self.count + weight
        if not isfinite(combined):
            raise ValueError("total weight in a sampled mark group exceeds floating-point range")
        self.count = combined
        if weight == 1.:
            self.cash += (cash - self.cash) / self.count
            self.price += (move - self.price) / self.count
        else:
            fraction = weight / self.count
            self.cash += fraction * (cash - self.cash)
            self.price += fraction * (move - self.price)
        self.min_gain = min(self.min_gain, gain)
        self.max_gain = max(self.max_gain, gain)
        self.min_move = min(self.min_move, move)
        self.max_move = max(self.max_move, move)


def _edge_clock_lcm(left,right):
    return Fraction(math.lcm(left.numerator,right.numerator),
                    math.gcd(left.denominator,right.denominator))


def _edge_clock_gcd(left,right):
    return Fraction(math.gcd(left.numerator,right.numerator),
                    math.lcm(left.denominator,right.denominator))


def _perpetual_edge_schedule(env,minwindow):
    from functools import reduce
    # A matched long-run period in deterministic market and strategy clocks.
    clocks=[env.decision,env.snapshot_interval,env.message_window]
    if env.batch_interval:clocks.append(env.batch_interval)
    if env.name=="Common":clocks.extend((env.reward_period,env.tier_period))
    period=reduce(_edge_clock_lcm,map(lambda x:Fraction(str(x)),clocks))
    H=Fraction(str(env.funding_period))
    # Long-run average settlement-date reward = mean over the orbit k*H mod P.
    # gcd(H,P) visits exactly the same residues once in a different order.
    alias=_edge_clock_gcd(H,period)
    if alias%Fraction(str(env.snapshot_interval)):
        raise ValueError("funding-date representatives must be real pre-action physical snapshots")
    window=math.ceil(Fraction(str(minwindow))/period)*period
    return float(period),float(alias),float(window)


def perturb_perpetual_market(base, axis, scale):
    """Change one physical input at fixed market clocks; fee shifts are in price units."""
    if axis=="base":
        return base
    if axis=="volatility":
        return replace(base, sigma=base.sigma*scale)
    if axis=="toxicity":
        return replace(base, informed_move=base.informed_move*scale)
    if axis=="flow":
        return replace(base, hit_intercept=base.hit_intercept*scale)
    if axis=="fee":
        # f_T(s)=s f_T(1); shift both signed fees by the same cash/share.
        shift=(scale-1)*base.taker_fee
        return replace(base, maker_fee=base.maker_fee+shift, taker_fee=base.taker_fee*scale)
    if axis=="interval":
        return replace(base, decision=base.decision*scale)
    raise ValueError(axis)


def paired_edge_ratio(a,b):
    """Mean ratio and approximate three-standard-error Fieller limits on paired paths."""
    # Fieller interval from |mean(a)-r*mean(b)| <= 3 SE[a-r*b].
    a=np.asarray(a,dtype=float)
    b=np.asarray(b,dtype=float)
    if a.shape!=b.shape or a.ndim!=1 or len(a)<2 or not np.isfinite([a,b]).all():
        raise ValueError("pair independent-seed numerators and denominators")
    bbar,bse=float(b.mean()),float(b.std(ddof=1)/sqrt(len(b)))
    A=bbar*bbar-9*bse*bse
    if A<=0:
        return None
    r=a.mean()/bbar
    residual=a-r*b
    cov=np.cov(residual,b,ddof=1)[0,1]/len(b)
    d=-9*cov/A
    rad=sqrt(d*d+9*residual.var(ddof=1)/len(b)/A)
    return (float(r),float(r+d-rad),float(r+d+rad))


def perpetual_edge_windows(env,mode,policy,seed,minwindow,options,*,subtract_spot_noise=False):
    """Estimate physical gain per second in three complete market-clock windows.

    The alias average is for expected funding of one additive perpetual account
    with cash-independent instructions, optionally paired with endowed B spot. It is ineligible for wealth-responsive decisions or any
    statistic other than the mean. The caller must establish this invariance.
    Paths use genuine pre-settlement exposure at each observed alias date.
    For a full terminal distribution run the original payments on their dates.
    On an isolated continuous reduced book, subtract_spot_noise removes the
    zero-mean spot revaluation of predictable holdings from the mean estimator.
    Basis changes and the simultaneous mark on newly filled shares remain paid.
    """
    funded = tuple(options.get("funded_books", ()))
    joint = funded == ("B1","P1")
    if (options.get("wallet",True) or (not joint and funded != ("P1",))
            or tuple(options.get("observed_books",())) != funded
            or options.get("lead_lag") or env.customer_demand is not None
            or env.trade_sign_response is not None or env.passive_priority is not None):
        raise ValueError("requires operating credit and one perpetual with optional B spot")
    if joint and options != factor_path_options(env):
        raise ValueError("the factor estimate requires the complete preset book universe")
    if minwindow<=0 or not math.isfinite(minwindow):
        raise ValueError("edge window must be positive and finite")
    sample_fields=("gain","channels","funding_eligibility")
    if joint:
        sample_fields+=("marks",)
    if subtract_spot_noise:
        if options.get("book_law") != "preset" or tuple(options.get("books",())) != ("P1",):
            raise ValueError("spot adjustment requires the isolated preset P1 book")
        isolated_spot_moments(env)
        sample_fields+=("books",)
    period,alias,T=_perpetual_edge_schedule(env,minwindow)
    starts=[0.,0.,0.,0.]
    synthetic=[0.,0.,0.]
    dates=[0,0,0]
    last=0.
    def capture(t,view):
        nonlocal last
        if t==0.:return
        i=min(2,math.ceil(t/T)-1)
        when,q,basis,stopped=view["funding_eligibility"]["P1"]
        if when!=t:
            raise ArithmeticError("funding alias observed after its physical eligibility instant")
        synthetic[i]+=0. if stopped else env.funding_cash(q,basis)
        dates[i]+=1
        if t in (T,2*T,3*T):
            starts[int(t/T)]=view["gain"]-view["channels"]["funding"]
            if joint:
                # B has zero drift including on Common. Remove only the static
                # endowment for this expectation, never in a risk estimate.
                starts[int(t/T)] -= env.size_benchmark*(view["marks"]["B1"]-env.capital_mark)
            if subtract_spot_noise:
                basis_gain=view["books"]["P1"]["inventory_basis_mark"]
                starts[int(t/T)]-=view["channels"]["inventory_mark"]-basis_gain
        last=t
    out=portfolio_path(env,mode,policy,3*T,seed,**options,
                          evaluator=capture,sample_interval=alias,
                          sample_fields=sample_fields)
    if last!=3*T or any(n!=round(T/alias) for n in dates):
        raise ArithmeticError("partial settlement orbit")
    # Replacing actual payments by an average per settlement changes only this
    # expectation estimator. It must never be used in the ROI or exponent engine.
    rate=np.diff(starts)/T+np.array(synthetic)/np.array(dates)/env.funding_period
    p1=out["books"]["P1"]
    if p1["stopped"] or max(abs(p1["min_inventory"]),abs(p1["max_inventory"]))>env.size_benchmark:
        raise ArithmeticError("edge trial escaped the declared physical position limits")
    if abs(out["gain"]-math.fsum(out["channels"].values()))>5.e-12*max(1.,out["capital"],abs(out["gain"])):
        raise ArithmeticError("cash ledger mismatch")
    return rate.tolist()


_PERPETUAL_SENSITIVITIES = {
    "volatility": "Volatility sensitivity", "toxicity": "Toxicity sensitivity",
    "flow": "Flow sensitivity", "fee": "Fee sensitivity", "interval": "Interval sensitivity",
}
_PERPETUAL_SCALES = (.75, .875, 1.125, 1.25)
_PERPETUAL_BASE = ("base", 1.)


def taker_fee_ceiling(env, band_ratio, *, basis_allowance=0.):
    """Scale strictly above which a fixed-band taker stays flat on a refreshed isolated P1.

    The caller supplies the largest gap between the delivered valuation and
    the contract mark, in price units. See environment.md, fee activation.
    """
    if env.name == "Common" or env.batch_interval or env.taker_fee <= 0:
        return None
    width = (1 + band_ratio) * env.half_spread
    return (abs(env.dislocation) + basis_allowance + env.grid.tick / 2 - width) / env.taker_fee


def _late_rates(rows):
    windows = np.asarray(rows, dtype=float)
    if windows.ndim != 2 or len(windows) < 2 or windows.shape[1] != 3 or not np.isfinite(windows).all():
        raise ValueError("expected three finite market-clock rates per independent path")
    return windows[:, 1:].mean(axis=1)


def _edge_interval(values):
    values = np.asarray(values, dtype=float)
    return values.mean(), 3. * values.std(ddof=1) / math.sqrt(len(values))


def _interval_sign(values):
    value, radius = _edge_interval(values)
    return int(value > radius) - int(value < -radius)


def _time_consistent_sign(windows):
    rows = np.asarray(windows)
    if _interval_sign(rows[:, 2] - rows[:, 1]):
        return 0
    return _interval_sign(_late_rates(rows))


def _edge_estimate(values):
    m, r = _edge_interval(values)
    return f"{m:.3g}±{r:.2g}"


def _elasticity_text(numerator, base):
    ratio = paired_edge_ratio(numerator, base)
    if ratio is None:
        return "unresolved (base includes zero)"
    point, lo, hi = ratio
    return f"{point:.3g} [{lo:.3g},{hi:.3g}]"


@dataclass(frozen=True)
class PerpetualInterventions:
    """Paired sensitivities for a cash-blind P1 policy under operating credit.

    All axes share the same independent seeds within a cohort. Only the size
    experiment substitutes the supplied policy at another integer base clip.
    The caller establishes that orders are identical from ceiling lots onward
    and specifies whether this plateau is inactivity from flat.
    """
    env: Market
    mode: str
    policy: object
    sized_policy: object
    base_lots: int
    ceiling: int
    seed: int
    fee_cutoff: Optional[float]
    inactive_at_ceiling: bool = False

    def __post_init__(self):
        if not 1 <= _count(self.base_lots) <= _count(self.ceiling):
            raise ValueError("base clip outside the measured range")
        if self.mode not in MODE_NAMES:
            raise ValueError("unknown mode")

    def initial(self):
        env = self.env
        points = [_PERPETUAL_BASE]
        for axis in _PERPETUAL_SENSITIVITIES:
            grid = {0., .5, *_PERPETUAL_SCALES, 2., 4.}
            if axis == "interval":
                grid.discard(0.)
                grid.add(16. / env.decision)
            if axis == "fee":
                grid.add(8.)
                ceiling = self.fee_cutoff
                if ceiling is not None:
                    grid.add(max(0., math.floor(ceiling) + 1.))
            points.extend((axis, scale) for scale in sorted(grid) if scale != 1.)
        points.extend(("size", n) for n in range(1, self.ceiling + 1)
                      if n != self.base_lots)
        return points

    def windows(self, point, refined):
        env, mode, algorithm = self.env, self.mode, self.policy
        axis, scale = point
        if axis == "size":
            physical = env
            # Capacity changes the policy parameter. Other axes retain the supplied policy.
            algorithm = self.sized_policy(_count(scale))
        else:
            physical = perturb_perpetual_market(env, axis, scale)
        seed = self.seed + 10000 * tuple(PRESET_ROWS).index(env.name)
        paths, decisions = (24, 96) if refined else (8, 48)
        # On a continuous isolated book this inequality rules out the first IOC on
        # every published image. From flat, every later cash window is identically zero.
        ceiling = self.fee_cutoff
        fee_scale = scale if axis == "fee" else 1.
        if mode == "taker" and ceiling is not None and fee_scale > ceiling:
            return np.zeros((paths, 3))
        if refined:
            seed += 1000
        duration = decisions * max(env.decision, physical.decision)
        options = dict(books=tuple(PORTFOLIO_BOOKS) if env.name == "Common" else ("P1",),
                       funded_books=("P1",), observed_books=("P1",), wallet=False,
                       depth_levels=2, book_law="preset", path_cap=100000000)
        center = refined and env.name != "Common" and not env.batch_interval
        return np.array([perpetual_edge_windows(physical, mode, algorithm, seed + i, duration,
                            options, subtract_spot_noise=center) for i in range(paths)])

    @staticmethod
    def refine(short):
        # Both slope widths, every clip, and the endpoints of the physical search.
        selected = {point for point in short if point[0] == "size" or point[1] in _PERPETUAL_SCALES}
        selected.add(_PERPETUAL_BASE)
        for axis in _PERPETUAL_SENSITIVITIES:
            grid = sorted((s, _time_consistent_sign(x)) for (a, s), x in short.items()
                          if a in (axis, "base"))
            firm = [(s, sign) for s, sign in grid if sign]
            for (left, before), (right, after) in zip(firm, firm[1:]):
                if before != after:
                    selected.update((axis, s) for s, _ in grid if left <= s <= right)
                    if axis != "interval":
                        selected.add((axis, (left + right) / 2.))
            selected.update(((axis, grid[0][0]), (axis, grid[-1][0])))
            if axis == "interval":
                positive = [s for s, sign in grid if sign > 0]
                if positive:
                    selected.add((axis, max(positive)))
        return sorted({_PERPETUAL_BASE if a != "size" and s == 1. else (a, s) for a, s in selected})

    def _capacity_cell(self, refined, stable):
        env = self.env
        b = self.base_lots
        baseline = _late_rates(refined[_PERPETUAL_BASE])
        ceiling = self.ceiling
        trials = [np.zeros_like(baseline)]
        for n in range(1, ceiling + 1):
            trials.append(baseline if n == b else _late_rates(refined["size", n]))
        limit = ceiling - int(self.inactive_at_ceiling)
        curves = lot_capacity(lambda n: np.mean(trials[n]), range(limit + 1), env.grid.lot)
        g = env.grid.lot * env.half_spread / env.decision
        changes = [hi - lo for lo, hi in zip(trials, trials[1:])]
        secants = ", ".join(_edge_estimate(x / g) for x in changes)
        # A larger base than the saturation point sends exactly the same orders.
        change_at = lambda n: changes[n-1] if 1 <= n <= ceiling else np.zeros_like(baseline)
        left = _elasticity_text(b * change_at(b), baseline)
        right = _elasticity_text(b * change_at(b + 1), baseline)
        def consistent(n):
            return n < 1 or stable(_PERPETUAL_BASE if min(ceiling, n) == b else ("size", min(ceiling, n)))
        if not all(consistent(n) for n in (b - 1, b)):
            left += " · long-run value unresolved across windows"
        if not all(consistent(n) for n in (b, b + 1)):
            right += " · long-run value unresolved across windows"
        maximizers = ",".join(str(x) for x in curves["maximizers"])
        plateau = f"exact zero marginal above {ceiling} lots"
        if self.inactive_at_ceiling:
            plateau = f"no opening from {ceiling} lots · " + plateau
        return (f"Base-clip L/R elasticity {left} / {right} · increments per g₀ from 0 to "
                f"{ceiling} lots {secants} · maximizing measured base {maximizers} lots · {plateau}")

    def cells(self, short, longer):
        env, mode = self.env, self.mode
        if set(short) != set(self.initial()) or set(longer) != set(self.refine(short)):
            raise ValueError("incomplete physical intervention panel")
        if self.inactive_at_ceiling:
            inactive = ("size", self.ceiling)
            if any(np.any(cohort[inactive]) for cohort in (short, longer)):
                raise ArithmeticError("nonzero gain for an infeasible opening clip")
        baseline = _late_rates(longer[_PERPETUAL_BASE])
        g = env.grid.lot * env.half_spread / env.decision
        merged = {**short, **longer}
        def stable(point):
            rows = np.asarray(merged[point])
            if _interval_sign(rows[:, 2] - rows[:, 1]):
                return False
            if point in short and point in longer:
                m1, r1 = _edge_interval(_late_rates(short[point]))
                m2, r2 = _edge_interval(_late_rates(longer[point]))
                if abs(m1 - m2) > math.hypot(r1, r2):
                    return False
            return True

        def firm_sign(point):
            return _interval_sign(_late_rates(merged[point])) if stable(point) else 0

        result = {"Capacity": self._capacity_cell(longer, stable)}
        for axis, label in _PERPETUAL_SENSITIVITIES.items():
            narrow_lo, narrow_hi = (_late_rates(longer[axis, s]) for s in (.875, 1.125))
            wide_lo, wide_hi = (_late_rates(longer[axis, s]) for s in (.75, 1.25))
            narrow = (narrow_hi - narrow_lo) / .25
            wide = (wide_hi - wide_lo) / .5
            value = (f"E {_elasticity_text(narrow, baseline)} · narrow/wide slopes per g₀ "
                     f"{_edge_estimate(narrow/g)} / {_edge_estimate(wide/g)}")
            left, right = (baseline - narrow_lo) / .125, (narrow_hi - baseline) / .125
            if _interval_sign(left - right) or _interval_sign(wide - narrow):
                value += f" · L/R {_edge_estimate(left/g)} / {_edge_estimate(right/g)}"
            if not all(stable(point) for point in (_PERPETUAL_BASE, *((axis, s) for s in _PERPETUAL_SCALES))):
                value += " · long-run slopes and elasticity unresolved across windows/cohorts"
            grid = sorted((s, firm_sign((a, s))) for a, s in merged if a in ("base", axis))
            reliable = [(s, sign) for s, sign in grid if sign]
            factor = env.decision if axis == "interval" else 1.
            units = " s" if axis == "interval" else " × base"
            def bracket(lo, hi):
                return f"[{lo*factor:g},{hi*factor:g}]"
            def marked_bracket(lo, hi):
                endpoints = [_PERPETUAL_BASE if s == 1. else (axis, s) for s in (lo, hi)]
                flag = "" if all(key in longer for key in endpoints) else " (short-window endpoint)"
                return bracket(lo, hi) + flag
            changes = [marked_bracket(lo, hi) for (lo, a), (hi, b) in zip(reliable, reliable[1:]) if a != b]
            value += (" · opposite edge signs " + ", ".join(changes) if changes else
                      " · crossing unresolved over " + bracket(grid[0][0], grid[-1][0])) + units
            if axis == "interval":
                positives = [scale * env.decision for scale, sign in reliable
                             if sign > 0 and (_PERPETUAL_BASE if scale == 1. else (axis, scale)) in longer]
                if positives:
                    last = max(positives)
                    group = "ms" if last < .1 else "s" if last <= 10 else "min"
                    result["Latency class"] = f"at least {last:g} s ({group}) · upper bound unresolved"
                else:
                    result["Latency class"] = "positive edge unresolved on " + bracket(grid[0][0], grid[-1][0]) + units
            if axis == "fee" and mode == "taker":
                ceiling = self.fee_cutoff
                if ceiling is not None:
                    for (a, s), windows in merged.items():
                        if a in ("fee", "base") and s > ceiling and np.any(np.asarray(windows) != 0.):
                            raise ArithmeticError("eligible taker on a structurally inactive book")
                    value += f" · zero edge for scale above sᵢ, sᵢ≈{ceiling:.8g} (§8)"
            result[label] = value
        if mode == "taker" and self.fee_cutoff is not None and self.fee_cutoff < 1.:
            result["Latency class"] = "none · baseline fees preclude a first IOC at every interval"
            result["Capacity"] = (f"zero marginal on every base size, including the first {self.ceiling} "
                                  "positive integer clips · elasticity undefined at zero edge")
            for axis in ("volatility", "toxicity", "flow", "interval"):
                result[_PERPETUAL_SENSITIVITIES[axis]] = "zero edge throughout this intervention · slope 0, elasticity undefined"
            _, _, tested = result["Fee sensitivity"].partition(" · ")
            result["Fee sensitivity"] = "local slope 0, elasticity undefined at zero edge · " + tested
        return result

    def run(self):
        short = {point: self.windows(point, False) for point in self.initial()}
        longer = {point: self.windows(point, True) for point in self.refine(short)}
        return self.cells(short, longer)


def isolated_spot_moments(env, price_tilts=0.):
    """Variance and log MGF per second for spot in one continuous reduced book.

    Use the driftless single-book law with symmetric news and informed
    opportunities. A cash tilt theta on a fixed holding q uses price tilt
    theta*q. Basis revaluations and the new shares' fill mark are separate.
    """
    if (env.name == "Common" or env.batch_interval or
            any((env.customer_demand, env.trade_sign_response,
                 env.hedge_depth_recovery, env.displayed_supply))):
        raise ValueError("requires the isolated continuous reduced book with symmetric spot shocks")
    if np.iscomplexobj(price_tilts):
        raise ValueError("spot exposure moments require real price tilts")
    u = np.asarray(price_tilts, dtype=float)
    if not np.isfinite(u).all():
        raise ValueError("spot exposure moments require finite price tilts")
    informed = sum(p * env.informed_chance(size) for size, p in env.size_law)
    informed_rate = 2 * env.hit_intercept * exp(env.kappa * env.half_spread) * informed
    variance = env.sigma ** 2
    with np.errstate(over="raise", invalid="raise"):
        exponent = .5 * (env.sigma * u) ** 2
        for rate, move in ((env.news_rate, env.news_move), (informed_rate, env.informed_move)):
            if rate and move:
                variance += rate * move ** 2
                # cosh(x)-1 cancels near zero.
                exponent = exponent + 2 * rate * np.sinh(.5 * move * u) ** 2
    return variance, exponent


def isolated_index_margin(env):
    """One-lot conditional margin M at a half-spread reserve of 0.5 (E05 and E07).

    Require aligned signs to authorize the price at any tick phase and all
    other eligible prices to have nonnegative conditional gain. Inventory
    admission, the probability of sending and settlement are policy specific.
    """
    mesh, dt = env.snapshot_interval, env.decision
    h = env.observation_delay + env.effect_delay
    w, lot = env.half_spread, env.grid.lot
    if (env.name == "Common" or env.batch_interval or env.passive_priority
            or env.observation_delay != mesh or env.effect_delay != mesh
            or mesh <= 0 or dt < 4*mesh or Decimal(str(dt)) % Decimal(str(mesh))
            or env.message_window > dt or env.funding_slope < 0
            or min(env.max_orders, env.max_messages) < 1
            or env.grid.lot_count(env.size_benchmark) < 1
            or env.grid.minimum_notional or env.grid.minimum_size > lot
            or env.size_at_depth <= abs(env.depth_imbalance)
            or env.sigma <= 0 or env.reversion <= 0 or env.taker_fee < 0):
        raise ValueError("requires the isolated continuous taker with a refreshed one-lot touch")
    v = h*isolated_spot_moments(env)[0]/w**2
    f, u, D = env.taker_fee/w, env.grid.tick/(2*w), abs(env.dislocation)/w
    g = D-u-f
    p = ((1+math.exp(-env.reversion*h))/2)**2
    cost = env.new_cost/(lot*w) + (1-p)*(math.sqrt(.25+v)-.5)/2
    if g <= .5 or (D+u-f >= 2.5 and p*(.25-math.sqrt(v)/2) < cost):
        raise ValueError("either aligned signs do not suffice or other tickets may lose")
    margin = p*g/2-cost
    if margin <= 0:
        raise ValueError("aligned tickets have no positive lower margin")
    return margin


def balance_exposure(controls, destinations):
    """Fit positive weights to zero conditional moments, retaining destination counts."""
    controls = np.asarray(controls, dtype=float)
    destinations = np.asarray(destinations)
    if (controls.ndim != 2 or not controls.shape[0] or
            destinations.shape != (len(controls),) or not np.isfinite(controls).all()):
        raise ValueError("expected one finite moment vector and destination per transition")
    scale = np.sqrt(np.mean(controls**2, axis=0))
    if not np.all(np.isfinite(scale)):
        raise ArithmeticError("nonfinite predictable-exposure controls")
    active = scale > 0.
    if not active.any():
        return np.ones(len(controls)), 0.
    x = controls[:,active] / scale[active]
    _, dest = np.unique(destinations, return_inverse=True)
    counts = np.bincount(dest)

    def statistics(parameters):
        score = np.einsum("ij,j->i", x, parameters)
        maxima = np.full(len(counts), -np.inf)
        np.maximum.at(maxima, dest, score)
        relative = np.exp(score-maxima[dest])
        totals = np.bincount(dest, relative)
        weights = relative * (counts / totals)[dest]
        group_means = np.column_stack([np.bincount(dest, weights*column)/counts for column in x.T])
        centered = x-group_means[dest]
        residual = np.einsum("i,ij->j", weights, x)/len(x)
        hessian = np.einsum("ij,i,ik->jk",centered,weights,centered)/len(x)
        return weights, residual, hessian

    parameters = np.zeros(x.shape[1])
    for _ in range(40):
        weights, residual, hessian = statistics(parameters)
        error = float(np.max(abs(residual)))
        if error < 1.e-10:
            if (np.any(weights <= 0.) or not np.all(np.isfinite(weights)) or
                    not np.allclose(np.bincount(dest,weights),counts,rtol=3.e-13,atol=1.e-12)):
                raise ArithmeticError("calibrated marks lost positivity or destination mass")
            return weights, error
        direction = np.linalg.lstsq(hessian, residual, rcond=1.e-12)[0]
        for backtrack in range(30):
            candidate = parameters - (2.**-backtrack)*direction
            if np.linalg.norm(statistics(candidate)[1]) < np.linalg.norm(residual):
                parameters = candidate
                break
        else:
            break
    raise ArithmeticError("the physical source row could not balance its predictable-exposure moments")


class SampledPolicyGrid:
    """Estimate the joint *one-block* law of cash, price and destination.

    Declare the projection and the fixed policy before collecting paths. A row
    is conditional on its starting state, including policy memory when needed.
    The finite projection can be biased by omitted history or unvisited events.
    Use independent holdouts, longer lags, smaller bins and finer phase grids.
    Synthetic transitions supply evidence about the model, never market data.
    """
    def __init__(self, states, inventory, channels, block_seconds, *,
                 cash_bin, price_bin, max_groups=100000):
        self.states = tuple(states)
        self.ids = {state: j for j, state in enumerate(self.states)}
        if not self.states or len(self.ids) != len(self.states):
            raise ValueError("the declared grid needs distinct states")
        self.inventory = np.array(inventory, dtype=float)
        if (self.inventory.ndim not in (1, 2) or len(self.inventory) != len(self.states)
                or not np.isfinite(self.inventory).all()):
            raise ValueError("each phase needs a finite inventory coordinate")
        self.channels = tuple(channels)
        if not self.channels or len(set(self.channels)) != len(self.channels):
            raise ValueError("name each cash channel once")
        if not np.isfinite([block_seconds, cash_bin, price_bin]).all() or min(block_seconds, cash_bin, price_bin) <= 0:
            raise ValueError("positive finite block duration and cash/price bin widths required")
        if not isinstance(max_groups, int) or max_groups < 1:
            raise ValueError("positive limit on mark groups required")
        self.block_seconds = block_seconds
        self.cash_bin = cash_bin
        self.price_bin = price_bin
        self.max_groups = max_groups
        self.counts = np.zeros(len(self.states), dtype=np.int64)
        self.groups = {}
        self.weighted = False

    def add(self, source, destination, cash, price_move, *, weight=1.):
        """Add one adjacent equal-duration transition with positive calibration mass."""
        if not isfinite(weight) or weight <= 0:
            raise ValueError("a sampled transition needs positive finite weight")
        i, j = self.ids[source], self.ids[destination]
        amounts = np.asarray(cash, dtype=float)
        if amounts.shape != (len(self.channels),) or not np.isfinite(amounts).all() or not isfinite(price_move):
            raise ValueError("nonfinite move or incomplete block cash channels")
        gain = float(amounts.sum())
        key = i, j, gain == 0., math.floor(gain / self.cash_bin), math.floor(price_move / self.price_bin)
        group = self.groups.get(key)
        if group is None:
            if len(self.groups) >= self.max_groups:
                raise MemoryError("sampled mark group limit exceeded")
            self.groups[key] = _SampledMark(weight, amounts.copy(), price_move, gain, gain, price_move, price_move)
        else:
            group.add(amounts, price_move, gain, weight)
        self.counts[i] += 1
        if weight != 1.:
            self.weighted = True

    def path_evaluator(self, phase, reference):
        """Build a new tap for one path. phase(view) and reference(view) are causal.

        Select at least channels and the fields used by the two callbacks in
        the driver's evaluator snapshot. Start a separate tap for each path.
        The terminal partial interval is recorded by the simulator but excluded
        here; the compiled model describes completed intervals only.
        """
        previous = None

        def observe(t, view):
            nonlocal previous
            if observe.finished:
                raise ValueError("a partial interval must be the last observation of a path")
            state = phase(view)
            mark = reference(view)
            cash = np.array([view["channels"][name] for name in self.channels], dtype=float)
            if state not in self.ids or not np.isfinite(cash).all() or not isfinite(mark):
                raise ValueError("invalid evaluator phase, reference or cash")
            if previous is not None:
                last_time, last_state, last_mark, last_cash = previous
                elapsed = t - last_time
                if elapsed <= 0:
                    raise ValueError("unordered path evaluation times")
                # Comparing endpoint times avoids cancellation at long horizons.
                full = abs(t - (last_time + self.block_seconds)) <= 8 * ulp(max(t, self.block_seconds))
                if full:
                    self.add(last_state, state, cash-last_cash, mark-last_mark)
                elif elapsed > self.block_seconds:
                    raise ValueError("missing path evaluation time")
                else:
                    previous = (t, state, mark, cash)
                    observe.finished = True
                    return
            previous = (t, state, mark, cash)

        observe.finished = False
        return observe

    def compile(self):
        """Return a numeric projected kernel and the observed discretization errors.

        Replacing all samples in a bin by their weighted channel averages
        preserves the weighted row rewards and destination masses. Diagnostics
        report the number of physical samples in each row. Absolute errors bound
        this replacement for observed increments; they exclude sampling error
        and changes of conditional law from the phase projection.
        """
        missing = [state for state, count in zip(self.states, self.counts) if not count]
        if missing:
            raise ValueError(f"no outgoing samples for {len(missing)} phases, first {missing[0]!r}")
        source, destination, probability, cash, price = [], [], [], [], []
        gain_error, price_error = 0., 0.
        bounds = []
        row_mass = self.counts
        if self.weighted:
            mass_by_row = [[] for _ in self.states]
            for key, group in self.groups.items():
                mass_by_row[key[0]].append(group.count)
            row_mass = [math.fsum(masses) for masses in mass_by_row]
        for (i, j, _, _, _), group in self.groups.items():
            source.append(i)
            destination.append(j)
            probability.append(group.count / row_mass[i])
            cash.append(group.cash)
            price.append(group.price)
            total = float(group.cash.sum())
            bounds.append((min(group.min_gain, total), max(group.max_gain, total)))
            gain_error = max(gain_error, abs(total-group.min_gain), abs(group.max_gain-total))
            price_error = max(price_error, abs(group.price-group.min_move), abs(group.max_move-group.price))
        kernel = AdditiveKernel(len(self.states), source, destination, probability, cash, price,
                                labels=self.channels, block_seconds=self.block_seconds,
                                inventory=self.inventory, endpoint_only=True, sampled_gain_bounds=bounds)
        diagnostic = dict(row_counts=self.counts.copy(), states=self.states, groups=len(self.groups),
                          observed_cash_bin_error=gain_error, observed_price_bin_error=price_error)
        return kernel, diagnostic



# Perpetual projections with an actual funding and reward calendar.
INVENTORY_CASH = ("spread", "fees", "fair_value_basis", "fill_mark", "inventory_mark", "funding",
        "rewards", "messages", "liquidation_penalty", "transfer_cost", "transit_mark")
INVENTORY_COLUMNS = ("time", "q", "mark", "gain", "reserved_buy", "reserved_sell", "reported_orders",
           "basis", "dislocation", "tier", "at_cutoff", "cutoff_q", "cutoff_basis", "stopped",
           "integrated_q2", "basis_cash", "inventory_flag") + INVENTORY_CASH
INVENTORY_COL = {key: j for j,key in enumerate(INVENTORY_COLUMNS)}
INVENTORY_OPENING = ("fresh account",)


def _funded_leg(state, env, venue, require_slot):
    """Read a current unencumbered statement. Never mark a spot wallet from private equity."""
    view = state.decision_book(("A1","A2")[venue-1])
    image = new_cohort_image(view, env)
    if (image is None or not current_mesh_image(image.source, view.time, env)
            or not _reported_number(view.inventory) or image.touch.bid >= image.touch.ask):
        return None
    account = image.account
    wallet = account.spot_cash
    if (not isinstance(wallet, SpotCashImage)
            or not all(_reported_number(x) for x in wallet)
            or wallet.source != image.source or wallet.reserved != 0
            or wallet.free != wallet.balance or wallet.free < 0
            or (require_slot and not account.message_slots and view.time < account.message_reset)
            or not fixed_share_fee(account.taker_fee, env.trading_fee("taker", venue).per_share)
            or (account.tier_eligible and
                (venue != 1 or not _reported_number(account.previous_maker_units)
                 or account.previous_maker_units < 0))
            or (not account.tier_eligible and account.fee_until is not None)
            or not fixed_share_fee(account.maker_fee, env.trading_fee(
                "maker", venue, account.previous_maker_units, account.tier_eligible).per_share)):
        return None
    levels = image.best_two_levels()
    if levels is None:
        return None
    deviation = (_band_number(view.inventory)-_band_number(env.size_benchmark))/_band_number(env.grid.lot)
    if deviation not in (-1, 0, 1):
        return None
    expiry = float(_band_number(env.effect_at(view.time, venue))+_band_number(env.decision))
    maker = account.maker_fee
    if account.tier_eligible and expiry >= account.fee_until:
        maker = env.trading_fee("maker", venue)
    return image, levels, int(deviation), expiry, maker


def funded_pair_views(state, env, *, require_slots=True):
    """Synchronized flat or one-lot deviations on two unpooled spot accounts.

    Reject either pending cohort, invalid account or inconsistent feed. Policies
    that choose only one site may check its ticket allowance after selection.
    """
    grid = env.grid
    if (not isinstance(state, PortfolioObservation) or state.pending_transfers
            or state.transfers or state.spot_quote is not None
            or grid.minimum_size > grid.lot or grid.minimum_notional
            or not env.max_orders or not env.max_messages or env.passive_priority is not None
            or not all(_reported_number(x) and x >= 0 for x in (
                env.observation_delay, env.effect_delay, env.second_effect_delay,
                env.taker_fee, env.new_cost, env.decision, env.size_benchmark, env.half_spread))
            or env.size_benchmark < grid.lot or _band_number(env.size_benchmark) % _band_number(grid.lot)
            or not grid.can_report_lots(grid.lot_count(env.size_benchmark)+1)
            or env.decision < .001 or env.half_spread <= 0
            or not _reported_number(env.maker_fee) or env.maker_fee > env.taker_fee):
        return None
    local, remote = _funded_leg(state, env, 1, require_slots), _funded_leg(state, env, 2, require_slots)
    if local is None or remote is None or local[0].source != remote[0].source:
        return None
    return local, remote


def funded_pair_options(env, books):
    """Keep all four sources of Common news. Trade only the two named spot accounts."""
    return dict(books=tuple(PORTFOLIO_BOOKS) if env.name=="Common" else books,
                funded_books=books, observed_books=books, wallet=True, depth_levels=2,
                book_law="preset", joint_residence=True)


def funded_pair_trace(env, mode, policy, horizon, seed, *, books=("A1","A2")):
    """Synchronized pre-decision spot statements, physical gains and settled holding times."""
    rows=[]
    def record(t, view):
        q1,q2=(view["inventory"][k] for k in books)
        mark=view["marks"][books[0]]
        if mark != view["marks"][books[1]]:
            raise ArithmeticError("the two spot accounts must share the reference")
        cash=[view["channels"].get(k,0.) for k in INVENTORY_CASH]
        if not math.isclose(math.fsum(cash),view["gain"],abs_tol=1e-10,rel_tol=1e-10):
            raise ArithmeticError("physical gain differs from executions and revaluations")
        rows.append((t,q1,q2,mark,view["gain"],*cash))

    out=portfolio_path(env,mode,policy,horizon,seed,**funded_pair_options(env,books),
                       evaluator=record,sample_interval=env.decision,
                       sample_fields=("inventory","marks","gain","channels"))
    seconds=out["joint_inventory_seconds"]
    if not math.isclose(math.fsum(seconds.values()),horizon,abs_tol=1e-10,rel_tol=1e-10):
        raise ArithmeticError("joint inventory clock lost time")
    for i,k in enumerate(books):
        for q,mass in out["books"][k]["inventory_seconds"].items():
            duration=math.fsum(x for pos,x in seconds.items() if pos[i]==q)
            if not math.isclose(duration,mass,abs_tol=1.e-10,rel_tol=1.e-10):
                raise ArithmeticError("joint and individual inventory clocks differ")
    return np.asarray(rows),seconds


def funded_pair_grid(env, records, *, stride=60, calibrate=True):
    """Fit paid cycles on the joint settled inventory. Preserve the fresh first cycle."""
    dt = env.decision*stride
    if env.name == "Common" and any(_decimal(dt) % _decimal(s) for s in (env.reward_period,env.tier_period)):
        raise ValueError("each cycle must include complete fee and reward periods")
    samples = np.stack([observations_on_grid(rows, dt) for rows, _ in records])
    if samples.shape[1] < 3 or not np.all(samples[:,0,1:3] == env.size_benchmark):
        raise ValueError("need opening and operating intervals from the endowed account")
    positions = sorted(set(map(tuple, samples[:,1:,1:3].reshape(-1,2))))
    states = [INVENTORY_OPENING, *positions]
    inventory = [(x,y,x+y) for x,y in [(env.size_benchmark,)*2,*positions]]
    grid = SampledPolicyGrid(states,inventory,INVENTORY_CASH,dt,
                             cash_bin=1.e-9*env.grid.lot*env.half_spread,
                             price_bin=1.e-9*env.half_spread)
    dest = np.array([[grid.ids[tuple(r[1:3])] for r in path[1:]] for path in samples])
    src = np.zeros_like(dest)
    src[:,1:] = dest[:,:-1]
    steps = np.diff(samples[:,:,3:],axis=1)
    weights = np.ones_like(src,dtype=float)
    errors = []
    if calibrate:
        # The drift flag starts fair. Its current value can correlate with
        # inventory, so impose zero mean price change only after averaging.
        counts = np.zeros((len(positions),)*2)
        np.add.at(counts,(src[:,1:]-1,dest[:,1:]-1),1.)
        lengths = counts.sum(axis=1)
        if np.any(lengths == 0):
            raise ValueError("settled destination lacks a measured outgoing transition")
        # A position may be reached only from the opening. Keep its paid
        # transitions for finite horizons but give it no stationary exposure.
        i, j = np.nonzero(counts)
        chain = AdditiveKernel(len(positions), i, j, counts[i,j]/lengths[i],
                               np.zeros(len(i)), block_seconds=dt)
        operating, closed = chain.long_run_class()
        pi = np.zeros(len(positions))
        pi[operating] = closed.stationary()
        multiplier = np.r_[1./len(records),pi/lengths]
        for mask in (src == 0,src != 0):
            controls = steps[:,:,0][mask]*multiplier[src[mask]]
            groups = src[mask]*len(states)+dest[mask]
            w, residual = balance_exposure(controls[:,None],groups)
            weights[mask] = w
            errors.append((residual,w.sum()**2/np.dot(w,w)))
    for i,j,step,w in zip(src.flat,dest.flat,steps.reshape(-1,steps.shape[-1]),weights.flat):
        grid.add(states[i],states[j],step[2:],step[0],weight=w)
    kernel, report = grid.compile()
    report["calibration"] = errors
    return kernel,report


def funded_pair_regression(env, mode, policy, horizon, seed, *, books=("A1","A2"), paths=48):
    """Joint increments over the actual relaxation horizon, including fractional steps."""
    sample = []
    for i in range(paths):
        start = (60 + i%60)*env.decision
        stop = start+horizon
        def observe(t, view):
            if t in (start,stop):
                values.append((view["gain"],view["marks"][books[0]]))
        values = []
        portfolio_path(env,mode,policy,stop,seed+i,**funded_pair_options(env,books),
                       evaluator=observe,sample_interval=env.decision,sample_fields=("gain","marks"))
        if len(values)!=2:
            raise ArithmeticError("missing endpoint of physical hedge regression")
        sample.append(np.subtract(values[1],values[0]))
    y,x = np.asarray(sample).T
    return fit_convexity(PathSample(y,x,None))


def funded_pair_rows(mode, role, *, lost, rare, interval):
    """Shared rows for two funded spot books with one-lot exposure and a positive cycle.

    U, V, L₃ and L₄ refer to a paid cycle in tick-lots. The rare-event
    scaling requires independent bounded debits with probabilities aᵢε.
    """
    rows = {
        "Sources of edge": (
            "Signed fill v at P contributes v(m−P)+v(S−m)−|v|f+vΔS. "
            "Add (q₁+q₂)₋ΔS, paid rewards and all submission debits. "+role,
            "Execution ±Θ(distance × filled volume rate) per venue. Fee −Θ(f × volume), reversed for rebates. "
            "Messages −Θ(charge × submission rate), old marks signed by exposure. "+
            lost+" No funding or transit."+
            ("" if mode=="taker" else " Informed loss −Θ(j_I × informed fill rate), reward +Θ(score share) at fixed pool."),
            "numeric"),
        "Variance rate": ("Λ″(0), (z₀τ)² V/H on cycles.",
                          "As pᵢ=aᵢε↓0, +Θ((z₀τ)² ε/H) at fixed positive aᵢ.", "numeric"),
        "Sharpe rate": ("μ/√c₂, cycle U/√(HV).",
                        "Sign of μ, +Θ((Hε)⁻¹ᐟ²) on cycles at small ε.", "numeric"),
        "Signed skew time": ("c₃|c₃|/c₂³, cycle H L₃|L₃|/V³.",
                             rare+" −Θ(H/ε). Sign changes with L₃.", "numeric"),
        "Kurtosis time": ("c₄/c₂², cycle H L₄/V².",
                          rare+" +Θ(H/ε). Sign changes with L₄.", "numeric"),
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
            ("Interval","decision spacing",interval)):
        rows[name+" sensitivity"] = (
            "Vary "+axis+". Use paired scale slopes at ±⅛ and ±¼ for xμ′/μ and sign brackets for zeros.",
            direct+" Repricing can change the sign. At smooth simple positive x*, elasticity ~x/(x−x*), Θ(x*/|x−x*|) in magnitude.",
            "numeric")
    return rows


class FundedPairProjection:
    """Numeric projection at complete fee dates. Retain both inventories and the endowment."""

    def __init__(self, env, mode, algorithm, *, seed, supplement):
        self.seed, self.supplement = seed, supplement
        self.env, self.mode, self.algorithm = env, mode, algorithm
        self.capital = 4*env.size_benchmark*env.capital_mark
        self.options = {}
        self.diagnostics = {}

    def fit(self, env, mode, algorithm):
        records = [funded_pair_trace(env, mode, algorithm, 480*env.decision, s)
                   for s in range(self.seed, self.seed+48)]
        return self.project(records)

    def project(self, records):
        env = self.env
        kernel, diagnostic = funded_pair_grid(env, records)
        _, recurring = kernel.long_run_class()
        c = recurring.cumulants()
        radius = .23/math.sqrt(c[1]*kernel.block_seconds)
        derivatives = check_cauchy_derivatives(recurring, (radius, 1.35*radius), nodes=32)
        np.testing.assert_allclose(derivatives, np.tile(c, (2, 1)), rtol=1e-6, atol=0.)
        diagnostic["contour_error"] = float(np.max(abs((np.asarray(derivatives)-c)/c)))
        coarse, auxiliary = funded_pair_grid(env, records, stride=120)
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
        decision_fit = fit_convexity(PathSample(gain, price, None))

        def regression(h):
            if h == env.decision:
                return decision_fit
            return funded_pair_regression(env, self.mode, self.algorithm, h, self.seed+100000)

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
                                    or view["books"][k]["holds"] for k in ("A1","A2"))):
                raise ValueError("expected two unencumbered endowed wallets")
            return 0
        scale = 2*env.size_benchmark*env.half_spread*math.sqrt(120)
        trial = dict(initial=0, starting_state="equal spot holdings and quote cash, no open orders",
                     horizon_seconds=120*env.decision, paths=48, seed=self.seed+200000,
                     cash_unit="settlement currency", tilt_unit="1/settlement currency",
                     tilts=tuple(t/scale for t in (-.06, -.03, .03, .06)))
        return dict(kind="projection", initial=0, capital=self.capital, fit=self.fit,
                    physical=dict(engine="portfolio", initial_phase=initial,
                                  options=funded_pair_options(env, ("A1","A2"))),
                    trial=trial, profile_options=self.options, supplement=self.supplement)


class FundedPairInterventions(PerpetualInterventions):
    """Use the same paired slope and break-even tests with a two-spot cash ledger."""

    def windows(self, point, refined):
        axis, scale = point
        if self.ceiling != 1 or self.fee_cutoff is not None:
            raise ValueError("requires one-lot saturation without a single-book IOC bound")
        env = perturb_perpetual_market(self.env, axis, scale)
        common = env.name == "Common"
        periods, paths = (2,8) if refined else (1,4)
        window = periods*(self.env.reward_period if common else 32*self.env.decision)
        seed = self.seed + 10000*tuple(PRESET_ROWS).index(env.name) + 1000*refined
        options = funded_pair_options(env,("A1","A2"))
        rates = []
        for i in range(paths):
            cash = []
            def capture(t, view):
                # Remove zero-mean endowment noise only for the expectation.
                # The reduced market also has zero drift at every old position.
                zero = (2*env.size_benchmark*(view["marks"]["A1"]-env.capital_mark)
                        if common else view["channels"]["inventory_mark"])
                cash.append(view["gain"]-zero)
            out = portfolio_path(env,self.mode,self.policy,3*window,seed+i,**options,
                                 evaluator=capture,sample_interval=window,
                                 sample_fields=("gain","channels","marks"))
            if len(cash)!=4 or not math.isclose(out["gain"],math.fsum(out["channels"].values()),
                                               rel_tol=1.e-10,abs_tol=1.e-10):
                raise ArithmeticError("incomplete paired spot intervention")
            rates.append(np.diff(cash)/window)
        return np.array(rates)


def perpetual_path_options(env):
    options = dict(wallet=False, depth_levels=2, path_cap=100000000)
    if env.name == "Common":
        options.update(books=tuple(PORTFOLIO_BOOKS),funded_books=("P1",),observed_books=("P1",),
                       book_law="preset")
    return options


def perpetual_path_call(env, mode, policy, horizon, seed, **sampling):
    options = perpetual_path_options(env)
    if env.name == "Common":
        return portfolio_path(env,mode,policy,horizon,seed,**options,**sampling)
    return preset_path(env,"perpetual",mode,policy,horizon,seed,**options,**sampling)


def inventory_trace(env,mode,policy,horizon,seed,*,cap_lots,inventory_flag=None,sample_interval=None,
                    public_direction=False, public_stress=False):
    """Time, signed queues, marked cash channels and actual residence on a single physical path."""
    if public_stress and (public_direction or inventory_flag is not None):
        raise ValueError("the public stress phase cannot share the fill or direction flag")
    if public_direction and inventory_flag is not None:
        raise ValueError("the phase flag cannot represent both a fill and a public direction")
    step = env.decision if sample_interval is None else sample_interval
    cap = min(cap_lots,env.grid.lot_count(env.size_benchmark))
    count = round(horizon/step)
    if not math.isclose(count*step,horizon):
        raise ValueError("the trace must end on its sampling clock")
    row_count = 0
    cash_scale = env.half_spread*env.grid.lot
    rows = np.zeros((count+1,len(INVENTORY_COLUMNS)+2*cap+1))
    def capture(t, view):
        nonlocal row_count
        if abs(t - step*row_count) > 1e-8:
            raise ArithmeticError("physical trace skipped a measurement boundary")
        book = view["books"]["P1"]
        q = book["q"]
        holds = book["holds"]
        reserved = tuple(sum(item[2] for item in holds if item[1].side==side) for side in (1,-1))
        timestamp,left_q,basis,stopped = view["funding_eligibility"]["P1"] or (0.,0.,0.,False)
        if abs(timestamp-t) > 1e-8:
            raise ArithmeticError("eligibility coordinates are from another cutoff")
        loads = np.zeros(2*cap+1)
        for size, seconds in view["inventory_seconds"]["P1"].items():
            lots = round(size/env.grid.lot)
            if abs(lots)>cap or abs(size-lots*env.grid.lot)>1e-9 or seconds<0.:
                raise ArithmeticError("physical position outside the declared whole-lot grid")
            loads[lots+cap] = seconds
        if abs(loads.sum()-t)>1e-8*max(t,1.):
            raise ArithmeticError("missing inventory residence")
        flag = 0
        if public_direction or public_stress:
            # Capture precedes observation(). Peek at the final image due now,
            # including at the terminal boundary when no new decision is sent.
            image = max(((due, seq, item) for due, seq, item in book["information_in_flight"]
                         if due <= t and isinstance(item, MarketImage)),
                        default=(0., 0, book["delivered_image"]))[2]
            field = "stress" if public_stress else "direction"
            if image is not None:
                flag = getattr(image, field)
            if t and (flag not in (-1, 1)
                      or _decimal(t) - _decimal(image.source) != _decimal(env.observation_delay)):
                raise ValueError(f"{field} phases require a fixed-age public image on the sampling mesh")
        elif inventory_flag is not None:
            # Only the evaluator sees undelivered fills. The live order
            # policy gets the last delivered fill in PathObservation.
            last = max(((seq, notice) for _, seq, notice in book["information_in_flight"]
                        if isinstance(notice, OrderNotice) and notice.fill_lots),
                       default=(0, book["last_fill"]))[1]
            flag = inventory_flag(round(q/env.grid.lot), cap, last.side if last else 0)
        rows[row_count] = (t,q,book["mark"],view["gain"],*reserved,len(book["private_known_orders"]),
                           book["sign"]["basis"],book["sign"]["dislocation"],
                           int(book["previous_volume"]>=16*env.grid.lot),timestamp,left_q,basis,stopped,
                           book["integrated_q2"],book["inventory_basis_mark"],flag,
                           *(view["channels"].get(k,0.) for k in INVENTORY_CASH),*loads)
        row_count += 1
    outcome = perpetual_path_call(env,mode,policy,horizon,seed,evaluator=capture,sample_interval=step,
                            sample_fields=("gain","channels","books","funding_eligibility","inventory_seconds"))
    if row_count!=count+1 or abs(math.fsum(outcome["channels"].values())-outcome["gain"])>1e-8*max(1.,cash_scale):
        raise ArithmeticError("physical profile missed the terminal account ledger")
    return rows


class FactorInterventions(PerpetualInterventions):
    """Both funded legs on the same clocks, with a one-lot customer limit."""

    def windows(self, point, refined):
        if self.ceiling != 1 or self.fee_cutoff is not None:
            raise ValueError("requires a single primary lot and no single-book fee ceiling")
        env = perturb_perpetual_market(self.env, *point)
        seed = self.seed + 10000*tuple(PRESET_ROWS).index(env.name) + 1000*refined
        steps, count = (64,8) if refined else (32,4)
        window = steps*max(self.env.decision, env.decision)
        return np.array([perpetual_edge_windows(env, self.mode, self.policy, seed+i,
                                                window, factor_path_options(env))
                         for i in range(count)])


def factor_path_options(env):
    """Trade B spot and the A perpetual. Retain all exogenous Common price shocks."""
    books = ("B1", "P1")
    return dict(books=tuple(PORTFOLIO_BOOKS) if env.name == "Common" else books,
                funded_books=books, observed_books=books, wallet=False, depth_levels=2,
                book_law="preset", joint_residence=True, path_cap=100000000)


def factor_positions(env):
    """Endowed spot plus or minus one lot, with at most two short hedge lots."""
    grid = env.grid
    k = grid.lot_count(env.size_benchmark)
    if k < 2 or grid.units(k) != env.size_benchmark:
        raise ValueError("the hedge needs a funded grid of at least two whole lots")
    return tuple((grid.shares(k+i), grid.shares(j)) for i in (-1, 0, 1) for j in (-2, -1, 0))


def factor_coordinates(env, b, p):
    """B shares, A shares and common Brownian loading in A shares at equal unit volatilities."""
    return b, p, p+env.correlation*b


def factor_states(rows):
    """Keep the prevailing basis sign when joining cash increments on either side of a mark."""
    return list(zip(rows[:, len(INVENTORY_COLUMNS)], rows[:, INVENTORY_COL["q"]],
                    np.sign(rows[:, INVENTORY_COL["cutoff_basis"]])))


def factor_initial(view, env):
    """Physical initial endowment and unencumbered hedge account."""
    if (view["gain"] or view["books"]["B1"]["q"] != env.size_benchmark
            or view["books"]["P1"]["q"] or any(view["books"][k]["holds"] for k in ("B1","P1"))):
        raise ValueError("expected endowed B1 and flat P1 with no outstanding reservations")
    return 0


def factor_trace(env, mode, policy, horizon, seed, *, sample_interval=None):
    """Total paid cash and B marks. Append settled B and joint residence to INVENTORY_COLUMNS."""
    step = env.decision if sample_interval is None else sample_interval
    count = round(horizon/step)
    if not math.isclose(count*step, horizon):
        raise ValueError("a complete trace must end on a sampling boundary")
    positions = factor_positions(env)
    cols = INVENTORY_COL
    rows = np.zeros((count+1, len(INVENTORY_COLUMNS)+1+len(positions)))
    index = 0

    def capture(t, view):
        nonlocal index
        if abs(t-index*step) > 1.e-8:
            raise ArithmeticError("missing physical endpoint")
        row = rows[index]
        stamp, q, basis, stopped = view["funding_eligibility"]["P1"] or (0., 0., 0., False)
        if abs(stamp-t) > 1.e-8 or stopped:
            raise ArithmeticError("missing or stopped pre-settlement hedge account")
        b, p = (view["inventory"][k] for k in ("B1", "P1"))
        held = view["joint_inventory_seconds"]
        if (b,p) not in positions or any(pair not in positions for pair in held):
            raise ArithmeticError("physical factor exposure outside the declared grid")
        row[:4] = t, p, view["marks"]["B1"], view["gain"]
        row[cols["at_cutoff"]:cols["stopped"]+1] = stamp, q, basis, stopped
        cash = [view["channels"].get(k, 0.) for k in INVENTORY_CASH]
        if not math.isclose(math.fsum(cash), view["gain"], rel_tol=1.e-10, abs_tol=1.e-10):
            raise ArithmeticError("spot and hedge cash do not reconcile")
        row[cols[INVENTORY_CASH[0]]:len(INVENTORY_COLUMNS)] = cash
        row[cols["basis_cash"]] = view["inventory_basis_mark"]["P1"]
        row[len(INVENTORY_COLUMNS)] = b
        row[len(INVENTORY_COLUMNS)+1:] = [held.get(pair, 0.) for pair in positions]
        index += 1

    out = portfolio_path(env, mode, policy, horizon, seed, **factor_path_options(env),
                         evaluator=capture, sample_interval=step,
                         sample_fields=("inventory","gain","marks","channels","funding_eligibility",
                                        "joint_inventory_seconds","inventory_basis_mark"))
    seconds = rows[:, len(INVENTORY_COLUMNS)+1:]
    if (index != count+1 or np.any(np.diff(seconds, axis=0) < 0)
            or not np.allclose(seconds.sum(axis=1), rows[:,0], atol=1.e-9, rtol=1.e-10)):
        raise ArithmeticError("joint inventory clock lost time")
    for j, book in enumerate(("B1", "P1")):
        for q, mass in out["books"][book]["inventory_seconds"].items():
            total = math.fsum(x for pair,x in zip(positions,seconds[-1]) if pair[j]==q)
            if not math.isclose(total, mass, abs_tol=1.e-9, rel_tol=1.e-10):
                raise ArithmeticError("joint and individual residence times disagree")
    return rows


def capital_for_lots(e, cap):
    z = cap*e.grid.lot
    return position_capital("perpetual", -z,z,e.capital_mark,e.initial_margin)


def fresh_phase(view):
    account = view["books"]["P1"]
    if account["q"] or account["holds"] or view["gain"]:
        raise ValueError("a fixed start needs an empty funded inventory account")
    return 0


def inventory_states(rows, *, split, position_key=float):
    """Phase labels only. Keep the actual holding in cash, funding and residence records."""
    return [(position_key(row[INVENTORY_COL["q"]]),
             *(int(row[INVENTORY_COL["reported_orders"]] > 0) if k == "report" else int(row[INVENTORY_COL[k]])
               for k in split)) for row in rows]


def observations_on_grid(rows, step):
    sampling = rows[1,0] - rows[0,0]
    stride = round(step/sampling)
    if stride < 1 or not math.isclose(stride*sampling,step) or (len(rows)-1) % stride:
        raise ValueError("physical history and requested grid must share complete boundaries")
    return rows[::stride]


def _exposure_controls(env, sheets, *, joint=False):
    """Zero-mean spot gains, plus the variance identity on continuous books."""
    if env.batch_interval:
        if (env.name == "Common" or env.matching != "sequential batch" or env.batch_interval <= 0
                or any((env.customer_demand, env.trade_sign_response, env.hedge_depth_recovery,
                        env.displayed_supply, env.vacancy_session, env.anchor_session))):
            raise ValueError("requires an isolated sequential batch with symmetric spot shocks")
    else:
        speed, _ = isolated_spot_moments(env)
    if joint:
        if env.batch_interval:
            raise ValueError("joint exposure requires continuous matching")
        b, p = np.asarray(factor_positions(env)).T
        rates = speed*(b*b+p*p) + 2*env.correlation*env.sigma**2*b*p
    moments = []
    for rows, _ in sheets:
        G = np.diff(rows[:,INVENTORY_COL["inventory_mark"]] - rows[:,INVENTORY_COL["basis_cash"]])
        if joint:
            seconds = np.diff(rows[:,len(INVENTORY_COLUMNS)+1:],axis=0)
            if (seconds.shape[1] != len(rates) or np.any(seconds<0.)
                    or not np.allclose(seconds.sum(axis=1),np.diff(rows[:,0]),rtol=1.e-10,atol=1.e-9)):
                raise ValueError("incomplete joint exposure clock")
            variance = np.einsum("ij,j->i", seconds, rates)
            moments.append(np.column_stack((G,G*G-variance)))
        elif env.batch_interval:
            blocks = rows[:,0] / env.batch_interval
            if not np.allclose(blocks, np.rint(blocks), rtol=0., atol=1.e-10):
                raise ValueError("spot calibration requires complete clearing intervals")
            # Earlier fills change exposure to later orders at the same time.
            # Integrated holding seconds cannot recover this variance.
            moments.append(G[:,None])
        else:
            V = speed*np.diff(rows[:,INVENTORY_COL["integrated_q2"]])
            moments.append(np.column_stack((G,G*G-V)))
    return moments


def _factor_weights(src, dst, moments, size, steps):
    """Match the opening step, the first two hours and stationary mark moments.

    Conditioning the normalization on both ends of each step preserves the
    transition matrix even when a pair of states occurs just once.
    """
    counts = np.bincount(src, minlength=size)
    if np.any(counts == 0):
        raise ValueError("a factor phase has no departures")
    transition = np.bincount(src*size+dst, minlength=size*size).reshape(size,size)/counts[:,None]
    i, j = np.nonzero(transition)
    chain = AdditiveKernel(size, i, j, transition[i,j], np.zeros(len(i)), block_seconds=1.)
    sources, _ = chain._reachable_kernel((0,))
    if len(sources) != size:
        raise ValueError("factor trajectories must all begin at the declared opening")
    closed = _ordered_cycle_classes(transition, sources)[-1]
    pi = np.zeros(size)
    pi[closed] = chain._closed_subkernel(closed).stationary()
    # The opening is a separate test horizon. Pool later visits so a
    # single observation never has to carry two independent constraints.
    visits = np.zeros((4,size))
    phase = np.eye(size)[0]
    visits[0] = phase
    for h in (1,2):
        for _ in range(steps):
            visits[h] += phase
            phase = _checked_product(phase, transition)
    visits[3] = steps*pi
    frequency = visits[:,src] / counts[src]
    controls = np.einsum("hi,ij->ihj", frequency, moments).reshape(len(src),-1)
    return balance_exposure(controls, src*size+dst)


def fitted_weights(env, sheets, states, *, opening_step=None, joint=False):
    """Keep transition counts. Match exposure per source or across joint clock visits."""
    moments = _exposure_controls(env, sheets, joint=joint)
    ids = {key:i for i,key in enumerate(states)}
    src,dst,lengths=[],[],[]
    for rows,keys in sheets:
        src.extend(ids[key] for key in keys[:-1])
        dst.extend(ids[key] for key in keys[1:])
        lengths.append(len(rows)-1)
    F = np.vstack(moments)
    src,dst = np.asarray(src),np.asarray(dst)
    if joint and opening_step is not None:
        steps = round(env.funding_period/opening_step)
        weights, err = _factor_weights(src,dst,F,len(states),steps)
        evidence = [("joint hours",len(weights),float(weights.sum()**2/np.sum(weights**2)),err)]
        return np.split(weights,np.cumsum(lengths)[:-1]), evidence
    start_constraints = None
    if opening_step is not None and not env.batch_interval:
        # These samples share the true flat account at time zero. There is a
        # distinct moment for every signed holding in a step. At the outer
        # tilts a single sample can dominate a raw cash or exposure transform.
        n = (sheets[0][0].shape[1] - len(INVENTORY_COLUMNS) - 1) // 2
        theta = np.array([-.15,-.075,.075,.15]) / (
            env.half_spread*env.grid.lot*math.sqrt(opening_step/env.decision))
        _,psi = isolated_spot_moments(env,np.outer(env.grid.lot*np.arange(-n,n+1),theta))
        start_rows = [rows[:2] for rows,keys in sheets if keys[0] == INVENTORY_OPENING]
        difference = np.stack([points[1]-points[0] for points in start_rows])
        G = difference[:,INVENTORY_COL["inventory_mark"]]-difference[:,INVENTORY_COL["basis_cash"]]
        residence = difference[:,len(INVENTORY_COLUMNS):]
        if not np.allclose(residence.sum(axis=1),opening_step,rtol=0.,atol=1.e-9):
            raise ArithmeticError("first-block holding seconds do not cover the tilt clock")
        start_constraints = np.expm1(np.outer(G,theta)-np.einsum("ij,jk->ik",residence,psi))
    weights = np.ones(len(src))
    evidence = []
    for i,key in enumerate(states):
        keep = src==i
        controls = F[keep]
        if key == INVENTORY_OPENING and start_constraints is not None:
            controls = np.column_stack((controls,start_constraints))
        w,err = balance_exposure(controls,dst[keep])
        weights[keep] = w
        evidence.append((key,len(w),float(w.sum()**2/np.sum(w*w)),err))
    return np.split(weights,np.cumsum(lengths)[:-1]), evidence


def periodic_inventory_law(env, records, openings, *, stride=12, split=("basis","dislocation"),
                           width=.25, calibrate=False, position_key=float, joint=False, ordered_cycles=False):
    if joint and (split or position_key is not float):
        raise ValueError("use split=() and settled positions on the two-asset grid")

    if joint and calibrate and len(openings) and env.funding_period == env.decision*stride:
        raise ValueError("opening records at settlement must enter the funded sample")

    def phases(rows):
        if joint:
            if not np.array_equal(rows[:,0], rows[:,INVENTORY_COL["at_cutoff"]]):
                raise ValueError("stale funding eligibility in joint trace")
            return factor_states(rows)
        return inventory_states(rows, split=split, position_key=position_key)

    B = env.decision * stride
    steps = round(env.funding_period/B)
    fee_steps = round(env.reward_period/B)
    if not (math.isclose(steps*B,env.funding_period) and math.isclose(fee_steps*B,env.reward_period)
            and steps%fee_steps == 0):
        raise ValueError("incommensurate funding, tier or reward clock")
    account = env.name=="Common"
    cutoff_law = "reward" if account and fee_steps>1 else "ordinary"
    kinds = ("ordinary","reward","funding") if cutoff_law=="reward" else ("ordinary","funding")
    sampled = []
    states = set()
    for history in records:
        rows = observations_on_grid(history,B)
        keys = [INVENTORY_OPENING,*phases(rows[1:])]
        states.update(keys[1:])
        sampled.append((rows,keys))
    opening_data = []
    for data in openings:
        if data[-1,0] != B:
            raise ValueError("wrong opening horizon")
        dst = phases(data[-1:])[0]
        if dst not in states:
            raise ValueError(("fresh route reaches unseen operating phase",dst))
        opening_data.append((data[[0,-1]],[INVENTORY_OPENING,dst]))
    states = (INVENTORY_OPENING,*sorted(states))
    if joint:
        inventory = [factor_coordinates(env, env.size_benchmark, 0.)]
        inventory.extend(factor_coordinates(env,*pair[:2]) for pair in states[1:])
    else:
        inventory = [0. if s==INVENTORY_OPENING else s[0] for s in states]
    grids = {kind:SampledPolicyGrid(states,inventory,
                                      INVENTORY_CASH,B,cash_bin=width*env.grid.lot*env.half_spread,
                                      price_bin=width*env.half_spread,max_groups=300000) for kind in kinds}
    sheets = sampled + opening_data
    if calibrate:
        weights, report = fitted_weights(env,sheets,states,opening_step=B,joint=joint)
    else:
        weights, report = [None]*len(sheets), []
    f = INVENTORY_CASH.index("funding")
    nstart=len(records)
    for n,(rows,keys) in enumerate(sheets):
        channel = np.diff(rows[:,INVENTORY_COL[INVENTORY_CASH[0]]:INVENTORY_COL[INVENTORY_CASH[-1]]+1],axis=0)
        move = np.diff(rows[:,INVENTORY_COL["mark"]])
        for j,(src,dst,accrued,px) in enumerate(zip(keys,keys[1:],channel,move),start=1):
            w = 1. if weights[n] is None else weights[n][j-1]
            left=rows[j]
            due = 0. if left[INVENTORY_COL["stopped"]] else env.funding_cash(left[INVENTORY_COL["cutoff_q"]],left[INVENTORY_COL["cutoff_basis"]])
            expected = due if j % steps == 0 else 0.
            if not math.isclose(accrued[f],expected,rel_tol=1e-10,abs_tol=1e-11):
                raise ArithmeticError("actual funding differs from the pre-settlement signed balance")
            base = accrued.copy()
            base[f] = 0.
            kind = cutoff_law if j%fee_steps==0 else "ordinary"
            grids[kind].add(src,dst,base,px,weight=w)
            if n<nstart and (kind==cutoff_law or not account):
                # With operating credit this hypothetical cash payment affects
                # neither orders, constraints nor subsequent market dynamics.
                settled = base.copy()
                settled[f] = due
                grids["funding"].add(src,dst,settled,px,weight=w)
    for key,grid in grids.items():
        if not grid.counts[0]:
            # Only the ordinary clock can be visited at the fresh initial state.
            grid.add(INVENTORY_OPENING,states[1],np.zeros(len(INVENTORY_CASH)),0.)
        absent=[s for s,n in zip(states,grid.counts) if not n]
        if absent:
            raise ValueError((key,"observed destination lacks a source sample",absent))
    kernels = {name:g.compile()[0] for name,g in grids.items()}
    schedule = []
    for i in range(steps):
        kind = ("funding" if (i+1)%steps==0 else cutoff_law if (i+1)%fee_steps==0 else "ordinary")
        if schedule and schedule[-1][0]==kind:
            schedule[-1]=(kind,schedule[-1][1]+1)
        else:
            schedule.append((kind,1))
    details = dict(states=states, calibration=report,
                   minimum_counts={k:int(min(g.counts[1:])) for k,g in grids.items()})
    if joint and calibrate:
        details["residence_weights"] = weights[:nstart]
    return PeriodicKernel(kernels, schedule, ordered_cycles=ordered_cycles), details


def measured_cycles(env, records, capital, *, calibrate=False, extra_starts=(), joint=False):
    """First and continuing cash laws, with optional independent first cycles."""
    states=("fresh","operating")
    grid=SampledPolicyGrid(states,(0.,0.),INVENTORY_CASH,env.funding_period,
            cash_bin=.05*env.half_spread*env.grid.lot,price_bin=.05*env.half_spread)
    observations = []
    sheets = [(observations_on_grid(rows,env.funding_period),("fresh","operating","operating"))
              for rows in records]
    if not all(len(points)==3 for points,_ in sheets):
        raise ValueError("the coarse estimator takes two full physical cycles per path")
    for trace in extra_starts:
        points = observations_on_grid(trace, env.funding_period)
        if len(points) != 2 or points[0,0] != 0.:
            raise ValueError("a supplemental path must cover exactly its initial funding period")
        sheets.append((points, states))
    weights = fitted_weights(env,sheets,states,joint=joint)[0] if calibrate else [np.ones(len(keys)-1) for _,keys in sheets]
    for (endpoints,keys),pair_weights in zip(sheets,weights):
        channels=np.diff(endpoints[:,INVENTORY_COL[INVENTORY_CASH[0]]:INVENTORY_COL[INVENTORY_CASH[-1]]+1],axis=0)
        moves=np.diff(endpoints[:,INVENTORY_COL["mark"]])
        observations.append(channels.sum(axis=1))
        for src,paid,move,w in zip(keys[:-1],channels,moves,pair_weights):
            grid.add(src,"operating",paid,move,weight=w)
    if calibrate:
        # Delete full paths, including both hours where present. Only the
        # two-hour cohort contributes to the covariance between the estimates.
        M, n = len(sheets), len(records)
        if n<2 or M-n==1:
            raise ValueError("each nonempty path cohort needs at least two histories")
        controls = _exposure_controls(env, sheets, joint=joint)
        def deletions(i):
            values = np.array([row[i] for row in observations if len(row)>i])
            columns = np.stack([row[i] for row in controls if len(row)>i])
            indices = np.arange(len(values))
            results = []
            for omit in indices:
                keep = indices != omit
                y = values[keep]
                w,_ = balance_exposure(columns[keep],np.zeros(len(y),dtype=int))
                w /= w.sum()
                mu = np.sum(w*y)
                centered = y-mu
                variance = np.sum(w*centered**2)
                results.append([mu,variance,np.sum(w*centered**3),
                                np.sum(w*centered**4)-3*variance**2])
            return np.array(results)
        first, steady = deletions(0), deletions(1)
        bounds = {}
        for day in (1,30):
            repeats = round(day*86400/env.funding_period)-1
            units = capital**np.arange(1,5)
            if M==n:
                values = (first+repeats*steady)/units
                centered = values-np.mean(values,axis=0)
                bounds[day] = 6*np.sqrt((n-1)*np.sum(centered**2,axis=0)/n)
            else:
                a = (M-1)*first/M
                b = (n-1)*steady/n
                paired = n*np.var(a[:n]+repeats*b,axis=0,ddof=1)
                extra = (M-n)*np.var(a[n:],axis=0,ddof=1)
                bounds[day] = 6*np.sqrt(paired+extra)/units
        return grid.compile()[0], bounds
    def precision(x):
        n=len(x)
        z=x-np.mean(x)
        variance, third = np.mean(z*z), np.mean(z**3)
        influence=np.column_stack((z,z*z,z**3-3*variance*z,z**4-6*variance*z*z-4*third*z))
        remainder = np.array([0.,variance,3*variance**1.5,9*variance**2])/math.sqrt(n)
        return (np.std(influence,axis=0,ddof=1)+remainder)/math.sqrt(n)
    first,steady=(precision(np.array([row[i] for row in observations if len(row)>i])) for i in (0,1))
    uncertainty={d:6*(first+(round(d*86400/env.funding_period)-1)*steady)/capital**np.arange(1,5)
                 for d in (1,30)}
    return grid.compile()[0], uncertainty


def actual_relaxation_fit(env,mode,algorithm,horizon,seed,draws=96,*,joint=False):
    """Sample physical endpoint pairs uniformly across eligible decision phases.

    With operating credit the hour-specific funded mark is the only cash term
    affected by relocating its settlement; average its conditional contribution
    over the complete funding orbit without moving orders or inventory.
    """
    phase_count = round(env.reward_period/env.decision) if env.name=="Common" else 1
    steps = round(env.funding_period/env.decision)
    if steps % phase_count:
        raise ValueError("indivisible funding comparison")
    orbit=steps//phase_count
    count=phase_count*math.ceil(draws/phase_count)
    dy,dx=[],[]
    for i in range(count):
        start = (120+(i%phase_count))*env.decision
        end=start+horizon
        boundary={}
        contributions=[]
        def observe(t,v):
            if t==start or t==end:
                boundary[t]=v["gain"] - v["channels"].get("funding",0.),v["marks"]["B1" if joint else "P1"]
            if start < t <= end and _decimal(t) % (_decimal(env.decision)*phase_count) == 0:
                due,q,b,stopped=v["funding_eligibility"]["P1"]
                if t != due:
                    raise ArithmeticError("wrong cutoff in joint convexity sample")
                if not stopped: contributions.append(env.funding_cash(q,b))
        options = dict(evaluator=observe, sample_interval=env.decision,
                       sample_fields=("gain","channels","funding_eligibility","marks"))
        if joint:
            portfolio_path(env,mode,algorithm,end,seed+i,**factor_path_options(env),**options)
        else:
            perpetual_path_call(env,mode,algorithm,end,seed+i,**options)
        y,x=boundary[start]
        Y,X=boundary[end]
        dy.append(Y-y+math.fsum(contributions)/orbit)
        dx.append(X-x)
    return fit_convexity(PathSample(np.array(dy),np.array(dx),None))


class InventoryProfile:
    """Joint calendar fit and physical risk measurements for a funded P1 policy."""

    def __init__(self, env, mode, policy, cap_lots):
        self.env, self.mode, self.policy = env, mode, policy
        self.cap_lots = min(cap_lots, env.grid.lot_count(env.size_benchmark))
        self.capital = capital_for_lots(env, self.cap_lots)
        self.options = {}
        self.bounds = {}
        self.fine = None
        self.inactive = False
        self.diagnostics = {}

    def project(self, records, opening, policy, *, split, regression_seed, calibrate=False,
                refine_loss=False, position_key=float, contour_scale=.55):
        env, mode = self.env, self.mode
        fine, detail = periodic_inventory_law(env, records, opening, split=split, calibrate=calibrate,
                                               position_key=position_key)
        stats=fine.operating_statistics(0)
        rates=stats["cumulants"]
        radius=contour_scale/math.sqrt(rates[1]*env.funding_period)
        contour=check_cauchy_derivatives(fine,(radius,1.4*radius),nodes=32)
        detail["cauchy_error"]=float(np.max(abs((np.asarray(contour)-rates)/rates)))
        detail["edge"]=float(rates[0])
        detail["sharpe"]=float(rates[0]/math.sqrt(rates[1]))
        detail["rates"]=tuple(rates)
        self.diagnostics.update(detail)
        # Each last whole hour is a separate, physically run operating cycle.
        # Calendar residence is read from the actual inventory clock even when
        # the position flips twice before the next reported grid boundary.
        n=round(env.funding_period/env.decision)
        holdings=np.sum([r[-1,len(INVENTORY_COLUMNS):]-r[len(r)//2,len(INVENTORY_COLUMNS):] for r in records],axis=0)
        occup=holdings/holdings.sum()
        positions=np.arange(-self.cap_lots,self.cap_lots+1)*env.grid.lot
        gains=np.concatenate([np.diff(r[n:,INVENTORY_COL["gain"]]) for r in records if len(r)==2*n+1])
        dx=np.concatenate([np.diff(r[n:,INVENTORY_COL["mark"]]) for r in records if len(r)==2*n+1])
        fits={env.decision:fit_convexity(PathSample(gains,dx,None))}
        def regression(h):
            if h not in fits: fits[h]=actual_relaxation_fit(env,mode,policy,h,regression_seed)
            return fits[h]
        # Refine the day-one inversions whose loss mass can be resolved
        # directly. The farther tails use finite log-probability bounds.
        self.options.update(calendar_inventory=dict(zip(positions,occup)),
                      inventory_extrema=self.cap_lots*env.grid.lot,convexity_at=regression,
                      tail=dict(lower="exponential (all finite tilts)",upper="exponential (all finite tilts)",
                                basis="bounded positions and messages; finite marked move per external jump; an exposed position can survive to the horizon"),
                      roi_options={1:dict(max_fourier_bins=131072 if refine_loss else 2048),
                                   30:dict(max_fourier_bins=2048)})
        return fine

    def _fine(self,env,mode,policy):
        return self.fitted(env,mode,policy,self.load_histories(env,mode,policy))

    def profile(self,*,catalogue_only=False):
        if self.inactive:
            model=InactivePerpetualAccount(self.env.decision)
            kernel=compile_policy(model,(0,),self.env,self.mode,self.policy)
        else:
            if self.fine is None:
                self.fine=self._fine(self.env,self.mode,self.policy)
            kernel=self.fine
        self.kernel = kernel
        return policy_profile(kernel,self.env.decision,self.capital,initial=0,catalogue_only=catalogue_only,**self.options)

    def projection_experiment(self, cycle_trial, short_trial, full_trial, *, physical=None):
        env = self.env
        if physical is None:
            physical = dict(engine="portfolio" if env.name=="Common" else "preset", product="perpetual",
                            options=perpetual_path_options(env), initial_phase=fresh_phase)
        initial_phase = physical["initial_phase"]
        def timed(trial):
            return dict(trial, start_seconds=0., start_step=0, phase_source="evaluator",
                        phase=initial_phase, initial_states=[0])
        clocks=("funding_period","reward_period","tier_period") if env.name=="Common" else ("funding_period",)
        return dict(kind="projection",initial=0,capital=self.capital,fit_pair=self.fit_pair,
                    fit=lambda e,m,p:self.fit_pair(e,m,p)[0],
                    physical=physical,
                    trial=cycle_trial,profile_clock="periodic",profile_options=self.options,
                    periodic=dict(fit=self._fine,initial=0,initial_phase=initial_phase,clock_fields=clocks,
                        roi_cumulant_bounds=self.bounds,
                        relation="Whole cash cycles versus shorter inventory transitions across the same settlement calendar.",
                        intracycle_evidence="Actual residence seconds at each whole-lot position vector, eligible left-limit funding and dated joint cash/price regressions.",
                        trials=[timed(short_trial),timed(full_trial)]))


def inventory_profile_cli(description, evaluate, definitions, *, prepare_jobs=None):
    import json
    import multiprocessing
    import os

    parser = argparse.ArgumentParser(description=description)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument("--common", action="store_true", help="print the three Common headlines")
    commands.add_argument("--profile", action="store_true", help="print the three complete profiles")
    parser.add_argument("--workers", type=int, choices=range(1,9),
                        default=min(8,max(1,int(os.environ.get("DEX_CHECK_WORKERS","4")))))
    args = parser.parse_args()
    names = ("Common",) if args.common else tuple(profile_markets())
    # Fit and interventions run on disjoint market histories. Schedule
    # long fits first and use spare workers for intervention panels.
    tasks = ("headline",) if args.common else ("core", "interventions")
    jobs = [(mode,name,task) for task in tasks for name in names for mode in MODE_NAMES]
    jobs.sort(key=lambda job: job[1] != "Toxic flow")
    if args.workers == 1:
        rows = list(map(evaluate,jobs))
    else:
        for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS",
                    "VECLIB_MAXIMUM_THREADS","BLIS_NUM_THREADS"):
            os.environ[key] = "1"
        # A long fit can distribute its histories before dispatching the
        # individual cases. Reuse one pool, including for Common alone.
        count = args.workers if prepare_jobs else min(len(jobs), args.workers)
        with multiprocessing.get_context("spawn").Pool(count) as pool:
            if prepare_jobs:
                jobs = prepare_jobs(jobs, pool)
            rows = pool.map(evaluate,jobs,chunksize=1)
    if args.common:
        print(json.dumps({mode:value for mode,_,value in rows},allow_nan=False))
    else:
        cells = {m:{} for m in MODE_NAMES}
        for mode,name,value in rows:
            table = cells[mode].setdefault(name, {})
            if table.keys() & value.keys():
                raise ValueError("overlapping profile results")
            table.update(value)
        print(render_profiles(definitions(),cells,{}))


def projected_roi(kernel, horizon, capital, *, initial, options):
    """One-horizon estimate and mark-binning envelope on the fitted phase law.

    Couple each empirical branch to its observed minimum and maximum cash
    at the same destination. Ordered increments give ordered terminal gains.
    The lower path bounds all observed quantiles and signed ES from below.
    Its strict loss probability bounds observed strict loss from above.
    """
    center = roi_horizon(kernel, horizon, capital, initial=initial, **options)
    bounds = kernel.sampled_gain_bounds
    if bounds is None or not np.any(bounds[:, 0] != bounds[:, 1]):
        return center
    if options.get("samples") is not None or options.get("atoms") is not None:
        raise ValueError("supply physical path estimates separately from the sampled-bin envelope")
    outcomes = []
    for gains in bounds.T:
        envelope = AdditiveKernel(kernel.n, kernel.source, kernel.destination, kernel.weight, gains,
                                  kernel.move, block_seconds=kernel.block_seconds,
                                  endpoint_only=True, inventory=kernel.inventory)
        outcomes.append(roi_horizon(envelope, horizon, capital, initial=initial, **options))
    lower, upper = outcomes
    center["observed_cash_bin_envelope"] = {
        "loss_low": upper, "loss_high": lower,
        "quantiles": {p: (lower["quantiles"][p],upper["quantiles"][p]) for p in center["quantiles"]},
        "es05": (lower["es05"], upper["es05"]),
    }
    return center


# Independent path estimates and projected-law checks


def _independent_cash(sample):
    values = np.asarray(sample.wealth if hasattr(sample, "wealth") else sample, dtype=float)
    if values.ndim != 1 or len(values) < 4 or not np.isfinite(values).all():
        raise ValueError("supply at least four finite, independent terminal cash paths")
    return values


def _sample_cumulants(y):
    """Unbiased finite-sample cumulants and first-order influences at the empirical law."""
    n = len(y)
    mean = float(np.mean(y))
    u = y - mean
    scale = float(np.max(abs(u)))
    if scale == 0:
        return np.array([mean, 0., 0., 0.]), np.zeros((n, 4))
    z = u / scale
    r2 = z*z
    m2 = r2.mean()
    m3 = (r2*z).mean()
    m4 = (r2*r2).mean()
    k = np.array([mean, n*m2/(n-1),
                  n*n*m3/((n-1)*(n-2)),
                  n*n*((n+1)*m4-3*(n-1)*m2*m2)/((n-1)*(n-2)*(n-3))])
    k[1:] *= [scale**2, scale**3, scale**4]
    influence = np.column_stack((z, r2-m2, r2*z-m3-3*m2*z,
                                 r2*r2-m4-4*m3*z-6*m2*(r2-m2)))
    influence *= [scale,scale**2,scale**3,scale**4]
    return k,influence


def _binary_kl(x,p):
    if x == p:
        return 0.
    if p == 0. or p == 1.:
        return np.inf
    if x == 0.:
        return -math.log1p(-p)
    if x == 1.:
        return -math.log(p)
    return x*math.log(x/p)+(1-x)*math.log((1-x)/(1-p))


def _prob_interval(count,n,alpha):
    """Binomial Chernoff inversion for an unknown success probability."""
    if count == 0:
        return 0., -math.expm1(math.log(alpha/2)/n)
    if count == n:
        return math.exp(math.log(alpha/2)/n), 1.
    rate = count/n
    critical = math.log(2/alpha)/n
    a,b = 0.,rate
    for _ in range(60):
        mid = (a+b)/2
        if _binary_kl(rate,mid) > critical:
            a = mid
        else:
            b = mid
    lo = a
    a,b = rate,1.
    for _ in range(60):
        mid = (a+b)/2
        if _binary_kl(rate,mid) > critical:
            b = mid
        else:
            a = mid
    return lo,b


def paired_loss_comparisons(gain, alternatives, *, confidence=.95):
    """Fixed-horizon strict-loss advantage on aligned, independently drawn market paths.

    Each column must use identical committed capital and the same path seed per row.
    A positive difference means the alternative lost on more paths.
    """
    y = _independent_cash(gain)
    if not alternatives or not 0 < confidence < 1:
        raise ValueError("supply comparison paths and a confidence level in (0,1)")
    target_loss = y < 0
    alpha_per_count = (1 - confidence) / (2 * len(alternatives))
    results = {}
    for name, values in alternatives.items():
        other = _independent_cash(values)
        if other.shape != y.shape:
            raise ValueError("paired comparisons need the same number of paths")
        other_loss = other < 0
        wins = int(np.count_nonzero(other_loss & ~target_loss))
        losses = int(np.count_nonzero(target_loss & ~other_loss))
        win_lo, win_hi = _prob_interval(wins, len(y), alpha_per_count)
        loss_lo, loss_hi = _prob_interval(losses, len(y), alpha_per_count)
        results[name] = dict(paths=len(y), wins=wins, losses=losses,
                             difference=(wins-losses)/len(y),
                             interval=(win_lo-loss_hi, win_hi-loss_lo))
    return results


def _rank_interval(x,p,alpha):
    """Order-statistic interval for the population lower quantile, allowing atoms."""
    n=len(x)
    critical=math.log(2/alpha)
    def safe(rank):
        return n*_binary_kl(rank/n,p) >= critical
    l,h=0,math.floor(p*n)
    if not safe(0):
        lower=-np.inf
    else:
        while l<h:
            mid=(l+h+1)//2
            if safe(mid):
                l=mid
            else:
                h=mid-1
        # P(Bin(n,p)<k)=P(Bin<=k-1); valid lower is X_(k).
        lower=x[l] if l<n else -np.inf
    l,h=math.ceil(p*n),n
    if not safe(n):
        upper=np.inf
    else:
        while l<h:
            mid=(l+h)//2
            if safe(mid):
                h=mid
            else:
                l=mid+1
        # P(Bin(n,p)>=k) bounds P(X_(k)<Q_p).
        upper=x[max(0,l-1)]
    return float(lower),float(upper)


def _sample_projection(sample):
    fit=fit_convexity(sample)
    if fit["status"] != "identified":
        return fit
    x=np.asarray(sample.price,dtype=float)
    y=np.asarray(sample.wealth,dtype=float)
    center=x.mean()
    sx=x.std()
    z=(x-center)/sx
    design=np.column_stack((np.ones(len(y)),z,z*z))
    coefficient,_,rank,_=np.linalg.lstsq(design,y,rcond=None)
    if rank<3 or len(y)<=3:
        return dict(fit,standard_error=None)
    residual=y-np.einsum("ij,j->i",design,coefficient)
    gram=np.einsum("ij,ik->jk",design,design)
    weighted=design*residual[:,None]
    transform=np.array([[1.,-center/sx,(center/sx)**2],
                        [0.,1/sx,-2*center/sx**2],
                        [0.,0.,2/sx**2]])
    # Sandwich OLS covariance, with independent paths as the sampling unit.
    right=np.linalg.solve(gram.T,transform.T)
    responses=np.einsum("ij,jk->ik",weighted,right)
    se=np.sqrt(np.sum(responses*responses,axis=0)*len(y)/(len(y)-3))
    return dict(fit,standard_error=dict(zip(("intercept","beta","gamma"),map(float,se))))


def sampled_terminal(sample,horizon,capital,*,channels=None,price=None,confidence=.95,
                     initial_description=None, nav_scale=None):
    """Profile actual terminal gains at one horizon. No rescaling to longer horizons.

    Each row is one independently generated full trajectory under the same policy,
    initial law, and horizon. Optionally supply column-name -> path-cash arrays.
    An event stream, rolling overlapping windows, and importance-weighted samples
    do not satisfy this direct-law interface.
    """
    y=_independent_cash(sample)
    n=len(y)
    T=float(horizon)
    C=float(capital)
    if not 0<T<np.inf or not 0<C<np.inf or not 0<confidence<1:
        raise ValueError("positive finite horizon and capital and a confidence level in (0,1) required")
    if price is None and hasattr(sample,"price"):
        price=sample.price
    k,inf=_sample_cumulants(y)
    var=float(k[1])
    sd=math.sqrt(var)
    moment_se=inf.std(axis=0,ddof=1)/math.sqrt(n)
    roi=_empirical_outputs(y,C)
    d=roi["diagnostics"]
    sorted_roi=np.sort(y)/C
    zeros=int(np.sum(y==0))
    down=int(np.sum(y<0))
    alpha=1-confidence
    roi.update(horizon_seconds=T,capital=C,paths=n,mean=k[0]/C,sd=sd/C,
               skew=k[2]/sd**3 if sd else None,
               excess_kurtosis=k[3]/var**2 if var else None,cash_cumulants=k,
               distribution_status="numeric",initial_description=initial_description)
    uncertainty={"mean":float(moment_se[0]/C),"sd":None,"skew":None,"excess_kurtosis":None}
    if sd:
        dsd=inf[:,1]/(2*sd*C)
        dskew=inf[:,2]/sd**3-1.5*roi["skew"]*inf[:,1]/var
        dkurt=inf[:,3]/var**2-2*roi["excess_kurtosis"]*inf[:,1]/var
        for name,v in zip(("sd","skew","excess_kurtosis"),(dsd,dskew,dkurt)):
            uncertainty[name]=float(v.std(ddof=1)/math.sqrt(n))
    d.update(method="independent fixed-horizon terminal paths",confidence=confidence,
             confidence_coverage="pointwise; binomial bounds finite-sample, moment SE asymptotic",
             strict_loss_count=down,nonloss_count=n-down,zero_count=zeros,
             strict_loss_interval=_prob_interval(down,n,alpha),
             quantile_intervals={p:_rank_interval(sorted_roi,p,alpha) for p in roi["quantiles"]},
             moment_standard_errors=uncertainty,cash_cumulant_standard_errors=moment_se,
             tail_se_assumption="finite second, fourth, sixth and eighth moments for successive cumulants",
             es_se_assumption="unique lower-tail threshold in the population variational ES formula",
             no_observed_variation=bool(np.all(y==y[0])))
    if price is not None:
        x=np.asarray(price,dtype=float)
        if x.shape!=y.shape or not np.isfinite(x).all():
            raise ValueError("price must be the aligned reference move for each path")
        roi["convexity"]=_sample_projection(PathSample(y,x,np.zeros(n,dtype=np.intp)))
    if channels is not None:
        if not channels:
            raise ValueError("a supplied channel ledger must be nonempty")
        names=list(channels)
        cash=np.column_stack([np.asarray(channels[name],dtype=float) for name in names])
        if cash.shape!=(n,len(names)) or not np.isfinite(cash).all():
            raise ValueError("channel paths must align with the terminal paths")
        # NAV differences can cancel two large portfolio values. Use their
        # dimensional scale in the reconciliation check, never to round gains
        # or soften the strict loss event. Supply summed gross ledger magnitudes
        # when substantial leverage or segregated accounts exceed funded capital.
        scale = np.broadcast_to(C if nav_scale is None else np.asarray(nav_scale,dtype=float), (n,))
        if np.any(scale < 0) or not np.isfinite(scale).all():
            raise ValueError("nav_scale must be a nonnegative finite amount per path")
        magnitude = np.maximum(scale, np.maximum(np.sum(abs(cash),axis=1), abs(y)))
        residual = abs(cash.sum(axis=1)-y)
        d["largest_ledger_residual_cash"] = float(residual.max())
        if np.any(residual > 128*np.finfo(float).eps*magnitude):
            raise ValueError("terminal channel ledger does not reconcile path by path")
        roi["finite_channel_rate"]={name:{"estimate":float(cash[:,j].mean()/T),
                                          "se":float(cash[:,j].std(ddof=1)/(T*math.sqrt(n)))}
                                    for j,name in enumerate(names)}
    return roi


def sampled_roi_profile(samples_by_day,capital,*,initial_description=None,confidence=.95):
    """Separate one- and thirty-day draws; inputs are keyed by actual day count."""
    if set(samples_by_day)!={1,30}:
        raise ValueError("provide actual independent terminal draws at both day counts")
    return {d:sampled_terminal(samples_by_day[d],d*86400.,capital,confidence=confidence,
                               initial_description=initial_description) for d in (1,30)}


def projected_holdout(kernel,horizon,initial,tilts,sample):
    """Independent external fixed-start sample against a declared projected kernel.

    A miss is evidence to investigate either projection or simulation. This
    function does not reuse fit traces to grant a passing holdout.
    """
    tilts=np.asarray(tilts,dtype=float)
    if tilts.ndim != 1 or not np.isfinite(tilts).all():
        raise ValueError("holdout tilts must be a finite vector")
    tilts = np.unique(tilts[tilts != 0])
    if len(tilts) < 4 or not (tilts[0] < 0 < tilts[-1]):
        raise ValueError("use at least four distinct nonzero wealth tilts spanning both signs")
    if not isinstance(initial,(int,np.integer)) or not 0<=initial<kernel.n:
        raise ValueError("a holdout starts in a declared single phase")
    y=_independent_cash(sample)
    checks=[_mean_check("finite wealth",y,kernel.finite_mean(horizon,initial))]
    for t in tilts:
        checks.append(_mgf_check(f"MGF({t:g})",t*y,kernel.finite(horizon,t,initial=initial,log=True)))
    return {"passed":all(c.passed for c in checks),"checks":checks,"paths":len(y),
            "horizon_seconds":horizon,"initial_phase":initial}


def _rate_triplet(times,f,if_matrix):
    """Successive finite-time slope estimates and paired uncertainty of their difference."""
    dt=np.diff(times)
    rates=np.diff(f,axis=0)/dt
    linear=np.diff(if_matrix,axis=1)/dt
    n=len(linear)
    se=linear.std(axis=0,ddof=1)/math.sqrt(n)
    diff=float(rates[1]-rates[0])
    drift_se=float((linear[:,1]-linear[:,0]).std(ddof=1)/math.sqrt(n))
    rounding=96*np.finfo(float).eps*max(1.,float(np.max(abs(f)/times)))
    return {"previous":float(rates[0]),"estimate":float(rates[1]),"se":float(se[1]),
            "previous_se":float(se[0]),"horizon_change":diff,"horizon_change_se":drift_se,
            "conditional_band":float(3*se[1]+abs(diff)+3*drift_se+rounding),
            "horizon_consistent":abs(diff)<=3*drift_se+rounding}


def _weighted_log_moment(log_value):
    if np.isnan(log_value).any() or np.isposinf(log_value).any():
        raise ValueError("importance log weight exceeded numeric range")
    maximum=log_value.max()
    if not np.isfinite(maximum):
        raise ValueError("at least one nonzero finite likelihood contribution is required")
    z=np.exp(log_value-maximum)
    average=z.mean()
    influence=z/average-1.
    relative_se=float(influence.std(ddof=1)/math.sqrt(len(z)))
    return (float(maximum+math.log(average)),influence,
            {"effective_paths":float(z.sum()**2/np.sum(z*z)),"maximum_weight_share":float(z.max()/z.sum()),
             "relative_se":relative_se,"leading_log_bias":-.5*relative_se**2})


def _feasible_convex_bands(x,low,high):
    # The greatest convex minorant of the upper endpoints is piecewise linear.
    hull=[]
    for j in range(len(x)):
        while len(hull)>=2:
            a,b=hull[-2:]
            if (high[b]-high[a])/(x[b]-x[a]) < (high[j]-high[b])/(x[j]-x[b]):
                break
            hull.pop()
        hull.append(j)
    slack=48*np.finfo(float).eps*max(1.,np.max(abs(high)),np.max(abs(low)))
    return bool(np.all(low<=np.interp(x,x[hull],high[hull])+slack))


def _convex_loss_bounds(tilts,rates,band):
    """Grid bound on -min SCGF, conditional on the supplied rate bands and convexity."""
    x=np.asarray(tilts); v=np.asarray(rates); err=np.asarray(band)
    low,high=v-err,v+err
    if len(x)<4 or not high[1]<low[0] or not low[-1]>high[-2]:
        return None
    lower_envelope=np.inf
    for j in range(len(x)-1):
        u,vv=x[j],x[j+1]
        lines=[]
        if j>=1:
            m=(low[j]-high[j-1])/(x[j]-x[j-1])
            lines.append((m,low[j]-m*u))
        if j+2<len(x):
            m=(high[j+2]-low[j+1])/(x[j+2]-x[j+1])
            lines.append((m,low[j+1]-m*vv))
        candidates=[u,vv]
        if len(lines)==2 and lines[0][0]!=lines[1][0]:
            cross=(lines[1][1]-lines[0][1])/(lines[0][0]-lines[1][0])
            if u<cross<vv:
                candidates.append(cross)
        segment=min(max(m*t+b for m,b in lines) for t in candidates)
        lower_envelope=min(lower_envelope,segment)
    bounds=max(0.,-float(np.min(high))),max(0.,-float(lower_envelope))
    return bounds if bounds[0]<=bounds[1] else None


def _standard_rates(rates, rate_influence):
    """Delta uncertainty for Sharpe, signed skew time and kurtosis time."""
    mu,v,t,k=[r["estimate"] for r in rates]
    out={}
    if not rates[1]["resolved"] or v<=rates[1]["conditional_band"]:
        return {name:{"estimate":None,"resolved":False,"reason":"positive variance unresolved"}
                for name in ("sharpe","signed_skew_time","kurtosis_time")}
    c=np.array([mu,v,t,k])
    for name,needed,grad,f in (
        ("sharpe",(0,1),np.array([1/math.sqrt(v),-.5*mu/v**1.5,0,0]),
         lambda a:a[0]/math.sqrt(a[1])),
        ("signed_skew_time",(1,2),np.array([0,-3*t*abs(t)/v**4,2*abs(t)/v**3,0]),
         lambda a:a[2]*abs(a[2])/a[1]**3),
        ("kurtosis_time",(1,3),np.array([0,-2*k/v**3,0,1/v**2]),lambda a:a[3]/a[1]**2)):
        val=float(f(c))
        linear=np.einsum("ij,j->i",rate_influence,grad)
        se=float(linear.std(ddof=1)/math.sqrt(len(rate_influence)))
        # Map the rectangle of component bands directly; this still works when
        # the derivative of c3*abs(c3) vanishes at zero.
        endpoints=[(c[j]-rates[j]["conditional_band"],c[j]+rates[j]["conditional_band"]) for j in needed]
        corners=[]
        for first in endpoints[0]:
            for second in endpoints[1]:
                trial=c.copy()
                trial[list(needed)]=[first,second]
                corners.append(float(f(trial)))
        interval=(min(corners),max(corners))
        out[name]={"estimate":val,"se":se,"conditional_grid_range":interval,
                   "resolved":all(rates[j]["resolved"] for j in needed),
                   "sign_resolved":bool(all(rates[j]["resolved"] for j in needed)
                                        and (interval[0]>0 or interval[1]<0))}
    return out


def validate_block_rates(horizons,wealth,tilts,*,tilted_samples=None,
                         relative_precision=.15,eighth_moment_verified=False,
                         verified_moment_order=0,second_exponential_moments_verified=False):
    """Evaluate finite-size slopes of cumulants and log MGFs on T, 2T and 4T.

    wealth[r,j] is the cumulative gain at horizon j of independent path replica r.
    Endpoints in a row may be dependent. A per-tilt override has keys wealth and
    log_likelihood with arrays of that same form and optional density_verified
    and second_moment_verified booleans. log_likelihood is the exact log dP/dQ,
    including the initial distribution. Rows may come from a distinct proposal
    and use their own path count. Weights never self-normalize an original MGF.
    """
    if not isinstance(verified_moment_order,(int,np.integer)) or verified_moment_order<0:
        raise ValueError("verified_moment_order must be a nonnegative integer")
    verified_order=max(int(verified_moment_order),8 if eighth_moment_verified else 0)
    times=np.asarray(horizons,dtype=float)
    y=np.asarray(wealth,dtype=float)
    grid=np.asarray(tilts,dtype=float)
    if (times.shape!=(3,) or times[0]<=0 or not np.isfinite(times).all() or
            not np.allclose(times/times[0],[1,2,4],rtol=2e-13,atol=0)):
        raise ValueError("provide consecutive finite-size checks at T, 2T, 4T")
    if y.ndim!=2 or y.shape[1]!=3 or y.shape[0]<4 or not np.isfinite(y).all():
        raise ValueError("wealth must be a finite matrix of independent rows at the three horizons")
    if not (0<relative_precision<1) or not np.isfinite(grid).all() or grid.ndim!=1 or len(grid)!=len(set(grid)):
        raise ValueError("provide distinct finite tilts and a relative-SE target in (0,1)")
    grid=np.unique(np.r_[grid,0.])
    weighted={} if tilted_samples is None else tilted_samples
    if any(t not in grid for t in weighted):
        raise ValueError("importance data must correspond to a supplied tilt")
    finite=np.empty((3,4))
    influences=[]
    for j in range(3):
        finite[j],g=_sample_cumulants(y[:,j])
        influences.append(g)
    cumulants=[]
    rate_influence=(influences[2]-influences[1])/(times[2]-times[1])
    for j in range(4):
        v=np.column_stack([g[:,j] for g in influences])
        rate=_rate_triplet(times,finite[:,j],v)
        rate["resolved"]=bool(verified_order>=2*j+2 and rate["horizon_consistent"]
                              and np.any(v!=0))
        rate["sign_resolved"]=bool(rate["resolved"] and abs(rate["estimate"])>rate["conditional_band"])
        rate["required_moment_order"]=2*j+2
        cumulants.append(rate)
    rows={}
    for t in grid:
        if t==0.:
            rows[t]={"estimate":0.,"se":0.,"horizon_change":0.,"horizon_change_se":0.,
                     "horizon_consistent":True,"resolved":True,"conditional_band":0.}
            continue
        override=weighted.get(t)
        if override is None:
            yy=y
            lr=None
            certified=second_exponential_moments_verified
        else:
            yy=np.asarray(override["wealth"],dtype=float)
            lr=np.asarray(override["log_likelihood"],dtype=float)
            if (yy.ndim!=2 or yy.shape[1]!=3 or len(yy)<4 or yy.shape!=lr.shape
                    or not np.isfinite(yy).all() or np.isnan(lr).any() or np.isposinf(lr).any()):
                raise ValueError("invalid importance paths or log dP/dQ")
            certified=bool(override.get("density_verified",False) and override.get("second_moment_verified",False))
        with np.errstate(over="ignore",invalid="ignore"):
            cash_tilt=t*yy
            z=cash_tilt if lr is None else cash_tilt+lr
        invalid=not np.isfinite(cash_tilt).all()
        if lr is not None:
            invalid=invalid or not np.isfinite(z[np.isfinite(lr)]).all()
        if invalid or np.any(~np.isfinite(z).any(axis=0)):
            rows[t]={"tilt":float(t),"resolved":False,"estimate":None,"se":None,
                     "horizon_consistent":False,"conditional_band":None,
                     "required_moments_verified":bool(certified),"precision_met":False,
                     "reason":"numerical log overflow" if invalid else "zero observed likelihood mass at an endpoint"}
            continue
        per=[_weighted_log_moment(z[:,j]) for j in range(3)]
        logs=np.array([v[0] for v in per])
        IF=np.column_stack([v[1] for v in per])
        row=_rate_triplet(times,logs,IF)
        diagnostics=[v[2] for v in per]
        precision=max(v["relative_se"] for v in diagnostics)<=relative_precision
        row.update(tilt=float(t),log_moments=logs,weight_diagnostics=diagnostics,
                   horizon_seconds=times,importance_sampled=override is not None,
                   required_moments_verified=certified,precision_met=precision,
                   resolved=bool(certified and precision and row["horizon_consistent"]))
        rows[t]=row
    negatives=[t for t in grid if t<=0 and rows[t]["resolved"]]
    bounds=None
    x=np.array(negatives)
    values=np.array([rows[t]["estimate"] for t in negatives])
    errors=np.array([rows[t]["conditional_band"] for t in negatives])
    feasible=_feasible_convex_bands(x,values-errors,values+errors)
    if feasible and len(negatives)>=4:
        bounds=_convex_loss_bounds(negatives,[rows[t]["estimate"] for t in negatives],
                                   [rows[t]["conditional_band"] for t in negatives])
    inside=[-t for t in negatives if t<0 and rows[t]["estimate"]+rows[t]["conditional_band"]<0]
    outside=[-t for t in negatives if t<0 and rows[t]["estimate"]-rows[t]["conditional_band"]>0]
    root=None
    if feasible and inside and outside:
        rlo=max(inside)
        rhi=min((r for r in outside if r>rlo),default=None)
        if rhi is not None:
            root=(float(rlo),float(rhi))
    edge=cumulants[0]
    positive=bool(edge["sign_resolved"] and edge["estimate"]>0)
    down=[]
    for j,T in enumerate(times):
        n=len(y)
        hits=int(np.sum(y[:,j]<0))
        l,h=_prob_interval(hits,n,.05)
        down.append({"horizon_seconds":float(T),"losses":hits,"paths":n,
                     "finite_loss_rate_estimate":-math.log(hits/n)/T if hits else None,
                     "finite_loss_rate_interval":(-math.log(h)/T,-math.log(l)/T if l else np.inf)})
    return {"cumulant_rates":cumulants,"finite_cumulants":finite,"tilted_rates":rows,
            "standardized_rates":_standard_rates(cumulants,rate_influence),
            "rate_covariance":np.cov(rate_influence,rowvar=False,ddof=1)/len(y),
            "convex_grid_feasible":feasible,
            "positive_drift_resolved":positive,
            "terminal_loss_rate_grid_range":bounds if positive else None,
            "drawdown_root_grid_range":root if positive else None,
            "direct_finite_loss_rates":down,"verified_moment_order":verified_order,
            "status":"finite-horizon numerical validation; asymptotic agreement remains conditional",
            "conditions":"fixed policy, appropriate stationary/mixing law, repeated negative growth, "
                         "and a finite Cramer root for first passage; separate projection holdout required"}


# Policy profiles, interventions and Markdown tables


def fixed_horizon_tail(kernel):
    """Tail order on each side at a strictly positive horizon in a recurrent class."""
    kernel._unique_class()
    diffusion = bool(np.any(kernel.cov[:,0,0]>0))
    if kernel.block_seconds is not None:
        kind = "Gaussian" if diffusion else "bounded"
        reason = "finite sequence of bounded rewards; conditional gain is Gaussian" if diffusion else "finite branch support at fixed horizon"
        return {"lower":kind, "upper":kind, "basis":reason}
    if _normal_law(kernel):
        kind = "Gaussian" if diffusion else "bounded"
        return {"lower":kind,"upper":kind,"basis":"state-independent marginal wealth law"}

    def jump_cycle(direction):
        # Super-source at distance 0 reaches every vertex. A strict n-th
        # relaxation implies a negative cycle in the signed jump costs.
        distance = np.zeros(kernel.n)
        cost = direction*kernel.gain
        for _ in range(kernel.n):
            candidate = distance.copy()
            np.minimum.at(candidate,kernel.destination,distance[kernel.source]+cost)
            if np.array_equal(candidate,distance):
                return False
            improvement = float(np.max(distance-candidate))
            distance = candidate
        scale = max(np.max(abs(distance),initial=0.),np.max(abs(cost),initial=0.))
        return None if improvement <= 16*kernel.n*np.finfo(float).eps*scale else True

    def classify(cycle):
        if cycle is None:
            return "unresolved near a zero-gain cycle"
        if cycle:
            return "exponential (bounded compound jumps)"
        return "Gaussian" if diffusion else "bounded"
    return {"lower":classify(jump_cycle(1)), "upper":classify(jump_cycle(-1)),
            "basis":"fixed-horizon Brownian exposure and repeatable signed jump cycles"}


def policy_profile(kernel, decision_seconds, capital, *, initial=0, roi_options=None,
                   inventory_extrema=None, calendar_inventory=None, tail=None, convexity_at=None,
                   catalogue_only=False):
    """Evaluate a fixed finite kernel. Physical interventions are separate runs.

    inventory_extrema can supply actual intra-block exposure limits when a
    block includes intermediate fills invisible at its boundaries. A
    calendar_inventory mapping supplies their time-weighted probability law.
    The relaxation time still describes the declared phase chain. catalogue_only
    returns the five-element catalogue headline. Periodic laws then require
    only one-day moments and the operating rates.
    """
    if not isfinite(capital) or capital<=0 or not isfinite(decision_seconds) or decision_seconds<=0:
        raise ValueError("positive capital and decision interval required")
    periodic = isinstance(kernel, PeriodicKernel)
    sampled = (any(k.endpoint_only for k in kernel.kernels.values()) if periodic else kernel.endpoint_only)
    if sampled and tail is None:
        raise ValueError("classify the physical payoff tails separately from sampled finite marks")
    if periodic:
        if tail is None or convexity_at is None:
            raise ValueError("supply the physical tail classification and dated convexity fits")
        stats = kernel.operating_statistics(initial)
        c1,c2,c3,c4 = stats["cumulants"]
        channels = stats["channels"]
        inventory = stats["inventory"]
        tails = _cash_exponents(c1,c2,stats["absolute_rate"],kernel.n,stats["spectral_rate"])
        if len(stats["cycle_classes"]) > 1:
            stationary = _cash_exponents(c1,c2,stats["absolute_rate"],kernel.n,
                                          lambda tilt: stats["cycle_rates"](tilt)[-1])
            tails["stationary_drawdown_rate"] = stationary["drawdown_rate"]
            tails["status"] += " (initial buffer, ordered cyclic components)"
        if not sampled and kernel._fixed_cycle is not None:
            if kernel._fixed_cycle:
                exponent = 0. if kernel._fixed_cycle < 0 else np.inf
                tails = dict(loss_rate=exponent, drawdown_rate=exponent, status="fixed gain per cycle")
            else:
                # At zero net gain, losses may depend on the terminal phase.
                flat = all(k._fixed_step == 0 for k in kernel.kernels.values())
                tails = dict(loss_rate=np.inf if flat else None, drawdown_rate=np.inf,
                             status="fixed zero cycle gain" if flat else "terminal phase determines loss")
        if sampled:
            tails["status"] += " (periodic projection; phase and tail sampling uncertainty)"
    else:
        starting_law = _start(kernel, initial)
        state_ids, kernel = kernel._reachable_kernel(np.flatnonzero(starting_law))
        initial = starting_law[state_ids]
        recurrent_ids, recurrent = kernel.long_run_class()
        c1,c2,c3,c4 = recurrent.cumulants()
        channels = recurrent.mean_channels()
        inventory = recurrent.inventory_stats()
        inventory["state_ids"] = state_ids[recurrent_ids]
        inventory["bound"] = np.max(abs(kernel.inventory), axis=0)
        tails = recurrent.exponents()
        if len(recurrent_ids) != kernel.n and tails["status"] == "monotone":
            prefix = ~np.isin(kernel.source, recurrent_ids)
            cash = kernel._block_cash[prefix]
            if np.any(cash < 0) or np.any(kernel.cov[kernel.source[prefix], 0, 0] > 0):
                # A one-off negative mark followed by zero gains can keep the
                # terminal book down even though the recurrent gains are nonnegative.
                tails.update(loss_rate=None, status="initial loss can persist on a zero-gain path; "
                                                    "strict terminal rate needs a boundary analysis")
        if tails["loss_rate"] is None and tails["drawdown_rate"] == np.inf:
            redraw = kernel._paid_redraw()
            if redraw is not None:
                h, row = redraw
                least = min(g for _, g in row)
                if least > 0:
                    tails.update(loss_rate=np.inf, status="eventually positive after bounded revaluation")
                elif least == 0:
                    # Before the last draw, loss permits only a bounded number
                    # of strictly positive payments. All zero draws suffice.
                    p0 = sum(p for (_, g), p in row.items() if g == 0)
                    possible = min(h[j]+g for j, g in row) < max(h[i] for i in np.flatnonzero(initial))
                    loss = np.inf
                    if possible:
                        log_mass = math.log1p(float(p0-1)) if p0 > Fraction(1, 2) else log(float(p0))
                        loss = -log_mass/kernel.block_seconds if p0 < 1 else 0.
                    tails.update(loss_rate=loss, status="bounded endpoint revaluation")
        if kernel.endpoint_only:
            if tails["loss_rate"] is not None and np.isinf(tails["loss_rate"]):
                tails["loss_rate"] = None
            if tails["drawdown_rate"] is not None and np.isinf(tails["drawdown_rate"]):
                tails["drawdown_rate"] = None
            tails["status"] += " (sampled grid; unobserved tail events require independent evidence)"
        if tail is None and kernel is not recurrent:
            # All block rewards have finite support or Gaussian noise. Include
            # possible initial exposure in the sufficiently-long-horizon tail class.
            kind = "Gaussian" if np.any(kernel.cov[:,0,0] > 0) else "bounded"
            tail = {"lower": kind, "upper": kind, "basis": "reachable block paths including initial prefix"}
        tail = tail or fixed_horizon_tail(recurrent)
    if (tail or {}).get("constant_wealth_path") is True:
        # A physical all-times proof rules out both terminal losses and
        # intrablock breaches. A constant empirical endpoint alone cannot.
        if not str(tail.get("basis", "")).strip():
            raise ValueError("state the physical constant-wealth invariant")
        steps = kernel.kernels.values() if periodic else (kernel,)
        if not all(step.zero_cash_increments() for step in steps):
            raise ValueError("constant-wealth claim conflicts with the priced increments")
        tails = dict(loss_rate=np.inf, drawdown_rate=np.inf,
                     status="constant wealth on every physical path")
    if not np.isclose(sum(channels.values()),c1,rtol=1e-9,
                      atol=128*np.finfo(float).eps*sum(abs(x) for x in channels.values())):
        raise ArithmeticError("cash channels do not reconcile to net edge")
    if c2 < 0:
        raise ArithmeticError("negative asymptotic variance; check grid and kernel conditioning")
    positive_variance = c2>0.
    if inventory_extrema is not None:
        allowed = np.asarray(inventory_extrema,dtype=float)
        if np.any(allowed<inventory["bound"]):
            raise ValueError("intraperiod bound is below a reachable endpoint bound")
        inventory["bound"] = allowed
    if calendar_inventory is not None:
        positions = np.asarray(list(calendar_inventory), dtype=float)
        mass = np.asarray(list(calendar_inventory.values()), dtype=float)
        if (mass.size == 0 or mass.shape != (len(positions),)
                or positions.shape[1:] != kernel.inventory.shape[1:]
                or not np.all(np.isfinite(positions)) or not np.all(np.isfinite(mass))
                or np.any(mass < 0) or abs(math.fsum(mass)-1.) > 1.e-10
                or np.any(abs(positions) > inventory["bound"])):
            raise ValueError("calendar inventory must be a probability law within the position bounds")
        inventory["calendar_marginal"] = {
            tuple(np.atleast_1d(q)): p for q, p in zip(positions, mass) if p > 0.
        }
        inventory["rms"] = np.sqrt(_checked_product(mass, positions**2))
    ratios = dict(sharpe=c1/sqrt(c2) if positive_variance else None,
                  skew_time=np.sign(c3)*c3*c3/c2**3 if positive_variance else None,
                  kurtosis_time=c4/c2**2 if positive_variance else None)
    if catalogue_only and periodic:
        day = periodic_roi(kernel, 86400., capital, initial=initial, moments_only=True,
                           **(roi_options or {}).get(1, {}))
        return catalogue_headline(dict(ratios, tails=tails, capital=capital, roi={1:day}))
    roi = {}
    for days in (1,30):
        options = (roi_options or {}).get(days,{})
        if periodic:
            roi[days] = periodic_roi(kernel,86400*days,capital,initial=initial,**options)
        else:
            roi[days] = projected_roi(kernel,86400*days,capital,initial=initial,options=options)
    if convexity_at is None:
        convexity = convexity_profile(recurrent, decision_seconds, "stationary")
    else:
        horizons = {"decision": decision_seconds, "relaxation": inventory["relaxation_seconds"]}
        convexity = {name: convexity_at(duration) if 0 < duration < np.inf
                     else {"status": "unavailable", "reason": "no positive finite relaxation horizon"}
                     for name, duration in horizons.items()}
    profile = dict(edge=c1, channels=channels, variance=c2, **ratios, tails=tails,
                   tail_class=tail, convexity=convexity, inventory=inventory, capital=capital, roi=roi)
    return catalogue_headline(profile) if catalogue_only else profile


def local_sensitivity(edge_at, value, step, *, lower=-np.inf, upper=np.inf):
    """Dimensional slopes and elasticity at two resolutions, retaining kinks."""
    if not np.isfinite([value,step]).all() or step<=0 or not lower<=value<=upper:
        raise ValueError("invalid operating point or perturbation")
    mu = edge_at(value)
    estimates = []
    for delta in (step,step/2):
        left_x = max(lower,value-delta)
        right_x = min(upper,value+delta)
        left = (mu-edge_at(left_x))/(value-left_x) if left_x<value else None
        right = (edge_at(right_x)-mu)/(right_x-value) if right_x>value else None
        if left is None and right is None:
            raise ValueError("isolated parameter value has no finite-difference neighborhood")
        if left is not None and right is not None:
            # Three-point first derivative on a possibly asymmetric grid.
            slope = (left*(right_x-value)+right*(value-left_x))/(right_x-left_x)
        else:
            slope = right if left is None else left
        estimates.append(dict(step=delta,left=left,right=right,slope=slope,
                              elasticity=value*slope/mu if mu!=0 and value!=0 else None))
    return dict(value=value,edge=mu,estimates=estimates)


def paid_jump_break(grid, target, step=1):
    """Interpolate a target one-lot loss between payable whole-tick moves.

    The ledger posts the binary price change times the lot. The target is
    exact in tick-lots. Return None if the enclosing payments are unresolved.
    """
    if not _integer(step) or step <= 0 or target < 0:
        raise ValueError("use a nonnegative loss and a positive whole-tick step")
    target = Fraction(target)
    tick = _band_number(grid.tick)
    unit = tick*_band_number(grid.lot)
    center = round(target/step)*step
    # On a distinguishable grid the adjacent moves bracket the target.
    # Check this using actual postings before interpolating.
    points = []
    for n in range(max(0, center-step), center+step+1, step):
        try:
            move = float(n*tick)
        except OverflowError:
            return None
        charge = move*grid.lot
        if not isfinite(charge) or _band_number(move) != n*tick:
            return None
        points.append((n, Fraction(float(charge))/unit))
    for (lo, left), (hi, right) in zip(points, points[1:]):
        if left >= right:
            return None
    for (lo, left), (hi, right) in zip(points, points[1:]):
        if left <= target <= right:
            return lo+step*(target-left)/(right-left)
    return None


def edge_boundaries(edge_at, grid, *, continuous, xtol):
    """Return zero values and strict sign-change brackets on the supplied grid.

    The caller supplies a monotonicity/shape argument to extend these results
    between sampled cells. A discrete jump is bracketed and never called a root.
    """
    x = np.asarray(grid,dtype=float)
    if x.ndim!=1 or len(x)<2 or not np.isfinite(x).all() or np.any(np.diff(x)<=0) or xtol<=0:
        raise ValueError("expected an increasing finite grid and positive bracket tolerance")
    y = np.array([edge_at(v) for v in x],dtype=float)
    if not np.isfinite(y).all():
        raise ValueError("nonfinite edge during boundary search")
    crossings = []
    for i in np.flatnonzero(np.sign(y[:-1])*np.sign(y[1:])<0):
        left,right,fl,fr = x[i],x[i+1],y[i],y[i+1]
        if continuous:
            while right-left>xtol:
                mid = (left+right)/2
                if mid==left or mid==right:
                    break
                fm = edge_at(mid)
                if not np.isfinite(fm):
                    raise ValueError("nonfinite edge inside boundary bracket")
                if fm==0.:
                    left=right=mid
                    fl=fr=0.
                    break
                if np.sign(fm)==np.sign(fl):
                    left,fl = mid,fm
                else:
                    right,fr = mid,fm
        crossings.append((float(left),float(right),float(fl),float(fr)))
    return dict(grid=x,edge=y,zeros=x[y==0],crossings=crossings,continuous=continuous)


def lot_capacity(edge_at_lots, lots, lot_size):
    """Return discrete marginal edges, local maxima, and the best feasible size."""
    n = np.array(lots)
    if n.ndim!=1 or len(n)<2 or n.dtype.kind not in 'iu' or n.min()<0 or np.any(np.diff(n.astype(float))!=1):
        raise ValueError("capacity needs every consecutive feasible lot count in the declared interval")
    if not isfinite(lot_size) or lot_size<=0:
        raise ValueError("lot size must be positive")
    y = np.array([edge_at_lots(int(v)) for v in n],dtype=float)
    if not np.isfinite(y).all():
        raise ValueError("nonfinite edge on size grid")
    gains = np.diff(y)/lot_size
    maxima = n[1:-1][(gains[:-1]>0)&(gains[1:]<=0)]
    return dict(lots=n,edge=y,marginal=gains,interior_peaks=maxima,
                maximizers=n[y==np.max(y)],above_upper_bound="unsearched")


def time_decisions(decide, inputs, repeats=16):
    """Measure the caller's full decision path on prespecified states; no matching simulator."""
    cases = tuple(inputs)
    if not cases or repeats<1:
        raise ValueError("provide at least one decision state and repetition")
    for arg in cases:
        decide(arg)
    times = np.empty(repeats*len(cases),dtype=np.int64)
    i=0
    for _ in range(repeats):
        for arg in cases:
            start = time.perf_counter_ns()
            decide(arg)
            times[i] = time.perf_counter_ns()-start
            i+=1
    return dict(calls=len(times),median_ms=float(np.median(times))*1e-6,
                p99_ms=float(np.quantile(times,.99))*1e-6,max_ms=int(times.max())*1e-6)


PROFILE_METRICS = (
    "Edge rate", "Sources of edge", "Variance rate", "Sharpe rate", "Signed skew time",
    "Kurtosis time", "Terminal loss exponent", "Drawdown exponent", "Tail class",
    "Decision-horizon convexity", "Relaxation-horizon convexity", "Inventory", "Capital",
    "One-day ROI", "Thirty-day ROI", "Capacity", "Volatility sensitivity",
    "Toxicity sensitivity", "Flow sensitivity", "Fee sensitivity", "Interval sensitivity",
    "Latency class", "Time per event", "Memory", "Offline cost",
)
MODE_NAMES = ("maker","taker","mixed")


def number(value):
    if isinstance(value, np.ndarray) and value.ndim == 0:
        value = value.item()
    if value is None:
        return "undefined"
    if np.isscalar(value):
        if isinstance(value,str):
            return value
        if np.isnan(value):
            raise ValueError("NaN in report; name the undefined quantity and reason")
        if value == 0:
            return "0"
        return f"{value:.8g}"
    return "("+", ".join(number(x) for x in value)+")"


def roi_cell(r):
    p = r["loss_probability"]
    diagnostic = r.get("diagnostics", {})
    tail = diagnostic.get("loss_tail", {})
    loss = "bounded" if p is None and "log_rare_side_bounds" in tail else number(p)
    if p is not None:
        # A one-sided strict-loss estimate can lag the central quantiles on
        # coarse grids. Compare at display precision so a rounded tie is safe.
        reported = float(loss)
        for level, value in r["quantiles"].items():
            if (reported < level and value < 0) or (reported > level and value >= 0):
                raise ArithmeticError(
                    f"strict loss {loss} conflicts with quantile {level} = {value}. "
                    "Refine the terminal distribution before reporting it.")
    if p is not None and r.get("log_loss_probability") is not None:
        if p == 0 and np.isfinite(r["log_loss_probability"]):
            loss = f"exp({number(r['log_loss_probability'])})"
        elif loss == "1":
            log_nonloss = r.get("log_nonloss_probability")
            if tail.get("rare_side") == "nonloss":
                log_nonloss = tail.get("log_rare_side_probability", log_nonloss)
            if log_nonloss is None and 0 < p < 1:
                log_nonloss = math.log1p(-p)
            if log_nonloss is not None and np.isfinite(log_nonloss):
                loss = f"1 − exp({number(log_nonloss)})"
    if r.get("loss_status") == "leading order":
        loss += " (leading order)"
    if "log_rare_side_bounds" in tail:
        loss += f", log {tail['rare_side']} bounds {number(tail['log_rare_side_bounds'])}"
    elif "strict_loss_bounds" in diagnostic:
        loss += f", bounds {number(diagnostic['strict_loss_bounds'])}"
    if diagnostic.get("zero_observed_loss_upper_95") is not None:
        loss = "0 observed, 95% upper bound " + number(diagnostic["zero_observed_loss_upper_95"])
    quant = ", ".join(number(v) for v in r["quantiles"].values())
    output = (f"mean {number(r['mean'])}, SD {number(r['sd'])}, skew {number(r['skew'])}, "
              f"excess {number(r['excess_kurtosis'])}, loss {loss}, "
              f"Q01/05/50/95/99 ({quant}), ES05 {number(r['es05'])}")
    if "quantile_bounds_roi" in diagnostic:
        bounds = diagnostic["quantile_bounds_roi"]
        # A common absolute radius keeps all five enclosures visible in one cell.
        radius = max(max(abs(lo - r["quantiles"][p]), abs(hi - r["quantiles"][p]))
                     for p, (lo, hi) in bounds.items())
        output += f", quantile error ≤ {number(radius)}, ES bounds {number(diagnostic['es05_bounds_roi'])}"
    elif "converged" in diagnostic:
        dq = diagnostic["quantile_grid_change_roi"]
        de = diagnostic["es05_grid_change_roi"]
        status = "converged" if diagnostic["converged"] else "at grid limit"
        output += f", {status}, last refinement ΔQ/ΔES {number((dq, de))}"
    elif "paths" in diagnostic:
        output += (f", {diagnostic['paths']} paths, loss/ES standard errors "
                   f"{number((diagnostic['loss_standard_error'], diagnostic['es05_standard_error']))}")
    if "observed_cash_bin_envelope" in r:
        band = r["observed_cash_bin_envelope"]
        endpoints = []
        for name in ("loss_low", "loss_high"):
            result = band[name]
            log_p = result.get("log_loss_probability")
            endpoints.append(f"exp({number(log_p)})" if result["loss_probability"] == 0 and
                             log_p is not None and isfinite(log_p) else number(result["loss_probability"]))
        output += f", observed-bin loss envelope ({', '.join(endpoints)}), ES envelope {number(band['es05'])}"
    return output


def convexity_cell(result):
    if "gamma" not in result:
        return result.get("reason","unidentified")
    return f"beta {number(result['beta'])}, gamma {number(result['gamma'])}"


def core_cells(kernel, profile):
    """Stable numeric fields. Strategy-specific sweeps and operation counts follow these."""
    inventory = profile["inventory"]
    masses = {}
    for q, prob in zip(kernel.inventory[inventory["state_ids"]], inventory["stationary"]):
        key = tuple(np.atleast_1d(q).tolist())
        masses[key] = masses.get(key,0.)+prob
    inventory_clock = ""
    if "calendar_marginal" in inventory:
        masses = inventory["calendar_marginal"]
        inventory_clock = " (calendar time; relaxation on phase clock)"
    marginal = ", ".join(f"{number(q[0] if len(q)==1 else q)}={number(p)}"
                         for q,p in sorted(masses.items()))
    tails = profile["tails"]
    cls = profile["tail_class"]
    return {
        "Edge rate":number(profile["edge"]),
        "Sources of edge":", ".join(f"{name} {number(value)}" for name,value in profile["channels"].items()),
        "Variance rate":number(profile["variance"]), "Sharpe rate":number(profile["sharpe"]),
        "Signed skew time":number(profile["skew_time"]), "Kurtosis time":number(profile["kurtosis_time"]),
        "Terminal loss exponent":number(tails["loss_rate"])+f" ({tails['status']})",
        "Drawdown exponent":number(tails["drawdown_rate"])+f" ({tails['status']})",
        "Tail class":f"lower {cls['lower']}, upper {cls['upper']}",
        "Decision-horizon convexity":convexity_cell(profile["convexity"]["decision"]),
        "Relaxation-horizon convexity":convexity_cell(profile["convexity"]["relaxation"]),
        "Inventory":f"RMS {number(inventory['rms'])}, bound {number(inventory['bound'])}, relaxation "
                    f"{number(inventory['relaxation_seconds'])} s, law {marginal}{inventory_clock}",
        "Capital":number(profile["capital"]),
        "One-day ROI":roi_cell(profile["roi"][1]),"Thirty-day ROI":roi_cell(profile["roi"][30]),
    }


def markdown_cell(text):
    return str(text).replace("|",r"\|").replace("\n","<br>")


def render_profiles(definitions, evaluations, unavailable, *, additional_markets=None):
    """Produce a table per mode from the algorithm's symbolic rows and computed results.

    definitions[mode][metric] is (expression, scaling, status). Each evaluated
    value map covers all PROFILE_METRICS. unavailable maps excluded presets to
    the feature/admissibility reason and is shared across modes.
    """
    names = list(profile_markets(additional_markets))
    if set(evaluations)!=set(MODE_NAMES) or set(definitions)!=set(MODE_NAMES):
        raise ValueError("all three modes are required")
    if not set(unavailable)<=set(names) or "Common" in unavailable:
        raise ValueError("invalid exclusion or missing Common comparison")
    result=["<!-- profile:begin -->"]
    for mode in MODE_NAMES:
        values=evaluations[mode]
        if set(values)!=set(names)-set(unavailable):
            raise ValueError(f"{mode}: missing or extra preset")
        if set(definitions[mode])!=set(PROFILE_METRICS):
            raise ValueError(f"{mode}: incomplete symbolic metric rows")
        for label,row in values.items():
            if set(row)!=set(PROFILE_METRICS):
                raise ValueError(f"{mode}/{label}: incomplete numeric profile")
        result.extend(["",f"### {mode.capitalize()}","",
                       "| Metric | Expression | Scaling law | Status | "+" | ".join(map(markdown_cell,names))+" |",
                       "|---|---|---|---|"+"---|"*len(names)])
        for metric in PROFILE_METRICS:
            expr,scale,status = definitions[mode][metric]
            if status not in ("exact","leading order","numeric") or not scale or not expr:
                raise ValueError(f"{mode}/{metric}: missing expression, limit or accuracy status")
            row = [metric,expr,scale,status]
            row.extend("inapplicable ("+unavailable[p]+")" if p in unavailable else values[p][metric]
                       for p in names)
            result.append("| "+" | ".join(map(markdown_cell,row))+" |")
    return "\n".join([*result,"","<!-- profile:end -->"])


def render_robustness(markets, truth, evaluate):
    """Vary one of three forecasts at a time while keeping the physical market fixed."""
    axes = ("κ", "Volatility", "Markout")
    shifts = [(j, m, f"{axis} ×{m/2:.1f}") for j, axis in enumerate(axes) for m in (1, 3)]
    lines = ["<!-- robustness:begin -->"]
    for name, env in markets.items():
        actual = tuple(truth(env))
        if len(actual) != 3 or not all(_band_input(x) and x > 0 for x in actual):
            raise ValueError("need positive reach slope, volatility and markout")
        k, v, a = (number(float(x)) for x in actual)
        lines.extend(["", f"### {name}", "",
                      f"Fixed physical inputs κ = {k}, volatility = {v}, markout = {a}. "
                      "Each column changes one policy estimate. The control is in §7."])
        for mode in MODE_NAMES:
            rows = []
            for j, multiplier, _ in shifts:
                estimate = list(actual)
                estimate[j] = actual[j]*multiplier/2
                cells = evaluate(env, mode, tuple(estimate))
                if set(cells) != set(PROFILE_METRICS):
                    raise ValueError(f"{mode}/{name}: incomplete robustness profile")
                rows.append(cells)
            lines.extend(["", f"**{mode.capitalize()}**", "",
                          "| Metric | "+" | ".join(label for _, _, label in shifts)+" |",
                          "|---|"+"---|"*len(shifts)])
            for metric in PROFILE_METRICS:
                values = (markdown_cell(row[metric]) for row in rows)
                lines.append("| "+metric+" | "+" | ".join(values)+" |")
    return "\n".join([*lines, "", "<!-- robustness:end -->"])


def replace_profile_block(path, rendered, *, check_only=False, name="profile", expected_source=None):
    """Check or update just the generated block; require one intact marker pair."""
    import os
    import tempfile
    path = Path(path)
    if name not in ("profile", "comparison", "robustness"):
        raise ValueError("unknown table kind")
    begin, end = f"<!-- {name}:begin -->", f"<!-- {name}:end -->"
    original=path.read_text(encoding="utf-8")
    if expected_source is not None and original != expected_source:
        raise RuntimeError("catalogue changed during the Common calculation; rerun on a fixed version")
    if any(text.count(begin)!=1 or text.count(end)!=1 for text in (original,rendered)):
        raise ValueError("expected one pair of profile markers in source and output")
    left=original.index(begin)
    right=original.index(end)
    if left>=right or not rendered.startswith(begin) or not rendered.endswith(end):
        raise ValueError("invalid profile marker ordering")
    updated=original[:left]+rendered+original[right+len(end):]
    if original==updated:
        return True
    if check_only:
        return False
    # Stage a finished Markdown replacement on the same filesystem before
    # renaming it over the existing file. Preserve unrelated prose and mode.
    stage=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,
                                         suffix=".md",delete=False) as handle:
            stage=Path(handle.name)
            handle.write(updated)
        os.chmod(stage,path.stat().st_mode)
        if path.read_text(encoding="utf-8")!=original:
            raise RuntimeError("strategy changed during profile generation")
        os.replace(stage,path)
    finally:
        if stage is not None:
            stage.unlink(missing_ok=True)
    return True


def catalogue_headline(profile):
    """Numeric common-market fields exported by each implementation."""
    rate = profile["tails"]["drawdown_rate"]
    if rate is None:
        buffer = None
    elif rate == 0:
        buffer = "unbounded"
    else:
        buffer = 1 / rate / profile["capital"]
    return [profile["roi"][1]["mean"], profile["sharpe"], profile["skew_time"],
            profile["kurtosis_time"], buffer]


def catalogue_block(catalogue):
    """Compute every drafted/done companion's common profile in its normal CLI."""
    import json
    import re
    import subprocess
    import sys

    catalogue = Path(catalogue)
    text = catalogue.read_text(encoding="utf-8")
    statuses = {}
    for row in text.splitlines():
        if not row.startswith("|"):
            continue
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if cells[-1] not in ("planned", "drafted", "done"):
            continue
        match = re.search(r"\b([EMH]\d{2})\b", cells[0])
        if not match or match[1] in statuses:
            raise ValueError(f"missing or duplicate strategy ID in {row}")
        statuses[match[1]] = cells[-1]
    ids = [f"{tier}{i:02}" for tier, count in (("E",20),("M",20),("H",10)) for i in range(1,count+1)]
    if set(statuses) != set(ids):
        raise ValueError("catalogue needs one row for each E01–E20, M01–M20 and H01–H10")
    result = ["<!-- comparison:begin -->", "| ID | Mode | Mean one-day ROI | Sharpe / √s | Signed skew time (s) | Kurtosis time (s) | 1 / (drawdown exponent × capital) |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for identifier in ids:
        if statuses[identifier] == "planned":
            fields = {mode: ["pending"] * 5 for mode in MODE_NAMES}
        else:
            tier = {"E":"easy","M":"medium","H":"hard"}[identifier[0]]
            companions = list((catalogue.parent/tier).glob(f"{identifier}-*.py"))
            if len(companions) != 1:
                raise ValueError(f"{identifier} needs one Python implementation")
            run = subprocess.run([sys.executable,"-B",str(companions[0]),"--common"],
                                 check=True, capture_output=True, text=True)
            fields = json.loads(run.stdout)
            if set(fields) != set(MODE_NAMES):
                raise ValueError(f"{identifier}: common output must cover the three modes")
        for mode in MODE_NAMES:
            row = fields[mode]
            if not isinstance(row,list) or len(row) != 5:
                raise ValueError(f"{identifier}/{mode}: five common metrics required")
            if statuses[identifier] != "planned":
                for value in row:
                    if value is not None and value != "unbounded" and (
                            type(value) not in (float,int) or not isfinite(value)):
                        raise ValueError(f"{identifier}/{mode}: invalid common metric {value!r}")
            result.append("| " + " | ".join([identifier, mode, *map(number,row)]) + " |")
    return "\n".join([*result, "<!-- comparison:end -->"])


# Calculator command line


def paired_depth_preset(*, tick=1., lot=1., price=100., maker_ratio=.03, taker_ratio=.05,
                        message_ratio=.005, half_spread_ratio=1.8, decision=1.):
    """Illustrative marked-FIFO contract, with money in settlement currency.

    The stored half-spread is the reservation scale. The actual external
    book is supplied by paired_depth_service. Fractional-tick half-spreads
    here do not prescribe a fractional physical bid or ask.
    """
    # A rounded product can move the second IOC across an inclusive fee limit.
    tick_price = _decimal(tick)
    cash_unit = tick_price * _decimal(lot)
    return replace(market_preset("Common"),name="Paired depth service",decision=decision,
                   capital_mark=price,grid=Grid(tick,lot,minimum_size=lot),
                   half_spread=float(_decimal(half_spread_ratio)*tick_price),size_benchmark=2*lot,
                   maker_fee=float(_decimal(maker_ratio)*tick_price),
                   taker_fee=float(_decimal(taker_ratio)*tick_price),
                   new_cost=float(_decimal(message_ratio)*cash_unit),cancel_cost=0.,initial_margin=.15,
                   funding_base=0.,funding_slope=0.,funding_cap=0.,sigma=0.,
                   informed_move=0.,drift_amplitude=0.,news_rate=0.,liquidation_rate=0.,
                   observation_delay=decision/4,effect_delay=decision/4,snapshot_interval=decision/4)


def rival_quote_preset(*, decision=60., tick=1., lot=1., mark=100.25,
                       quotes=((3,7,.15),(-6,2,.40),(0,4,.10),(-5,0,.35)),
                       increments=((-2,.25),(0,.5),(2,.25)), maker=.03,taker=.07,message=.05):
    """One independent rival-quote renewal and one compulsory customer per decision.

    Offsets and innovations are in ticks; fees in ticks/share, tickets in tick-lots.
    The outside quotes displayed at each decision are firm through the next event.
    """
    tick_price = _decimal(tick)
    cash_unit = tick_price * _decimal(lot)
    terms = RenewedMidpointCustomer(decision/2,
        tuple((float(_decimal(d)*tick_price),p) for d,p in increments), quotes)
    return replace(market_preset("Calm small-tick"),name="Rival quote renewal",decision=decision,
                   grid=Grid(tick,lot,minimum_size=lot),capital_mark=mark,size_benchmark=lot,
                   half_spread=2*tick,hit_intercept=0.,kappa=0.,sigma=0.,informed_move=0.,
                   news_rate=0.,news_move=0.,dislocation=0.,reversion=0.,signal_rate=0.,drift_amplitude=0.,
                   funding_base=0.,funding_slope=0.,funding_cap=0.,liquidation_rate=0.,
                   reward_period=60*decision,tier_period=60*decision,
                   maker_fee=float(_decimal(maker)*tick_price),taker_fee=float(_decimal(taker)*tick_price),
                   new_cost=float(_decimal(message)*cash_unit),cancel_cost=0.,observation_delay=0.,effect_delay=decision/2,
                   snapshot_interval=decision/2,message_window=decision,size_at_depth=4,
                   depth_imbalance=0,customer_demand=terms)


@dataclass(frozen=True)
class InactivePerpetualAccount:
    """Cash marginal of a flat P1 account whose policy provably never sends a ticket.

    The caller establishes inactivity over the full reachable market and supplies
    the real price support for any fixed-horizon regression. This kernel records
    only wealth and inventory; the zero price increment is not a market forecast.
    """
    block_seconds: float
    channels = ("spread","fees","fair_value_basis","fill_mark","inventory_mark","funding","rewards","messages")

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),0.

    def observe(self, state, env):
        mark = env.capital_mark
        touch = env.outside_book(mark,-env.dislocation,1)
        image = MarketImage(0.,touch,None,None,mark,mark,((touch.bid,touch.bid_lots),),
                            ((touch.ask,touch.ask_lots),),())
        return PathObservation(env.observation_delay,image,0.,(),(),(),())

    def branches(self, state, env, mode, decision):
        if state != 0 or decision:
            raise ValueError("the flat-account reduction requires zero signed holdings and zero order submissions")
        yield MarketBranch(0,1.,(0.,)*len(self.channels),0.)



def _continuous_reflection(kernel, indices):
    """Verify a sign reversal of all continuous-clock channels and the reference.

    Check actual branches and rates, including multiplicities and self events.
    No tolerance for a small drift or price mismatch. Strictly positive cash
    diffusion guarantees no atom at zero at any positive horizon.
    """
    from collections import Counter
    rev = np.asarray(indices, dtype=np.intp)
    ids = np.arange(kernel.n)
    if (kernel.block_seconds is not None or not kernel.irreducible
            or np.any(kernel.cov[:,0,0] <= 0)
            or not np.array_equal(rev[rev], ids)
            or not np.array_equal(kernel.drift[rev], -kernel.drift)
            or not np.array_equal(kernel.price_drift[rev], -kernel.price_drift)
            or not np.array_equal(kernel.cov[rev], kernel.cov)):
        raise ValueError("inconsistent continuous price reflection")
    def law(index, sign):
        return Counter((index[i], index[j], p, tuple(sign*cash), sign*move)
                       for i,j,p,cash,move in zip(kernel.source, kernel.destination,
                                                 kernel.weight, kernel.reward, kernel.move))
    if law(ids,1) != law(rev,-1):
        raise ValueError("reflected cash and price events disagree")
    return rev


def _symmetric_start(kernel, p):
    rev = getattr(kernel, "_reflection", None)
    return rev is not None and np.array_equal(p, p[rev])


@dataclass(frozen=True)
class InactiveSpotPair:
    """Exact joint law of one or two marked spot endowments and the A price on the preset clocks.

    The caller must prove inactivity on every possible observation. Common runs
    all four books. Elsewhere run A1 alone or paired with B1 or A2. For Slow block the
    continuous kernel is an embedding at clearing dates only. Between clearings
    the physical law defers informed jumps (see conditional below).
    """
    block_seconds = None
    channels = InactivePerpetualAccount.channels
    same_asset: bool = False
    single_site: bool = False

    def __post_init__(self):
        if type(self.single_site) is not bool or type(self.same_asset) is not bool:
            raise ValueError("expected boolean site and asset flags")
        if self.single_site and self.same_asset:
            raise ValueError("select either one A book or two")

    @property
    def funded(self):
        if self.single_site:
            return ("A1",)
        return ("A1", "A2" if self.same_asset else "B1")

    def states(self, env):
        if env.name not in PRESET_ROWS or env != market_preset(env.name):
            raise ValueError("the inactive spot reduction uses the unmodified presets")
        if env.name != "Common":
            return ((0, 0, 0),)
        return tuple((d, a, v) for a in (1,-1) for v in (1,-1) for d in (1,-1))

    def price_reflection(self, state):
        d, a, v = state
        return -d, a, v

    def observe(self, state, env):
        # One representative delivered view, no orders outstanding and no
        # hidden activity, volatility or spot mark in the feed.
        if state not in self.states(env):
            raise ValueError("unknown price phase")
        common = env.name == "Common"
        books = tuple(PORTFOLIO_BOOKS) if common else self.funded
        path = _PortfolioDriver(env, books, 0, True, 256, 256, False, 2, False,
                                self.funded, self.funded, "preset")
        if common:
            path.books["A1"].sign.update(zip(("depth","activity","volatility"), state))
            path._sync_public_sign()
        date = env.decision-env.observation_delay
        views = {}
        for key in self.funded:
            leg = path.books[key]
            leg.now = date
            if not env.batch_interval:
                leg.refresh_book()
            leg.publish_image()
            leg.now = env.decision
            views[key] = leg.observation()
        return PortfolioObservation(env.decision, MappingProxyType(views), (), (),
                                    path.spot_quote.statement(date) if path.spot_quote else None)

    def _marked(self, change):
        return tuple(change if k == "inventory_mark" else 0. for k in self.channels)

    def holding(self, state, env, decision):
        d, _, v = state
        q = env.size_benchmark
        drift = d*env.drift_amplitude
        scale = env.reference_laws(bool(d))["volatility_scales"][int(v>0)] if d else 1.
        s2 = (env.sigma*scale)**2
        if self.single_site or self.same_asset:
            exposure = q if self.single_site else 2*q
            load = np.array([exposure, 1.])
            holdings = q if self.single_site else (q,q,2*q)
            return self._marked(exposure*drift), drift, s2*np.outer(load, load), holdings
        # W = q*(A+B), X = A. Only continuous innovations share a factor.
        cov = s2*np.array([[2*q*q*(1+env.correlation), q*(1+env.correlation)],
                           [q*(1+env.correlation), 1.]])
        return self._marked(q*drift), drift, cov, (q,q,2*q)

    def branches(self, state, env, mode, decision):
        if decision:
            raise ValueError("the inactive spot reduction requires zero submitted orders")
        common = env.name == "Common"
        law = env.reference_laws(common)
        if common:
            for i, key in enumerate(("depth_flip","activity_flip","volatility_flip")):
                other = (*state[:i], -state[i], *state[i+1:])
                yield MarketBranch(other, law[key], self._marked(0.), 0.)
            per_side = law["remove_rate"]*law["activity_scales"][int(state[1]>0)]
        else:
            per_side = env.hit_intercept*exp(env.kappa*env.half_spread)
        p = math.fsum(mass*env.informed_chance(n) for n,mass in env.size_law)
        # A news event moves A only once even with three venues. Informed
        # requests on each A book move A independently, including misses.
        books = ((True, 3 if common else len(self.funded)),) if (
            self.single_site or self.same_asset) else ((True, 3 if common else 1), (False, 1))
        shares = (2 if self.same_asset else 1)*env.size_benchmark
        for is_a, count in books:
            for rate, size in ((env.news_rate/2, env.news_move),
                               (count*per_side*p, env.informed_move)):
                for jump in (size, -size):
                    yield MarketBranch(state, rate, self._marked(shares*jump),
                                       jump if is_a else 0.)

    def trial(self, env):
        state = self.states(env)[0]
        scale = env.size_benchmark*env.half_spread
        return dict(horizon_seconds=env.decision, initial=0, paths=65536, seed=911051,
                    starting_state=f"endowed {'/'.join(self.funded)}, no orders, (direction,activity,volatility)={state}",
                    cash_unit="settlement currency", tilt_unit="1/settlement currency",
                    tilts=tuple(i*.025/scale for i in (-4,-3,-2,-1,1,2,3,4)))

    def conditional(self, state, env, mode, policy, horizon, tilt, price_tilt=0.):
        """Independent fixed-start mean, or joint log MGF, including batch timing.

        See metrics.md, Physical bounds including Common, and T §§5.2, 14.1, 14.4.
        For a two-state sign starting at s, the exponential of the centered
        2x2 matrix gives cosh(bT) + (r+s*delta)/b * sinh(bT).
        """
        if state not in self.states(env) or not 0 <= horizon < np.inf:
            raise ValueError("unknown initial phase or horizon")
        d, a, v = state
        q, T = env.size_benchmark, horizon
        if tilt is None:
            r = 2*env.signal_rate
            shares = 2*q if self.same_asset else q
            return -shares*d*env.drift_amplitude*expm1(-r*T)/r
        u = tilt*q*(2 if self.same_asset else 1) + price_tilt
        w = 0. if self.same_asset or self.single_site else tilt*q
        def jumps(size):
            return 2*(math.sinh(u*size/2)**2 + math.sinh(w*size/2)**2)
        news = env.news_rate*T*jumps(env.news_move)
        diffusion = .5*env.sigma**2*(u*u + w*w + 2*env.correlation*u*w)
        p = math.fsum(mass*env.informed_chance(n) for n,mass in env.size_law)
        if not d:
            B = env.batch_interval
            covered = float(_decimal(T)//_decimal(B)*_decimal(B)) if B else T
            intensity = 2*p*env.hit_intercept*exp(env.kappa*env.half_spread)
            if self.same_asset:
                intensity *= 2  # distinct informed flows, including on a miss
            return news + T*diffusion + covered*intensity*jumps(env.informed_move)

        def sign(s, high, low):
            r, delta = env.signal_rate, (high-low)/2
            b = math.hypot(r, delta)
            # Extract the growing exponential before taking logs.
            return (T*((high+low)/2 + delta**2/(r+b))
                    + math.log1p(-.5*expm1(-2*b*T)*((r+s*delta)/b-1)))

        info = 4*p*env.touch_rate*(3*math.sinh(u*env.informed_move/2)**2
                                  + math.sinh(w*env.informed_move/2)**2)
        return (news + sign(d, u*env.drift_amplitude, -u*env.drift_amplitude)
                + sign(v, 1.25**2*diffusion, .75**2*diffusion)
                + sign(a, 1.5*info, .5*info))


def sign_session_preset(name, *, displaced, arrival, message, news, taker=1/16,
                        maker=1/32, period=60., far_ticks=8):
    """Illustrative P1 market in ticks and lots, with a fresh FIFO book per visit."""
    law = SignSession(.5, 2., period, arrival, displaced, far_ticks)
    return replace(market_preset("Calm small-tick"), name=name, decision=period,
                   capital_mark=100., grid=Grid(1.), half_spread=3., size_benchmark=1.,
                   size_law=((1,1.),), size_at_depth=6, depth_imbalance=0,
                   hit_intercept=0., kappa=0., sigma=0., informed_probability=0.,
                   informed_move=0., dislocation=0., reversion=0., signal_rate=0.,
                   news_move=news, news_rate=0., drift_amplitude=0., liquidation_rate=0.,
                   maker_fee=maker, taker_fee=taker, new_cost=message, cancel_cost=0.,
                   funding_base=0., funding_slope=0., funding_cap=0., max_messages=2,
                   max_orders=2, message_window=period, observation_delay=0.,
                   effect_delay=period/4, snapshot_interval=period, trade_sign_response=law)


@dataclass(frozen=True)
class SignRound:
    """A scheduled signed sweep, optional silence and independent closing news.

    The sign from the last actual trade survives silence. Only displayed depth
    renews. Operating credit and a whole-tick price translation remove wealth
    and the absolute mark from the state. The simulator uses the same branches.
    """
    block_seconds: float
    impact_multiple: int = 1
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.trade_sign_response
        _count(self.impact_multiple)
        if not isinstance(law, SignSession) or not (self.block_seconds == law.period ==
                env.decision == env.snapshot_interval == env.message_window):
            raise ValueError("one decision and one book per scheduled sign session required")
        grid = env.grid
        tick = _band_number(grid.tick)
        if (env.effect_delay != law.period/4 or env.observation_delay or env.batch_interval
                or env.matching != "continuous" or env.size_benchmark != grid.lot
                or grid.minimum_notional or grid.minimum_size > grid.lot
                or not grid.can_report_lots(2) or env.size_at_depth != 6 or env.depth_imbalance
                or _band_number(env.half_spread) != 3*tick
                or env.size_law != ((1,1.),) or env.max_messages != 2 or env.max_orders != 2):
            raise ValueError("sign sessions require the one-lot FIFO visit and its fixed clocks")
        # Check alignment before rounding an innovation to a reported amount.
        g = _band_number(law.impact)
        forecast = g*_band_number(law.persistence)
        origin = _band_number(env.capital_mark)-_band_number(grid.price_origin)
        if (any((env.hit_intercept, env.sigma, env.news_rate, env.funding_cap,
                 env.liquidation_rate, env.drift_amplitude, env.passive_priority, env.displayed_supply))
                or not isfinite(env.news_move) or env.news_move < 0
                or any(v % tick for v in (origin-forecast, origin+forecast,
                                          g-forecast, g+forecast, _band_number(env.news_move)))):
            raise ValueError("signed openings and all mark increments must align with the trading grid")
        return tuple((q,s,d) for q in (0,-1,1) for s in (1,-1) for d,p in law.displacements() if p)

    def observe(self, state, env, *, mark=None):
        q,s,d = state
        law = env.trade_sign_response
        mark = env.capital_mark if mark is None else mark
        mid_offset = int(d)*_decimal(env.grid.tick) - _decimal(law.impact)*_decimal(law.persistence)*int(s)
        touch = env.outside_book(mark,mid_offset,1)
        image = MarketImage(0.,touch,None,None,mark,mark,((touch.bid,touch.bid_lots),),
                            ((touch.ask,touch.ask_lots),),(),last_signed_sweep=(0.,s,1))
        return PathObservation(0.,image,q*env.grid.lot,(),(),(),())

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),state[0]*env.grid.lot

    def settle(self, state, env, mode, decision, aggressor, *, mark=None):
        """Return position, cash and price at submission, effect and customer time, before news."""
        view = self.observe(state,env,mark=mark)
        mark, touch = view.image.perp_mark, view.image.touch
        path = _MarketDriver(env,"perpetual",0,False,128,64,False)
        path.law["basis_amplitude"] = 0.
        path.spot = mark
        path.last_signed_sweep = view.image.last_signed_sweep
        path.book = _PathQueueBook(touch,env.size_at_depth,64)
        path.account.quantity = path.confirmed_q = view.inventory
        initial = path.account.equity(mark)
        path.image = view.image

        def snapshot():
            cash = tuple(path.flows[k] for k in self.channels)
            wealth = path.account.equity(path.mark()) - initial
            if not math.isclose(wealth, math.fsum(cash), rel_tol=1.e-11, abs_tol=1.e-11):
                raise ArithmeticError("signed sweep cash disagrees with marked wealth")
            return round(path.account.quantity/env.grid.lot),cash,_add_units(path.mark(),-mark)

        path.dispatch(decision,mode)
        sent = snapshot()
        path.now = env.effect_at(0.)
        path.process([],mode,None,self.block_seconds)
        effect = snapshot()
        path.now = self.block_seconds/2
        path.expire_to(path.now,False)
        if aggressor:
            path.external_sweep(_side(aggressor),1,False,impact_multiple=self.impact_multiple)
        path.expire_to(path.now,True)
        if path.messages or path.resting or path.account.holds:
            raise ValueError("commitments survive the scheduled sweep")
        return sent,effect,snapshot()

    def branches(self, state, env, mode, decision):
        law = env.trade_sign_response
        for e in (0,1,-1):
            p = law.arrival*(1+e*law.persistence*state[1])/2 if e else 1-law.arrival
            if not p:
                continue
            q,cash,move = self.settle(state,env,mode,decision,e)[-1]
            for news in (-env.news_move,env.news_move):
                amounts = list(cash)
                amounts[self.channels.index("inventory_mark")] += q*env.grid.lot*news
                for d,mass in law.displacements():
                    if mass:
                        yield MarketBranch((q,e or state[1],d),p*mass/2,tuple(amounts),_add_units(move,news))

    def timing(self,env,mode,policy):
        return _quarter_effect_timing(self,env,mode,policy)


def _quarter_effect_timing(model, env, mode, policy, *, inclusion=1.):
    """Exact time-weighted holdings and a joint regression at any positive physical horizon."""
    states = model.states(env)
    k = compile_policy(model,states,env,mode,policy)
    pi = k.stationary()
    calendar = {}
    prefixes = []
    for w,state in zip(pi,states):
        orders = policy(model.observe(state,env),env,mode)
        sent,effect,_ = model.settle(state,env,mode,orders,0)
        # A rejected cohort pays the same ticket costs and retains its initial lot.
        # The regression uses only the conditional first cash moment in a prefix
        # with no mark change.
        at_effect = (effect[1] if inclusion == 1. else
                     tuple(a+inclusion*(b-a) for a,b in zip(sent[1],effect[1])))
        prefixes.append((sent[1],at_effect))
        # Changes at one quarter (IOC) and one half (passive).
        # Stationarity makes closing and initial holdings equal in law.
        for lots,fraction in ((state[0],1-.25*inclusion),(effect[0],.25*inclusion)):
            qty = env.grid.lot*lots
            calendar[qty] = calendar.get(qty,0.) + fraction*w

    def regression(horizon):
        n,r = divmod(_decimal(horizon),_decimal(model.block_seconds))
        n = int(n)
        if r == 0 or r >= _decimal(model.block_seconds)/2:
            return joint_convexity(k,(n+int(r>0))*model.block_seconds,pi)
        if not n:
            return {"status":"unavailable","reason":"reference constant before first sweep"}
        amounts = np.asarray(prefixes)[:,int(r >= _decimal(env.effect_delay)),:]
        ids = np.arange(k.n)
        partial = AdditiveKernel(k.n,ids,ids,np.ones(k.n),amounts,labels=k.labels,
                                 block_seconds=model.block_seconds,inventory=k.inventory)
        law = PeriodicKernel({"full":k,"partial":partial},[("full",n),("partial",1)])
        return joint_convexity(law,(n+1)*model.block_seconds,pi)

    return dict(calendar_inventory=calendar,convexity_at=regression)


@dataclass(frozen=True)
class RivalQuoteRound:
    """One exact renewed book cycle. An absent customer admits the zero-exposure reduction.

    All submitted tickets arrive at the odd slot, before the customer. Every surviving
    owner ticket expires immediately after that customer. The next independent rival
    draw changes only displayed liquidity. The signed holding, wealth and marked
    price travel into the next round. No cash is earned on a mere displayed update.
    """
    block_seconds: float
    channels = ("spread","fees","fair_value_basis","fill_mark","inventory_mark","messages")

    def states(self,env):
        if env.customer_demand is None:
            return ((0,0),)
        terms = env.customer_demand
        if not isinstance(terms,RenewedMidpointCustomer):
            raise ValueError("finite quote renewal requires the specified rival and customer laws")
        if (2*terms.slot != self.block_seconds or env.decision != self.block_seconds
                or env.effect_delay != terms.slot or env.observation_delay or env.batch_interval
                or env.grid.minimum_notional or env.size_benchmark != env.grid.lot or env.size_at_depth < 2):
            raise ValueError("incompatible quote renewal grid, clock or collateral limit")
        if (env.sigma or env.hit_intercept or env.news_rate * env.news_move
                or env.funding_base * env.funding_cap or env.passive_priority is not None
                or env.displayed_supply is not None or env.trade_sign_response is not None):
            raise ValueError("use the FIFO path for additional price, flow, fee or funding dynamics")
        if (not 0 < env.message_window <= self.block_seconds or env.snapshot_interval <= 0
                or _decimal(self.block_seconds) % _decimal(env.snapshot_interval)):
            raise ValueError("renewal decisions need a fresh delivered book and replenished message window")
        if any(_decimal(d) % _decimal(env.grid.tick) for d,_ in terms.value_increments):
            raise ValueError("the fixed grid-phase reduction requires whole-tick mark innovations")
        return tuple((q,i) for q in (0,-1,1) for i in range(len(terms.rival_quotes)))

    def observe(self,state,env,*,mark=None):
        q, index = state
        mark = env.capital_mark if mark is None else mark
        if env.customer_demand is None:
            touch = env.outside_book(mark,0,1)
        else:
            touch = env.customer_demand.touch(env.grid,mark,index,env.size_at_depth)
        # The reduced cycle starts with all slots restored and no fee tier.
        # Operating credit makes the equity amount irrelevant to admission.
        account = PrivateAccountImage(0., None, False, False, 0, 0., 0.,
                                      env.trading_fee("maker"), env.trading_fee("taker"),
                                      None, env.max_messages, env.message_window)
        image = MarketImage(0.,touch,None,None,mark,mark,((touch.bid,touch.bid_lots),),
                            ((touch.ask,touch.ask_lots),),(),account=account)
        return PathObservation(0.,image,q*env.grid.lot,(),(),(),())

    def holding(self,state,env,decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),state[0]*env.grid.lot

    def branches(self,state,env,mode,decision):
        if env.customer_demand is None:
            if state != (0,0) or decision:
                raise ValueError("inactive reduction requires a flat account sending no tickets")
            yield MarketBranch(state,1.,(0.,)*len(self.channels),0.)
            return
        terms = env.customer_demand
        for move,p in terms.value_increments:
            if not p:
                continue
            for tie in (-1,1):
                q,cash = self.settle(state,env,mode,decision,move,tie)
                for j,(_,_,chance) in enumerate(terms.rival_quotes):
                    yield MarketBranch((q,j),.5*p*chance,cash,move)

    def settle(self,state,env,mode,decision,move,tie,*,mark=None):
        """Match actual FIFO slices at effect and mark the surviving position at revelation."""
        view = self.observe(state,env,mark=mark)
        mark,grid,touch = view.image.perp_mark,env.grid,view.image.touch
        book = _PathQueueBook(touch,env.size_at_depth,256)
        account = preset_account(env,"A","perpetual",check_wallet=False)
        account.quantity = view.inventory
        initial = account.equity(mark)
        cash = dict.fromkeys(self.channels,0.)
        fees = {role:env.trading_fee(role) for role in ("maker","taker")}
        admission = env.effect_at(0.)
        def fill(owner,tick,lots,role):
            if owner:
                midpoint = touch.midpoint(grid)
                amounts = account.fill(owner,tick,lots,fees[role],midpoint,mark)
                for key,value in amounts.items():
                    cash[key] += value
        def reducible(owner,lots):
            if owner and account.holds[owner].order.reduce_only:
                side = account.holds[owner].order.side
                return min(lots,grid.lot_count(max(0.,-side*account.quantity)))
            return lots
        for owner,intent in enumerate(decision or (),1):
            if not isinstance(intent,QuoteIntent):
                raise TypeError("the renewed book receives dated one-lot quote intents")
            order = mode_order(mode,intent.side,intent.reservation,intent.size,touch,grid,
                               fees["maker"],fees["taker"],intent.reduce_only,intent.good_through)
            if order is None or owner > env.max_messages:
                continue
            if order.kind == "post_only" and (order.good_through is None or order.good_through > admission):
                raise ValueError("extend the cycle state for passive orders surviving the customer")
            cash["messages"] -= env.new_cost
            account.add_cash(-env.new_cost)
            role = "maker" if order.kind=="post_only" else "taker"
            if order.expired(time=admission) or not account.reserve(owner,order,fees[role],env.capital_mark):
                continue
            if role=="maker":
                if order.side*(order.limit-book.best(-order.side))<0:
                    book.join(order.side,order.limit,owner,order.lots)
                else:
                    account.release(owner)
            else:
                book.sweep(order.side,order.lots,order.limit,True,
                           lambda _,px,n:fill(owner,px,n,"taker"),reducible)
                account.release(owner)
        before = account.quantity
        side = env.customer_demand.side(grid, book.displayed(), mark, move, tie)
        book.sweep(side,1,None,False,lambda owner,px,n:fill(owner,px,n,"maker"),reducible)
        cash["inventory_mark"] += before*move
        cash["fill_mark"] += (account.quantity-before)*move
        for oid in tuple(account.holds):
            account.release(oid)
        if not math.isclose(account.equity(mark+move)-initial,math.fsum(cash.values()),
                            rel_tol=1.e-11,abs_tol=1.e-11):
            raise ArithmeticError("renewal cash channels disagree with the physical wealth change")
        return round(account.quantity/grid.lot),tuple(cash.values())


def rival_quote_shortfalls(policy, hurdle, *, sweep_outcomes=False):
    """First-opportunity missing cash on a common four-book FIFO market, in tick-lots.

    With sweep_outcomes=True, return the mixed policy's paid outcomes on the
    alternative two-lot customer branch, keyed by (resting side, mark change).
    """
    from functools import lru_cache
    from itertools import product

    books = tuple(product((-6,-3),(3,7)))
    env = rival_quote_preset(decision=1., quotes=tuple((b,a,.25) for b,a in books))
    env = replace(env, size_benchmark=2*env.grid.lot, max_orders=4, max_messages=4)
    if sweep_outcomes:
        terms = replace(env.customer_demand, slot=1., rival_quotes=((-6,7,1.),))
        market = replace(env, decision=.1, effect_delay=.05, observation_delay=.01,
                         snapshot_interval=.1, customer_demand=terms)
        capital = 500*market.grid.tick*market.grid.lot
        outcomes = {}
        for side, (move, mass) in product((1,-1), terms.value_increments):
            path = _MarketDriver(market, "perpetual", 0, True, 256, 64, False)
            path.account.add_cash(capital-path.account.equity(path.mark()))
            path.now = .8
            path.publish_image()
            path.now = .9
            path.deliver(policy, "mixed")
            path.now = market.effect_at(path.now)
            path.process([], "mixed", None, terms.slot)

            path.now = .98
            target = path.book.outside_best(side)+side
            refill = side*(path.book.best(side)-target) < 0
            if refill:
                path.book.join(side, target, 0, 1)
            before = path.maker_lots
            path.external_sweep(-side, 2, False)
            swept = path.maker_lots-before
            # Condition the customer on this atom only after all dealer choices.
            # Stop at the first revelation, before any renewal of the outside book.
            path.env = replace(market, customer_demand=replace(terms, value_increments=((move,1.),)))
            path.now = terms.slot
            path.clock_n["customer_phase"] = 2
            path.customer_phase()
            gain = path.account.equity(path.mark())-capital
            if not math.isclose(gain, math.fsum(path.flows.values()), rel_tol=1.e-11, abs_tol=1.e-11):
                raise ArithmeticError("sweep and customer fills disagree with the marked account")
            outcomes[side,move] = dict(probability=mass/2, refill=refill, sweep_lots=swept,
                                       maker_lots=path.maker_lots, gain=gain,
                                       shortfall=max(0.,hurdle-gain))
        return outcomes

    model = RivalQuoteRound(env.decision)
    mark_tick = math.floor(env.capital_mark/env.grid.tick)
    actions = ((False,False),(True,False),(False,True),(True,True))

    def missing(i, orders, mode, free=False):
        total = 0.
        for move, mass in env.customer_demand.value_increments:
            # Here quarter-tick values cannot tie any half-tick midpoint.
            _,channels = model.settle((0,i),env,mode,orders,move,1)
            gain = math.fsum(channels)
            if free:
                gain -= channels[model.channels.index("messages")]
            total += mass*max(0.,hurdle-gain)
        return total

    @lru_cache(None)
    def passive(i, bid, ask, free=False):
        intents = []
        for side, offset in ((1,bid),(-1,ask)):
            if offset is None:
                continue
            price = env.grid.price(mark_tick+offset)
            intent = QuoteIntent(side,price+side*env.maker_fee,env.grid.lot,
                                 good_through=env.effect_at(0.))
            intents.append(intent)
        return missing(i,intents,"maker",free)

    candidate, unilateral, side_gates = [],[],[]
    for i,(bid,ask) in enumerate(books):
        view = model.observe((0,i),env)
        candidate.append(missing(i,policy(view,env,"mixed"),"mixed"))
        ticks = range(bid+1,ask)
        unilateral.append(min([hurdle]+[passive(i,t,None,True) for t in ticks]
                              +[passive(i,None,t,True) for t in ticks]))
        side_gates.append([passive(i,bid+1 if buy else None,ask-1 if sell else None)
                           for buy,sell in actions])
    # Independent old-price backstops admit or suppress either side. From flat
    # the two opposite commitments fit at once and every one-tick pair is legal.
    backstop = min(sum(min(hurdle,side_gates[2*i+j][g[i]+2*g[2+j]])
                       for i,j in product(range(2),repeat=2))/4
                   for g in product((0,1),repeat=4))
    # Free, independently chosen inner ticks relax the two-tranche dealer.
    # Further tranches cannot displace its first lot at this one-lot visit.
    ladder = min(sum(passive(i,b,a,True) for i in range(4))/4
                 for b in (None,*range(-5,1)) for a in (None,*range(1,7)))
    return dict(E03=sum(candidate)/4, E10=backstop, M18=sum(unilateral)/4, E01=ladder)


def service_grid(env, tick, lot):
    """Express a unit-grid, scheduled FIFO preset in new price and share units.

    Customer lot counts, event probabilities and all dates stay fixed. This
    changes the units of the physical experiment, not the policy's decisions.
    """
    law = env.customer_demand
    anchor = env.anchor_session
    if env.grid != Grid(1.) or not isinstance(law or env.vacancy_session or anchor, _ServiceClock):
        raise ValueError("expected a unit-grid scheduled service preset")
    if not all(isfinite(x) and x > 0 for x in (tick, lot)):
        raise ValueError("use finite positive price and size units")
    grid = Grid(tick, lot, minimum_size=lot)
    price, size = _decimal(grid.tick), _decimal(grid.lot)
    def scaled(x, factor=price):
        return float(_decimal(x)*factor)
    kappa = env.kappa/grid.tick
    if anchor is not None:
        anchor = replace(anchor, center=scaled(anchor.center))
    if isinstance(law, (ContinuationSession, TransmissionSession)) or anchor is not None:
        # Admission uses 1/kappa in an exact price comparison. A rounded
        # reciprocal can move an equality off the eligible side of the quote.
        kappa = Fraction(str(env.kappa))/Fraction(price)
    if isinstance(law, ContinuationSession):
        law = replace(law, displacement=scaled(law.displacement))
    elif isinstance(law, PairedSession):
        law = replace(law, late_move=scaled(law.late_move))
    elif isinstance(law, RecoverySession):
        law = replace(law, continuation_move=scaled(law.continuation_move))
    return replace(env, grid=grid, customer_demand=law, anchor_session=anchor,
                   capital_mark=scaled(env.capital_mark), half_spread=scaled(env.half_spread),
                   size_benchmark=scaled(env.size_benchmark, size), kappa=kappa,
                   dislocation=scaled(env.dislocation), news_move=scaled(env.news_move),
                   informed_move=scaled(env.informed_move),
                   maker_fee=scaled(env.maker_fee), taker_fee=scaled(env.taker_fee),
                   new_cost=scaled(env.new_cost, price*size), cancel_cost=scaled(env.cancel_cost, price*size))


def _inventory_service_market(*, maker=.03,taker=.07,message=.001,decision=1.):
    base=paired_depth_preset(tick=1.,lot=1.,price=100.,maker_ratio=maker,taker_ratio=taker,
                message_ratio=message,half_spread_ratio=2.,decision=decision)
    return replace(base,name='Inventory size service',size_benchmark=3.,size_at_depth=6,kappa=0.,hit_intercept=0.,
                   depth_imbalance=0, message_window=decision, max_orders=4, max_messages=4)

def _remove_inside(path, side, cause):
    """Remove all displayed outside lots on one side before any replenishment."""
    book = path.book
    side = _side(side)
    before = book.outside()
    tick, contra = book.outside_best(side), book.outside_best(-side)
    n = book.external(side, tick)
    if path.resting or cause not in ("cancel","trade"):
        raise ValueError("renew the book before generating the outside event")
    if cause == "cancel":
        book.cancel_outside(side,tick,n,path.rank_rng)
        path.publish(PublicBookEvent(path.now,"cancel",side,tick,n))
    else:
        execute = path.outer_execution(-side,before.midpoint(path.env.grid))
        book.sweep(-side,n,tick,False,execute,path.reducible)
        path.report_depletion(-side,before)
    if book.external(side,tick) or side*(tick-book.outside_best(side)) <= 0:
        raise ArithmeticError("the outside price did not disappear")
    book.anchors[side] = book.outside_best(side)
    return InsideRemoval(path.now,cause,side,tick,contra)


def vacancy_preset(name, *, cancellation, near, arrival, message, news, period=120.,
                   informed=.125, move=2., maker=.125, taker=.25):
    """A four-tick opening spread. One outside level disappears before delivery."""
    law = VacancySession(period,cancellation,near,arrival)
    return replace(_inventory_service_market(maker=maker,taker=taker,message=message,decision=period),
                   name=name, vacancy_session=law, half_spread=2., size_benchmark=1.,
                   size_law=((1,1.),), initial_margin=.2, maintenance_margin=.1,
                   informed_probability=informed, informed_move=move, news_move=news,
                   dislocation=0., reversion=0., signal_rate=0., snapshot_interval=period,
                   max_messages=2, max_orders=2)


@dataclass(frozen=True)
class VacancyRound:
    """Renew the outside book, deliver one marked removal and match one protected customer."""
    block_seconds: float
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.vacancy_session
        if not isinstance(law,VacancySession) or not (law.period == self.block_seconds ==
                env.decision == env.message_window == env.snapshot_interval):
            raise ValueError("one renewal, one decision and one message window required")
        law._check_clock()
        if (env.batch_interval or env.matching!="continuous" or env.observation_delay!=law.at(.25)
                or env.effect_delay!=law.at(.25) or env.size_at_depth<3 or env.depth_imbalance
                or env.size_benchmark!=env.grid.lot or env.size_law!=((1,1.),)
                or env.informed_by_size or env.grid.minimum_notional
                or _decimal(env.half_spread)!=2*_decimal(env.grid.tick)
                or env.grid.minimum_size>env.grid.lot or not env.grid.can_report_lots(2)
                or (_decimal(env.capital_mark)-_decimal(env.grid.price_origin)) % _decimal(env.grid.tick)
                or min(env.max_messages,env.max_orders)<1):
            raise ValueError("incompatible vacancy grid, FIFO depth or message clocks")
        if (any((env.sigma,env.hit_intercept,env.drift_amplitude,env.liquidation_rate,
                 env.funding_cap,env.news_rate,env.reversion,env.dislocation))
                or any(not isfinite(x) or x<0 or _decimal(x) % _decimal(env.grid.tick)
                       for x in (env.informed_move,env.news_move))):
            raise ValueError("only whole-tick customer shocks and closing news are supported")
        return tuple((q,*event) for q in (0,-1,1) for event,_ in law.openings())

    def _opening(self, state, env, mark):
        q,e,cause,near = state
        mark = env.capital_mark if mark is None else mark
        b = env.grid.price_index(mark,"nearest")
        if env.grid.price(b)!=mark or abs(q)>1 or (near and cause!="cancel"):
            raise ValueError("use a reachable opening and a tick-aligned mark")
        path = _MarketDriver(env,"perpetual",0,False,128,64,False)
        path.law["basis_amplitude"] = 0.
        path.exact_mark = True
        path.spot = mark
        path.account.quantity = path.confirmed_q = env.grid.shares(q)
        path.account.add_cash(-path.account.quantity*mark)
        depth = env.size_at_depth
        touch = Touch(b-2,b+2,1 if e==1 else depth,1 if e==-1 else depth)
        path.book = _PathQueueBook(touch,depth,64)
        path.book.store(e,b-3*e,[])
        removal = _remove_inside(path,e,cause)
        if near:
            # The contra improves three ticks only after the deletion.
            path.move_anchors(*((b-4,b-1) if e==1 else (b+1,b+4)))
            path.publish(PublicBookEvent(path.now,"add",-e,b-e,depth))
        path.publish_image(removal)
        path.now = env.observation_delay
        return path

    def observe(self,state,env,*,mark=None):
        return self._opening(state,env,mark).observation()

    def holding(self,state,env,decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),env.grid.shares(state[0])

    def settle(self,state,env,mode,decision,arrival,*,informed=False,mark=None):
        """Snapshots at submission, effect and the customer, before independent news."""
        path = self._opening(state,env,mark)
        view = path.observation()
        opening = path.mark()
        equity = path.account.equity(opening)
        def snapshot():
            cash = tuple(path.flows[k] for k in self.channels)
            gain = path.account.equity(path.mark())-equity
            if not math.isclose(gain,math.fsum(cash),rel_tol=1.e-11,abs_tol=1.e-11):
                raise ArithmeticError("vacancy service cash disagrees with marked equity")
            return round(path.account.quantity/env.grid.lot),cash,_add_units(path.mark(),-opening)

        path.dispatch(decision,mode)
        sent = snapshot()
        path.now = env.effect_at(view.time)
        deadline = env.vacancy_session.at(.75)
        if path.now > deadline:
            if decision:
                raise ValueError("the order would reach a later customer window")
            path.now = deadline
        path.expire_to(path.now,False)
        path.execute_due()
        effect = snapshot()
        path.now = deadline
        path.expire_to(path.now,False)
        if arrival:
            event = view.image.removal
            prior = path.account.quantity
            mid = path.book.outside().midpoint(env.grid, exact=True)
            execute = path.outer_execution(-event.side,mid)
            path.book.sweep(-event.side,1,event.tick,False,execute,path.reducible)
            if informed:
                path.sweep_mark_move(prior,-event.side*env.informed_move)
        path.expire_to(path.now,True)
        if path.messages or path.resting or path.account.holds:
            raise ValueError("extend the state for commitments surviving renewal")
        return sent,effect,snapshot()

    def branches(self,state,env,mode,decision):
        law = env.vacancy_session
        a = law.arrival
        p = env.informed_probability if state[2]=="cancel" else 1.
        for arrival,informed,mass in ((False,False,1-a),(True,False,a*(1-p)),(True,True,a*p)):
            if mass:
                q,cash,move = self.settle(state,env,mode,decision,arrival,informed=informed)[-1]
                for jump in (-env.news_move,env.news_move):
                    amounts = list(cash)
                    amounts[self.channels.index("inventory_mark")] += env.grid.shares(q)*jump
                    for event,prob in law.openings():
                        yield MarketBranch((q,*event),mass*prob/2,tuple(amounts),_add_units(move,jump))

    def timing(self,env,mode,policy):
        return _quarter_effect_timing(self,env,mode,policy)


def anchor_preset(name, *, narrow, arrival, informed, inclusion, message, flip=.45,
                  period=120., center=105., distance=5, maker=.125, taker=.25):
    """A perpetual with a fixed anchor and a marked price updated once per visit."""
    law = AnchorSession(period, center, distance, flip, narrow, arrival, inclusion)
    period = law.period
    return replace(_inventory_service_market(maker=maker, taker=taker, message=message, decision=period),
                   name=name, anchor_session=law, kappa=1., size_benchmark=1., size_law=((1,1.),),
                   initial_margin=.2, maintenance_margin=.1, informed_probability=informed,
                   dislocation=0., reversion=0., signal_rate=0., snapshot_interval=period,
                   news_move=0., max_messages=2, max_orders=2)


@dataclass(frozen=True)
class AnchorRound:
    """Match the current book before updating the mark, retaining the sign across visits."""
    block_seconds: float
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.anchor_session
        if not isinstance(law, AnchorSession) or not (law.period == self.block_seconds ==
                env.decision == env.snapshot_interval == env.message_window):
            raise ValueError("anchor visits need one dated image and quota per decision")
        law._check_clock()
        if (env.batch_interval or env.matching != "continuous" or env.size_benchmark != env.grid.lot
                or env.effect_delay != law.at(.25) or env.observation_delay != law.at(.25)
                or env.grid.minimum_notional or env.grid.minimum_size > env.grid.lot
                or not env.grid.can_report_lots(2)
                or _decimal(env.half_spread) != 2*_decimal(env.grid.tick)
                or _decimal(law.center) % _decimal(env.grid.tick)
                or env.grid.price_origin or env.size_at_depth < 3 or env.depth_imbalance
                or env.size_law != ((1,1.),) or env.max_messages != 2 or env.max_orders != 2):
            raise ValueError("use the one-lot anchored FIFO contract and quarter-period delays")
        if any((env.sigma, env.hit_intercept, env.informed_by_size, env.informed_move,
                env.news_rate, env.liquidation_rate, env.funding_cap, env.drift_amplitude,
                env.reversion, env.dislocation)):
            raise ValueError("no additional mark, demand or funding dynamics in an anchor visit")
        # Absolute prices at either possible mark must survive publication.
        anchor = env.grid.price_index(law.center, "nearest")
        for mid in (anchor-law.distance, anchor+law.distance):
            for level in range(mid-4, mid+5):
                if _decimal(env.grid.price(level)) != _decimal(env.grid.tick)*level:
                    raise ValueError("unrepresentable anchor mark or execution tick")
        return tuple((q, y, b) for q in (0,-1,1) for y in (1,-1) for b,p in law.widths() if p)

    def _opening(self, state, env):
        q,y,b = state
        law = env.anchor_session
        mid = env.grid.price_index(law.center,"nearest") - y*law.distance
        path = _MarketDriver(env,"perpetual",0,False,128,64,False)
        path.law["basis_amplitude"] = 0.
        path.exact_mark = True
        path.spot = env.grid.price(mid)
        path.account.quantity = path.confirmed_q = env.grid.shares(q)
        path.account.add_cash(*_notional_parts(-path.account.quantity, path.spot))
        depth = env.size_at_depth
        path.book = _PathQueueBook(Touch(mid-b,mid+b,depth,depth),depth,64)
        path.publish_image()
        path.now = env.observation_delay
        return path

    def observe(self, state, env):
        return self._opening(state,env).observation()

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),state[0]*env.grid.lot

    def settle(self, state, env, mode, decision, customer, *, admitted=True):
        path = self._opening(state,env)
        path.observation()
        start = path.account.grid_equity(path.mark())

        def snapshot():
            cash = tuple(path.flows[k] for k in self.channels)
            if not math.isclose(path.account.grid_equity(path.mark(), relative_to=start), math.fsum(cash),
                                rel_tol=1.e-11, abs_tol=1.e-11):
                raise ArithmeticError("anchor cash does not match marked holdings")
            return round(path.account.quantity/env.grid.lot),cash,0.

        path.dispatch(decision,mode)
        sent = snapshot()
        path.now = env.effect_at(path.now)
        path.expire_to(path.now,False)
        if admitted:
            path.execute_due()
        else:
            for _,_,identifier in path.messages.pop(path.now,()):
                path.end_order(identifier,"rejected")
        effect = snapshot()
        path.now = env.anchor_session.at(.75)
        path.expire_to(path.now,False)
        if customer:
            mid = path.book.outside().midpoint(env.grid, exact=True)
            path.book.sweep(customer,1,None,False,path.outer_execution(customer,mid),path.reducible)
        path.expire_to(path.now,True)
        if path.messages or path.resting or path.account.holds:
            raise ValueError("include surviving commitments in the next anchor state")
        return sent,effect,snapshot()

    def branches(self, state, env, mode, decision):
        law = env.anchor_session
        y = state[1]
        f = law.arrival*(1-env.informed_probability)
        for admitted,p in ((True,law.inclusion),(False,1-law.inclusion)):
            for customer,a in ((-y,f),(y,law.arrival-f),(0,1-law.arrival)):
                if not p*a:
                    continue
                q,cash,_ = self.settle(state,env,mode,decision,customer,admitted=admitted)[-1]
                for following,r in ((-y,law.flip),(y,1-law.flip)):
                    move = env.grid.price((y-following)*law.distance)
                    amounts = list(cash)
                    amounts[self.channels.index("inventory_mark")] += float(_decimal(env.grid.shares(q))*_decimal(move))
                    for width,w in law.widths():
                        if r*w:
                            yield MarketBranch((q,following,width),p*a*r*w,tuple(amounts),move)

    def timing(self, env, mode, policy):
        return _quarter_effect_timing(self,env,mode,policy,inclusion=env.anchor_session.inclusion)


def continuation_preset(name, *, arrival, informed=.125, exit_admission=.875,
                        first_lots=9, second_lots=1, continuation=.875, displacement=8.,
                        slot=20., maker=.125, taker=.25, message=.125, news=2.):
    """Fully renewed outside levels before the entry image and at local repricing."""
    law = ContinuationSession(slot,first_lots,second_lots,continuation,displacement,
                              arrival,exit_admission)
    period = law.at(law.slots)
    base = _inventory_service_market(maker=maker,taker=taker,message=message,decision=period)
    return replace(base,name=name,customer_demand=law,half_spread=1.,kappa=.25,
                   size_benchmark=1.,size_at_depth=max(12,law.first_lots+law.second_lots+1),
                   size_law=((1,1.),),initial_margin=.2,maintenance_margin=.1,
                   informed_probability=informed,news_move=news,dislocation=0.,
                   signal_rate=0.,reversion=0.,observation_delay=law.at(.25),effect_delay=law.at(.25),
                   snapshot_interval=law.slot,max_orders=1,max_messages=1,message_window=law.at(2))


class VisitOrders(NamedTuple):
    """An entry decision and a policy to call on the later delivered book."""
    entry: tuple
    offset: Callable[[PathObservation, Market, str], tuple]


@dataclass(frozen=True)
class ContinuationRound:
    """Condition on the first two completed trades. Carry only settled inventory at renewal."""
    block_seconds: float
    exact_payments: bool = False
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law,ContinuationSession) or not (
                self.block_seconds == env.decision == law.at(law.slots) and
                env.snapshot_interval == law.slot and env.message_window == law.at(2) and
                env.effect_delay == env.observation_delay == law.at(.25)):
            raise ValueError("use the six-slot continuation clock")
        if (env.batch_interval or env.matching!="continuous" or env.max_orders!=1 or env.max_messages!=1
                or env.size_at_depth<=max(3, law.first_lots+law.second_lots) or env.depth_imbalance
                or env.size_benchmark!=env.grid.lot or env.grid.minimum_size>env.grid.lot
                or env.grid.minimum_notional or env.grid.price_origin or env.half_spread!=env.grid.tick
                or any(not isfinite(x) or x<0 or _decimal(x)%_decimal(env.grid.tick)
                       for x in (law.displacement,env.capital_mark,env.news_move))):
            raise ValueError("use a deep, two-tick FIFO book and whole-tick moves")
        tick = _decimal(env.grid.tick)
        center = env.grid.price_index(env.capital_mark, "nearest")
        displacement = env.grid.price_index(law.displacement, "nearest")
        news = env.grid.price_index(env.news_move, "nearest")
        for move in (-news, 0, news):
            for offset in (-displacement, 0, displacement):
                mid = center+move+offset
                for level in (mid-1, mid, mid+1):
                    if _decimal(env.grid.price(level)) != level*tick:
                        raise ValueError("unrepresentable continuation mark or price")
        if any((env.sigma,env.informed_move,env.informed_by_size,env.hit_intercept,env.news_rate,
                env.liquidation_rate,env.funding_cap,env.drift_amplitude,env.reversion,
                env.dislocation,env.displayed_supply,env.passive_priority,env.hedge_depth_recovery)):
            raise ValueError("unmodelled extra dynamics for a continuation visit")
        return tuple((q,s,t) for q in (0,1,-1) for s in (1,-1) for t in (1,-1))

    @staticmethod
    def _deliver(path):
        # Both old external ladders withdraw, then fresh outside depth stands on both sides.
        if path.messages or path.resting or path.account.holds:
            raise ValueError("a ticket survived the service cutoff")
        target = path.project()
        path.book.renew_rival_quotes(target.bid,target.ask,None,path.reducible)
        path.publish_image()
        path.now = float(_decimal(path.now)+_decimal(path.env.observation_delay))
        return path.observation()

    def _opening(self, state, env):
        q,s,t = state
        law = env.customer_demand
        path = _MarketDriver(env,"perpetual",0,False,128,64,False)
        path.account.quantity = path.confirmed_q = env.grid.shares(q)
        path.account.add_cash(*_notional_parts(-path.account.quantity, path.mark()))
        path.now = law.slot
        path.timed_flow.sweep(path,s,law.first_lots)
        path.now = law.at(2)
        path.timed_flow.sweep(path,t,law.second_lots)
        return path, self._deliver(path)

    def observe(self, state, env):
        return self._opening(state,env)[1]

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),state[0]*env.grid.lot

    @staticmethod
    def _window(path, mode, orders, admitted, cutoff, customers):
        if len(orders)>1:
            raise ValueError("only one ticket per service window")
        path.dispatch(orders,mode)
        path.now = path.env.effect_at(path.now)
        path.expire_to(path.now,False)
        if admitted:
            path.execute_due()
        else:
            for _,_,identifier in path.messages.pop(path.now,()):
                path.end_order(identifier,"rejected")
        path.now = cutoff
        path.expire_to(path.now,False)
        for side in customers:
            path.timed_flow.sweep(path,side,1)
        path.expire_to(path.now,True)

    def settle(self, state, env, mode, decision, child, customers, move, admitted, *, lag=0.):
        """One physical cycle. The later callable sees only its dated snapshot and receipts."""
        if not isinstance(decision,VisitOrders) or not callable(decision.offset):
            raise ValueError("a visit needs both entry orders and an offset policy")
        path, _ = self._opening(state,env)
        law = env.customer_demand
        if not law.supports_lag(env, lag, (2,4)):
            raise ValueError("both calls must arrive in time for service")
        start = path.account.grid_equity(path.mark())
        path.now = float(_decimal(path.now)+_decimal(lag))
        self._window(path,mode,decision.entry,True,law.at(3),customers)
        path.now = law.at(4)
        path.timed_flow.sweep(path,child,1)
        path.sweep_mark_move(path.account.quantity,move)
        path.timed_flow.local_shift = child*law.displacement
        close_view = self._deliver(path)
        path.now = float(_decimal(path.now)+_decimal(lag))
        close = decision.offset(close_view._replace(time=path.now),env,mode)
        if any(not order.reduce_only for order in close):
            raise ValueError("only reductions are permitted after repricing")
        self._window(path,mode,close,admitted,law.at(5),(1,-1))
        if path.messages or path.resting or path.account.holds:
            raise ValueError("carry only settled lots across cycles")
        path.now = law.at(5.25)
        path.observation()
        if path.known or path.confirmed_q != path.account.quantity:
            raise ArithmeticError("unreconciled continuation receipts at renewal")
        cash = path.paid_channels(self.channels)
        if not math.isclose(path.account.grid_equity(path.mark(), relative_to=start),math.fsum(cash),
                            rel_tol=1.e-11,abs_tol=1.e-11):
            raise ArithmeticError("continuation wealth does not reconcile")
        return round(path.account.quantity/env.grid.lot),cash

    def branches(self, state, env, mode, decision):
        law = env.customer_demand
        _,s,t = state
        buy = law.buy_probability(s*law.first_lots+t*law.second_lots,exact=self.exact_payments)
        a,xi,j = law.arrival,env.informed_probability,law.exit_admission
        # Rational masses select the calculator's paid-cash checks. Long
        # horizons use the numerical transform on the same branch support.
        if self.exact_payments:
            a,xi,j = map(_band_number,(a,xi,j))
        for child,p in ((1,buy),(-1,1-buy)):
            for customers,f in (((),1-a),((1,-1),a*(1-xi)),((child,),a*xi)):
                for move,count in ((0.,2),(env.news_move,1),(-env.news_move,1)):
                    for accepted,b in ((True,j),(False,1-j)):
                        if not p*f*b:
                            continue
                        q,cash = self.settle(state,env,mode,decision,child,customers,move,accepted)
                        # News has four equally weighted outcomes including two zeros.
                        # The following sign pair is another independent four-way draw.
                        mass = p*f*count*b/16
                        for first in (1,-1):
                            for second in (1,-1):
                                yield MarketBranch((q,first,second),mass,cash,move)


@dataclass(frozen=True)
class PairedSession(PairedCustomer, _ServiceClock):
    """Two opposite external orders, an independent local book shift and dated news."""
    displacement_probability: float

    def __post_init__(self):
        super().__post_init__()
        for name in ("slot", "alignment", "persistence", "late_move", "displacement_probability"):
            value = getattr(self, name)
            if not _reported_number(value):
                raise ValueError("expected finite paired terms")
            object.__setattr__(self, name, _grid_scalar(value))
        if self.slot < .004 or not 0 <= self.displacement_probability <= 1:
            raise ValueError("invalid paired slot or displacement probability")
        self._check_clock(visits=2)

    def early_chance(self, orientation, side):
        a = Fraction(str(self.alignment))
        return a if _side(side)==_side(orientation) else 1-a

    def displacements(self):
        x = _band_number(self.displacement_probability)
        return tuple((w,p) for w,p in ((0,1-x),(1,x/2),(-1,x/2)) if p)


def paired_preset(name, *, displacement_probability, persistence=.94, alignment=.9,
                  late_move=9., slot=30., maker=0., taker=.25, message=1/64,
                  displacement=6, news=2.):
    """A four-slot P1 FIFO book with fresh depth after each service window."""
    law = PairedSession(slot,1,alignment,persistence,late_move,displacement_probability)
    base = _inventory_service_market(maker=maker,taker=taker,message=message,decision=law.at(law.slots))
    return replace(base,name=name,customer_demand=law,half_spread=3.,size_benchmark=1.,
                   size_law=((1,1.),),initial_margin=.2,maintenance_margin=.1,
                   informed_probability=0.,news_move=news,dislocation=displacement,
                   signal_rate=0.,reversion=0.,observation_delay=law.at(.25),effect_delay=law.at(.25),
                   snapshot_interval=slot,max_orders=1,max_messages=1,message_window=slot)


class PairedSettlement(NamedTuple):
    """Paid channels, common move, lot residence and dated outcomes of one complete pair."""
    cash: tuple
    move: float
    exposures: tuple
    prefixes: tuple
    score: int
    sweeps: tuple
    decision_times: tuple

    def prefix(self, seconds):
        """Observe due matches and marks, before a submission at the same instant."""
        if not 0 <= seconds <= self.prefixes[-1][0]:
            raise ValueError("prefix must lie within the service cycle")
        for at,cash,move in reversed(self.prefixes):
            if at < seconds or (at == seconds and at not in self.decision_times):
                return cash,move
        return (0.,)*len(self.cash),0.


@dataclass(frozen=True)
class PairedRound:
    """Carry the hidden orientation, last public score and current signed displacement.

    A prefix retains the full branch's destination solely for a final partial step.
    It cannot be followed by another order before completing that step.
    """
    block_seconds: float
    prefix: Optional[float] = None
    channels = InactivePerpetualAccount.channels
    cold = (0,0,0)

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law,PairedSession) or not (
                self.block_seconds == env.decision == law.at(law.slots) and
                env.snapshot_interval == env.message_window == law.slot and
                env.effect_delay == env.observation_delay == law.at(.25)):
            raise ValueError("use the four-slot paired clock")
        if self.prefix is not None and not 0 <= self.prefix <= self.block_seconds:
            raise ValueError("invalid fractional service horizon")
        if (env.batch_interval or env.matching!="continuous" or env.max_orders!=1 or env.max_messages!=1
                or env.size_at_depth<=2 or env.depth_imbalance or law.lots!=1
                or env.size_benchmark!=env.grid.lot or env.grid.minimum_size>env.grid.lot
                or env.grid.minimum_notional or env.grid.price_origin
                or _decimal(env.half_spread)!=3*_decimal(env.grid.tick)):
            raise ValueError("use a deep, six-tick FIFO book and a one-lot position cap")
        if any((env.sigma,env.informed_move,env.informed_by_size,env.hit_intercept,env.news_rate,
                env.liquidation_rate,env.funding_cap,env.drift_amplitude,env.reversion,
                env.displayed_supply,env.passive_priority,env.hedge_depth_recovery)):
            raise ValueError("unmodelled extra dynamics for paired customers")
        tick = Fraction(str(env.grid.tick))
        a = law.early_chance(1,1)
        loss = Fraction(str(law.late_move))
        if (any(not isfinite(x) or x<0 or Fraction(str(x))%tick
                for x in (env.capital_mark,env.news_move,env.dislocation,loss))
                or any((loss*(1-k)/k)%tick for k in (a,1-a))):
            raise ValueError("use whole ticks for every mark and displacement")
        return (self.cold,)+tuple((h,b,w) for h in (1,-1) for b in (1,-1)
                                  for w,_ in law.displacements())

    @staticmethod
    def _opening(state, env):
        _,b,w = state
        law = env.customer_demand
        path = _MarketDriver(env,"perpetual",0,False,128,64,False)
        # The policy uses only the signed completion score of the previous
        # pair. Represent each score by an opening sell and its dated buy.
        if b:
            path.publish(ScheduledSweep(law.at(1),-1,law.lots))
            path.publish(ScheduledSweep(law.at(2 if b==1 else 3),1,law.lots))
        path.now = law.at(4)
        path.sign["dislocation"] = -w
        return path, ContinuationRound._deliver(path)

    def observe(self, state, env):
        return self._opening(state,env)[1]

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),0.

    def settle(self, state, env, mode, decision, side, timely, news, *, lag=0., orientation=None):
        """Replay one conditioned pair. Only delayed public and private reports reach the policy."""
        if not isinstance(decision,VisitOrders) or not callable(decision.offset):
            raise ValueError("a pair needs entry orders and an offset policy")
        law = env.customer_demand
        h,_,w = state
        if orientation is not None and not _integer(orientation):
            raise ValueError("expected an integer orientation")
        if state==self.cold:
            h = _side(orientation)
        elif orientation is not None and orientation!=h:
            raise ValueError("orientation disagrees with the physical state")
        if (not law.supports_lag(env, lag, (4,5,6))
                or not _reported_number(news) or news not in (0.,env.news_move,-env.news_move)
                or not isinstance(timely, (bool, np.bool_)) or not _integer(side)):
            raise ValueError("invalid paired service lag, side, timeliness or news")
        side = int(side)
        k = law.early_chance(h,side)
        path, view = self._opening(state,env)
        start = last = path.now
        seconds, prefixes, sweeps, decision_times = {}, [], [], []

        def advance(at):
            # Between physical events feed delivery can advance path.now
            # without moving any shares. Count that time in the same holding.
            nonlocal last
            held = round(path.account.quantity/env.grid.lot)
            seconds[held] = seconds.get(held,0.) + float(_decimal(at)-_decimal(last))
            path.now = last = at

        def snapshot():
            t = float(_decimal(path.now)-_decimal(start))
            # A third ticket can leave part of its charge in the ledger's
            # compensation term. Keep it until the final cash comparison.
            cash = path.paid_channels(self.channels)
            prefixes.append((t,cash,path.mark()-path.initial_mark))

        for slot in (1,2,3):
            advance(_add_units(path.now,lag))
            orders = decision.entry if slot==1 else decision.offset(view._replace(time=path.now),env,mode)
            if state==self.cold and orders:
                raise ValueError("the initial pair is observation only")
            if len(orders)>1 or (slot>1 and any(not order.reduce_only for order in orders)):
                raise ValueError("one ticket per window and only reductions after entry")
            path.dispatch(orders,mode)
            snapshot()
            decision_times.append(prefixes[-1][0])
            advance(env.effect_at(path.now))
            path.expire_to(path.now,False)
            path.execute_due()
            snapshot()
            advance(law.at(4+slot))
            path.expire_to(path.now,False)
            if slot==1:
                path.timed_flow.sweep(path,-side,law.lots)
                path.sweep_mark_move(path.account.quantity,news)
            elif slot==2:
                path.timed_flow.pair_cutoff(path,side,timely,k)
            elif not timely:
                path.timed_flow.sweep(path,side,law.lots)
            path.expire_to(path.now,True)
            snapshot()
            if slot==3 and path.account.quantity:
                raise ValueError("the paired service must settle flat before the next opening")
            path.sign["dislocation"] = w if slot==1 else 0
            view = ContinuationRound._deliver(path)
            sweeps.extend(view.scheduled_sweeps)
        if view.inventory or view.orders:
            raise ArithmeticError("private receipts did not clear the account")
        advance(_add_units(start,self.block_seconds))
        snapshot()
        if (len(sweeps)!=2 or sweeps[0].source!=law.at(5)
                or sweeps[1].source not in (law.at(6),law.at(7))
                or sweeps[0].taker_side!=-sweeps[1].taker_side
                or any(report.lots!=law.lots for report in sweeps)):
            raise ArithmeticError("missing or inconsistent public pair")
        score = -sweeps[0].taker_side*(1 if sweeps[1].source==law.at(6) else -1)
        _,cash,move = prefixes[-1]
        if not math.isclose(path.account.equity(path.mark())-path.initial_nav,math.fsum(cash),
                            rel_tol=1.e-11,abs_tol=1.e-11):
            raise ArithmeticError("paired wealth does not reconcile")
        return PairedSettlement(cash,move,tuple(seconds.items()),tuple(prefixes),score,
                                tuple(sweeps),tuple(decision_times))

    def branches(self, state, env, mode, decision, *, prefix=None):
        law = env.customer_demand
        r = _band_number(law.persistence)
        duration = self.prefix if prefix is None else prefix
        half = Fraction(1, 2)
        orientations = ((1,half),(-1,half)) if state==self.cold else ((state[0],1),)
        moves = ((0.,half),(env.news_move,half/2),(-env.news_move,half/2)) if env.news_move else ((0.,1),)
        shifts = law.displacements()
        for h,p in orientations:
            for side in (1,-1):
                k = law.early_chance(h,side)
                for timely,t in ((True,k),(False,1-k)):
                    for news,v in moves:
                        result = self.settle(state,env,mode,decision,side,timely,news,orientation=h)
                        cash,move = (result.cash,result.move) if duration is None else result.prefix(duration)
                        for nxt,a in ((h,r),(-h,1-r)):
                            for w,b in shifts:
                                if a:
                                    yield MarketBranch((nxt,result.score,w),p*half*t*v*a*b,cash,move)


class _ScheduledFIFO(_ServiceClock):
    """Fixed, signed whole-lot services with decimal prices and payments."""


@dataclass(frozen=True)
class TurnoverSession(_ScheduledFIFO):
    """One urgent transfer followed by two possible disposal windows."""
    slots = 6
    slot: float
    large_probability: float

    def __post_init__(self):
        if (not _reported_number(self.slot) or _band_number(self.slot) < Fraction(1, 250)
                or not _band_input(self.large_probability) or not 0 <= self.large_probability <= 1):
            raise ValueError("invalid turnover calendar or opening flow")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        object.__setattr__(self, "large_probability", _grid_scalar(self.large_probability))
        self._check_clock()

    def outcomes(self, env):
        r = _band_number(self.large_probability)
        half = Fraction(1, 2)
        for side in (-1, 1):
            for distance in (2, 3):
                for opening, p in ((1, 1-r), (4, r)):
                    for volume, w in env.size_law:
                        bad = _band_number(env.informed_chance(volume))
                        for early, t in ((0, half/2), (3, half/2), (4, half)):
                            for news, b in ((0, half), (-1, bad/2), (1, (1-bad)/2)):
                                if p*b:
                                    yield (side, distance, opening, volume, early, news), p*_band_number(w)*t*b/4


def turnover_preset(name, *, large_probability, toxicity=.125, move=5., slot=20.,
                    maker=.125, taker=.25, message=1/16):
    """Balanced public trades can precede different mark risks at the same fresh book."""
    law = TurnoverSession(slot, large_probability)
    if not _band_input(toxicity) or not 0 <= toxicity <= 1:
        raise ValueError("invalid adverse probability")
    toxicity = _band_number(toxicity)
    base = _inventory_service_market(maker=maker, taker=taker, message=message, decision=law.at(6))
    return replace(base, name=name, customer_demand=law, half_spread=.5, size_benchmark=2.,
                   size_at_depth=2, size_law=((2, .25), (4, .5), (8, .25)),
                   informed_probability=toxicity, informed_by_size=((4, (1+toxicity)/2), (8, 1.)),
                   initial_margin=.2, maintenance_margin=.1, news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., observation_delay=law.at(.25),
                   effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=1, max_messages=1, message_window=law.slot)


class TurnoverWindow(NamedTuple):
    """Local record when reserving a callback, before receiving any execution reports."""
    touch: Touch
    mark: float
    inventory: float
    last_fill: Optional[OrderNotice]
    ticket: Optional[KnownOrder]
    customer_window: Optional[CustomerWindow] = None


class TurnoverView(NamedTuple):
    report: PathObservation
    balance: int
    previous: Optional[TurnoverWindow] = None
    lag: Optional[float] = None


def _turnover_notice(note, maximum=2):
    """Check a completed fill retained from a previous appointment."""
    return (isinstance(note, OrderNotice) and _reported_number(note.source)
            and all(_integer(n) for n in (note.identifier, note.side, note.tick, note.fill_lots, note.remaining))
            and note.identifier > 0 and note.side in (-1, 1) and 1 <= note.fill_lots <= maximum
            and not note.remaining and isinstance(note.status, str) and note.status in ("maker_fill", "taker_fill")
            and _reported_number(note.fee_cash) and _reported_number(note.penalty_cash)
            and not note.penalty_cash)


def _same_receipt(actual, expected):
    """Compare typed feed fields without NumPy narrowing the expected value."""
    if expected is None:
        return actual is None
    if type(actual) is not type(expected):
        return False
    for field, x, y in zip(expected._fields, actual, expected):
        if field in ("source", "fee_cash", "penalty_cash"):
            if not _reported_number(x) or _grid_scalar(x) != _grid_scalar(y):
                return False
        elif _integer(y):
            if not _integer(x) or int(x) != int(y):
                return False
        elif type(x) is not type(y) or x != y:
            return False
    return True


@lru_cache(maxsize=128)
def _turnover_slices(kind, side, lots, direction, customer, matched):
    """Relative ticks and lots for the finite menu of completed windows.

    The earlier touch was one tick wide with two older lots on both
    sides. Any eligible IOC fits there. The customer acts before expiry.
    Only these anonymous FIFO slices are invariant to price and time.
    """
    book = _PathQueueBook(Touch(0, 1, 2, 2), 2, 16)
    prints = []
    filled = 0

    def execute(sign, amount, stage):
        def record(owner, price, size):
            nonlocal filled
            prints.append((stage, sign, price, size))
            if owner or stage == 0:
                filled += size
        book.sweep(sign, amount, None, stage == 0, record, lambda key, n: n)

    def normalize():
        shift = book.normalization_shift()
        if shift:
            book.reanchor(book.anchors[1]+shift, book.anchors[-1]+shift, None, None)

    if kind == "ioc":
        execute(side, lots, 0)
        normalize()
    elif kind == "post_only":
        tick = int(side == -1)
        book.join(side, tick, 1, lots)
    execute(direction, customer, 1)
    if kind == "post_only" and filled < lots:
        book.delete(side, tick, 1)
    normalize()
    for sign in (1, -1):
        execute(sign, matched, 2)
        normalize()
    return tuple(prints), filled


def turnover_receipts(view, env, previous, expected, submitted, cutoff, pair, direction, customer, matched):
    """Reconcile one delivered FIFO window with the actual submission and published groups.

    The two later sweeps are outside trades. Customer prints can include
    the dealer. No future customer or market state enters this check.
    """
    kind, side, n = (expected.kind, expected.side, expected.lots) if expected else (None, 0, 0)
    slices, filled = _turnover_slices(kind, side, n, direction, customer, matched)
    return _window_receipts(view, env, previous, expected, submitted, cutoff, slices, filled, pair)


def capacity_receipts(view, env, expected, submitted, cutoff, urgent):
    """Infer only prints observable at the protected price, never an unfilled arrival."""
    old = view.previous
    trades = view.trades
    if not isinstance(trades, tuple) or len(trades) > 2:
        return None
    direction = int(old.customer_window.side)
    n = expected.lots if expected else 0
    take = expected and expected.kind == "ioc"
    depth = 3
    level = old.touch.ask-old.touch.bid if direction > 0 else 0
    prints = []
    filled = 0
    if urgent:
        # A missing five-lot print is compatible with an arrival only
        # when the protected book would have failed the full-size test.
        if take or n not in (0, 2):
            return None
        if trades:
            if not n or not old.customer_window.arrival_probability:
                return None
            prints.append((1, direction, level, depth))
            filled = n
        elif n and old.customer_window.arrival_probability == 1:
            return None
    else:
        if take:
            prints.append((0, -direction, level-direction, n))
            filled = n
        if len(trades) <= len(prints) or not isinstance(trades[len(prints)], PublicTrade):
            return None
        size = trades[len(prints)].lots
        r = env.customer_demand.regular
        if not _integer(size) or not (size == 1 and r < 1 or size == depth and r > 0):
            return None
        prints.append((1, direction, level, int(size)))
        if not take and size == depth:
            filled = n
    if filled and not take:
        prints.append((1, direction, level, filled))
    return _window_receipts(view, env, old, expected, submitted, cutoff, prints, filled)


def _window_receipts(view, env, previous, expected, submitted, cutoff, slices, filled, pair=None):
    """Check the retained ticket, FIFO prints, book changes, notices and resulting position."""
    trades, events, notes = view.trades, view.book_events, view.notices
    if (not all(isinstance(rows, tuple) for rows in (trades, events, notes))
            or len(trades) > 12 or len(events) > 2 or len(notes) > 3):
        return None
    known = previous.ticket
    if expected is None:
        if known is not None:
            return None
    elif (not isinstance(known, KnownOrder) or not _integer(known.identifier) or known.identifier <= 0
          or previous.last_fill and int(known.identifier) <= int(previous.last_fill.identifier)
          or not _reported_number(known.submitted) or _grid_scalar(known.submitted) != submitted
          or not _integer(known.remaining) or known.remaining != expected.lots
          or known.status != "pending" or known.cancel_due is not None
          or not isinstance(known.order, Instruction) or not _integer(known.order.side)
          or not _integer(known.order.limit) or not _integer(known.order.lots)
          or type(known.order.reduce_only) is not bool
          or not _reported_number(known.order.good_through)
          or _grid_scalar(known.order.good_through) != cutoff or known.order != expected):
        return None
    effect = env.effect_at(submitted)
    bid = previous.touch.bid
    kind, side, n = (expected.kind, expected.side, expected.lots) if expected else (None, 0, 0)
    dates = effect, cutoff, pair
    if len(trades) != len(slices):
        return None
    for trade, (stage, sign, offset, size) in zip(trades, slices):
        if (not isinstance(trade, PublicTrade) or not _reported_number(trade.source)
                or _grid_scalar(trade.source) != dates[stage]
                or not _integer(trade.taker_side) or int(trade.taker_side) != sign
                or not _integer(trade.tick) or int(trade.tick) != bid+offset
                or not _integer(trade.lots) or int(trade.lots) != size):
            return None
    updates, notices = [], []
    latest = previous.last_fill
    position = _band_number(previous.inventory)
    passive = 0
    if expected:
        key = int(known.identifier)
        post = kind == "post_only"
        tick = previous.touch.ask if (side == -1) == post else bid
        if post:
            if expected.limit != tick:
                return None
            passive = filled
            updates.append(PublicBookEvent(effect, "add", side, tick, n))
            notices.append(OrderNotice(effect, key, "live", side, None, 0, n))
        if filled:
            units = filled*_band_number(env.grid.lot)
            position += side*units
            fee = env.maker_fee if post else env.taker_fee
            latest = OrderNotice(cutoff if post else effect, key, "maker_fill" if post else "taker_fill",
                                 side, tick, filled, n-filled, float(units*_band_number(fee)))
            notices.append(latest)
        if post and filled < n:
            notices.append(OrderNotice(cutoff, key, "expired", side, None, 0, 0))
            updates.append(PublicBookEvent(cutoff, "cancel", side, tick, n-filled))
    if (len(events) != len(updates) or len(notes) != len(notices)
            or not all(map(_same_receipt, events, updates)) or not all(map(_same_receipt, notes, notices))
            or not _same_receipt(view.last_fill, latest) or _band_number(view.inventory) != position):
        return None
    return filled, passive


@dataclass(frozen=True)
class _ScheduledRound:
    """Shared renewal, receipt, cutoff and reconciliation for dated FIFO appointments."""
    block_seconds: float
    channels = InactivePerpetualAccount.channels

    def observe(self, state, env):
        if state != 0:
            raise ValueError("begin before the opening book with zero position and balance")
        return env.customer_demand

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels), 0., np.zeros((2, 2)), 0.

    def deliver(self, path, slot, bid, ask, lag, *, thin=0):
        path.book.renew_rival_quotes(bid, ask, None, path.reducible)
        if thin:
            tick = path.book.outside_best(thin)
            path.book.cancel_outside(thin, tick, path.env.size_at_depth//2, path.rank_rng)
        path.publish_image()
        path.advance_price(_add_units(path.env.customer_demand.at(slot+.25), lag))
        return path.observation()

    def submit(self, path, mode, slot, orders, *, withdraw=False, cutoff=None):
        env = path.env
        if len(orders) > 1 or any(o.size > env.size_benchmark for o in orders):
            raise ValueError("one instruction within the funded clip per window")
        path.dispatch(orders, mode)
        due = env.effect_at(path.now)
        if withdraw:
            # Retire the displayed levels even on an abstention, before equal-time effects.
            when = env.customer_demand.at(slot+.5)
            if not path.now <= when <= due:
                raise ValueError("withdrawal must fall between dispatch and effect")
            path.advance_price(when)
            for side in (1, -1):
                for _ in range(2):
                    _remove_inside(path, side, "cancel")
        path.advance_price(due)
        path.expire_to(path.now, False)
        path.execute_due()
        if cutoff is None:
            cutoff = env.customer_demand.at(slot+env.customer_demand.cutoff_quarters/4)
        path.advance_price(cutoff)
        path.expire_to(path.now, False)

    def close(self, path):
        path.advance_price(self.block_seconds)
        path.observation()
        if path.known or path.confirmed_q != path.account.quantity:
            raise ArithmeticError("unreconciled terminal notices")
        cash = path.paid_channels(self.channels)
        if not math.isclose(path.account.equity(path.mark())-path.initial_nav, math.fsum(cash),
                            rel_tol=1.e-11, abs_tol=1.e-11):
            raise ArithmeticError("visit wealth does not reconcile")
        return cash, _add_units(path.mark(), -path.initial_mark), path.inventory_seconds, path.account.quantity

    def branches(self, state, env, mode, decision):
        for outcome, p in env.customer_demand.outcomes(env):
            cash, move, _, residual = self.settle(env, mode, decision, *outcome)
            if residual:
                raise ValueError("unmatched lots require a continuing inventory state")
            yield MarketBranch(0, p, cash, move)

    def check_incentive_book(self, env, extra_ticks):
        law = env.customer_demand
        if (env.reward_period != law.at(4) or env.tier_period != law.at(4)
                or env.message_window != law.slot or env.max_orders != 1
                or env.size_benchmark != env.grid.units(2)):
            raise ValueError("expected four-slot incentive periods")
        self.check_service_book(env, extra_ticks)

    def check_service_book(self, env, extra_ticks, *, messages=1, priority=False):
        law = env.customer_demand
        if not (self.block_seconds == env.decision == law.at(law.slots)
                and env.snapshot_interval == law.slot and env.observation_delay == (.02 if priority else law.at(.25))
                and .001 <= env.effect_delay <= law.at(.5)):
            raise ValueError("expected synchronized appointments and matching cutoffs")
        g = env.grid
        if (env.batch_interval or env.matching != "continuous" or env.max_messages != messages
                or env.depth_imbalance or env.size_at_depth != 6 or env.size_law != ((1, 1.),)
                or g.minimum_size > g.lot or g.minimum_notional or g.price_origin
                or env.half_spread != g.tick or _decimal(env.capital_mark) % _decimal(g.tick)
                or env.news_move < 0 or _decimal(env.news_move) % _decimal(g.tick)
                or not g.can_report_lots(6) or not g.can_report_half_ticks(
                    abs(_decimal(env.capital_mark))+_decimal(env.news_move)+extra_ticks*_decimal(g.tick))
                or env.maker_fee != env.taker_fee or env.maker_fee < 0 or env.new_cost < 0):
            raise ValueError("expected a whole-tick six-deep book and equal base fees")
        if any((env.sigma, env.informed_by_size, env.informed_move, env.hit_intercept,
                env.news_rate, env.liquidation_rate, env.funding_cap, env.drift_amplitude,
                env.reversion, env.dislocation, env.displayed_supply, env.passive_priority and not priority,
                env.hedge_depth_recovery)):
            raise ValueError("unexpected market process on the service calendar")


class _AggregatedRound(_ScheduledRound):
    """Retain the full execution record until the last live order has settled."""

    def branches(self, state, env, mode, decision):
        """Sum exact path weights only after matching, preserving every cash leg and price move."""
        masses = {}
        for branch in super().branches(state, env, mode, decision):
            key = branch.cash, branch.price_move
            masses[key] = masses.get(key, 0)+branch.weight
        for (cash, move), p in masses.items():
            yield MarketBranch(0, p, cash, move)


@dataclass(frozen=True)
class DrawdownSession(_ScheduledFIFO):
    """Two opposing customer appointments and one anonymous closing sweep."""
    arrival: Fraction
    second: Fraction
    follow: Fraction
    slot = 240
    slots = 3
    cutoff_quarters = 3

    def __post_init__(self):
        for name in ("arrival", "second", "follow"):
            value = getattr(self, name)
            if not _band_input(value) or not 0 <= value <= 1:
                raise ValueError("invalid customer probability")
            object.__setattr__(self, name, _band_number(value))
        if not self.second:
            raise ValueError("finite reach slope required")
        self._check_clock()

    def touch(self, mark_tick, side):
        """Side is the eligible *dealer* sign. The closing sign is hidden."""
        if not side:
            return Touch(mark_tick-4, mark_tick+4, 2, 2)
        mid = mark_tick-3*_side(side)
        return Touch(mid-1, mid+1, 2, 2)

    def events(self, side, second):
        """Depth at effect, later sweep size, dealer sign and innovation sign."""
        for e in ((side,) if side else (-1, 1)):
            for n, w in ((0, 1-self.arrival), (1, self.arrival*(1-second)),
                         (2, self.arrival*second)):
                if not w:
                    continue
                follow = self.follow if side and n else 1
                for swept, p in ((n, follow), (0, 1-follow)):
                    if p:
                        for sign in (-1, 1):
                            yield (n, swept, e, sign), w*p/(2 if side else 4)


def drawdown_preset(name, *, arrival, second, follow, move=4, adverse=1,
                    fee=.125, message=.0625):
    """One P1 contract, whole ticks, firm outside reservations and dated equity."""
    law = DrawdownSession(arrival, second, follow)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.slot)
    return replace(base, name=name, customer_demand=law, size_benchmark=2., size_at_depth=2,
                   kappa=-log(float(law.second)), size_law=((1, 1-law.second), (2, law.second)),
                   informed_probability=1., informed_move=adverse, news_move=move,
                   dislocation=0., reversion=0., signal_rate=0., max_messages=2, max_orders=2,
                   initial_margin=.2, maintenance_margin=.1, snapshot_interval=law.slot)


class DrawdownWindow(NamedTuple):
    """Current statement plus distinct earlier statement dates and balances in this window."""
    time: float
    source: float
    mark: float
    inventory: float
    equity: Fraction
    touch: Touch
    earlier: tuple
    served: bool
    pending: tuple = ()
    stopped: bool = False


class DrawdownStep(NamedTuple):
    position: int
    cash: tuple
    move: Fraction
    fill_quarter: int
    probability: Fraction


@dataclass(frozen=True)
class DrawdownRound(_ScheduledRound):
    """Conditional window kernel. The closing position becomes the next opening position."""

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, DrawdownSession) or self.block_seconds != law.at(3):
            raise ValueError("expected a complete risk window")
        g = env.grid
        if (env.decision != law.slot or env.snapshot_interval != law.slot
                or env.message_window != law.slot or env.observation_delay != law.at(.25)
                or env.effect_delay != law.at(.25) or env.matching != "continuous" or env.batch_interval
                or g.price_origin or g.minimum_notional or g.minimum_size > g.lot
                or env.max_orders != 2 or env.max_messages != 2 or env.size_at_depth != 2
                or env.size_benchmark != g.units(2) or env.half_spread != g.price(2)
                or env.maker_fee != env.taker_fee or min(env.maker_fee, env.new_cost) < 0
                or not g.can_report_lots(2) or env.informed_probability != 1
                or env.size_law != ((1, 1-law.second), (2, law.second))
                or env.kappa != -log(float(law.second))/g.tick):
            raise ValueError("inconsistent drawdown appointment, price or size law")
        if any((env.sigma, env.news_rate, env.liquidation_rate, env.funding_cap,
                env.hit_intercept, env.drift_amplitude, env.informed_by_size, env.reversion,
                env.dislocation, env.passive_priority, env.displayed_supply, env.hedge_depth_recovery)):
            raise ValueError("unexpected intervening market process")
        for value in (env.capital_mark, env.news_move, env.informed_move):
            if not _reported_number(value) or value < 0 or _band_number(value) % _band_number(g.tick):
                raise ValueError("all published marks must lie on the whole-tick grid")
        return (0, -1, 1, -2, 2)

    def observe(self, state, env):
        if not _integer(state) or state not in self.states(env):
            raise ValueError("invalid opening position")
        return env.customer_demand

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels), 0., np.zeros((2, 2)), state*env.grid.lot

    @staticmethod
    def menu(phase, side, q, mode, limit):
        if phase < 2:
            for n in range(1+min(limit, 2-side*q)):
                yield (n, 0) if side == 1 else (0, n)
        elif mode == "taker":
            yield 0, 0
        else:
            for buy in range(1+min(limit, 2-q)):
                for sell in range(1+min(limit, 2+q)):
                    yield buy, sell

    @staticmethod
    @lru_cache(maxsize=16384)
    def steps(env, mode, side, q, sizes, forecast):
        """Settle at relative prices. Dealer size does not change the outside flow or mark."""
        law, g = env.customer_demand, env.grid
        second, move, adverse = forecast
        tick, lot = _band_number(g.tick), _band_number(g.lot)
        fee = _band_number(env.maker_fee)
        book = law.touch(0, side)
        total = {}
        for (depth, swept, e, sign), p in law.events(side, second):
            dx = tick*(sign*move - (e*adverse if depth else 0))
            take = side and mode != "maker"
            n = sizes[0 if e == 1 else 1]
            price = -e*(2 if take or not side else 3)
            quantity = min(n, depth if take else swept)
            pieces = fill_attribution(q*lot, e*quantity*lot, price*tick, (book.bid+book.ask)*tick/2,
                                      0, dx, fee, decimal_bill=True)
            pieces["messages"] = -sum(n > 0 for n in sizes)*_band_number(env.new_cost)
            cash = tuple(pieces.get(key, 0) for key in DrawdownRound.channels)
            key = q+e*quantity, cash, dx, 2 if take else 3
            total[key] = total.get(key, 0)+p
        return tuple(DrawdownStep(*key, p) for key,p in total.items())

    @staticmethod
    def forecast(env):
        tick = _band_number(env.grid.tick)
        return (env.customer_demand.second, _band_number(env.news_move)/tick,
                _band_number(env.informed_move)/tick)

    @staticmethod
    def submitted(view, env, mode, side, q, intents):
        """Require actual protected orders at the contracted prices before applying the size law."""
        sizes = [0, 0]
        m = env.grid.price_index(view.mark, "nearest")
        for intent in intents:
            e = intent.side
            if (e not in (-1, 1) or side and side != e or intent.reduce_only or intent.priority_rate
                    or intent.good_through != view.source+3*env.decision/4
                    or intent.expiry_clock != "time"):
                raise ValueError("ineligible appointment instruction")
            role = "ioc" if side and mode != "maker" else "post_only"
            level = m-e*(3 if side and role == "post_only" else 2)
            order = mode_order(mode, e, intent.reservation, intent.size, view.touch, env.grid,
                               env.trading_fee("maker"), env.trading_fee("taker"),
                               good_through=intent.good_through)
            k = 0 if e == 1 else 1
            if (order is None or order.kind != role or order.limit != level or sizes[k]
                    or not 1 <= order.lots <= min(2, 2-e*q)):
                raise ValueError("wrong reservation, quantity or execution role")
            sizes[k] = order.lots
        return tuple(sizes)

    def visits(self, state, env, mode, decision, *, until=None, trace=None, close=None):
        """Enumerate paid histories through a real time within a window, retaining earlier highs."""
        law, g = env.customer_demand, env.grid
        h = law.slot
        if until is None:
            until = self.block_seconds
        if not 0 < until <= self.block_seconds:
            raise ValueError("prefix outside the risk window")
        unit = _band_number(g.cash_unit)
        start = 500*unit
        opening = g.price_index(env.capital_mark, "nearest")
        truth = self.forecast(env)

        def walk(i, side, q, earlier, served, cash, mark, prob):
            source = i*h
            equity = start+sum(cash)
            if i == 3 or until < source+h/4:
                yield MarketBranch(q, prob, cash, g.price(mark-opening))
                return
            view = DrawdownWindow(source+h/4, source, g.price(mark), g.shares(q), equity,
                                  law.touch(mark, side), earlier, served)
            orders = decision(view, env, mode)
            sizes = self.submitted(view, env, mode, side, q, orders)
            if trace is not None:
                trace(view, sizes, prob)
            served = served or any(sizes)
            if i == 1 and not served:
                raise ValueError("service obligation missed")
            steps = self.steps(env, mode, side, q, sizes, truth)
            if close is not None and i == 2:
                if until != self.block_seconds:
                    raise ValueError("closing expectations require a whole window")
                close(view, prob, cash, steps)
                return
            for step in steps:
                weight = prob*step.probability
                if until < source+h:
                    executed = until >= source+step.fill_quarter*h/4
                    keep = ("spread", "fees", "fair_value_basis", "messages") if executed else ("messages",)
                    partial = tuple(c+(x if k in keep else 0)
                                    for c,x,k in zip(cash,step.cash,self.channels))
                    yield MarketBranch(step.position if executed else q, weight, partial,
                                       g.price(mark-opening))
                    continue
                updated = tuple(a+b for a,b in zip(cash,step.cash))
                level = mark+int(step.move/_band_number(g.tick))
                yield from walk(i+1, -side if i == 0 else 0, step.position,
                                earlier+((source, equity),), served, updated, level, weight)

        for sign in (-1, 1):
            yield from walk(0, sign, state, (), False, (0,)*len(self.channels), opening, Fraction(1, 2))

    def branches(self, state, env, mode, decision):
        masses = {}
        for q,p,cash,move in self.visits(state, env, mode, decision):
            key = q, cash, move
            masses[key] = masses.get(key, 0)+p
        for (q,cash,move), p in masses.items():
            yield MarketBranch(q, p, cash, move)

    def mean_rows(self, env, mode, decision):
        """Transition and conditional mean cash only. Average after the last actual decision."""
        states = self.states(env)
        rows = np.zeros((len(states), len(states)+1), dtype=object)
        summaries = {}
        for row, state in zip(rows, states):
            def close(view, prob, cash, steps):
                if steps not in summaries:
                    end = np.zeros(len(states)+1, dtype=object)
                    for step in steps:
                        end[states.index(step.position)] += step.probability
                        end[-1] += step.probability*sum(step.cash)
                    summaries[steps] = end
                row[:] += prob*summaries[steps]
                row[-1] += prob*sum(cash)
            for _ in self.visits(state, env, mode, decision, close=close):
                pass
        if not all(sum(row[:-1]) == 1 for row in rows):
            raise ArithmeticError("missing terminal probability")
        return rows

    def timing(self, env, mode, policy):
        """Opening-statement regressions and calendar-time positions, from flat."""
        states = self.states(env)
        indices, full = compile_policy(self, states, env, mode, policy)._reachable_kernel([0])
        pi = full.stationary()
        decision = policy(env.customer_demand, env, mode)
        # Between two successive possible fills inventory equals the inventory
        # before the second. Join the closing position to the next window's
        # opening via stationarity, even on paths with no late service.
        quarters = (3, 3, 3) if mode == "maker" else (2, 2, 3)
        held = {}
        controls = {}
        for i, weight in zip(indices, pi):
            def count(view, sizes, mass):
                phase = int(view.source // env.customer_demand.slot)
                span = 4 + quarters[phase] - quarters[phase-1]
                q = view.inventory
                held[q] = held.get(q, 0.) + weight*float(mass)*span/12
                controls[view] = sizes
            for _ in self.visits(states[i], env, mode, decision, trace=count):
                pass

        def reverse(view):
            m = 2*env.capital_mark-view.mark
            sign = 0 if len(view.earlier) == 2 else (-1 if view.touch.ask < view.mark/env.grid.tick else 1)
            tick = env.grid.price_index(m, "nearest")
            return view._replace(inventory=-view.inventory, mark=m,
                                 touch=env.customer_demand.touch(tick, sign))

        # Check the implemented tie rule at every reachable history. The
        # physical sign reversal preserves cash but negates reference moves.
        symmetric = all(controls.get(reverse(view)) == sizes[::-1] for view, sizes in controls.items())
        if symmetric:
            groups = sorted(set(abs(states[i]) for i in indices))
            mixes = [[Fraction(int(abs(states[i]) == q), 2 if q else 1) for i in indices]
                     for q in groups]
        else:
            mixes = np.eye(full.n, dtype=object)

        def regression(horizon):
            n, remainder = divmod(_decimal(horizon), _decimal(self.block_seconds))
            n = int(n)
            if not remainder:
                return joint_convexity(full, horizon, pi)
            # This is the terminal factor times a column of ones. Its ending
            # holdings need not belong to the set of window-opening holdings.
            rows = []
            for j, i in enumerate(indices):
                totals = {}
                for _, p, cash, move in self.visits(states[i], env, mode, decision, until=remainder):
                    totals[cash, move] = totals.get((cash, move), 0) + p
                rows.extend((j, j, p, cash, move) for (cash, move), p in totals.items())
            prefix = AdditiveKernel(full.n, *zip(*rows), labels=full.labels,
                                    inventory=full.inventory, block_seconds=self.block_seconds)
            if not n:
                return joint_convexity(prefix, self.block_seconds, pi)
            product = PeriodicKernel({"window": full, "end": prefix}, [("window", n), ("end", 1)])
            return joint_convexity(product, (n+1)*self.block_seconds, pi)

        def convexity(horizon):
            result = regression(horizon)
            if symmetric and "beta" in result:
                result["beta"] = 0.
            return result

        return dict(calendar_inventory=held, inventory_extrema=max(map(abs, held)),
                    convexity_at=convexity,
                    roi_options={d: dict(cash_mixtures=mixes, max_enumeration_ops=0,
                                         max_lattice_bins=524288, wrap_tolerance=1.e-14,
                                         lattice_loss_cutoff=.5) for d in (1, 30)})


def ordered_service_close(env, mode, policy, first):
    """One conditional closing experiment after two compulsory, paid P1 fills.

    Replay the open account under FIFO. Integrate only over the last, independent
    appointment. Return the signed closing quantity, gain and worst dated drop.
    """
    model = DrawdownRound(720)
    model.states(env)
    if (mode not in ("maker", "mixed") or env.grid.tick != 1 or env.grid.lot != 1
            or env.capital_mark != 100 or env.informed_move or env.news_move != 4):
        raise ValueError("expected the funded closing comparison in tick-lots")
    path = _MarketDriver(env, "perpetual", 131, True, 512, 64, True)
    path.account.add_cash(500-path.account.equity(path.mark()))
    path.initial_nav = 500
    history = []
    e = _side(first)
    for i, mark in enumerate((100, 108, 100)):
        t = i*env.decision
        path.advance_price(t)
        path.sweep_mark_move(path.account.quantity, mark-path.mark())
        view = model.deliver(path, i, 96, 104, 0.)
        image = view.image
        if view.orders or view.confirmed_stop or image.source != t or image.perp_mark != mark:
            raise ArithmeticError("unsettled prefix at closing comparison")
        equity = Fraction(image.account.margin_equity)
        if i < 2:
            side = e if not i else -e
            level = 100-2*side
            order = QuoteIntent(side, level+side*env.maker_fee, 1., good_through=t+180)
            model.submit(path, mode, i, (order,))
            path.sweep_volume(-side, 1, level, False, path.outer_execution(-side, 100))
            path.expire_to(path.now, True)
            path.settle_liquidation()
            if path.account.quantity != (0 if i else e) or path.account.stopped:
                raise ArithmeticError("missing compulsory fill")
            history.append((t, equity))
    if view.inventory or view.prior_marks != (100, 108):
        raise ArithmeticError("inconsistent final information")
    window = DrawdownWindow(view.time, t, mark, view.inventory, equity, image.touch,
                            tuple(history), True, view.orders, view.confirmed_stop)
    orders = policy(window, env, mode)
    sizes = model.submitted(window, env, mode, 0, 0, orders)
    for step in model.steps(env, mode, 0, 0, sizes, model.forecast(env)):
        balances = [w for _, w in history]+[equity, equity+sum(step.cash)]
        maximum = max(max(balances[:j+1])-w for j, w in enumerate(balances))
        yield step.probability, step.position, balances[-1]-500, maximum


@dataclass(frozen=True)
class ProbeSession(_ScheduledFIFO):
    """A private admission decision and two signed, price-sensitive opportunities."""
    distance: int
    activity: Fraction
    early: Fraction
    survival: Fraction
    late: Fraction
    reach: Fraction
    admission: Fraction = Fraction(3, 4)
    slot = 80
    slots = 3
    cutoff_quarters = 3

    def __post_init__(self):
        if not _integer(self.distance) or not 0 <= self.distance <= 6:
            raise ValueError("late concession outside the posted menu")
        object.__setattr__(self, "distance", int(self.distance))
        for name in ("activity", "early", "survival", "late", "reach", "admission"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid probe probability")
            object.__setattr__(self, name, _band_number(x))
        if not 0 < self.reach < 1:
            raise ValueError("finite positive decay required")
        self._check_clock()

    def touch(self, stage, mark, side):
        if stage == 2:
            return Touch(mark-1, mark+1, 2, 2)
        near = mark-side*(1 if not stage else self.distance)
        low, high = sorted((near, near-3*side))
        n = stage+1
        return Touch(low, high, n, n)

    def responses(self, d, reach):
        """Joint report weights under adverse and favorable signs, conditional on each sign."""
        if d == 0:
            return {"idle": (1, 1)}
        if d not in (1, 2, 3):
            raise ValueError("unknown diagnostic price")
        a = self.admission
        bad = self.activity*(self.survival, self.early, self.early*reach)[d-1]
        good = bad*reach**(1+(d == 3))
        return {"denied": (1-a, 1-a), "hit": (a*bad, a*good),
                "miss": (a*(1-bad), a*(1-good))}

    def available(self, index, reach):
        """Mass at zero, one or two lots at the tested late price, before clipping."""
        if index == -1:
            return (1, 0, 0)
        if index not in (0, 1, 2):
            raise ValueError("unknown late price")
        p = self.activity*(self.survival, self.late, self.late*reach)[index]
        return 1-p, p/4, 3*p/4


def probe_preset(name, *, distance, activity, early, survival, late, reach, adverse, move,
                 fee=.125, message=.125):
    law = ProbeSession(distance, activity, early, survival, late, reach)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(3))
    return replace(base, name=name, customer_demand=law, half_spread=1.5, size_benchmark=2.,
                   size_at_depth=2, size_law=((1, .25), (2, .75)), kappa=-log(float(law.reach)),
                   informed_probability=.5, informed_move=adverse, news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., max_orders=1, max_messages=1, initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   observation_delay=law.at(.25), effect_delay=law.at(.25))


class ProbeReport(NamedTuple):
    """One reconciled instruction. The print and the private notice cover the same fill."""
    submitted: float
    order: Instruction
    live: Optional[float]
    final: float
    denied: bool
    trade: Optional[PublicTrade]
    fee: float


class ProbeWindow(NamedTuple):
    """A dated outside image and the terminal records for all earlier slots in this visit."""
    time: float
    source: float
    side: int
    mark: int
    opening: int
    touch: Touch
    inventory: int
    history: tuple
    pending: tuple = ()
    stopped: bool = False
    lag: Union[float, Fraction] = 0.


class ProbeOutcome(NamedTuple):
    weight: Fraction
    cash: tuple
    move: int
    exposure: int
    quarters: tuple
    history: tuple


class ProbeRound(_ScheduledRound):
    """Price-time execution, private admission and mandatory funded close on the P1 grid."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, ProbeSession) or env.decision != self.block_seconds
                or self.block_seconds != law.at(3) or env.grid.tick != 1 or env.grid.lot != 1
                or env.grid.minimum_size > 1 or env.grid.minimum_notional or env.grid.price_origin
                or env.matching != "continuous" or env.batch_interval or env.half_spread != 1.5
                or env.size_benchmark != 2 or env.size_at_depth != 2
                or env.max_messages != 1 or env.max_orders != 1 or env.observation_delay != law.at(.25)
                or env.effect_delay != law.at(.25) or env.snapshot_interval != law.slot
                or env.message_window != law.slot or env.kappa != -log(float(law.reach))
                or env.informed_probability != .5 or env.size_law != ((1, .25), (2, .75))
                or env.maker_fee != env.taker_fee or min(env.maker_fee, env.new_cost) < 0
                or env.capital_mark != 100 or env.initial_margin != .2 or env.maintenance_margin != .1
                or any(x < 0 or x % 1 for x in (env.informed_move, env.news_move))):
            raise ValueError("expected the funded three-slot probe law on the unit contract")
        if any((env.sigma, env.informed_by_size, env.hit_intercept, env.funding_cap, env.news_rate,
                env.liquidation_rate, env.drift_amplitude, env.reversion, env.dislocation,
                env.displayed_supply, env.passive_priority, env.hedge_depth_recovery)):
            raise ValueError("unexpected intervening process")
        return (0,)

    @staticmethod
    def _order(view, env, mode, intents):
        i = len(view.history)
        if not intents:
            if i == 2 and view.inventory:
                raise ValueError("uncovered closing position")
            return None, 0 if not i else -1
        if len(intents) != 1:
            raise ValueError("one nominated order per appointment")
        intent, = intents
        e = -view.side if i == 2 else view.side
        close = view.source+3*env.customer_demand.slot/4
        if (not isinstance(intent, QuoteIntent) or intent.side != e or intent.priority_rate
                or intent.expiry_clock != "time" or intent.good_through != close
                or intent.reduce_only is not (i == 2)):
            raise ValueError("invalid side, expiry or reduction")
        ticket = mode_order(mode, e, intent.reservation, intent.size, view.touch, env.grid,
                            env.trading_fee("maker"), env.trading_fee("taker"), intent.reduce_only, close)
        if ticket is None:
            raise ValueError("nonmarketable immediate instruction")
        distance = e*(view.mark-ticket.limit)
        if i == 2:
            if ticket.lots != abs(view.inventory) or distance != -int(mode == "taker"):
                raise ValueError("closing order does not match the position and role")
            return ticket, -1
        a = distance-(env.customer_demand.distance if i else 1)
        if (a not in (0, 1, 2) or (ticket.kind == "ioc") != (a == 0)
                or not 1 <= ticket.lots <= min(i+1, 2-abs(view.inventory))):
            raise ValueError("ineligible opening price, size or role")
        return ticket, distance if not i else a

    @staticmethod
    def _match(view, env, order, denied, amount):
        if order is None:
            return None, 0, 0
        due = env.effect_at(view.time)
        if denied:
            return ProbeReport(view.time, order, None, due, True, None, 0.), 0, 0
        post = order.kind == "post_only"
        contra = view.touch.ask if order.side == 1 else view.touch.bid
        # A post is strictly inside. The surviving contra count is immaterial
        # to its admission. No crossing is possible even at the original size.
        depth = ((contra, view.touch.ask_lots if post else amount, False),)
        trades, live = match_at_effect(order, depth, current_position_lots=view.inventory, time=due)
        if post:
            if live != order.lots:
                raise ArithmeticError("post failed to reach the front of the improving price")
            k, = allocate_lots((live,), amount)
        else:
            k = sum(size for _, size in trades)
        when = order.good_through if post else due
        trade = PublicTrade(when, -order.side if post else order.side, order.limit, k) if k else None
        receipt = ProbeReport(view.time, order, due if post else None, when, False, trade,
                              float(k*_band_number(env.maker_fee)))
        return receipt, order.side*k, 3 if post else 2

    @staticmethod
    def _cash(view, env, order, change):
        pieces = fill_attribution(view.inventory, change, order.limit if order else view.mark,
                                  view.touch.midpoint(env.grid), view.mark, 0, env.maker_fee,
                                  decimal_bill=True)
        pieces["messages"] = -_band_number(env.new_cost) if order else 0
        return tuple(pieces.get(label, 0) for label in ProbeRound.channels)

    def visits(self, env, mode, decision, *, trace=None):
        """Branches conditional on surviving depth or the tested limit. Unseen depth is integrated out."""
        self.states(env)
        law = env.customer_demand
        mark = int(env.capital_mark)
        def send(i, side, m, q, history):
            view = ProbeWindow(law.at(i+.25), law.at(i), side, m, mark, law.touch(i, m, side), q, history)
            order, index = self._order(view, env, mode, decision(view, env, mode))
            if trace is not None:
                trace(view, order)
            return view, order, index

        for e in (1, -1):
            v0, o0, d = send(0, e, mark, 0, ())
            for event, weights in law.responses(d, law.reach).items():
                if not sum(weights):
                    continue
                r0, q, t0 = self._match(v0, env, o0, event == "denied", int(event == "hit"))
                c0 = self._cash(v0, env, o0, q)
                v1, o1, a = send(1, e, mark, q, (r0,))
                for n, mass in enumerate(law.available(a, law.reach)):
                    if not mass:
                        continue
                    r1, k, t1 = self._match(v1, env, o1, False, n)
                    c1 = self._cash(v1, env, o1, k)
                    held = q+k
                    for z, w in zip((1, -1), weights):
                        if not w:
                            continue
                        for j in (-1, 1):
                            move = e*int(j*env.news_move-z*env.informed_move)
                            v2, o2, _ = send(2, e, mark+move, held, (r0, r1))
                            r2, reduction, t2 = self._match(v2, env, o2, False, 2)
                            if reduction != -held:
                                raise ArithmeticError("unsettled lot at the next opening")
                            c2 = self._cash(v2, env, o2, reduction)
                            cash = [sum(values) for values in zip(c0, c1, c2)]
                            cash[self.channels.index("inventory_mark")] += held*move
                            history = (r0, r1, r2)
                            paid = sum(-r.order.side*r.trade.lots*r.trade.tick-_band_number(r.fee)
                                       for r in history if r and r.trade)
                            paid -= _band_number(env.new_cost)*sum(r is not None for r in history)
                            if paid != sum(cash):
                                raise ArithmeticError("probe statement failed cash reconciliation")
                            times = ((0, t0), (q, 4+t1-t0), (held, 4+t2-t1), (0, 4-t2))
                            yield ProbeOutcome(Fraction(w*mass, 8), tuple(cash), move, held, times, history)

    def branches(self, state, env, mode, decision):
        if state != 0:
            raise ValueError("a diagnostic visit must start flat")
        for result in self.visits(env, mode, decision):
            yield MarketBranch(0, result.weight, result.cash, result.move)

    def timing(self, env, mode, algorithm):
        held = {}
        constant = True
        decision = algorithm(env.customer_demand, env, mode)
        for row in self.visits(env, mode, decision):
            constant &= not any(row.history)
            for q, duration in row.quarters:
                if duration:
                    held[q] = held.get(q, 0)+row.weight*duration/12
        if sum(held.values()) != 1:
            raise ArithmeticError("missing probe holding time")
        options = dict(calendar_inventory={q: float(p) for q, p in held.items()},
                       inventory_extrema=max(map(abs, held)),
                       roi_options={days: dict(max_enumeration_ops=10, max_lattice_bins=524288,
                                               wrap_tolerance=1.e-14, lattice_loss_cutoff=.5)
                                    for days in (1, 30)})
        if constant:
            options["tail"] = dict(lower="bounded", upper="bounded", constant_wealth_path=True,
                                   basis="No instruction on any supported report from flat")
        return options


@dataclass(frozen=True)
class DeliverySession(_ScheduledFIFO):
    """One outstanding shipment, two customer locations and one local repurchase."""
    slots = 4
    slot = 60
    books = ("A1", "A2")
    survival: Fraction  # no rail completion over 30 seconds after the fixed delay
    stay: Fraction
    activity: Fraction
    immediate: tuple
    reach: Fraction
    premiums: tuple

    def __post_init__(self):
        for field in ("survival", "stay", "activity", "reach", "immediate"):
            values = getattr(self, field)
            pair = field == "immediate"
            values = tuple(values) if pair else (values,)
            if len(values) != 1+pair or any(not _band_input(x) or not 0 <= x <= 1 for x in values):
                raise ValueError("invalid service probability")
            exact = tuple(map(_band_number, values))
            object.__setattr__(self, field, exact if pair else exact[0])
        if not 0 < float(self.reach) < 1 or not Fraction(1,4) <= self.survival <= Fraction(2,3):
            raise ValueError("unsupported reach or rail speed")
        if len(self.premiums) != 2 or any(not _integer(p) or not 1 <= p <= 12 for p in self.premiums):
            raise ValueError("two whole-tick customer premiums required")
        object.__setattr__(self, "premiums", tuple(map(int, self.premiums)))

    def reports(self, pending, sent):
        """First usable release (1,2), unusable until after sales (3), still pending (4)."""
        if not pending and not sent:
            return ((1, Fraction(1)),)
        w = self.survival
        a, b, u = (w**2, w**4, w**8) if pending else (w, w**3, w**7)
        return ((1, 1-a), (2, a-b), (3, b-u), (4, u))

    def touch(self, stage, mark):
        if not stage:
            return None
        if stage == 3:
            return Touch(mark-1, mark+1, 2, 2)
        bid = 100+self.premiums[stage-1]
        return Touch(bid, bid+4, 2, 1)

    def hit(self, stage, code, b, reach):
        if not code:
            return 0
        if code == -1:
            return self.activity*self.immediate[stage-1]
        chance = self.activity*(Fraction(1,2) if stage == 1 else int(b == 1))
        return chance*(reach if code == 4 else 1)

    @staticmethod
    def marks(news, adverse):
        for b in (-1, 1):
            for j in (-1, 1):
                yield b, b*adverse+j*news*(2+b)/2


def delivery_preset(name, *, news, adverse, fee=.125, cost=.125, **inputs):
    law = DeliverySession(**inputs)
    news, adverse = _count(news), _count(adverse)
    if news % 2 or 3*news+2*adverse > 32:
        raise ValueError("the repurchase mark must be on the bounded tick grid")
    if any(not _reported_number(v) or not 0 <= v <= 1 or (8*_band_number(v)) % 1 for v in (fee, cost)):
        raise ValueError("use whole eighths for per-share fees and order charges")
    base = _inventory_service_market(maker=fee, taker=fee, message=cost, decision=240.)
    return replace(base, name=name, customer_demand=law, half_spread=2., size_benchmark=1.,
                   kappa=-log(float(law.reach)), informed_move=adverse, news_move=news,
                   informed_probability=.5, dislocation=0., signal_rate=0., reversion=0.,
                   size_law=((1,.5),(2,.5)), size_at_depth=2, cancel_cost=cost, max_orders=1,
                   max_messages=1, snapshot_interval=60., message_window=60., observation_delay=12.,
                   effect_delay=12., second_effect_delay=12., shared_venue1_spot_quote=False,
                   transfer_mean=18.-30/log(float(law.survival)))


class DeliveryWindow(NamedTuple):
    source: int
    time: float
    stage: int
    location: int  # settled site or destination of pending shipment
    request: int
    in_flight: bool  # no arrival report
    holdings: tuple
    sold: int
    mark: int
    touch: object
    pending: tuple = ()  # earlier orders or unknown debits
    stopped: bool = False


class DeliveryVisit(NamedTuple):
    weight: Fraction
    location: int
    pending: bool
    sent: bool
    b: int
    move: int
    stage: int
    code: int
    sold: int
    cash: tuple


@dataclass(frozen=True)
class DeliveryRound:
    """Embedded at the release before dispatch. A pending unit can span any number of visits."""
    block_seconds = 240.
    channels = InactivePerpetualAccount.channels+("transfer_cost",)
    size: int = 1

    def __post_init__(self):
        object.__setattr__(self, "size", _count(self.size))
        if self.size not in (1, 2):
            raise ValueError("delivery requires one or two lots")

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, DeliverySession)
                or env != delivery_preset(env.name, news=env.news_move, adverse=env.informed_move,
                                          fee=env.maker_fee, cost=env.new_cost, **vars(law))):
            raise ValueError("unsupported delivery market or size")
        marks = sorted({int(x) for _, x in law.marks(env.news_move, env.informed_move)})
        initial = (0, False, 0)
        return (initial,)+tuple((i, p, m) for i in (0, 1) for p in (False, True) for m in marks
                                if (i, p, m) != initial)

    def observe(self, state, env):
        return env.customer_demand

    def holding(self, state, env, decision):
        i, pending, _ = state
        n = self.size
        reported = (0, 0, n, n) if pending else (n*(1-i), n*i, 0, n)
        return (0.,)*len(self.channels), 0., np.zeros((2,2)), reported

    def _instruction(self, view, intents, env, mode):
        if not intents:
            if view.stage == 3 and view.sold:
                raise ValueError("missing local repurchase")
            return 0
        i = view.location
        books = env.customer_demand.books
        if view.in_flight or len(intents) != 1:
            raise ValueError("unconfirmed delivery or multiple commitments")
        if not view.stage:
            if intents != (TransferIntent(books[i], books[1-i], self.size),):
                raise ValueError("incorrect departure or quantity")
            return 1
        closing = view.stage == 3
        book, intent = intents[0]
        side = 1 if closing else -1
        if (view.request != i or book != books[i] or not isinstance(intent, QuoteIntent)
                or intent.side != side or intent.expiry_clock != "time" or intent.reduce_only
                or intent.priority_rate or not _reported_number(intent.good_through)
                or float(intent.good_through) != view.source+42):
            raise ValueError("ineligible service ticket")
        order = mode_order(mode, side, intent.reservation, intent.size, view.touch, env.grid,
                           env.trading_fee("maker", i+1), env.trading_fee("taker", i+1),
                           good_through=intent.good_through)
        if (order is None or order.lots != (view.sold if closing else self.size)
                or env.effect_at(float(view.time), i+1) > view.source+36):
            raise ValueError("wrong deadline or service size")
        post = order.kind == "post_only"
        if closing:
            if order.limit != view.mark+(not post):
                raise ValueError("not a firm restoration")
            return int(not post)
        if view.holdings[i] < order.lots or view.sold:
            raise ValueError("insufficient local stock or duplicate sale")
        ticks = order.limit-view.touch.bid
        if ticks not in ((3, 4) if post else (0,)):
            raise ValueError("price outside the customer menu")
        return ticks if post else -1

    def visits(self, env, mode, decision, origin, pending, trace=None):
        law, n = env.customer_demand, self.size
        f, c = map(_band_number, (env.maker_fee, env.new_cost))
        toll = _band_number(env.route_cost(n))

        @lru_cache(None)
        def send(t, i, request, waiting, sold=0, mark=100):
            free = 0 if waiting else n-sold
            view = DeliveryWindow(60*t, 60*t+12, t, i, request, waiting, (free*(1-i), free*i),
                                  sold, mark, law.touch(t, mark))
            intents = decision(view, env, mode)
            if trace is not None:
                trace(view, intents)
            return self._instruction(view, intents, env, mode)

        def serve(i, first, second, usable, b):
            live = Fraction(1)
            messages = 0
            for t, site in enumerate((first, second), 1):
                act = send(t, i, site, t < usable)
                if not act:
                    continue
                messages += 1
                hit = law.hit(t, act, b, law.reach)
                if hit:
                    for size, p in env.size_law:
                        # On a join the sweep includes the older share before customer depth.
                        amount = min(n, size)
                        yield live*hit*_band_number(p), t, act, amount, messages+1
                live *= 1-hit
                if not live:
                    return
            yield live, 0, 0, 0, messages

        for first in (0, 1):
            sent = bool(send(0, origin, first, pending))
            i = 1-origin if sent else origin
            for usable, probability in law.reports(pending, sent):
                for second, stay in ((first, law.stay), (1-first, 1-law.stay)):
                    if not stay:
                        continue
                    for b, x in law.marks(env.news_move, env.informed_move):
                        x = int(x)
                        for mass, t, code, k, messages in serve(i, first, second, usable, b):
                            close = send(3, i, i, False, k, 100+x) if k else 0
                            spread = k*(max(0, code)-2-close)
                            basis = k*(law.premiums[t-1]+2) if k else 0
                            cash = (spread, -2*k*f, basis, -k*x, n*x, 0, 0, -c*messages, -toll*sent)
                            yield DeliveryVisit(probability*stay*mass/8, i, usable == 4, sent, b, x,
                                                t, code, k, cash)

    @lru_cache(maxsize=128)
    def payments(self, env, mode, decision, i, pending):
        weights = {}
        for row in self.visits(env, mode, decision, i, pending):
            key = (row.location, row.pending, row.move), row.cash
            weights[key] = weights.get(key, 0)+row.weight
        if sum(weights.values()) != 1:
            raise ArithmeticError("incomplete delivery law")
        return tuple(weights.items())

    def branches(self, state, env, mode, decision):
        i, pending, mark = state
        for (new, amounts), weight in self.payments(env, mode, decision, i, pending):
            cash = list(amounts)
            cash[4] -= self.size*mark
            yield MarketBranch(new, weight, tuple(cash), new[2]-mark)


    def stationary_visits(self, env, mode, decision, trace=None):
        rows = {(i, p): tuple(self.visits(env, mode, decision, i, p, trace))
                for i in (0, 1) for p in (False, True)}
        trips = []
        for i in (0, 1):
            for p in (False, True):
                cases = rows[i, p]
                if sum(r.weight for r in cases) != 1:
                    raise ArithmeticError("missing visit probability")
                if not p:
                    trips.append(sum(r.weight*r.sent for r in cases))
        if trips[0] != trips[1] or trips[0] not in (0, Fraction(1, 2)):
            raise ValueError("expected a symmetric optimal dispatch rule")
        w = env.customer_demand.survival
        a = trips[0]*w**7
        pending = a/(1-w**8+a)
        for (i, p), visits in rows.items():
            mass = (pending if p else 1-pending)*(Fraction(1,2) if a else int(i == 0))
            if mass:
                for r in visits:
                    yield r._replace(weight=r.weight*mass)

    def timing(self, env, mode, algorithm, trace=None):
        """Stationary time in transit, settled and sold. Use actual marks on both clocks."""
        decision = algorithm(env.customer_demand, env, mode)
        law = env.customer_demand
        rows = tuple(self.stationary_visits(env, mode, decision, trace))
        n = self.size
        sent = sum(r.weight*r.sent for r in rows)
        # Each dispatch spends this mean time physically in transit. Charge it
        # once, including occupancy spilling past the visit that sent it.
        transit = float(sent)*env.transfer_mean/240
        held = {(0, 0, n, n): transit}
        off = [Fraction(0), Fraction(0)]
        mx = [Fraction(0)]*5
        my = [Fraction(0)]*3
        marks = tuple(int(x) for _, x in law.marks(env.news_move, env.informed_move))
        for row in rows:
            i, k = row.location, row.sold
            if k:
                seconds = 180+(12 if mode == "taker" else 24)-60*row.stage-(12 if row.code < 0 else 24)
                amount = row.weight*seconds/240
                off[i] += amount
                q = n-k
                key = (q*(1-i), q*i, 0, q)
                held[key] = held.get(key, 0)+amount
            for prev in marks:
                x = row.move-prev
                y = sum(row.cash)-n*prev
                for j in range(5):
                    term = row.weight*x**j/4
                    mx[j] += term
                    if j < 3:
                        my[j] += term*y
        for i in (0, 1):
            held[n*(1-i), n*i, 0, n] = ((1-transit)/2 if sent else 1-i)-float(off[i])

        def regression(horizon):
            if not mx[2]:
                return dict(reason="constant mark")
            if horizon != self.block_seconds:
                if not 30 <= horizon < 168:
                    raise ArithmeticError("relaxation outside the par interval")
                if len(set(marks)) < 3:
                    return dict(reason="fewer than three reset moves")
                return dict(beta=n, gamma=0)
            if mx[1] or mx[3]:
                raise ArithmeticError("asymmetric difference of independent marks")
            return dict(beta=float(my[1]/mx[2]), gamma=float(2*(my[2]-mx[2]*my[0])/(mx[4]-mx[2]**2)))

        bounds = (n,n,n,n) if sent else (n,0,0,n)
        return dict(calendar_inventory=held, inventory_extrema=bounds, convexity_at=regression,
                    roi_options={d: dict(lump_cash=True, max_enumeration_ops=0, max_lattice_bins=524288,
                                         wrap_tolerance=1.e-14, lattice_loss_cutoff=.5) for d in (1,30)})


@dataclass(frozen=True)
class SplitSession(_ScheduledFIFO):
    """Two independent FIFO queues sharing a signed, paid disposal target."""
    premium: int
    activity: Fraction
    offer: Fraction
    lift: Fraction
    reach: Fraction
    early: tuple
    race: tuple
    final: tuple
    large: tuple
    ioc: tuple
    slots = 5
    slot = 48
    cutoff_quarters = 3
    books = ("A1", "A2")
    ranks = (1, 2)

    def __post_init__(self):
        if not _integer(self.premium) or not 1 <= self.premium <= 10:
            raise ValueError("invalid service concession")
        object.__setattr__(self, "premium", int(self.premium))

        def probability(x):
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid queue probability")
            return _band_number(x)
        for name in ("activity", "offer", "lift", "reach"):
            object.__setattr__(self, name, probability(getattr(self, name)))
        for name in ("early", "race", "final", "large", "ioc"):
            pair = tuple(map(probability, getattr(self, name)))
            if len(pair) != 2:
                raise ValueError("both queues required")
            object.__setattr__(self, name, pair)
        if not 0 < float(self.reach) < 1:
            raise ValueError("positive finite passive decay required")
        self._check_clock()

    def fresh(self):
        return tuple(DisposalLine(TaggedQueue(a, 0, 0), 0) for a in self.ranks)

    def touches(self, stage, e, mark, lines):
        if stage == 0:
            p = mark-e*(self.premium+1)
            return (Touch(p-1, p+1, 2, 2), None)
        if stage == 4:
            return (Touch(mark-1, mark+1, 2, 2),)*2
        if stage == 2:
            return (None, None)  # cancellation only, no refreshed contra depth
        depths = [s.queue.ahead+s.queue.behind for s in lines]
        if e == 1:
            return tuple(Touch(mark, mark+1, 1, k) for k in depths)
        return tuple(Touch(mark-1, mark, k, 1) for k in depths)

    @lru_cache(maxsize=32768)
    def local(self, stage, i, line, action, reach):
        """Post a positive clip, take one with −1, or cancel with 1 at stage 2."""
        queue, done = line
        taking = action < 0
        if stage == 1:
            p = reach*self.early[i]
            sweeps = ((0, 1-p), (self.ranks[i]+1, p))
        elif stage == 2:
            p = self.race[i]
            sweeps = ((0, 1-p), (2, p))
        elif stage == 3:
            p, b = reach*self.final[i], self.large[i]
            sweeps = ((0, 1-p), (2, p*(1-b)), (5, p*b))
        else:
            raise ValueError("invalid queue appointment")
        if stage != 2 and action > 0:
            queue = TaggedQueue(queue.ahead, action, 0)
        w = self.ioc[i]
        fills = ((0, 1-w), (1, w)) if taking else ((0, 1),)
        out = {}
        for size, mass in sweeps:
            after, fill, _ = queue.consume(size)
            if stage == 1 or (stage == 2 and not after.ahead+after.behind):
                after = after.add_outside(1)
            if stage == 3:
                after = TaggedQueue(0, 0, 0)  # deadline, expire after the last sweep
            elif not after.own or (stage == 2 and action):
                after = TaggedQueue(after.ahead+after.behind, 0, 0)
            for immediate, weight in fills:
                key = DisposalLine(after, done+fill+immediate)
                if mass*weight:
                    out[key] = out.get(key, 0)+mass*weight
        return tuple(out.items())

    def outcomes(self, stage, lines, actions, reach):
        first, second = (self.local(stage, i, lines[i], actions[i], reach) for i in range(2))
        for left, p in first:
            for right, q in second:
                yield (left, right), p*q


def split_preset(name, *, adverse, news, fee=.125, cost=.125, **inputs):
    law = SplitSession(**inputs)
    for amount in (fee, cost):
        if (not _band_input(amount) or not 0 <= amount <= 1
                or _band_number(float(_grid_scalar(amount))) != _band_number(amount)
                or _band_number(2*float(_grid_scalar(amount))) != 2*_band_number(amount)):
            raise ValueError("both venue charges must preserve the published decimal bill")
    fee, cost = map(float, map(_grid_scalar, (fee, cost)))
    base = _inventory_service_market(maker=fee, taker=fee, message=cost, decision=law.at(5))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=2.,
                   kappa=-log(float(law.reach)), informed_move=adverse, news_move=news,
                   informed_probability=1., dislocation=0., signal_rate=0., reversion=0.,
                   size_at_depth=2, cancel_cost=cost, max_orders=1, max_messages=1,
                   snapshot_interval=law.slot, message_window=law.slot, observation_delay=12.,
                   effect_delay=12., second_effect_delay=18., shared_venue1_spot_quote=False)


class DisposalLine(NamedTuple):
    queue: TaggedQueue
    done: int


class SplitWindow(NamedTuple):
    """Joint authoritative statement at a release, including confirmed disposals."""
    source: int
    time: float
    lag: object
    stage: int
    side: int
    mark: int
    target: int
    lines: tuple
    touches: tuple
    holdings: tuple
    pending: tuple = ()
    stopped: bool = False


class SplitResult(NamedTuple):
    weight: Fraction
    move: int
    cash: tuple
    local_cash: tuple
    target: int
    residual: int
    events: tuple


@dataclass(frozen=True)
class SplitRound:
    """One appointment cycle on A1 and A2. The previous displacement is the boundary state."""
    block_seconds: float
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, SplitSession) or self.block_seconds != law.at(5):
            raise ValueError("expected a five-appointment split session")
        j, a = env.news_move, env.informed_move
        if (not all(_reported_number(x) and x >= 0 and not x % 1 for x in (j, a))
                or j+a > 16 or any(not 0 <= x <= 1 for x in (env.maker_fee, env.new_cost))):
            raise ValueError("require a funded spot grid with bounded charges and movement")
        if env != split_preset(env.name, adverse=a, news=j, fee=env.maker_fee, cost=env.new_cost,
                               **vars(law)):
            raise ValueError("unexpected mechanism or delay on the two spot books")
        return (0,)+tuple(sorted({int(e*(z*j-a)) for e in (-1, 1) for z in (-1, 1)}-{0}))

    def observe(self, state, env):
        return env.customer_demand

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels), 0., np.zeros((2, 2)), (2, 2, 4)

    @staticmethod
    def _orders(view, env, mode, intents):
        """Map real price-bounded orders to the finite execution menu."""
        law = env.customer_demand
        t, e, n, source = map(int, (view.stage, view.side, view.target, view.source))
        actions = [0, 0]
        for book, intent in intents:
            i = law.books.index(book)
            q = view.lines[i].queue
            if actions[i] or (not t and i):
                raise ValueError("one order per authorized venue")
            if t == 2:
                if intent != CancelIntent(1) or not q.own:
                    raise ValueError("cancel must name the live first child")
                actions[i] = 1
                continue
            side = e if not t or (t == 4 and i) else -e
            through = source+36+(96 if t == 1 else 0)
            if (not isinstance(intent, QuoteIntent) or intent.side != side or intent.priority_rate
                    or intent.expiry_clock != "time" or intent.reduce_only or q.own
                    or intent.good_through not in (source+36, through)):
                raise ValueError("ineligible spot instruction")
            order = mode_order(mode, side, intent.reservation, intent.size, view.touches[i], env.grid,
                               env.trading_fee("maker", i+1), env.trading_fee("taker", i+1),
                               good_through=intent.good_through)
            if order is None or order.lots > 2:
                raise ValueError("size or role unavailable")
            post = order.kind == "post_only"
            distance = law.premium+post if t == 0 else -int(not post) if t == 4 else int(post)
            if (order.limit != int(view.mark)-side*distance or (not post and t in (1, 3) and order.lots != 1)
                    or order.good_through != (through if post else source+36)
                    or env.effect_at(view.time, i+1) > source+36):
                raise ValueError("instruction outside the venue price, deadline or size menu")
            actions[i] = order.lots if post else -order.lots
        if t in (1, 3) and sum(map(abs, actions))+sum(s.done+s.queue.own for s in view.lines) > n:
            raise ValueError("remaining target already reserved")
        if t == 4:
            if tuple(map(abs, actions)) != (n-int(view.lines[0].done), int(view.lines[1].done)):
                raise ValueError("local stock not restored")
        return tuple(actions)

    def visits(self, env, mode, decision, *, lag=0, trace=None):
        """Replay both directions. Dates, fees and signed local cash are retained through settlement."""
        self.states(env)
        law = env.customer_demand
        if not _band_input(lag) or not 0 <= lag <= 6:
            raise ValueError("the secondary order must arrive before the customer")
        lag = _band_number(lag)
        f, c = map(_band_number, (env.maker_fee, env.new_cost))
        fresh = law.fresh()

        @lru_cache(None)
        def send(t, e, n, lines, mark=100):
            source = law.slot*t
            holdings = (2+e*(n-lines[0].done), 2-e*lines[1].done)
            view = SplitWindow(source, float(source+12+lag), lag, t, e, mark, n, lines,
                               law.touches(t, e, mark, lines), holdings)
            actions = self._orders(view, env, mode, decision(view, env, mode))
            if trace is not None:
                trace(view, actions)
            return actions

        def time(t, i, action):
            if t == 2:
                return t*law.slot+21
            if action < 0:
                return t*law.slot+24+6*i+lag
            return t*law.slot+36

        def settle(e, n, weight, lines, messages, events):
            u, v = n-lines[0].done, lines[1].done
            r = u-v
            for j in (-1, 1):
                x = e*int(j*env.news_move-env.informed_move)
                mark = 100+x
                actions = send(4, e, n, lines, mark)
                closing = tuple((time(4, i, a), i, (e if i else -e)*abs(a),
                                 mark+(0 if a > 0 else e if i else -e), mark, mark)
                                for i, a in enumerate(actions) if a)
                fills = events+tuple(sorted(closing))
                count = tuple(k+int(bool(a)) for k, a in zip(messages, actions))
                local = [-c*k*(i+1) for i, k in enumerate(count)]
                cash = dict.fromkeys(self.channels, 0)
                cash["messages"] = sum(local)
                q = [2, 2]
                for _, i, change, price, mid, current in fills:
                    pieces = fill_attribution(q[i], change, price, mid, current, 0,
                                              (i+1)*f, decimal_bill=True)
                    for key, gain in pieces.items():
                        cash[key] += gain
                    local[i] -= change*price+abs(change)*(i+1)*f
                    q[i] += change
                    if local[i] < -250 or not 0 <= q[i] <= 4:
                        raise ArithmeticError("unfunded local trade")
                cash["inventory_mark"] = (4+e*r)*x
                if q != [2, 2] or sum(local)+4*x != sum(cash.values()):
                    raise ArithmeticError("local restoration or marked wealth mismatch")
                yield SplitResult(weight/2, x, tuple(cash.values()), tuple(local), n, r, fills)

        def advance(t, e, n, weight, lines, messages, events):
            if t == 4:
                yield from settle(e, n, weight, lines, messages, events)
                return
            acts = send(t, e, n, lines)
            counts = tuple(k+int(bool(a)) for k, a in zip(messages, acts))
            for after, p in law.outcomes(t, lines, acts, law.reach):
                moved = []
                for i, a in enumerate(acts):
                    filled = after[i].done-lines[i].done
                    if filled:
                        moved.append((time(t, i, a), i, -e*filled, 100+e*(a >= 0), 100+e/2, 100))
                yield from advance(t+1, e, n, weight*p, after, counts, events+tuple(sorted(moved)))

        for e in (-1, 1):
            action, _ = send(0, e, 0, fresh)
            hit = law.activity*(law.offer if action > 0 else law.lift) if action else 0
            counts = (int(bool(action)), 0)
            if hit < 1:
                yield from settle(e, 0, (1-hit)*Fraction(1, 2), fresh, counts, ())
            if hit:
                n = abs(action)
                mid = 100-e*(law.premium+1)
                events = ((time(0, 0, action), 0, e*n, mid+e*(action < 0), mid, 100),)
                yield from advance(1, e, n, hit/2, fresh, counts, events)

    @lru_cache(maxsize=32)
    def payments(self, env, mode, decision):
        masses = {}
        for row in self.visits(env, mode, decision):
            key = row.move, row.cash
            masses[key] = masses.get(key, 0)+row.weight
        if sum(masses.values()) != 1:
            raise ArithmeticError("missing split-session outcomes")
        return tuple(masses.items())

    def branches(self, state, env, mode, decision):
        for (x, paid), mass in self.payments(env, mode, decision):
            cash = list(paid)
            cash[self.channels.index("inventory_mark")] -= 4*state
            yield MarketBranch(x, mass, tuple(cash), x-state)

    def timing(self, env, mode, algorithm, *, lag=0, trace=None):
        decision = algorithm(env.customer_demand, env, mode)
        held, bounds = {}, [2, 2, 4]
        def accrue(q, seconds, mass):
            position = (*q, sum(q))
            for i, size in enumerate(position):
                bounds[i] = max(bounds[i], size)
            if seconds:
                held[position] = held.get(position, 0)+mass*seconds/(law.slot*law.slots)
        law = env.customer_demand
        for row in self.visits(env, mode, decision, lag=lag, trace=trace):
            q, start = [2, 2], 0
            for t, i, change, *_ in row.events:
                if t < start:
                    raise ArithmeticError("unordered disposal events")
                accrue(q, t-start, row.weight)
                q[i] += change
                start = t
            accrue(q, law.slot*law.slots-start, row.weight)
        if sum(held.values()) != 1:
            raise ArithmeticError("missing residence time")
        return dict(calendar_inventory={q: float(p) for q, p in held.items()},
                    inventory_extrema=tuple(bounds),
                    roi_options={days: dict(max_enumeration_ops=512, max_lattice_bins=524288,
                                            wrap_tolerance=1.e-14, lattice_loss_cutoff=.5)
                                 for days in (1, 30)})


@dataclass(frozen=True)
class LocalPriceSession(_ScheduledFIFO):
    """A hidden spot dislocation. Only dated local prices, prints and own inventory are public to the policy."""
    gap: int
    accuracy: Fraction
    activity: Fraction
    survival: Fraction
    reach: Fraction
    slots = 4
    slot = 60
    cutoff_quarters = 3

    def __post_init__(self):
        if not _integer(self.gap) or self.gap not in range(3, 16, 2):
            raise ValueError("odd hidden gap required")
        object.__setattr__(self, "gap", int(self.gap))
        for field in ("accuracy", "activity", "survival", "reach"):
            x = getattr(self, field)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid local market probability")
            object.__setattr__(self, field, _band_number(x))
        if not .5 < self.accuracy < 1 or not 0 < float(self.reach) < 1:
            raise ValueError("require informative, imperfect prints and finite positive decay")
        self._check_clock()

    @staticmethod
    def high(w, y):
        # Integrate the within-tick residual before collapsing to two closing levels.
        return Fraction(3, 8) if not w else int(w == y)

    def print_mass(self, o, y, busy):
        present = 1 if busy else Fraction(1, 2)
        agree = self.accuracy if busy else Fraction(5, 8)
        return present*(agree if o == y else 1-agree) if o else 1-present

    @lru_cache(maxsize=32)
    def evidence(self):
        """Prior over hidden signs and the complete public history, before execution."""
        rows = []
        for w in (-1, 0, 1):
            for y in (-1, 1):
                for busy in (0, 1):
                    prior = Fraction(1 if w else 6, 32)
                    for o in (-1, 0, 1):
                        for v in (-1, 0, 1):
                            mass = prior*self.print_mass(o, y, busy)*self.print_mass(v, y, busy)
                            if mass:
                                rows.append((w, o, v, y, busy, mass))
        return tuple(rows)

    def fill(self, code, reach, busy=None, side=None):
        """First release averages an independent side. Second conditions on the side moving the price."""
        if not code:
            return 0
        if abs(code) == 3:
            return self.survival
        chance = self.activity*(reach if abs(code) == 2 else 1)
        if side is None:
            return chance/2
        return (chance if busy else chance/2) if code*side > 0 else 0

    def closing_levels(self, w, y, side, news, adverse):
        high = self.high(w, y)
        for j in (-1, 1):
            shock = j*news-side*adverse
            for extra, p in ((0, 1-high), (1, high)):
                if p:
                    yield y*(self.gap//2+extra)+shock, y*self.gap+shock, j, Fraction(p, 2)


def local_price_preset(name, *, news, adverse, maker=.125, taker=.125, cost=.125, **inputs):
    law = LocalPriceSession(**inputs)
    if (any(not _reported_number(x) or x < 0 or x % 1 for x in (news, adverse))
            or law.gap+int(news)+int(adverse) > 24):
        raise ValueError("require integral innovations within the funded spot band")
    if (any(not _band_input(f) or not 0 <= f <= 1 or (8*_band_number(f)) % 1
            for f in (maker, taker, cost)) or _band_number(maker) >= 1+_band_number(taker)):
        raise ValueError("charges must be in eighths with an admissible passive midpoint")
    base = _inventory_service_market(maker=float(maker), taker=float(taker), message=float(cost),
                                     decision=law.at(law.slots))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=2.,
                   kappa=-log(float(law.reach)), informed_move=adverse, news_move=news,
                   informed_probability=1., dislocation=0., signal_rate=0., reversion=0.,
                   size_at_depth=1, max_orders=1, max_messages=1, snapshot_interval=law.slot,
                   message_window=law.slot, observation_delay=12., effect_delay=12.)


class LocalReport(NamedTuple):
    source: int
    center: int
    trade: int
    shares: int


class LocalWindow(NamedTuple):
    time: float
    lag: object
    reports: tuple
    touch: Touch
    pending: tuple = ()
    stopped: bool = False


class LocalResult(NamedTuple):
    weight: Fraction
    move: int
    cash: tuple
    gain: Fraction
    position: int
    side: int
    news: int
    recovery: int
    codes: tuple
    events: tuple


@dataclass(frozen=True)
class LocalPriceRound:
    """Exact joint law of the recurring wallet gain and the new unreported valuation."""
    block_seconds: float
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, LocalPriceSession) or self.block_seconds != law.at(law.slots)
                or env != local_price_preset(env.name, news=env.news_move, adverse=env.informed_move,
                                             maker=env.maker_fee, taker=env.taker_fee,
                                             cost=env.new_cost, **vars(law))):
            raise ValueError("expected the dated single-stock market")
        moves = {int(y*law.gap+j*env.news_move-b*env.informed_move)
                 for y in (-1, 1) for j in (-1, 1) for b in (-1, 1)}
        return (0,)+tuple(sorted(moves-{0}))

    def observe(self, state, env):
        return env.customer_demand

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels), 0., np.zeros((2, 2)), 2

    @staticmethod
    def _order(view, env, mode, intents):
        t = len(view.reports)-1
        report = view.reports[-1]
        required = 2-report.shares if t == 3 else 0
        if not intents and not required:
            return 0
        if not t or len(intents) != 1 or (t == 3 and not required):
            raise ValueError("missing restoration or extra local order")
        intent, = intents
        if (not isinstance(intent, QuoteIntent) or not _integer(intent.side) or intent.side not in (-1, 1)
                or not _integer(intent.size) or intent.size not in (1, 2)
                or not _integer(intent.priority_rate) or intent.priority_rate or intent.reduce_only is not False
                or not _band_input(intent.reservation) or not _reported_number(intent.good_through)
                or intent.expiry_clock != "time" or intent.good_through != report.source+45
                or env.effect_at(view.time) > report.source+30):
            raise ValueError("ineligible or late local order")
        order = mode_order(mode, int(intent.side), intent.reservation, int(intent.size), view.touch, env.grid,
                           env.trading_fee("maker"), env.trading_fee("taker"),
                           good_through=intent.good_through)
        if (order is None or order.lots > 2
                or not 0 <= report.shares+order.side*order.lots <= 4):
            raise ValueError("order size or role unavailable")
        # An IOC sees one opening lot. The midpoint customer wants a single
        # share at an improvement. At the old price even a deep sweep uses
        # one lot ahead before reaching us. Additional lots expire.
        depth = order.side*(report.center-order.limit)
        if order.kind == "ioc" and depth == -1:
            code = 3
        elif order.kind == "post_only" and depth in (0, 1):
            code = 1+depth
        else:
            raise ValueError("outside the protected price menu")
        if required and (order.side*order.lots != required or code != (3 if mode == "taker" else 1)):
            raise ValueError("must restore the original endowment")
        return order.side*code

    def visits(self, env, mode, decision, *, lag=0, trace=None):
        self.states(env)
        if not _band_input(lag) or not 0 <= lag <= 6:
            raise ValueError("appointments require lag in [0,6]")
        law, lag = env.customer_demand, _band_number(lag)
        maker, taker, cost = map(_band_number, (env.maker_fee, env.taker_fee, env.new_cost))
        news, adverse = int(env.news_move), int(env.informed_move)

        @lru_cache(None)
        def send(reports):
            current = reports[-1]
            m = current.center
            depth = 2 if len(reports) == 4 else 1
            view = LocalWindow(float(current.source+12+lag), lag, reports, Touch(m-1, m+1, depth, depth))
            code = self._order(view, env, mode, decision(view, env, mode))
            if trace is not None:
                trace(view, code)
            return code

        def outcomes(code, chance):
            if chance < 1:
                yield 0, 1-chance
            if chance:
                yield (1 if code > 0 else -1), chance

        @lru_cache(None)
        def settle(y, x, mid, codes, changes):
            cash = dict.fromkeys(self.channels, 0)
            wallet = cash["messages"] = -cost*sum(map(bool, codes))
            q, events = 2, []
            for t, (code, change) in enumerate(zip(codes, changes), 1):
                if not change:
                    continue
                take = abs(code) == 3
                m = 100+mid if t == 3 else 100
                mark = 100+(x if t == 3 else y*law.gap)
                price = m+(1 if code > 0 else -1)*(int(take)-int(abs(code) == 2))
                fee = taker if take else maker
                for key, gain in fill_attribution(q, change, price, m, mark, 0, fee).items():
                    cash[key] += gain
                wallet -= price*change+abs(change)*fee
                q += change
                if not 0 <= q <= 4 or wallet < -250:
                    raise ArithmeticError("unfunded spot trade")
                events.append((law.slot*t+(24+lag if take else 42), change, take))
            n = -changes[-1]
            cash["inventory_mark"] = 2*x+n*(x-y*law.gap)
            if q != 2 or wallet+2*x != sum(cash.values()):
                raise ArithmeticError("local restoration or wealth mismatch")
            return tuple(cash.values()), wallet, tuple(events)

        for w, o, v, y, busy, prior in law.evidence():
            prefix = (LocalReport(0, 100+w, 0, 2),)
            send(prefix)
            first = prefix+(LocalReport(60, 100, o, 2),)
            a = send(first)
            for q, p in outcomes(a, law.fill(a, law.reach)):
                second = first+(LocalReport(120, 100, v, 2+q),)
                k = send(second)
                for b in (-1, 1):
                    for dq, r in outcomes(k, law.fill(k, law.reach, busy, b)):
                        n = q+dq
                        weight = prior*p*r/2
                        for mid, x, j, mass in law.closing_levels(w, y, b, news, adverse):
                            close = send(second+(LocalReport(180, 100+mid, 0, 2+n),))
                            cash, wallet, events = settle(y, x, mid, (a, k, close), (q, dq, -n))
                            yield LocalResult(weight*mass, x, cash, wallet, n, b, j,
                                              mid-j*news+b*adverse, (a, k, close), events)

    @lru_cache(maxsize=16)
    def paths(self, env, mode, decision):
        return tuple(self.visits(env, mode, decision))

    @lru_cache(maxsize=16)
    def payments(self, env, mode, decision):
        masses = {}
        for row in self.paths(env, mode, decision):
            key = row.move, row.cash
            masses[key] = masses.get(key, 0)+row.weight
        if sum(masses.values()) != 1:
            raise ArithmeticError("missing local price outcomes")
        return tuple(masses.items())

    def branches(self, state, env, mode, decision):
        for (x, paid), mass in self.payments(env, mode, decision):
            cash = list(paid)
            cash[self.channels.index("inventory_mark")] -= 2*state
            yield MarketBranch(x, mass, tuple(cash), x-state)

    def timing(self, env, mode, algorithm, *, lag=0, trace=None):
        decision = algorithm(env.customer_demand, env, mode)
        paths = (self.visits(env, mode, decision, lag=lag, trace=trace)
                 if lag or trace is not None else self.paths(env, mode, decision))
        held = {}
        for row in paths:
            q, start = 2, 0
            for t, change, _ in row.events:
                held[q] = held.get(q, 0)+row.weight*(t-start)
                q, start = q+change, t
            held[q] = held.get(q, 0)+row.weight*(240-start)
        if sum(held.values()) != 240:
            raise ArithmeticError("missing local residence time")
        return dict(calendar_inventory={q: float(p/240) for q, p in held.items()},
                    inventory_extrema=max(held),
                    roi_options={days: dict(max_enumeration_ops=512, max_lattice_bins=524288,
                                            wrap_tolerance=1.e-14, lattice_loss_cutoff=.5)
                                 for days in (1, 30)})


@dataclass(frozen=True)
class ReplacementSession(_ScheduledFIFO):
    """A release date predicts the old fill without revealing its realized size."""
    distance: int
    reach: Fraction
    slot = 60.
    slots = 4
    cutoff_quarters = 3
    release_weights = (1, 2, 1)
    fill_weights = ((6, 1, 1), (1, 6, 1), (1, 1, 6))

    def __post_init__(self):
        if (not _integer(self.distance) or self.distance <= 0
                or not _band_input(self.reach) or not 0 <= self.reach <= 1):
            raise ValueError("expected a positive tick concession and a probability of reaching the new order")
        object.__setattr__(self, "distance", int(self.distance))
        object.__setattr__(self, "reach", _band_number(self.reach))

    def release(self, mode, i):
        """Transmission time of the instruction committed before the release draw."""
        return self.at((.65, .675, .70)[i] if mode == "taker" else (.35, .40, .45)[i])

    def outcomes(self, env):
        eta = _band_number(env.informed_probability)
        for side in (-1, 1):
            for i, a in enumerate(self.release_weights):
                for x, b in enumerate(self.fill_weights[i]):
                    for reach, r in ((0, 1-self.reach), (1, self.reach)):
                        for z in (-1, 0, 1):
                            p = Fraction(a*b, 64)*r*((1-z*eta)/4 if z else Fraction(1, 2))
                            if p:
                                yield (side, i, x, reach, z), p


def replacement_preset(name, *, distance, reach, move, adverse=.125, fee=.125, message=.0625):
    law = ReplacementSession(distance, reach)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=4.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move,
                   signal_rate=0., reversion=0., dislocation=0., initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   effect_delay=law.at(.1), observation_delay=law.at(.25), cancel_cost=message)


class ReplacementWindow(NamedTuple):
    report: PathObservation
    side: int
    stage: int
    old: Optional[KnownOrder]
    new: Optional[KnownOrder]
    lag: float = 0.


class ReplacementRound(_AggregatedRound):
    """Two distinct entry tickets with overlapping local exposure and two disposal dates."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, ReplacementSession) or env.name == "Common"
                or not _band_input(env.informed_probability) or not 0 <= env.informed_probability <= 1
                or env.grid.tick != 1 or env.grid.lot != 1 or env.capital_mark != 100
                or env.size_benchmark != 4 or env.max_orders != 4 or env.cancel_cost != env.new_cost
                or env.message_window != law.slot or env.effect_delay != law.at(.1)):
            raise ValueError("expected four funded lots and a separate charged cancellation")
        self.check_service_book(env, max(8, law.distance+1), messages=4)
        return (0,)

    @staticmethod
    def _place(path, mode, orders, stage, direction, level, expiry):
        """Record the original transmission before subsequent notices can amend local state."""
        if not orders:
            return None
        if len(orders) != 1 or not isinstance(orders[0], QuoteIntent):
            raise ValueError("one distinct ticket per appointment")
        order = orders[0]
        if (order.side != direction or order.reduce_only is not (stage >= 3)
                or order.size not in (1, 2) or stage == 0 and order.size != 2
                or order.good_through != expiry):
            raise ValueError("invalid replacement size, direction or expiry")
        identifier = path.sequence+1
        path.dispatch(orders, mode)
        ticket = path.known.get(identifier)
        if ticket is None or (stage != 2 and (ticket.order.kind == "ioc") != (mode == "taker")):
            raise ValueError("invalid role for this appointment")
        if ticket.order.limit != level+direction*int(ticket.order.kind == "ioc"):
            raise ValueError("expected the designated price or its adjacent contra touch")
        return ticket

    def settle(self, env, mode, decision, side, i, x, reach, z, *, lag=0.):
        law = env.customer_demand
        if (not callable(decision) or mode not in MODE_NAMES or not _reported_number(lag)
                or not 0 <= lag <= law.at(.05) or not all(map(_integer, (side, i, x, reach, z)))
                or side not in (-1, 1) or i not in (0, 1, 2) or x not in (0, 1, 2)
                or reach not in (0, 1) or z not in (-1, 0, 1)):
            raise ValueError("invalid replacement appointment or initial lag")
        side, i, x, z = map(int, (side, i, x, z))
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        at = law.at
        price = int(path.mark())-side*law.distance
        bid, ask = sorted((price, price+side))
        old = new = None

        def call(stage, when):
            path.advance_price(at(when))
            return decision(ReplacementWindow(path.observation(), side, stage, old, new, lag), env, mode)

        path.book.renew_rival_quotes(bid, ask, None, path.reducible)
        path.publish_image()
        path.advance_price(_add_units(at(.25), lag))
        orders = decision(ReplacementWindow(path.observation(), side, 0, None, None, lag), env, mode)
        if not orders:
            path.advance_price(at(2))
            path.sweep_mark_move(0., side*z*env.news_move)
            return self.close(path)

        # The first decision is irrevocable. Only the sender learns when it was released.
        take = mode == "taker"
        if take:
            path.advance_price(at(.60))
            path.publish_image()
        path.advance_price(law.release(mode, i))
        old = self._place(path, mode, orders, 0, side, price, at(1.5))
        if take:
            path.advance_price(at(.74))
            path.book.cancel_outside(-side, price+side, 6-x, path.rank_rng)
            path.publish(PublicBookEvent(path.now, "cancel", -side, price+side, 6-x))
        path.advance_price(env.effect_at(old.submitted))
        path.execute_due()
        if not take:
            path.advance_price(at(.58))
            path.depth_change("add", side, 1)
            path.advance_price(at(.60))
            path.publish_image()
            path.advance_price(at(.81))
            path.external_sweep(-side, 6+x, False)
            cancel = call(1, .82)
            if len(cancel) != 1 or cancel[0] != CancelIntent(old.identifier):
                raise ValueError("cancel the old post even if its entire fill is in flight")
            path.dispatch(cancel, mode)

        # The .60 image arrives exactly now. No fill or depletion distinguishing x has arrived.
        orders = call(2, .85)
        new = self._place(path, mode, orders, 2, side, price, at(1.04))
        if not take:
            path.advance_price(at(.92))
            path.execute_due()
        path.advance_price(at(.94))
        path.book.renew_rival_quotes(bid, ask, None, path.reducible)
        path.advance_price(at(.95))
        path.execute_due()
        path.advance_price(at(1.04))
        if reach:
            path.external_sweep(-side, 8, False, expire_at_cutoff=True)
        else:
            path.expire_to(path.now, True)
        path.advance_price(at(1.5))
        path.expire_to(path.now, True)
        if path.resting or path.messages or path.account.holds:
            raise ValueError("unsettled opening commitment")

        for slot in (2, 3):
            path.advance_price(at(slot))
            if slot == 2:
                path.sweep_mark_move(path.account.quantity, side*z*env.news_move)
            mid = int(path.mark())-side*5*(slot-2)
            path.book.renew_rival_quotes(mid-1, mid+1, None, path.reducible)
            path.publish_image()
            orders = call(slot+1, slot+.25)
            if orders and (len(orders) != 1 or orders[0].size > abs(path.confirmed_q)):
                raise ValueError("reduction exceeds confirmed size")
            self._place(path, mode, orders, slot+1, -side, mid, at(slot+.75))
            path.advance_price(at(slot+.35))
            path.execute_due()
            path.advance_price(at(slot+.75))
            path.external_sweep(side, 2, False, expire_at_cutoff=True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("unsettled disposal commitment")
        return self.close(path)


@dataclass(frozen=True)
class SuffixSession(_ScheduledFIFO):
    """Public dated additions with deterministic rival rates and one endowed account."""
    far: Fraction
    reach: Fraction
    low = 312500
    high = 468750
    slot = 120.
    slots = 2

    def __post_init__(self):
        for key in ("far", "reach"):
            p = getattr(self, key)
            if not _band_input(p) or not 0 <= p <= 1:
                raise ValueError("invalid opportunity probability")
            object.__setattr__(self, key, _band_number(p))

    def outcomes(self, env, launch):
        sizes = ((1, 32), (3, 32), (1, 4), (5, 8))
        r = self.reach
        weights = tuple(Fraction(*p) for p in sizes) if launch else ((1-r)/4, (1-r)/4, (1-r)/2, r)
        far = 1 if launch else self.far
        eta = _band_number(env.informed_probability)
        for side in (-1, 1):
            for d, a in ((2, 1-far), (4, far)):
                for young in (0, 1):
                    for n, q in enumerate(weights, 1):
                        for z in (-1, 0, 1):
                            p = a*q*((1-z*eta)/4 if z else Fraction(1, 2))/4
                            if p:
                                yield (side, d, young, n, z), p

    @staticmethod
    def dispatch(env, origin, lag):
        if (not _reported_number(lag) or not 0 <= _band_number(lag) <= Fraction(3, 50)
                or not _reported_number(origin) or origin < 0 or origin % 240):
            return ()
        dates = []
        for base in (origin, origin+120):
            source, end = _add_units(base, 1.), _add_units(base, 1.1)
            sent = _add_units(_add_units(base, 1.02), lag)
            if not source < sent < env.effect_at(sent) <= end:
                return ()
            dates.append((source, sent, end))
        return tuple(dates)


def suffix_preset(name, *, far, reach, move, fee=.125, adverse=.125, message=.0625):
    law = SuffixSession(far, reach)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=240.)
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=1.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move,
                   signal_rate=0., reversion=0., dislocation=0., initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   effect_delay=.02, observation_delay=.02, passive_priority=PassivePriority(.5, 1.))


class SuffixWindow(NamedTuple):
    report: PathObservation
    side: int
    launch: bool
    previous: Optional[KnownOrder]
    lag: float = 0.


class SuffixRound(_ScheduledRound):
    """Start endowed, retain all priority payments, carry the signed terminal price."""
    channels = _ScheduledRound.channels+("priority_fees",)

    def states(self, env):
        if (not isinstance(env.customer_demand, SuffixSession) or env.name == "Common"
                or env.passive_priority != PassivePriority(.5, 1.) or env.grid.tick != 1
                or env.grid.lot != 1 or env.capital_mark != 100 or env.news_move <= 0
                or not _band_input(env.informed_probability) or not 0 <= env.informed_probability <= 1
                or env.max_orders != 4 or env.message_window != 120 or env.effect_delay != .02
                or env.size_benchmark != 1):
            raise ValueError("expected the funded two-rate perpetual")
        self.check_service_book(env, 10, messages=4, priority=True)
        return (0, 1, 2, 3)

    def observe(self, state, env):
        if not _integer(state) or not 0 <= state <= 3:
            raise ValueError("expected a launch or a previous terminal mark")
        return env.customer_demand

    def settle(self, env, mode, decision, state, side, distance, young, volume, z,
               *, lag=0., final_exit=True, residue=None, verify_funding=False):
        law = self.observe(state, env)
        dates = law.dispatch(env, 0., lag)
        if (not dates or not callable(decision) or not all(map(_integer, (side, distance, young, volume, z)))
                or side not in (-1, 1) or distance not in (2, 4) or not state and distance != 4
                or young not in (0, 1) or not 1 <= volume <= 4 or z not in (-1, 0, 1)
                or type(final_exit) is not bool):
            raise ValueError("invalid signed priority appointment")
        side, distance, volume, z = map(int, (side, distance, volume, z))
        launch = not state
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        stake = path.account.priority_stake
        if state and mode != "taker":
            # Every balance below the cheapest rank improvement has the same continuation.
            units = .2 if residue is None else residue
            if not _reported_number(units) or not 0 <= units <= .2:
                raise ValueError("unexpected remaining priority balance")
            stake.initial = stake.units = units
        previous = (int(state)-2)*env.news_move if state else 0.
        path.spot = path.initial_mark = _add_units(env.capital_mark, previous)
        path.initial_nav = path.account.equity(path.mark())
        path.sweep_mark_move(0., -previous)
        price = int(env.capital_mark)-side*distance
        path.book.renew_rival_quotes(min(price, price+side), max(price, price+side), None, path.reducible)
        path.book.store(side, price, [(path.book.legacy, 1)])
        for when, rate in ((.84 if young else .63, law.high-1), (.94, law.low-1)):
            path.advance_price(when)
            path.book.join(side, price, 0, 1, rate)
            path.publish(PublicBookEvent(when, "add", side, price, 1))
        ticket = None
        for i, (source, sent, cutoff) in enumerate(dates):
            path.advance_price(source)
            if i:
                path.sweep_mark_move(path.account.quantity, side*z*env.news_move)
                mid = int(path.mark())
                path.book.renew_rival_quotes(mid-1, mid+1, None, path.reducible)
            path.publish_image()
            path.advance_price(sent)
            view = path.observation()
            orders = decision(SuffixWindow(view, side, launch, ticket, lag), env, mode)
            if (i and orders and not view.inventory or any(
                    o.side != (-side if i else side) or o.reduce_only is not bool(i)
                    or o.size != 1 or o.good_through != cutoff for o in orders)):
                raise ValueError("expected one nominated lot through this cutoff")
            self.submit(path, mode, i, orders, cutoff=cutoff)
            if not i:
                if path.known:
                    ticket = next(iter(path.known.values()))
                path.external_sweep(-side, volume, False, expire_at_cutoff=True)
            elif final_exit:
                path.external_sweep(side, 1, False, expire_at_cutoff=True)
            else:
                path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds or stake.pending:
                raise ValueError("unsettled priority service")
        if verify_funding and launch and mode != "taker" and stake.units > .2:
            raise ValueError("the first payment left spendable stake, retain the actual balance as a state")
        return self.close(path)

    def branches(self, state, env, mode, decision):
        masses = {}
        for outcome, p in env.customer_demand.outcomes(env, not state):
            cash, move, _, residual = self.settle(env, mode, decision, state, *outcome, verify_funding=True)
            if residual:
                raise ValueError("a continuing position requires an inventory state")
            key = (2+outcome[0]*outcome[-1], cash, move)
            masses[key] = masses.get(key, 0)+p
        for (target, cash, move), p in masses.items():
            yield MarketBranch(target, p, cash, move)


@dataclass(frozen=True)
class RefillSession(_ScheduledFIFO):
    """One real sweep, either before the first expiry or after a fresh queue entry."""
    slot: float
    far: Fraction
    early: Fraction
    strong: Fraction
    slots = 4
    cutoff_quarters = 3
    responses = (DisplayedSupplyResponse(1, Fraction(5, 8)), DisplayedSupplyResponse(5, Fraction(1, 8)))

    def __post_init__(self):
        if not _reported_number(self.slot) or self.slot < .004:
            raise ValueError("expected a usable quarter-slot")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for field in ("far", "early", "strong"):
            p = getattr(self, field)
            if not _band_input(p) or not 0 <= p <= 1:
                raise ValueError("expected probability of a signed service event")
            object.__setattr__(self, field, _band_number(p))
        self._check_clock(2)

    def outcomes(self, env):
        # Partition the hidden uniform at every threshold that a permissible action can reach.
        cuts = sorted({Fraction(0), Fraction(1)} | {
            response.probability(n, exact=True) for response in self.responses for n in (2, 3)})
        eta = _band_number(env.informed_probability)
        for side in (-1, 1):
            for d, a in ((2, 1-self.far), (5, self.far)):
                for kind, b in ((0, 1-self.strong), (1, self.strong)):
                    for u, end in zip(cuts, cuts[1:]):
                        for early, t in ((0, 1-self.early), (1, self.early)):
                            for z in (-1, 0, 1):
                                p = a*b*(end-u)*t*((1-z*eta)/4 if z else Fraction(1, 2))/2
                                if p:
                                    yield (side, d, kind, u, early, z), p


def refill_preset(name, *, far, early, message, move, fee=.125, adverse=.125, strong=.5, slot=60.):
    law = RefillSession(slot, far, early, strong)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=1.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move,
                   signal_rate=0., reversion=0., dislocation=0., initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   effect_delay=law.at(.25), observation_delay=law.at(.25))


class RefillWindow(NamedTuple):
    report: PathObservation
    side: int
    strong: int
    early: Optional[int]
    previous: Optional[KnownOrder]
    lag: float = 0.


class RefillRound(_AggregatedRound):
    """Apply an outside placement to the actual ladder between the two order windows."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, RefillSession) or env.name == "Common"
                or not _band_input(env.informed_probability) or not 0 <= env.informed_probability <= 1
                or env.message_window != law.slot or env.max_orders != 4
                or env.size_benchmark != env.grid.lot):
            raise ValueError("expected one nominated lot and one dated placement proposal")
        self.check_service_book(env, 10, messages=4)
        return (0,)

    def settle(self, env, mode, decision, side, distance, strong, proposal, early, z,
               *, lag=0., final_exit=True):
        law, grid = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, (0, 1, 2)):
            raise ValueError("reserve all three callbacks before entering either queue")
        if (not all(map(_integer, (side, distance, strong, early, z))) or type(final_exit) is not bool
                or side not in (-1, 1) or distance not in (2, 5) or z not in (-1, 0, 1)
                or strong not in (0, 1) or early not in (0, 1)
                or not _band_input(proposal) or not 0 <= proposal < 1):
            raise ValueError("invalid outside proposal or sweep")
        side, distance, strong, early, z = map(int, (side, distance, strong, early, z))
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        touch = int(_decimal(path.mark())/_decimal(grid.tick))-side*distance
        path.book.renew_rival_quotes(min(touch, touch+side), max(touch, touch+side), None, path.reducible)
        for level in (touch, touch-side):
            path.book.store(side, level, [(0, 1)])
        ticket = None
        for i in range(3):
            path.advance_price(law.at(i))
            if i == 2:
                path.sweep_mark_move(path.account.quantity, side*z*env.news_move)
                mid = int(_decimal(path.mark())/_decimal(grid.tick))
                view = self.deliver(path, i, mid-1, mid+1, lag)
            else:
                # Never renew between openings. A successful rival retains its place.
                path.publish_image()
                path.advance_price(_add_units(law.at(i+.25), lag))
                view = path.observation()
            orders = decision(RefillWindow(view, side, strong, early if i else None, ticket, lag), env, mode)
            if orders and (i == 1 and (early or view.inventory) or i == 2 and not view.inventory):
                raise ValueError("no second sweep or uncovered reduction")
            direction = -side if i == 2 else side
            if any(o.side != direction or o.reduce_only is not (i == 2) or o.size != grid.lot
                   or o.good_through != law.at(i+.75) for o in orders):
                raise ValueError("expected a signed single-lot service order through this cutoff")
            self.submit(path, mode, i, orders)
            if path.known:
                ticket = next(iter(path.known.values()))
            if not i:
                shown = sum(n for _, n in path.book.displayed_levels(side, 2))
                if shown not in (2, 3):
                    raise ArithmeticError("unexpected displayed depth before the rival proposal")
                if _band_number(proposal) < law.responses[strong].probability(shown, exact=True):
                    path.depth_change("add", side, 1)
            if i == 1-early:
                path.external_sweep(-side, 2, False, expire_at_cutoff=True)
            elif i == 2 and final_exit:
                path.external_sweep(side, 1, False, expire_at_cutoff=True)
            else:
                path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("unresolved order after the customer cutoff")
        return self.close(path)


@dataclass(frozen=True)
class DisposalSession(_ScheduledFIFO):
    """A nominated block, two limited disposal dates and one terminal customer."""
    slot: float
    far: Fraction
    back: Fraction
    intake: Fraction
    reach: Fraction
    slots = 5
    cutoff_quarters = 3
    schedules = ((0, 1, 3), (3, 2, 0))
    limits = (4, 2, 2, 4)

    def __post_init__(self):
        if not _reported_number(self.slot) or self.slot < .004:
            raise ValueError("expected a usable quarter-slot")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for key in ("far", "back", "intake", "reach"):
            p = getattr(self, key)
            if not _band_input(p) or not 0 <= p <= 1:
                raise ValueError("invalid schedule or sweep probability")
            object.__setattr__(self, key, _band_number(p))
        self._check_clock(2)

    def outcomes(self, env):
        from itertools import product
        eta = _band_number(env.informed_probability)
        for distance, a in ((4, 1-self.far), (7, self.far)):
            for costs, b in zip(self.schedules, (1-self.back, self.back)):
                for opening, first, second in product((0, 1), repeat=3):
                    w = a*b*(self.intake if opening else 1-self.intake)
                    for hit in (first, second):
                        w *= self.reach if hit else 1-self.reach
                    for side in (-1, 1):
                        for signs in product((-1, 1), repeat=3):
                            prob = w*(1-signs[0]*eta)/16
                            if prob:
                                yield (side, distance, costs, opening, first, second, signs), prob


def disposal_preset(name, *, far, back, intake, reach, slot=48., fee=.25, message=.5,
                    adverse=.125, move=2):
    law = DisposalSession(slot, far, back, intake, reach)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(5))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=4.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move,
                   signal_rate=0., reversion=0., dislocation=0., initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   effect_delay=law.at(.25), observation_delay=law.at(.25))


class DisposalWindow(NamedTuple):
    report: PathObservation
    side: int
    costs: tuple
    before: float
    previous: Optional[KnownOrder]
    lag: float = 0.


class DisposalRound(_AggregatedRound):
    """The current account, signed mandate and disposal terms are observable at each date."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, DisposalSession) or env.name == "Common"
                or not _band_input(env.informed_probability) or not 0 <= env.informed_probability <= 1
                or env.message_window != law.slot or env.max_orders != 4
                or env.size_benchmark != env.grid.units(4)):
            raise ValueError("expected a four-lot disposal mandate")
        self.check_service_book(env, 10+2*int(_decimal(env.news_move)/_decimal(env.grid.tick)), messages=4)
        return (0,)

    def settle(self, env, mode, decision, side, distance, costs, opening, first, second, shocks,
               *, lag=0., final_exit=True):
        law, grid = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, (0, 1, 2, 3)):
            raise ValueError("reserve all four appointments before acquisition")
        if (not isinstance(costs, tuple) or not isinstance(shocks, tuple) or type(final_exit) is not bool
                or not all(map(_integer, (side, distance, *costs, opening, first, second, *shocks)))
                or side not in (-1, 1) or distance not in (4, 7) or costs not in law.schedules
                or len(shocks) != 3 or any(s not in (-1, 1) for s in shocks)
                or any(i not in (0, 1) for i in (opening, first, second))):
            raise ValueError("invalid disposal calendar")
        side, costs = int(side), tuple(map(int, costs))
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        before, ticket = 0., None
        demand = (opening, first, second, final_exit)
        for i, concession in enumerate((int(distance), *costs)):
            path.advance_price(law.at(i))
            if i:
                path.sweep_mark_move(path.account.quantity, side*int(shocks[i-1])*env.news_move)
            mid = int(_decimal(path.mark())/_decimal(grid.tick))-side*concession
            view = self.deliver(path, i, mid-1, mid+1, lag)
            orders = decision(DisposalWindow(view, side, costs, before, ticket, lag), env, mode)
            direction = -side if i else side
            if any(o.reduce_only is not bool(i) or o.side != direction
                   or o.good_through != law.at(i+.75) or o.size > grid.units(law.limits[i])
                   or i and o.size > abs(view.inventory) for o in orders):
                raise ValueError("expected one funded acquisition or capped reduction")
            self.submit(path, mode, i, orders)
            before, ticket = view.inventory, next(iter(path.known.values()), None)
            if demand[i]:
                path.external_sweep(-direction, law.limits[i], False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("unresolved exposure at disposal cutoff")
        return self.close(path)


@dataclass(frozen=True)
class DepthSession(_ScheduledFIFO):
    """Three noisy touch sizes, a possible two-sided withdrawal, then a fresh opening."""
    slot: float
    far: Fraction
    reach: Fraction
    stay: Fraction = Fraction(15, 16)
    accuracy: Fraction = Fraction(3, 4)
    slots = 6
    cutoff_quarters = 3

    def __post_init__(self):
        if not _reported_number(self.slot) or self.slot < .004:
            raise ValueError("expected a usable quarter-slot")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for field in ("far", "reach", "stay", "accuracy"):
            value = getattr(self, field)
            if not _band_input(value) or not 0 <= value <= 1:
                raise ValueError("invalid opportunity, transition or emission probability")
            object.__setattr__(self, field, _band_number(value))
        self._check_clock(2)

    @lru_cache(maxsize=64)
    def paths(self):
        """Enumerate the hidden path separately from the dealer's recursion."""
        from itertools import product
        masses = {}
        for hidden in product((0, 1), repeat=4):
            weight = Fraction(1, 2)
            for i in range(3):
                weight *= self.stay if hidden[i] == hidden[i+1] else 1-self.stay
            for bits in product((0, 1), repeat=3):
                mass = weight
                for i, bit in enumerate(bits):
                    mass *= self.accuracy if bit == hidden[i] else 1-self.accuracy
                key = bits, hidden[-1]
                masses[key] = masses.get(key, 0)+mass
        return tuple((key, p) for key, p in sorted(masses.items()) if p)

    def outcomes(self, env):
        eta = _band_number(env.informed_probability)
        users = ((0, 1-self.reach), (1, self.reach))
        for (bits, bad), prob in self.paths():
            for distance, a in ((9, self.far), (6, 1-self.far)):
                for side in (-1, 1):
                    for early, r in (((0, 1),) if bad else users):
                        for late, b in users:
                            for z, w in ((-1, (1+eta)/4), (0, Fraction(1, 2)), (1, (1-eta)/4)):
                                p = prob*a*r*b*w/2
                                if p:
                                    yield (side, distance, bits, bad, early, late, z), p


def depth_preset(name, *, far, reach, slot=40., fee=.125, message=1.125, adverse=.125,
                 move=6, stay=.9375, accuracy=.75):
    law = DepthSession(slot, far, reach, stay, accuracy)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(6))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=1.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move,
                   signal_rate=0., reversion=0., dislocation=0., initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   effect_delay=law.at(.25), observation_delay=law.at(.25))


class DepthRecord(NamedTuple):
    source: float
    touch: Touch
    mark: float


class DepthWindow(NamedTuple):
    report: PathObservation
    side: int
    history: tuple
    opening: Optional[KnownOrder]
    lag: float = 0.


class DepthRound(_AggregatedRound):
    """Only the visible side, delivered history and sent ticket enter the policy."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, DepthSession) or env.name == "Common"
                or not _band_input(env.informed_probability) or not 0 <= env.informed_probability <= 1
                or env.message_window != law.slot or env.max_orders != 4
                or env.size_benchmark != env.grid.lot or env.effect_delay < law.at(.25)):
            raise ValueError("expected two one-lot opportunities after the three depth reports")
        self.check_service_book(env, 12, messages=4)
        return (0,)

    def settle(self, env, mode, decision, side, distance, bits, bad, early, late, z,
               *, lag=0., final_exit=True):
        law, grid = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, (2, 3, 4)):
            raise ValueError("reserve both openings and the reduction appointment")
        if (not isinstance(bits, tuple) or len(bits) != 3 or type(final_exit) is not bool
                or not all(map(_integer, (side, distance, *bits, bad, early, late, z)))
                or abs(int(side)) != 1 or distance not in (6, 9) or abs(int(z)) > 1
                or any(i not in (0, 1) for i in (*bits, bad, early, late)) or bad and early):
            raise ValueError("invalid liquidity record, customer or shock")
        side, distance, z = int(side), int(distance), int(z)
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        history, ticket = (), None
        for slot in range(5):
            path.advance_price(law.at(slot))
            if slot == 4:
                path.sweep_mark_move(path.account.quantity, side*z*env.news_move)
            offset = 0 if slot == 4 else distance-int(slot == 3)
            mid = int(_decimal(path.mark())/_decimal(grid.tick))-side*offset
            thin = side if slot < 3 and bits[slot] else 0
            view = self.deliver(path, slot, mid-1, mid+1, lag, thin=thin)
            if slot < 3:
                history += (DepthRecord(view.image.source, view.image.touch, view.image.perp_mark),)
            if slot < 2:
                continue
            orders = decision(DepthWindow(view, side, history, ticket, lag), env, mode)
            reduce = slot == 4
            if any(o.reduce_only != reduce or o.side != (-side if reduce else side)
                   or o.good_through != law.at(slot+.75) for o in orders):
                raise ValueError("expected a dated instruction for the nominated lot")
            self.submit(path, mode, slot, orders, withdraw=slot == 2 and bad)
            if not reduce and path.known:
                ticket, = path.known.values()
            lots = (early, late, int(final_exit))[slot-2]
            if lots:
                path.external_sweep(side if reduce else -side, 1, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("surviving commitment after an appointment")
        return self.close(path)


@dataclass(frozen=True)
class ExpirySession(_ScheduledFIFO):
    """One dated firm quote. A later customer selects the terminal mark."""
    slot: float
    far: Fraction
    early: Fraction
    near_ticks: int = 8
    slots = 4
    cutoff_quarters = 3
    forecasts = (Fraction(1, 8), Fraction(1))

    def __post_init__(self):
        if (not _reported_number(self.slot) or self.slot < .004
                or not _integer(self.near_ticks) or self.near_ticks < 0):
            raise ValueError("expected a usable quarter-slot and whole ticks")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        object.__setattr__(self, "near_ticks", int(self.near_ticks))
        for field in ("far", "early"):
            p = getattr(self, field)
            if not _band_input(p) or not 0 <= p <= 1:
                raise ValueError("invalid book or arrival probability")
            object.__setattr__(self, field, _band_number(p))
        self._check_clock(2)

    def outcomes(self, env):
        eta = _band_number(env.informed_probability)
        r = self.early
        for distance, a in ((4, self.far), (2, 1-self.far)):
            for side in (-1, 1):
                for u in self.forecasts:
                    for early, w in ((0, 1-r), (1, r/2), (2, r/2)):
                        for late in (0, 2):
                            for z in (-1, 1):
                                mass = a*w*(1+z*(1-late)*u*eta)/16
                                if mass:
                                    yield (side, distance, u, early, late, z), mass


def expiry_preset(name, *, far, early, slot=60., fee=.125, message=.0625,
                  adverse=.875, move=6, near_ticks=8):
    law = ExpirySession(slot, far, early, near_ticks)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, half_spread=1., size_benchmark=2.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move,
                   signal_rate=0., reversion=0., dislocation=0., initial_margin=.2,
                   maintenance_margin=.1, snapshot_interval=law.slot, message_window=law.slot,
                   effect_delay=law.at(.25), observation_delay=law.at(.25))


class ExpiryWindow(NamedTuple):
    report: PathObservation
    forecast: Optional[Fraction]
    opening: Optional[KnownOrder]
    lag: float = 0.


class ExpiryRound(_ScheduledRound):
    """Preserve the same FIFO order, its residual and holds through both customers."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, ExpirySession) or env.name == "Common"
                or not _band_input(env.informed_probability) or not 0 <= env.informed_probability <= 1
                or env.message_window != law.slot or env.max_orders != 4
                or env.size_benchmark != env.grid.units(2)):
            raise ValueError("expected a two-lot service with unused message capacity")
        self.check_service_book(env, max(4, law.near_ticks), messages=4)
        return (0,)

    def settle(self, env, mode, decision, side, distance, u, early, late, z,
               *, lag=0., final_exit=True):
        law, grid = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, (0, 2)):
            raise ValueError("reserve opening and reduction callbacks")
        if (not all(map(_integer, (side, distance, early, late, z)))
                or not _band_input(u) or u not in law.forecasts or type(final_exit) is not bool):
            raise ValueError("invalid service report or event")
        side, distance, early, late, z = map(int, (side, distance, early, late, z))
        if (abs(side) != 1 or distance not in (2, 4) or early not in (0, 1, 2)
                or late not in (0, 2) or abs(z) != 1):
            raise ValueError("invalid book, customer or mark")
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        mid = int(_decimal(path.mark())/_decimal(grid.tick))-side*distance
        view = self.deliver(path, 0, mid-1, mid+1, lag)
        orders = decision(ExpiryWindow(view, u, None, lag), env, mode)
        if any(o.reduce_only or o.side != side or o.good_through not in
               (law.at(.75), law.at(1.75)) for o in orders):
            raise ValueError("expected a dated opening in the service direction")
        self.submit(path, mode, 0, orders)
        ticket = next(iter(path.known.values()), None)
        for slot, size in enumerate((early, late)):
            if slot:
                path.advance_price(law.at(1))
                path.publish_image()
                path.advance_price(law.at(1.75))
                path.expire_to(path.now, False)
            if size:
                path.external_sweep(-side, size, False)
            path.expire_to(path.now, True)
        if path.resting or path.messages or path.account.holds:
            raise ValueError("executable opening survived its final customer")
        path.advance_price(law.at(2))
        move = env.news_move if distance == 4 else grid.price(law.near_ticks)
        path.sweep_mark_move(path.account.quantity, side*z*move)
        mid = int(_decimal(path.mark())/_decimal(grid.tick))
        view = self.deliver(path, 2, mid-1, mid+1, lag)
        orders = decision(ExpiryWindow(view, u, ticket, lag), env, mode)
        if any(not o.reduce_only or o.side != -side or o.good_through != law.at(2.75)
               for o in orders):
            raise ValueError("expected an opposite reducing instruction")
        self.submit(path, mode, 2, orders)
        if final_exit:
            path.external_sweep(side, 2, False)
        path.expire_to(path.now, True)
        return self.close(path)



@dataclass(frozen=True)
class QuotaSession(_ScheduledFIFO):
    """Two customer opportunities share one instruction. A fresh allowance buys an exit."""
    slot: float
    narrow: Fraction
    reach: Fraction
    wide_ticks: int = 8
    slots = 4
    cutoff_quarters = 3
    forecasts = (Fraction(1, 8), Fraction(3, 8))

    def __post_init__(self):
        if (not _reported_number(self.slot) or self.slot < .004
                or not _integer(self.wide_ticks) or self.wide_ticks < 0):
            raise ValueError("expected a usable quarter-slot and a whole-tick wide-book shock")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        object.__setattr__(self, "wide_ticks", int(self.wide_ticks))
        for name in ("narrow", "reach"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid opportunity frequency")
            object.__setattr__(self, name, _band_number(x))
        self._check_clock(2)

    def customers(self, narrow, slot):
        """Dealer side that would intercept the external lot, relative to the public sign."""
        if narrow:
            return ((1, self.reach), (0, 1-self.reach))
        main = -1 if slot else 1
        return ((main, Fraction(3+slot, 10)), (-main, Fraction(1, 5)), (0, Fraction(5-slot, 10)))

    def outcomes(self, env):
        for narrow, a in ((True, self.narrow), (False, 1-self.narrow)):
            bad = _band_number(env.informed_probability) if narrow else Fraction(1, 2)
            for sign in (-1, 1):
                for dry in self.forecasts:
                    late = [(None, dry)]+[(s, (1-dry)*w) for s, w in self.customers(narrow, 1)]
                    for first, p in self.customers(narrow, 0):
                        for second, v in late:
                            for z, u in ((-1, bad/2), (0, Fraction(1, 2)), (1, (1-bad)/2)):
                                mass = a*p*v*u/4
                                if mass:
                                    yield (narrow, sign, dry, first, second, z), mass


def quota_preset(name, *, narrow, reach, slot=60., fee=.125, message=.0625,
                 adverse=.625, move=4, wide_ticks=8):
    law = QuotaSession(slot, narrow, reach, wide_ticks)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, size_benchmark=1., half_spread=1.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., initial_margin=.2, maintenance_margin=.1,
                   observation_delay=law.at(.25), effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=2, max_messages=1, message_window=law.at(2))


class QuotaWindow(NamedTuple):
    report: PathObservation
    sign: int
    dry: Optional[Fraction]
    opening: Optional[KnownOrder]
    lag: float = 0.


class QuotaRound(_ScheduledRound):
    """The opening admission belongs to MessageWindow, even on an unfilled post."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, QuotaSession) or self.block_seconds != law.at(4)
                or env.name == "Common" or not 0 <= env.informed_probability <= 1
                or env.message_window != law.at(2) or env.max_orders != 2
                or env.size_benchmark != env.grid.lot):
            raise ValueError("expected two independent two-slot message windows")
        self.check_service_book(env, max(6, law.wide_ticks))
        return (0,)

    def settle(self, env, mode, decision, narrow, sign, dry, first, second, z,
               *, lag=0., final_exit=True):
        law, grid = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, range(3)):
            raise ValueError("reserve both openings and the reduction callback")
        if (type(narrow) is not bool or type(final_exit) is not bool or not _band_input(dry)
                or dry not in law.forecasts or not all(map(_integer, (sign, first, z)))
                or abs(int(sign)) != 1 or abs(int(z)) > 1 or first not in dict(law.customers(narrow, 0))
                or second is not None and (not _integer(second) or second not in dict(law.customers(narrow, 1)))):
            raise ValueError("invalid forecast, customer or mark")
        sign, z = int(sign), int(z)
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        ticket = None
        for slot, customer in enumerate((first, second, None)):
            path.advance_price(law.at(slot))
            if slot == 2:
                move = env.news_move if narrow else grid.price(law.wide_ticks)
                path.sweep_mark_move(path.account.quantity, sign*z*move)
            live = customer is not None
            half = 3 if live and not narrow else 1
            distance = (5+slot) if live and narrow else 0
            mid = int(_decimal(path.mark())/_decimal(grid.tick))-sign*distance
            view = self.deliver(path, slot, mid-half, mid+half, lag)
            orders = decision(QuotaWindow(view, sign, dry if slot == 0 else None, ticket, lag), env, mode)
            if any(o.reduce_only != (slot == 2) or o.good_through != law.at(slot+.75) for o in orders):
                raise ValueError("expected a dated opening or a reduction at the reset")
            self.submit(path, mode, slot, orders)
            if slot < 2 and path.known:
                ticket, = path.known.values()
            if customer:
                path.external_sweep(-sign*int(customer), 1, False)
            if slot == 2 and final_exit:
                # Independent outside orders on each side, even when the dealer is flat.
                for side in (1, -1):
                    path.external_sweep(side, 1, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("executable commitment survived the cutoff")
        return self.close(path)



@dataclass(frozen=True)
class PoolSession(_ScheduledFIFO):
    """Four appointments. The second customer's reach and outside score are dependent."""
    slot: float
    early: Fraction
    late: Fraction
    first_ticks: int
    slots = 4
    cutoff_quarters = 3
    reports = (Fraction(1, 8), Fraction(7, 8))

    def __post_init__(self):
        if (not _reported_number(self.slot) or self.slot < .004
                or not _integer(self.first_ticks) or self.first_ticks < 0):
            raise ValueError("expected a quarter-slot delay of at least 1 ms and whole ticks")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        object.__setattr__(self, "first_ticks", int(self.first_ticks))
        for name in ("early", "late"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid customer probability")
            object.__setattr__(self, name, _band_number(x))
        self._check_clock(2)

    def outcomes(self, env):
        half = Fraction(1, 2)
        adverse = _band_number(env.informed_probability)
        for side in (-1, 1):
            for first, a in ((True, self.early), (False, 1-self.early)):
                for j, b in ((-1, half/2), (0, half), (1, half/2)):
                    for u in self.reports:
                        # No unobserved capacity draw is needed on a miss.
                        for k, hit, low in ((0, 1-self.late, half), (1, self.late/2, 1-u),
                                            (2, self.late/2, u)):
                            for rival, w in ((2, low), (14, 1-low)):
                                for z, d in ((-1, adverse/2), (0, half), (1, (1-adverse)/2)):
                                    p = a*b*hit*w*d/4
                                    if p:
                                        yield (side, first, j, u, k, rival, z), p


def pool_preset(name, *, early, late, first_ticks, slot=60., fee=.25, message=.0625,
                adverse=.75, move=4):
    """Perpetual, one maker-volume pool per visit and no volume tiers."""
    law = PoolSession(slot, early, late, first_ticks)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, size_benchmark=2., half_spread=1.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., initial_margin=.2, maintenance_margin=.1,
                   observation_delay=law.at(.25), effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=1, max_messages=1, message_window=law.slot,
                   reward_period=law.at(4), tier_period=law.at(4))


class PoolWindow(NamedTuple):
    report: PathObservation
    association: Optional[Fraction]
    lag: float = 0.


class PoolRound(_ScheduledRound):
    """Disclose a forecast at the second opening, reveal the actual score only at payment."""

    def states(self, env):
        law = env.customer_demand
        if (not isinstance(law, PoolSession) or self.block_seconds != law.at(4)
                or env.name == "Common" or not 0 <= env.informed_probability <= 1):
            raise ValueError("expected one four-slot reward period")
        self.check_incentive_book(env, law.first_ticks)
        return (0,)

    def settle(self, env, mode, decision, side, first, j, u, k, rival, z,
               *, lag=0., final_exit=True):
        law, grid = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, range(4)):
            raise ValueError("reserve all four callbacks before admission")
        if (not all(map(_integer, (side, j, k, rival, z))) or type(first) is not bool
                or type(final_exit) is not bool or not _band_input(u) or u not in law.reports):
            raise ValueError("invalid pool event or forecast")
        side, j, k, rival, z = map(int, (side, j, k, rival, z))
        if (abs(side) != 1 or abs(j) > 1 or not 0 <= k <= 2 or rival not in (2, 14) or abs(z) > 1):
            raise ValueError("unexpected side, mark, capacity or rival score")
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        clock = path.incentives = PoolClock(env, True, False)
        for slot, distance in enumerate((4, 0, 1, 0)):
            path.advance_price(law.at(slot))
            if not distance:
                change = (grid.price(j*law.first_ticks) if slot == 1 else z*env.news_move)
                path.sweep_mark_move(path.account.quantity, side*change)
            mid = int(_decimal(path.mark())/_decimal(grid.tick))-side*distance
            view = self.deliver(path, slot, mid-1, mid+1, lag)
            window = PoolWindow(view, u if slot == 2 else None, lag)
            orders = decision(window, env, mode)
            cap = 1 if slot < 2 else 2
            if any(o.reduce_only != bool(slot % 2) or o.side != (side if distance else -side)
                   or o.size > grid.units(cap) for o in orders):
                raise ValueError("order outside the service side, size or reduction mandate")
            self.submit(path, mode, slot, orders)
            demand = (int(first), 1, k, 2*int(final_exit))[slot]
            if demand:
                path.external_sweep(-side if distance else side, demand, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("a pool appointment left an executable commitment")
        path.advance_price(self.block_seconds)
        payment = clock.advance(path.now, rival)
        path.account.add_cash(payment)
        path.add_flow("rewards", payment)
        return self.close(path)



@dataclass(frozen=True)
class TierSession(_ScheduledFIFO):
    """Qualifying executions in a completed interval set both next-period charges."""
    slot: float
    early: Fraction
    late: Fraction
    second: Fraction
    discount: Fraction
    slots = 8
    cutoff_quarters = 3

    def __post_init__(self):
        if not _reported_number(self.slot) or self.slot < .004:
            raise ValueError("each quarter slot must support the minimum latency")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for name in ("early", "late", "second", "discount"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid customer probability or fee reduction in ticks")
            object.__setattr__(self, name, _band_number(x))
        self._check_clock(2)

    def fee(self, env, kind, previous_lots):
        base = env.trading_fee(kind)
        if _count(previous_lots) < 6:
            return base
        return Fee(float(_band_number(base.per_share)-self.discount*_band_number(env.grid.tick)))

    def outcomes(self, env):
        from itertools import product
        def pair(left, right, p):
            return ((left, p), (right, 1-p))
        half = Fraction(1, 2)
        adverse = _band_number(env.informed_probability)
        changes = ((0, half), (-1, adverse/2), (1, (1-adverse)/2))
        for draw in product(pair(1, -1, half), pair(1, 2, half), pair(True, False, self.early),
                            pair(-1, 1, half), pair(True, False, self.late),
                            pair(2, 1, self.second), changes):
            event, mass = zip(*draw)
            p = math.prod(mass)
            if p:
                yield event, p


def tier_preset(name, *, early, late, second=.5, discount=.375, slot=30., fee=.5,
                adverse=.5625, move=4, message=.0625):
    """Three round trips. Only the first two can qualify the third for lower fees."""
    law = TierSession(slot, early, late, second, discount)
    base = _inventory_service_market(maker=fee, taker=fee, message=message, decision=law.at(8))
    return replace(base, name=name, customer_demand=law, size_benchmark=2., half_spread=1.,
                   size_law=((1, 1.),), informed_probability=adverse, news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., initial_margin=.2, maintenance_margin=.1,
                   observation_delay=law.at(.25), effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=1, max_messages=1, message_window=law.slot,
                   tier_period=law.at(4), reward_period=law.at(4))


class TierWindow(NamedTuple):
    report: PathObservation
    lots: int
    previous_lots: int
    lag: float = 0.


class TierRound(_ScheduledRound):
    """Six traded windows and two quiet ones. Advances use the published fee clock."""

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, TierSession):
            raise ValueError("expected two four-slot tariff periods")
        self.check_incentive_book(env, 13)
        if (_band_number(law.fee(env, "maker", 6).per_share) !=
                _band_number(env.maker_fee)-law.discount*_band_number(env.grid.tick)):
            raise ValueError("unrepresentable fee schedule")
        return (0,)

    def settle(self, env, mode, decision, side, size, first, shock, last, depth, move,
               *, lag=0., final_exit=True):
        law, g = env.customer_demand, env.grid
        if not callable(decision) or not law.supports_lag(env, lag, range(6)):
            raise ValueError("all six dated callbacks must be feasible before admission")
        inputs = side, size, shock, depth, move
        if not all(map(_integer, inputs)) or any(type(x) is not bool for x in (first, last, final_exit)):
            raise ValueError("expected signed ticks, integer sizes and customer indicators")
        side, size, shock, depth, move = map(int, inputs)
        if (abs(side) != 1 or size not in (1, 2) or abs(shock) != 1
                or depth not in (1, 2) or abs(move) > 1):
            raise ValueError("invalid fee session outcome")
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        clock = path.incentives = TierClock(env, False, True)
        for slot, distance in enumerate((6-size, 0, 3, 0, 5, 0)):
            path.advance_price(law.at(slot))
            if slot in (3, 5):
                change = 2*shock*g.tick if slot == 3 else move*env.news_move
                path.sweep_mark_move(path.account.quantity, side*change)
            mid = int(_decimal(path.mark())/_decimal(g.tick))-side*distance
            view = self.deliver(path, slot, mid-1, mid+1, lag)
            orders = decision(TierWindow(view, clock.lots, clock.previous_lots, lag), env, mode)
            cap = (size, size, 1, 1, 2, 2)[slot]
            if any(o.reduce_only != bool(slot%2) or o.side != (side if distance else -side)
                   or o.size > g.units(cap) for o in orders):
                raise ValueError("order outside the nominated side, size or reduction mandate")
            if slot == 4:
                # The previously displayed contra thins before effect. A single
                # price-bounded IOC cannot reach the next tick.
                path.book.store(-side, mid+side, [(0, depth)])
            self.submit(path, mode, slot, orders)
            if distance:
                hit = (first, shock < 0, last)[slot//2]
                if hit:
                    path.external_sweep(-side, (size, 1, depth)[slot//2], False)
            elif slot != 5 or final_exit:
                path.external_sweep(side, cap, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("a fee appointment left an executable commitment")
        result = self.close(path)
        clock.advance(path.now)
        if clock.previous_lots > 4 or clock.fee("taker") != env.trading_fee("taker"):
            raise ArithmeticError("the next visit cannot inherit a discount")
        return result


@dataclass(frozen=True)
class ResaleSession(_ScheduledFIFO):
    """Two spot sales into one owner's bids, followed by two outside buyers."""
    slot: float
    second_a: Fraction
    second_b: Fraction
    cheap_b: Fraction
    slots = 2
    cutoff_quarters = 3
    books = ("A1","B1")

    def __post_init__(self):
        if not _reported_number(self.slot) or self.slot < .004:
            raise ValueError("a resale window must support the two message delays")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for name in ("second_a", "second_b", "cheap_b"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("invalid opening supply probability")
            object.__setattr__(self, name, _band_number(x))
        self._check_clock(2)

    def outcomes(self, env):
        from itertools import product
        def pair(left, right, p):
            return ((left, p), (right, 1-p))
        moves = pair(-1, 1, _band_number(env.informed_probability))
        for draw in product(pair(95, 100, self.cheap_b), pair(2, 1, self.second_a),
                            pair(2, 1, self.second_b), moves, moves):
            event, mass = zip(*draw)
            p = math.prod(mass)
            if p:
                yield event, p


def resale_preset(name, *, second_a, second_b, cheap_b, escrow=.75, adverse=.625,
                  slot=60., maker=.125, taker=.25, message=.0625, move=1):
    """Two funded spot accounts, with book-specific supply and independent adverse marks."""
    law = ResaleSession(slot, second_a, second_b, cheap_b)
    if not _integer(move) or not 0 < move < 90 or not _band_input(escrow) or not 0 < escrow <= 1:
        raise ValueError("expected positive mark risk and a funded opening tranche")
    base = _inventory_service_market(maker=maker, taker=taker, message=message, decision=law.at(2))
    return replace(base, name=name, customer_demand=law, size_benchmark=2., correlation=0.,
                   size_law=((1, 1.),), spot_bid_escrow_fraction=escrow, news_move=0.,
                   informed_probability=adverse, informed_move=int(move), signal_rate=0.,
                   reversion=0., dislocation=0., observation_delay=law.at(.25),
                   effect_delay=law.at(.25), snapshot_interval=slot, message_window=slot)


class ResaleRound(_ScheduledRound):
    """Physical A1 and B1 admissions and executions at the two dated opportunities."""

    def states(self, env):
        # Previous terminal price signs, including a distinct unshocked opening.
        opening = 2*_posted_cash(env.capital_mark*env.size_benchmark)
        if (opening*_posted_cash(env.spot_bid_escrow_fraction) + 4*_posted_cash(env.new_cost)
                > opening):
            raise ValueError("the bid tranche and four tickets must fit before retaining any profits")
        return ((0,0), (-1,-1), (-1,1), (1,-1), (1,1))

    def observe(self, state, env):
        if state not in self.states(env):
            raise ValueError("unknown pair of terminal price signs")
        return env.customer_demand

    def holding(self, state, env, decision):
        q = env.size_benchmark
        return (0.,)*len(self.channels), 0., np.zeros((2, 2)), (q,q,2*q)

    def driver(self, env):
        law = env.customer_demand
        if (not isinstance(law, ResaleSession) or self.block_seconds != law.at(2)
                or env.sigma or env.batch_interval or env.name == "Common"
                or not env.shared_venue1_spot_quote or env.size_at_depth < 4
                or env.observation_delay != law.at(.25) or env.effect_delay != law.at(.25)
                or env.snapshot_interval != law.slot or env.message_window != law.slot
                or env.grid != Grid(1.) or env.capital_mark != 100. or env.size_benchmark != 2.
                or not _integer(env.informed_move) or not 0 < env.informed_move < 90):
            raise ValueError("use the two-window whole-lot spot grid")
        pair = _PortfolioDriver(env, law.books, 0, True, 512, 64, False, 2, False, None, None, "fifo")
        pair.joint_seconds = {}
        return pair

    def settle(self, env, mode, policy, ask_b, size_a, size_b, x, y, *, lag=0., pair=None):
        """Pass a previous driver to retain capital, marks and reports across visits."""
        law = env.customer_demand
        if (not all(map(_integer, (ask_b, size_a, size_b, x, y))) or ask_b not in (95,100)
                or size_a not in (1,2) or size_b not in (1,2) or x not in (-1,1) or y not in (-1,1)):
            raise ValueError("expected a dated ask, two supply sizes and two mark signs")
        pair = self.driver(env) if pair is None else pair
        start = pair.now
        if pair.env != env or not law.supports_lag(env, lag, (0, 1), start):
            raise ValueError("replay requires one funded market and timely callbacks")
        def at(k):
            return _add_units(start, law.at(k))
        def balances():
            cash = pair.spot_quote.totals()[0]
            value = sum(_posted_cash(d.account.quantity*d.mark()) for d in pair.books.values())
            ledgers = [d.paid_channels(self.channels) for d in pair.books.values()]
            return cash, cash+value, tuple(sum(map(_posted_cash,row)) for row in zip(*ledgers))
        opening, wealth, before = balances()
        for slot in (0,1):
            pair.advance(at(slot))
            for book, shock, ask in zip(law.books, (x,y), (94,ask_b)):
                path = pair.books[book]
                mark = 100 + slot*shock*env.informed_move
                pair.move(path.account.asset, mark-path.spot)
                bid, offer = (mark-1, mark+1) if slot else (90, ask)
                path.book.renew_rival_quotes(bid, offer, None, path.reducible)
                path.publish_image()
            delivery = at(slot+.25)
            heappush(pair.wallet_images,(delivery,pair.spot_quote.statement(pair.now)))
            pair.advance(_add_units(delivery, lag))
            pair.decide(mode, policy, dict.fromkeys(law.books,False))
            pair.advance(env.effect_at(pair.now))
            for path in pair.books.values():
                path.expire_to(pair.now, False)
                path.execute_due()
            pair.advance(at(slot+.75))
            for book, size, floor in zip(law.books, (size_a,size_b), (93,94 if ask_b == 95 else 96)):
                path = pair.books[book]
                path.expire_to(pair.now, False)
                side, volume, limit = (1, 2, int(path.mark())) if slot else (-1, size, floor)
                mid = path.book.outside().midpoint(env.grid, exact=True)
                path.sweep_volume(side, volume, limit, False, path.outer_execution(side, mid))
                path.expire_to(pair.now, True)
        pair.advance(at(2))
        for d in pair.books.values():
            d.observation()
            if (d.known or d.account.holds or d.messages or d.confirmed_q != d.account.quantity
                    or d.account.quantity != env.size_benchmark):
                raise ArithmeticError("an incomplete resale needs another inventory state")
        cash, nav, after = balances()
        if cash < opening:
            raise ArithmeticError("cash depletion invalidates the constant-tranche reduction")
        paid = tuple(a-b for a,b in zip(after,before))
        if nav-wealth != sum(paid):
            raise ArithmeticError("two-spot ledger mismatch")
        return paid, pair

    def branches(self, state, env, mode, decision):
        for outcome, p in env.customer_demand.outcomes(env):
            cash, _ = self.settle(env, mode, decision, *outcome)
            # Settlement above starts at par. Only the existing base units
            # experience the return from the last terminal marks to par.
            x, y = outcome[-2:]
            paid = list(cash)
            paid[self.channels.index("inventory_mark")] -= _posted_cash(env.size_benchmark)*env.informed_move*sum(state)
            yield MarketBranch((x,y), p, tuple(paid), env.informed_move*(x-state[0]))


@dataclass(frozen=True)
class TransmissionSession(_ScheduledFIFO):
    """Two B1 midpoint publications, a later P1 move and two FIFO customers."""
    slot: float
    near: Fraction
    active: Fraction
    loading: Fraction
    slots = 3
    cutoff_quarters = 3

    def __post_init__(self):
        if not _reported_number(self.slot) or self.slot < .004:
            raise ValueError("a slot must support both message delays")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for name in ("near", "active", "loading"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("expected probabilities and a nonnegative sign loading")
            object.__setattr__(self, name, _band_number(x))
        self._check_clock()

    def outcomes(self, env):
        # The prior leader level and the first customer's sign are independent.
        for prior in (98, 102):
            for first in (-1, 1):
                for width, mass in ((1, self.near), (4, 1-self.near)):
                    if mass and self.active < 1:
                        yield (prior, 0, width, first, 0), mass*(1-self.active)/4
                    for y in (-1, 1):
                        for sign in (-1, 1):
                            p = mass*self.active*(1+y*sign*self.loading)/16
                            if p:
                                yield (prior, y, width, first, sign), p


def transmission_preset(name, *, loading, near=.75, active=.875, move=5, slot=40.,
                        maker=.125, taker=.25, message=.01):
    """B1 is observation only. The primary P1 book renews at each appointment."""
    law = TransmissionSession(slot, near, active, loading)
    base = _inventory_service_market(maker=maker, taker=taker, message=message, decision=law.at(3))
    return replace(base, name=name, customer_demand=law, size_benchmark=1., kappa=1.,
                   size_law=((1, 1.),), informed_probability=0., news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., initial_margin=.2, maintenance_margin=.1,
                   observation_delay=law.at(.25), effect_delay=law.at(.25), snapshot_interval=slot,
                   max_orders=1, max_messages=1, message_window=slot)


class LeaderQuote(NamedTuple):
    source: float
    touch: Touch


class TransmissionWindow(NamedTuple):
    follower: PathObservation
    leader: tuple


class TransmissionRound(_ScheduledRound):
    """A completed midpoint increment arrives before the follower's first customer."""

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, TransmissionSession) or not (
                self.block_seconds == env.decision == law.at(3)
                and env.snapshot_interval == env.message_window == law.slot
                and env.observation_delay == law.at(.25) and .001 <= env.effect_delay <= law.at(.5)):
            raise ValueError("use the three-slot transmission clock")
        grid = env.grid
        if (env.batch_interval or env.matching != "continuous" or env.max_messages != 1
                or env.max_orders != 1 or env.depth_imbalance or env.size_at_depth != 6
                or env.size_law != ((1, 1.),) or env.size_benchmark != grid.lot
                or grid.minimum_size > grid.lot or grid.minimum_notional or grid.price_origin
                or _decimal(env.capital_mark) % _decimal(grid.tick) or env.kappa <= 0
                or env.news_move < 0 or _decimal(env.news_move) % _decimal(grid.tick)
                or not grid.can_report_lots(1) or not grid.can_report_half_ticks(
                    abs(_decimal(env.capital_mark))+_decimal(env.news_move)+6*_decimal(grid.tick))
                or not 0 <= env.maker_fee <= env.taker_fee or env.new_cost < 0):
            raise ValueError("expected a centered six-deep FIFO book and whole-tick transmission")
        if any((env.sigma, env.informed_probability, env.informed_by_size, env.informed_move,
                env.hit_intercept, env.news_rate, env.liquidation_rate, env.funding_cap,
                env.drift_amplitude, env.reversion, env.dislocation, env.displayed_supply,
                env.passive_priority, env.hedge_depth_recovery)):
            raise ValueError("unmodelled process on the transmission calendar")
        return (0,)

    def settle(self, env, mode, decision, prior, y, width, first, sign, *, lag=0.,
               initial_lots=0, exit_customer=True):
        """Replay one visit, including a carried position or missing last customer in stress tests."""
        law = env.customer_demand
        if not callable(decision) or not law.supports_lag(env, lag, (1, 2)):
            raise ValueError("late or missing transmission callback")
        inputs = prior, y, width, first, sign
        if not all(map(_integer, inputs)):
            raise ValueError("expected integer transmission outcomes")
        prior, y, width, first, sign = map(int, inputs)
        if (prior not in (98, 102) or width not in (1, 4) or first not in (-1, 1)
                or y not in (-1, 0, 1) or abs(sign) != abs(y)):
            raise ValueError("invalid leader, follower, customer or book")
        if not _integer(initial_lots) or abs(int(initial_lots)) > 1 or type(exit_customer) is not bool:
            raise ValueError("expected a signed starting lot and a customer indicator")
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        if initial_lots:
            path.confirmed_q = path.account.quantity = env.grid.shares(initial_lots)
            path.account.add_cash(-path.account.quantity*path.initial_mark)

        def publication(slot, midpoint):
            return LeaderQuote(law.at(slot), Touch(midpoint-1, midpoint+1, 6, 6))
        history = (publication(0, prior), publication(1, prior+2*y))
        for slot, b, side in ((1, width, first), (2, 1, -first)):
            path.advance_price(law.at(slot))
            if slot == 2:
                path.sweep_mark_move(path.account.quantity, sign*env.news_move)
            mark = int(_decimal(path.mark())/_decimal(env.grid.tick))
            view = self.deliver(path, slot, mark-b, mark+b, lag)
            orders = decision(TransmissionWindow(view, history if slot == 1 else ()), env, mode)
            if any(order.reduce_only != (slot == 2) for order in orders):
                raise ValueError("the second appointment permits reductions only")
            self.submit(path, mode, slot, orders)
            if slot == 1 or exit_customer:
                path.external_sweep(side, 1, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("a transmission ticket survived its appointment")
        return self.close(path)


@dataclass(frozen=True)
class MarginSession(_ScheduledFIFO):
    """An isolated P1 account with a public maintenance schedule and a temporary stress."""
    slot: float
    tight: Fraction
    far: Fraction
    contra: Fraction
    stress: Fraction
    crash: Fraction
    active: Fraction
    response: Fraction
    width: int
    slots = 4
    cutoff_quarters = 3

    def __post_init__(self):
        if (not _reported_number(self.slot) or self.slot < .004
                or not _integer(self.width) or not 1 <= self.width <= 16):
            raise ValueError("invalid margin clock or forced-close spread")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        object.__setattr__(self, "width", int(self.width))
        for key in ("tight", "far", "contra", "stress", "crash", "active", "response"):
            x = getattr(self, key)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("expected probabilities and adverse loading in [0,1]")
            object.__setattr__(self, key, _band_number(x))
        if self.stress+self.crash > 1:
            raise ValueError("stress and crash are disjoint")
        self._check_clock()

    def outcomes(self, env):
        for sign in (-1, 1):
            for tight, mass in ((True, self.tight), (False, 1-self.tight)):
                for offset, weight in ((2, 1-self.far), (3, self.far)):
                    for hit, fill in ((True, self.contra), (False, 1-self.contra)):
                        for drop, chance in ((0, 1-self.stress-self.crash), (18, self.stress), (27, self.crash)):
                            for z in (-1, 0, 1):
                                move = self.active*(1-z*self.response)/2 if z else 1-self.active
                                p = mass*weight*fill*chance*move/2
                                if p:
                                    yield (sign, tight, offset, hit, drop, z), p


def margin_preset(name, *, tight=.5, far=.5, contra=.5, stress=.5, crash=1/128, active=.5,
                  response=.125, width=1, slot=60., maker=.125, taker=.25, message=1/16):
    """Opening statement, adverse interim mark, then a new outside book on recovery."""
    law = MarginSession(slot, tight, far, contra, stress, crash, active, response, width)
    base = _inventory_service_market(maker=maker, taker=taker, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, size_benchmark=2., half_spread=1.,
                   size_law=((2, 1.),), informed_probability=0., news_move=2., dislocation=0.,
                   signal_rate=0., reversion=0., initial_margin=.2, maintenance_margin=.125,
                   observation_delay=law.at(.25), effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=1, max_messages=1, message_window=law.slot)


class MarginWindow(NamedTuple):
    report: PathObservation
    maintenance: float
    lag: float = 0.


class MarginRound(_ScheduledRound):
    """One funded visit, including the venue's own forced trades and any deficit."""
    channels = _ScheduledRound.channels+("liquidation_penalty",)

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, MarginSession) or not (
                self.block_seconds == env.decision == law.at(4)
                and env.snapshot_interval == env.message_window == law.slot
                and env.observation_delay == law.at(.25) and .001 <= env.effect_delay <= law.at(.5)):
            raise ValueError("use the four-slot margin clock")
        grid = env.grid
        if (env.batch_interval or env.matching != "continuous" or env.max_messages != 1
                or env.max_orders != 1 or env.depth_imbalance or env.size_at_depth != 6
                or env.size_law != ((2, 1.),) or env.size_benchmark != grid.units(2)
                or grid.minimum_size > grid.lot or grid.minimum_notional or grid.price_origin
                or env.capital_mark != 100*grid.tick or env.news_move != 2*grid.tick
                or env.half_spread != grid.tick or env.initial_margin != .2 or env.maintenance_margin != .125
                or not 0 <= env.maker_fee <= env.taker_fee <= 2*grid.tick
                or not 0 <= env.new_cost <= grid.cash_unit):
            raise ValueError("expected the two-lot isolated account and six-deep FIFO appointments")
        # Keep the actual cash and legal maintenance comparison exact in binary,
        # including split fills and the subtraction of a short's full principal.
        if any(not _reported_number(v) or v > 8 or v*8 % 1 for v in (grid.tick, grid.lot)):
            raise ValueError("margin prices and lots use eighths through eight")
        for charge, unit in ((env.maker_fee, grid.tick), (env.taker_fee, grid.tick),
                             (env.new_cost, grid.cash_unit)):
            if (_band_number(charge)*1024) % _band_number(unit):
                raise ValueError("margin tariffs use increments of 1/1024 of the respective unit")
        if any((env.sigma, env.informed_probability, env.informed_by_size, env.informed_move,
                env.hit_intercept, env.news_rate, env.liquidation_rate, env.drift_amplitude,
                env.reversion, env.dislocation, env.displayed_supply, env.passive_priority,
                env.hedge_depth_recovery, env.funding_base, env.funding_slope, env.trade_sign_response)):
            raise ValueError("the stress visit includes no other exogenous drivers")
        return (0,)

    def settle(self, env, mode, decision, sign, tight, offset, hit, drop, z, *, lag=0., audit=None):
        law = env.customer_demand
        if not callable(decision) or not law.supports_lag(env, lag, (1, 3)):
            raise ValueError("both callbacks must reach the appointed customer")
        if (not all(map(_integer, (sign, offset, drop, z))) or abs(int(sign)) != 1
                or offset not in (2, 3) or drop not in (0, 18, 27) or abs(int(z)) > 1
                or type(tight) is not bool or type(hit) is not bool):
            raise ValueError("invalid signed book, margin tier, customer or mark")
        sign, offset, drop, z = map(int, (sign, offset, drop, z))
        path = _MarketDriver(env, "perpetual", 0, True, 128, 32, False)
        grid = env.grid
        path.account.add_cash(2*grid.cash_unit)
        path.initial_nav = path.account.cash
        rate = path.account.maintenance_margin = env.maintenance_margin if tight else 1/32

        def window(slot, center):
            view = self.deliver(path, slot, center-1, center+1, lag)
            orders = decision(MarginWindow(view, rate, lag), env, mode)
            if any(order.reduce_only != (slot == 3) for order in orders):
                raise ValueError("the second appointment permits reductions only")
            self.submit(path, mode, slot, orders)
            if slot == 1:
                path.external_sweep(-sign if hit else sign, 2, False)
            else:
                path.external_sweep(1, 2, False)
                path.external_sweep(-1, 2, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("order outlived its appointment")

        path.advance_price(law.at(1))
        window(1, 100-sign*offset)
        path.advance_price(law.at(2))
        path.sweep_mark_move(path.account.quantity, -sign*drop*grid.tick)
        center = 100-sign*drop
        bid, ask = center-law.width, center+law.width
        path.book.renew_rival_quotes(bid, ask, None, path.reducible)
        for side, tick in ((1, bid), (-1, ask)):
            path.book.store(side, tick, [(0, 1)])
        path.settle_liquidation()
        path.publish_image()
        path.advance_price(law.at(3))
        path.sweep_mark_move(path.account.quantity, sign*(drop*grid.tick+z*env.news_move))
        path.settle_liquidation()
        window(3, 100+2*sign*z)
        result = self.close(path)
        if audit is not None:
            audit(path.account.stopped, path.deficit)
        return result


@dataclass(frozen=True)
class FundingSession(_ScheduledFIFO):
    """A signed final premium sample and two lots straddling a legal payment date."""
    slot: float
    high: Fraction
    early: Fraction
    active: Fraction = Fraction(1, 2)
    response: Fraction = Fraction(1, 4)
    contra: Fraction = Fraction(1, 2)
    slots = 4
    cutoff_quarters = 3

    def __post_init__(self):
        if not _reported_number(self.slot) or _band_number(self.slot) < Fraction(1, 250):
            raise ValueError("the quarter-slot feed and order delays must support 1 ms")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        for name in ("high", "early", "active", "response", "contra"):
            x = getattr(self, name)
            if not _band_input(x) or not 0 <= x <= 1:
                raise ValueError("expected probabilities and a nonnegative response in [0,1]")
            object.__setattr__(self, name, _band_number(x))
        self._check_clock()

    def outcomes(self, env):
        for premium, weight in ((5, 1-self.high), (14, self.high)):
            for sign in (-1, 1):
                for customer in (-1, 1):
                    hit = self.contra if sign == customer else 1-self.contra
                    for early, prob in ((True, self.early), (False, 1-self.early)):
                        for move in (-1, 0, 1):
                            chance = self.active*(1+move*self.response)/2 if move else 1-self.active
                            p = weight*prob*chance*hit/2
                            if p:
                                yield (sign*premium, customer, early, sign*move), p


def funding_preset(name, *, high, early, contra=.5, move=4, active=.5, response=.25, slot=60.,
                   maker=.125, taker=.25, message=.05):
    """Fixed settlement notional. The last eligible premium is published one slot before payment."""
    law = FundingSession(slot, high, early, active, response, contra)
    base = _inventory_service_market(maker=maker, taker=taker, message=message, decision=law.at(4))
    return replace(base, name=name, customer_demand=law, size_benchmark=2., half_spread=1.,
                   size_law=((1, 1.),), informed_probability=0., news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., initial_margin=.2, maintenance_margin=.1,
                   funding_period=base.decision, funding_base=0., funding_slope=.5,
                   capital_mark=8192., funding_cap=6/8192, observation_delay=law.at(.25),
                   effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=1, max_messages=1, message_window=law.slot)


class FundingFixing(NamedTuple):
    source: float
    settlement: float
    premium_ticks: int


class FundingWindow(NamedTuple):
    report: PathObservation
    fixing: Optional[FundingFixing]
    lag: float = 0.


class FundingRound(_ScheduledRound):
    """The second customer lot may match after funding at the very same timestamp."""

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, FundingSession) or not (
                self.block_seconds == env.decision == env.funding_period == law.at(4)
                and env.snapshot_interval == env.message_window == law.slot
                and env.observation_delay == law.at(.25) and .001 <= env.effect_delay <= law.at(.5)):
            raise ValueError("use the four-slot funding clock")
        grid = env.grid
        if (env.batch_interval or env.matching != "continuous" or env.max_messages != 1
                or env.max_orders != 1 or env.depth_imbalance or env.size_at_depth != 6
                or env.size_law != ((1, 1.),) or env.size_benchmark != grid.units(2)
                or grid.minimum_size > grid.lot or grid.minimum_notional or grid.price_origin
                or env.half_spread != grid.tick or _decimal(env.capital_mark) % _decimal(grid.tick)
                or env.news_move < 0 or _decimal(env.news_move) % _decimal(grid.tick)
                or not grid.can_report_lots(2) or not grid.can_report_half_ticks(
                    abs(_decimal(env.capital_mark))+_decimal(env.news_move)+6*_decimal(grid.tick))
                or not 0 <= env.maker_fee <= env.taker_fee or env.new_cost < 0):
            raise ValueError("expected a centered two-lot contract on a six-deep FIFO book")
        if (not all(_band_input(z) and z > 0 for z in (env.funding_slope, env.funding_cap))
                or not _band_input(env.funding_base) or env.funding_base
                or any((env.sigma, env.informed_probability, env.informed_by_size, env.informed_move,
                        env.hit_intercept, env.news_rate, env.liquidation_rate, env.drift_amplitude,
                        env.reversion, env.dislocation, env.displayed_supply, env.passive_priority,
                        env.hedge_depth_recovery))):
            raise ValueError("use a symmetric capped fixing without other market processes")
        return (0,)

    def settle(self, env, mode, decision, premium, customer, early, move, *, lag=0.,
               initial_lots=0, exit_buy=True, exit_sell=True):
        law = env.customer_demand
        if not callable(decision) or not law.supports_lag(env, lag, (1, 3)):
            raise ValueError("both orders must be able to reach their first customer")
        if (not all(map(_integer, (premium, customer, move, initial_lots)))
                or abs(int(premium)) not in (5, 14) or abs(int(customer)) != 1
                or abs(int(move)) > 1 or abs(int(initial_lots)) > 2
                or any(type(flag) is not bool for flag in (early, exit_buy, exit_sell))):
            raise ValueError("invalid premium, customer, move or position")
        path = _MarketDriver(env, "perpetual", 0, False, 128, 32, False)
        if initial_lots:
            path.confirmed_q = path.account.quantity = env.grid.shares(int(initial_lots))
            path.account.add_cash(-path.account.quantity*path.initial_mark)
        fixing = FundingFixing(law.at(1), law.at(2), int(premium))
        for slot in (1, 3):
            path.advance_price(law.at(slot))
            if slot == 3:
                path.sweep_mark_move(path.account.quantity, int(move)*env.news_move)
            center = env.grid.price_index(path.mark(), "nearest")
            view = self.deliver(path, slot, center-1, center+1, lag)
            orders = decision(FundingWindow(view, fixing if slot == 1 else None, lag), env, mode)
            if any(order.reduce_only != (slot == 3) for order in orders):
                raise ValueError("only the final appointment permits reductions")
            self.submit(path, mode, slot, orders)
            if slot == 1:
                path.external_sweep(int(customer), 1, False)
                if early:
                    path.external_sweep(int(customer), 1, False)
                path.expire_to(path.now, True)
                path.advance_price(fixing.settlement)
                path.funding_boundary(fixing.premium_ticks*_band_number(env.grid.tick), True)
                path.expire_to(path.now, False)
                if not early:
                    path.external_sweep(int(customer), 1, False)
            else:
                if exit_buy:
                    path.external_sweep(1, 2, False)
                if exit_sell:
                    path.external_sweep(-1, 2, False)
            path.expire_to(path.now, True)
            if path.resting or path.messages or path.account.holds:
                raise ValueError("order survived its funded window")
        return self.close(path)


class _ThreeWindowRound(_ScheduledRound):
    def states(self, env):
        law = env.customer_demand
        if not isinstance(law, self.session) or not (
                _band_number(self.block_seconds) == _band_number(env.decision) == _band_number(law.at(6))
                and env.snapshot_interval == env.message_window == law.slot
                and env.observation_delay == law.at(.25)
                and _reported_number(env.effect_delay) and .001 <= env.effect_delay <= law.at(.75)):
            raise ValueError("use the six-slot block service clock")
        if (env.batch_interval or env.matching != "continuous" or env.max_messages != 1
                or env.max_orders != 1 or env.depth_imbalance or env.size_at_depth != self.capacity
                or env.size_benchmark != env.grid.units(self.capacity) or env.grid.minimum_size > env.grid.lot
                or env.grid.minimum_notional or env.grid.price_origin or 2*env.half_spread != env.grid.tick
                or _decimal(env.capital_mark) % _decimal(env.grid.tick)
                or env.news_move < 0 or _decimal(env.news_move) % _decimal(env.grid.tick)):
            raise ValueError("inconsistent funded lots, tick spread or mark grid")
        if any((env.sigma, env.informed_move, env.hit_intercept, env.news_rate, env.liquidation_rate,
                env.funding_cap, env.drift_amplitude, env.reversion, env.dislocation, env.displayed_supply,
                env.passive_priority, env.hedge_depth_recovery)):
            raise ValueError("unmodelled process on the three-window calendar")
        return (0,)

    def begin(self, env, decision, lag):
        if not callable(decision) or not env.customer_demand.supports_lag(env, lag, (0, 2, 4)):
            raise ValueError("missing controller or late service callback")
        return _MarketDriver(env, "perpetual", 0, False, 128, 32, False)

    def finish_window(self, path):
        path.expire_to(path.now, True)
        if path.resting or path.messages or path.account.holds:
            raise ValueError("a ticket survived its service window")
        path.normalize_book()
        path.publish_image()


class TurnoverRound(_ThreeWindowRound):
    """Emit matched slices, then receive a policy balance and up to one order per window."""
    session = TurnoverSession
    capacity = 2

    def states(self, env):
        states = super().states(env)
        if (not env.grid.can_report_lots(self.capacity)
                or not self.reportable(env, env.capital_mark)):
            raise ValueError("unsupported precision for a block or a possible closing price")
        if (env.size_law != ((2, .25), (4, .5), (8, .25))
                or not _band_input(env.informed_probability)
                or env.informed_by_size != ((4, (1+_band_number(env.informed_probability))/2), (8, 1.))):
            raise ValueError("expected the balanced volume law")
        return states

    @staticmethod
    def reportable(env, mark):
        # Include the displaced opening touch, the index and either news direction.
        bound = abs(_decimal(mark)) + _decimal(env.news_move) + 4*_decimal(env.grid.tick)
        return env.grid.can_report_half_ticks(bound)

    def settle(self, env, mode, decision, side, distance, opening, volume, early, news, *, lag=0.):
        law = env.customer_demand
        outcome = side, distance, opening, volume, early, news
        if not all(map(_integer, outcome)):
            raise ValueError("expected integer turnover outcomes")
        side, distance, opening, volume, early, news = map(int, outcome)
        if (distance not in (2, 3) or opening not in (1, 4) or volume not in (2, 4, 8)
                or early not in (0, 3, 4) or news not in (-1, 0, 1)):
            raise ValueError("invalid turnover window or outcome")
        side = _side(side)
        path = self.begin(env, decision, lag)
        balance, previous = 0, None
        for slot, customer, lots in ((0, -side, opening), (2, side, early), (4, side, 4)):
            if slot:
                # Anonymous matched pairs strictly after the previous cutoff.
                path.advance_price(law.at(slot-.5))
                amount = volume//2 if slot == 2 else 3
                for sign in (1, -1):
                    _TimedCustomerFlow.sweep(path, sign, amount)
            path.advance_price(law.at(slot))
            if slot == 4:
                path.sweep_mark_move(path.account.quantity, side*news*env.news_move)
            shift = -side*distance*env.grid.tick if slot == 0 else 0.
            quotes = env.outside_book(path.mark(), shift, 1)
            report = self.deliver(path, slot, quotes.bid, quotes.ask, lag)
            balance, orders = decision(TurnoverView(report, balance, previous, lag), env, mode)
            self.submit(path, mode, slot, orders)
            # No newer notices have been delivered. The local pending record
            # is exactly the ticket retained at dispatch, even after a fill.
            previous = TurnoverWindow(report.image.touch, report.image.perp_mark, report.inventory,
                                      report.last_fill, next(iter(path.known.values()), None))
            if lots:
                # The signed expiry follows this customer and precedes any
                # normalization. A quote behind two whole levels cannot fill.
                mid = path.book.outside().midpoint(env.grid, exact=True)
                path.book.sweep(customer, lots, None, False, path.outer_execution(customer, mid),
                                path.reducible)
                path.publish(ScheduledSweep(path.now, customer, lots))
            self.finish_window(path)
        return self.close(path)


@dataclass(frozen=True)
class CapacitySession(_ScheduledFIFO):
    """An announced whole-order opportunity between ordinary acquisition and resale."""
    slots = 6
    slot: float
    distance: int
    regular: float
    low_probability: float
    high_probability: float

    def __post_init__(self):
        probs = self.regular, self.low_probability, self.high_probability
        if (not _reported_number(self.slot) or _band_number(self.slot) < Fraction(1, 250)
                or not _integer(self.distance) or self.distance < 1 or not all(map(_band_input, probs))):
            raise ValueError("invalid appointment, displacement or customer probability")
        object.__setattr__(self, "slot", _grid_scalar(self.slot))
        object.__setattr__(self, "distance", int(self.distance))
        r, low, high = map(_band_number, probs)
        if not 0 <= r <= 1 or not 0 <= low <= high <= 1:
            raise ValueError("invalid customer probabilities")
        object.__setattr__(self, "regular", r)
        object.__setattr__(self, "low_probability", low)
        object.__setattr__(self, "high_probability", high)
        self._check_clock()

    def outcomes(self, env):
        a = _band_number(env.informed_probability)
        for side in (-1, 1):
            for p in (self.low_probability, self.high_probability):
                for lots, w in ((1, 1-self.regular), (5, self.regular)):
                    for arrive, b in ((False, 1-p), (True, p)):
                        for news, t in ((0, Fraction(1, 2)), (-1, a/2), (1, (1-a)/2)):
                            if w*b*t:
                                yield (side, p, lots, arrive, news), w*b*t/4


def capacity_preset(name, *, distance, regular, low=1/16, high=15/16,
                    toxicity=17/32, move=5., slot=20., maker=.125, taker=.25, message=1/16):
    law = CapacitySession(slot, distance, regular, low, high)
    base = _inventory_service_market(maker=maker, taker=taker, message=message, decision=law.at(6))
    return replace(base, name=name, customer_demand=law, half_spread=.5, size_at_depth=3,
                   size_law=((1, 1-law.regular), (5, law.regular)), informed_probability=toxicity,
                   initial_margin=.2, maintenance_margin=.1, news_move=move, dislocation=0.,
                   signal_rate=0., reversion=0., observation_delay=law.at(.25),
                   effect_delay=law.at(.25), snapshot_interval=law.slot,
                   max_orders=1, max_messages=1, message_window=law.slot)


class CapacityRound(_ThreeWindowRound):
    """Retain actual early inventory when testing the later customer's full quantity."""
    session = CapacitySession
    capacity = 3

    def states(self, env):
        states = super().states(env)
        r = env.customer_demand.regular
        if not env.grid.can_report_lots(self.capacity) or not self.reportable(env, env.capital_mark):
            raise ValueError("unsupported precision for a whole order or a possible closing price")
        if (len(env.size_law) != 2 or env.informed_by_size
                or any(not _integer(n) or n != count or not _band_input(p) or _band_number(p) != mass
                       for (n, p), (count, mass) in zip(env.size_law, ((1, 1-r), (5, r))))):
            raise ValueError("inconsistent ordinary and whole-order demand")
        return states

    @staticmethod
    def reportable(env, mark):
        distance = max(4, env.customer_demand.distance+1)
        bound = abs(_decimal(mark)) + _decimal(env.news_move) + distance*_decimal(env.grid.tick)
        return env.grid.can_report_half_ticks(bound)

    def settle(self, env, mode, decision, side, probability, lots, arrive, news, *, lag=0.):
        law = env.customer_demand
        if (not all(map(_integer, (side, lots, news))) or type(arrive) is not bool
                or not _band_input(probability) or lots not in (1, 5) or news not in (-1, 0, 1)):
            raise ValueError("invalid capacity service outcome")
        side, lots, news = map(int, (side, lots, news))
        probability = _band_number(probability)
        if probability not in (law.low_probability, law.high_probability):
            raise ValueError("unknown announced class")
        path = self.begin(env, decision, lag)
        path.customer_window = CustomerWindow(0., law.at(3), probability, -_side(side))
        previous = None
        for slot in (0, 2, 4):
            path.advance_price(law.at(slot))
            if slot == 4:
                path.sweep_mark_move(path.account.quantity, side*news*env.news_move)
            shift = -side*law.distance*env.grid.tick if slot == 0 else 0.
            touch = env.outside_book(path.mark(), shift, 1)
            extra = 3 if slot == 2 else 0
            bid, ask = touch.bid-extra, touch.ask+extra
            view = self.deliver(path, slot, bid, ask, lag)
            orders = decision(view._replace(previous=previous, lag=lag), env, mode)
            self.submit(path, mode, slot, orders)
            previous = TurnoverWindow(view.image.touch, view.image.perp_mark, view.inventory,
                                      view.last_fill, next(iter(path.known.values()), None),
                                      view.image.customer_window)
            if slot == 2:
                path.customer_window = None
                if arrive:
                    offset = _decimal(env.grid.tick)*_decimal(3.5)
                    path.execute_whole_order(-side, 5, offset, normalize=False)
            else:
                sign = -side if slot == 0 else side
                size = lots if slot == 0 else 6
                # The protected ordinary order may leave an unfilled remainder.
                limit = ask if sign > 0 else bid
                mid = path.book.outside().midpoint(env.grid, exact=True)
                path.book.sweep(sign, size, limit, False, path.outer_execution(sign, mid), path.reducible)
            self.finish_window(path)
        return self.close(path)


@dataclass(frozen=True)
class RecoverySession(SweepRecoveryCustomer, _ServiceClock):
    """Three marked sweep sizes at one displaced price, then a short or long follow-up."""
    long_probability: float = 1.

    def __post_init__(self):
        for name in ("slot", "long_probability", "recovery_probability", "continuation_move",
                     "early_probability", "retention"):
            value = getattr(self, name)
            if not _reported_number(value):
                raise ValueError("expected finite recovery terms")
            object.__setattr__(self, name, _grid_scalar(value))
        super().__post_init__()
        if (self.slot < .004 or not 0 <= self.long_probability <= 1
                or self.early_probability or self.retention != 1):
            raise ValueError("use a surviving pulse and a valid follow-up probability")
        self._check_clock()

    def outcomes(self, env):
        r = _band_number(self.long_probability)
        for lots,mass in env.size_law:
            bad = _band_number(env.informed_chance(lots))
            for side in (-1,1):
                for follow,p in ((1,1-r),(self.follow_lots,r)):
                    for news,b in ((True,bad),(False,1-bad)):
                        weight = _band_number(mass)*p*b/2
                        if weight:
                            yield (side,lots,follow,news),weight


def recovery_preset(name, *, long_probability, incidence=7/64, move=6., slot=24.,
                    maker=.125, taker=.25, message=1/16):
    """At one tick of spread a four-level sweep can leave several different news risks."""
    a = _band_number(incidence)
    law = RecoverySession(slot,16,5,5,1-incidence,move,long_probability=long_probability)
    base = _inventory_service_market(maker=maker,taker=taker,message=message,decision=law.at(law.slots))
    return replace(base,name=name,customer_demand=law,half_spread=.5,size_benchmark=1.,
                   size_at_depth=4,size_law=((16,.25),(17,.25),(18,.5)),
                   informed_probability=incidence,informed_by_size=((17,3*a),(18,7*a)),
                   initial_margin=.2,maintenance_margin=.1,news_move=0.,dislocation=0.,
                   signal_rate=0.,reversion=0.,observation_delay=law.at(.25),effect_delay=law.at(.25),
                   snapshot_interval=slot,max_orders=1,max_messages=1,message_window=slot)


@dataclass(frozen=True)
class RecoveryRound:
    """Independent visits, each starting before the sweep with no open exposure."""
    block_seconds: float
    channels = InactivePerpetualAccount.channels

    def states(self, env):
        law = env.customer_demand
        if not isinstance(law,RecoverySession) or not (
                self.block_seconds == env.decision == law.at(law.slots) and
                env.snapshot_interval == env.message_window == law.slot and
                env.observation_delay == law.at(.25) and 0 < env.effect_delay <= law.at(.75)):
            raise ValueError("use the five-slot recovery clock")
        if (env.batch_interval or env.matching!="continuous" or env.max_orders!=1 or env.max_messages!=1
                or env.depth_imbalance or env.size_at_depth<3 or env.size_benchmark!=env.grid.lot
                or env.grid.minimum_size>env.grid.lot or env.grid.minimum_notional or env.grid.price_origin
                or 2*env.half_spread!=env.grid.tick or _decimal(env.capital_mark)%_decimal(env.grid.tick)
                or _decimal(law.continuation_move)%_decimal(env.grid.tick)):
            raise ValueError("use a funded one-lot, one-tick FIFO book with whole-tick news")
        if (law.pulse_lots!=4*env.size_at_depth or law.follow_lots!=env.size_at_depth+1
                or law.exit_lots!=law.follow_lots
                or tuple(n for n,_ in env.size_law)!=tuple(range(law.pulse_lots,law.pulse_lots+3))
                or law.recovery_probability!=1-env.informed_chance(law.pulse_lots)):
            raise ValueError("inconsistent pulse sizes, conditional news or customer reach")
        if any((env.sigma,env.informed_move,env.hit_intercept,env.news_rate,env.liquidation_rate,
                env.funding_cap,env.drift_amplitude,env.reversion,env.dislocation,env.displayed_supply,
                env.passive_priority,env.hedge_depth_recovery)):
            raise ValueError("unmodelled extra dynamics for recovery")
        return (0,)

    def observe(self, state, env):
        # Register a live callback before learning the first trade's sign or size.
        if state != 0:
            raise ValueError("a recovery visit starts flat")
        return env.customer_demand

    def holding(self, state, env, decision):
        return (0.,)*len(self.channels),0.,np.zeros((2,2)),0.

    def settle(self, env, mode, decision, side, lots, follow, news, *, lag=0.):
        law = env.customer_demand
        if not all(_integer(v) for v in (side, lots, follow)):
            raise ValueError("a sweep requires integer side and lot counts")
        side,lots,follow = int(side),int(lots),int(follow)
        if (not callable(decision) or not law.supports_lag(env, lag, (1, 3))
                or lots not in dict(env.size_law) or follow not in (1,law.follow_lots)
                or type(news) is not bool):
            raise ValueError("invalid recovery callback, timing or outcome")
        # A revision can consume every intervening price and leave a real
        # hole at each. Allow both sides of the shift plus the local sweeps.
        jump = int(_band_number(law.continuation_move)/_band_number(env.grid.tick)) if news else 0
        path = _MarketDriver(env,"perpetual",0,False,256,64+2*jump,False)
        flow = path.timed_flow
        flow.side = _side(side)
        path.publish_image()
        path.advance_price(env.observation_delay)
        path.observation()
        path.advance_price(law.slot)
        flow.local_shift = flow.sweep(path,side,lots)
        flow.unresolved = True
        # Replenish at the displaced prices. Only the dated tape distinguishes sizes.
        target = path.project()
        path.book.renew_rival_quotes(target.bid,target.ask,None,path.reducible)
        for slot in (1,3):
            path.publish_image()
            path.advance_price(_add_units(law.at(slot+.25),lag))
            orders = decision(path.observation(),env,mode)
            if len(orders)>1 or any(o.reduce_only != (slot==3) for o in orders):
                raise ValueError("one opening ticket, then at most one reduction")
            path.dispatch(orders,mode)
            path.advance_price(env.effect_at(path.now))
            path.expire_to(path.now,False)
            path.execute_due()
            path.advance_price(law.at(slot+1))
            path.expire_to(path.now,False)
            flow.sweep(path,side if slot==1 else -side,follow if slot==1 else law.exit_lots)
            path.expire_to(path.now,True)
            if path.messages or path.resting or path.account.holds:
                raise ValueError("a recovery ticket survived its window")
            if slot==1:
                path.publish_image()
                path.advance_price(law.at(3))
                flow.resolve(path,good=not news)
        path.advance_price(self.block_seconds)
        path.observation()
        if path.account.quantity or path.confirmed_q or path.known:
            raise ValueError("unsettled recovery needs an inventory-carrying model")
        cash = path.paid_channels(self.channels)
        if not math.isclose(path.account.equity(path.mark())-path.initial_nav,math.fsum(cash),
                            rel_tol=1.e-11,abs_tol=1.e-11):
            raise ArithmeticError("recovery wealth does not reconcile")
        return cash,path.mark()-path.initial_mark,path.inventory_seconds

    def branches(self, state, env, mode, decision):
        for outcome,p in env.customer_demand.outcomes(env):
            cash,move,_ = self.settle(env,mode,decision,*outcome)
            yield MarketBranch(0,p,cash,move)


def _inventory_service_path(env, mode, policy, visits, terminal_mark, *, credit=False,
                            initial_lots=0, zero_basis=False, second_lots=None,
                            opening_sweep=None, customer_move=0., vacated_side=0, withdrawal_lots=0,
                            public_direction=None, mark_excursion=None):
    """Replay one sequence of (mark, touch, incoming side, incoming lots, limit tick).

    A tuple of customer signs submits successive sweeps at the same time, each
    for the specified lots against the actual remaining book.
    Start with 500 tick-lots of marked equity. Each session disseminates its book at the start,
    decides and admits on quarter ticks of its clock, matches its price-bounded
    outside customer at 9/16, and purges all residual orders at 11/16. Carried
    inventory and cash persist across every session. Report physical receipts.
    """
    if (env.batch_interval or env.effect_delay!=env.decision/4
            or env.observation_delay!=env.decision/4):
        raise ValueError('cohort experiment requires continuous FIFO with quarter-session delays')
    path=_MarketDriver(env,'perpetual',41,not credit,2048,128,True)
    if public_direction is not None:
        path.direction = _side(public_direction)
    if zero_basis:
        path.law = dict(path.law, basis_amplitude=0.)
    path.spot=env.capital_mark-path.basis()
    if not isinstance(initial_lots,int) or abs(initial_lots)>env.grid.lot_count(env.size_benchmark):
        raise ValueError("initial lots must fit the funded service position limit")
    path.account.quantity=initial_lots*env.grid.lot
    path.confirmed_q=path.account.quantity
    capital=500*env.grid.lot*env.grid.tick
    path.account.add_cash(capital-path.account.equity(path.mark()))
    path.initial_nav=capital
    offset = 0.
    if mark_excursion is not None:
        if (not isfinite(mark_excursion) or opening_sweep or vacated_side or second_lots
                or env.snapshot_interval != env.decision/8):
            raise ValueError("the mark excursion requires two pre-decision publications")
        offset = 2*env.snapshot_interval
    if opening_sweep is not None:
        # A pre-session order consumes the outside queue before replenishment.
        # Its actual executions and completion reach the trader on the usual tape.
        sign, recent = opening_sweep
        offset = env.decision/4
        path.now = offset/2 if recent else 0.
        path.book = _PathQueueBook(env.outside_book(path.mark(), 0., 1), env.size_at_depth, 128)
        path.external_sweep(_side(sign), env.size_at_depth, False)
    snapshots=[]
    for k,(mark,touch,sign,lots,limit) in enumerate(visits):
        start=offset+k*env.decision
        if mark_excursion is not None:
            # Publish a return to the same mark before each decision. A
            # carried position earns every intervening change of the mark.
            for j,level in ((2,mark),(1,mark+mark_excursion)):
                path.now=start-j*env.snapshot_interval
                path.sweep_mark_move(path.account.quantity,level-path.mark())
                path.publish_image()
        path.now=start
        path.sweep_mark_move(path.account.quantity,mark-path.mark())
        if path.resting or path.account.holds or path.messages:
            raise ValueError('previous cohort has outstanding commitments')
        path.book=_PathQueueBook(touch,env.size_at_depth,128)
        if second_lots is not None:
            if not _count(second_lots):
                raise ValueError("the second occupied level needs positive size")
            for side, tick in ((1, touch.bid-1), (-1, touch.ask+1)):
                path.book.store(side, tick, [(0, second_lots)])
        removal = None
        if vacated_side:
            # The last inside lot has just been cancelled. Also leave a
            # one-tick gap behind each surviving outside best.
            e = _side(vacated_side)
            for side, tick in ((1, touch.bid-1), (-1, touch.ask+1)):
                path.book.cancel_outside(side, tick, env.size_at_depth, path.rank_rng)
            inside = touch.bid+1 if e == 1 else touch.ask-1
            path.book.anchors[e] = inside
            path.book.store(e, inside, [(0, 1)])
            removal = _remove_inside(path,e,"cancel")
        path.publish_image(removal)
        path.now=start+env.observation_delay
        view=path.observation()
        if view is None or view.inventory!=path.account.quantity or view.orders:
            raise ArithmeticError('incomplete preceding delivery')
        orders=tuple(policy(view,env,mode) or ())
        path.dispatch(orders,mode)
        path.now=env.effect_at(path.now)
        path.process([],mode,None,start+env.decision)
        if lots:
            path.now=start+9*env.decision/16
            path.expire_to(path.now, False)
            old_position=path.account.quantity
            for side in sign if isinstance(sign, tuple) else (sign,):
                outside_mid=path.book.outside().midpoint(env.grid)
                path.book.sweep(side,lots,limit,False,path.outer_execution(side,outside_mid),path.reducible)
            if withdrawal_lots:
                old = touch.bid if sign == -1 else touch.ask
                path.book.cancel_outside(-sign, old, _count(withdrawal_lots), path.rank_rng)
            if customer_move:
                path.sweep_mark_move(old_position, customer_move)
            path.expire_to(path.now, True)
        snapshots.append((mark,view.inventory,len(orders),path.account.quantity))
        path.now=start+11*env.decision/16
        path.expire_to(path.now, True)
        for identifier in tuple(path.resting):
            path.end_order(identifier,'expired')
        path.settle_liquidation()
    # A leading quarter with a sweep or mark history lies inside the visit.
    # With the offset the purge is still strictly before the visit boundary.
    path.now=len(visits)*env.decision
    path.sweep_mark_move(path.account.quantity,terminal_mark-path.mark())
    gain=path.account.equity(path.mark())-capital
    if not math.isclose(gain,math.fsum(path.flows.values()),rel_tol=1e-11,abs_tol=1e-10):
        raise ArithmeticError('cohort paid channels do not reconcile')
    return dict(gain=gain,capital=capital,position=path.account.quantity,snapshots=snapshots,
                channels=dict(path.flows),fills=tuple(x for x in path.trace if x[1] in ('taker_fill','maker_fill')))


def variance_window_law(env, budget):
    """Probabilities of zero, one and two allowed lots at a scheduled P1 observation.

    The isolated continuous presets have independent squared mark increments.
    Condition on jump counts and basis changes before integrating the Gaussian
    pair. See metrics.md, “Which lot sizes can the mark history admit?”.
    """
    isolated_spot_moments(env)  # Require the same symmetric opportunity law.
    h, w = env.snapshot_interval, env.half_spread
    sd = env.sigma*sqrt(h)
    if not (_band_input(budget) and sd > 0 and 0 < budget*w <= 15*sd):
        raise ValueError("outside the two-increment quadrature range")

    def signed_counts(mean):
        # A total of n jumps has a binomial allocation to the two signs.
        if not 0 <= mean <= 1:
            raise ValueError("too many expected jumps in one publication")
        mass = {}
        p = exp(-mean)
        for n in range(21):
            for j in range(n+1):
                k = 2*j-n
                mass[k] = mass.get(k, 0.) + p*comb(n, j)/2**n
            p *= mean/(n+1)
        return mass

    incidence = math.fsum(p*env.informed_chance(k) for k,p in env.size_law)
    hits = signed_counts(2*h*env.hit_intercept*exp(env.kappa*w)*incidence)
    news = signed_counts(h*env.news_rate)
    law = env.reference_laws()
    flip = -.5*expm1(-2*law["basis_flip"]*h)
    # Either direction of a basis flip gives the same squared-move law.
    shifts = {}
    for i, p in hits.items():
        for j, q in news.items():
            for delta, r in ((0., 1-flip), (2*law["basis_amplitude"], flip)):
                x = abs(i*env.informed_move + j*env.news_move + delta)/sd
                shifts[x] = shifts.get(x, 0.) + p*q*r
    x, mass = np.array([(x, p) for x,p in shifts.items() if p > 1.e-23]).T
    weights = np.outer(mass, mass)
    shift = .5*np.add.outer(x*x, x*x)
    keep = (weights >= 1.e-23) & (shift > 0)
    a, prob = shift[keep], weights[keep]
    log_x = np.log(a)
    log_p = np.log(prob)-a
    # The Poisson mixture through n=500 suffices inside both disks.
    # Outside the larger disk, retain the upper tail of the mixing count.
    cutoff = 500
    large = a >= cutoff
    inside = np.zeros_like(a)
    mix = np.empty(cutoff+1)
    for n in range(cutoff+1):
        row = np.exp(log_p+n*log_x-math.lgamma(n+1))
        mix[n] = row.sum()
        inside[large] += row[large]
    mix[0] += weights[shift == 0].sum()
    # For a >= 500 subtraction is safe. Otherwise accumulate the tail
    # directly from the first omitted probability with decreasing ratios.
    tail = math.fsum(prob[large]-inside[large])
    term = np.exp(log_p[~large]+(cutoff+1)*log_x[~large]-math.lgamma(cutoff+2))
    rest = term.copy()
    small = a[~large]
    for n in range(cutoff+2, 2*cutoff+1):
        term *= small/n
        rest += term
    tail += math.fsum(rest)

    def tails(lots):
        z = (float(budget)*w/(lots*sd))**2
        pmf = [exp(-z)]
        for n in range(1, len(mix)):
            pmf.append(pmf[-1]*z/n)
        return np.cumsum(pmf), np.r_[np.cumsum(pmf[:0:-1])[::-1], 0.]

    lower, above = tails(2)
    upper, beyond = tails(1)
    # Accumulate the annulus directly. Subtracting two disk probabilities
    # would lose relative accuracy on the rare one-lot Calm observation.
    one = math.fsum(mix*np.where(upper < .5, lower-upper, beyond-above))
    two = math.fsum(mix*above)
    zero = math.fsum(mix*upper) + tail
    total = math.fsum((zero, one, two))
    if min(zero, one, two) < 0 or not math.isclose(total, 1., rel_tol=1e-12):
        raise ArithmeticError("invalid two-increment probability mass")
    return zero/total, one/total, two/total


def _service_payments(out, cost):
    """Reconcile the matcher debit and retain the exact ticket tariff under operating credit."""
    count = sum(snapshot[2] for snapshot in out["snapshots"])
    paid = out["channels"].copy()
    if float(-Fraction(float(cost))*count) != paid["messages"]:
        raise ArithmeticError("ticket count and paid messages disagree")
    paid["messages"] = -cost*count
    return paid


def factor_client_gain(policy, loading_ticks, customer_b, customer_a, x, z, *, mode="taker"):
    """One client service with both wallets checked and no inventory reset or cash replenishment."""
    if (not _band_input(loading_ticks) or not 4.25 <= loading_ticks <= 4.75
            or mode not in MODE_NAMES or x not in (-1, 1) or z not in (-1, 1)
            or customer_a not in (False, True) or customer_b not in (False, True)):
        raise ValueError("invalid factor client branch")
    env = replace(_inventory_service_market(maker=.125, taker=.25, message=.125),
                  name="One factor service", size_benchmark=1., half_spread=8., sigma=8.,
                  decision=.25, snapshot_interval=1/64, effect_delay=.25, observation_delay=.25,
                  initial_margin=.2, maintenance_margin=.1, max_messages=16, max_orders=2,
                  size_at_depth=4, correlation=loading_ticks/sqrt(loading_ticks**2+1))
    names = ("B1", "P1")
    d = _PortfolioDriver(env, names, 12, True, 2048, 128, False, 2, False, names, names, "fifo")
    b, a = (d.books[k] for k in names)
    b.account = MarketAccount("B", "spot", env.grid, 0, 2, 1, 150, max_orders=2)
    a.account = MarketAccount("A", "perpetual", env.grid, -1, 1, 0, 250, max_orders=2)
    for key, book in d.books.items():
        book.law["basis_amplitude"] = 0.
        d.start_marks[key] = book.initial_mark = book.mark()
        d.capital_by_book[key] = book.initial_nav = book.account.equity(book.mark())
    d.initial = sum(d.capital_by_book.values())
    if d.initial != 500.:
        raise ArithmeticError("client experiment lost capital parity")

    def at(t):
        d.now = b.now = a.now = t

    at(0.)
    b.book.renew_rival_quotes(98, 100, None, b.reducible)
    b.book.sweep(1, 1, 100, False, b.outer_execution(1, 99.), b.reducible)
    for j in range(128):
        at(j/64)
        if j % 64 == 0:
            b.book.renew_rival_quotes(89, 91, None, b.reducible)
            a.book.renew_rival_quotes(99, 102, None, a.reducible)
        if j % 64 == 32:
            for book in (b, a):
                book.execute_due()
        if j == 40 and customer_b:
            b.book.sweep(-1, 1, 90, False, b.outer_execution(-1, 90.), b.reducible)
        if j == 104 and customer_a:
            a.book.sweep(1, 1, 101, False, a.outer_execution(1, 100.5), a.reducible)
        if j % 64 == 48:
            for book in (b, a):
                book.expire_to(book.now, True)
        for book in (b, a):
            book.publish_image()
        if j % 64 == 16:
            def appointment(state, market, role):
                orders = policy(state, market, role)
                if len(orders) > 1 or any(t.book != names[j//64] or t.intent.size != 1. for t in orders):
                    raise ValueError("only a single lot in the open book is admissible")
                return orders
            d.decide(mode, appointment, dict.fromkeys(names, False))
    at(2.)
    d.move("A", 8*x)
    d.move("B", loading_ticks*x+z)
    if any(c.account.holds or c.resting or c.account.breached(c.mark()) for c in (b, a)):
        raise ArithmeticError("client service left outstanding risk or breached margin")
    gain = sum(c.account.equity(c.mark()) for c in (b, a))-d.initial
    if gain != sum(d.channels().values()):
        raise ArithmeticError("unreconciled factor client account")
    return gain


def _factor_service_path(env, policy, mode, cycles):
    """Play consecutive four-appointment cycles without resetting cash, B or the tape."""
    names = ("B1", "P1")
    d = _PortfolioDriver(env, names, 12, False, 2048, 128, False, 2, False, names, names, "fifo")
    b, a = (d.books[key] for key in names)
    a.law["basis_amplitude"] = 0.
    d.start_marks["P1"] = a.initial_mark = a.mark()

    def at(t):
        d.now = b.now = a.now = t

    def incoming(book, side, limit):
        mid = book.book.outside().midpoint(env.grid)
        book.sweep_volume(side, 1, limit, False, book.outer_execution(side, mid))

    for j, (active, cheap, taken, x, z) in enumerate(cycles):
        for i in range(4):
            now = 4*j+i
            at(now)
            if i == 2:
                d.move("A", 8*x)
                d.move("B", 3*x+z)
            u, v = int(b.mark()), int(a.mark())
            # The customer print precedes replacement of the two outside ladders.
            if i in (0, 2):
                b.book.renew_rival_quotes(u-2, u, None, b.reducible)
                incoming(b, 1, u)
            bid, ask = ((-11, -9), (-20, 20), (10, 12), (-20, 20))[i]
            b.book.renew_rival_quotes(u+bid, u+ask, None, b.reducible)
            a.book.renew_rival_quotes(v-(1 if cheap or i >= 2 else 4), v+1, None, a.reducible)
            for book in (b, a):
                book.publish_image()
            at(now+.25)
            d.decide(mode, policy, dict.fromkeys(names, False))
            at(now+.5)
            for book in (b, a):
                book.execute_due()
            at(now+.625)
            book, side, limit, present = ((b, -1, u-10, active), (a, 1, v, taken),
                                          (b, 1, u+11, active), (a, -1, v, True))[i]
            if present:
                incoming(book, side, limit)
            at(now+.75)
            for book in (b, a):
                book.expire_to(book.now, True)
                if book.account.holds or book.resting or book.messages:
                    raise ValueError("an appointment left unresolved orders")
        if (b.account.quantity, a.account.quantity) != (1., 0.):
            raise ValueError("the cycle must restore both holdings by actual trades")
        at(now+1.)
        d.move("A", -8*x)
    paid = d.channels()
    if sum(paid.values()) != sum(book.account.equity(book.mark()) for book in (b, a))-d.initial:
        raise ArithmeticError("cycle ledger does not match terminal wealth")
    return paid


def factor_service(policy, mode, active, cheap, taken):
    """Four seconds of B client and A perpetual hedge appointments, under operating credit."""
    from itertools import product
    chances = active, cheap, taken
    if mode not in MODE_NAMES or not all(_band_input(p) and 0 <= p <= 1 for p in chances):
        raise ValueError("invalid factor service mode or probabilities")
    base = _inventory_service_market(maker=.125, taker=.25, message=.125)
    env = replace(base, name="Factor service", size_benchmark=1., half_spread=8.,
                  initial_margin=.2, decision=.25, snapshot_interval=1., size_at_depth=4,
                  dislocation=0., informed_probability=0., correlation=3/sqrt(10))
    rows = []
    laws = [((False, 1-p), (True, p)) for p in map(_band_number, chances)]
    for (r, pr), (c, pc), (h, ph) in product(*laws):
        mass = pr*pc*ph/4
        if mass:
            for x, z in product((-1, 1), repeat=2):
                paid = _factor_service_path(env, policy, mode, [(r, c, h, x, z)])
                rows.append((mass, tuple(paid.values()), 3*x+z))
    weights, payments, moves = zip(*rows)
    return AdditiveKernel(1, [0]*len(rows), [0]*len(rows), weights, payments, moves,
                          labels=tuple(paid), block_seconds=4., inventory=((1., 0.),),
                          endpoint_only=True)


def variance_terms(mode, displaced, followup, cost):
    """Validate the probability of a displaced pair, customer attendance and ticket cost."""
    if (mode not in MODE_NAMES or not all(map(_band_input, (displaced, followup, cost)))
            or not 0 <= displaced <= 1 or not 0 <= followup <= 1 or cost < 0):
        raise ValueError("invalid variance service")
    return tuple(v if isinstance(v, Fraction) else Fraction(float(v))
                 for v in (displaced, followup, cost))


def variance_service(policy, mode, displaced, followup, *, cost=.125):
    """Two FIFO visits, each preceded by two delivered same-contract mark changes."""
    from itertools import product
    displaced, followup, cost = variance_terms(mode, displaced, followup, cost)
    env = replace(_inventory_service_market(maker=.125, taker=.375, message=float(cost)),
                  half_spread=4., size_benchmark=2., snapshot_interval=.125)
    branches = ((False, True, 1-displaced), (True, True, displaced*followup),
                (True, False, displaced*(1-followup)))
    rows = []
    for moved, active, mass in branches:
        if not mass:
            continue
        for a, lots in ((1, 2), (3, 1)):
            for first, sign in product((-1, 1), repeat=2):
                visits = []
                for j, side in enumerate((first, -first)):
                    mark = 100 - 2*first*j if moved else 100
                    if moved:
                        tick = mark - 2*side
                        depth = lots if j else 6
                        book = Touch(tick-5, tick, 6, depth) if side == 1 else Touch(tick, tick+5, depth, 6)
                    else:
                        book = Touch(mark-10, mark+10, 6, 6)
                    visits.append((mark, book, -side, lots if active else 0, None))
                out = _inventory_service_path(env, mode, policy, visits, 100., credit=True,
                                              zero_basis=True, mark_excursion=sign*a)
                if out["position"]:
                    raise ValueError("two visits must close through actual fills")
                paid = _service_payments(out, cost)
                rows.append((mass/8, tuple(paid.values())))
    weights, paid = zip(*rows)
    return AdditiveKernel(1, [0]*len(rows), [0]*len(rows), weights, paid,
                          labels=tuple(out["channels"]), block_seconds=2., inventory=(0.,),
                          endpoint_only=True)


def variance_customer(policy, mode, excursion, customer, shock, *, cost=1/64, maker=.125):
    """One two-lot customer followed by a signed mark change, with no forced disposal."""
    if (mode not in MODE_NAMES or not _integer(customer)
            or not all(map(_band_input, (excursion, shock, maker, cost))) or cost < 0):
        raise ValueError("invalid customer terms")
    env = replace(_inventory_service_market(maker=maker, taker=.375, message=cost),
                  half_spread=4., size_benchmark=2., snapshot_interval=.125)
    side = int(_side(customer))
    visit = (100., Touch(90, 110, 6, 6), side, 2, 100+2*side)
    return _inventory_service_path(env, mode, policy, (visit,), 100.+shock, zero_basis=True,
                                   mark_excursion=excursion)


def concession_terms(mode, deep, at_mark, followup, jump, cost):
    """Validate one visit and obtain exact gap and conditional probabilities."""
    if (mode not in MODE_NAMES or type(jump) is not int or jump < 0
            or not all(map(_band_input, (deep, at_mark, followup, cost))) or cost < 0):
        raise ValueError("invalid local concession market")
    deep, at_mark, followup = map(_band_number, (deep, at_mark, followup))
    middle = 1-deep-at_mark
    if not (0 < deep < 1 and at_mark >= 0 and middle >= 0 and 0 < followup <= 1):
        raise ValueError("invalid local concession probabilities")
    charge = cost if isinstance(cost, Fraction) else Fraction(float(cost))
    return ((4, deep), (1, middle), (0, at_mark)), followup, charge


def concession_service(policy, mode, deep, at_mark, followup, *, jump=3, cost=.125):
    """One signed FIFO displacement, then a fair mark shock on the remaining position."""
    gaps, followup, cost = concession_terms(mode, deep, at_mark, followup, jump, cost)
    env = replace(_inventory_service_market(maker=.125, taker=.375, message=float(cost)),
                  name="Local concession", size_benchmark=1., max_orders=1, max_messages=1)
    rows = []
    for gap, weight in gaps:
        for side in (-1, 1):
            touch = Touch(96-gap, 100-gap, 6, 6) if side == 1 else Touch(100+gap, 104+gap, 6, 6)
            for customer, chance in ((-side, followup), (side, 1-followup)):
                mass = weight*chance/4
                if not mass:
                    continue
                visit = (100., touch, customer, 1, None)
                for i in (-1, 0, 1):
                    out = _inventory_service_path(env, mode, policy, (visit,), 100.,
                                                  credit=True, initial_lots=i, zero_basis=True)
                    q = out["position"]
                    channels = _service_payments(out, cost)
                    for move in (-jump, jump):
                        paid = channels.copy()
                        paid["inventory_mark"] += q*move
                        rows.append((i+1, int(q)+1, mass,
                                     tuple(paid.values()), move, tuple(paid)))
    src, dst, mass, channels, moves, names = zip(*rows)
    return AdditiveKernel(3, src, dst, mass, channels, moves, labels=names[0],
                          block_seconds=env.decision, endpoint_only=True, inventory=(-1., 0., 1.))


def displaced_pair(policy, mode, side, displacement, reversal):
    """Two FIFO windows with the same displaced reference or a reversal before offset."""
    e = _side(side)
    if (type(displacement) is not int or not 3 <= displacement <= 8
            or type(reversal) is not bool):
        raise ValueError("unsupported two-window displacement")
    env = replace(_inventory_service_market(maker=.125, taker=.25, message=.125, decision=16.),
                  name="Two displaced books", half_spread=1., initial_margin=.2, size_benchmark=1.,
                  snapshot_interval=16., max_orders=2, max_messages=2)
    shift = e*displacement
    mid = 100 if reversal else 100+2*shift
    final = 100-shift if reversal else 100+shift
    visits = ((100+shift, Touch(99, 101, 6, 6), (1, -1), 1, None),
              (final, Touch(mid-1, mid+1, 6, 6), (1, -1), 1, None))
    return _inventory_service_path(env, mode, policy, visits, final, zero_basis=True)


def directional_service(policy, mode, near, followup, *, forecast=4.65, jump=5, cost=.01, rate=.003):
    """Four-second FIFO visits with a fresh sign and a delayed binary price change.

    Draw U uniformly over the last two seconds. The mark moves by jump
    times Y(U) times an independent sign of mean 2*drift/jump. Integrate
    both unobserved signs analytically after matching the customer.
    """
    if (mode not in MODE_NAMES or not 0 <= near <= 1 or not 0 <= followup <= 1
            or type(jump) is not int or jump < 1 or not 0 <= cost < math.inf
            or not 0 < rate < math.inf or not 0 < forecast <= jump):
        raise ValueError("invalid directional service")
    multiplier = exp(-4*rate)*expected_signal_move(1, 1., rate, 2.)
    if multiplier*jump < 2*forecast:
        raise ValueError("the conditional signed mark exceeds its support")
    drift = forecast/multiplier
    env = replace(_inventory_service_market(maker=.125, taker=.25, message=cost, decision=4.),
                  name="Directional service", kappa=1., signal_rate=rate, drift_amplitude=drift,
                  size_benchmark=1., max_orders=2, max_messages=2, size_law=((1, 1.),))
    positions = (-1, 0, 1)
    rows = []
    for width, pw in ((1, near), (4, 1-near)):
        touch = Touch(100-width, 100+width, 6, 6)
        for y in (-1, 1):
            for customer, pc in ((-y, followup), (y, 1-followup)):
                if pw*pc == 0:
                    continue
                visit = (100., touch, customer, 1, None)
                for i in positions:
                    out = _inventory_service_path(env, mode, policy, (visit,), 100., credit=True,
                                                 initial_lots=i, zero_basis=True, public_direction=y)
                    q = out["position"]
                    for z in (-jump, jump):
                        move = y*z
                        cash = out["channels"].copy()
                        cash["inventory_mark"] += q*move
                        mass = pw*pc*(1+forecast/z)/4
                        rows.append((i+1, positions.index(q), mass, tuple(cash.values()), move, tuple(cash)))
    src, dst, mass, channels, moves, names = zip(*rows)
    return AdditiveKernel(3, src, dst, mass, channels, moves, labels=names[0],
                          block_seconds=env.decision, endpoint_only=True, inventory=positions)


def backstop_service(policy, mode, strong, displaced, followup, *, noise=2, cost=1/256,
                     vacancy=0.):
    """One-second FIFO service at an occupied best, with a post-trade withdrawal.

    A separate cancellation experiment replaces a fraction vacancy of visits.
    Remaining visits draw a displaced book or an ordinary book independently.
    Mark moves on the ordinary book depend on the original displayed quantity,
    including on a miss. No automatic exit or backstop payment is made.
    """
    if (mode not in MODE_NAMES or not all(0 <= p <= 1 for p in
            (strong, displaced, followup, vacancy)) or type(noise) is not int or noise < 0
            or not isfinite(cost) or cost < 0):
        raise ValueError("invalid backstop service law")
    env = replace(_inventory_service_market(maker=1/32, taker=1/16, message=cost),
                  half_spread=3., size_benchmark=1., size_law=((1, 1.),),
                  max_orders=2, max_messages=2)
    positions = (-1, 0, 1)
    rows = []

    def visit(touch, side, size, limit, move, mass, **events):
        if not mass:
            return
        session = (100., touch, -side, size, limit)
        for i in positions:
            out = _inventory_service_path(env, mode, policy, (session,), 100.+move,
                                          initial_lots=i, zero_basis=True, credit=True,
                                          customer_move=move, **events)
            q = out["position"]
            shocks = (noise, -noise) if noise else (0,)
            for jump in shocks:
                cash = out["channels"].copy()
                cash["inventory_mark"] += q*jump
                rows.append((i+1, positions.index(q), mass/len(shocks),
                             tuple(cash.values()), move+jump, tuple(cash)))

    depths = ((7, strong), (4, 1-strong))
    for e in (1, -1):
        for bid, pb in depths:
            for ask, pa in depths:
                weak = (bid if e == 1 else ask) == 4
                visit(Touch(97, 103, bid, ask), e, 1, 100-3*e, -3*e if weak else 0,
                      (1-vacancy)*(1-displaced)*pb*pa/2, withdrawal_lots=4)
        book = Touch(96, 98, 7, 7) if e == 1 else Touch(102, 104, 7, 7)
        p = (1-vacancy)*displaced/2
        visit(book, e, 1, 100-4*e, 0, p*followup)
        visit(book, e, 0, None, 0, p*(1-followup))
        visit(Touch(97, 103, 4, 4), e, 5, 100-4*e, 0, vacancy/2, vacated_side=e)
    source, target, weights, rewards, moves, names = zip(*rows)
    return AdditiveKernel(len(positions), source, target, weights, rewards, moves,
                          labels=names[0], block_seconds=env.decision,
                          endpoint_only=True, inventory=positions)


def marginal_lot_service(policy, mode, low, dislocation, followup, *, noise=2, cost=.001, forced=.1):
    """FIFO visits with two public size laws and the same first-lot markout.

    A forced customer follows a public stress sign. Ordinary customers have an
    independent sign, and their price impact applies even on a missed trade.
    """
    if (mode not in MODE_NAMES or not all(0 <= p <= 1 for p in
            (low, dislocation, followup, forced)) or type(noise) is not int or noise < 0
            or not isfinite(cost) or cost < 0):
        raise ValueError("invalid marginal lot service law")
    mild = replace(_inventory_service_market(message=cost), size_benchmark=2.,
                   size_law=((1, .75), (2, .25)), informed_move=3.,
                   informed_probability=.25, informed_by_size=())
    severe = replace(mild, informed_by_size=((1, 0.), (2, 1.)))
    states = tuple(range(-2, 3))
    rows = []

    def visit(env, touch, stress, customer, size, limit, impact, mass):
        if not mass:
            return

        def submit(view, market, role):
            public = view._replace(image=view.image._replace(stress=stress))
            return policy(public, market, role)

        session = (100., touch, customer, size, limit)
        for i in states:
            out = _inventory_service_path(env, mode, submit, (session,), 100.+impact,
                                          initial_lots=i, zero_basis=True, credit=True,
                                          customer_move=impact)
            q = out["position"]
            for move in ((noise, -noise) if noise else (0,)):
                flows = out["channels"].copy()
                flows["inventory_mark"] += q*move
                rows.append((i+2, states.index(q), mass/(2 if noise else 1),
                             tuple(flows.values()), impact+move, tuple(flows)))

    normal = Touch(96, 104, 6, 6)
    for stress in (-1, 1):
        for market, weight in ((mild, low), (severe, 1-low)):
            p = (1-dislocation)*weight/2
            visit(market, normal, stress, stress, 1, 100+2*stress, 0, p*forced)
            for sign in (-1, 1):
                for size, prob in market.size_law:
                    chance = market.informed_chance(size)
                    for move, portion in ((0, 1-chance), (3*sign, chance)):
                        visit(market, normal, stress, sign, size, 100+2*sign, move,
                              p*(1-forced)*prob*portion/2)
        for side in (-1, 1):
            for k in (1, 2):
                touch = Touch(93, 98, k, k) if side == 1 else Touch(102, 107, k, k)
                visit(mild, touch, stress, -side, k, 100-3*side, 0,
                      dislocation*followup/8)
                visit(mild, touch, stress, 0, 0, None, 0, dislocation*(1-followup)/8)
    source, target, weights, rewards, moves, names = zip(*rows)
    return AdditiveKernel(len(states), source, target, weights, rewards, moves,
                          labels=names[0], block_seconds=mild.decision,
                          endpoint_only=True, inventory=states)


def retention_service(policy, mode, turnover, sweep, displacement=0, *, cost=1/256,
                      cancel=1/256, move=1, noise=0):
    """Two one-second decisions in a renewed FIFO book, carrying signed inventory.

    Only a surviving opening outside lot can turn over. Its replacement joins
    behind any incumbent at the same tick. The displaced book has no customer.
    A protected two-lot customer moves the mark even when the dealer misses.
    """
    if (mode not in MODE_NAMES or not all(_band_input(p) and 0 <= p <= 1
            for p in (turnover, sweep, displacement)) or not all(
            _band_input(c) and c >= 0 for c in (cost, cancel))):
        raise ValueError("invalid FIFO retention law")
    move, noise = _count(move), _count(noise)
    turnover, sweep, displacement = map(Fraction, (turnover, sweep, displacement))
    env = replace(_inventory_service_market(maker=.125, taker=.25, message=float(cost)),
                  name="FIFO retention service", capital_mark=99.5, half_spread=.5,
                  size_benchmark=1., size_at_depth=1, cancel_cost=float(cancel),
                  hit_intercept=.5, stress_switch_rate=0., reversion=0.,
                  signal_rate=0., dislocation=0., informed_probability=float(sweep),
                  size_law=((1, float(1-sweep)), (2, float(sweep))),
                  informed_by_size=((1, 0.), (2, 1.)), informed_move=float(move))
    states = (-1, 0, 1)
    shocks = (noise, -noise) if noise else (0,)
    rows = []

    def visit(shift, renew_bid, renew_ask, side, lots, mass):
        if not mass:
            return
        book = Touch(99+shift, 100+shift, 1, 1)
        for i in states:
            for shock in shocks:
                path = _MarketDriver(env, "perpetual", 41, False, 2048, 128, False)
                path.law = dict(path.law, basis_amplitude=0.)
                path.book = _PathQueueBook(book, env.size_at_depth, 128)
                path.depth_debt = {}  # No automatic recentering of consumed levels.
                path.account.quantity = path.confirmed_q = i
                path.initial_nav = 500.
                path.account.cash = path.initial_nav-i*path.mark()
                for t in (0., .25, .5, .75, 1., 1.25, 1.5, 1.5625, 1.6875, 1.75, 2.):
                    path.accrue_inventory(t-path.now)
                    path.now = t
                    path.expire_to(t, False)
                    path.execute_due()
                    if t == .75:
                        for e, price, renew in ((1, book.bid, renew_bid), (-1, book.ask, renew_ask)):
                            if not renew or not path.book.external(e, price):
                                continue
                            path.book.cancel_outside(e, price, 1, path.rank_rng)
                            path.publish(PublicBookEvent(t, "cancel", e, price, 1))
                            path.book.join(e, price, 0, 1)
                            path.publish(PublicBookEvent(t, "add", e, price, 1))
                    elif t == 1.5625 and lots:
                        outside = path.book.outside()
                        old = path.account.quantity
                        limit = book.ask if side == 1 else book.bid
                        execute = path.outer_execution(side, outside.midpoint(env.grid))
                        path.sweep_volume(side, lots, limit, False, execute)
                        path.report_depletion(side, outside)
                        if lots == 2:
                            path.sweep_mark_move(old, side*move)
                    elif t == 1.6875:
                        for identifier in tuple(path.resting):
                            path.end_order(identifier, "expired")
                    elif t == 2.:
                        path.sweep_mark_move(path.account.quantity, shock)
                    path.expire_to(t, True)
                    if t < 2. and t % env.snapshot_interval == 0:
                        path.publish_image()
                    if t in (.25, 1.25):
                        path.deliver(policy, mode)
                closing = path.observation()
                q = path.account.quantity
                if (path.resting or path.messages or path.account.holds or closing.orders
                        or closing.inventory != q or q not in states):
                    raise ArithmeticError("incomplete FIFO renewal")
                cash = path.paid_channels(path.flows)
                gain = path.account.grid_equity(path.mark(), relative_to=path.initial_nav)
                if not math.isclose(gain, math.fsum(cash), rel_tol=1e-12, abs_tol=1e-12):
                    raise ArithmeticError("FIFO payments do not reconcile")
                rows.append((i+1, states.index(q), mass/len(shocks), cash,
                             path.mark()-env.capital_mark, tuple(path.flows)))

    renewals = ((False, 1-turnover), (True, turnover))
    for sign in (-1, 1):
        visit(2*sign, False, False, 0, 0, displacement/2)
        for bid, p in renewals:
            for ask, r in renewals:
                for n, s in ((1, 1-sweep), (2, sweep)):
                    visit(0, bid, ask, sign, n, (1-displacement)*p*r*s/2)
    source, target, weights, rewards, moves, names = zip(*rows)
    return AdditiveKernel(len(states), source, target, weights, rewards, moves,
                          labels=names[0], block_seconds=2., endpoint_only=True, inventory=states)


def gap_service(policy, mode, refill, sweep, displaced, *, resale=1, move=1, noise=0, cost=1/32):
    """Two FIFO appointments. The first competes for a vacant price.

    Outside replacement can precede or follow dealer admission at the same price.
    An independent second book offers a real disposal. A failed offset leaves stock.
    Signs, news and customers are drawn regardless of dealer participation.
    Return the transition law reachable from flat, in increasing inventory order.
    """
    if (mode not in MODE_NAMES or not all(_band_input(x) and 0 <= x <= 1
            for x in (refill, sweep, displaced, resale)) or not _band_input(cost) or cost < 0):
        raise ValueError("invalid gap service law")
    refill, sweep, displaced, resale = map(_band_number, (refill, sweep, displaced, resale))
    move, noise = _count(move), _count(noise)
    env = replace(_inventory_service_market(maker=.125, taker=.25, message=0.),
                  name="Gap service", new_cost=_band_number(cost), half_spread=3., size_benchmark=1., size_at_depth=1,
                  size_law=((2, 1-sweep), (3, sweep)), informed_probability=float(sweep),
                  informed_by_size=((2, 0.), (3, 1.)), informed_move=float(move),
                  dislocation=0., reversion=0., signal_rate=0., stress_switch_rate=0.)
    states = (-1, 0, 1)
    rows = []

    def customer(path, sign, lots, limit, jump):
        outside = path.book.outside()
        old = path.account.quantity
        execute = path.outer_execution(sign, outside.midpoint(env.grid))
        path.sweep_volume(sign, lots, limit, False, execute)
        path.report_depletion(sign, outside)
        path.sweep_mark_move(old, jump)

    def visit(e, shifted, early, k, shock, follow, weight):
        depth, offset = (3, 6) if shifted else (2, 3)
        price = 100-e*offset
        other = 100+e*(-2 if shifted else 3)
        book = Touch(price, other, depth, 1) if e == 1 else Touch(other, price, 1, depth)
        gap = price-e
        for i in states:
            path = _MarketDriver(env, "perpetual", 41, False, 2048, 128, False)
            path.decimal_bills = True
            path.law = dict(path.law, basis_amplitude=0.)
            path.book = _PathQueueBook(book, 1, 128)
            path.book.store(e, gap, [])
            path.depth_debt = {}  # No automatic replenishment or opposite-side shift.
            path.account.quantity = path.confirmed_q = i
            path.initial_nav = 500.
            path.account.cash = path.initial_nav-i*path.mark()
            for tick in (0, 8, 14, 16, 17, 18, 22, 24, 28, 32, 40, 48, 50, 54, 56, 64):
                t = tick/32
                path.accrue_inventory(t-path.now)
                path.now = t
                path.expire_to(t, False)
                path.execute_due()
                if tick == (14 if early else 17):
                    path.book.join(e, gap, 0, 1)
                    path.publish(PublicBookEvent(t, "add", e, gap, 1))
                elif tick == 18:
                    customer(path, -e, k, gap, -e*move if k == 3 else 0)
                elif tick in (22, 54):
                    for identifier in tuple(path.resting):
                        path.end_order(identifier, "expired")
                elif tick == 28:
                    path.sweep_mark_move(path.account.quantity, shock)
                elif tick == 32:
                    if path.resting or path.messages or path.account.holds:
                        raise ArithmeticError("cannot renew across outstanding commitments")
                    mid = int(path.mark())+2*e
                    path.book = _PathQueueBook(Touch(mid-1, mid+1, 1, 1), 1, 128)
                    path.depth_debt = {}
                elif tick == 50:
                    customer(path, e, follow, mid+e, 0)
                path.expire_to(t, True)
                if tick < 64 and tick % 8 == 0:
                    path.publish_image()
                if tick in (8, 40):
                    path.deliver(policy, mode)
            closing = path.observation()
            q = path.account.quantity
            if (path.resting or path.messages or path.account.holds or closing.orders
                    or closing.inventory != q or q not in states):
                raise ArithmeticError("incomplete gap service reconciliation")
            cash = path.paid_channels(path.flows)
            gain = path.account.grid_equity(path.mark(), relative_to=path.initial_nav)
            if not math.isclose(gain, math.fsum(cash), rel_tol=1e-12, abs_tol=1e-12):
                raise ArithmeticError("gap payments do not reconcile")
            rows.append((i+1, states.index(q), weight, cash,
                         path.mark()-env.capital_mark, tuple(path.flows)))

    shocks = (noise, -noise) if noise else (0,)
    for e in (-1, 1):
        for shifted, x in ((False, 1-displaced), (True, displaced)):
            for early, r in ((False, 1-refill), (True, refill)):
                for k, p in env.size_law:
                    for follow, y in ((1, 1-resale), (2, resale)):
                        mass = x*r*p*y/(2*len(shocks))
                        if mass:
                            for shock in shocks:
                                visit(e, shifted, early, k, shock, follow, mass)
    source, target, weights, rewards, moves, names = zip(*rows)
    kernel = AdditiveKernel(len(states), source, target, weights, rewards, moves,
                            labels=names[0], block_seconds=2., endpoint_only=True, inventory=states)
    return kernel._reachable_kernel((1,))[1]


def forced_mix_service(policy, mode, forced, dislocation, followup, *, noise=2, cost=1/1024):
    """One-second FIFO visits mixing stress-aligned and ordinary sweeps.

    Stress is public before submission. Only ordinary one-lot sweeps move
    the mark, even if the dealer misses. A displaced book instead offers
    an independent chance of a one-lot follow-up without price impact.
    """
    if (mode not in MODE_NAMES or not all(0 <= p <= 1 for p in
            (forced, dislocation, followup)) or type(noise) is not int or noise < 0
            or not isfinite(cost) or cost < 0):
        raise ValueError("invalid forced flow service law")
    # Write the joint masses as ratios so that a ticket charge exactly
    # cancelling the gross edge is distinguishable from its neighbours.
    forced, dislocation, followup = map(Fraction, (forced, dislocation, followup))
    env = replace(_inventory_service_market(maker=.125, taker=.25, message=cost),
                  name="Forced flow mixture", size_benchmark=1.,
                  hit_intercept=float((1-forced)/2), liquidation_rate=float(forced), stress_switch_rate=0.,
                  size_law=((1, .75), (2, .25)), informed_by_size=((1, 1.), (2, 0.)),
                  informed_move=3., informed_probability=.75)
    states = (-1, 0, 1)
    shocks = (noise, -noise) if noise else (0,)
    rows = []

    def visit(touch, stress, customer, size, impact, mass):
        if not mass:
            return

        def submit(view, market, role):
            public = view._replace(image=view.image._replace(stress=stress))
            return policy(public, market, role)

        session = (100., touch, customer, size, None)
        for i in states:
            out = _inventory_service_path(env, mode, submit, (session,), 100.+impact,
                                          initial_lots=i, zero_basis=True, credit=True,
                                          customer_move=impact)
            q = out["position"]
            for jump in shocks:
                cash = out["channels"].copy()
                cash["inventory_mark"] += q*jump
                rows.append((i+1, states.index(q), mass/len(shocks),
                             tuple(cash.values()), impact+jump, tuple(cash)))

    normal = Touch(98, 102, 1, 1)
    for stress in (-1, 1):
        p = (1-dislocation)/2
        visit(normal, stress, stress, 1, 0, p*forced)
        for sign in (-1, 1):
            for size, prob in env.size_law:
                impact = sign*env.informed_move if size == 1 else 0
                visit(normal, stress, sign, size, impact, p*(1-forced)*Fraction(prob)/2)
            book = Touch(93, 98, 6, 6) if sign == -1 else Touch(102, 107, 6, 6)
            visit(book, stress, sign, 1, 0, dislocation*followup/4)
            visit(book, stress, 0, 0, 0, dislocation*(1-followup)/4)
    source, target, weights, rewards, moves, names = zip(*rows)
    return AdditiveKernel(len(states), source, target, weights, rewards, moves,
                          labels=names[0], block_seconds=env.decision,
                          endpoint_only=True, inventory=states)


def sweep_pause_service(policy, mode, recent, dislocation, followup, *, noise=2, cost=.03,
                        repeat=.65, forced=.1, stress_match=None):
    """FIFO visits with a dated opening depletion and a possible same-side repeat.

    All probabilities describe customers, before any dealer admission. An
    independent fair mark move follows the visit. Conditioning on stress
    agreement lets the one-visit comparison grant that information to rivals.
    """
    if (mode not in MODE_NAMES or not all(0 <= p <= 1 for p in
            (recent, dislocation, followup, repeat, forced)) or repeat+forced > 1
            or not isfinite(cost) or cost < 0 or type(noise) is not int or noise < 0
            or (stress_match is not None and type(stress_match) is not bool)):
        raise ValueError("invalid sweep service law")
    env = replace(_inventory_service_market(maker=.125, message=cost, decision=16.),
                  half_spread=3., size_benchmark=1.)
    rows = []
    def visit(i, sign, fresh, touch, customer, impact, mass):
        if not mass:
            return
        result = _inventory_service_path(
            env, mode, policy, [(100., touch, customer, int(bool(customer)), None)],
            100.+impact, initial_lots=i, zero_basis=True, credit=True,
            opening_sweep=(sign, fresh), customer_move=impact)
        q = result["position"]
        if q not in (-1, 0, 1):
            raise ArithmeticError("sweep service exceeded the funded position")
        for move in ((noise, -noise) if noise else (0,)):
            flows = result["channels"].copy()
            flows["inventory_mark"] += q*move
            rows.append((i+1, int(q)+1, mass/(2 if noise else 1),
                         tuple(flows.values()), impact+move, tuple(flows)))

    for i in (-1, 0, 1):
        for sign in (-1, 1):
            normal = Touch(97, 103, 6, 6)
            prob = (1-dislocation)/2
            visit(i, sign, True, normal, sign, 3*sign, prob*recent*repeat)
            visit(i, sign, True, normal, -sign, 0, prob*recent*(1-repeat-forced))
            for customer in (-sign, sign):
                visit(i, sign, False, normal, customer, 0, prob*(1-recent)*(1-forced)/2)
                stress = .5 if stress_match is None else int((customer == sign) == stress_match)
                for fresh, weight in ((False, 1-recent), (True, recent)):
                    visit(i, sign, fresh, normal, customer, 0, prob*weight*forced*stress)
            # On a displaced visit the opening sweep is old. The available
            # immediate trade and the later customer are on opposite sides.
            touch = Touch(93, 98, 6, 6) if sign == 1 else Touch(102, 107, 6, 6)
            visit(i, sign, False, touch, -sign, 0, dislocation*followup/2)
            visit(i, sign, False, touch, 0, 0, dislocation*(1-followup)/2)
    source, target, weights, rewards, moves, names = zip(*rows)
    return AdditiveKernel(3, source, target, weights, rewards, moves, labels=names[0],
                          block_seconds=env.decision, endpoint_only=True, inventory=(-1., 0., 1.))

def inventory_full_sweep(policy, persistence, half_spread, jump, fee, message):
    """Stationary receipt moments on a persistent-sign, three-lot full FIFO sweep."""
    if not 0 < persistence < 1:
        raise ValueError("both customer signs must remain reachable")
    if not isfinite(jump) or jump != int(jump):
        raise ValueError("the translated book requires whole-tick mark changes")
    env = replace(_inventory_service_market(maker=fee,message=message), half_spread=half_spread)
    mark, lot = env.capital_mark, env.grid.lot
    touch = env.outside_book(mark, 0., 1)
    # A smaller clip or older depth at the same tick can leave inventory
    # on either side of zero after the customer changes direction.
    states = [(q,side) for q in range(-3,4) for side in (-1,1)]
    n = len(states)
    transition = np.zeros((n,n))
    moments = np.zeros((n,4))
    for i,(q,previous) in enumerate(states):
        for side in (-1,1):
            probability = persistence if side==previous else 1-persistence
            out = _inventory_service_path(env,"maker",policy,[(mark,touch,side,3,None)],
                                          mark+side*jump,initial_lots=q,credit=True)
            next_q = round(out["position"]/lot)
            transition[i,states.index((next_q,side))] += probability
            _,_,sent,_ = out["snapshots"][0]
            moments[i] += probability*np.array([out["gain"],abs(next_q-q),sent,next_q**2])
    # Only stationary means are requested here. The unique closed class
    # must be reachable from every state that can follow a flat opening.
    graph = [np.flatnonzero(row) for row in transition]
    reachable = AdditiveKernel._reach([states.index((0,s)) for s in (-1,1)], graph)
    closed = sorted(set.intersection(*(set(AdditiveKernel._reach([i], graph)) for i in reachable)))
    if not closed:
        raise ValueError("multiple stationary sweep laws are reachable from flat")
    transition = transition[np.ix_(closed,closed)]
    moments = moments[closed]
    n = len(closed)
    balance = transition.T - np.eye(n)
    balance[-1] = 1.
    rhs = np.zeros(n)
    rhs[-1] = 1.
    return np.linalg.solve(balance,rhs) @ moments


def inventory_mode_service(policy, mode, dislocation, followup):
    """Marked two-session FIFO kernel of the E04 execution-mode comparison."""
    from itertools import product
    if not (0 <= dislocation <= 1 and 0 <= followup <= 1):
        raise ValueError("invalid service probabilities")
    env = _inventory_service_market(message=.03)
    probabilities, gains = [], []
    branches = ((False,True,1-dislocation), (True,True,dislocation*followup),
                (True,False,dislocation*(1-followup)))
    for displaced, sweep, mass in branches:
        if not mass:
            continue
        for size, first in product((1,2),(-1,1)):
            visits = []
            for i,side in enumerate((first,-first)):
                mark = 100-2*first*i if displaced else 100
                bid,ask = ((-7,-2) if side==1 else (2,7)) if displaced else (-6,6)
                touch = Touch(mark+bid,mark+ask,size,size)
                visits.append((mark,touch,-side,size if sweep else 0,None))
            outcome = _inventory_service_path(env,mode,policy,visits,100.,credit=True)
            if outcome["position"]:
                raise ValueError("the two-visit policy does not return to flat")
            probabilities.append(mass/4)
            gains.append(outcome["gain"])
    return AdditiveKernel(1,[0]*len(gains),[0]*len(gains),probabilities,np.asarray(gains)[:,None],
                          labels=("net",),block_seconds=2*env.decision,inventory=(0.,))


def inventory_price_service(policy, mode, reach, dislocation, followup, jump, cost):
    """Price one whole visit from each signed balance under operating credit.

    The P1 policy must be invariant to whole-tick translations and depend
    on no history beyond inventory. Orders must be independent of cash,
    absolute time and placement price. Only the ticket bill is repriced.
    A centered customer has a one- or two-tick limit. A displaced book
    sometimes receives a follow-up market order. The independent mark
    change is paid on the position *after* the matching and purge.
    """
    from itertools import product
    p, d, r, c = map(Fraction, (reach, dislocation, followup, cost))
    if (mode not in MODE_NAMES or type(jump) is not int or not 0 <= jump <= 2**53//3 or c < 0
            or not all(0 <= x <= 1 for x in (p, d, r))):
        raise ValueError("invalid inventory pricing experiment")
    # Count accepted and rejected submissions at a binary-exact unit bill.
    # The account has operating credit and its orders do not use this bill.
    env = _inventory_service_market(maker=0., taker=.125, message=.125)
    branches = ((1, (1-d)*(1-p)), (2, (1-d)*p), (0, d*(1-r)), (None, d*r))
    balances = range(-3, 4)
    rows = []
    for q, e, (limit, mass), sign in product(balances, (-1, 1), branches, (-1, 1)):
        if not mass:
            continue
        if limit:
            touch = Touch(60, 140, 6, 6)
            visit = (100., touch, -e, 1, 100-e*limit)
        else:
            touch = Touch(93, 97, 6, 6) if e == 1 else Touch(103, 107, 6, 6)
            visit = (100., touch, -e, int(limit is None), None)
        move = sign*jump
        out = _inventory_service_path(env, mode, policy, (visit,), 100.+move,
                                      initial_lots=q, zero_basis=True, credit=True)
        paid = out["channels"]
        sent = out["snapshots"][0][2]
        if (paid["messages"] != -sent/8 or out["position"] not in balances
                or paid["inventory_mark"] != int(out["position"])*move):
            raise ArithmeticError("inconsistent order bill, balance or mark payment")
        paid["messages"] = -sent*c
        rows.append((q+3, int(out["position"])+3, mass/4, tuple(paid.values()), move))
    return AdditiveKernel(7, *zip(*rows), labels=tuple(paid), block_seconds=env.decision,
                          endpoint_only=True, inventory=tuple(balances))


def inventory_release_service(policy, mode, dislocation, followup, jump=2, cost=.125, *, clip_lots=1):
    """One FIFO visit from each reachable inventory and relevant boundary state.

    Reach each starting state by actual trades. Subtract the entire paid prefix
    before retaining the last visit's channels, inventory and mark increment.
    """
    from itertools import product
    if (mode not in MODE_NAMES or not 0 < dislocation < 1 or not 0 <= followup <= 1
            or type(jump) is not int or jump < 1 or not math.isfinite(cost) or cost < 0
            or _count(clip_lots) not in (1, 2)):
        raise ValueError("invalid inventory release service inputs")
    env = _inventory_service_market(maker=.125, taker=.07, message=cost)
    branches = ((False, True, 1-dislocation), (True, True, dislocation*followup),
                (True, False, dislocation*(1-followup)))

    def visit(k, side, displaced, sweep):
        mark = 100+k*jump
        bid, ask = ((-7,-2) if side == 1 else (2,7)) if displaced else (-6,6)
        return mark, Touch(mark+bid, mark+ask, 6, 6), -side, int(sweep), None

    def settle(visits, terminal):
        return _inventory_service_path(env, mode, policy, visits, terminal,
                                       credit=True, zero_basis=True)

    prefixes = ((), (1,), (-1,), (1,1), (-1,-1), (1,1,-1), (-1,-1,1))
    if clip_lots == 2:
        # With H=2 a firm pair cannot increase any nonzero position.
        # History no longer changes the set of legal sides. Reach each
        # singleton with a partial maker fill and each pair with an IOC.
        prefixes = ((),)
        if mode != "taker":
            prefixes += ((1,), (-1,))
        if mode != "maker":
            prefixes += ((2,), (-2,))
    def state(q, last):
        return q, last if q and clip_lots == 1 else 0
    states = tuple(state(sum(path), path[-1] if path else 0) for path in prefixes)
    rows = []
    for i, path in enumerate(prefixes):
        def opening(k, signed):
            displaced = mode == "taker" or abs(signed) == 2
            return visit(k, 1 if signed > 0 else -1, displaced, not displaced or followup > 0)
        prefix = tuple(opening(k, signed) for k, signed in enumerate(path))
        mark = 100+len(path)*jump
        prior = settle(prefix, mark)
        q, last = states[i]
        if prior["position"] != q or len(prior["fills"]) != len(path):
            raise ValueError("policy did not reach the required inventory history")
        labels = tuple(prior["channels"])
        for (displaced, sweep, mass), side, move in product(branches, (-1,1), (-jump,jump)):
            if not mass:
                continue
            final = visit(len(path), side, displaced, sweep)
            out = settle(prefix+(final,), mark+move)
            held = out["position"]
            key = state(held, held-q if held != q else last)
            paid = tuple(out["channels"][k]-prior["channels"][k] for k in labels)
            rows.append((i, states.index(key), mass/4, paid, move))
    return AdditiveKernel(len(states), *zip(*rows), labels=labels, block_seconds=env.decision,
                          endpoint_only=True, inventory=[q for q,_ in states])


def inventory_release_risk(policy, mode, gamma, high, low, first, second):
    """Five FIFO sessions. Return candidate risk and four executable rival risks.

    The comparison grants rivals any price or size using the same final account
    and equity history. The four policies attain the cases in the E05 bound.
    """
    from itertools import product

    if (mode not in ("maker", "mixed")
            or not all(map(math.isfinite, (gamma, high, low, first, second)))
            or gamma <= 0 or not 0 <= low < high <= 2
            or min(first, second, 1-first-second) <= 0):
        raise ValueError("invalid inventory release comparison")
    env = _inventory_service_market(maker=.125, message=0.)
    g = 2-env.maker_fee
    scale = math.exp(gamma)
    if not (math.cosh(gamma*high) < scale < math.cosh(2*gamma*high)/math.cosh(gamma*high)
            and math.cosh(2*gamma*low) < math.exp(gamma*(1-1/g))):
        raise ValueError("outside the inventory release preference region")

    def benchmark(action):
        def quotes(view, market, role):
            visit = 1 + int(view.time/market.decision)
            if visit == 4:
                return ()
            orders = []
            for side in (1, -1):
                signed = side*view.inventory
                if signed >= 2:
                    continue
                discount = 0
                if visit == 2:
                    if action == "skip outward" and signed > 0:
                        continue
                    if ((action == "improve outward" and signed > 0)
                            or (action == "improve inward" and signed < 0)):
                        discount = 1
                if visit == 5 and signed > 0:
                    full = view.image.account.margin_equity == 500+3*g
                    if ((action == "improve outward" and not full)
                            or (action == "improve inward" and full)):
                        continue
                orders.append(QuoteIntent(side, 100-side*(g-discount), 1.))
            return tuple(orders)
        return quotes

    controls = (policy, *(benchmark(a) for a in (
        "all", "improve inward", "improve outward", "skip outward")))
    risk = np.zeros(len(controls))
    for pattern, amplitude, probability in (
            ((1,1,-1,0,1), high, first),
            ((1,1,-1,0,-1), low, second),
            ((1,-1,1,0,1), low, 1-first-second)):
        for orient, sign in product((-1,1), repeat=2):
            visits = [(100., Touch(60,140,6,6), -orient*e, abs(e), 100-2*orient*e)
                      for e in pattern]
            for i, quote in enumerate(controls):
                out = _inventory_service_path(env, mode, quote, visits,
                                              100+sign*g*amplitude, zero_basis=True)
                risk[i] += probability*math.exp(-gamma*out["gain"]/g)/4
    return tuple(risk)


def exit_depth_service(policy, mode, concentration, dislocation, followup, jump=3, cost=.03):
    """Repeated FIFO visits with four outside lots split across the first two prices.

    The customer can reach two shares. Its trading side and the independent
    mark innovation are not supplied to the dealer before order admission.
    """
    from itertools import product
    if (mode not in MODE_NAMES or not 0 < concentration < 1 or not 0 < dislocation < 1
            or not 0 <= followup <= 1 or type(jump) is not int or jump < 1
            or not isfinite(cost) or cost < 0):
        raise ValueError("invalid exit depth experiment")
    env = replace(_inventory_service_market(message=cost), size_benchmark=2.)
    cases = ((False, 2, 1-dislocation), (True, 2, dislocation*followup),
             (True, 0, dislocation*(1-followup)))
    states = tuple(range(-2, 3))
    rows = []
    for (displaced, size, mass), k in product(cases, (1, 2)):
        if not mass:
            continue
        probability = mass * (concentration if k == 1 else 1-concentration) / 4
        for q, side, move in product(states, (-1, 1), (-jump, jump)):
            bid, ask = ((93, 98) if side == 1 else (102, 107)) if displaced else (96, 104)
            visit = (100, Touch(bid, ask, 4-k, 4-k), -side, size, None)
            out = _inventory_service_path(env, mode, policy, (visit,), 100+move,
                                          initial_lots=q, zero_basis=True, credit=True, second_lots=k)
            labels = tuple(out["channels"])
            rows.append((states.index(q), states.index(out["position"]), probability,
                         tuple(out["channels"].values()), move))
    return AdditiveKernel(len(states), *zip(*rows), labels=labels, block_seconds=env.decision,
                          endpoint_only=True, inventory=states)


def exit_depth_risk(policy, mode, concentration, gamma=.6, cost=.001):
    """Terminal exponential loss from flat under equal-variance depth shocks.

    Also price zero, one or two lots at full concession with free messages.
    A comparison policy may abstain separately in each displayed book.
    """
    if (mode not in ("maker", "mixed") or not 0 < concentration < 1
            or not 0 < gamma < math.inf or not isfinite(cost) or cost < 0):
        raise ValueError("invalid depth preference experiment")
    env = replace(_inventory_service_market(message=cost), size_benchmark=2.)
    free = replace(env, new_cost=0.)
    g = 2-env.maker_fee
    def fixed(lots):
        def submit(view, market, role):
            return fixed_band_orders(view, market, role, 2, .5, lambda *_: (lots, lots),
                                     use_oracle=True)
        return submit
    controls = (policy, fixed(0), fixed(1), fixed(2))
    risks = np.zeros((2, len(controls)))
    for j, (k, r) in enumerate(((2, 1), (1, 4))):
        touch = Touch(96, 104, 4-k, 4-k)
        for side in (-1, 1):
            visit = (100, touch, -side, 2, 100-2*side)
            for shock, prob in ((-r, .5/r**2), (r, .5/r**2), (0, 1-1/r**2)):
                if not prob:
                    continue
                for index, quote in enumerate(controls):
                    out = _inventory_service_path(env if index == 0 else free, mode, quote,
                                                  (visit,), 100+g*shock, zero_basis=True, second_lots=k)
                    risks[j, index] += .5*prob*math.exp(-gamma*out["gain"]/g)
    weights = np.array([1-concentration, concentration])
    return weights @ risks[:, 0], min(weights @ np.minimum(1., risks[:, 1:]))


def inventory_selection_risk(policy, gamma, first_small, noise):
    """Funded exponential risk on two protected customer visits and the conservative rival bound.

    Normalize by one fully executed lot's first-visit capture. In the rare branch
    return an upper bound on the candidate's exponential loss after giving away
    every favourable marked execution. See E04 section 11 for the rival menus.
    """
    from functools import lru_cache
    from itertools import product
    if gamma <= 0 or noise < 0 or not 0 <= first_small <= 1:
        raise ValueError("invalid selection-risk parameters")
    env = _inventory_service_market()
    free = replace(env,new_cost=0.)
    unit = (2-env.maker_fee)*env.grid.lot
    sizes = ((1,.5,0.),(2,.25,.3),(5,.25,.9))
    first_sizes = ((1,first_small),(2,1-first_small))
    sides = (-1,1)

    def visit(side, lots, mark=100, improvement=False):
        return (mark,Touch(mark-40,mark+40,6,6),-side,lots,mark-side*(1 if improvement else 2))

    def conditional(market, algorithm, initial, initial_size, side):
        total = 0.
        for (lots,mass,adverse), sign in product(sizes,sides):
            terminal = 100+unit/env.grid.lot*(sign*noise-side*adverse)
            visits = (visit(initial,initial_size),visit(side,lots))
            outcome = _inventory_service_path(market,"mixed",algorithm,visits,terminal)
            total += mass/2*math.exp(-gamma*outcome["gain"]/unit)
        return total

    candidate = sum(p/4*conditional(env,policy,first,k,side)
                    for k,p in first_sizes for first,side in product(sides,repeat=2))

    @lru_cache(None)
    def contribution(q, side, lots):
        # Reach the first position by an actual FIFO fill. Opposite orientations
        # have the same wealth by symmetry of quotes, customers and marked news.
        def quote(view, market, mode):
            e,z = (1,q) if view.time < 1. else (side,lots)
            return (QuoteIntent(e,100-e,market.grid.units(z)),) if z else ()
        return conditional(free,quote,1,q,side)

    def relaxed(opening_clip, base_clip, risk_cap):
        risk = 0.
        for k,p in first_sizes:
            q = min(k,opening_clip)
            for side in sides:
                size = min(base_clip,max(0,risk_cap-side*q))
                risk += p/2*min(contribution(q,side,0),contribution(q,side,size))
        return risk
    rival = min(relaxed(h,b,c) for h,b,c in product(range(3),range(1,7),range(4)))

    # Real customer and mark histories on which the three neighbours' controls
    # matter. The dealer is funded throughout and sees only past receipts.
    max_debit = 0.
    for prefix,jitter,hard,orientation,final in product(
            ((1,1,-1),(1,-1,1),(1,1,0)),(0,1),(False,True),sides,sides):
        history = (*prefix,1,final)
        marks = (100,100,100+orientation*jitter,100,100)
        visits = [visit((e or 1)*orientation,int(bool(e)),m,i==3 and hard)
                  for i,(e,m) in enumerate(zip(history,marks))]
        out = _inventory_service_path(env,"mixed",policy,visits,100.)
        debit = -out["channels"]["messages"]
        if out["gain"] < -debit-1.e-10:
            raise ArithmeticError("a rare-branch execution lost marked cash")
        max_debit = max(max_debit,debit)
    return dict(candidate=candidate,rival=rival,rare_upper=math.exp(gamma*max_debit/unit))


def paired_depth_service(env, mode, policy, large_probability, active_probability, batches=2):
    """Paid FIFO matched visits or two reflected executable books, from a flat P1 account.

    Ordinary visits share a hidden size of one or three lots and their side
    reverses. On the active branch the two sided books are dislocated by an
    unobserved first sign and a shared k of three or four ticks. Pending orders
    expire between windows. Each cycle owns one funding-free verification
    period with inactive incentives. A rival may finish with inventory. Such
    a one-time cohort has a finite payoff and cannot be concatenated from flat.
    One-window CE uses cash-secured reservations. Two-window mode rates use
    the same additive operating-credit convention as the Common profile. A
    wealth-triggered credit stop would enter its state and destroy the iid law.
    """
    if (mode not in MODE_NAMES or batches not in (1,2) or not 0<=large_probability<=1
            or not 0<=active_probability<=1 or (batches==1 and active_probability)):
        raise ValueError("invalid paired FIFO service law")
    F=env.capital_mark
    mid=env.grid.price_index(F,"nearest")
    if not isfinite(F) or abs(env.grid.price(mid)-F)>1.e-12*env.grid.tick:
        raise ValueError("verification contract requires a fixed public mark on the grid")
    maker=env.trading_fee("maker")
    taker=env.trading_fee("taker")
    rows=[]
    def outcome(kind,k,first):
        reserve=4*batches*env.new_cost
        account=preset_account(env,"A","perpetual",check_wallet=batches==1,reserves=reserve)
        capital=account.equity(F)
        net={"spread":0.,"fees":0.,"messages":0.}
        fills=[]
        inv=[]
        nmsgs=0
        for b in range(batches):
            if kind=="ordinary":
                bid,ask=mid-2,mid+2
            else:
                bid,ask=mid-k-4,mid-k
                if (b==0)!=(first==1):
                    bid,ask=2*mid-ask,2*mid-bid
            book=_PathQueueBook(Touch(bid,ask,1,1),3,256)
            if kind=="ordinary":
                for s in (-1,1):
                    book.store(s,mid-s*3,[])
            touch=book.displayed()
            state=BookObservation(account.quantity,touch,F,env.decision)
            fees={}
            def apply(i,tick,n,role):
                hold=account.holds[i]
                side=hold.order.side
                signed=side*env.grid.units(n)
                price=env.grid.price(tick)
                fee=fees[i]
                net["spread"]+=signed*(F-price)
                net["fees"]-=abs(signed)*fee.at(price)
                account.fill(i,tick,n,fee,F,F)
                fills.append((b,role,signed,tick,account.quantity))
            intents=tuple(policy(state,env,mode) or ())
            if len(intents)>min(env.max_messages,env.max_orders):
                raise ValueError("too many verification orders in one cohort")
            for i,intent in enumerate(intents,1):
                if not isinstance(intent,QuoteIntent) or intent.good_through is not None or intent.reduce_only or intent.priority_rate:
                    raise ValueError("service test expects ordinary cohort-priced limit orders")
                order=mode_order(mode,intent.side,intent.reservation,intent.size,touch,env.grid,maker,taker)
                if order is None:
                    continue
                nmsgs+=1
                net["messages"]-=env.new_cost
                account.add_cash(-env.new_cost)
                fee=maker if order.kind=="post_only" else taker
                fees[i]=fee
                if not account.reserve(i,order,fee,F):
                    continue
                if order.kind=="post_only":
                    if order.side*(order.limit-book.best(-order.side))>=0:
                        account.release(i)
                    else:
                        book.join(order.side,order.limit,i,order.lots)
                else:
                    def take(owner,tick,n):
                        if owner:
                            raise ArithmeticError("self match")
                        apply(i,tick,n,"taker")
                    book.sweep(order.side,order.lots,order.limit,True,take,lambda owner,n:n)
                    account.release(i)
            if b==0 and kind=="ordinary":
                for s in (first,-first):
                    def passive(i,tick,n):
                        if i:
                            apply(i,tick,n,"maker")
                    remaining=book.sweep(s,k,None,False,passive,lambda owner,n:n)
                    if remaining:
                        raise ArithmeticError("unprotected customer failed to fill")
                    inv.append(account.quantity)
            inv.append(account.quantity)
            for i in fees:
                account.release(i)
        if not np.isclose(sum(net.values()),account.equity(F)-capital,rtol=0.,atol=128*np.finfo(float).eps*max(1.,capital)):
            raise ArithmeticError("paired visit ledger does not reconcile")
        return tuple(net.values()),tuple(fills),tuple(inv),nmsgs,capital
    for kind,chance,sizes in (("ordinary",1-active_probability,((1,1-large_probability),(3,large_probability))),
                              ("active",active_probability,((3,.5),(4,.5)))):
        for k,prob in sizes:
            if chance*prob==0.:continue
            for s in (-1,1):
                cash,fills,q,n,capital=outcome(kind,k,s)
                rows.append(dict(kind=kind,size=k,first=s,probability=chance*prob/2,
                                 cash=cash,fills=fills,inventory=q,messages=n,capital=capital))
    weights=[r["probability"] for r in rows]
    cash=[r["cash"] for r in rows]
    duration=batches*env.decision
    # A finite comparison from q=0 need not have regenerative terminal stock.
    # Give unflat paths a terminal phase with no later rewards.
    flat=all(r["inventory"][-1]==0 for r in rows)
    if flat:
        kernel=AdditiveKernel(1,[0]*len(rows),[0]*len(rows),weights,cash,
                              labels=("spread","fees","messages"),block_seconds=duration,inventory=[0.])
    else:
        terminal=sorted(set(r["inventory"][-1] for r in rows))
        destinations=[1+terminal.index(r["inventory"][-1]) for r in rows]
        absorbing=list(range(1,1+len(terminal)))
        kernel=AdditiveKernel(1+len(terminal),[0]*len(rows)+absorbing,destinations+absorbing,
                              weights+[1.]*len(terminal),cash+[(0.,0.,0.)]*len(terminal),
                              labels=("spread","fees","messages"),block_seconds=duration,
                              inventory=[0.]+terminal)
    return dict(kernel=kernel,rows=rows,regenerates_inventory=flat)


def round_trip_service_preset(*, tick=1., lot=1., price=100., decision=1.,
                             maker_ratio=.1, taker_ratio=.1, message_ratio=.01):
    """One-lot perpetual with the delayed FIFO service contract in environment.md."""
    env = paired_depth_preset(tick=tick, lot=lot, price=price, decision=decision,
                              maker_ratio=maker_ratio, taker_ratio=taker_ratio,
                              message_ratio=message_ratio, half_spread_ratio=4.)
    if env.grid.price(env.grid.price_index(price, "nearest")) != price or price <= 24*tick:
        raise ValueError("the service anchor must be positive, on-grid and above 24 ticks")
    return replace(env, name="Round-trip service", size_benchmark=lot, batch_interval=0.,
                   message_window=decision, max_messages=16, max_orders=16)


def round_trip_service_path(env, mode, policy, service, opening, willingness, adverse, reflected,
                            *, operating_credit=False, delayed=0, delayed_take=False):
    """One enumerated FIFO outcome. Prices in the schedule are offsets from the anchor.

    A path starts flat. Observation, acceptance, fill, expiry and terminal-mark times
    are explicit. A callback receives only delivered quotes, reports and past trades.
    The optional empty windows test quotes left unmatched beyond a service deadline.
    """
    if (mode not in MODE_NAMES or service not in ("passive", "basis", "immediate")
            or opening not in (-2, 0) or willingness not in (2, 3, 5)
            or not isinstance(delayed, int) or delayed < 0 or env.size_benchmark != env.grid.lot):
        raise ValueError("invalid one-lot service outcome")
    grid, F = env.grid, env.capital_mark
    period = env.decision
    if env.batch_interval or env.observation_delay != period/4 or env.effect_delay != period/4:
        raise ValueError("service requires its continuous matching and quarter-window delays")
    orientation = -1 if reflected else 1
    anchor = grid.price_index(F, "nearest")
    sixteenth = _decimal(period)/16

    def at(offset):
        return float(offset*sixteenth)

    def price(offset):
        return float(_decimal(F) + orientation*_decimal(offset)*_decimal(grid.tick))

    def touch(pair):
        bid, ask = sorted(anchor + orientation * value for value in pair)
        return Touch(bid, ask, 1, 1)

    # (published touch, touch at effect, published reference offset, optional IOC customer)
    if service == "passive":
        first = ((-5, 8), (-5, 8), .4, (-1, -2))
    else:
        first = ((-13, 0), (-13, opening), 2.4, None)
    if service == "immediate":
        bid = 11 if willingness <= 3 else 17
        second = ((bid, bid+4), (bid, bid+4), bid+2., None)
    else:
        second = ((-10, 10), (-10, 10), 1.5, (1, willingness))
    pause = ((-10, 10), (-12, 12), 1.5, None)
    stressed = ((-10, 10), (-10, 10), 1.5, (1, -9))
    schedule = [first, second] + [pause] * delayed
    if delayed and delayed_take:
        schedule[-1] = stressed
    schedule += [((6, 10), (6, 10), 8., (1, 7)),
                 ((-8, -4), (-8, -4), -6., (-1, -5))]

    account = preset_account(env, "A", "perpetual", check_wallet=not operating_credit,
                             reserves=24*grid.tick*grid.lot)
    capital = account.equity(F)
    quota = MessageWindow(env.message_window, env.max_messages)
    next_id = 0
    fills, tickets, checkpoints = [], [], []
    previous_notices, previous_trades = (), ()
    latest_fill = None
    # Keep exact decimal trade cash independent of the operating balance.
    # A small signed subtraction error can reclassify an entire break-even atom.
    trade_cash = Fraction(0)
    message = _band_number(env.new_cost)
    for window, (seen, actual, oracle, visit) in enumerate(schedule):
        base = 16*window
        start, decision, visit_time, purge_time, end = (at(base+s) for s in (0,4,9,11,16))
        admission = env.effect_at(decision)
        if not start < decision < admission < visit_time < purge_time < end:
            raise ValueError("invalid chronological service window")
        external = _PathQueueBook(touch(seen), 3, 64)
        private = PrivateAccountImage(start, account.equity(price(oracle)), False, False, 0,
                                      0., 0., env.trading_fee("maker"), env.trading_fee("taker"),
                                      None, env.max_messages, end, False)
        image = MarketImage(start, external.outside(), None, None, price(oracle), price(oracle),
                            tuple(external.displayed_levels(1, 2)),
                            tuple(external.displayed_levels(-1, 2)), (), account=private)
        # The preceding session's purge report was delivered before this snapshot.
        view = PathObservation(decision, image, account.quantity, (), previous_notices,
                               previous_trades, (), last_fill=latest_fill)
        orders = tuple(policy(view, env, mode) or ())
        book = _PathQueueBook(touch(actual), 3, 64)
        notices, trades = [], []
        expiry = {}

        def fill(owner, at_tick, lots, role, now):
            nonlocal latest_fill, trade_cash
            order = account.holds[owner].order
            side = order.side
            fee = env.trading_fee(role)
            signed = side*grid.units(lots)
            execution = grid.price(at_tick)
            account.fill(owner, at_tick, lots, fee, price(oracle), price(oracle))
            remaining = account.holds[owner].remaining if owner in account.holds else 0
            size = side*lots*_band_number(grid.lot)
            px = _band_number(grid.price_origin) + at_tick*_band_number(grid.tick)
            debit = abs(size)*(_band_number(fee.per_share) + px*_band_number(fee.fraction))
            trade_cash -= size*px + debit
            charge = float(debit)
            latest_fill = OrderNotice(now, owner, role+"_fill",
                                      side, at_tick, lots, remaining, charge)
            notices.append(latest_fill)
            fills.append((window, now, role, signed, execution, charge, account.quantity))

        def expire(now, all_orders=False):
            for owner, bound in list(expiry.items()):
                if owner in account.holds and (all_orders or bound < now):
                    hold = account.holds[owner]
                    when = min(bound, purge_time)
                    book.delete(hold.order.side, hold.order.limit, owner)
                    account.release(owner)
                    notices.append(OrderNotice(when, owner, "expired", hold.order.side,
                                               hold.order.limit, 0, 0))
                    del expiry[owner]

        for intent in orders:
            if not isinstance(intent, QuoteIntent) or intent.priority_rate or intent.expiry_clock != "time":
                raise ValueError("round-trip service accepts bounded, time-dated order intents")
            order = mode_order(mode, intent.side, intent.reservation, intent.size, image.touch,
                               grid, env.trading_fee("maker"), env.trading_fee("taker"),
                               reduce_only=intent.reduce_only, good_through=intent.good_through)
            if order is None:
                continue
            next_id += 1
            owner = next_id
            account.add_cash(-env.new_cost)
            tickets.append((window, owner, intent.side, order.kind, order.limit, order.lots))
            role = "maker" if order.kind == "post_only" else "taker"
            reject = None
            if not quota.admit(admission):
                reject = "rate_reject"
            elif order.expired(time=admission):
                reject = "expired"
            elif not account.reserve(owner, order, env.trading_fee(role), price(oracle)):
                reject = "risk_reject"
            elif role == "maker" and order.side*(order.limit-book.best(-order.side)) >= 0:
                reject = "cross_reject"
            if reject:
                account.release(owner)
                notices.append(OrderNotice(admission, owner, reject, order.side, order.limit, 0, 0))
                continue
            if role == "maker":
                book.join(order.side, order.limit, owner, order.lots)
                notices.append(OrderNotice(admission, owner, "live", order.side, order.limit, 0, order.lots))
                expiry[owner] = min(purge_time, order.good_through if order.good_through is not None else purge_time)
            else:
                available = order.lots
                if order.reduce_only:
                    available = min(available, max(0, round(-order.side*account.quantity/grid.lot)))
                def take(matched_owner, at_tick, lots):
                    if matched_owner:
                        raise ArithmeticError("own aggressive order executed against own depth")
                    fill(owner, at_tick, lots, role, admission)
                    trades.append(PublicTrade(admission, order.side, at_tick, lots))
                book.sweep(order.side, available, order.limit, True, take, lambda _, n: n)
                if owner in account.holds:
                    account.release(owner)
                    notices.append(OrderNotice(admission, owner, "ioc_done", order.side, order.limit, 0, 0))
        expire(visit_time)
        if visit:
            side, limit = orientation*visit[0], anchor+orientation*visit[1]
            def receive(owner, at_tick, lots):
                if owner:
                    fill(owner, at_tick, lots, "maker", visit_time)
                trades.append(PublicTrade(visit_time, side, at_tick, lots))
            def reducible(owner, lots):
                order = account.holds[owner].order
                if not order.reduce_only:
                    return lots
                return min(lots, max(0, round(-order.side*account.quantity/grid.lot)))
            book.sweep(side, 1, limit, False, receive, reducible)
        expire(purge_time, all_orders=True)
        if account.holds:
            raise ArithmeticError("an order survived the public session purge")
        previous_notices = tuple(notices)
        previous_trades = tuple(trades)
        mark = price((-5. if adverse else 1.5) if window == 1 else oracle)
        gain = trade_cash + _band_number(account.quantity)*_band_number(mark) - len(tickets)*message
        if not np.isclose(account.equity(mark)-capital, float(gain), rtol=1.e-12, atol=1.e-12*max(capital,1.)):
            raise ArithmeticError("round-trip marked gain does not reconcile with the paid FIFO ledger")
        checkpoints.append((end, mark, account.quantity, float(gain)))
    return dict(capital=capital, checkpoints=tuple(checkpoints), fills=tuple(fills),
                tickets=tuple(tickets), end_inventory=account.quantity,
                deadline_gain=checkpoints[1][-1], end_gain=checkpoints[-1][-1],
                elapsed=end)


def round_trip_service(env, mode, policy, service_probabilities, cheap=.5, low_limit=.5, stress=.02,
                       *, operating_credit=False, regenerate=False):
    """Enumerate one independent session. Regeneration also needs a policy argument
    in the entry showing that its action from flat ignores earlier histories."""
    names = ("passive", "basis", "immediate")
    weights = [service_probabilities[k] for k in names]
    if (set(service_probabilities) != set(names) or not np.isclose(sum(weights), 1., rtol=0, atol=1.e-13)
            or any(not 0 <= p <= 1 for p in (*weights, cheap, low_limit, stress))):
        raise ValueError("invalid service probability law")
    rows = []
    for name, weight in zip(names, weights):
        for opening, p in ((-2, cheap), (0, 1-cheap)):
            for willingness, u in ((3, low_limit), (5, 1-low_limit)):
                for adverse, v in ((False, 1-stress), (True, stress)):
                    probability = weight*p*u*v/2
                    if not probability:
                        continue
                    for reflected in (False, True):
                        row = round_trip_service_path(env, mode, policy, name, opening, willingness,
                                                      adverse, reflected, operating_credit=operating_credit)
                        row.update(service=name, opening=opening, willingness=willingness,
                                   adverse=adverse, reflected=reflected, probability=probability)
                        rows.append(row)
    result = dict(rows=rows)
    if regenerate:
        if not operating_credit or any(row["end_inventory"] for row in rows):
            raise ValueError("iid rates require the declared operating credit and flat closing inventory")
        result["kernel"] = AdditiveKernel(1, [0]*len(rows), [0]*len(rows),
                                          [r["probability"] for r in rows], [r["end_gain"] for r in rows],
                                          block_seconds=4*env.decision, inventory=[0.])
    return result


def verify_class_examples():
    """Return input, exact target and shared-engine output at three settings per class."""
    results = {}

    def check(label, parameter, target, computed):
        exact = np.atleast_1d(np.asarray(target, dtype=float))
        observed = np.atleast_1d(np.asarray(computed, dtype=float))
        np.testing.assert_allclose(observed, exact, rtol=1.e-11, atol=1.e-12,
                                   err_msg=f"class {label}, input {parameter}")
        results.setdefault(label, []).append((parameter, exact.tolist(), observed.tolist()))

    # A. View the dealer's two asks as executable outside depth for a client IOC.
    for large_probability in (.1, .4, .7):
        mean = 0.
        for requested, weight in ((1, 1-large_probability), (3, large_probability)):
            customer = Instruction(1, "ioc", 103, requested)
            fills, _ = match_at_effect(customer, [(101, 1, False), (103, 2, False)])
            # Opposing genuine supply later replaces inventory at 100. Charge .05 per leg.
            mean += weight * sum(lots*(price-100-.10) for price, lots in fills)
        check("A", large_probability, .9+5.8*large_probability, mean)

    # B. A capped inventory opens at +/-1 from flat and accepts only reducing trades until flat.
    for close_chance in (.2, .5, .8):
        prob = [1-close_chance, close_chance, .5, .5, close_chance, 1-close_chance]
        held = AdditiveKernel(3, [0, 0, 1, 1, 2, 2], [0, 1, 0, 2, 1, 2],
                              prob, [0., .4, .4, .4, .4, 0.],
                              block_seconds=1., inventory=[-1., 0., 1.])
        rms = float(np.ravel(held.inventory_stats()["rms"])[0])
        check("B", close_chance,
              [2*close_chance*.4/(1+close_chance), 1/math.sqrt(1+close_chance)],
              [held.cumulants(1)[0], rms])

    # C. Concentration of an informed shock on the large sweep prices the second *unit*.
    for adverse_move in (.5, 1., 2.):
        market = replace(market_preset("Common"), size_law=((1, .75), (2, .25)),
                         informed_probability=0., informed_by_size=((2, 1.),),
                         informed_move=adverse_move)
        expected_by_clip = []
        for clip in (1, 2):
            gain = 0.
            for filled, move, weight in market.passive_marks(1, clip):
                ledger = fill_attribution(2, filled, 99., 100., 100., move, .1)
                gain += weight * sum(ledger.values())
            expected_by_clip.append(gain)
        check("C", adverse_move, [.25*(1-.1-adverse_move), .4*adverse_move, adverse_move],
              [expected_by_clip[1]-expected_by_clip[0], market.adverse_move_per_fill(2),
               market.adverse_move_per_fill(1, ahead_lots=1)])

    # D. Uniform cancellation can remove the sole lot ahead of our old order.
    for behind in (1, 3, 5):
        old = TaggedQueue(1, 1, behind)
        keep_gain = 0.
        fresh_gain = 0.
        for after, weight in old.cancel_distribution(1):
            keep_gain += weight * after.consume(1)[1] * .6
            replacement = TaggedQueue(after.ahead+after.behind, 1, 0)
            fresh_gain += weight * replacement.consume(1)[1] * .6
        check("D", behind, .6/(1+behind), keep_gain-fresh_gain)

    # E. Integrate a future drift only for the time *after* the trade can take effect.
    flip_rate, drift, delay = .25, .8, .5
    signal = AdditiveKernel(2, [0, 1], [1, 0], [flip_rate]*2, [0., 0.],
                            drift=[-drift, drift])
    for horizon in (.5, 1., 3.):
        expected = (drift*math.exp(-2*flip_rate*delay)
                    * (-math.expm1(-2*flip_rate*horizon))/(2*flip_rate))
        integrated = signal.finite_mean(delay+horizon, initial=1) - signal.finite_mean(delay, initial=1)
        check("E", horizon, expected, integrated)

    # F. A prefunded remote replacement is priced by its executable weighted depth.
    for size in (1, 2, 4):
        hedge = Instruction(-1, "ioc", 99, size)
        fills, _ = match_at_effect(hedge, [(102, 1, False), (101, 2, False), (99, 3, False)])
        primary = fill_attribution(0, size, 100., 100., 100., 0., .1)
        cash = sum(primary.values())
        for tick, lots in fills:
            remote = fill_attribution(size, -lots, tick, 100., 100., 0., .2)
            cash += sum(remote.values())
        expected = 2*min(size, 1) + min(max(size-1, 0), 2) - max(size-3, 0) - .3*size
        check("F", size, expected, cash)

    # G. A contract's signed, clamped settlement is due on the pre-cutoff holding.
    market = replace(market_preset("Common"), capital_mark=100., funding_base=.001,
                     funding_slope=.2, funding_cap=.003)
    for basis, expected in ((-3., .6), (.5, -.4), (2., -.6)):
        settlement = market.funding_cash(2., basis)
        # An IOC one instant after cutoff changes the next position, never this settlement.
        check("G", basis, expected, settlement)

    # H. Correlated unit signs give exactly the desired second moments without a sampler.
    # The hedge consumes a whole lot; compare all feasible short hedge counts on the grid.
    for rho in (.1, .5, .9):
        rates = []
        for hedge_lots in range(4):
            gains, weights = [], []
            for first in (-1, 1):
                for second in (-1, 1):
                    gains.append(5*first-2*hedge_lots*second)
                    weights.append((1+rho*first*second)/4)
            law = AdditiveKernel(1, [0]*4, [0]*4, weights, gains, block_seconds=1.)
            rates.append(law.cumulants(2)[1])
        nearest = int(math.floor(2.5*rho + .5))
        check("H", rho, [nearest, 25+4*nearest**2-20*rho*nearest],
              [int(np.argmin(rates)), min(rates)])

    # I. Incremental reward is paid at the boundary on executed lots, with public dilution.
    reward_market = market_preset("Common")
    lot = reward_market.grid.lot
    pool = 4*lot*reward_market.half_spread
    for scored in (0, 8, 32):
        credits = []
        for earned in (scored, scored+1):
            clock = IncentiveClock(reward_market, True, False)
            if clock.record_maker_fill(0., earned*lot) != 0.:
                raise ArithmeticError("reward settled before the epoch closed")
            credits.append(clock.advance(reward_market.reward_period))
        check("I", scored, 32/((32+scored)*(33+scored)), (credits[1]-credits[0])/pool)

    # J. Nature chooses one law before random assignment of one firm funded slot.
    # The two mutually exclusive choices are a bid serving sellers or an ask serving buyers.
    for bid_gain in (1., 2., 3.):
        ask_gain = 2.
        choose_bid = ask_gain/(bid_gain+ask_gain)
        def both_laws(bid_probability):
            gains = []
            for payoff in ((bid_gain, 0.), (0., ask_gain)):
                law = AdditiveKernel(1, [0, 0], [0, 0], [bid_probability, 1-bid_probability],
                                     payoff, block_seconds=1.)
                gains.append(law.finite_mean(1., initial=0))
            return gains
        at_optimum = both_laws(choose_bid)
        guarantee = bid_gain*ask_gain/(bid_gain+ask_gain)
        check("J", bid_gain, [guarantee, guarantee], at_optimum)
        if min(both_laws(choose_bid-.1)) >= guarantee or min(both_laws(choose_bid+.1)) >= guarantee:
            raise ArithmeticError("shared-law guarantee failed its two-sided optimality check")

    # K. Insufficient total usable depth makes a whole outside customer decline all lots.
    for probability in (.05, .2, .8):
        early, bulk, ordinary = 1., 3.5, .4
        values = []
        for early_lots in (1, 2):
            gains = []
            for arrives in (False, True):
                capacity = 3-early_lots
                # The customer checks its entire B=2 limit before submitting an ordinary IOC.
                # No fee/premium is credited on failed minimum size.
                urgent_lots = 0
                if arrives and capacity >= 2:
                    customer = Instruction(-1, "ioc", 100, 2)
                    fills, _ = match_at_effect(customer, [(100, capacity, False)])
                    urgent_lots = sum(lots for _, lots in fills)
                gains.append(early_lots*early + urgent_lots*bulk + (capacity-urgent_lots)*ordinary)
            law = AdditiveKernel(1, [0, 0], [0, 0], [1-probability, probability],
                                 gains, block_seconds=1.)
            values.append(law.finite_mean(1., initial=0))
        check("K", probability, -(early-ordinary)+2*probability*(bulk-ordinary),
              values[0]-values[1])
    return results


def worked_markdown():
    maker = GaussianBlockMaker()
    kernel = maker.kernel()
    closed = maker.closed()
    mu, var, _, _ = kernel.cumulants()
    exponents = kernel.exponents()
    inv = kernel.inventory_stats()
    channels = kernel.mean_channels()
    lines = ["<!-- worked:begin -->",
             "| Gaussian block maker · illustrative | Shared calculator value |",
             "|---|---:|",
             f"| Spread / fees / markout per second | {channels['spread']:.6g} / {channels['fees']:.6g} / {channels['fair_value_basis']:.6g} |",
             f"| Net edge / variance per second | {mu:.8g} / {var:.8g} |",
             f"| Sharpe per square-root second | {mu/sqrt(var):.10g} |",
             "| Signed skew time / kurtosis time | 0 s / 0 s |",
             f"| Loss exponent / capital-breach exponent | {exponents['loss_rate']:.8g} per second / {exponents['drawdown_rate']:.10g} per currency unit |",
             f"| RMS / position bound / relaxation | {float(inv['rms']):.8g} shares / {float(inv['bound']):.8g} shares / {inv['relaxation_seconds']:.8g} s |",
             f"| Beta from positive inventory, decision and relaxation horizons | {closed['beta_fixed'][0]:.9g} / {closed['beta_fixed'][1]:.10g} shares |",
             "| Stationary beta / gamma at both horizons | 0 / 0 |",
             f"| Capital / size elasticity / capacity | {maker.capital:.8g} currency / {closed['elasticity']['size']:.8g} / {closed['breaks']['size_marginal']:.8g} shares |"]
    fields = ("vol","toxicity","flow","fees","interval")
    elasticities = ", ".join(f"{closed['elasticity'][k]:.8g}" for k in fields)
    breaks = ", ".join(f"{closed['breaks'][k]:.8g}" for k in fields)
    lines.extend([f"| Elasticities (volatility, toxicity, flow, fee, interval) | {elasticities} |",
                  f"| Breaks in their respective physical units | {breaks} |",
                  "| Timing and cost | min · constant decision work and storage |",
                  "", "| Illustrative ROI | Mean | SD | Skew | Excess | Strict loss | Q01 | Q05 | Q50 | Q95 | Q99 | Worst-5% mean |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for days, r in roi_profile(kernel,maker.capital,initial=1).items():
        closed_roi = maker.exact_roi(86400*days)
        np.testing.assert_allclose(list(r["quantiles"].values()),closed_roi["quantiles"],rtol=1e-10)
        np.testing.assert_allclose(r["loss_probability"],closed_roi["loss"],rtol=1e-10)
        np.testing.assert_allclose(r["es05"],closed_roi["es05"],rtol=1e-10)
        np.testing.assert_allclose([r["skew"],r["excess_kurtosis"]],[0.,0.],atol=1e-10)
        numbers = (r["mean"],r["sd"],0.,0.,r["loss_probability"],*r["quantiles"].values(),r["es05"])
        lines.append(f"| {days} day"+("s" if days>1 else "")+" | "+" | ".join(f"{n:.8g}" for n in numbers)+" |")
    return "\n".join([*lines, "<!-- worked:end -->"])


def verify_constant_cash():
    """A fixed payment per block and the same payment at random times differ."""
    for gain in (.000875, .025875, -.03125):
        block = AdditiveKernel(1, [0,0], [0,0], [.25,.75], [gain,gain],
                               price_move=[-1.,2.], block_seconds=120.)
        np.testing.assert_array_equal(block.cumulants(), [gain/120., 0., 0., 0.])
        for t in (60., 120., 86400., 2592000.):
            result = finite_moments(block, t)
            np.testing.assert_array_equal(result["cumulants"], [int(t//120)*gain, 0., 0., 0.])
            if any(value for (i,_),value in result["central"].items() if i):
                raise ArithmeticError("a fixed payment acquired a spurious mixed central moment")
        poisson = AdditiveKernel(1, [0], [0], [1/120], [gain])
        np.testing.assert_allclose(poisson.cumulants(), [gain**k/120 for k in range(1,5)],
                                   rtol=1.e-12, atol=0.)

    # In binary arithmetic rounding the accrual first would set all
    # three completed payments to zero. A partial step earns no payment.
    for drift, payment, cash in ((-.1,6.,-3*2.**-53),(.1,-6.,3*2.**-53),(-.125,7.5,0.)):
        k = AdditiveKernel(1, [0], [0], [1.], [[payment,0.]], drift=[[drift,0.]],
                           labels=("carry","fee"), inventory=[0.], block_seconds=60.)
        cycle = PeriodicKernel({"minute": k}, [("minute", 1)])
        np.testing.assert_equal(k.mean_channels()["carry"], cash/60)
        np.testing.assert_equal(k.exponents()["loss_rate"], 0. if cash < 0 else np.inf)
        for clock, evaluate in ((k, roi_horizon), (cycle, periodic_roi)):
            np.testing.assert_equal(clock.finite(60.,2.**50,log=True), 2.**50*cash)
            for t in (60., 65., 86400., 2592000.):
                target = int(t//60)*cash + (t%60)*drift
                roi = evaluate(clock,t,1.)
                np.testing.assert_equal(roi["loss_probability"], float(target < 0))
                np.testing.assert_equal(roi["mean"], target)
        np.testing.assert_equal(simulate_paths(k,60.,8).wealth, np.full(8,cash))
    # A paid one-lot pair and four misses lose a fraction of a tick-lot.
    # The only other strict loss at five pairs is five misses.
    fee = Fraction(15/76)
    a = Fraction(15, 4)
    pair = AdditiveKernel(1, [0]*3, [0]*3, [Fraction(1,4)]*2 + [Fraction(1,2)],
                          [a-3*fee, 2*a-3*fee, -4*fee], block_seconds=2.)
    np.testing.assert_equal(roi_horizon(pair, 10., 1.)["loss_probability"], 7/64)
    draws = simulate_paths(pair, 10., 256, seed=2460).wealth
    if not np.any(draws == float(a-19*fee)) or np.any(draws == 0):
        raise ArithmeticError("multi-block simulation lost the signed paid balance")
    prefix = AdditiveKernel(2, [0,1], [1,1], [1.,1.], [6.,0.], drift=[-.1,0.],
                            block_seconds=60., inventory=[0.,1.])
    result = policy_profile(prefix,60.,1.)
    np.testing.assert_equal(result["roi"][1]["loss_probability"], 1.)
    np.testing.assert_equal(result["tails"]["loss_rate"], None)


def verify_periodic_cumulants():
    """A small fourth cumulant must survive a full repeated cycle."""
    # Splitting the zero outcome exercises rounding when many marks are pooled.
    states = np.zeros(88, dtype=int)
    for p in (.333334, .333335, .333336):
        step = AdditiveKernel(1, states, states, [p/2, p/2] + [(1-p)/86]*86,
                              [1., -1.] + [0.]*86, inventory=(0.,), block_seconds=1.)
        law = PeriodicKernel({"payment": step}, [("payment", 900)])
        expected = [0., p, 0., p*(1-3*p)]
        np.testing.assert_allclose(law.operating_statistics(0)["cumulants"], expected,
                                   rtol=1.e-6, atol=0.)


def verify_periodic_support():
    """A rare route can change the closed class or the maximum position."""
    def step(src, dst, probabilities):
        return AdditiveKernel(3, src, dst, probabilities, np.zeros(len(src)),
                              inventory=(0., 1., 2.), block_seconds=1.)
    opening = step([0, 1, 2], [1, 1, 2], [1., 1., 1.])
    hold = step([0, 1, 1, 2], [0, 0, 1, 2], [1., .5, .5, 1.])
    move = step([0, 1, 2], [0, 2, 2], [1., 1., 1.])
    reset = step([0, 1, 2], [0, 0, 0], [1., 1., 1.])
    for steps in (900, 1100):
        laws = dict(opening=opening, hold=hold, move=move)
        runs = [("opening", 1), ("hold", steps), ("move", 1)]
        law = PeriodicKernel(laws, runs)
        log_mass = law.finite(steps+2, terminal=(0., 0., 1.), log=True)
        np.testing.assert_allclose(log_mass, -steps*math.log(2.), rtol=1.e-12, atol=0.)
        flat = PeriodicKernel(dict(laws, reset=reset), runs + [("reset", 1)])
        if steps == 900:
            with np.testing.assert_raises_regex(ValueError, "cyclic transient"):
                law.operating_statistics(0)
            np.testing.assert_equal(flat.operating_statistics(0)["inventory"]["bound"], 2.)
        else:
            for case in (law, flat):
                with np.testing.assert_raises_regex(FloatingPointError, "lost a reachable"):
                    case.operating_statistics(0)
            # From state 2 the disappearing path is inaccessible.
            np.testing.assert_equal(law.operating_statistics(2)["inventory"]["bound"], 2.)


def verify_roi_resolution():
    """Refinement must reconcile strict loss with a negative fifth percentile."""
    step = AdditiveKernel(1, [0, 0], [0, 0], [.055, .945], [-.1, 1.], block_seconds=1.)
    law = PeriodicKernel({"step": step}, [("step", 1)])
    exact = periodic_roi(law, 1., 1.)
    for bins in (256, 4096):
        result = periodic_roi(law, 1., 1., max_enumeration_ops=0, max_fourier_bins=bins)
        bounds = result["diagnostics"]
        for interval, target in ((bounds["strict_loss_bounds"], exact["loss_probability"]),
                                 (bounds["quantile_bounds_roi"][.05], exact["quantiles"][.05])):
            if not interval[0] <= target <= interval[1]:
                raise ArithmeticError("inversion interval misses exact cash law")
        if bins == 256:
            with np.testing.assert_raises_regex(ArithmeticError, "strict loss"):
                roi_cell(result)
        else:
            roi_cell(result)


def verify_periodic_cash():
    """Check phase-specific conditional cash on real four-book synthetic paths."""
    env = market_preset("Common")
    d = env.decision
    epoch = round(env.reward_period/d)
    funding = round(env.funding_period/d)
    if funding < epoch or funding % epoch or epoch < 8:
        raise ValueError("this verification fixture needs aligned incentive and funding clocks")
    cost = env.message_cost("new")
    flip = sign_transition_probability(env.stress_switch_rate, d)
    probs = [1-flip, flip, flip, 1-flip]
    sources, targets = [0, 0, 1, 1], [0, 1, 0, 1]
    laws = {sign: AdditiveKernel(2, sources, targets, probs,
                    [-cost if 2*i-1 == sign else 0. for i in sources],
                    labels=("messages",), block_seconds=d, endpoint_only=True)
            for sign in (-1, 0, 1)}
    # First decision with an available public image is at t=d. Each complete
    # ordinary epoch ends with a negative-sign action; the funding one reverses it.
    minute = [(1, 3), (-1, 3), (0, epoch-7), (-1, 1)]
    schedule = minute*(funding//epoch-1) + minute[:-1] + [(1, 1)]
    begin, finish = (funding-1)*d, (funding+7)*d
    kernel = PeriodicKernel(laws, schedule, start_step=funding-2)
    tilts = np.array([-.16, -.08, .08, .16])/cost

    def replicate(seed):
        window_sign = None
        window_sends = 0
        financed = {}
        def observe(t, sample):
            financed[t] = (sample["gain"], sample["channels"]["messages"])

        def policy(view, market, mode):
            nonlocal window_sign, window_sends
            book = view.books.get("P1")
            if book is None:
                return ()
            n = round(view.time/d)
            sign = book.image.stress
            if view.time == begin:
                window_sign = sign
            if not math.isclose(book.image.source, view.time-market.observation_delay, abs_tol=1e-12):
                raise ArithmeticError("fixture has a different observation clock")
            at = n % epoch
            positive = n % funding == 0 or 1 <= at <= 3
            negative = not positive and (at == 0 or 4 <= at <= 6)
            if (sign == 1 and positive) or (sign == -1 and negative):
                window_sends += int(view.time >= begin)
                return (RoutedIntent("P1", QuoteIntent(-1, 2*market.capital_mark,
                                                        market.grid.lot, reduce_only=True)),)
            return ()

        run = portfolio_path(env, "maker", policy, finish, seed, books=("A1", "A2", "B1", "P1"),
                             funded_books=("P1",), observed_books=("P1",), book_law="fifo",
                             evaluator=observe, sample_interval=begin, sample_fields=("gain", "channels"))
        delta = np.subtract(financed[finish], financed[begin])
        np.testing.assert_allclose(delta, -cost*window_sends, rtol=1e-10, atol=1e-12)
        if run["funded_inventory"]["P1"] != 0 or window_sign not in (-1, 1):
            raise ArithmeticError("unexpected inventory change or missing fixed-start observation")
        return window_sign, delta[0], run["events"]

    for seed, paths in ((370000, 48), (370048, 192)):
        rows = [replicate(s) for s in range(seed, seed+paths)]
        results = [projected_holdout(kernel, finish-begin, int(s > 0), tilts,
                                     [gain for sign, gain, _ in rows if s == sign]) for s in (-1, 1)]
        worst = [max(abs(c.signed_errors) for c in entry["checks"]) for entry in results]
        print(f"Periodic funding boundary: {paths} independent paths, seed {seed}, "
              f"{sum(r[2] for r in rows)} events, fixed-sign sample sizes "
              f"{[entry['paths'] for entry in results]}, max |z| {worst}")
        if all(entry["passed"] for entry in results):
            return
    raise ArithmeticError("fixed-start physical cash comparison missed three SE on the retry")


def calculator_main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation",choices=("verify","worked","presets","catalogue","periodic"))
    actions = cli.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true", help="replace the catalogue comparison table")
    actions.add_argument("--check", action="store_true", help="check that the catalogue comparison table reproduces")
    args = cli.parse_args()
    if args.operation == "catalogue":
        path = Path(__file__).resolve().parents[1] / "catalogue.md"
        source = path.read_text(encoding="utf-8")
        table = catalogue_block(path)
        if args.write or args.check:
            if not replace_profile_block(path, table, check_only=args.check, name="comparison",
                                         expected_source=source):
                raise SystemExit("catalogue comparison differs from the common profiles")
        else:
            print(table)
        return
    if args.write or args.check:
        cli.error("--write and --check apply to the catalogue operation")
    if args.operation == "periodic":
        verify_periodic_cash()
        return
    if args.operation == "presets":
        for name in PRESET_ROWS:
            print(name, market_preset(name).regimes())
        return
    if args.operation == "worked":
        print(worked_markdown())
        return
    values, derivatives, acceptance_sim = verify_acceptance()
    worked_sim = validate_worked()
    verify_observation_clock()
    verify_service_clock()
    verify_policy_execution()
    verify_constant_cash()
    verify_periodic_cumulants()
    verify_periodic_support()
    verify_roi_resolution()
    class_results = verify_class_examples()
    settings = sum(len(rows) for rows in class_results.values())
    print(f"Class examples: {len(class_results)} classes, {settings} closed-form checks passed.")
    print("Seven-state c1–c4, loss, breach, RMS and relaxation:",
          " ".join(f"{value:.10g}" for value in values))
    error = max(np.max(abs(row/values[:4]-1)) for row in derivatives)
    print(f"Largest relative cumulant discrepancy at two contour radii: {error:.3g}")
    for name, audit in (("Seven-state",acceptance_sim),("Worked",worked_sim)):
        for attempt in audit["attempts"]:
            checks = attempt["checks"]
            print(f"{name}: {len(checks)} comparisons, seed {attempt['seed']}, "
                  f"{attempt['paths']} paths, max |z| "
                  f"{max(abs(c.signed_errors) for c in checks):.6g}")
    print("Gaussian worked solution: three parameter points passed.")
    print("Reduced batch: all three mode policies matched direct cash and inventory in both reflected books at three parameter points.")


if __name__ == "__main__":
    calculator_main()
