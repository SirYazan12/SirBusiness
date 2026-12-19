import {
  $,
  t,
  p,
  n,
  state as s,
  btn,
  icon,
  esc,
  money,
  periodName,
  business,
  currency,
  api,
  close,
  modal,
  toast,
  submit,
  panel,
  rows,
  pct,
  date,
} from "./ui.js";
import { cards, statements } from "./dashboard.js";
import { projection } from "./plot.js";
import { radar } from "./advice.js";
export function downloads() {
  return ["csv", "xlsx"]
    .map(
      (fmt) =>
        `<a class="download" download href="/api/${p.b}/export?period=${p.period}&fmt=${fmt}&ar=${p.ar}">${icon("Download", 16)} ${fmt === "xlsx" ? "Excel" : "CSV"}</a>`,
    )
    .join("");
}
export function reports() {
  let a = s.summary;
  return `<div class="filters">${downloads()}${btn("print", t("Print / Save PDF", "طباعة / حفظ PDF"), "Printer")}</div><h2>${business()} · ${periodName()} · ${currency()}</h2><small>${t("Fictional data · Generated", "بيانات افتراضية · تاريخ الإنشاء")} ${new Date().toLocaleDateString(t("en-GB", "ar-SA-u-ca-gregory"))}</small>${cards()}${statements()}<div class="reportReview"><h2>${business()} · ${periodName()} · ${currency()}</h2><div class="grid">${panel(
    n("budgets"),
    Object.keys(a.targets)
      .map(
        (k) =>
          `<div class="line"><span>${n(k)} · ${pct(a.targets[k].used)}</span><b>${money(a.targets[k].variance)}</b></div>`,
      )
      .join("") || t("No targets", "لا توجد أهداف"),
  )}${radar()}</div>
 <div class="grid">${projection(
   a.trend.map((v) => v.profit),
   t("Monthly profit · trailing year", "الربح الشهري · آخر سنة"),
 )}${projection(
   a.trend.map((v) => v.operating),
   t("Cash from operations · trailing year", "النقد التشغيلي · آخر سنة"),
 )}</div>
 <div class="grid">${panel(t("Spending by category", "الإنفاق حسب الفئة"), rows(a.categories, Object.keys(a.categories)))}${panel(t("Liquidity outlook", "توقعات السيولة"), a.forecast ? `${projection(a.forecast.balances, t("Next six closing balances", "أرصدة نهاية الأشهر الستة القادمة"))}<p>${t("Assumes the average operating flow of the last three months and no new borrowing or investments.", "يفترض متوسط تدفقات التشغيل لآخر ثلاثة أشهر دون اقتراض أو استثمار جديد.")}</p>` : t("Three months of activity required.", "يتطلب نشاطاً لثلاثة أشهر."))}</div>
 <small>${t("Budget differences are actual less target. Charts run from earliest to latest, left to right. Missing activity appears as zero.", "الفروقات هي الفعلي ناقص المستهدف. الرسوم من الأقدم للأحدث من اليسار لليمين. يظهر غياب النشاط كصفر.")}</small></div>`;
}
let preview = [];
function upload() {
  modal(
    t("Import transactions", "استيراد معاملات"),
    `<form id="upload"><p>${t("Fictional records only. Use the template column names. CSV or one plain Excel sheet, up to 500 rows and 1 MB. Blank payment dates mean unpaid.", "للسجلات التجريبية فقط. استخدم أسماء أعمدة القالب. ملف CSV أو ورقة إكسل واحدة حتى ٥٠٠ صف و١ ميغابايت. تاريخ سداد فارغ يعني غير مدفوع.")}</p><a class="download" href="/web/template.csv" download>${t("Download CSV template", "تنزيل قالب CSV")}</a><label>${t("Choose file", "اختر ملفاً")}<input type="file" name="file" required accept=".csv,.xlsx"></label>${submit(t("Preview", "معاينة"))}</form>`,
  );
}
async function review(d) {
  const file = d.file;
  if (file.size > 1000000) throw new Error("413");
  const data = await new Promise((resolve, reject) => {
    let r = new FileReader();
    r.onload = () => resolve(r.result.split(",")[1]);
    r.onerror = reject;
    r.readAsDataURL(file);
  });
  const b = p.b;
  const result = await api("/" + b + "/preview", "POST", {
    format: file.name.split(".").pop().toLowerCase(),
    content: data,
  });
  if (!$("dialog[open] #upload") || p.b !== b) return;
  preview = result;
  modal(
    business(),
    `<p>${t("Review all records before importing. Dates determine the reporting period.", "راجع كل السجلات قبل الاستيراد. تحدد التواريخ فترة التقرير.")}</p><div class="scroll">${preview.map((r) => `<div class="line"><span>${esc(r.day)} · ${n(r.kind)} · ${n(r.category)}<br>${esc(r.title)} · ${esc(r.paid || t("Unpaid", "غير مسدد"))}<br>${esc(r.notes)}</span><b>${money(Math.round(Number(r.amount) * 100))}</b></div>`).join("")}</div>${btn("confirmImport", t("Import all", "استيراد الكل"), "Check", "primary")}`,
  );
}
async function confirmImport(v, { load }) {
  const button = $("[data-act=confirmImport]");
  button.disabled = true;
  try {
    await api("/" + p.b + "/import", "POST", { records: preview });
    p.period = preview[0].day.slice(0, 7);
    s.filter = s.term = "";
    preview = [];
    close();
    await load();
    toast(t("Imported", "تم الاستيراد"));
  } finally {
    button.disabled = false;
  }
}
export const reportActions = { upload, confirmImport },
  reportForms = { upload: review };
