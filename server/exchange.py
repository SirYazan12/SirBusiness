"""Small value-only CSV and Excel imports and localized workbook exports."""

import base64
import csv
import io
import zipfile
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from pydantic import Field

from . import accounts, store

COLUMNS = ["day", "paid", "kind", "category", "title", "amount", "fixed", "notes"]
AR = ["تاريخ القيد", "السداد", "النوع", "الفئة", "الوصف", "المبلغ", "ثابت", "ملاحظات"]
NAMES = dict(
    zip(
        [
            "sale",
            "cost",
            "expense",
            "capital",
            "draw",
            "loan",
            "repay",
            "asset",
            "sales",
            "online",
            "services",
            "supplies",
            "packaging",
            "payroll",
            "rent",
            "utilities",
            "marketing",
            "other",
            "owner",
            "finance",
            "equipment",
        ],
        [
            "إيراد",
            "تكلفة",
            "مصروف",
            "مساهمة",
            "سحب",
            "قرض",
            "سداد أصل القرض",
            "شراء أصل",
            "مبيعات",
            "إلكتروني",
            "خدمات",
            "مستلزمات",
            "تغليف",
            "رواتب",
            "إيجار",
            "مرافق",
            "تسويق",
            "أخرى",
            "المالك",
            "التمويل",
            "المعدات",
        ],
        strict=True,
    )
)
LABELS = {
    "revenue": "الإيرادات",
    "cogs": "تكلفة المبيعات",
    "gross": "مجمل الربح",
    "opex": "المصاريف التشغيلية",
    "expenses": "المصروفات",
    "profit": "صافي الربح",
    "opening": "النقد أول الفترة",
    "operating": "تدفق تشغيلي",
    "investing": "تدفق استثماري",
    "financing": "تدفق تمويلي",
    "netFlow": "صافي التدفق",
    "cash": "رصيد النقد",
    "assets": "الأصول",
    "liabilities": "الالتزامات",
    "equity": "حقوق الملكية",
}


class Upload(store.Model):
    format: Literal["csv", "xlsx"]
    content: str = Field(max_length=1400000)


class Document(Upload):
    format: Literal["txt", "pdf", "xlsx", "csv"]


def analyze(u):
    data = base64.b64decode(u.content, validate=True)
    if not 0 < len(data) <= 1000000:
        raise ValueError
    if u.format in ("csv", "xlsx"):
        records = read_file(data, u.format)
        revenue = sum(int(x.amount * 100) for x in records if x.kind == "sale")
        costs = sum(
            int(x.amount * 100) for x in records if x.kind in ("cost", "expense")
        )
        return {
            "count": len(records),
            "values": {
                "revenue": revenue,
                "expenses": costs,
                "profit": revenue - costs,
            },
            "preview": "\n".join(
                f"{x.day} · {x.title} · {x.amount}" for x in records[:8]
            ),
        }
    if u.format == "pdf":
        from pypdf import PdfReader

        if not data.startswith(b"%PDF-") or any(
            token in data
            for token in (
                b"/JS",
                b"/JavaScript",
                b"/Launch",
                b"/EmbeddedFile",
                b"/OpenAction",
            )
        ):
            raise ValueError
        pdf = PdfReader(io.BytesIO(data), strict=True)
        if pdf.is_encrypted or not 0 < len(pdf.pages) <= 10:
            raise ValueError
        text = "\n".join(p.extract_text() for p in pdf.pages)
        count = len(pdf.pages)
    else:
        text = data.decode("utf-8-sig")
        count = len(text.splitlines())
    if not text.strip() or "\x00" in text:
        raise ValueError
    return {"count": count, "preview": text[:1800], "truncated": len(text) > 1800}


class Batch(store.Model):
    records: list[store.Entry] = Field(min_length=1, max_length=500)


def safe(value):
    return (
        "'" + value
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
        else value
    )


def cell(v):
    if isinstance(v, datetime):
        return v.date().isoformat()
    return str(v if v is not None else "").strip()


def read_file(data, fmt):
    if len(data) > 1000000:
        raise ValueError
    if fmt == "csv":
        rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig")), strict=True))
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if len(infos) > 64 or sum(x.file_size for x in infos) > 4000000:
                raise ValueError
            for part in infos:
                if any(
                    x in part.filename.lower()
                    for x in ("vba", "externallink", "embedding", "activex", "macro")
                ):
                    raise ValueError
                payload = archive.read(part).lower()
                if b"<!doctype" in payload or b'targetmode="external"' in payload:
                    raise ValueError
        wb = load_workbook(io.BytesIO(data), read_only=True, keep_links=False)
        try:
            sh = wb.worksheets[0]
            if (
                len(wb.worksheets) != 1
                or sh.max_column != 8
                or not sh.max_row
                or sh.max_row > 501
            ):
                raise ValueError
            rows = []
            for line in sh:
                if any(c.data_type in ("f", "e") for c in line):
                    raise ValueError
                rows.append([cell(c.value) for c in line])
        finally:
            wb.close()
    if not 2 <= len(rows) <= 501 or rows[0] != COLUMNS:
        raise ValueError
    records = []
    for row in rows[1:]:
        obj = dict(zip(COLUMNS, row, strict=True))
        if any(safe(x) != x or "\x00" in x for x in row):
            raise ValueError
        obj["paid"] = obj["paid"] or None
        obj["fixed"] = obj["fixed"] or False
        records.append(store.Entry(**obj))
    return records


