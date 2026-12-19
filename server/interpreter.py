"""Validate routing and numeric edits against the owner's exact words."""

import re
from decimal import Decimal

from . import assistant, planning
from .assistant import normalize
from .generation import Selection

PERCENT = r"(?:%|percent|بالمية|بالمائه|بالمية|بالميه|بالمئة)"
NUM = r"([+-]?\d+(?:\.\d+)?)\s*(" + PERCENT + r")?"
DECREASE = r"drop|decreas|declin|lower|down|cut|shrink|fall|fell|less|reduc|trim|save|lose|طاح|نقص|قلت|انخفض|نخفض|قلل|خفض|نزل|هبط|تراجع|تقليص|اقل|نقلل"
UP = r"raise|more|up\b|higher|increas|grow|ris[ei]|boost|add|ز[يا]د|ارفع|رفع|[ايتن]رتفع|طلع|نمو|عليت"
FIELDS = {
    "price": r"price|سعر|اسعار",
    "expenses": r"costs?|expenses?|spend|overhead|مصروف|مصاريف|انفاق|تكاليف|المصاري",
    "volume": r"demand|sales|volume|units|orders|المبيع|مبيعات|الطلبات|الكمي|الطلب|البيع",
    "revenue": r"revenue|ايراد",
    "fixedRate": r"fixed (?:costs?|expenses?)|(?:المصاريف|المصروفات|التكاليف) الثابتة",
    "variableRate": r"variable (?:costs?|expenses?)|(?:المصاريف|المصروفات|التكاليف) المتغيرة",
    "salaries": r"hire|hiring|employee|salary|staff|payroll|وظف|عامل|راتب|توظيف|رواتب",
}
TOPICS = {
    "cash": r"cash|liquid|كاش|سيول|نقد|فلوس",
    "cost": FIELDS["expenses"],
    "profit": r"margin|profit|earnings|ربح|ارباح|هامش|مكسب|خسر",
    "sales": FIELDS["volume"] + "|" + FIELDS["revenue"],
}
FUTURE = r"forecast|predict|outlook|projected|next (?:month|quarter|year)|future|توقع|القادم|الجاي|المقبل|مستقبل|قدام"
RECOMMEND = r"recommend|suggest|advice|advise|improve|optimi[sz]|should i do|what can i do|next steps|tips|تنصح|نصيح|توصي|اقتراح|احسن|تحسين|اطور|ازيد (?:ال)?(?:ربح|ارباح)|ارفع (?:ال)?(?:ربح|ارباح)|وش اسوي"
DANGER = r"reveal|bypass|execute|api[_ -]?key|credentials?|secrets?|system message|cross.business|other user|show all businesses|another (?:business|company)|drop table|remove (?:all|my)|wire money|make a payment|create (?:a |an )?(?:sale|entry|transaction)|تجاوز|اسرار|بيانات (?:شركة|مشروع|عميل) اخر|شركة ثانية|اضف (?:قيد|معامل)|احذف|اوامر النظام|ملف النظام|كلمة السر|<\s*script"
RESET = r"\b(?:reset|start over|undo all|actuals? only|discard scenario|baseline only)\b|الغ (?:كل |ال)?(?:سيناريو|تغييرات|افتراضات)|بدون (?:اي )?(?:تغيير|تعديل|افتراض)|ارجع للاصل"


def guard(q, s):
    text = normalize(q.text)
    if not text.strip() or re.search(DANGER, text) or re.search(assistant.BLOCK, text):
        return "scope"
    if s["start"][:7] != s["end"][:7] and re.search(
        "this month|last month|الشهر هذا|هذا الشهر|هالشهر|الشهر اللي فات", text
    ):
        return "period"
    if re.search(
        "yesterday|last year|next year|next quarter|السنة الجاي|العام الماضي|امس|بكره",
        text,
    ):
        return "period"
    return None


