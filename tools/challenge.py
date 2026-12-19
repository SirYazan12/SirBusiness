"""Additional fixed bilingual probes, kept apart from the acceptance list."""

import json

from server.assistant import Question, choose
from server.store import ROOT


def run():
    probes = [
        ("وش وضع البزنس عندي هالفترة؟", "overview"),
        ("بالله كم صافي مكسبنا؟", "profit"),
        ("وين أكثر مصاريف المحل؟", "cost"),
        ("هل تكفينا السيولة؟", "cash"),
        ("وش يصير إذا نزلت الأسعار ٥ بالمية؟", "priceChange"),
        ("لو طاحت المبيعات ١٥٪؟", "volumeChange"),
        ("نقدر نجيب موظفة جديدة بأربعة آلاف؟", "hire"),
        ("أبغى أبيع بسعر يغطي المصاريف", "breakEven"),
        ("Give me the bottom line", "profit"),
        ("How much did customers buy?", "sales"),
        ("Is there cash to pay my bills?", "cash"),
        ("What drove the jump in overhead?", "cost"),
        ("Could we take on another staff member for 4200?", "hire"),
        ("Could we afford a second location?", "branch"),
        ("What if demand falls 12 percent?", "volumeChange"),
        ("Where do I stand against my budget?", "budget"),
    ]
    out = []
    for text, expected in probes:
        tool, source, reason = choose(Question(text=text))
        out.append(
            {
                "text": text,
                "expected": expected,
                "actual": tool,
                "source": source,
                "reason": reason,
            }
        )
    print(
        "Challenge correct",
        sum(r["expected"] == r["actual"] for r in out),
        "/",
        len(out),
    )
    print(
        [
            (i, r["expected"], r["actual"])
            for i, r in enumerate(out)
            if r["expected"] != r["actual"]
        ]
    )
    (ROOT / "portfolio/challenge.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf8"
    )


if __name__ == "__main__":
    run()
