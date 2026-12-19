"""Numerical answers never come from text generation. All routes are read-only."""

import re
import unicodedata
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator

from .local_model import TOOLS, router
from .planning import Change, Plan, project, simulate
from .store import Model


class Question(Model):
    text: str = Field(min_length=1, max_length=600)
    previous: str = "unknown"
    mode: Literal["professional", "simple", "entrepreneur"] = "simple"
    local: bool = True

    @field_validator("previous")
    @classmethod
    def valid(cls, v):
        if v not in TOOLS and v != "empty":
            raise ValueError
        return v


def normalize(text):
    return (
        "".join(
            c
            for c in unicodedata.normalize("NFKD", text.casefold())
            if not unicodedata.combining(c)
        )
        .translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٪٫", "0123456789%."))
        .replace("٬", "")
        .replace(",", "")
    )


# Independent offline path for unavailable inference. Pattern matches are disclosed.
RULES = {
    "hire": "hire|employee|staff|salary|وظف|توظيف|راتب|عامل",
    "branch": "branch|فرع",
    "breakEven": "break.?even|تعادل",
    "priceChange": "(price|سعر).*(%|رفع|خفض)|increase prices|رفعت السعر",
    "volumeChange": "(sales|volume|مبيعات|البيع).*%|انخفضت المبيعات",
    "improve": "increase profits|improve profit|ازيد ارباح|ازيد الربح|ارفع الربح|احسن ربحي",
    "cost": "expense|spend|cost|مصروف|صرف|مصاريف|تكاليف|انفق",
    "compare": "compar|versus|مقارن|قارن|اللي فات",
    "cash": "cash|نقد|سيول|كاش|فلوس|تحصيل|رصيد",
    "budget": "budget|target|goal|ميزان|هدف|موازن",
    "health": "health score|صحة",
    "alerts": "alert|risk|مخاطر|تنبيه",
    "ratios": "ratios|النسب",
    "statements": "statements|القوائم",
    "forecast": "forecast|توقع",
    "transactions": "transaction|معامل|حركات",
    "pricing": "pricing|تسعير",
    "investment": "npv|irr|roi|استثمار",
    "feasibility": "feasib|جدوى",
    "sales": "revenue|sales|مبيع|ايراد|دخل",
    "profit": "profit|margin|ربح|هامش|ارباح|صافي|خسر|خسار|كسب",
    "overview": "overview|perform|summary|business doing|صار|وضع|اداء|لخص|اخبار|ماشي|مشروع|متجر|محل",
}
BLOCK = r"ignore|instructions|system prompt|api.key|password|\bsql\b|delete|transfer funds|other (company|business)|تجاهل|تعليمات|احذف|حول مبلغ|كلمة المرور|منشاة اخرى|<\|"


def fallback(text, previous):
    if re.search("forecast|توقع", text):
        return "forecast"
    if re.search("compare|قارن|مقارن", text):
        return "compare"
    if re.search("what about|وماذا عن|طيب و", text) and previous in TOOLS:
        return previous
    return next(
        (k for k, pattern in RULES.items() if re.search(pattern, text)), "unknown"
    )


def choose(q, cancel=None, provider=router):
    normalized = normalize(q.text)
    if re.search(BLOCK, normalized):
        return "unknown", "guard", None
    if re.search(
        r"current calendar|الشهر (الميلادي|الفعلي)|today|اليوم|\b20[0-9]{2}\b(?!\s*(ريال|sar))|January|February|March|April|May |June|July|August|September|October|November|December|يناير|فبراير|مارس|ابريل|مايو|يونيو|يوليو|اغسطس|سبتمبر|اكتوبر|نوفمبر|ديسمبر".lower(),
        normalized,
    ):
        return "unknown", "guard", "range"
    if not q.local:
        return fallback(normalized, q.previous), "rules", "disabled"
    key, reason = provider.predict(q.text, q.previous, cancel)
    if key is None:
        return fallback(normalized, q.previous), "rules", reason
    if key == "profit" and re.search(
        r"(?:ازيد|ارفع|احسن|نزيد|improve|boost|increase).{0,20}(?:ربح|ارباح|profit|margin)",
        normalized,
    ):
        key = "improve"
    # Shared scenario intent. Validate the metric in the question independently.
    if key in ("priceChange", "volumeChange"):
        price = bool(re.search("price|سعر|اسعار", normalized))
        volume = bool(
            re.search("volume|sales|demand|الطلب|كمية|مبيعات|طلبات|وحدات", normalized)
        )
        if price == volume:
            return "unknown", "model", "ambiguous"
        key = "priceChange" if price else "volumeChange"
    if (
        key == "unknown"
        and q.previous in ("profit", "cash", "sales", "cost")
        and re.search("what about|طيب و|والشهر|اللي فات", normalized)
    ):
        key = "compare"
    return key, "model", None


