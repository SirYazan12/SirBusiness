import {
  $,
  p,
  t,
  n,
  names,
  state as s,
  num,
  money,
  pct,
  btn,
  panel,
  rows,
  esc,
  field,
  submit,
  api,
  modal,
  close,
  toast,
  business,
  periodName,
  currency,
} from "./ui.js";
import { projection } from "./plot.js";
Object.assign(names, {
  model: ["Revenue model", "نموذج الإيرادات"],
  studio: ["Feasibility studio", "دراسة الجدوى"],
  price: ["Selling price", "سعر البيع"],
  pricing: ["Smart pricing", "التسعير الذكي"],
  investmentTool: ["Investment cash flows", "تدفقات الاستثمار"],
  flows: ["Monthly net cash flows", "صافي التدفقات الشهرية"],
  loanTool: ["Loans & time value", "القروض والقيمة الزمنية"],
  name: ["Plan name", "اسم الخطة"],
  market: ["Market and competition", "السوق والمنافسون"],
  risks: ["Risks & launch milestones", "المخاطر ومراحل الإطلاق"],
  startup: ["Startup outlay", "تكاليف التأسيس"],
  reserve: ["Working capital reserve", "احتياطي رأس المال العامل"],
  fixed: ["Monthly fixed costs", "تكاليف ثابتة شهرية"],
  unit: ["Unit cost", "تكلفة الوحدة"],
  units: ["Monthly units", "وحدات شهرية"],
  growth: ["Monthly volume growth %", "نمو الكمية الشهري ٪"],
  annual: ["Nominal annual rate %", "المعدل السنوي الاسمي ٪"],
  months: ["Months", "الأشهر"],
  contribution: ["Contribution per unit", "هامش المساهمة للوحدة"],
  breakUnits: ["Break-even units", "وحدات التعادل"],
  breakRevenue: ["Break-even sales", "مبيعات التعادل"],
  total: ["Cumulative operating profit", "الربح التشغيلي التراكمي"],
  npv: ["Net present value", "صافي القيمة الحالية"],
  irr: ["Monthly IRR", "العائد الداخلي الشهري"],
  roi: ["Return on investment", "العائد على الاستثمار"],
  payback: ["Payback (months)", "الاسترداد بالأشهر"],
  discounted: ["Discounted payback (months)", "الاسترداد المخصوم بالأشهر"],
  materials: ["Materials", "المواد"],
  labor: ["Labor", "العمالة"],
  delivery: ["Delivery", "التوصيل"],
  overhead: ["Allocated overhead", "نصيب الوحدة من التكاليف العامة"],
  fee: ["Payment fee %", "رسوم الدفع ٪"],
  target: ["Target margin %", "الهامش المستهدف ٪"],
  discount: ["Discount %", "الخصم ٪"],
  tax: ["Assumed tax %", "ضريبة مفترضة ٪"],
  floor: ["Break-even unit price", "سعر تعادل الوحدة"],
  actual: ["After discount", "بعد الخصم"],
  taxed: ["Including assumed tax", "بعد الضريبة المفترضة"],
  markup: ["Markup before fees", "الزيادة على التكلفة قبل الرسوم"],
  monthly: ["Monthly profit", "الربح الشهري"],
  principal: ["Principal", "الأصل"],
  interest: ["Interest", "الفائدة"],
  payment: ["Installment", "القسط"],
  balance: ["Balance", "الرصيد"],
  future: ["Future value of principal", "القيمة المستقبلية للأصل"],
  present: [
    "Present value of equal future sum",
    "القيمة الحالية لمبلغ مستقبلي مماثل",
  ],
  volume: ["Sales volume change %", "تغير حجم المبيعات ٪"],
  added: ["Extra fixed costs", "التكاليف الثابتة الإضافية"],
  purchase: ["Cash asset purchase", "شراء أصل نقداً"],
  funding: ["New financing", "تمويل جديد"],
  low: ["Volume −20%", "الكمية −٢٠٪"],
  base: ["Base case", "الحالة الأساسية"],
  high: ["Volume +20%", "الكمية +٢٠٪"],
});
Object.assign(names, {
  wholeRevenue: [
    "Sales at whole-unit break-even",
    "إيراد التعادل بعد تقريب الوحدات",
  ],
  cumulative: [
    "Cumulative cash after investment",
    "النقد التراكمي بعد الاستثمار",
  ],
  effective: ["Effective annual rate", "المعدل السنوي الفعلي"],
  monthlyFixed: ["Additional fixed cost / month", "تكاليف ثابتة شهرية إضافية"],
  salaries: ["Additional wages", "رواتب إضافية"],
  advertising: ["Extra marketing", "تسويق إضافي"],
  branch: ["New branch running costs", "تشغيل الفرع الجديد"],
  idea: ["Business idea", "فكرة المشروع"],
  customers: ["Target customers", "العملاء المستهدفون"],
});
const examples = {
  project: {
    name: "",
    idea: "",
    customers: "",
    market: "",
    model: "",
    risks: "",
    startup: 40000,
    reserve: 10000,
    fixed: 14500,
    price: 22,
    unit: 9,
    units: 1500,
    growth: 0,
    months: 24,
    annual: 12,
  },
  price: {
    materials: 5,
    labor: 2,
    packaging: 1,
    delivery: 0,
    overhead: 2,
    monthlyFixed: 0,
    fee: 2,
    target: 30,
    discount: 5,
    tax: 0,
    units: 500,
  },
  investment: { startup: 10000, annual: 12, flows: "3000, 3500, 4000, 2000" },
  loan: { principal: 12000, annual: 6, months: 12 },
  simulate: {
    volume: 10,
    price: 0,
    cost: 0,
    added: 0,
    purchase: 0,
    funding: 0,
    salaries: 0,
    advertising: 0,
    branch: 0,
  },
};
const titles = {
  project: "studio",
  price: "pricing",
  investment: "investmentTool",
  loan: "loanTool",
  simulate: "sim",
};
const explanation = (k) =>
  ({
    project: t(
      "Assume immediate cash settlement. Fixed costs ÷ (price − unit cost) gives break-even units, rounded up. Investment includes the reserve, released in the last month. NPV discounts monthly flows at annual rate ÷ 12. No terminal value, tax or depreciation.",
      "يفترض السداد الفوري. وحدات التعادل تساوي التكاليف الثابتة مقسومة على الفرق بين السعر وتكلفة الوحدة مع التقريب للأعلى. يُسترد الاحتياطي في الشهر الأخير. تُخصم التدفقات بمعدل سنوي مقسوم على ١٢ دون قيمة نهائية أو ضريبة أو إهلاك.",
    ),
    simulate: t(
      "Apply changes to this period. Nonfixed costs scale with volume. Profit changes settle immediately. Financing and asset purchases affect cash only. Excludes future loan payments.",
      "طبّق التغييرات على الفترة. تتناسب التكاليف غير الثابتة مع الكمية. يسدد فرق الربح فوراً ويؤثر التمويل وشراء الأصول على النقد فقط دون أقساط مستقبلية.",
    ),
    price: t(
      "List price = full unit cost ÷ (1 − target margin − fee rate). Rates must total less than 100%. Fees apply to discounted pretax sales. Tax is illustrative. Validate local rules independently.",
      "سعر القائمة يساوي تكلفة الوحدة الكاملة مقسومة على واحد ناقص الهامش ونسبة الرسوم. يجب أن يقل مجموعهما عن ١٠٠٪. الرسوم على المبيعات بعد الخصم وقبل الضريبة الافتراضية. تحقق من الأنظمة محلياً.",
    ),
    investment: t(
      "Enter signed month-end cash flows separated by commas. NPV discounts each flow at the annual rate divided by 12. ROI equals net gain divided by initial investment. IRR is monthly and restricted to conventional flows. Payback is the first recovery.",
      "أدخل صافي تدفقات نهاية الأشهر بإشاراتها مفصولة بفواصل. تُخصم بالمعدل السنوي مقسوماً على ١٢. العائد هو صافي المكسب مقسوماً على الاستثمار الأولي. العائد الداخلي شهري للتدفقات التقليدية والاسترداد عند أول تغطية للاستثمار.",
    ),
    loan: t(
      "Monthly payment = principal × r ÷ (1 − (1 + r)⁻ⁿ). Monthly r is annual rate ÷ 12. At zero interest divide principal by months. Future and present values assume a separate lump sum.",
      "القسط يساوي الأصل مضروباً بالمعدل الشهري مقسوماً على معامل الدفعات. المعدل الشهري هو السنوي على ١٢. عند الصفر قسّم الأصل على الأشهر. القيمتان الحالية والمستقبلية لمبلغ منفصل دفعة واحدة.",
    ),
  })[k];
