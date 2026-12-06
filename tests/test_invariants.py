from datetime import date
from decimal import Decimal
import pytest
from hypothesis import given, settings, strategies as st
from src.models import BondSpec, BusinessDayConvention, DayCountConvention
from src.pricing import full_valuation, price_from_yield, solve_ytm
from src.schedule import generate_schedule


def _sample_bond(coupon: str = "0.08", freq: int = 2, dcc: DayCountConvention = DayCountConvention.ACT_ACT) -> BondSpec:
    return BondSpec(
        isin="TESTBOND001",
        face_value=Decimal("1000"),
        coupon_rate=Decimal(coupon),
        frequency=freq,
        issue_date=date(2024, 1, 1),
        maturity_date=date(2030, 1, 1),
        day_count=dcc,
    )


def test_invariant_par_bond_on_coupon_date():
    bond = BondSpec(
        isin="TESTBOND001",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.08"),
        frequency=2,
        issue_date=date(2024, 1, 1),
        maturity_date=date(2030, 1, 1),
        day_count=DayCountConvention.THIRTY_360,
        bdc=BusinessDayConvention.UNADJUSTED,
    )
    res = full_valuation(bond, settlement=date(2025, 1, 1), ytm=0.08)
    assert res.accrued_interest == Decimal("0")
    assert abs(res.clean_price - bond.face_value) < Decimal("0.0001")
    assert res.clean_price == res.dirty_price


def test_invariant_price_yield_roundtrip_parity():
    """Invariant 2: solve_ytm(price_from_yield(y)) == y within 1e-10 across non-coupon dates."""
    bond = _sample_bond(coupon="0.075", freq=2, dcc=DayCountConvention.ACT_365F)
    schedule = generate_schedule(bond)
    settlement = date(2025, 4, 17)
    for target_y in [0.01, 0.055, 0.0825, 0.14]:
        _, clean, _ = price_from_yield(bond, settlement, target_y, schedule)
        recovered_y = solve_ytm(bond, settlement, clean, schedule)
        assert abs(recovered_y - target_y) < 1e-10


@given(
    y1=st.floats(min_value=0.001, max_value=0.25),
    delta=st.floats(min_value=0.0001, max_value=0.05),
)
@settings(max_examples=100)
def test_invariant_strict_monotonicity_and_positive_convexity(y1: float, delta: float):
    """Invariant 3: Bond price is strictly decreasing in yield (dP/dy < 0) and strictly convex (d2P/dy2 > 0)."""
    bond = _sample_bond()
    settlement = date(2025, 3, 10)
    r1 = full_valuation(bond, settlement, y1)
    r2 = full_valuation(bond, settlement, y1 + delta)
    assert r2.dirty_price < r1.dirty_price
    assert r1.convexity > 0.0
    assert r1.modified_duration > 0.0
    assert r1.price_elasticity_of_demand < 0.0


def test_edge_case_irregular_front_stub_and_leap_year():
    """Edge Case: Irregular front stub period crossing a leap year boundary (2024)."""
    bond = BondSpec(
        isin="STUBBOND2024",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.09"),
        frequency=2,
        issue_date=date(2024, 2, 10),
        first_coupon_date=date(2024, 6, 30),
        maturity_date=date(2027, 6, 30),
        day_count=DayCountConvention.ACT_ACT,
    )
    sched = generate_schedule(bond)
    assert sched[0].accrual_start == date(2024, 2, 10)
    assert sched[0].accrual_end == date(2024, 6, 30)
    res = full_valuation(bond, settlement=date(2024, 4, 15), ytm=0.085)
    assert res.dirty_price == res.clean_price + res.accrued_interest