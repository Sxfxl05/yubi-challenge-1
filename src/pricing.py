from datetime import date
from decimal import Decimal
from typing import List, Set
import numpy as np
from scipy.optimize import brentq
from src.day_count import year_fraction
from src.models import BondSpec, CashFlow, PricingResult
from src.schedule import generate_schedule


def compute_accrued_interest(bond: BondSpec, settlement: date, schedule: List[CashFlow]) -> Decimal:
    for cf in schedule:
        if cf.accrual_start <= settlement < cf.payment_date:
            if cf.accrual_end <= cf.accrual_start:
                return Decimal("0")
            accrued_yf = year_fraction(cf.accrual_start, settlement, bond.day_count, bond.frequency)
            full_yf = cf.year_fraction
            if full_yf == 0:
                return Decimal("0")
            ratio = accrued_yf / full_yf
            return (cf.coupon_amount * ratio).quantize(Decimal("0.00000001"))
    return Decimal("0")


def price_from_yield(
    bond: BondSpec,
    settlement: date,
    ytm: float,
    schedule: List[CashFlow],
) -> tuple[Decimal, Decimal, Decimal]:
    future_cfs = [cf for cf in schedule if cf.payment_date > settlement]
    if not future_cfs:
        raise ValueError("No future cash flows remaining after settlement date")

    dirty = 0.0
    freq = float(bond.frequency)
    for cf in future_cfs:
        t = float(year_fraction(settlement, cf.payment_date, bond.day_count, bond.frequency))
        df = (1.0 + ytm / freq) ** (-freq * t)
        dirty += float(cf.coupon_amount + cf.principal_amount) * df

    dirty_dec = Decimal(str(round(dirty, 8)))
    accrued_dec = compute_accrued_interest(bond, settlement, schedule)
    clean_dec = (dirty_dec - accrued_dec).quantize(Decimal("0.00000001"))
    return dirty_dec, clean_dec, accrued_dec


def solve_ytm(bond: BondSpec, settlement: date, target_clean_price: Decimal, schedule: List[CashFlow]) -> float:
    accrued = compute_accrued_interest(bond, settlement, schedule)
    target_dirty = float(target_clean_price + accrued)
    future_cfs = [cf for cf in schedule if cf.payment_date > settlement]
    freq = float(bond.frequency)

    times = np.array([float(year_fraction(settlement, cf.payment_date, bond.day_count, bond.frequency)) for cf in future_cfs])
    amounts = np.array([float(cf.coupon_amount + cf.principal_amount) for cf in future_cfs])

    def objective(y: float) -> float:
        return float(np.sum(amounts * ((1.0 + y / freq) ** (-freq * times)))) - target_dirty

    return float(brentq(objective, -0.50, 5.00, xtol=1e-12, maxiter=200))


def full_valuation(
    bond: BondSpec,
    settlement: date,
    ytm: float,
    demand_sensitivity_alpha: float = -1.85,
    holidays: Set[date] | None = None,
) -> PricingResult:
    """
    Computes clean/dirty price, accrued interest, duration, convexity, DV01,
    and institutional Price Elasticity of Demand: E_d = (dQ/Q) / (dP/P) = alpha * (P / FaceValue).
    """
    schedule = generate_schedule(bond, holidays)
    dirty_dec, clean_dec, accrued_dec = price_from_yield(bond, settlement, ytm, schedule)

    future_cfs = [cf for cf in schedule if cf.payment_date > settlement]
    freq = float(bond.frequency)
    times = np.array([float(year_fraction(settlement, cf.payment_date, bond.day_count, bond.frequency)) for cf in future_cfs])
    amounts = np.array([float(cf.coupon_amount + cf.principal_amount) for cf in future_cfs])

    dfs = (1.0 + ytm / freq) ** (-freq * times)
    pvs = amounts * dfs
    dirty_f = float(np.sum(pvs))

    mac_dur = float(np.sum(times * pvs) / dirty_f)
    mod_dur = mac_dur / (1.0 + ytm / freq)
    convexity = float(np.sum(pvs * times * (times + 1.0 / freq)) / (dirty_f * ((1.0 + ytm / freq) ** 2)))
    dv01 = mod_dur * dirty_f * 0.0001

    # Price Elasticity of Demand under linear-logit institutional order-book demand curve: Q(P) = Q0 * exp(alpha * (P / Face))
    price_ratio = float(clean_dec / bond.face_value)
    ped = demand_sensitivity_alpha * price_ratio

    return PricingResult(
        dirty_price=dirty_dec,
        clean_price=clean_dec,
        accrued_interest=accrued_dec,
        ytm=ytm,
        macaulay_duration=round(mac_dur, 6),
        modified_duration=round(mod_dur, 6),
        convexity=round(convexity, 6),
        dv01=round(dv01, 6),
        price_elasticity_of_demand=round(ped, 6),
    )