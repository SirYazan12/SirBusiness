import { t, n, money, pct, num, esc } from "./ui.js";

const bold = (x) => `<strong>${x}</strong>`;
const cash = (v) => bold(money(v));
const movement = (name, x, plural = false) =>
  !x
    ? ""
    : x.delta === 0
      ? t(name + " was unchanged", (plural ? "لم تتغير " : "لم يتغير ") + name)
      : name +
        " " +
        (x.delta > 0
          ? t("rose by ", plural ? "ارتفعت بمقدار " : "ارتفع بمقدار ")
          : t("fell by ", plural ? "انخفضت بمقدار " : "انخفض بمقدار ")) +
        money(Math.abs(x.delta));

export function goalText(x) {
  const { value, current, target, gap, half, rest } = x;
  const reserve = x.kind === "reserveGoal",
    cut = x.kind === "costGoal";
  const basis = reserve
    ? t(
        "To cover " + num(value) + " months without receipts, aim for ",
        "لتغطية " + num(value) + " أشهر دون تحصيل، تحتاج إلى ",
      )
    : cut
      ? t(
          "A " +
            pct(value / 100) +
            " expense reduction sets a spending ceiling of ",
          "خفض المصروفات بنسبة " + pct(value / 100) + " يضع سقف الإنفاق عند ",
        )
      : t(
          "At current sales, a net margin of " +
            pct(value / 100) +
            " requires profit of ",
          "عند ثبات المبيعات، يتطلب هامش صافٍ قدره " +
            pct(value / 100) +
            " ربحًا بقيمة ",
        );
  const actual = reserve ? n("cash") : cut ? n("expenses") : n("profit");
  let body = basis + cash(target) + ". " + actual + " " + money(current) + ". ";
  if (!gap)
    return body + t("You already meet this target.", "حققت هذا الهدف بالفعل.");
  body += t("The gap is ", "الفجوة ") + cash(gap) + ". ";
  if (reserve)
    return (
      body +
      t(
        "Build the reserve from collected cash, or reduce recurring obligations. Collecting invoices earlier helps timing only.",
        "كوّن الاحتياطي من المتحصلات أو خفّض الالتزامات المتكررة. تعجيل التحصيل يحسّن التوقيت فقط.",
      )
    );
  return (
    body +
    t("Test savings of ", "اختبر وفرًا قدره ") +
    money(gap) +
    t(
      " in one category, or split the savings between suppliers and operations by ",
      " في بند واحد، أو وزّع الوفر بين الموردين والتشغيل بمقدار ",
    ) +
    money(half) +
    t(" and ", " و") +
    money(rest) +
    t(
      ". Check contract limits and service quality first.",
      ". راجع شروط العقود وجودة الخدمة أولًا.",
    )
  );
}

