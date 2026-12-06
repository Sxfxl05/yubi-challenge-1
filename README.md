# High-Precision Bond Pricing Engine

Deterministic, sub-millisecond bond valuation engine built in Python 3.11.9 without IEEE-754 accrual drift. Computes clean/dirty prices, accrued interest, yield-to-maturity (YTM), Macaulay/Modified duration, convexity, DV01, and price elasticity of demand across heterogeneous term sheets.

## Key Capabilities
- **Exact Schedule & Day-Count Engine:** Generates backward-anchored cash flows from maturity to issue date using 28-digit `decimal.Decimal` precision, supporting `ACT/360`, `ACT/365F`, `30/360` (including ISDA month-end clamping), `ACT/ACT`, business-day holiday rolls, and irregular front/back stubs.
- **Fast Pricing & Risk Analytics:** Evaluates dirty/clean prices, YTM via bracketed Brent's method (`scipy.optimize.brentq` on `[-0.50, 5.00]` with `1e-12` tolerance), duration, convexity, DV01, and institutional order-book price elasticity of demand ($E_d$).
- **Verified Invariants & Edge Cases:** Tested against dirty-clean accounting identity ($P_{\text{dirty}} \equiv P_{\text{clean}} + AI$), par-yield parity, price-yield bijection, monotonicity/convexity via Hypothesis fuzzing, leap-year boundaries (`Feb 29`), and Modified Following rollbacks.

## Benchmarks
- **Environment:** Python 3.11.9 (`win32`), single-threaded execution, 5,000 sequential full valuations on a 10-year semi-annual `ACT/ACT` bond (`INE001A07SO0`).
- **Throughput:** `4,130 bonds/sec` (`1.2106s` total wall time).
- **Latency Percentiles:** P50: `177.00 us` | P95: `402.93 us` | P99: `727.62 us`.

## Repository
- **GitHub:** `https://github.com/Sxfxl05/yubi-challenge-1`
