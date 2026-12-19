import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from server import monitor, store
from server.app import app, port


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory()
        cls.original = store.DB
        store.DB = Path(cls.t.name) / "candidate.sqlite3"
        store.init()
        cls.api = TestClient(
            app, base_url=f"http://127.0.0.1:{port}", headers={"X-SirBusiness": "demo"}
        )

    @classmethod
    def tearDownClass(cls):
        cls.api.close()
        store.DB = cls.original
        cls.t.cleanup()

    def test_spreadsheet_checks(self):
        import re
        from io import BytesIO

        from openpyxl import load_workbook

        for ar in ["true", "false"]:
            res = self.api.get("/api/1/export?period=2026-11&fmt=xlsx&ar=" + ar)
            sheet = load_workbook(BytesIO(res.content)).active
            for i in [19, 20, 21]:
                expr = sheet[f"B{i}"].value
                self.assertRegex(expr, r"^=ROUND\(B\d+([+-]B\d+)+,2\)$")
                diff = sum(
                    (-1 if op == "-" else 1) * sheet[cell].value
                    for op, cell in re.findall(r"([+-]?)(B\d+)", expr)
                )
                self.assertEqual(diff, 0)
            self.assertEqual(sheet["B9"].value, 33057)
            self.assertEqual(sheet["B11"].value, 30399)
            self.assertEqual(sheet["B15"].value, 415411)

    def test_study_export(self):
        from io import BytesIO

        from openpyxl import load_workbook

        data = {
            "name": "=1+1",
            "startup": 40000,
            "reserve": 10000,
            "fixed": 14500,
            "price": 22,
            "unit": 9,
            "units": 1500,
            "months": 24,
            "annual": 12,
            "growth": 0,
        }
        for ar in ["true", "false"]:
            res = self.api.post("/api/1/study.xlsx?ar=" + ar, json=data)
            self.assertEqual(res.status_code, 200)
            book = load_workbook(BytesIO(res.content))
            self.assertEqual(len(book.worksheets), 4)
            self.assertEqual(book.active["B1"].data_type, "s")
            self.assertEqual(book.active["B5"].value, 64092.6)
            self.assertEqual(book.active["F5"].value, 1116)
            for sheet in book.worksheets[1:]:
                for i in range(3, 27):
                    self.assertEqual(
                        sheet[f"H{i}"].value, f"=ROUND(G{i - 1}+F{i}-G{i},2)"
                    )
                    self.assertEqual(
                        sheet[f"G{i}"].value,
                        sheet[f"G{i - 1}"].value + sheet[f"F{i}"].value,
                    )
            self.assertEqual(book.worksheets[2]["G26"].value, 80000)

    def test_independent_stream(self):
        data = {"startup": "100", "annual": "12", "flows": ["101"]}

        def run(d):
            return self.api.post("/api/1/investment", json=d)

        r = run(data).json()
        self.assertEqual((r["npv"], r["irr"], r["discounted"], r["roi"]), (0, 1, 1, 1))
        self.assertIsNone(run({**data, "flows": ["120", "-15"]}).json()["irr"])
        self.assertEqual(run({**data, "flows": ["-0.123"]}).status_code, 422)

    def test_stress(self):
        self.assertEqual(self.api.post("/api/demo/stress").status_code, 200)
        self.assertEqual(self.api.post("/api/demo/stress").status_code, 409)
        s = self.api.get("/api/4?period=2026-11").json()["summary"]
        self.assertEqual(s["profit"], -1150000)
        self.assertEqual(s["operating"], -1540000)
        self.assertTrue(
            {"loss", "burn", "shortage", "over", "collect", "due", "decline"}
            <= set(s["alerts"])
        )
        self.assertLess(s["scoreTotal"], 30)
        self.assertEqual(sum(x["weight"] for x in s["scoreDetails"].values()), 100)

    def test_health(self):
        points, details = monitor.grade(
            {
                "margin": 12.5,
                "expenses": 150,
                "working": 0,
                "operating": 30,
                "revenue": 200,
                "growth": {"revenue": 2.5},
                "targets": {},
            }
        )
        self.assertEqual(points["margin"], 15)
        self.assertEqual(points["working"], 0)
        self.assertEqual(sum(x["weight"] for x in details.values()), 100)

    def test_journal(self):
        postings = self.api.get("/api/1/journal?period=2026-11").json()
        by = {}
        for item in postings:
            for key, sign in [("dr", 1), ("cr", -1)]:
                k = item[key]
                by[k] = by.get(k, 0) + item["amount"] * sign
        self.assertEqual(sum(by.values()), 0)
        self.assertEqual(by["cash"], 3039900)
        self.assertEqual(by["ar"], 405100)
        self.assertEqual(by["ap"], -139300)
        self.assertIn(
            self.api.get("/api/5/journal?period=2026-11").status_code, (401, 403, 404)
        )

    def test_compare(self):
        data = {
            "volume": 0,
            "price": 10,
            "cost": 0,
            "added": 0,
            "purchase": 1350,
            "funding": 100,
            "salaries": 5000,
            "advertising": 900,
            "branch": 2000,
        }
        url = "/api/1/simulate?period=2026-11&compare=true"
        r = self.api.post(url, json=data).json()
        self.assertEqual(r["current"]["profit"], 3305700)
        self.assertEqual(r["proposal"]["profit"], 3524780)
        self.assertEqual(r["proposal"]["cash"], 41635180)
        self.assertEqual(r["variants"], [-10, 10])
        self.assertEqual(
            self.api.post(url, json={**data, "volume": -100}).json()["low"]["revenue"],
            0,
        )
        self.assertEqual(
            self.api.post(url, json={**data, "volume": 301}).status_code, 422
        )
        self.assertEqual(
            self.api.get("/api/1?period=2026-11").json()["summary"]["profit"], 3305700
        )

    def test_scoped_plan_edit(self):
        d = {
            "name": "Seed",
            "startup": 10000,
            "reserve": 0,
            "fixed": 100,
            "price": 9,
            "unit": 5,
            "units": 100,
            "months": 12,
            "annual": 5,
            "growth": 0,
        }
        self.assertEqual(
            self.api.post("/api/1/project?save=true", json=d).status_code, 200
        )
        d["units"] = 95
        self.assertEqual(
            self.api.put("/api/2/plans?name=Seed", json=d).status_code, 404
        )
        self.assertEqual(
            self.api.put("/api/1/plans?name=Seed", json=d).status_code, 200
        )
        self.assertEqual(self.api.get("/api/1/plans").json()[0]["units"], 95)
        self.assertEqual(
            self.api.post("/api/local/admin/model?enabled=false").status_code, 401
        )