def ledger_rows(rows, s, ar=False):
    yield AR if ar else COLUMNS
    for r in reversed(rows):
        if s["start"] <= r["day"] <= s["end"]:
            yield [
                r["day"],
                r["paid"] or "",
                NAMES[r["kind"]] if ar else r["kind"],
                NAMES[r["category"]] if ar else r["category"],
                safe((r["arabic"] if ar else "") or r["title"]),
                Decimal(r["cents"]) / 100,
                r["fixed"],
                safe(r["notes"]),
            ]


def workbook(rows, s, business, period, ar):
    wb = Workbook()
    sh = wb.active
    sh.title = "الملخص" if ar else "Performance"
    sh.append([safe(business["ar" if ar else "name"]), period, business["currency"]])
    sh.append(
        [
            "بيانات تجريبية غير مدققة" if ar else "Unaudited demo",
            date.today().isoformat(),
        ]
    )
    sh.append(
        ["دخل بالاستحقاق وتدفقات فعلية" if ar else "Accrual income and settled cash"]
    )
    for k, v in LABELS.items():
        sh.append([v if ar else k, Decimal(s[k]) / 100])
    sh.append(["فحص الربح" if ar else "Profit check", "=ROUND(B4-B8-B9,2)"])
    sh.append(["فحص التدفقات" if ar else "Cash check", "=ROUND(B10+B11+B12+B13-B15,2)"])
    sh.append(["فحص المركز المالي" if ar else "Balance check", "=ROUND(B16-B17-B18,2)"])
    sh = wb.create_sheet("الأهداف" if ar else "Targets")
    sh.append(
        ["المؤشر", "الهدف", "الفعلي", "الفرق"]
        if ar
        else ["Metric", "Target", "Actual", "Variance"]
    )
    for k, v in s["targets"].items():
        sh.append(
            [
                LABELS.get(k, NAMES.get(k)) if ar else k,
                Decimal(v["limit"]) / 100,
                Decimal(v["actual"]) / 100,
                Decimal(v["variance"]) / 100,
            ]
        )
    sh = wb.create_sheet("المعاملات" if ar else "Transactions")
    for rec in ledger_rows(rows, s, ar):
        sh.append(rec)
    for sh in wb:
        sh.sheet_view.rightToLeft = ar
        sh.freeze_panes = "A2"
        for i, width in enumerate([35, 18, 22, 20, 36, 18, 12, 36][: sh.max_column], 1):
            sh.column_dimensions[get_column_letter(i)].width = width
        for c in sh[1]:
            c.fill = PatternFill("solid", fgColor="34453C")
            c.font = Font(color="FFFFFF", bold=True)
        for line in sh.iter_rows(min_row=2):
            for c in line:
                if c.data_type == "n" and c.column != 7:
                    c.number_format = "#,##0.00;[Red](#,##0.00);0.00"
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def study_workbook(plan, business, ar):
    from .planning import project

    def label(en, arabic):
        return arabic if ar else en

    book = Workbook()
    summary = book.active
    summary.title = label("Feasibility", "الجدوى")
    summary.append(
        [
            safe(business["ar" if ar else "name"]),
            safe(plan.name),
            business["currency"],
            date.today().isoformat(),
        ]
    )
    summary.append(
        [
            label(
                "Illustration only. Immediate settlement. Reserve returned in final month.",
                "مثال بسداد فوري واسترداد الاحتياطي في آخر شهر.",
            )
        ]
    )
    summary.append(
        [
            label("Case", "الحالة"),
            "NPV",
            "ROI %",
            label("IRR % monthly", "العائد الداخلي ٪ شهرياً"),
            label("Payback months", "أشهر الاسترداد"),
            label("Break-even units", "وحدات التعادل"),
        ]
    )
    for case, factor in [
        (label("Lower", "أقل"), "0.8"),
        (label("Base", "الأساس"), "1"),
        (label("Higher", "أعلى"), "1.2"),
    ]:
        values = project(plan, Decimal(factor))
        summary.append(
            [
                case,
                Decimal(values["npv"]) / 100,
                values["roi"],
                values["irr"],
                values["payback"],
                values["breakUnits"],
            ]
        )
        sheet = book.create_sheet(case)
        sheet.append(
            [
                label("Month", "الشهر"),
                label("Units", "الكمية"),
                label("Revenue", "الإيرادات"),
                label("Costs", "التكاليف"),
                label("Profit", "الربح"),
                label("Net flow", "صافي التدفق"),
                label("Cumulative", "التراكمي"),
                label("Check", "التحقق"),
            ]
        )
        sheet.append(
            [
                0,
                None,
                None,
                None,
                None,
                -Decimal(values["capital"]) / 100,
                -Decimal(values["capital"]) / 100,
            ]
        )
        for month, item in enumerate(values["series"], 1):
            i = month + 2
            sheet.append(
                [
                    month,
                    item["units"],
                    *[
                        Decimal(item[k]) / 100
                        for k in [
                            "revenue",
                            "expenses",
                            "profit",
                            "netFlow",
                            "cumulative",
                        ]
                    ],
                    f"=ROUND(G{i - 1}+F{i}-G{i},2)",
                ]
            )
    fields = [
        "اسم",
        "الفكرة",
        "العملاء",
        "السوق",
        "الدخل",
        "المخاطر",
        "التأسيس",
        "الاحتياطي",
        "الثابت",
        "السعر",
        "تكلفة الوحدة",
        "الوحدات",
        "النمو الشهري ٪",
        "الأشهر",
        "الخصم السنوي ٪",
    ]
    keys = [
        "name",
        "idea",
        "customers",
        "market",
        "model",
        "risks",
        "startup",
        "reserve",
        "fixed",
        "price",
        "unit",
        "units",
        "growth",
        "months",
        "annual",
    ]
    summary.append([label("Inputs", "المدخلات"), label("Value", "القيمة")])
    for key, arabic in zip(keys, fields, strict=True):
        summary.append([label(key, arabic), safe(getattr(plan, key))])
    for sh in book:
        sh.sheet_view.rightToLeft = ar
        sh.freeze_panes = "B2"
        for i in range(1, sh.max_column + 1):
            sh.column_dimensions[get_column_letter(i)].width = (
                32 if sh == summary and i <= 2 else 22
            )
        for row in sh:
            for cell in row:
                if cell.row == 1 or (sh == summary and cell.row in (3, 7)):
                    cell.fill = PatternFill("solid", fgColor="34453C")
                    cell.font = Font(color="FFFFFF", bold=True)
                if (
                    cell.data_type in ("n", "f")
                    and cell.value is not None
                    and (cell.column > 2 or sh == summary)
                ):
                    cell.number_format = "#,##0.00;[Red](#,##0.00);0.00"
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def routes(scope, snapshot):
    router = APIRouter(prefix="/api/{b}")

    @router.post("/analyze")
    def document(
        req: Request,
        u: Document,
        b: int = Depends(scope),
        thread: str = "",
        period: str = "",
    ):
        from . import context

        try:
            result = analyze(u)
            values = context.facts(result)
            if thread and len(thread) <= 64 and len(period) <= 7:
                result["fileKey"] = context.sign(
                    f"{accounts.digest(req)}:{b}:{period}:{thread}:file",
                    {"values": values, "count": result["count"]},
                )
            if values:
                result["values"] = values
            return result
        except Exception:  # noqa: BLE001 - do not expose content from untrusted files
            raise HTTPException(422) from None

    @router.post("/preview")
    def preview(u: Upload, b: int = Depends(scope)):
        try:
            return read_file(base64.b64decode(u.content, validate=True), u.format)
        except Exception:  # noqa: BLE001 - normalize parser errors without leaking document contents
            raise HTTPException(422) from None

    @router.post("/import")
    def batch(req: Request, batch: Batch, b: int = Depends(scope)):
        with accounts.authorized(req, b) as c:
            for e in batch.records:
                store.insert(c, b, e)
        return len(batch.records)

    @router.get("/export")
    def export(
        req: Request,
        period: str,
        fmt: Literal["csv", "xlsx"],
        ar: bool = False,
        b: int = Depends(scope),
    ):
        with accounts.authorized(req, b) as c:
            rows, s = snapshot(c, b, period)
            business = c.execute("SELECT * FROM business WHERE id=?", (b,)).fetchone()
        if fmt == "csv":
            buf = io.StringIO(newline="")
            csv.writer(buf).writerows(ledger_rows(rows, s, ar))
            content = buf.getvalue().encode("utf-8-sig")
            mime = "text/csv"
        else:
            content = workbook(rows, s, business, period, ar)
            mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return Response(
            content,
            media_type=mime,
            headers={
                "Content-Disposition": f'attachment; filename="SirBusiness-{b}-{period}.{fmt}"'
            },
        )

    return router
