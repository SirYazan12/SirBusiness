"""Accrual journal and cash bridge. All monetary arguments in minor units."""

from collections import Counter
from datetime import date, timedelta
from decimal import ROUND_HALF_UP
from decimal import Decimal as D


def ratio(a, b, scale=100):
    if b <= 0:
        return None
    return float((D(a) * scale / D(b)).quantize(D(".01"), ROUND_HALF_UP))


def shift(d, months):
    y, m = divmod(d.year * 12 + d.month - 1 + months, 12)
    return date(y, m + 1, 1)


def repeat_month(d, i):
    start = shift(d, i)
    return min(start + timedelta(days=d.day - 1), shift(start, 1) - timedelta(days=1))


def period(key):
    d = date.fromisoformat(key[:4] + "-01-01")
    if not 2000 <= d.year <= 2099:
        raise ValueError
    step = 12
    if len(key) == 7:
        if key[5] == "Q":
            q = int(key[-1])
            if q not in range(1, 5):
                raise ValueError
            d = shift(d, 3 * (q - 1))
            step = 3
        else:
            d = date.fromisoformat(key + "-01")
            step = 1
    return d, shift(d, step), shift(d, -step)


# Each leg is a debit followed by an equal credit.
PAIRS = {
    "sale": ("ar", "revenue"),
    "cost": ("cogs", "ap"),
    "expense": ("opex", "ap"),
    "capital": ("cash", "capital"),
    "draw": ("draw", "cash"),
    "loan": ("cash", "debt"),
    "repay": ("debt", "cash"),
    "asset": ("equipment", "cash"),
}


def postings(r):
    k, n = r["kind"], r["cents"]
    yield r["day"], *PAIRS[k], n, ("investing" if k == "asset" else "financing")
    if r["paid"] and k in ("sale", "cost", "expense"):
        yield (
            r["paid"],
            *(("cash", "ar") if k == "sale" else ("ap", "cash")),
            n,
            "operating",
        )


def calculate(rows, start, end):
    a, z = start.isoformat(), end.isoformat()
    before, after, flow, cats = Counter(), Counter(), Counter(), Counter()
    daily = {}
    day = start
    while day < end:
        daily[day.isoformat() if (end - start).days <= 31 else day.isoformat()[:7]] = (
            Counter()
        )
        day += timedelta(days=1)
    for r in rows:
        if r["day"] >= z:
            continue
        for dt, dr, cr, n, kind in postings(r):
            if dt >= z:
                continue
            after[dr] += n
            after[cr] -= n
            if dt < a:
                before[dr] += n
                before[cr] -= n
                continue
            group = daily[dt if dt in daily else dt[:7]]
            cash = n * ((dr == "cash") - (cr == "cash"))
            flow[kind] += cash
            group["cash"] += cash
            if kind == "operating":
                group["operating"] += cash
            if cr == "revenue":
                group["revenue"] += n
            if dr in ("cogs", "opex"):
                group["expenses"] += n
                cats[r["category"]] += n
                if r["fixed"]:
                    flow["fixed"] += n

    def balance(b):
        return (
            b["cash"] + b["ar"] + b["equipment"],
            -b["ap"] - b["debt"],
            -b["capital"] - b["draw"] - b["revenue"] - b["cogs"] - b["opex"],
        )

    assets, liabilities, equity = balance(after)
    first, _, eq = balance(before)
    change = lambda k: after[k] - before[k]
    rev, cost, op = -change("revenue"), change("cogs"), change("opex")
    profit = rev - cost - op
    series = []
    cash = before["cash"]
    for dt, v in daily.items():
        cash += v["cash"]
        series.append(
            {
                "day": dt,
                "revenue": v["revenue"],
                "expenses": v["expenses"],
                "profit": v["revenue"] - v["expenses"],
                "cash": cash,
                "operating": v["operating"],
                "netFlow": v["cash"],
            }
        )
    if not (
        assets == liabilities + equity
        and cash == after["cash"]
        and cash - before["cash"]
        == sum(flow[k] for k in ("operating", "investing", "financing"))
    ):
        raise ArithmeticError("unreconciled ledger")
    return dict(
        revenue=rev,
        cogs=cost,
        gross=rev - cost,
        expenses=cost + op,
        opex=op,
        profit=profit,
        quick=ratio(cash + after["ar"], -after["ap"], 1),
        margin=ratio(profit, rev),
        grossMargin=ratio(rev - cost, rev),
        opening=before["cash"],
        cash=cash,
        netFlow=cash - before["cash"],
        ar=after["ar"],
        ap=-after["ap"],
        equipment=after["equipment"],
        debt=-after["debt"],
        assets=assets,
        liabilities=liabilities,
        equity=equity,
        working=cash + after["ar"] + after["ap"],
        current=ratio(cash + after["ar"], -after["ap"], 1),
        debtEquity=ratio(-after["debt"], equity, 1),
        debtRatio=ratio(liabilities, assets),
        roa=ratio(2 * profit, assets + first),
        roe=ratio(2 * profit, equity + eq),
        series=series,
        categories=dict(cats),
        **{k: flow[k] for k in ("operating", "investing", "financing", "fixed")},
    )


def review(rows, key, targets):
    start, end, prev = period(key)
    s = calculate(rows, start, end)
    last = calculate(rows, prev, start)
    s["growth"] = {
        k: ratio(s[k] - last[k], last[k])
        for k in ("revenue", "expenses", "profit", "cash", "margin")
        if s[k] is not None and last[k] is not None
    }
    actual = {
        **s["categories"],
        **{k: s[k] for k in ("expenses", "revenue", "profit", "cash")},
    }
    s["targets"] = {
        k: {
            "limit": n,
            "actual": actual.get(k, 0),
            "variance": actual.get(k, 0) - n,
            "used": ratio(actual.get(k, 0), n),
        }
        for k, n in targets.items()
    }
    s["alerts"] = [
        k
        for k, trigger in {
            "shortage": s["cash"] < 0,
            "loss": s["profit"] < 0,
            "decline": (s["growth"].get("revenue") or 0) < -10,
            "spending": (s["growth"].get("expenses") or 0) > 20,
            "over": any(
                g["variance"] > 0
                for k, g in s["targets"].items()
                if k not in ("revenue", "cash", "profit")
            ),
            "squeeze": last["margin"] is not None
            and s["margin"] is not None
            and last["margin"] - s["margin"] >= 5,
            "burn": s["operating"] < 0,
            "collect": s["ar"] > 0,
            "due": s["ap"] > 0,
            "liquidity": s["working"] < 0,
            "missed": any(
                g["variance"] < 0
                for k, g in s["targets"].items()
                if k in ("revenue", "profit", "cash")
            ),
            "negativeDebt": s["debt"] < 0,
        }.items()
        if trigger
    ]
    s.update(
        start=start.isoformat(),
        end=(end - timedelta(days=1)).isoformat(),
        previous={
            k: last[k]
            for k in (
                "revenue",
                "expenses",
                "profit",
                "cash",
                "operating",
                "margin",
                "working",
                "fixed",
                "netFlow",
                "categories",
                "gross",
                "ap",
                "ar",
            )
        },
        previousStart=prev.isoformat(),
        previousEnd=(start - timedelta(days=1)).isoformat(),
    )
    return s