let plans = [],
  active = "price";
function workspace(k, values = examples[k]) {
  const inputs = Object.entries({ ...examples[k], ...values })
    .map(([key, v]) => {
      let label =
        k === "simulate" && key === "price"
          ? t("Price change %", "تغير السعر ٪")
          : k === "simulate" && key === "cost"
            ? t("Unit cost change %", "تغير تكلفة الوحدة ٪")
            : n(key);
      if (key === "flows")
        return `<label class="wide">${label}<textarea dir="ltr" name="flows" rows="3" maxlength="1700" required>${esc(v)}</textarea></label>`;
      if (key === "name")
        return field(
          key,
          label,
          v || t("Café launch", "افتتاح مقهى"),
          "text",
          'required maxlength="60"',
        );
      if (["market", "risks", "customers", "idea", "model"].includes(key))
        return `<label>${label}<textarea maxlength="400" name="${key}">${esc(v)}</textarea></label>`;
      const min =
        key === "months"
          ? 1
          : key === "growth"
            ? -50
            : k === "simulate" &&
                ["price", "cost", "volume", "added"].includes(key)
              ? key === "added"
                ? -100000000
                : -100
              : 0;
      const max =
        key === "months"
          ? k === "loan"
            ? 480
            : 120
          : key === "growth"
            ? 10
            : key === "units"
              ? 1000000
              : label.includes("%") || label.includes("٪")
                ? k === "simulate"
                  ? 300
                  : 100
                : 100000000;
      const heading =
        k === "project"
          ? {
              startup: t("2 · Funding needs", "٢ · التمويل المطلوب"),
              price: t("3 · Unit economics", "٣ · اقتصاديات الوحدة"),
              growth: t("4 · Projection", "٤ · التوقعات"),
            }[key]
          : "";
      return (
        (heading ? `<h3 class="wide">${heading}</h3>` : "") +
        field(
          key,
          label,
          v,
          "number",
          `required min="${min}" max="${max}" step="${["months", "units"].includes(key) ? 1 : 0.01}"`,
        )
      );
    })
    .join("");
  const project = k === "project";
  return `<div class="grid" id="workspace">${panel(t("Assumptions", "الافتراضات"), `<p>${explanation(k)}</p><form id="estimate" data-tool="${k}">${project ? `<h3>${t("1 · Concept and risks", "١ · الفكرة والمخاطر")}</h3>` : ""}<div class="grid">${inputs}</div><div class="filters">${submit(t("Calculate", "احسب"))}${btn("example:" + k, t("Reset example", "إعادة المثال"))}${project ? btn("savePlan", t("Save plan", "حفظ الخطة")) + (values !== examples.project ? btn("revise", t("Update original", "تحديث الأصل")) : "") : k === "simulate" ? btn("pin", t("Keep in session", "احفظ مؤقتاً")) + btn("recall", t("Saved scenarios", "السيناريوهات المحفوظة")) : ""}</div></form>`, project ? btn("plans", t("Saved plans", "الخطط المحفوظة"), "", "link") : "")}<div id="result" class="stack">${panel(t("Starting point", "نقطة البداية"), k === "simulate" ? rows(s.summary, ["revenue", "expenses", "profit", "netFlow", "cash"]) : `<p>${t("Editable example. Calculate to review the projected results. No ledger changes.", "مثال قابل للتعديل. احسب لمراجعة النتائج المتوقعة دون تغيير السجلات.")}</p>`)}</div></div>`;
}
function detail(obj) {
  return Object.entries(obj)
    .filter(([k]) => k !== "series")
    .map(
      ([k, v]) =>
        `<div class="line"><span>${k === "capital" ? t("Initial capital", "رأس المال الأولي") : n(k)}</span><strong>${["irr", "roi", "margin", "markup", "effective"].includes(k) ? pct(v) : ["breakUnits", "payback", "discounted"].includes(k) ? num(v) : money(v)}</strong></div>`,
    )
    .join("");
}
function schedule(series) {
  const cols = Object.keys(series[0]);
  return `<details><summary>${t("Monthly schedule", "الجدول الشهري")}</summary><div class="scroll"><table><thead><tr><th>#</th>${cols.map((k) => `<th>${n(k)}</th>`).join("")}</tr></thead><tbody>${series.map((x, i) => `<tr><td>${num(i + 1)}</td>${cols.map((k) => `<td>${num(k === "units" ? x[k] : x[k] / 100)}</td>`).join("")}</tr>`).join("")}</tbody></table></div></details>`;
}
const projectResult = (r) =>
  projection(
    r.base.series.map((v) => v.cumulative),
    n("cumulative"),
  ) +
  rows(r.base.series[0], ["revenue", "expenses", "profit"]) +
  detail(r.base) +
  `<p>${t("A dash means no break-even, no recovery within the horizon or no unique conventional IRR.", "تشير الشرطة لتعذر التعادل أو الاسترداد خلال الفترة أو غياب عائد داخلي تقليدي وحيد.")}</p>` +
  schedule(r.base.series);
