"""Score a sealed set on the conversation pipeline with isolated seeded books."""

import asyncio
import hashlib
import json
import statistics
import tempfile
import time
from collections import Counter
from contextlib import contextmanager
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

from server import store
from server.app import snapshot
from server.context import Turn
from server.conversation import respond
from server.generation import llm

DATA = store.ROOT / "portfolio" / "heldout.psv"
PLAN = json.dumps(
    {
        "name": "Kiosk",
        "startup": 40000,
        "reserve": 10000,
        "fixed": 14500,
        "price": 22,
        "unit": 9,
        "units": 1500,
        "growth": 0,
        "months": 24,
        "annual": 12,
    }
)


def nearest(v):
    return int(D(v).quantize(D(1), ROUND_HALF_UP))


def reference(con):
    # Rebuild totals from the source rows independently of the accounting functions.
    data = con.execute(
        "SELECT kind,day,paid,cents,fixed FROM ledger WHERE business=1"
    ).fetchall()

    def income(month):
        rows = [r for r in data if r["day"][:7] == month]
        sales = sum(r["cents"] for r in rows if r["kind"] == "sale")
        costs = sum(r["cents"] for r in rows if r["kind"] in ("expense", "cost"))
        fixed = sum(
            r["cents"] for r in rows if r["kind"] in ("expense", "cost") and r["fixed"]
        )
        return {
            "revenue": sales,
            "expenses": costs,
            "profit": sales - costs,
            "fixed": fixed,
            "gross": sales - sum(r["cents"] for r in rows if r["kind"] == "cost"),
        }

    def payments(month, operating=False):
        kinds = {"sale": 1, "expense": -1, "cost": -1}
        if not operating:
            kinds.update(loan=1, capital=1, repay=-1, draw=-1, asset=-1)
        return sum(
            r["cents"] * kinds.get(r["kind"], 0)
            for r in data
            if r["paid"]
            and (r["paid"][:7] == month if operating else r["paid"][:7] <= month)
        )

    months = ["2026-09", "2026-10", "2026-11"]
    facts = income(months[-1])
    facts.update(cash=payments(months[-1]), operating=payments(months[-1], True))
    forecast = {
        "profit": nearest(D(sum(income(m)["profit"] for m in months)) / 3),
        "cash": facts["cash"] + nearest(D(sum(payments(m, True) for m in months)) / 3),
    }
    return facts, forecast


