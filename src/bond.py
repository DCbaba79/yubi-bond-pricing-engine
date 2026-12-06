from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, getcontext, ROUND_HALF_UP
from typing import Iterable

getcontext().prec = 28

ZERO = Decimal("0")
ONE = Decimal("1")


@dataclass(frozen=True)
class Bond:
    face_value: Decimal
    annual_coupon_rate: Decimal
    coupon_frequency: int
    maturity_date: date

    def __post_init__(self) -> None:
        if self.face_value <= ZERO:
            raise ValueError("face_value must be positive")
        if not 1 <= self.coupon_frequency <= 12:
            raise ValueError("coupon_frequency must be between 1 and 12")
        if not ZERO <= self.annual_coupon_rate <= ONE:
            raise ValueError("annual_coupon_rate must be between 0 and 1")


@dataclass(frozen=True)
class CashFlow:
    date: date
    amount: Decimal


@dataclass(frozen=True)
class PricingResult:
    clean_price: Decimal
    dirty_price: Decimal
    accrued_interest: Decimal
    yield_to_maturity: Decimal
    macaulay_duration: Decimal
    modified_duration: Decimal
    price_elasticity_of_yield: Decimal


def d(value: str | int | float | Decimal) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def shift_months(anchor: date, months: int) -> date:
    total = anchor.year * 12 + anchor.month - 1 + months
    year, month_zero = divmod(total, 12)
    month = month_zero + 1
    import calendar
    day = min(anchor.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def coupon_dates(bond: Bond, settlement_date: date) -> list[date]:
    months = 12 // bond.coupon_frequency
    if 12 % bond.coupon_frequency:
        raise ValueError("coupon_frequency must divide 12")

    maturity_index = bond.maturity_date.year * 12 + bond.maturity_date.month - 1
    settlement_index = settlement_date.year * 12 + settlement_date.month - 1
    dates: list[date] = []
    step = 0
    import calendar

    while maturity_index - step * months >= settlement_index:
        month_index = maturity_index - step * months
        year, month_zero = divmod(month_index, 12)
        month = month_zero + 1
        day = min(bond.maturity_date.day, calendar.monthrange(year, month)[1])
        coupon_date = date(year, month, day)
        if coupon_date > settlement_date:
            dates.append(coupon_date)
        step += 1
    return list(reversed(dates))


def cash_flow_schedule(
    bond: Bond,
    settlement_date: date,
    day_count: str = "30/360",
) -> list[CashFlow]:
    del day_count
    if settlement_date >= bond.maturity_date:
        return []

    coupon = bond.face_value * bond.annual_coupon_rate / d(bond.coupon_frequency)
    flows: list[CashFlow] = []
    for payment_date in coupon_dates(bond, settlement_date):
        amount = coupon
        if payment_date == bond.maturity_date:
            amount += bond.face_value
        flows.append(CashFlow(payment_date, amount))
    return flows


def year_fraction(start: date, end: date, convention: str) -> Decimal:
    if end < start:
        raise ValueError("end date cannot precede start date")
    if convention == "ACT/365":
        return d((end - start).days) / d(365)
    if convention == "ACT/360":
        return d((end - start).days) / d(360)
    if convention == "30/360":
        d1, d2 = min(start.day, 30), min(end.day, 30)
        days = (end.year - start.year) * 360 + (end.month - start.month) * 30 + d2 - d1
        return d(days) / d(360)
    raise ValueError(f"unsupported day_count convention: {convention}")


def accrued_interest(
    bond: Bond,
    settlement_date: date,
    day_count: str = "30/360",
) -> Decimal:
    future = coupon_dates(bond, settlement_date)
    if not future:
        return ZERO

    next_coupon = future[0]
    months = 12 // bond.coupon_frequency
    period_start = shift_months(next_coupon, -months)
    coupon = bond.face_value * bond.annual_coupon_rate / d(bond.coupon_frequency)

    elapsed = year_fraction(period_start, settlement_date, day_count)
    period = year_fraction(period_start, next_coupon, day_count)
    if period <= ZERO:
        return ZERO
    return coupon * elapsed / period


def clean_to_dirty(clean_price: Decimal, accrued: Decimal, face_value: Decimal) -> Decimal:
    if face_value <= ZERO:
        raise ValueError("face_value must be positive")
    return clean_price / d(100) * face_value + accrued


def stub_period_fraction(
    bond: Bond,
    settlement_date: date,
    day_count: str,
) -> Decimal:
    if settlement_date >= bond.maturity_date:
        return ONE

    future = coupon_dates(bond, settlement_date)
    if not future:
        return ONE

    next_coupon = future[0]
    months = 12 // bond.coupon_frequency
    period_start = shift_months(next_coupon, -months)
    elapsed = year_fraction(period_start, settlement_date, day_count)
    period = year_fraction(period_start, next_coupon, day_count)
    if period <= ZERO:
        return ONE
    return ONE - elapsed / period


def price_from_yield(
    bond: Bond,
    settlement_date: date,
    yield_to_maturity: Decimal,
    day_count: str = "30/360",
) -> PricingResult:
    if yield_to_maturity < ZERO:
        raise ValueError("yield_to_maturity cannot be negative")
    if settlement_date >= bond.maturity_date:
        raise ValueError("settlement_date must precede maturity_date")

    flows = cash_flow_schedule(bond, settlement_date, day_count)
    if not flows:
        return PricingResult(ZERO, ZERO, ZERO, yield_to_maturity, ZERO, ZERO, ZERO)

    coupon = bond.face_value * bond.annual_coupon_rate / d(bond.coupon_frequency)
    periods_per_year = d(bond.coupon_frequency)
    periodic_yield = yield_to_maturity / periods_per_year
    stub = stub_period_fraction(bond, settlement_date, day_count)

    present_values: list[Decimal] = []
    weights: list[Decimal] = []
    dirty = ZERO
    for index, flow in enumerate(flows):
        if flow.date == bond.maturity_date:
            amount = coupon + bond.face_value
        else:
            amount = coupon
        period_number = stub + d(index)
        discount = (ONE + periodic_yield) ** period_number
        pv = amount / discount
        present_values.append(pv)
        weights.append(period_number * pv)
        dirty += pv

    clean = dirty - accrued_interest(bond, settlement_date, day_count)
    macaulay_periods = sum(weights, ZERO) / dirty
    macaulay_years = macaulay_periods / periods_per_year
    modified = macaulay_years / (ONE + periodic_yield)
    elasticity = -modified
    clean = (clean / bond.face_value * d(100)).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
    dirty = dirty.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
    accrued = accrued_interest(bond, settlement_date, day_count).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)

    return PricingResult(
        clean_price=clean,
        dirty_price=dirty,
        accrued_interest=accrued,
        yield_to_maturity=yield_to_maturity,
        macaulay_duration=macaulay_years.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP),
        modified_duration=modified.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP),
        price_elasticity_of_yield=elasticity.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP),
    )


