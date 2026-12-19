import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from server import finance, store
from server import planning as m


class Reference(unittest.TestCase):
    def test_ledger_reference(self):
        old = store.DB
        try:
            with tempfile.TemporaryDirectory() as td:
                store.DB = Path(td) / "fiction.db"
                store.init()
                with store.connect() as c:
                    rows = store.ledger(c, 1)
                    result = finance.review(rows, "2026-11", {})
                    expected = {
                        "revenue": 100908,
                        "expenses": 67851,
                        "profit": 33057,
                        "gross": 66495,
                        "opening": 385012,
                        "operating": 30399,
                        "cash": 415411,
                        "ar": 4051,
                        "ap": 1393,
                        "assets": 453462,
                        "liabilities": 1393,
                        "equity": 452069,
                        "working": 418069,
                    }
                    for k, v in expected.items():
                        self.assertEqual(result[k], v * 100, k)
                    self.assertEqual(result["margin"], 32.76)
                    self.assertEqual(result["quick"], 301.12)
                    # Independent receipt ledger, accounting for settlements on earlier sales.
                    raw = c.execute("""SELECT SUM(CASE WHEN kind='sale' THEN cents ELSE -cents END)
                    FROM ledger WHERE business=1 AND paid BETWEEN '2026-11-01' AND '2026-11-30'
                    AND kind IN ('sale','cost','expense')""").fetchone()[0]
                    self.assertEqual(raw, 3039900)
                    self.assertEqual(sum(x["operating"] for x in result["series"]), raw)
                    self.assertEqual(
                        result["profit"] - result["ar"] + result["ap"], raw
                    )
                    self.assertEqual(
                        result["cash"] + result["ar"] + 3400000,
                        result["equity"] + result["ap"],
                    )
        finally:
            store.DB = old

    def test_studio(self):
        plan = m.Plan(
            name="Example",
            startup=40000,
            reserve=10000,
            fixed=14500,
            price=22,
            unit=9,
            units=1500,
            growth=0,
            months=24,
            annual=12,
        )
        r = m.project(plan)
        for k, v in {
            "capital": 5000000,
            "contribution": 1300,
            "breakUnits": 1116,
            "wholeRevenue": 2455200,
            "breakRevenue": 2453846,
            "total": 12000000,
            "roi": 160,
            "payback": 10,
            "discounted": 10.59,
            "npv": 6409260,
            "irr": 8.95,
        }.items():
            self.assertEqual(r[k], v, k)
        self.assertEqual(r["series"][0]["profit"], 500000)
        self.assertEqual(r["series"][-1]["cumulative"], 8000000)
        self.assertEqual(m.project(plan, D(".8"))["series"][0]["profit"], 110000)

    def test_negative_equity(self):
        s = finance.review(
            [
                {
                    "day": "2026-11-01",
                    "paid": "2026-11-01",
                    "kind": "expense",
                    "category": "rent",
                    "fixed": True,
                    "cents": 5555,
                }
            ],
            "2026-11",
            {},
        )
        self.assertEqual(s["equity"], -5555)
        self.assertEqual(s["operating"], -5555)
        for k in ["debtEquity", "current", "quick", "roe", "margin"]:
            self.assertIsNone(s[k])

    def test_tie_rounding(self):
        # A half-cent processing charge rounds up, reducing proceeds.
        p = m.Price(
            materials=".49",
            labor=0,
            packaging=0,
            delivery=0,
            overhead=0,
            fee=1,
            target=0,
            discount=0,
            tax=0,
            units=100,
        )
        self.assertEqual(m.pricing(p)["profit"], 0)
        self.assertEqual(finance.ratio(1, 32), 3.13)

    def test_extreme(self):
        with self.assertRaises(ValueError):
            m.amortize(m.Loan(principal=100000000, annual=100, months=480))

    def test_hire(self):
        s = {
            "revenue": 10090800,
            "expenses": 6785100,
            "profit": 3305700,
            "netFlow": 3039900,
            "opening": 38501200,
            "fixed": 1500000,
        }
        change = m.Change(
            volume=0, price=0, cost=0, added=0, purchase=0, funding=0, salaries=5000
        )
        r = m.simulate(change, s)
        self.assertEqual((r["profit"], r["cash"]), (2805700, 41041100))
        self.assertEqual(s["profit"], 3305700)
