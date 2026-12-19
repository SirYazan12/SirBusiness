import icons from "./icons.js";
export const $ = (s) => document.querySelector(s),
  esc = (v) =>
    String(v ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
const defaults = {
  ar: false,
  theme: "light",
  mode: "simple",
  b: 1,
  period: "2026-11",
  digits: "latn",
  compact: false,
};
function preferences() {
  try {
    const prefs = JSON.parse(localStorage.getItem("sir") || "{}");
    if (!prefs || typeof prefs !== "object") return {};
    if (!["arab", "latn"].includes(prefs.digits)) prefs.digits = "latn";
    if (!["simple", "professional", "entrepreneur"].includes(prefs.mode))
      prefs.mode = "simple";
    return prefs;
  } catch {
    return {};
  }
}
export const p = {
    ...defaults,
    ...preferences(),
  },
  save = () => localStorage.setItem("sir", JSON.stringify(p));
export const state = {
  page: "dashboard",
  entries: [],
  summary: {},
  filter: "",
  term: "",
  sort: "latest",
  limit: 30,
  span: 12,
};
export const t = (a, b) => (p.ar ? b : a),
  locale = () => t("en-US", "ar-SA") + "-u-ca-gregory-nu-" + p.digits;
export const names = {
  solo: ["Solo", "فردي"],
  small: ["2–10", "٢–١٠"],
  large: ["11+", "١١ فأكثر"],
  learning: ["Learning", "مبتدئ"],
  experienced: ["Experienced", "متمرس"],
  dashboard: ["Dashboard", "لوحة التحكم"],
  transactions: ["Transactions", "المعاملات"],
  statements: ["Financial statements", "القوائم المالية"],
  cashflow: ["Cash flow", "التدفق النقدي"],
  budgets: ["Budgets & goals", "الميزانيات والأهداف"],
  lab: ["Financial lab", "المختبر المالي"],
  sim: ["Business simulator", "محاكي الأعمال"],
  reports: ["Reports", "التقارير"],
  settings: ["Settings", "الإعدادات"],
  ai: ["SirBusiness AI", "مساعد سيربزنس"],
  academy: ["Business academy", "أكاديمية الأعمال"],
  simple: ["Simple mode", "الوضع المبسط"],
  professional: ["Professional mode", "الوضع الاحترافي"],
  entrepreneur: ["Entrepreneur mode", "وضع ريادة الأعمال"],
  sale: ["Revenue", "إيراد"],
  cost: ["Direct cost", "تكلفة مباشرة"],
  expense: ["Expense", "مصروف"],
  capital: ["Contribution", "مساهمة المالك"],
  draw: ["Withdrawal", "مسحوبات المالك"],
  loan: ["Loan received", "قرض مستلم"],
  repay: ["Principal repaid", "سداد أصل القرض"],
  asset: ["Asset purchase", "شراء أصل"],
  sales: ["Sales", "المبيعات"],
  online: ["Online sales", "مبيعات إلكترونية"],
  services: ["Services", "الخدمات"],
  supplies: ["Supplies", "المستلزمات"],
  packaging: ["Packaging", "التغليف"],
  payroll: ["Payroll", "الرواتب"],
  rent: ["Rent", "الإيجار"],
  utilities: ["Utilities", "المرافق"],
  marketing: ["Marketing", "التسويق"],
  other: ["Other", "أخرى"],
  owner: ["Owner", "المالك"],
  finance: ["Financing", "التمويل"],
  equipment: ["Equipment", "المعدات"],
  revenue: ["Revenue", "الإيرادات"],
  expenses: ["Expenses", "المصروفات"],
  profit: ["Net profit", "صافي الربح"],
  cash: ["Cash balance", "الرصيد النقدي"],
  gross: ["Gross profit", "مجمل الربح"],
  cogs: ["Cost of goods sold", "تكلفة المبيعات"],
  opex: ["Operating expenses", "المصروفات التشغيلية"],
  margin: ["Net margin", "هامش صافي الربح"],
  grossMargin: ["Gross margin", "هامش مجمل الربح"],
  opening: ["Opening cash", "النقد أول الفترة"],
  netFlow: ["Net cash flow", "صافي التدفق النقدي"],
  operating: ["Operating cash flow", "التدفق التشغيلي"],
  investing: ["Investing cash flow", "التدفق الاستثماري"],
  financing: ["Financing cash flow", "التدفق التمويلي"],
  ar: ["Accounts receivable", "الذمم المدينة"],
  ap: ["Accounts payable", "الذمم الدائنة"],
  debt: ["Loans outstanding", "رصيد القروض"],
  assets: ["Total assets", "إجمالي الأصول"],
  liabilities: ["Total liabilities", "إجمالي الالتزامات"],
  equity: ["Equity", "حقوق الملكية"],
  working: ["Working capital", "رأس المال العامل"],
  current: ["Current ratio", "نسبة التداول"],
  quick: ["Quick ratio", "نسبة السيولة السريعة"],
  debtEquity: ["Debt to equity", "الدين إلى حقوق الملكية"],
  debtRatio: ["Liabilities to assets", "الالتزامات إلى الأصول"],
  roa: ["Return on assets", "العائد على الأصول"],
  roe: ["Return on equity", "العائد على حقوق الملكية"],
  health: ["Business health", "صحة المنشأة"],
  squeeze: [
    "Margin fell by at least five points. Check prices and costs.",
    "تراجع الهامش خمس نقاط على الأقل. راجع الأسعار والتكاليف.",
  ],
  burn: [
    "Operating cash outflow. Compare collections with payments.",
    "تشغيل بتدفق سالب. قارن التحصيل بالمدفوعات.",
  ],
  collect: [
    "Outstanding sales. Review collections.",
    "مبيعات غير محصلة. راجع التحصيل.",
  ],
  due: ["Outstanding bills. Plan payments.", "فواتير غير مسددة. خطط للسداد."],
  liquidity: [
    "Negative working capital. Review near-term funding.",
    "رأس مال عامل سالب. راجع التمويل قصير الأجل.",
  ],
  missed: [
    "Below target. Review the remaining gap.",
    "دون المستهدف. راجع الفجوة المتبقية.",
  ],
  shortage: [
    "Negative cash. Check payment dates and funding.",
    "رصيد نقدي سالب. راجع مواعيد الدفع والتمويل.",
  ],
  loss: [
    "Net loss. Review direct and operating costs.",
    "خسارة صافية. راجع التكاليف المباشرة والتشغيلية.",
  ],
  decline: [
    "Revenue fell over 10%. Compare sales channels.",
    "انخفضت الإيرادات بأكثر من ١٠٪. قارن قنوات البيع.",
  ],
  spending: [
    "Expenses rose over 20%. Check major categories.",
    "زادت المصروفات بأكثر من ٢٠٪. راجع الفئات الرئيسية.",
  ],
  over: [
    "Expenses exceeded budget. Check discretionary costs.",
    "تجاوزت المصروفات الميزانية. راجع النفقات الاختيارية.",
  ],
  negativeDebt: [
    "Repayments exceed recorded borrowing. Check opening records.",
    "تجاوز السداد القروض المسجلة. راجع الأرصدة الافتتاحية.",
  ],
  allPayments: ["All payments", "جميع المدفوعات"],
  paid: ["Paid", "مسدد"],
  unpaid: ["Unpaid at close", "غير مسدد في نهاية الفترة"],
  latest: ["Newest first", "الأحدث أولاً"],
  oldest: ["Oldest first", "الأقدم أولاً"],
  largest: ["Highest amount", "الأكبر قيمة"],
  light: ["Light", "فاتح"],
  dark: ["Dark", "داكن"],
  system: ["System", "حسب النظام"],
  latn: ["123", "123"],
  arab: ["١٢٣", "١٢٣"],
};
export const n = (k) => (names[k] ? t(...names[k]) : esc(k)),
  biz = () => state.businesses.find((x) => x.id === p.b),
  business = () => esc(t(biz().name, biz().ar)),
  currency = () =>
    biz().currency === "SAR" ? t("SAR", "ر.س") : biz().currency;
export const num = (v, d = 2) =>
    v == null
      ? "—"
      : v.toLocaleString(locale(), {
          minimumFractionDigits: Number.isInteger(Number(v)) ? 0 : d,
          maximumFractionDigits: d,
        }),
  money = (v) =>
    v == null
      ? "—"
      : `<bdi dir="ltr"><small>${currency()}</small> ${num(v / 100)}</bdi>`,
  pct = (v) =>
    v == null
      ? "—"
      : `<bdi dir="ltr">${num(v, 2)}${p.ar && p.digits === "arab" ? "٪" : "%"}</bdi>`;
export const date = (v, opts = { month: "short", day: "numeric" }) =>
    new Date(v + "T12:00").toLocaleDateString(locale(), opts),
  periodName = () =>
    p.period.length === 4
      ? (+p.period).toLocaleString(locale(), { useGrouping: false })
      : p.period.includes("Q")
        ? t("Q", "الربع ") +
          num(+p.period.at(-1)) +
          " · " +
          (+p.period.slice(0, 4)).toLocaleString(locale(), {
            useGrouping: false,
          })
        : date(p.period + "-01", { month: "long", year: "numeric" });
export const icon = (k, size = 19) =>
  `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8">${icons[k] || ""}</svg>`;
export const orb = '<img class="orb" alt="" src="/web/orb.svg">';
export const btn = (action, label, ic = "", cls = "soft", extra = "") =>
  `<button type="button" class="${cls}" data-act="${esc(action)}" ${extra}>${ic ? icon(ic, 18) : ""}${label}</button>`;
export const ib = (action, ic, label, cls = "plain") =>
  btn(action, "", ic, cls, `title="${esc(label)}" aria-label="${esc(label)}"`);
export const options = (keys, value) =>
  keys
    .map(
      (k) =>
        `<option value="${esc(k)}" ${k == value ? "selected" : ""}>${n(k)}</option>`,
    )
    .join("");
export const select = (key, label, keys, value) =>
  `<label>${label}<select name="${key}">${options(keys, value)}</select></label>`;
export const field = (
  key,
  label,
  value = "",
  type = "text",
  attrs = "required",
) =>
  `<label>${label}<input name="${key}" type="${type}" value="${esc(value)}" ${attrs}></label>`;
export const submit = (label = t("Save", "حفظ")) =>
  `<button class="primary" type="submit">${label}</button>`;
export const close = () => $("dialog").close();
export function modal(title, html) {
  const d = $("dialog");
  d.innerHTML = `<div class="row between"><h2 id="dialogTitle">${title}</h2>${ib("close", "X", t("Close", "إغلاق"))}</div>${html}`;
  if (!d.open) d.showModal();
}
let timer;
export function toast(msg) {
  let el = $("#toast");
  el.textContent = msg;
  clearTimeout(timer);
  timer = setTimeout(() => (el.textContent = ""), 3500);
}
export async function api(path, method = "GET", body) {
  const res = await fetch("/api" + path, {
    method,
    headers: { "X-SirBusiness": "demo", "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(12000),
  });
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}
export function error(e) {
  const msg = ["401", "403", "429"].includes(e.message)
    ? t(
        "Check your sign-in, permission or trial status. After repeated failures, wait five minutes.",
        "راجع تسجيل الدخول أو الصلاحيات أو حالة التجربة. عند تكرار الفشل انتظر خمس دقائق.",
      )
    : e.message === "409"
      ? t(
          "Duplicate entry, alias or plan name. Check your details.",
          "معاملة أو اسم مستخدم أو خطة مكررة. تحقق من البيانات.",
        )
      : ["422", "413", "400"].includes(e.message)
        ? t(
            "Check the fields, amount, dates and file format.",
            "تحقق من الحقول والمبلغ والتواريخ وتنسيق الملف.",
          )
        : t(
            "Could not complete the request. Check the local server and try again.",
            "تعذر إكمال الطلب. تحقق من الخادم المحلي وحاول مجدداً.",
          );
  if ($("dialog[open]")) {
    let el =
      $("dialog .error") ||
      $("dialog").appendChild(document.createElement("p"));
    el.className = "error";
    el.setAttribute("role", "alert");
    el.textContent = msg;
  } else toast(msg);
}
export const rows = (obj, keys) =>
  keys
    .map(
      (k) =>
        `<div class="line"><span>${n(k)}</span><strong>${["margin", "grossMargin", "roa", "roe", "debtRatio", "irr", "roi"].includes(k) ? pct(obj[k]) : ["current", "quick", "debtEquity", "irr", "roi", "payback", "breakUnits"].includes(k) ? num(obj[k]) : money(obj[k])}</strong></div>`,
    )
    .join("");
export const panel = (title, body, action = "", cls = "") =>
  `<section class="panel ${cls}"><div class="row between"><h2>${title}</h2>${action}</div>${body}</section>`;
