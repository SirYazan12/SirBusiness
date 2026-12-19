"""Rebuild hypothetical membership projections. Never reads the user database."""

import csv
import json
from decimal import ROUND_CEILING, ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "portfolio"


def show(v):
    return v.quantize(D(".01"), ROUND_HALF_UP) if isinstance(v, D) else v


def model(a):
    if not all(
        0 <= a[k] <= 1
        for k in ["activate", "convert", "annual", "churn", "business", "fees", "tax"]
    ) or any(v < 0 for v in a.values()):
        raise ValueError("Rates must be fractions and inputs nonnegative")
    pro = a["proMonthly"] * (1 - a["annual"]) + a["proAnnual"] * a["annual"] / 12
    business = (
        a["businessMonthly"] * (1 - a["annual"])
        + a["businessAnnual"] * a["annual"] / 12
    )
    arpu = pro * (1 - a["business"]) + business * a["business"]
    fixed = a["hosting"] + a["marketing"] + a["fixedSupport"]
    contribution = arpu * (1 - a["fees"] - a["tax"]) - a["ai"] - a["variableSupport"]
    subs = a["opening"]
    for month in range(1, int(a["months"]) + 1):
        leads = a["leads"] * (1 + a["leadGrowth"]) ** (month - 1)
        trials = leads * a["activate"]
        new = trials * a["convert"]
        lost = subs * a["churn"]
        subs = subs - lost + new
        gross = arpu * subs
        net = gross * (1 - a["tax"] - a["fees"])
        costs = fixed + subs * (a["ai"] + a["variableSupport"])
        result = {
            "Month": month,
            "Acquired": leads,
            "Trials": trials,
            "NewPaid": new,
            "Lost": lost,
            "Subscribers": subs,
            "Annual": subs * a["annual"],
            "Monthly": subs * (1 - a["annual"]),
            "Business": subs * a["business"],
            "Pro": subs * (1 - a["business"]),
            "MRR": gross,
            "ARR": 12 * gross,
            "Gross": gross,
            "Net": net,
            "OperatingCosts": costs,
            "Contribution": subs * contribution,
            "OperatingResult": net - costs,
            "BreakEven": (fixed / contribution).to_integral_value(
                rounding=ROUND_CEILING
            )
            if contribution > 0
            else None,
            "CAC": a["marketing"] / new if new else None,
            "LTV": contribution / a["churn"] if a["churn"] else None,
        }
        yield {k: show(v) for k, v in result.items()}


def generate():
    config = json.loads(
        (BASE / "assumptions.json").read_text(), parse_float=D, parse_int=D
    )
    with (BASE / "hypothetical.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = None
        for scenario, values in config["cases"].items():
            for row in model(config["common"] | values):
                if not writer:
                    writer = csv.DictWriter(f, ["Case", *row])
                    writer.writeheader()
                writer.writerow({"Case": scenario, **row})


if __name__ == "__main__":
    generate()
