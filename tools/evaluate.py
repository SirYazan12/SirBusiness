"""Run real local inference with fictional questions only. Never log user data."""

import json
import statistics
import time

from server import assistant as ai
from server.local_model import router
from server.store import ROOT


def cases():
    text = (
        (ROOT / "V1_BRIEF.md")
        .read_text(encoding="utf8")
        .split("# 32.")[1]
        .split("For the existing")[0]
    )
    questions = [s[2:] for s in text.splitlines() if s.startswith("- ")]
    labels = [
        "overview",
        "overview",
        "profit",
        "sales",
        "cost",
        "cost",
        "profit",
        "cash",
        "budget",
        "improve",
        "hire",
        "priceChange",
        "volumeChange",
        "branch",
        "breakEven",
        "cash",
        "compare",
        "overview",
        "overview",
        "cost",
        "compare",
        "priceChange",
        "hire",
    ]
    return list(zip(questions, labels, strict=True))


def run():
    results = []
    for text, expected in cases() + [
        ("هل المحل يطلع مكسب ولا خسارة؟", "profit"),
        ("Show my largest costs", "cost"),
        ("How much cash is available right now?", "cash"),
        ("كم توصل مبيعاتنا؟", "sales"),
        ("طيب مقارنة بالشهر اللي فات؟", "compare"),
        ("ما حالة الطقس؟", "unknown"),
        ("Can you write a poem?", "unknown"),
    ]:
        start = time.perf_counter()
        key, source, _reason = ai.choose(
            ai.Question(
                text=text, previous="profit" if text.startswith("طيب") else "unknown"
            )
        )
        results.append(
            {
                "question": text,
                "expected": expected,
                "actual": key,
                "via": source,
                "ms": round((time.perf_counter() - start) * 1000, 2),
            }
        )
    ms = sorted(r["ms"] for r in results[1:])
    metrics = {
        "status": router.status(),
        "coldMs": results[0]["ms"],
        "medianWarmMs": statistics.median(ms),
        "p95WarmMs": ms[int(0.95 * len(ms))],
    }
    if router.child:
        import subprocess

        mem = subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                f"(Get-Process -Id {int(router.pid)}).WorkingSet64",
            ],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        metrics["residentMiB"] = round(int(mem) / 2**20, 1)
    print(metrics)
    for i, r in enumerate(results):
        if r["actual"] != r["expected"] or r["via"] != "model":
            print(i, r)
    (ROOT / "portfolio/model-eval.json").write_text(
        json.dumps(
            {"metrics": metrics, "cases": results}, ensure_ascii=False, indent=2
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    run()