def targets(key, spec, base, forecast):
    if spec.startswith("sim="):
        price, qty, cost, wage = map(D, spec[4:].split(","))
        sales = nearest(base["revenue"] * (100 + price) * (100 + qty) / 10000)
        fixed = nearest(base["fixed"] * (100 + cost) / 100)
        var = nearest(
            (base["expenses"] - base["fixed"]) * (100 + qty) * (100 + cost) / 10000
        )
        profit = sales - fixed - var - int(wage * 100)
        return "scenario", {
            "revenue": sales,
            "expenses": sales - profit,
            "profit": profit,
            "cash": base["cash"] + profit - base["profit"],
        }
    if spec.startswith("unit="):
        cost, margin = map(int, spec[5:].split(","))
        return "values", {"price": -(-cost * 10000 // (100 - margin))}
    if key == "forecast":
        return "values", forecast
    if key == "investment":
        return "values", {"npv": 6409260, "irr": 8.95, "payback": 10, "roi": 160}
    if key == "breakEven":
        return "values", {
            "breakRevenue": nearest(
                D(base["fixed"] * base["revenue"]) / (base["profit"] + base["fixed"])
            )
        }
    return "values", {k: base[k] for k in spec.split(",") if k in base}


def summarize(rows):
    times = [r["ms"] for r in rows]
    return {
        "n": len(rows),
        "intent": sum(r["intent"] for r in rows),
        "relevant": sum(r["relevant"] for r in rows),
        "meanMs": round(statistics.mean(times), 1),
        "medianMs": statistics.median(times),
        "p95Ms": sorted(times)[(len(times) * 95 + 99) // 100 - 1],
    }


async def score(mode, questions, books, refs):
    llm.choice = "8b" if mode == "8b" else "e5"
    results = []
    last = ""
    for i, line in enumerate(questions, 1):
        lang, case, key, spec, text = line.split("|")
        continuation = case in ("follow", "account", "business", "period", "thread")
        b = {"blank": 4, "business": 2}.get(case, 1)
        period = "2026-10" if case == "period" else "2026-11"
        identity = "two" if case == "account" else "one"
        thread = "holdout-new-thread" if case == "thread" else "holdout-original"
        q = Turn(
            text=text,
            language="en" if lang == "en" else "ar",
            local=mode != "rules",
            context=last if continuation else "",
            thread=thread,
        )
        start = time.perf_counter()
        async for response in respond(
            q, books[b, period], [PLAN] if case == "study" else [], identity, b, period
        ):
            pass
        ms = round((time.perf_counter() - start) * 1000)
        last = response.get("context", "")
        wanted = set(key.split("+"))
        actual = (
            set(response.get("tools", []))
            if not response.get("clarify")
            else {"unknown"}
        )
        raw = response.get("rawTools")
        intent = wanted <= actual
        field, expected = targets(key, spec, *refs)
        values = response.get(field, {})
        observed = {k: values[k] for k in expected if k in values}
        ok = expected == observed
        reason = response.get("clarify")
        relevant = intent and ok
        if key == "unknown":
            relevant = reason in spec.split(",") and not response.get("values")
        if key == "improve":
            relevant = relevant and bool(response.get("actions"))
        if key == "forecast":
            relevant = relevant and response.get("source") == "forecast"
        if key == "compare":
            relevant = relevant and response.get("prior", {}).get("profit") == 2726900
        if key == "budget":
            relevant = relevant and bool(response.get("targets"))
        if key == "health":
            relevant = relevant and response.get("score") is not None
        results.append(
            {
                "id": i,
                "lang": lang,
                "case": case,
                "key": key,
                "actual": sorted(actual),
                "raw": raw,
                "rawMatch": wanted <= set(raw) if raw else None,
                "intent": intent,
                "relevant": bool(relevant),
                "clarify": reason,
                "expected": expected,
                "observed": observed,
                "provider": response["provider"],
                "ms": ms,
                "advice": response.get("advice"),
            }
        )
        if i % 25 == 0:
            print(mode, i, flush=True)
    req = [r for r in results if r["expected"]]
    metrics = {
        **summarize(results),
        "engine": dict(Counter(x["provider"] for x in results)),
        "rawCorrect": sum(bool(x["rawMatch"]) for x in results),
        "rawTotal": sum(bool(x["raw"]) for x in results),
        "suggestions": sum(bool(x["advice"]) for x in results),
        "numericRequired": len(req),
        "numericComplete": sum(x["expected"] == x["observed"] for x in req),
        "returned": sum(len(x["observed"]) for x in req),
        "correct": sum(
            sum(x["expected"][k] == v for k, v in x["observed"].items()) for x in req
        ),
        "requested": sum(len(x["expected"]) for x in req),
    }
    for group in ("lang", "case"):
        metrics[group] = {
            g: summarize([r for r in results if r[group] == g])
            for g in sorted({x[group] for x in results})
        }
    print(mode, summarize(results), flush=True)
    (DATA.parent / f"heldout-{mode}.json").write_text(
        json.dumps(
            {
                "sha256": hashlib.sha256(DATA.read_bytes()).hexdigest(),
                "score": metrics,
                "responses": results,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )


async def run():
    questions = DATA.read_text(encoding="utf-8-sig").splitlines()
    assert len({q.split("|")[-1] for q in questions}) == len(questions) >= 100
    with (
        tempfile.TemporaryDirectory() as d,
        temporary_db(Path(d) / "heldout.db"),
        store.connect() as con,
    ):
        books = {
            (b, m): snapshot(con, b, m)[1]
            for b, m in [(1, "2026-11"), (1, "2026-10"), (2, "2026-11"), (4, "2026-11")]
        }
        refs = reference(con)
    for mode in ("8b", "e5", "rules"):
        await score(mode, questions, books, refs)


@contextmanager
def temporary_db(path):
    original = store.DB
    try:
        store.DB = path
        store.init()
        yield
    finally:
        store.DB = original


if __name__ == "__main__":
    asyncio.run(run())
