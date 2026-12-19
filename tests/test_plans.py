import unittest
from decimal import Decimal as D

from pydantic import ValidationError

from server import planning as m


class Planning(unittest.TestCase):
    def plan(self, **kw):
        return m.Plan(
            **(
                {
                    "name": "Demo",
                    "startup": 100,
                    "reserve": 0,
                    "fixed": 10,
                    "price": 10,
                    "unit": 4,
                    "units": 20,
                    "annual": 0,
                    "months": 2,
                    "growth": 0,
                }
                | kw
            )
        )

    def test_investment(self):
        r = m.project(self.plan())
        self.assertEqual(r["npv"], 12000)
        self.assertEqual(r["breakUnits"], 2)
        self.assertEqual(r["payback"], 0.91)
        self.assertEqual(r["roi"], 120)
        self.assertAlmostEqual(m.npv([-100, 110], D(".1")), D(0))
        self.assertEqual(m.irr([-100, 110]), 10)

    def test_ambiguous(self):
        for flows in [[-100, 230, -132], [-10, -12], [0, 1], [-100, 0]]:
            self.assertIsNone(m.irr(flows))
        r = m.project(self.plan(unit=10))
        self.assertIsNone(r["breakUnits"])
        self.assertIsNone(r["discounted"])
        with self.assertRaises(ValidationError):
            self.plan(months=-1)

    def test_reserve(self):
        p = self.plan(reserve=50)
        r = m.project(p)
        self.assertEqual(r["series"][-1]["netFlow"], 16000)
        self.assertEqual(r["npv"], 12000)

    def test_pricing(self):
        p = {
            "materials": 5,
            "labor": 1,
            "packaging": 1,
            "delivery": 1,
            "overhead": 2,
            "fee": 0,
            "target": 20,
            "discount": 0,
            "tax": 0,
            "units": 10,
        }
        r = m.pricing(m.Price(**p))
        self.assertEqual(
            (r["price"], r["margin"], r["markup"], r["monthly"]), (1250, 20, 25, 2500)
        )
        with self.assertRaises(ValidationError):
            m.Price(**(p | {"fee": 80}))

    def test_annuity(self):
        for rate in (0, 12):
            r = m.amortize(m.Loan(principal=1000, months=12, annual=rate))
            self.assertEqual(sum(x["principal"] for x in r["series"]), 100000)
            self.assertEqual(r["series"][-1]["balance"], 0)
            self.assertEqual(r["payment"], 8885 if rate else 8333)

    def test_scenario(self):
        r = m.simulate(
            m.Change(volume=10, price=0, cost=0, added=0, purchase=1, funding=0),
            {
                "revenue": 1000,
                "expenses": 500,
                "fixed": 100,
                "profit": 500,
                "netFlow": 300,
                "opening": 500,
            },
        )
        self.assertEqual((r["profit"], r["netFlow"], r["cash"]), (560, 260, 760))
