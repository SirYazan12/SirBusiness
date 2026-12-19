import {
  p,
  t,
  n,
  state as s,
  num,
  pct,
  money,
  icon,
  orb,
  date,
  btn,
  ib,
  panel,
  rows,
  esc,
  currency,
} from "./ui.js";
const colors = [
  "#47765e",
  "#91b295",
  "#e1b475",
  "#92aabc",
  "#bcabc9",
  "#ba8476",
  "#80958b",
  "#ce9752",
];
export const metrics = ["revenue", "expenses", "profit", "cash"];
function curve(data) {
  return data
    .map(([x, y], i) => {
      if (!i) return `M${x} ${y}`;
      let [a, b] = data[i - 1],
        dx = (x - a) * 0.44;
      return `C${a + dx} ${b},${x - dx} ${y},${x} ${y}`;
    })
    .join(" ");
}
function spark(k) {
  const vs = s.summary.trend.map((d) => d[k]),
    low = Math.min(...vs),
    range = Math.max(...vs) - low || 1;
  const d = curve(vs.map((v, i) => [i * 8, 30 - (27 * (v - low)) / range]));
  return `<svg aria-hidden="true" class="spark" viewBox="0 0 88 32"><defs><linearGradient id="${k}" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".21"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs><path d="${d} L88 32 H0Z" fill="url(#${k})"/><path d="${d}" stroke="currentColor" fill="none" stroke-width="2"/></svg>`;
}
export function cards() {
  const a = s.summary;
  return `<div class="cards">${metrics
    .map((k, i) => {
      const g = a.growth[k],
        bad = k === "expenses" ? g > 0 : g < 0;
      return `<button class="panel card c${i}" data-act="metric:${k}"><span class="row"><span class="tile">${icon(["TrendingUp", "TrendingDown", "ChartNoAxesCombined", "Wallet"][i], 20)}</span>${[t("Total revenue", "إجمالي الإيرادات"), t("Total expenses", "إجمالي المصروفات"), n("profit"), n("cash")][i]}</span><strong>${money(a[k])}</strong><span class="row delta">${g != null ? `<span class="badge ${bad ? "loss" : ""}"><span class="sr">${g < 0 ? t("Decrease", "انخفاض") : g === 0 ? t("Unchanged", "دون تغيير") : t("Increase", "ارتفاع")}</span>${icon(g < 0 ? "ArrowDownRight" : "ArrowUpRight", 14)}${pct(Math.abs(g))}</span> ${t("vs previous", "مقارنة بالسابق")}` : t("No comparison", "لا توجد مقارنة")}</span>${spark(k)}</button>`;
    })
    .join("")}</div>`;
}
function chart() {
  const data = s.span ? s.summary.trend.slice(-s.span) : s.summary.series;
  const [u, v] =
    s.measure === "cash"
      ? ["operating", "netFlow"]
      : s.measure === "profit"
        ? ["profit", "operating"]
        : ["revenue", "expenses"];
  const values = data.flatMap((r) => [r[u], r[v]]),
    low = Math.min(0, ...values),
    max = Math.max(100, ...values) - low,
    base = 10 ** Math.floor(Math.log10(max / 4)),
    step = Math.ceil(max / 4 / base) * base,
    zero = 200 + (200 * low) / (step * 4);
  const label = (r, long = false) =>
    r.day.length === 7
      ? date(r.day + "-01", {
          month: "short",
          year: long ? "numeric" : undefined,
        })
      : date(r.day);
  const path = (k, color) => {
    const d = curve(
      data.map((r, i) => [
        (600 * i) / (data.length - 1),
        zero - (50 * r[k]) / step,
      ]),
    );
    return `<defs><linearGradient id="area${k}" x2="0" y2="1"><stop stop-color="${color}" stop-opacity=".19"/><stop offset="1" stop-color="${color}" stop-opacity=".01"/></linearGradient></defs><path fill="url(#area${k})" d="${d} L600 ${zero} H0Z"/><path class="stroke" d="${d}" fill="none" stroke="${color}" stroke-width="2.8" vector-effect="non-scaling-stroke"/>`;
  };
  const chart = `<div class="legend row"><span><i></i>${n(u)}</span><span><i></i>${n(v)}</span></div>
 <div class="plot" dir="ltr">${[0, 1, 2, 3, 4].map((i) => `<div style="bottom:${i * 25}%" class="guide"><span>${((low + i * step) / 100).toLocaleString(p.ar ? "ar" : "en", { notation: "compact", numberingSystem: p.digits })}</span></div>`).join("")}
 <svg viewBox="0 0 600 200" preserveAspectRatio="none" aria-hidden="true"><path d="M0 ${zero}H600" stroke="var(--accent)" stroke-dasharray="4 4"/>${path(u, "var(--green)")}${path(v, "var(--gold)")}</svg>
 ${data.map((r, i) => `<button class="point" data-act="drill:${r.day}" style="left:${(100 * i) / (data.length - 1)}%;width:${100 / data.length}%" aria-label="${label(r, true)} · ${n(u)} ${num(r[u] / 100)} · ${n(v)} ${num(r[v] / 100)}" ${r.day.startsWith("1999") ? "disabled" : ""}><span class="tooltip ${i < data.length / 3 ? "start" : i > data.length * 0.65 ? "end" : ""}" dir="auto">${label(r, true)}<br>${n(u)} ${money(r[u])}<br>${n(v)} ${money(r[v])}</span>${i % Math.ceil(data.length / 12) === 0 ? `<span class="tick">${label(r)}</span>` : ""}</button>`).join("")}</div>`;
  return panel(
    t("Financial overview", "نظرة مالية عامة"),
    chart,
    `<div class="row chartTools"><select id="measure" class="small" aria-label="${t("Metrics", "المؤشرات")}">${["revenue", "profit", "cash"].map((k) => `<option value="${k}" ${s.measure === k ? "selected" : ""}>${k === "revenue" ? n("sales") : k === "cash" ? n("cashflow") : n(k)}</option>`).join("")}</select><select class="small" aria-label="${t("Chart range", "نطاق الرسم")}" id="span">${[12, 6, 0].map((v) => `<option value="${v}" ${s.span === v ? "selected" : ""}>${v ? t("Last " + v + " months", "آخر " + num(v) + " أشهر") : t("Selected period", "الفترة المحددة")}</option>`).join("")}</select></div>`,
    "overview",
  );
}
function breakdown() {
  const cats = Object.entries(s.summary.categories).sort((a, b) => b[1] - a[1]),
    total = s.summary.expenses;
  let offset = 0;
  const segments = cats
    .map(([k, v], i) => {
      const f = (v * 100) / total;
      const seg = `<circle cx="60" cy="60" r="51" fill="none" stroke="${colors[i]}" stroke-width="16" pathLength="100" stroke-dasharray="${Math.max(f - 0.65, f * 0.85)} 100" stroke-dashoffset="-${offset}" />`;
      offset += f;
      return seg;
    })
    .join("");
  const list = cats
    .map(
      ([k, v], i) =>
        `<button class="cat" data-act="category:${k}"><i style="background:${colors[i]}"></i>${n(k)}<b>${pct((v * 100) / total)}</b></button>`,
    )
    .join("");
  return panel(
    t("Expense breakdown", "توزيع المصروفات"),
    total
      ? `<div class="breakdown"><div class="ring"><svg viewBox="0 0 120 120">${segments}</svg><div><small>${t("Total", "الإجمالي")} (${currency()})</small><strong>${num(total / 100)}</strong></div></div><div class="cats">${list}</div></div>`
      : empty(),
    ib("category:out", "ArrowUpRight", n("expenses")),
    "expense",
  );
}
export const empty = () =>
  `<p class="empty">${t("No entries in this selection.", "لا توجد معاملات ضمن هذا الاختيار.")}</p>`;
