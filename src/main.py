import time
from datetime import date
from decimal import Decimal
import numpy as np
from src.models import BondSpec, DayCountConvention
from src.pricing import full_valuation


def run_benchmark(n_instruments: int = 5000) -> None:
    bond = BondSpec(
        isin="INE001A07SO0",
        face_value=Decimal("1000.00"),
        coupon_rate=Decimal("0.0825"),
        frequency=2,
        issue_date=date(2024, 1, 15),
        maturity_date=date(2034, 1, 15),
        day_count=DayCountConvention.ACT_ACT,
    )
    settlement = date(2026, 6, 15)
    yields = np.linspace(0.05, 0.12, n_instruments)

    latencies_us = []
    start_total = time.perf_counter()
    for y in yields:
        t0 = time.perf_counter()
        _ = full_valuation(bond, settlement, float(y))
        latencies_us.append((time.perf_counter() - t0) * 1e6)
    elapsed = time.perf_counter() - start_total

    arr = np.array(latencies_us)
    print(f"=== Yubi High-Precision Bond Pricing Benchmark ({n_instruments} valuations) ===")
    print(f"Total Wall Time : {elapsed:.4f}s | Throughput: {n_instruments / elapsed:,.0f} bonds/sec")
    print(f"Latency P50     : {np.percentile(arr, 50):.2f} us")
    print(f"Latency P95     : {np.percentile(arr, 95):.2f} us")
    print(f"Latency P99     : {np.percentile(arr, 99):.2f} us")


if __name__ == "__main__":
    run_benchmark(5000)