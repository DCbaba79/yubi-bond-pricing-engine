import unittest
from datetime import date
from decimal import Decimal

from src.bond import (
    Bond,
    accrued_interest,
    cash_flow_schedule,
    d,
    price_from_yield,
    yield_to_maturity,
)


class BondPricingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bond = Bond(d("1000"), d("0.05"), 2, date(2031, 12, 31))
        self.settlement = date(2026, 12, 5)

    def test_ytm_price_round_trip(self) -> None:
        priced = price_from_yield(self.bond, self.settlement, d("0.06"), "30/360")
        solved = yield_to_maturity(self.bond, self.settlement, priced.clean_price, "30/360")
        self.assertLess(abs(solved - d("0.06")), d("0.000001"))

    def test_clean_dirty_split(self) -> None:
        result = price_from_yield(self.bond, self.settlement, d("0.06"), "30/360")
        recomputed_dirty = result.clean_price / d("100") * d("1000") + result.accrued_interest
        self.assertLess(abs(result.dirty_price - recomputed_dirty), d("0.0000001"))

    def test_cash_flows_are_positive_and_maturity_redeems_principal(self) -> None:
        flows = cash_flow_schedule(self.bond, self.settlement)
        self.assertGreater(len(flows), 0)
        self.assertTrue(all(flow.amount > 0 for flow in flows))
        self.assertEqual(flows[-1].date, self.bond.maturity_date)
        self.assertEqual(flows[-1].amount, d("1025"))

    def test_month_end_schedule_is_stable(self) -> None:
        flows = cash_flow_schedule(self.bond, self.settlement)
        dates = [flow.date for flow in flows]
        self.assertEqual(dates[0], date(2026, 12, 31))
        self.assertEqual(dates[-1], date(2031, 12, 31))

    def test_accrued_is_nonnegative_and_below_coupon(self) -> None:
        accrued = accrued_interest(self.bond, self.settlement)
        coupon = d("25")
        self.assertGreaterEqual(accrued, Decimal("0"))
        self.assertLess(accrued, coupon)

    def test_maturity_settlement_has_no_future_cashflows(self) -> None:
        flows = cash_flow_schedule(self.bond, self.bond.maturity_date)
        self.assertEqual(flows, [])

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(ValueError):
            Bond(d("0"), d("0.05"), 2, date(2031, 12, 31))
        with self.assertRaises(ValueError):
            price_from_yield(self.bond, self.settlement, d("-0.01"))
        with self.assertRaises(ValueError):
            yield_to_maturity(self.bond, self.settlement, d("0"))

    def test_zero_coupon_bond(self) -> None:
        zero = Bond(d("1000"), d("0"), 1, date(2031, 12, 31))
        result = price_from_yield(zero, self.settlement, d("0.05"), "ACT/365")
        self.assertGreater(result.clean_price, Decimal("0"))
        self.assertEqual(result.accrued_interest, Decimal("0"))


if __name__ == "__main__":
    unittest.main()
