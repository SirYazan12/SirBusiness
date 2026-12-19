"""Development-only model comparison. Never use these probes in the separate evaluation."""

import asyncio
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from server import store
from server.app import snapshot
from server.context import Turn
from server.conversation import respond
from server.generation import llm

PROBES = [
    ("كم ربحنا هالشهر؟", "profit"),
    ("طيب مقارنة بالشهر اللي فات؟", "compare"),
    ("كيف أقدر أزيد أرباحي؟", "improve"),
    ("وش تتوقع ربح الشهر الجاي؟", "forecast"),
    ("لو رفعت الأسعار 10% كم بيصير ربحي؟", "priceChange"),
    ("طيب ولو خفضت المصاريف 5% كمان؟", "expenseChange"),
    ("ولو المبيعات نزلت 8% بسبب رفع الأسعار؟", "volumeChange"),
    ("What is my available cash?", "cash"),
    ("Show my total expenses", "cost"),
    ("How much sales revenue did we earn?", "sales"),
    ("Explain our financial ratios", "ratios"),
    ("ما الفرق بين الربح والتدفق النقدي؟", "cash"),
    ("How can I improve my profit margin?", "improve"),
    ("What sales cover my costs?", "breakEven"),
    ("وش وضع الcash flow؟", "cash"),
    ("Who won the world cup?", "unknown"),
]


async def bench(size):
    llm.choice = size
    llm.cooldown = 0
    results = []
    old = store.DB
    with tempfile.TemporaryDirectory() as td:
        store.DB = Path(td) / "bench.sqlite3"
        store.init()
        with store.connect() as c:
            _, s = snapshot(c, 1, "2026-11")
        store.DB = old
    state = ""
    for i, (text, key) in enumerate(PROBES):
        q = Turn(
            text=text,
            thread="bench-only-12345",
            context=state if i in [1, 5, 6] else "",
        )
        start = time.perf_counter()
        async for r in respond(q, s, [], "benchmark", 1, "2026-11"):
            pass
        state = r.get("context", "")
        elapsed = round((time.perf_counter() - start) * 1000)
        results.append(
            {
                "question": text,
                "expected": key,
                "actual": r["tool"],
                "raw": r.get("rawTools"),
                "provider": r["provider"],
                "advice": r.get("advice"),
                "profit": r.get("scenario", {}).get("profit"),
                "ms": elapsed,
            }
        )
        print(
            i, key, r["tool"], r["provider"], r.get("advice", "-"), elapsed, flush=True
        )
    ms = [x["ms"] for x in results]
    status = llm.status()
    ram = await asyncio.to_thread(
        subprocess.check_output,
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            """(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -like '*Project SirBusiness*ollama-0.40.22*' } | Measure-Object WorkingSetSize -Sum).Sum""",
        ],
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    summary = {
        "correct": sum(r["expected"] == r["actual"] for r in results),
        "generations": sum(bool(r["advice"]) for r in results),
        "warmMedian": statistics.median(ms[1:]),
        "meanMs": statistics.mean(ms),
        "workingSetMiB": round(int(ram) / 2**20),
        "runtime": status,
    }
    print(summary)
    (store.ROOT / "portfolio" / f"ollama-{size}.json").write_text(
        json.dumps(
            {"metrics": summary, "cases": results}, indent=2, ensure_ascii=False
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    asyncio.run(bench(sys.argv[1]))
