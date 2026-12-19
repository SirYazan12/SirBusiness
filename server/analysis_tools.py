"""Date and quantity binding, verified timeline projections and decision metrics."""

import re
from datetime import date
from decimal import Decimal as D

from . import finance, interpreter
from .assistant import normalize
from .planning import Change, round_minor, simulate

MONTHS = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]
AR = [
    "يناير",
    "فبراير",
    "مارس",
    "ابريل",
    "مايو",
    "يونيو",
    "يوليو",
    "اغسطس",
    "سبتمبر",
    "اكتوبر",
    "نوفمبر",
    "ديسمبر",
]
WORDS = [
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
]
AR_WORDS = [
    "واحد",
    "اثنين",
    "ثلاث",
    "اربع",
    "خمس",
    "ست",
    "سبع",
    "ثمان",
    "تسع",
    "عشر",
    "احد-عشر",
    "اثنا-عشر",
]
# Read the number next to the unit, never the number of cases requested.
COUNTS = {word: i for names in (WORDS, AR_WORDS) for i, word in enumerate(names, 1)}
COUNTS.update(
    {
        "اثنان": 2,
        "ثلاثه": 3,
        "ثمانية": 8,
        "ثماني": 8,
        "احد عشر": 11,
        "اثني عشر": 12,
        "اثنا عشر": 12,
    }
)
COUNT = r"(?:\d{1,3}|" + "|".join(sorted(COUNTS, key=len, reverse=True)) + r")"
UNIT = r"(?:months?|اشهر|شهور|شهرا?)"
DURATION = (
    r"(?<!\w)(?:لل|ل|ب|ال|وال)?("
    + COUNT
    + r")(?:ة|ه)?[\s‐‑–-]*(?:(?:consecutive|calendar|full|القادمة|المقبلة)\s+)?"
    + UNIT
    + r"(?!\w)"
    r"|(?:months|اشهر|شهور)\s+(?:(?:القادمة|المقبلة|الجاية|التاليه|التالية)\s+)?(?:ال)?("
    + COUNT
    + r")(?:ة|ه)?(?!\w)"
    r"|شهرين|شهران|سنة كاملة|عام كامل"
)
DATE_PATTERN = r"(?<![a-z])(" + "|".join(MONTHS + AR) + r")(?![a-z])(?:\s+(20\d\d))?"
HOLD = r"(?:ثبات|ثابت|ثبت|بقاء|تثبيت|دون تغيير|لم تتغير|unchanged|hold|constant|same level|flat|keep|remain|stay|no change)"


def duration(text):
    match = re.search(DURATION, normalize(text))
    if not match:
        return None
    key = match[1] or match[2]
    if not key:
        return 2 if "شهر" in match[0] else 12
    return int(key) if key.isdigit() else COUNTS[key]


def named(text, period):
    year = int(period[:4])
    pairs = []
    for m in re.finditer(DATE_PATTERN, normalize(text)):
        key = m[1]
        month = (AR if key in AR else MONTHS).index(key) + 1
        pairs.append(f"{int(m[2] or year):04d}-{month:02d}")
    return list(dict.fromkeys(pairs))


def horizon(text, s):
    dates = named(text, s["end"])
    month = duration(text)
    if month is None and dates and dates[-1] > s["end"][:7]:
        current = date.fromisoformat(s["end"])
        start = date.fromisoformat(dates[-1] + "-01")
        month = (start.year - current.year) * 12 + start.month - current.month
    if month is None:
        return 1
    if not 1 <= month <= 12:
        raise ValueError
    return month


def amount(text):
    cleaned = re.sub(DATE_PATTERN, "", text).strip().removesuffix(".")
    nums = re.findall(
        r"(?<![\d.])(\d+(?:\.\d{1,2})?)(?![\d.])\s*(k\b|الف|thousand)?", cleaned
    )
    if len(nums) != 1 or re.search(r"-\s*\d|million|مليون|%", cleaned):
        return None
    v = D(nums[0][0]) * (100000 if nums[0][1] else 100)
    return int(v) if 0 < v <= 10**12 else None


