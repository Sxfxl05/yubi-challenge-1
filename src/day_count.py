import calendar
from datetime import date
from decimal import Decimal, getcontext
from src.models import DayCountConvention

getcontext().prec = 28


def year_fraction(start: date, end: date, convention: DayCountConvention, frequency: int = 2) -> Decimal:
    if end < start:
        raise ValueError(f"End date {end} precedes start date {start}")
    if end == start:
        return Decimal("0")

    days = Decimal((end - start).days)

    if convention == DayCountConvention.ACT_360:
        return days / Decimal("360")

    if convention == DayCountConvention.ACT_365F:
        return days / Decimal("365")

    if convention == DayCountConvention.THIRTY_360:
        d1 = min(start.day, 30)
        d2 = 30 if (end.day == 31 and d1 == 30) else end.day
        num = Decimal(360 * (end.year - start.year) + 30 * (end.month - start.month) + (d2 - d1))
        return num / Decimal("360")

    if convention == DayCountConvention.ACT_ACT:
        # ICMA period-based ACT/ACT approximation for regular & stub periods
        days_in_year = Decimal("366") if calendar.isleap(end.year) else Decimal("365")
        return days / days_in_year

    raise ValueError(f"Unsupported day count convention: {convention}")