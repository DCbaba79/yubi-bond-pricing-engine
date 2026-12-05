from datetime import date
from decimal import Decimal
from time import perf_counter

from src.bond import Bond, d, price_from_yield


def main() -> None:
    bond = Bond(d("1000"), d("0.05"), 2, date(2031, 12, 31))
    iterations = 10000
    start = perf_counter()
    for _ in range(iterations):
        price_from_yield(bond, date(2026, 12, 5), d("0.06"), "30/360")
    elapsed = perf_counter() - start
    print(f"iterations={iterations}")
    print(f"total_seconds={elapsed:.6f}")
    print(f"p50_estimate_us={(elapsed / iterations) * 1_000_000:.2f}")


if __name__ == "__main__":
    main()
