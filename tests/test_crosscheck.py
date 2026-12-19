"""Reconstruct the fictional trial balances independently of posting logic."""

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from server import finance, store


class CrossCheck(unittest.TestCase):
    def test_complete_seed(self):
        orig = store.DB
        with tempfile.TemporaryDirectory() as tmp:
            try:
                store.DB = Path(tmp) / "isolated.sqlite3"
                store.init()
                with store.connect() as con:
                    count = 0
                    for b in (1, 2, 3):
                        raw = store.ledger(con, b)
                        for row in con.execute(
                            "SELECT * FROM monthly WHERE business=? ORDER BY period",
                            (b,),
                        ):
                            period = row["period"]
                            s = finance.review(raw, period, {})

                            def total(
                                kinds, field="day", month=False, raw=raw, period=period
                            ):
                                return sum(
                                    x["cents"]
                                    for x in raw
                                    if x["kind"] in kinds
                                    and x[field]
                                    and (
                                        x[field][:7] == period
                                        if month
                                        else x[field][:7] <= period
                                    )
                                )

                            costs = ("expense", "cost")
                            op = total(("sale",), "paid", True) - total(
                                costs, "paid", True
                            )
                            cash = total(("sale", "loan", "capital"), "paid") - total(
                                (*costs, "asset", "repay", "draw"), "paid"
                            )
                            ar = total(("sale",)) - total(("sale",), "paid")
                            ap = total(costs) - total(costs, "paid")
                            equity = total(("capital", "sale")) - total(
                                (*costs, "draw")
                            )
                            liabilities = ap + total(("loan",)) - total(("repay",))
                            assets = cash + ar + total(("asset",))
                            self.assertEqual(assets, liabilities + equity)
                            for key, value in {
                                "cash": cash,
                                "ar": ar,
                                "ap": ap,
                                "equity": equity,
                                "assets": assets,
                                "liabilities": liabilities,
                                "operating": op,
                                "profit": row["profit"],
                                "revenue": row["revenue"],
                                "expenses": row["expenses"],
                            }.items():
                                self.assertEqual(s[key], value, (b, period, key))
                            count += 1
                    self.assertEqual(
                        count, 3 * 14
                    )  # October 2025 through November 2026 inclusive
                    sql = (
                        (store.ROOT / "bi/analysis.sql")
                        .read_text()
                        .strip()
                        .split(";")[-2]
                    )
                    self.assertTrue(
                        all(x["expected_zero"] == 0 for x in con.execute(sql))
                    )
            finally:
                store.DB = orig

    def test_negative_scenario_boundary(self):
        from server.planning import Change, simulate

        s = {
            "revenue": 103,
            "expenses": 105,
            "fixed": 102,
            "profit": -2,
            "netFlow": -2,
            "opening": 0,
        }
        r = simulate(
            Change(
                price=0, volume=Decimal(-50), added=0, purchase=0, funding=0, cost=0
            ),
            s,
        )
        self.assertEqual(r["profit"], 52 - 102 - 2)
        self.assertEqual(r["cash"], r["profit"])