export function table(entries, short = false) {
  if (!entries.length) return empty();
  return `<div class="table">${entries
    .map((r) => {
      const incoming = ["sale", "loan", "capital"].includes(r.kind),
        pending = !r.paid || r.paid > s.summary.end;
      return `<button class="tr" data-act="entry:${r.id}"><span class="tile ${incoming ? "" : "out"}">${icon({ sales: p.b === 1 ? "Coffee" : "ShoppingBag", online: "ShoppingCart", rent: "Building2", utilities: "Zap", payroll: "Users", marketing: "Megaphone", supplies: "Package" }[r.category] || "ReceiptText", 17)}</span><span class="title">${esc(p.ar && r.arabic ? r.arabic : r.title)}<small>${date(r.day)} · ${n(r.kind)}</small></span><span class="category">${n(r.category)}</span>${short ? "" : `<span class="status">${pending ? t("Pending", "معلّق") : t("Paid", "مدفوع")}</span>`}<strong class="${incoming ? "positive" : ""}" dir="ltr">${incoming ? "+" : "−"} ${money(r.cents)}</strong></button>`;
    })
    .join("")}</div>`;
}
export function insight() {
  const a = s.summary;
  return panel(
    orb + t("SirBusiness AI", "مساعد سيربزنس"),
    `<p>${a.margin == null ? t("Add sales and expenses to see your net margin.", "أضف المبيعات والمصروفات لعرض هامش الربح.") : t(`For every 100 ${currency()} in revenue, your net result was <b>${num(a.margin)} ${currency()}</b>. Compare this with your cash flow to see what’s been collected.`, `لكل ١٠٠ ${currency()} من الإيرادات بلغ صافي النتيجة <b>${num(a.margin)} ${currency()}</b>. قارن ذلك بالتدفق النقدي لمعرفة المبالغ المحصّلة.`)}</p>${btn("go:ai", t("Explore insights", "استكشف التحليلات") + icon("ArrowRight", 16), "", "soft")}`,
    `<small>${t("Ledger insight", "من السجلات")}</small>`,
    "insight",
  );
}
export function dashboard() {
  const a = s.summary;
  const advanced =
    p.mode === "professional"
      ? `<div class="grid">${panel(t("Operating performance", "الأداء التشغيلي"), rows(a, ["gross", "margin", "operating"]), btn("go:statements", n("statements"), "", "link"))}${panel(t("Liquidity", "السيولة"), rows(a, ["working", "ar", "ap"]), btn("go:cashflow", n("cashflow"), "", "link"))}</div>`
      : p.mode === "entrepreneur"
        ? panel(
            t("Plan a launch", "خطط للإطلاق"),
            `<p>${t("Test your unit costs, compare startup investments and see how much sales volume you need.", "اختبر تكاليف الوحدة وقارن استثمارات التأسيس وحدد حجم المبيعات المطلوب.")}</p><div class="filters">${btn("go:studio", n("studio"), "BriefcaseBusiness", "primary")}${btn("go:lab", n("pricing"), "Calculator")}${btn("go:sim", n("sim"), "SlidersHorizontal")}</div>`,
          )
        : "";
  const goals = Object.keys(a.targets)
    .map(
      (k) =>
        `<div class="line"><span>${n(k)}</span><strong>${pct(a.targets[k].used)}</strong></div><progress aria-label="${n(k)}" max="100" value="${Math.max(0, a.targets[k].used)}"></progress>`,
    )
    .join("");
  return (
    advanced +
    cards() +
    `<div class="split">${chart()}${breakdown()}${panel(t("Recent transactions", "أحدث المعاملات"), table(s.entries.slice(0, 5), true), btn("go:transactions", t("View all", "عرض الكل") + icon("ArrowRight", 15), "", "link"))}<div class="stack">${insight()}${panel(t("Profitability", "الربحية"), rows(s.summary, ["gross", "margin"]))}</div>${panel(n("budgets"), goals || empty(), btn("go:budgets", t("Manage", "إدارة"), "", "link"))}${panel(t("Business health", "صحة المنشأة"), `<h1>${a.score ? num(a.scoreTotal) + " / " + num(100) : t("Insufficient data", "بيانات غير كافية")}</h1>${a.alerts.map((k) => `<p class="error">${n(k)}</p>`).join("")}`, btn("go:budgets", t("Details", "التفاصيل"), "", "link"))}</div>`
  );
}
export function statements() {
  const a = s.summary;
  return `<p class="notice">${t("Unaudited demo · Accrual income, actual settlements and closing balances. Only recorded items are included. No automatic tax, inventory or depreciation. Loans treated as long term.", "مثال غير مدقق · الدخل على أساس الاستحقاق والمدفوعات الفعلية والأرصدة الختامية. يشمل المسجل فقط دون احتساب آلي للضريبة أو المخزون أو الإهلاك. القروض طويلة الأجل.")}</p><div class="grid">${panel(t("Income statement", "قائمة الدخل"), rows(a, ["revenue", "cogs", "gross", "opex", "profit", "grossMargin", "margin"]) + btn("journal", t("View journal", "عرض اليومية"), "FileText", "link"))}${panel(n("cashflow"), rows(a, ["opening", "operating", "investing", "financing", "netFlow", "cash"]))}${panel(t("Balance sheet", "قائمة المركز المالي"), rows(a, ["cash", "ar", "equipment", "assets", "ap", "debt", "liabilities", "equity"]))}${panel(t("Period ratios", "نسب الفترة"), rows(a, ["working", "current", "quick", "debtEquity", "debtRatio", "roa", "roe"]) + `<p>${t("Returns use average opening and closing balances. A dash indicates an unavailable ratio.", "يعتمد العائد على متوسط رصيدي أول وآخر الفترة. تشير الشرطة إلى عدم توفر النسبة.")}</p>`)}</div>`;
}
