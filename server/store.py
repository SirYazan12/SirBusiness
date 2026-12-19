import calendar
import os
import random
import sqlite3
from contextlib import closing, contextmanager
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv("SIRBUSINESS_DEMO_DB", ROOT / "data/demo.sqlite3"))
CATEGORIES = {
    "sale": ["sales", "online", "services"],
    "cost": ["supplies", "packaging"],
    "expense": ["payroll", "rent", "utilities", "marketing", "other"],
    "capital": ["owner"],
    "draw": ["owner"],
    "loan": ["finance"],
    "repay": ["finance"],
    "asset": ["equipment"],
}


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Money = Decimal


class Entry(Model):
    day: date
    paid: date | None = None
    kind: Literal[
        "sale", "cost", "expense", "capital", "draw", "loan", "repay", "asset"
    ]
    category: str
    title: str = Field(min_length=1, max_length=100)
    amount: Money = Field(gt=0, le=100000000, decimal_places=2)
    fixed: bool = False
    notes: str = Field(default="", max_length=400)

    @model_validator(mode="after")
    def consistent(self):
        if (
            self.category not in CATEGORIES[self.kind]
            or not 2000 <= self.day.year <= 2099
        ):
            raise ValueError("category or year")
        if self.paid and (self.paid < self.day or self.paid.year > 2099):
            raise ValueError("payment")
        if self.kind not in ("sale", "cost", "expense") and self.day != self.paid:
            raise ValueError("cash required")
        return self

    def fields(self):
        return (
            self.day.isoformat(),
            self.paid.isoformat() if self.paid else None,
            self.kind,
            self.category,
            self.title,
            int(self.amount * 100),
            int(self.fixed and self.kind == "expense"),
            self.notes,
        )


@contextmanager
def connect(path=None):
    con = sqlite3.connect(path or DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def insert(c, b, e, ar=""):
    c.execute(
        "INSERT INTO ledger(business,day,paid,kind,category,title,cents,fixed,notes,arabic) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (b, *e.fields(), ar),
    )


def seed(c, b):
    if b == 4:
        return
    rand = random.Random(b)

    def row(day, kind, category, en, ar, amount, paid=True, fixed=False):
        insert(
            c,
            b,
            Entry(
                day=day,
                paid=day if paid else None,
                kind=kind,
                category=category,
                title=en,
                amount=round(amount),
                fixed=fixed,
            ),
            ar,
        )

    row(
        "2025-10-01",
        "capital",
        "owner",
        "Founder investment",
        "رأس مال المؤسس",
        45000 * b,
    )
    row(
        "2025-10-02",
        "asset",
        "equipment",
        "Equipment purchase",
        "شراء معدات",
        34000 * b,
    )
    cats = [
        (
            "supplies",
            ["Coffee beans & milk", "Product sourcing", "Stock sold"][b - 1],
            ["بن وحليب", "تكلفة المنتجات", "تكلفة البضاعة المباعة"][b - 1],
        ),
        ("payroll", "Team wages", "أجور الفريق"),
        ("rent", "Store rent", "إيجار المتجر"),
        ("utilities", "Water & electricity", "مياه وكهرباء"),
        ("marketing", "Social campaign", "حملة تسويقية"),
    ]
    for j in range(14):
        y, m = divmod(9 + j, 12)
        mo = f"{2025 + y}-{m + 1:02}"
        size = [1, 1.63, 2.14][b - 1]
        factor = (0.54 + j * 0.031 if j < 13 else 1.05) * size
        for i in range(1, calendar.monthrange(2025 + y, m + 1)[1] + 1):
            day = f"{mo}-{i:02}"
            k = rand.choices([0, 1, 3, 4], [45, 30, 15, 10])[0]
            cat, en, ar = cats[k]
            row(
                day,
                "cost" if k == 0 else "expense",
                cat,
                en,
                ar,
                rand.randint(690, 1640) * factor * 1.65,
                not (i == 29 and j == 13),
                k == 1,
            )
            if i == 1:
                row(
                    day,
                    "expense",
                    "rent",
                    "Monthly rent",
                    "الإيجار الشهري",
                    5100 * size,
                    True,
                    True,
                )
            if i == 30:
                row(
                    day,
                    "expense",
                    "utilities",
                    "Internet bill",
                    "فاتورة الإنترنت",
                    280 * size,
                )
            row(
                day,
                "sale",
                "online" if b == 2 else "sales",
                ["Café sales", "Online orders", "Shop sales"][b - 1],
                ["مبيعات المقهى", "طلبات المتجر الإلكتروني", "مبيعات المحل"][b - 1],
                (rand.randint(1700, 3800) + i * 30)
                * factor
                * (
                    [
                        1,
                        0.92,
                        1.1,
                        0.91,
                        1.05,
                        1.2,
                        1.03,
                        1.21,
                        1.03,
                        1.08,
                        1.22,
                        1.08,
                        0.95,
                        1,
                    ][j]
                ),
                not (i == 28 and j == 13),
            )
        c.executemany(
            "INSERT INTO targets VALUES(?,?,?,?)",
            [
                (b, mo, key, int(n * factor * 100))
                for key, n in [
                    ("expenses", 70000),
                    ("revenue", 105000),
                    ("profit", 34000),
                ]
            ],
        )


def init():
    DB.parent.mkdir(exist_ok=True, parents=True)
    with connect() as c:
        if not c.execute("pragma user_version").fetchone()[0]:
            c.executescript("BEGIN;\n" + (ROOT / "migrations/001.sql").read_text())
            for i, (en, ar) in enumerate(
                [
                    ("Dune Café", "مقهى كثيب"),
                    ("Palm Online", "متجر نخيل"),
                    ("Souq Retail", "سوق التجزئة"),
                    ("Seed Startup", "مشروع بذرة"),
                ],
                1,
            ):
                c.execute("INSERT INTO business(id,name,ar) VALUES(?,?,?)", (i, en, ar))
                seed(c, i)

    with connect() as c:
        if c.execute("pragma user_version").fetchone()[0] == 1:
            c.executescript("BEGIN;\n" + (ROOT / "migrations/002.sql").read_text())


def _demo_records(c, b):
    return tuple(
        tuple(row)
        for sql in (
            "SELECT day,paid,kind,category,title,arabic,cents,fixed,notes FROM ledger WHERE business=? ORDER BY day,id",
            "SELECT period,metric,cents FROM targets WHERE business=? ORDER BY period,metric",
        )
        for row in c.execute(sql, (b,))
    )


@lru_cache(maxsize=3)
def _original(b):
    with closing(sqlite3.connect(":memory:")) as temp:
        temp.executescript((ROOT / "migrations/001.sql").read_text())
        temp.execute("insert into business(id,name,ar) values(?, 'demo','demo')", (b,))
        seed(temp, b)
        return _demo_records(temp, b)


def pristine(c, b):
    return b in (1, 2, 3) and _demo_records(c, b) == _original(b)


def reset(c, b):
    if b not in (1, 2, 3, 4):
        raise ValueError("Shared demos only")
    for t in ("ledger", "targets", "scenarios"):
        c.execute(f"DELETE FROM {t} WHERE business=?", (b,))
    seed(c, b)


def ledger(c, b):
    return [
        dict(r)
        for r in c.execute(
            "SELECT * FROM ledger WHERE business=? ORDER BY day,id", (b,)
        )
    ]