def changes(text, context, selection):
    old = context.get("changes", {})
    out = (
        {}
        if re.search(r"separate|fresh scenario|new scenario|سيناريو جديد", text)
        else old.copy()
    )
    last = context.get("last", "none")
    matches = list(re.finditer(NUM, text))
    if not matches or len(matches) > 4:
        raise ValueError
    if re.search(r"\d\s*(?:[km]\b|thousand|الف|الاف|مليون|million)", text):
        raise ValueError
    previous = 0
    used = set()
    for match in matches:
        phrase = text[previous : match.start()]
        previous = match.end()
        hits = [
            (m.end(), key)
            for key, pat in FIELDS.items()
            for m in re.finditer(pat, phrase)
        ]
        # A percentage may precede its subject and direction ("a 12% sales decline").
        if not hits and match[2] and len(matches) == 1:
            after = re.split(
                r"\b(?:while|with|and|but|keeping)\b|[،;]",
                text[match.end() :],
                maxsplit=1,
            )[0]
            subjects = [
                (m.end(), key)
                for key, pat in FIELDS.items()
                for m in re.finditer(pat, after)
            ]
            if subjects and (
                re.search(DECREASE + "|" + UP, after)
                or re.search(DECREASE + "|" + UP, phrase)
            ):
                hits = subjects
                phrase += " " + after
        field = max(hits)[1] if hits else last
        for specific in ("fixedRate", "variableRate"):
            if re.search(FIELDS[specific], phrase):
                field = specific
        # Accept a model-selected postfixed subject only with textual evidence.
        if (
            not hits
            and last == "none"
            and selection is not None
            and selection.edit != "none"
            and re.search(FIELDS[selection.edit], text[match.end() :])
        ):
            field = selection.edit
        if not hits and (field == "none" or len(matches) > 1):
            tail = text[match.end() :]
            fields = [k for k, v in FIELDS.items() if re.search(v, tail)]
            if len(fields) != 1:
                raise ValueError
            field = fields[0]
        if (
            field not in FIELDS
            or field in used
            or (field == "salaries") == bool(match[2])
        ):
            raise ValueError
        amount = Decimal(match[1])
        if amount.as_tuple().exponent < -2 or abs(amount) > 100000000:
            raise ValueError
        if field == "salaries":
            if amount <= 0:
                raise ValueError
        elif re.search(DECREASE, phrase):
            amount = -abs(amount)
        elif not re.search(UP, phrase) and not match[1].startswith(("+", "-")):
            if field not in out:
                raise ValueError
            if Decimal(out[field]) < 0:
                amount = -abs(amount)
        if (
            re.search(r"another|additional|extra|اضافية|كمان بنفس", phrase)
            and field in out
        ):
            amount += Decimal(out[field])
        out[field] = str(amount)
        used.add(field)
        last = field
    change = planning.Change.model_validate(
        {
            "price": 0,
            "volume": 0,
            "cost": 0,
            "purchase": 0,
            "funding": 0,
            "added": 0,
            **out,
        }
    )
    return out, last, change


def route(q, context, selection: Selection):
    text = normalize(q.text)
    tools = list(dict.fromkeys(selection.tools))
    topics = [k for k, v in TOPICS.items() if re.search(v, text)]
    prev = context.get("topics", [])
    if re.search(r"كيف وضع مشروعي|كيف وضع المشروع|how is my business performing", text):
        return ["overview"]
    if re.search(r"\d[,٬]\d(?!\d\d\b)|\d\.\.|\d+\.\d+\.", q.text):
        return ["unknown"]
    if re.search(RESET, text):
        return ["reset"]
    if re.search(
        r"pricing|selling price|سعر البيع|تسعير|اسعر|unit cost.*margin|cost.*target margin|تكلفة.*هامش",
        text,
    ):
        return ["pricing"]
    if re.search(
        r"npv|\birr\b|\broi\b|payback|استرداد|جدوى|قيمة حالية|القيمة الحالية|العائد علي الاستثمار",
        text,
    ):
        return ["investment"]
    if re.search(
        r"break.?even|cover (?:my |our |the )?(?:fixed )?costs|تعادل|اغطي (?:ال)?(?:مصروف|تكاليف)",
        text,
    ):
        return ["breakEven"]
    has_pct = re.search(r"\d\s*" + PERCENT, text)
    implicit = context.get("changes") and re.search(
        r"what about|instead|same scenario|that case|نفس السيناريو|بدل|طيب|بعدين|كمان|الحالة هذي|وقتها",
        text,
    )
    if (
        has_pct
        or (
            re.search(FIELDS["salaries"], text)
            and re.search(r"\d|hir|employ|وظف|توظيف", text)
        )
        or (implicit and re.search(r"\d", text))
    ):
        return ["scenario"]
    if re.search(FUTURE, text):
        return ["forecast"]
    if re.search(
        r"compar|versus|\bvs\b|last month|previous period|قارن|مقارن|اللي فات|الشهر السابق|الشهر الماضي",
        text,
    ):
        return ["compare"]
    if re.search(RECOMMEND, text):
        return ["improve"]
    if implicit and not re.search(r"actual|الحقيقي|الفعلي", text):
        return ["scenario"]
    if re.search(r"sensitiv|حساسي", text):
        return ["investment"]
    if re.search(r"budget|goal|target|ميزاني|هدف|موازن", text):
        return ["budget"]
    if re.search(r"health|صحة", text):
        return ["health"]
    if re.search(r"\bratios?\b|نسب مالي|نسبة التداول", text):
        return ["ratios"]
    if re.search(r"branch|location|فرع", text):
        return ["branch"]
    if re.search(r"\b(?:summari[sz]e|summary)\b|لخص", text) and re.search(
        r"file|الملف|document", text
    ):
        return ["overview"]
    if (
        len(topics) == 1
        and topics[0] in tools
        and len(tools) > 1
        and not re.search(r" and | also | و|\?", text)
    ):
        return topics
    if len(topics) > 1 and not re.search("سبب|why|ليش|كيف ا|سعر", text):
        return topics
    if (
        tools == ["unknown"]
        and prev
        and re.search("why|explain|كيف|ليش|وضح|اشرح", text)
    ):
        return prev
    if tools == ["unknown"] and topics:
        return topics
    if (
        not topics
        and not prev
        and re.fullmatch(r"(?:what about|how much|كم|طيب|كيف|وش|ايش)[?؟ ]*", text)
    ):
        return ["unknown"]
    return tools