export function lead(r) {
  const v = r.values || {},
    c = r.comparison,
    k = r.tool,
    has = (key) => r.tools?.includes(key);
  if (
    r.clarify ||
    r.source !== "ledger" ||
    k === "reset" ||
    has("verify") ||
    has("runway") ||
    has("unitProfit") ||
    has("expenseRatio")
  )
    return "";
  if (k === "budget" && r.targets?.expenses) {
    const d = r.targets.expenses.variance;
    return d === 0
      ? t("Expenses match the budget.", "المصروفات مطابقة للميزانية.")
      : (d > 0
          ? t(
              "Expenses exceeded budget by ",
              "تجاوزت المصروفات الميزانية بمقدار ",
            )
          : t(
              "Expenses were below budget by ",
              "قلّت المصروفات عن الميزانية بمقدار ",
            )) +
          cash(Math.abs(d)) +
          ".";
  }
  const overview = ["compare", "overview", "decisions", "improve"].includes(k);
  let sentences = [];
  if ((overview || has("profit")) && v.profit != null) {
    sentences.push(
      t("Your net result was ", "صافي نتيجتك ") +
        cash(v.profit) +
        (v.margin != null
          ? t(" on a margin of ", " بهامش ") + pct(v.margin)
          : "") +
        ".",
    );
    if (c?.profit) {
      sentences.push(
        movement(n("profit"), c.profit) +
          (c.profit.growth != null ? " (" + pct(c.profit.growth) + ")" : "") +
          t(" versus the previous period.", " مقارنة بالفترة السابقة."),
      );
      if (overview)
        sentences.push(
          movement(n("revenue"), c.revenue, true) +
            t(" and ", "، و") +
            movement(n("expenses"), c.expenses, true) +
            ".",
        );
    }
  }
  if (has("sales") && v.revenue != null)
    sentences.push(
      t("Sales totaled ", "بلغت المبيعات ") + cash(v.revenue) + ".",
    );
  if (has("cash") && v.cash != null)
    sentences.push(
      t("Closing cash was ", "بلغ رصيد النقد في نهاية الفترة ") +
        cash(v.cash) +
        ".",
    );
  if (has("cost") && v.expenses != null)
    sentences.push(
      t("Expenses totaled ", "بلغت المصروفات ") + cash(v.expenses) + ".",
    );
  const driver = r.drivers?.[0];
  if ((overview || has("cost")) && driver?.delta)
    sentences.push(
      t("The largest cost movement was in ", "أكبر تغيّر في التكاليف كان في ") +
        n(driver.category) +
        " (" +
        (driver.delta > 0 ? "+" : "") +
        money(driver.delta) +
        ").",
    );
  if ((overview || has("cash")) && v.operating != null) {
    sentences.push(
      t(
        "Operations generated a net cash flow of ",
        "صافي التدفق النقدي التشغيلي ",
      ) +
        money(v.operating) +
        ".",
    );
    if (v.ap > v.cash || v.operating < 0)
      sentences.push(
        t(
          "Check payment dates before committing cash.",
          "راجع مواعيد السداد قبل أي التزام جديد.",
        ),
      );
    else if (v.ar > 0)
      sentences.push(
        t(
          "Outstanding customer invoices total ",
          "تبلغ مستحقاتك لدى العملاء ",
        ) +
          money(v.ar) +
          t(". Check when they will be collected.", ". راجع مواعيد تحصيلها."),
      );
  }
  return sentences
    .map((line, i) => (i > 0 && i % 3 === 0 ? "<br>" : "") + line)
    .join(" ");
}

// Permit emphasis only. Model content never becomes raw HTML.
function prose(text) {
  return esc(text).replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
}
export function checkpoints(r) {
  const plan = r.objective || r;
  if (!plan.checkpoints || plan.gap <= 0) return "";
  const reserve = plan.kind === "reserveGoal";
  return `<div class="milestones"><strong>${t("Track the gap in four steps", "تابع الفجوة على أربع مراحل")}</strong>
 <p>${reserve ? t("Set aside equal amounts over four months, assuming no withdrawals. Review the accumulated reserve at each month end.", "ادّخر مبالغ متساوية على أربعة أشهر دون سحب، وراجع الرصيد المضاف في نهاية كل شهر.") : t("At four equal intervals in the month, compare cumulative improvement against the same share of the baseline. This assumes activity is evenly spread.", "في أربع محطات متساوية خلال الشهر، قارن التحسّن التراكمي بنفس الجزء من فترة الأساس. يفترض ذلك توزيع النشاط بالتساوي.")}</p>
 <ol>${plan.checkpoints.map((v, i) => `<li><small>${reserve ? t("Month", "الشهر") : t("Check", "محطة")} ${num(i + 1)}</small><strong>${money(v)}</strong></li>`).join("")}</ol>
 <p>${reserve ? t("If collections slip, revise the timeline before taking on a new commitment.", "إذا تأخر التحصيل، راجع المدة قبل أي التزام جديد.") : t("If you fall behind, compare invoices and volumes before changing prices or cutting service.", "إذا تأخرت عن الخطة، قارن فواتير التوريد وكميات البيع قبل تعديل السعر أو خفض مستوى الخدمة.")}</p></div>`;
}
export function narrative(r) {
  const block = (heading, text) =>
    text ? `<p><strong>${heading}</strong> · ${prose(text)}</p>` : "";
  return (
    (r.interpretation ? `<p>${prose(r.interpretation)}</p>` : "") +
    block(t("What to watch", "انتبه إلى"), r.tradeoff) +
    (r.advice
      ? `<div class="advice">${block(t("Next step", "الخطوة التالية"), r.advice)}</div>`
      : "")
  );
}