def checkpoints(gap):
    # Cumulative monthly plan, exact remainder at the final checkpoint.
    return [(max(0, gap) * part + 2) // 4 for part in range(1, 5)]


def goal(s, target):
    gap = target - s["profit"]

    def rate(v):
        return finance.ratio(max(gap, 0), v)

    return {
        "target": target,
        "gap": gap,
        "checkpoints": checkpoints(gap),
        "priceRate": rate(s["revenue"]),
        "cutRate": rate(s["expenses"]),
        "splitSales": max(0, gap) // 2,
        "splitCut": max(0, gap) - max(0, gap) // 2,
    }


OBJECTIVES = {"marginGoal", "costGoal", "reserveGoal"}


def objective(s, kind, text, previous):
    # Cash coverage is a level. Percentage targets apply to recorded sales or costs.
    if kind == "reserveGoal":
        value = duration(text)
    else:
        matches = re.findall(
            r"(?<![\d.\-])(\d+(?:\.\d{1,2})?)\s*" + interpreter.PERCENT, text
        )
        value = int(D(matches[0]) * 100) if len(matches) == 1 else None
    if value is None and previous.get("kind") == kind and not re.search(r"\d", text):
        value = previous["value"]
    if (
        not value
        or value > (120 if kind == "reserveGoal" else 10000)
        or s["start"][:7] != s["end"][:7]
    ):
        raise ValueError
    if kind == "reserveGoal":
        target = s["expenses"] * value
        current = s["cash"]
    elif kind == "marginGoal":
        if s["revenue"] <= 0:
            raise ValueError
        target = round_minor(D(s["revenue"]) * value / 10000)
        current = s["profit"]
    else:
        current = s["expenses"]
        target = current - round_minor(D(current) * value / 10000)
    gap = max(0, current - target if kind == "costGoal" else target - current)
    return {
        "kind": kind,
        "value": value,
        "current": current,
        "target": target,
        "gap": gap,
        "checkpoints": checkpoints(gap),
        "half": gap // 2,
        "rest": gap - gap // 2,
    }


def runway(s, months):
    need = months * s["expenses"]
    return {
        "months": months,
        "required": need,
        "remaining": s["cash"] - need,
        "coverage": finance.ratio(s["cash"], s["expenses"], 1),
    }


def categories(s):
    new, old = s["categories"], s["previous"]["categories"]
    data = [
        {"category": k, "amount": new.get(k, 0), "delta": new.get(k, 0) - old.get(k, 0)}
        for k in sorted(set(new) | set(old))
    ]
    if sum(x["delta"] for x in data) != s["expenses"] - s["previous"]["expenses"]:
        raise ArithmeticError
    return sorted(data, key=lambda x: -abs(x["delta"]))


def performance(s):
    return {
        k: {
            "delta": s[k] - s["previous"][k],
            "growth": finance.ratio(s[k] - s["previous"][k], s["previous"][k]),
        }
        for k in ("profit", "revenue", "expenses", "cash")
    }


def project(s, text, stress=False, prior_months=None, prior_stress=None):
    text = normalize(text)
    months = (
        prior_months
        if prior_months and not duration(text) and not named(text, s["end"])
        else horizon(text, s)
    )
    history = s["trend"][-3:]
    if not stress and (len(history) != 3 or not s["forecast"]):
        return None

    def avg(k):
        return round_minor(D(sum(row[k] for row in history)) / len(history))

    if stress:
        # Apply deltas once to the selected month and repeat the stressed run rate.
        phrase = re.sub(DURATION, "", re.sub(DATE_PATTERN, "", text))
        if prior_stress:
            changes = prior_stress["basis"]
            change = Change.model_validate(
                {
                    "price": 0,
                    "volume": 0,
                    "cost": 0,
                    "added": 0,
                    "purchase": 0,
                    "funding": 0,
                    **changes,
                }
            )
        else:
            changes, _, change = interpreter.changes(phrase, {}, None)
        hold = prior_stress["hold"] if prior_stress else constraints(text)
        if len(set(changes) & {"revenue", "volume"}) > 1:
            raise ValueError
        modeled = simulate(change, s, cost_volume=D(0) if hold else None)
        revenue, expenses = modeled["revenue"], modeled["expenses"]
        flow = revenue - expenses
        variants = {"stress": 0}
    else:
        changes = {}
        revenue = avg("revenue")
        expenses = revenue - avg("profit")
        flow = avg("operating")
        variants = {"low": -10, "base": 0, "high": 10}
    series = {}
    for name, d in variants.items():
        delta = round_minor(D(revenue) * d / 100)
        rows = []
        for i in range(1, months + 1):
            rows.append(
                {
                    "period": finance.shift(
                        date.fromisoformat(s["end"]), i
                    ).isoformat()[:7],
                    "revenue": revenue + delta,
                    "expenses": expenses,
                    "profit": revenue + delta - expenses,
                    "operating": flow + delta,
                    "cash": s["cash"] + i * (flow + delta),
                }
            )
        series[name] = rows
    main = series["stress" if stress else "base"]
    return {
        "months": months,
        "projection": series,
        "basis": changes,
        "hold": hold if stress else False,
        "openingCash": s["cash"],
        "firstShortfall": next(
            (row["period"] for row in main if row["cash"] < 0), None
        ),
        "values": {k: main[-1][k] for k in ("profit", "cash")},
    }


def ratios(s):
    return {
        "perHundred": round_minor(D(10000) * s["profit"] / s["revenue"])
        if s["revenue"] > 0
        else None,
        "expenseRatio": finance.ratio(s["expenses"], s["revenue"]),
    }


def constraints(text):
    return bool(
        re.search(HOLD, text) and re.search(interpreter.FIELDS["expenses"], text)
    )
