from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import List, Optional


class DayCountConvention(str, Enum):
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    THIRTY_360 = "30/360"
    ACT_ACT = "ACT/ACT"


class BusinessDayConvention(str, Enum):
    FOLLOWING = "FOLLOWING"
    MODIFIED_FOLLOWING = "MODIFIED_FOLLOWING"
    UNADJUSTED = "UNADJUSTED"


@dataclass(frozen=True)
class BondSpec:
    isin: str
    face_value: Decimal
    coupon_rate: Decimal          # Annualized decimal, e.g., Decimal("0.075") for 7.5%
    frequency: int                # Payments per year: 1, 2, 4, 12
    issue_date: date
    maturity_date: date
    day_count: DayCountConvention
    bdc: BusinessDayConvention = BusinessDayConvention.MODIFIED_FOLLOWING
    first_coupon_date: Optional[date] = None  # Supports irregular front stubs


@dataclass(frozen=True)
class CashFlow:
    payment_date: date
    accrual_start: date
    accrual_end: date
    coupon_amount: Decimal
    principal_amount: Decimal
    year_fraction: Decimal


@dataclass(frozen=True)
class PricingResult:
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    ytm: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float
    price_elasticity_of_demand: float  # % change in quantity demanded per 1% change in price