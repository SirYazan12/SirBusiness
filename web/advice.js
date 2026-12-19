import {
  $,
  p,
  t,
  n,
  names,
  date,
  periodName,
  select,
  ib,
  state as s,
  money,
  pct,
  num,
  orb,
  btn,
  rows,
  panel,
  esc,
  api,
  field,
  submit,
  toast,
} from "./ui.js";
import { projection } from "./plot.js";
import { metrics } from "./dashboard.js";
Object.assign(names, {
  months: ["Months", "أشهر"],
  weeks: ["Weeks", "أسابيع"],
});
import { ai, ask, chatActions, analyze, forget } from "./chat.js";
export { ai, forget };
const expenseKeys = [
  "supplies",
  "packaging",
  "payroll",
  "rent",
  "utilities",
  "marketing",
  "other",
];
const allGoals = [...metrics, ...expenseKeys];

function health() {
  const a = s.summary;
  const info = {
    margin: [
      n("margin"),
      t("Check contribution per sale.", "راجع المساهمة لكل عملية بيع."),
    ],
    working: [
      t("Working capital / expenses", "رأس المال العامل ÷ المصروفات"),
      t("Plan near-term payments.", "خطط للمدفوعات القريبة."),
    ],
    operating: [
      t("Operating cash / revenue", "النقد التشغيلي ÷ الإيرادات"),
      t("Collect open invoices.", "حصّل الفواتير المفتوحة."),
    ],
    revenue: [
      t("Revenue growth", "نمو الإيرادات"),
      t("Review volume and prices.", "راجع الكميات والأسعار."),
    ],
    expenses: [
      t("Unused spending limit", "المتبقي من حد الإنفاق"),
      t("Check discretionary spending.", "راجع الإنفاق الاختياري."),
    ],
  };
  return panel(
    t("Business health · v2", "صحة المنشأة · ٢"),
    a.score
      ? `<h1>${num(a.scoreTotal)} / ${num(100)}</h1><progress aria-label="${n("health")}" value="${a.scoreTotal}" max="100"></progress>
 <p>${t("Internal indicator only. Credit increases linearly between the two thresholds. Without an expense budget the other weights are rescaled.", "مؤشر داخلي فقط. تزيد النقاط تدريجياً بين الحدين. عند غياب ميزانية المصروفات يعاد توزيع الأوزان.")}</p>
 ${Object.entries(a.scoreDetails)
   .map(
     ([key, d]) =>
       `<div class="line"><span>${info[key][0]} · ${pct(d.value)}</span><strong>${num(a.score[key])} / ${num(d.weight)}</strong></div><small>${pct(d.floor)} → ${pct(d.full)} · ${d.weight > a.score[key] ? info[key][1] : t("Full points", "الدرجة كاملة")}</small>`,
   )
   .join("")}
 ${a.currentCore != null ? `<p>${t("Comparable score excluding budgets, prior → now", "الدرجة المقارنة باستبعاد الميزانية، السابق ثم الحالي")} · ${num(a.previousCore)} → ${num(a.currentCore)}</p>` : ""}`
      : t(
          "Insufficient data. Needs three months of sales and costs, comparable revenue and valid debt.",
          "بيانات غير كافية. يتطلب ثلاثة أشهر من المبيعات والتكاليف وإيرادات سابقة ورصيد دين صالح.",
        ),
  );
}
export function radar() {
  const a = s.summary;
  return panel(
    t("Financial radar", "الرادار المالي"),
    a.alerts.length
      ? a.alerts
          .map((k) => {
            const key = {
              burn: "operating",
              squeeze: "margin",
              collect: "ar",
              due: "ap",
              liquidity: "working",
              shortage: "cash",
              loss: "profit",
              decline: "revenue",
              spending: "expenses",
              negativeDebt: "debt",
            }[k];
            const page = !key
              ? "budgets"
              : ["cash", "ar", "ap", "working", "operating"].includes(key)
                ? "cashflow"
                : "statements";
            const signal = !key
              ? Object.entries(a.targets)
                  .filter(([m, g]) =>
                    k === "missed"
                      ? ["cash", "profit", "revenue"].includes(m) &&
                        g.variance < 0
                      : !["cash", "profit", "revenue"].includes(m) &&
                        g.variance > 0,
                  )
                  .map(([m, g]) => n(m) + " " + money(g.variance))
                  .join(" · ")
              : ["decline", "spending"].includes(k)
                ? pct(a.growth[key])
                : key === "margin"
                  ? pct(a.previous.margin) + " → " + pct(a.margin)
                  : money(a[key]);
            const high = [
              "shortage",
              "negativeDebt",
              "liquidity",
              "burn",
              "loss",
            ].includes(k);
            return `<div class="signal"><strong class="${high ? "error" : ""}">${high ? t("Priority", "أولوية") : t("Review", "مراجعة")} · ${signal}</strong> <small>${periodName()}</small><br>${n(k)} ${btn("go:" + page, n(page), "", "link")}</div>`;
          })
          .join("")
      : t("No alerts for this period.", "لا تنبيهات لهذه الفترة."),
  );
}
export function budgets() {
  const a = s.summary;
  return `<div class="grid"><div class="stack">${[
    ...metrics,
    ...expenseKeys.filter((k) => a.targets[k]),
  ]
    .map((k) => {
      let g = a.targets[k],
        cost = k === "expenses" || expenseKeys.includes(k),
        bad = g && (cost ? g.variance > 0 : g.variance < 0);
      return panel(
        n(k),
        `<form id="target-${k}" class="inline">${field("amount", cost ? t("Spending limit", "حد الإنفاق") : t("Target", "الهدف"), g?.limit / 100 || "", "number", 'required min="0.01" step=".01" max="100000000"')}${submit()}</form>${g ? `<progress aria-label="${n(k)}" max="100" value="${Math.max(0, g.used)}"></progress><div class="line"><span>${money(g.actual)} · ${pct(g.used)}</span><strong class="${bad ? "error" : "positive"}">${bad ? t("Unfavorable", "غير مواتٍ") : t("Favorable", "مواتٍ")} · ${money(g.variance)}</strong></div>` : ""}`,
        g ? ib("dropGoal:" + k, "Trash2", t("Remove target", "حذف الهدف")) : "",
      );
    })
    .join(
      "",
    )}</div><div class="stack">${panel(t("Category budget", "ميزانية الفئة"), `<form id="categoryGoal">${select("metric", t("Category", "الفئة"), expenseKeys)}${field("amount", t("Spending limit", "حد الإنفاق"), "", "number", 'required min=".01" max="100000000" step=".01"')}${submit()}</form>`)}${health()}${radar()}</div></div>`;
}
export function cashflow() {
  const a = s.summary,
    f = a.forecast;
  return `<div class="grid"><div class="stack">${panel(t("Cash movements", "حركة النقد"), rows(a, ["opening", "operating", "investing", "financing", "netFlow", "cash", "ar", "ap"]))}${radar()}${panel(t("Test a cash scenario", "اختبار سيناريو نقدي"), `<p>${t("Average over 4 weeks or 3 months. Add a signed cash change per interval. Partial history can bias estimates.", "متوسط ٤ أسابيع أو ٣ أشهر. أضف التغير النقدي بإشارته لكل فترة. قد تؤثر البيانات الناقصة على التقدير.")}</p><form id="forecast">${select("interval", t("Interval", "الفترة"), ["weeks", "months"])}${field("horizon", t("Periods", "عدد الفترات"), 6, "number", 'min="1" max="24" required')}${field("adjustment", t("Change per period", "التغير لكل فترة"), 0, "number", 'required step=".01"')}${submit(t("Forecast", "تقدير"))}</form>`)}</div><div id="outlook">${panel(t("Cash forecast", "توقعات السيولة"), f ? `<p>${t("Estimate using the trailing three-month average operating cash flow. Assumes no future financing or investing flows.", "تقدير حسب متوسط التدفق النقدي التشغيلي لآخر ثلاثة أشهر دون تدفقات تمويل أو استثمار مستقبلية.")} ${money(f.average)}</p>${projection(f.balances, n("cash"))}${f.balances.map((v, i) => `<div class="line"><span>${t("Month +", "الشهر +")}${num(i + 1)}</span><b class="${v < 0 ? "error" : ""}">${money(v)}</b></div>`).join("")}<p>${t("Runway in months", "مدة كفاية النقد بالأشهر")} · ${f.runway == null ? t("No net operating burn", "لا استنزاف تشغيلي صافٍ") : num(f.runway)}</p>` : `<p>${t("Needs three months with revenue and expenses.", "يتطلب ثلاثة أشهر من الإيرادات والمصروفات.")}</p>`)}</div></div>`;
}
export const adviceActions = {
  dropGoal: async (k, { load }) => {
    if (confirm(t("Remove target?", "حذف الهدف؟"))) {
      await api(
        "/" + p.b + "/target?period=" + p.period + "&metric=" + k,
        "DELETE",
      );
      await load();
    }
  },
  ask,
  ...chatActions,
};
export const adviceForms = {
  analyze,
  categoryGoal: (d, f, ctx) => adviceForms["target-" + d.metric](d, f, ctx),
  forecast: async (d) => {
    const box = $("#outlook");
    const r = await api("/" + p.b + "/forecast?period=" + p.period, "POST", d);
    box.innerHTML = panel(
      t("Estimated closing cash", "الرصيد الختامي المتوقع"),
      r
        ? `<p>${t("Net change per period", "صافي التغير لكل فترة")} · ${money(r.flow)}</p>${projection(
            r.balances.map((x) => x.cash),
            n("cash"),
          )}${r.balances.map((v) => `<div class="line"><span>${date(v.date, { year: "numeric", month: "short", day: "numeric" })}</span><b class="${v.cash < 0 ? "error" : ""}">${money(v.cash)}</b></div>`).join("")}`
        : t("Insufficient data", "بيانات غير كافية"),
    );
    box.scrollIntoView({ block: "nearest" });
  },
  ask: (d) => ask(d.text),
  ...Object.fromEntries(
    allGoals.map((metric) => [
      "target-" + metric,
      async (d, f, { load }) => {
        await api("/" + p.b + "/target?period=" + p.period, "PUT", {
          metric,
          amount: d.amount,
        });
        await load();
        toast(t("Target saved", "تم حفظ الهدف"));
      },
    ]),
  ),
};