async function estimate(d, f, _, save = false) {
  const k = f.dataset.tool;
  const result = $("#result"),
    request = ++serial;
  if (k === "investment")
    d.flows = d.flows
      .replace(/[٠-٩]/g, (c) => c.charCodeAt(0) - 1632)
      .replaceAll("٫", ".")
      .split(/[,،\n]/)
      .map((x) => x.trim());
  const response = await api(
    "/" +
      p.b +
      "/" +
      k +
      (k === "project"
        ? "?save=" + save
        : k === "simulate"
          ? "?compare=true&period=" + p.period
          : ""),
    "POST",
    d,
  );
  const r = k === "simulate" ? response.proposal : response;
  if (request !== serial || !result.isConnected) return;
  if (save)
    toast(
      t(
        "Plan saved. Use a new name for a copy.",
        "تم الحفظ. استخدم اسماً جديداً لنسخة أخرى.",
      ),
    );
  let html;
  if (k === "project") {
    html =
      panel(
        esc(d.name) + " · " + num(d.months) + " " + n("months"),
        `<p>${[d.idea, d.customers, d.market, d.model, d.risks].filter(Boolean).map(esc).join(" · ")}</p><h3>${t("Month one", "الشهر الأول")}</h3>` +
          projectResult(r),
      ) +
      panel(
        t("NPV sensitivity", "حساسية صافي القيمة الحالية"),
        ["low", "base", "high"]
          .map(
            (key) =>
              `<div class="line"><span>${n(key)}</span><b>${money(r[key].npv)}</b></div><small>ROI ${pct(r[key].roi)} · ${n("payback")} ${num(r[key].payback)}</small>`,
          )
          .join(""),
      );
  } else if (k === "simulate") {
    const { low, high, current, variants } = response;
    html = panel(
      t("Scenario comparison", "مقارنة السيناريوهات"),
      projection(
        [current.profit, low.profit, r.profit, high.profit],
        n("profit") +
          " · " +
          t(
            "Current / lower / proposal / higher",
            "الحالي / أقل / المقترح / أعلى",
          ),
      ) +
        `<p>${t("Volume sensitivity around the proposal", "حساسية الكمية حول المقترح")} · ${variants.map((x) => pct(+x)).join(" / ")}</p>
    <div class="scroll"><table><thead><tr>${[t("Measure", "المؤشر"), t("Current", "الحالي"), t("Lower", "أقل"), t("Proposal", "المقترح"), t("Higher", "أعلى"), "Δ", "Δ %"].map((x) => `<th>${x}</th>`).join("")}</tr></thead><tbody>${Object.keys(
      r,
    )
      .map((k) => {
        const v = current[k],
          delta = v == null || r[k] == null ? null : r[k] - v;
        return `<tr><th>${n(k)}</th>${[v, low[k], r[k], high[k], delta].map((x) => `<td>${money(x)}</td>`).join("")}<td>${pct(v > 0 && delta != null ? (100 * delta) / v : null)}</td></tr>`;
      })
      .join("")}</tbody></table></div>
    <div class="line">${n("profit")} · Δ ${money(r.profit - current.profit)}</div>
    ${r.profit < 0 ? `<p class="error">${n("loss")}</p>` : ""}${r.cash < 0 ? `<p class="error">${n("shortage")}</p>` : ""}`,
    );
  } else
    html = panel(
      n(titles[k]),
      detail(r) +
        (r.series
          ? projection(
              r.series.map((v) =>
                k === "investment" ? v.cumulative : v.balance,
              ),
              n(k === "investment" ? "cumulative" : "balance"),
            ) + schedule(r.series)
          : projection(
              [r.unit, r.price, r.actual, r.profit],
              ["unit", "price", "actual", "profit"].map(n).join(" · "),
            )),
    );
  result.innerHTML =
    `<small>${business()} · ${periodName()} · ${currency()} · ${t("Illustrative forecast", "تقدير افتراضي")}</small>` +
    html +
    (k === "project"
      ? btn(
          "downloadStudy",
          t("Export Excel study", "تصدير الدراسة إلى إكسل"),
          "Download",
        )
      : "") +
    btn("print", t("Print / PDF", "طباعة / PDF"), "Printer");
  if (innerWidth < 791) result.scrollIntoView();
}
export const planPages = {
  studio: () => workspace("project"),
  sim: () => workspace("simulate"),
  lab: () =>
    `<div class="filters">${["price", "loan", "investment"].map((k) => btn("tool:" + k, n(titles[k]), "", active === k ? "primary" : "soft")).join("")}${btn("go:studio", t("NPV · IRR · ROI", "الجدوى والعائد"))}${btn("go:statements", t("Ratios", "النسب"))}${btn("go:budgets", n("budgets"))}</div>` +
    workspace(active),
};
let original,
  serial = 0;
