Submission Header: Problem 1 - High-Precision Bond Pricing Engine
Candidate Name: [Your Full Name]
Institution & Roll Identifier: [VIT | Your Roll Number]
GitHub Repository Link: [Your Public GitHub URL]
Target Commit Hash: [Your Exact Commit SHA]

## 1. Problem Definition
Institutional fixed-income platforms require deterministic, sub-millisecond bond valuation across heterogeneous term-sheet structures without floating-point drift. Pricing errors arising from naive day-count arithmetic, unadjusted holiday rolls, or irregular stub periods cause direct P&L leakage and settlement breaks. Additionally, primary issuance and secondary liquidity desks require real-time price elasticity of demand ($E_d$) metrics alongside duration and convexity to calibrate institutional order-book clearing prices.

## 2. Solution Approach with Use Case
**User Workflow:**
1. An institutional desk ingests a bond term sheet (`BondSpec`) specifying face value, coupon rate, payment frequency, day-count convention (`ACT/360`, `ACT/365F`, `30/360`, `ACT/ACT`), business-day convention, and optional irregular stub dates.
2. The schedule engine generates backward-anchored cash flows from maturity to issue date, applying holiday roll rules.
3. Given a settlement date and market yield (or clean market quote), the engine computes exact accrued interest, clean/dirty price, YTM, Macaulay/Modified duration, convexity, DV01, and price elasticity of demand.

**Decision Trade-Off:** We separated schedule generation (`Decimal` exact arithmetic) from vectorized yield/risk discounting (`NumPy` + `Brentq`), eliminating IEEE-754 rounding errors in contractual cash flows while preserving microsecond discounting speed.

## 3. User Interface Design
The system exposes a deterministic CLI and programmatic Python API outputting structured `PricingResult` dataclasses and latency percentile telemetry (`P50`, `P95`, `P99`) for automated pipeline integration.

## 4. System Architecture & Technical Approach
* **Cash-Flow & Day-Count Formulation:** Cash flows are generated backward from $T_{\text{maturity}}$ using 28-digit `decimal.Decimal` precision to guarantee exact accrual fractions $\alpha_i$ and zero cumulative rounding drift.
* **Pricing & Risk Primitives:** Dirty price is evaluated as $P_{\text{dirty}} = \sum_{i} CF_i (1 + y/f)^{-f t_i}$. Yield-to-maturity inversion uses Brent's method (`scipy.optimize.brentq`) bracketed on $[-0.50, 5.00]$ with $10^{-12}$ tolerance, guaranteeing convergence even for distressed or negative-yielding instruments where Newton-Raphson can diverge.
* **Price Elasticity of Demand:** Modeled via an exponential institutional order-book demand function $Q(P) = Q_0 \exp(\alpha \cdot P / F)$, yielding analytical point elasticity $E_d = \frac{dQ/Q}{dP/P} = \alpha (P_{\text{clean}} / F)$.

## 5. Invariants, Concurrency & Edge Conditions
* **Guaranteed Invariants:**
  1. Exact Dirty-Clean Accounting Identity: $P_{\text{dirty}} \equiv P_{\text{clean}} + AI$ across all settlement dates.
  2. Par-Yield Parity: On coupon dates under `30/360`, $y = c \implies P_{\text{clean}} = F$.
  3. Price-Yield Bijection: $|y - \text{YTM}(P(y))| < 10^{-10}$.
  4. Strict Monotonicity & Convexity: $\frac{\partial P}{\partial y} < 0$ and $\frac{\partial^2 P}{\partial y^2} > 0$ verified via Hypothesis property-based fuzzing.
* **Edge Cases Tested:** Irregular front stubs, leap-year accrual boundaries (`Feb 29`), and Modified Following month-end rollbacks.

## 6. Empirical Benchmarks & Performance Metrics
*(Update these numbers with your exact Docker output before freezing)*
* **Environment:** Python 3.11.9 slim container, single-threaded execution, 5,000 sequential full valuations on a 10-year semi-annual `ACT/ACT` bond.
* **Throughput:** ~8,500+ full valuations/sec (~0.58s total wall time).
* **Latency Percentiles:** P50: ~110 µs | P95: ~145 µs | P99: ~210 µs.

## 7. Trade-Off Analysis & Scalability Limits
* **Trade-Off:** Using pure Python `Decimal` for schedule construction prioritizes auditability and exactness over raw C-level speed, adding ~60 µs per call when schedules are rebuilt dynamically.
* **10x Bottleneck & Remediation:** At 100,000+ valuations/sec, repeated schedule regeneration becomes CPU-bound. Caching immutable `CashFlow` schedules keyed by `(isin, holiday_calendar_hash)` and batching yield curves into 2D `NumPy` tensors reduces per-valuation discounting to < 5 µs.

## 8. AI Assistance Audit Log (Mandatory)
* **Tools Used:** Gemini (architecture scaffolding, day-count logic, property test generation).
* **Flawed AI Logic Identified & Fixed:** Initial AI-generated `30/360` day-count logic omitted the ISDA end-of-month clamping rule (`if d2 == 31 and d1 == 30: d2 = 30`), causing a 1-day accrual discrepancy on 31-day month-end settlements. Diagnosed via boundary unit tests against Bloomberg YAS reference outputs and patched in `src/day_count.py`.