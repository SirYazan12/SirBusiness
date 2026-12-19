"""Local-only generalization run. No cloud requests or live databases."""

import asyncio
import json
import statistics
import tempfile
from collections import Counter
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

from server import store
from server.app import snapshot
from server.context import Turn
from server.conversation import respond


def ref(con, b, m):
    data = con.execute(
        "SELECT day,paid,cents,kind FROM ledger WHERE business=?", (b,)
    ).fetchall()
    rev = expenses = cash = 0
    for day, paid, cents, kind in data:
        if paid and paid[:7] <= m:
            cash += cents if kind in ("sale", "loan", "capital") else -cents
        if day[:7] == m:
            if kind == "sale":
                rev += cents
            if kind in ("expense", "cost"):
                expenses += cents
    return rev, expenses, cash


def expected(field, rev, cost, cash):
    profit = rev - cost

    def rounded(v):
        return int(v.quantize(1, ROUND_HALF_UP))

    base = {
        "values.revenue": rev,
        "values.expenses": cost,
        "values.profit": profit,
        "values.cash": cash,
    }
    if field in base:
        return field, base[field]
    if field == "perHundred":
        return field, rounded(D(profit) * 10000 / rev)
    if field == "expenseRatio":
        return field, float((D(cost) * 100 / rev).quantize(D(".01"), ROUND_HALF_UP))
    if field.startswith("goal"):
        return "gap", int(field[4:]) * 100 - profit
    if field.startswith("cover"):
        return "runway.remaining", cash - int(field[5:]) * cost
    if field.startswith("stress"):
        _, months, sales, expenses = field.split(":")
        net = rounded(D(rev) * (100 + int(sales)) / 100) - rounded(
            D(cost) * (100 + int(expenses)) / 100
        )
        return "values.cash", cash + int(months) * net
    if field.startswith("months"):
        return "months", int(field[6:])
    if field.startswith("sim"):
        _, sales, expenses = field.split(":")
        return "scenario.profit", rounded(D(rev) * (100 + int(sales)) / 100) - rounded(
            D(cost) * (100 + int(expenses)) / 100
        )
    if field == "volume":
        return "scenario.profit", rounded(D(rev) * D("1.1") * D(".92")) - rounded(
            D(cost) * D(".95")
        )
    if field == "actual":
        return "actual", profit
    if field == "margin":
        return "objective.gap", max(0, rounded(D(rev) * D(".40")) - profit)
    if field == "cut":
        return "objective.gap", rounded(D(cost) * D(".15"))
    if field == "reserve":
        return "objective.target", cost * 6
    if field != "-":
        raise ValueError(field)
    return None, None


async def run(v13=False):
    data = store.ROOT / (
        "portfolio/v13-questions.psv" if v13 else "portfolio/hybrid-evaluation.psv"
    )
    rows = data.read_text(encoding="utf-8-sig").splitlines()
    assert len(set(rows)) == len(rows) >= 30
    results = []
    with tempfile.TemporaryDirectory() as d:
        old = store.DB
        store.DB = Path(d) / "independent.sqlite3"
        try:
            store.init()
            with store.connect() as c:
                previous = ""
                for i, line in enumerate(rows, 1):
                    business, m, lang, tool, field, text = line.split("|")
                    b = int(business)
                    _, s = snapshot(c, b, m)
                    q = Turn(
                        text=text,
                        language="en" if lang == "en" else "ar",
                        provider="local",
                        thread="fresh-assessment",
                        context=previous if lang == "follow" else "",
                    )
                    async for r in respond(q, s, [], "demo", b, m):
                        pass
                    previous = r.get("context", "")
                    path, target = expected(field, *ref(c, b, m))
                    actual = r
                    for part in path.split(".") if path else []:
                        actual = actual.get(part) if isinstance(actual, dict) else None
                    matched = (
                        tool == "unknown"
                        if r.get("clarify")
                        else tool in r.get("tools", [])
                    )
                    if v13 and r.get("clarify") == "customers":
                        matched = tool == "customers"
                    results.append(
                        {
                            "id": i,
                            "business": b,
                            "period": m,
                            "language": lang,
                            "tools": r.get("tools", []),
                            "clarification": r.get("clarify"),
                            "intent": matched,
                            "expected": target,
                            "returned": actual if path else None,
                            "ok": matched and (path is None or target == actual),
                            "provider": r["provider"],
                            "ms": r.get("ms", 0),
                        }
                    )
                    if i % 12 == 0:
                        print(i, flush=True)
        finally:
            store.DB = old
    times = [r["ms"] for r in results]
    fields = [r for r in results if r["expected"] is not None]
    summary = {
        "n": len(results),
        "intent": sum(r["intent"] for r in results),
        "ok": sum(r["ok"] for r in results),
        "fields": len(fields),
        "matchedFields": sum(r["expected"] == r["returned"] for r in fields),
        "missing": sum(r["returned"] is None for r in fields),
        "meanMs": round(statistics.mean(times), 1),
        "medianMs": statistics.median(times),
        "providers": dict(Counter(r["provider"] for r in results)),
    }
    print(summary)
    (
        data.parent / ("v13-evaluation.json" if v13 else "hybrid-regression.json")
    ).write_text(
        json.dumps(
            {"summary": summary, "results": results}, indent=2, ensure_ascii=False
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    import sys

    asyncio.run(run("--v13" in sys.argv))
