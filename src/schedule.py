from datetime import date, timedelta
from decimal import Decimal
from typing import List, Set
from src.day_count import year_fraction
from src.models import BondSpec, BusinessDayConvention, CashFlow


def _add_months(dt: date, months: int) -> date:
    month = dt.month - 1 + months
    year = dt.year + month // 12
    month = month % 12 + 1
    last_day = [31, 29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28,
                31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    return date(year, month, min(dt.day, last_day))


def adjust_business_day(dt: date, bdc: BusinessDayConvention, holidays: Set[date]) -> date:
    if bdc == BusinessDayConvention.UNADJUSTED:
        return dt

    def is_business_day(d: date) -> bool:
        return d.weekday() < 5 and d not in holidays

    curr = dt
    while not is_business_day(curr):
        curr += timedelta(days=1)

    if bdc == BusinessDayConvention.MODIFIED_FOLLOWING and curr.month != dt.month:
        curr = dt
        while not is_business_day(curr):
            curr -= timedelta(days=1)
    return curr


def generate_schedule(bond: BondSpec, holidays: Set[date] | None = None) -> List[CashFlow]:
    if bond.maturity_date <= bond.issue_date:
        raise ValueError("Maturity date must be strictly after issue date")
    if bond.frequency not in (1, 2, 4, 12):
        raise ValueError("Frequency must be 1, 2, 4, or 12")

    holidays = holidays or set()
    step_months = 12 // bond.frequency

    # Backward generation from maturity to handle front stubs cleanly
    unadjusted_dates = [bond.maturity_date]
    k = 1
    while True:
        prev_dt = _add_months(bond.maturity_date, -k * step_months)
        if bond.first_coupon_date and prev_dt <= bond.first_coupon_date:
            unadjusted_dates.append(bond.first_coupon_date)
            unadjusted_dates.append(bond.issue_date)
            break
        if prev_dt <= bond.issue_date:
            unadjusted_dates.append(bond.issue_date)
            break
        unadjusted_dates.append(prev_dt)
        k += 1

    unadjusted_dates = sorted(list(set(unadjusted_dates)))
    cash_flows: List[CashFlow] = []

    for i in range(1, len(unadjusted_dates)):
        accrual_start = unadjusted_dates[i - 1]
        accrual_end = unadjusted_dates[i]
        pay_date = adjust_business_day(accrual_end, bond.bdc, holidays)
        yf = year_fraction(accrual_start, accrual_end, bond.day_count, bond.frequency)
        coupon = (bond.face_value * bond.coupon_rate * yf).quantize(Decimal("0.00000001"))
        principal = bond.face_value if i == len(unadjusted_dates) - 1 else Decimal("0")

        cash_flows.append(
            CashFlow(
                payment_date=pay_date,
                accrual_start=accrual_start,
                accrual_end=accrual_end,
                coupon_amount=coupon,
                principal_amount=principal,
                year_fraction=yf,
            )
        )
    return cash_flows