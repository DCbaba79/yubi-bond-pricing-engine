# Yubi Bond Pricing Engine

A deterministic fixed-income pricing engine for face value, coupon, maturity, yield, clean/dirty price, accrued interest, Macaulay duration, and modified duration.

## Run

Windows Command Prompt or PowerShell:

```text
run.bat
```

The routine uses only the Python standard library and prints JSON from the sample bond in under three minutes. `run.ps1` is an alternative PowerShell runner, and a Makefile is provided for Linux/macOS environments.

Direct execution:

```sh
python -m src.cli --face 1000 --coupon 0.05 --frequency 2 --maturity 2031-12-31 --settlement 2026-12-05 --yield 0.06 --day-count 30/360
```

Yield solving is supported by passing `--price 93.22` instead of `--yield`.

## Docker

```sh
docker build -t yubi-bond-pricing .
docker run --rm yubi-bond-pricing --face 1000 --coupon 0.05 --frequency 2 --maturity 2031-12-31 --settlement 2026-12-05 --yield 0.06
```

## Tests and Benchmark

```powershell
python -m unittest discover -s tests -v
python benchmark.py
```

Make equivalents are available with `make test` and `make benchmark` on systems where GNU Make is installed.

Supported day-count conventions are `30/360`, `ACT/360`, and `ACT/365`. Coupon frequencies must evenly divide 12. All monetary and market data are represented with `Decimal` rather than binary floating point.

The JSON result includes clean and dirty price, accrued interest, yield, Macaulay duration,
modified duration, and the yield elasticity of price. Negative yields and settlements at or
after maturity are rejected. The engine is intended for standard fixed coupon and zero-coupon
bonds with regular coupon dates; it does not model call schedules or floating-rate indices.

## Invariants

- Face value and price inputs must be positive.
- Coupon frequency must divide 12.
- Yield cannot be negative.
- No cash flow is produced at or after maturity.
- The final maturity flow includes both coupon and principal.
- Clean price plus accrued interest reconciles to dirty price within decimal rounding tolerance.
- Yield and price calculations solve consistently for in-scope instruments.
