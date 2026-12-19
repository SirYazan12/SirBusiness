from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import Field

from .finance import calculate, period, ratio, shift
from .store import Model


class Goal(Model):
    metric: Literal[
        "revenue",
        "expenses",
        "profit",
        "cash",
        "supplies",
        "packaging",
        "payroll",
        "rent",
        "utilities",
        "marketing",
        "other",
    ]
    amount: Decimal = Field(gt=0, le=100000000, decimal_places=2)


def monitor(rows, key, s):
    _, end, _ = period(key)
    history = [calculate(rows, shift(end, -i), shift(end, 1 - i)) for i in (3, 2, 1)]
    complete = all(m["revenue"] > 0 and m["expenses"] > 0 for m in history)
    s["forecast"] = None
    s["score"] = None
    if complete:
        avg = int(
            (Decimal(sum(m["operating"] for m in history)) / 3).quantize(
                1, ROUND_HALF_UP
            )
        )
        s["forecast"] = {
            "average": avg,
            "runway": ratio(s["cash"], -avg, 1) if s["cash"] > 0 else 0,
            "balances": [s["cash"] + i * avg for i in range(1, 7)],
        }
        if (
            s["growth"].get("revenue") is not None
            and s["margin"] is not None
            and s["debt"] >= 0
        ):
            s["score"], s["scoreDetails"] = grade(s)
            s["scoreTotal"] = sum(s["score"].values())
            start, _, prev = period(key)
            previous = calculate(rows, prev, start)
            previous["targets"] = {}
            prior = calculate(
                rows,
                shift(
                    prev, -((start.year - prev.year) * 12 + start.month - prev.month)
                ),
                prev,
            )
            previous["growth"] = {
                "revenue": ratio(
                    previous["revenue"] - prior["revenue"], prior["revenue"]
                )
            }
            if (
                previous["growth"]["revenue"] is not None
                and previous["margin"] is not None
                and previous["debt"] >= 0
                and all(
                    calculate(rows, shift(start, -i), shift(start, 1 - i))[k] > 0
                    for i in (1, 2, 3)
                    for k in ("revenue", "expenses")
                )
            ):
                s["previousCore"] = sum(grade(previous)[0].values())
                s["currentCore"] = sum(grade({**s, "targets": {}})[0].values())


def grade(s):
    # Linear partial credit between each floor and full-score threshold.
    goal = s["targets"].get("expenses")
    dimensions = {
        "margin": (s["margin"], 0, 25, 25),
        "working": (ratio(s["working"], s["expenses"]), 0, 300, 20),
        "operating": (ratio(s["operating"], s["revenue"]), 0, 30, 25),
        "revenue": (s["growth"]["revenue"], -15, 20, 15),
    }
    if goal:
        dimensions["expenses"] = (100 - goal["used"], -20, 10, 15)
    total = sum(x[-1] for x in dimensions.values())
    detail = {}
    points = {}
    for k, (value, low, high, weight) in dimensions.items():
        fraction = max(
            Decimal(0), min(Decimal(1), (Decimal(str(value)) - low) / (high - low))
        )
        cap = round(weight * 100 / total)
        detail[k] = {"value": value, "floor": low, "full": high, "weight": cap}
        points[k] = int((fraction * cap).quantize(1, ROUND_HALF_UP))
    return points, detail


class Projection(Model):
    interval: Literal["weeks", "months"]
    horizon: int = Field(ge=1, le=24)
    adjustment: Decimal = Field(ge=-100000000, le=100000000, decimal_places=2)


def forecast(rows, key, s, projection):
    from datetime import timedelta

    _, end, _ = period(key)
    weekly = projection.interval == "weeks"
    start = end - timedelta(days=28) if weekly else shift(end, -3)
    periods = 4 if weekly else 3
    group = calculate(rows, start, end)
    if not group["revenue"] or not group["expenses"]:
        return None
    average = int((Decimal(group["operating"]) / periods).quantize(1, ROUND_HALF_UP))
    delta = average + int(projection.adjustment * 100)
    return {
        "average": average,
        "flow": delta,
        "runway": ratio(s["cash"], -delta, 1) if s["cash"] > 0 else 0,
        "balances": [
            {
                "date": (
                    (end + timedelta(weeks=i) if weekly else shift(end, i))
                    - timedelta(days=1)
                ).isoformat(),
                "cash": s["cash"] + delta * i,
            }
            for i in range(1, projection.horizon + 1)
        ],
    }