def yield_to_maturity(
    bond: Bond,
    settlement_date: date,
    clean_market_price: Decimal,
    day_count: str = "30/360",
) -> Decimal:
    market = d(clean_market_price)
    if market <= ZERO:
        raise ValueError("clean_market_price must be positive")
    if settlement_date >= bond.maturity_date:
        raise ValueError("settlement_date must precede maturity_date")

    target_dirty = market / d(100) * bond.face_value + accrued_interest(bond, settlement_date, day_count)
    stub = stub_period_fraction(bond, settlement_date, day_count)

    def dirty_value(yield_value: Decimal) -> Decimal:
        coupon = bond.face_value * bond.annual_coupon_rate / d(bond.coupon_frequency)
        periodic_yield = yield_value / d(bond.coupon_frequency)
        value = ZERO
        for index, flow in enumerate(cash_flow_schedule(bond, settlement_date, day_count)):
            amount = coupon + bond.face_value if flow.date == bond.maturity_date else coupon
            period_number = stub + d(index)
            value += amount / ((ONE + periodic_yield) ** period_number)
        return value

    low, high = ZERO, d("0.01")
    if dirty_value(low) < target_dirty:
        raise ValueError("clean_market_price is above the zero-yield maximum")

    for _ in range(18):
        if dirty_value(high) <= target_dirty:
            break
        high *= d("2")
    else:
        raise ValueError("could not bracket a yield solution")

    for _ in range(160):
        mid = (low + high) / d(2)
        if dirty_value(mid) > target_dirty:
            low = mid
        else:
            high = mid
        if abs(high - low) < Decimal("1e-12"):
            break
    return ((low + high) / d(2)).quantize(Decimal("0.0000000001"), rounding=ROUND_HALF_UP)
