import csv
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from server import store
from tools import bi, model, recovery


class Portfolio(unittest.TestCase):
    def test_model(self):
        cfg = json.loads(
            (model.BASE / "assumptions.json").read_text(),
            parse_float=Decimal,
            parse_int=Decimal,
        )
        for name, case in cfg["cases"].items():
            projected = list(model.model(cfg["common"] | case))
            self.assertEqual(len(projected), 24)
            self.assertAlmostEqual(
                float(projected[0]["ARR"]), 12 * float(projected[0]["MRR"]), delta=0.07
            )
            if name == "base":
                self.assertEqual(projected[0]["Subscribers"], 21)

    def test_bi(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            bi.export(path)
            with (path / "FactTransactions.csv").open(encoding="utf-8-sig") as file:
                rows = [
                    r
                    for r in csv.DictReader(file)
                    if r["BusinessID"] == "1" and r["Day"].startswith("2026-11")
                ]
            self.assertEqual(
                sum(int(r["Revenue"]) - int(r["Expenses"]) for r in rows), 3305700
            )

    def test_recovery(self):
        old = store.DB
        try:
            with tempfile.TemporaryDirectory() as td:
                store.DB = Path(td) / "demo.db"
                store.init()
                first, second = Path(td) / "backup.db", Path(td) / "recovered.db"
                with store.connect() as c:
                    c.execute("UPDATE ledger SET notes='verification' WHERE id=1")
                    for query in (
                        (store.ROOT / "bi/analysis.sql").read_text().split(";")
                    ):
                        if query.strip():
                            self.assertTrue(c.execute(query).fetchall())
                size = recovery.copy_database(store.DB, first)
                self.assertEqual(size, recovery.copy_database(first, second))
                with store.connect(second) as c:
                    self.assertEqual(
                        c.execute("SELECT notes FROM ledger WHERE id=1").fetchone()[0],
                        "verification",
                    )
                with self.assertRaises(FileExistsError):
                    recovery.copy_database(first, second)
        finally:
            store.DB = old