const pins = new WeakMap();
export const planActions = {
  downloadStudy: async () => {
    const data = Object.fromEntries(new FormData($("#estimate")));
    const res = await fetch(`/api/${p.b}/study.xlsx?ar=${p.ar}`, {
      method: "POST",
      headers: { "X-SirBusiness": "demo", "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw Error(String(res.status));
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = "SirBusiness-study.xlsx";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  },
  revise: async () => {
    const f = $("#estimate");
    if (
      !f.reportValidity() ||
      !confirm(t("Update the saved original?", "تحديث الخطة الأصلية؟"))
    )
      return;
    const d = Object.fromEntries(new FormData(f));
    await api(
      "/" + p.b + "/plans?name=" + encodeURIComponent(original),
      "PUT",
      d,
    );
    original = d.name;
    toast(t("Updated", "تم التحديث"));
    f.requestSubmit();
  },
  pin: async () => {
    const f = $("#estimate"),
      ctx = s.summary;
    if (!f.reportValidity()) return;
    const d = Object.fromEntries(new FormData(f));
    await api("/" + p.b + "/simulate?period=" + p.period, "POST", d);
    if (ctx !== s.summary) return;
    const name = prompt(t("Scenario name", "اسم السيناريو"));
    if (name?.trim()) {
      pins.set(
        ctx,
        [{ name: name.slice(0, 50), d }, ...(pins.get(ctx) || [])].slice(0, 8),
      );
      toast(t("Saved until data refresh", "محفوظ حتى تحديث البيانات"));
    }
  },
  recall: () =>
    modal(
      t("Scenarios until data refresh", "السيناريوهات حتى تحديث البيانات"),
      pins
        .get(s.summary)
        ?.map(
          (x, i) =>
            `<div class="line">${btn("restorePin:" + i, esc(x.name))}${btn("removePin:" + i, t("Delete", "حذف"))}</div>`,
        )
        .join("") || t("No scenarios yet", "لا سيناريوهات بعد"),
    ),
  removePin: (i) => {
    pins.get(s.summary).splice(+i, 1);
    planActions.recall();
  },
  restorePin: (i) => {
    close();
    $("#workspace").outerHTML = workspace("simulate", pins.get(s.summary)[i].d);
    $("#estimate").requestSubmit();
  },
  tool: (v, { draw }) => {
    active = v;
    draw();
  },
  example: (k) => {
    $("#workspace").outerHTML = workspace(k);
  },
  savePlan: () => {
    const f = $("#estimate");
    if (f.reportValidity())
      return estimate(Object.fromEntries(new FormData(f)), f, null, true);
  },
  plans: async () => {
    plans = await api("/" + p.b + "/plans");
    modal(
      t("Saved plans", "الخطط المحفوظة"),
      plans.length
        ? plans
            .map(
              (d, i) =>
                `<div class="line">${btn("openPlan:" + i, esc(d.name), "FileText", "link")}${btn("dropPlan:" + i, t("Delete", "حذف"), "", "danger")}</div>`,
            )
            .join("") + btn("compare", t("Compare plans", "مقارنة الخطط"))
        : `<p>${t("No plans for this business yet.", "لا توجد خطط لهذه المنشأة.")}</p>`,
    );
  },
  openPlan: (i) => {
    original = plans[i].name;
    close();
    $("#workspace").outerHTML = workspace("project", plans[i]);
    $("#estimate").requestSubmit();
  },
  dropPlan: async (i) => {
    if (confirm(t("Delete this plan?", "حذف الخطة؟"))) {
      await api(
        "/" + p.b + "/plans?name=" + encodeURIComponent(plans[i].name),
        "DELETE",
      );
      return planActions.plans();
    }
  },
  compare: async () => {
    const box = $("#result");
    close();
    let html = "";
    for (const d of plans) {
      const r = await api("/" + p.b + "/project", "POST", d);
      html += panel(
        esc(d.name),
        `<p>${esc(d.market)} · ${num(d.months)} ${n("months")} · ${esc(d.risks)}</p>` +
          projectResult(r),
      );
    }
    box.innerHTML =
      `<small>${business()} · ${periodName()} · ${currency()} · ${t("Illustrative forecast", "تقدير افتراضي")}</small>` +
      html +
      btn("print", t("Print / PDF", "طباعة / PDF"), "Printer");
  },
  print: () => window.print(),
};
export const planForms = { estimate };
document.addEventListener("input", (e) => {
  if (e.target.closest("#estimate")) serial++;
  if (e.target.closest("#estimate"))
    $("#result").innerHTML = panel(
      t("Assumptions changed", "تغيرت الافتراضات"),
      `<p>${t("Recalculate to update results.", "أعد الحساب لتحديث النتائج.")}</p>`,
    );
});
