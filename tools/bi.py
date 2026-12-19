"""Generate Power BI practice extracts from an isolated, freshly seeded database."""

import csv
import tempfile
from datetime import date, timedelta
from pathlib import Path

from server import store


def write(name, columns, rows, out):
    with (out / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns.split())
        writer.writerows(rows)


def export(out):
    out.mkdir(exist_ok=True, parents=True)
    old = store.DB
    try:
        with tempfile.TemporaryDirectory() as temp:
            store.DB = Path(temp) / "fiction.sqlite3"
            store.init()
            with store.connect() as c:
                write(
                    "FactTransactions",
                    "EntryID BusinessID Day PaidDay Kind Category Cents Revenue Expenses COGS Cash",
                    c.execute(
                        "SELECT * FROM fact_transactions ORDER BY business,day,id"
                    ),
                    out,
                )
                write(
                    "FactBudgets",
                    "BusinessID Day Metric Target",
                    c.execute(
                        "SELECT business,period||'-01',metric,cents FROM targets ORDER BY business,period,metric"
                    ),
                    out,
                )
                write(
                    "DimBusiness",
                    "BusinessID Business Arabic Currency",
                    c.execute("SELECT id,name,ar,currency FROM business"),
                    out,
                )
                write(
                    "DimCategory",
                    "Category",
                    [
                        (cat,)
                        for cat in sorted(
                            {
                                x
                                for categories in store.CATEGORIES.values()
                                for x in categories
                            }
                        )
                    ],
                    out,
                )
                first = date(2025, 1, 1)
                dates = [
                    first + timedelta(days=i)
                    for i in range((date(2027, 1, 1) - first).days)
                ]
                write(
                    "DimDate",
                    "Day Year Month MonthKey",
                    [(d, d.year, d.month, d.strftime("%Y-%m")) for d in dates],
                    out,
                )
    finally:
        store.DB = old


if __name__ == "__main__":
    export(store.ROOT / "bi/data")
