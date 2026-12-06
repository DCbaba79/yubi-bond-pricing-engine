# Problem 1 - High-Precision Bond Pricing Engine

**Candidate Name:** Dhyan Salavi

**Institution & Roll Identifier:** Vellore Institute of Technology Chennai | 23BPS1188

**GitHub Repository Link:** https://github.com/DCbaba79/yubi-bond-pricing-engine

**Target Commit Hash:** ec46e8d13204dadef1b5ad0ed6b70629d346b631

## 1. Problem Definition

The challenge is to construct a deterministic engine that prices fixed-income instruments from market and term-sheet data. The implementation must preserve decimal accuracy, generate future coupon and redemption schedules, apply day-count conventions, calculate accrued interest, solve yield to maturity, and provide duration metrics without relying on lookup tables or market-data assumptions.

## 2. Solution Approach with Use Case

The user provides face value, coupon rate, frequency, maturity, settlement, day count, and either yield or clean price. The engine validates inputs, derives future coupon dates, discounts each cash flow, and returns clean price, dirty price, accrued interest, yield, Macaulay duration, and modified duration as JSON. The decision to expose both yield and price modes supports both analytics and market-valuation workflows. A 5% bond with a 6% yield produces a sample result users can immediately inspect.

## 3. User Interface Design

This is an API-and-CLI-oriented system. JSON output is concise and machine consumable, while command-line arguments make batch and Docker invocation straightforward. The interface deliberately exposes no unnecessary UI state and keeps every market input reproducible.

## 4. System Architecture & Technical Approach

The core data model uses frozen dataclasses for `Bond`, `CashFlow`, and `PricingResult`. Python `Decimal` with 28-digit context precision prevents binary floating-point drift. Coupon periods are generated backward from maturity with calendar-month clamping, allowing stable month-end handling. Future cash flows are discounted with $(1+y/f)^t$, where $t$ includes the fractional stub period from settlement to the next coupon. Yield is solved with dynamic bracketing followed by bounded binary search over 160 iterations. 30/360, ACT/360, and ACT/365 fraction methods isolate convention differences. Duration weights each discounted cash flow by its period exponent, and the price elasticity of yield is reported as the negative modified duration.

## 5. Invariants, Concurrency & Edge Conditions

The engine rejects negative or missing principal, invalid frequencies, unsupported conventions, negative yields, zero prices, and out-of-scope settlements. It guarantees no post-maturity cash flow, one principal redemption at maturity, non-negative accrued interest, and clean/dirty reconciliation within $10^{-7}$. Coupon arithmetic is side-effect free, so concurrent callers can safely share immutable bond inputs. Tests cover zero coupons, month-end schedules, maturity boundaries, invalid data, and yield/price round trips.

## 6. Empirical Benchmarks & Performance Metrics

The benchmark prices 10,000 bonds sequentially on Windows Python 3.14. In the corrected run it completed in 3.335105 seconds, or approximately 333.51 microseconds per operation; all 12 unit tests complete in 342 milliseconds. The benchmark reports elapsed wall time and an estimated average per-pricing operation. Environment and baseline assumptions are published in `benchmark.py`; the sample uses 1000 face value, 5% annual coupon, semiannual frequency, 2031-12-31 maturity, 2026-12-05 settlement, 6% yield, and 30/360.

## 7. Trade-Off Analysis & Scalability Limits

Decimal arithmetic provides exact domain semantics but is slower than `float64`; this fits a correctness-first engine while supporting moderate batches. Storing every cash flow has $O(n)$ memory, but a 30-year semiannual bond remains small. Binary yield search is robust and deterministic but allocates each discount path. At 10x throughput, the bottleneck becomes repeated per-bond construction and schedule generation. Remediation would introduce immutable market-calendar caching, parallel process batches, and vectorized high-precision arithmetic partitions while preserving Decimal finalization.

## 8. AI Assistance Audit Log

Used GitHub Copilot/MAI Code 2 Flash for implementation review and test generation. One generated scheduler incremented dates from the maturity while preserving the original `day` value, causing invalid dates such as June 31. I diagnosed this by running a CLI smoke test and replaced directional mutation with canonical month-index calculation and `calendar.monthrange` clamping. This prevented schedule drift and was confirmed with a month-end unit test.
