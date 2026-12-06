from __future__ import annotations

import argparse
import json
from datetime import date
from decimal import Decimal

from .bond import Bond, d, price_from_yield, yield_to_maturity


def decimal_json(value: Decimal) -> str:
    return format(value, "f")


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic bond pricing engine")
    parser.add_argument("--face", default="1000")
    parser.add_argument("--coupon", default="0.05")
    parser.add_argument("--frequency", type=int, default=2)
    parser.add_argument("--maturity", default="2031-12-31")
    parser.add_argument("--settlement", default="2026-12-05")
    parser.add_argument("--yield", dest="market_yield", default="0.06")
    parser.add_argument("--price")
    parser.add_argument("--day-count", default="30/360", choices=["30/360", "ACT/360", "ACT/365"])
    args = parser.parse_args()

    bond = Bond(d(args.face), d(args.coupon), args.frequency, date.fromisoformat(args.maturity))
    settlement = date.fromisoformat(args.settlement)

    if args.price:
        result_yield = yield_to_maturity(bond, settlement, d(args.price), args.day_count)
        result = price_from_yield(bond, settlement, result_yield, args.day_count)
    else:
        result_yield = d(args.market_yield)
        result = price_from_yield(bond, settlement, result_yield, args.day_count)

    output = {
        "clean_price": decimal_json(result.clean_price),
        "dirty_price": decimal_json(result.dirty_price),
        "accrued_interest": decimal_json(result.accrued_interest),
        "yield_to_maturity": decimal_json(result_yield),
        "macaulay_duration_years": decimal_json(result.macaulay_duration),
        "modified_duration_years": decimal_json(result.modified_duration),
        "price_elasticity_of_yield": decimal_json(result.price_elasticity_of_yield),
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