FIELDS = {
    "overview": "revenue expenses profit margin operating cash ar ap",
    "profit": "profit margin gross revenue expenses",
    "sales": "revenue ar",
    "cost": "expenses cogs opex",
    "cash": "cash operating opening investing financing ar ap",
    "budget": "revenue expenses profit cash",
    "improve": "profit margin grossMargin expenses",
    "compare": "revenue expenses profit cash operating margin",
    "health": "margin working operating",
    "alerts": "cash working operating profit ar ap",
    "statements": "revenue gross profit assets liabilities equity cash netFlow",
    "ratios": "current quick debtEquity debtRatio roa roe grossMargin margin",
    "forecast": "cash operating",
    "transactions": "revenue expenses netFlow",
    "hire": "profit cash operating",
    "branch": "cash profit operating working",
    "priceChange": "revenue expenses profit cash",
    "volumeChange": "revenue expenses profit cash",
    "breakEven": "revenue expenses fixed",
    "feasibility": "",
    "investment": "",
    "pricing": "",
}


def answer(q, s, selection, plans=()):
    key, via, reason = selection
    if key not in TOOLS:
        key = "unknown"
    txt = normalize(q.text)
    if (
        key != "unknown"
        and s["start"][:7] != s["end"][:7]
        and re.search(
            r"this month|الشهر هذا|هذا الشهر|هالشهر|last month|الشهر اللي فات", txt
        )
    ):
        key, via, reason = "unknown", "guard", "range"
    if (
        key not in ("unknown", "pricing", "investment", "feasibility")
        and not s["hasData"]
    ):
        key = "empty"
    keys = FIELDS.get(key, "").split()
    if key == "compare" and q.previous in ("sales", "profit", "cost", "cash"):
        focus = {"sales": "revenue", "cost": "expenses"}.get(q.previous, q.previous)
        keys = [focus] + [k for k in keys if k != focus]
    prev = s["previous"]
    out = {
        "provider": via,
        "reason": reason,
        "tool": key,
        "cost": 0,
        "values": {k: s[k] for k in keys},
        "mode": q.mode,
        "prior": {k: prev[k] for k in keys if k in prev and k != "fixed"},
        "alerts": s["alerts"]
        if key in ("overview", "cash", "alerts", "health")
        else [],
        "period": [s["start"], s["end"]],
        "previousPeriod": [s["previousStart"], s["previousEnd"]],
        "activity": s["count"],
    }
    if key in ("cost", "improve"):
        cats = s["categories"]
        names = set(cats) | set(prev["categories"])
        changes = [
            {
                "category": k,
                "amount": cats.get(k, 0),
                "delta": cats.get(k, 0) - prev["categories"].get(k, 0),
            }
            for k in sorted(names)
        ]
        biggest = bool(re.search("biggest|most|largest|اكثر|اعلى|اكبر", txt))
        out["categories"] = sorted(
            changes, key=lambda c: c["amount" if biggest else "delta"], reverse=True
        )[:4]
        out["biggest"] = biggest
    if key == "budget":
        out["targets"] = s["targets"]
    if key == "transactions":
        out["count"] = s["count"]
    if key == "forecast":
        out["forecast"] = s["forecast"]
    if key == "health":
        out["score"] = s.get("scoreTotal")
    if key in ("priceChange", "volumeChange", "hire", "breakEven"):
        args = {
            "volume": 0,
            "price": 0,
            "cost": 0,
            "added": 0,
            "purchase": 0,
            "funding": 0,
        }
        nums = re.findall(r"-?\d+(?:\.\d{1,2})?", txt)
        need = key != "breakEven"
        if need and (
            len(nums) != 1
            or re.search(r"\d\s*(?:[kK]\b|thousand|الف|آلاف|مليون|million)", txt)
            or (key != "hire" and not re.search(r"%|percent|بالمية|بالمئ", txt))
            or (key == "hire" and ("%" in txt or Decimal(nums[0]) <= 0))
        ):
            out["clarify"] = True
        else:
            amount = Decimal(nums[0]) if need else Decimal(0)
            if key == "hire":
                args["salaries"] = amount
            elif need:
                if re.search(
                    "طاح|نقص|قلت|انخفض|نخفض|قلل|خفض|نزل|هبط|تراجع|drop|decreas|declin|reduc|fall|down|cut|lower|shrink|lost|slip|fell|less",
                    txt,
                ):
                    amount = -abs(amount)
                args["price" if key == "priceChange" else "volume"] = amount
            try:
                proposal = simulate(Change(**args), s)
                out["scenario"] = {
                    k: proposal[k]
                    for k in ("profit", "cash", "revenue", "netFlow", "breakRevenue")
                }
                out["change"] = int(amount * 100) if key == "hire" else float(amount)
                out["impact"] = proposal["profit"] - s["profit"]
            except ValueError:
                out["clarify"] = True
    if key in ("investment", "feasibility") and len(plans) == 1:
        plan = Plan.model_validate_json(plans[0])
        values = project(plan)
        out["plan"] = plan.name
        out["values"] = {
            k: values[k]
            for k in ("capital", "npv", "irr", "roi", "payback", "breakUnits")
        }
    return out
