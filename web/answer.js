import { checkpoints, goalText, lead, narrative } from "./brief.js";
import { insight, projection, failure } from "./insight.js";
import {
  t,
  n,
  num,
  p,
  money,
  pct,
  esc,
  btn,
  rows,
  periodName,
  business,
  names,
} from "./ui.js";
Object.assign(names, {
  expenseChange: ["Expense change", "تغيّر المصروفات"],
  fixedPeriod: ["Fixed costs this period", "تكاليف الفترة الثابتة"],
  capitalStudy: ["Initial capital", "الاستثمار الأولي"],
});
const label = (k) =>
  n({ fixed: "fixedPeriod", capital: "capitalStudy" }[k] || k);
function value(k, v) {
  if (
    ["margin", "grossMargin", "roi", "irr", "roe", "roa", "debtRatio"].includes(
      k,
    )
  )
    return pct(v);
  if (
    [
      "quick",
      "current",
      "debtEquity",
      "payback",
      "discounted",
      "breakUnits",
    ].includes(k)
  )
    return num(v);
  return money(v);
}
export function engine(x) {
  if (["8b", "4b"].includes(x)) return "Qwen3 " + x.toUpperCase() + " · Ollama";
  if (x === "gemini") return "Google Gemini";
  if (x === "model") return t("E5 · local fallback", "E5 · بديل محلي");
  if (x === "guard") return t("Scope check", "تحقق من النطاق");
  return t("Local rules", "قواعد محلية");
}
export function edits(changes = {}) {
  return Object.entries(changes)
    .map(
      ([k, v]) =>
        ({
          revenue: n("revenue"),
          fixedRate: t("Fixed costs", "التكاليف الثابتة"),
          variableRate: t("Variable costs", "التكاليف المتغيرة"),
          expenses: n("expenses"),
          price: n("price"),
          volume: t("Volume", "الكمية"),
          salaries: n("salaries"),
        })[k] +
        " " +
        (k === "salaries"
          ? money(Math.round(Number(v) * 100))
          : pct(Number(v))),
    )
    .join(" · ");
}
function clarification(k) {
  return (
    {
      customers: t(
        "Visitor count, average age and repeat rate cannot be calculated here. They require dated visits, anonymous customer IDs and age bands. A sale is not a unique visitor.",
        "لا تسجّل الدفاتر عدد الزوار أو متوسط العمر أو نسبة العودة. نحتاج إلى تواريخ الزيارات ومعرّفات عملاء مجهولة وبيانات الأعمار. قد تتكرر مبيعات العميل الواحد.",
      ),
      goal: t(
        "Which month and target should I use? Give a margin, a percentage saving or months of cash cover.",
        "أي شهر وهدف تقصد؟ حدّد هامش الربح أو نسبة التوفير أو عدد أشهر الاحتياطي.",
      ),
      target: t(
        "Choose a month and enter the desired net profit in full.",
        "اختر شهراً وأدخل مبلغ صافي الربح المستهدف.",
      ),
      scope: t(
        "I can help with this business’s figures. Which measure or decision should we look at?",
        "أقدر أساعدك في أرقام هذا المشروع. أي مؤشر أو قرار تبي نراجعه؟",
      ),
      period: t(
        "Choose one reporting month above. Choose a horizon of one to twelve months.",
        "اختر شهراً محدداً من الأعلى. حدّد أفق التوقع من شهر إلى اثني عشر شهراً.",
      ),
      separate: t(
        "Test the change for the selected period first. A next-month forecast uses a different baseline.",
        "جرّب التغيير للفترة المختارة أولاً. توقع الشهر القادم يستخدم أساساً مختلفاً.",
      ),
      expired: t(
        "This context has expired or changed. Start a new chat and reattach any file.",
        "تغيّر سياق المحادثة أو انتهت صلاحيته. ابدأ محادثة جديدة وأرفق الملف مجدداً.",
      ),
      history: t(
        "There isn’t enough comparable history. Forecasts need three consecutive months with sales and expenses.",
        "البيانات السابقة لا تكفي. يلزم للتوقع ثلاثة أشهر متتالية فيها مبيعات ومصروفات.",
      ),
      change: t(
        "Please give a signed percentage per change or one full wage amount. For example, raise prices 10% and cut costs 5%.",
        "حدد نسبة واتجاه كل تغيير أو اكتب مبلغ الراتب كاملاً. مثلاً ارفع السعر ١٠٪ وخفّض المصاريف ٥٪.",
      ),
      file: t(
        "Attach a supported file with the requested figures, or detach it to ask about your ledger. I only use recognized financial fields.",
        "أرفق ملفاً يحتوي على الأرقام المطلوبة أو أزل المرفق للرجوع للسجلات. أستخدم الحقول المالية المعروفة فقط.",
      ),
      price: t(
        "What is your unit cost and target margin? Try “Unit cost 20, target margin 25%”.",
        "كم تكلفة الوحدة وما الهامش المستهدف؟ جرّب «تكلفة الوحدة ٢٠ وهامش الربح ٢٥٪».",
      ),
      plan: t(
        "I need one saved study. Open the studio to create one or compare several.",
        "أحتاج إلى دراسة محفوظة واحدة. افتح الاستوديو لإعداد دراسة أو مقارنة عدة دراسات.",
      ),
      budget: t(
        "Set a target for this period before comparing progress.",
        "حدّد هدفاً للفترة أولاً حتى نقدر نقيس التقدّم.",
      ),
      empty: t(
        "There is no history here yet. Choose a different period or business.",
        "ما فيه بيانات كافية هنا. اختر فترة أو منشأة أخرى.",
      ),
    }[k] ||
    t("Please clarify the financial question.", "وضّح السؤال المالي من فضلك.")
  );
}
function delta(v) {
  return v === 0
    ? t("No change", "دون تغيّر")
    : (v > 0 ? t("Up by ", "زيادة بمقدار ") : t("Down by ", "انخفاض بمقدار ")) +
        money(Math.abs(v));
}
function summary(values, keys) {
  return `<div class="facts">${keys.map((k) => `<div><small>${label(k)}</small><strong>${value(k, values[k])}</strong></div>`).join("")}</div>`;
}
export function explain(r) {
  const {
    source,
    tool: k,
    values: v = {},
    prior = {},
    scenario,

    targets,
    actions,
  } = r;
  const keys = Object.keys(v);
  let title = {
    business: t("Business guidance", "إرشاد للمشروع"),
    objective: t("Planning target", "هدف تخطيطي"),
    ledger: t("Recorded", "فعلي"),
    forecast: t("Forecast · estimate", "توقع تقديري"),
    stress: t("Hypothetical stress test", "اختبار ضغط افتراضي"),
    goal: t("Target · alternatives", "هدف وبدائل"),
    scenario: t("Simulation only", "محاكاة فقط"),
    document: t("File only", "من الملف فقط"),
    study: t("Study", "دراسة"),
    pricing: t("Pricing estimate", "تقدير السعر"),
    clarify: t("More information needed", "نحتاج تفاصيل إضافية"),
  }[source];
  let html = "",
    page =
      {
        sales: "transactions",
        cost: "transactions",
        budget: "budgets",
        cash: "cashflow",
        forecast: "cashflow",
        pricing: "lab",
        investment: "studio",
        branch: "sim",
        health: "budgets",
        alerts: "budgets",
        improve: "sim",
      }[k] || "statements";
  if (r.clarify) {
    html = clarification(r.clarify);
    page = { budget: "budgets", price: "lab", plan: "studio", change: "sim" }[
      r.clarify
    ];
  } else if (source === "business") {
    page = null;
    if (!r.interpretation && !r.advice && r.stage === "final")
      html = t(
        "I could not generate an explanation. Tell me what decision you face and which alternatives you want to compare.",
        "تعذّر توليد الشرح. ما القرار الذي تفكر فيه وما البدائل التي تريد مقارنتها؟",
      );
  } else if (r.objective) {
    page = "budgets";
    html = goalText(r.objective);
  } else if (k === "reset") {
    html =
      (r.before != null
        ? `<p>${t("Final simulated net profit", "صافي الربح في آخر محاكاة")} <strong>${money(r.before)}</strong> · ${delta(r.before - r.actual)}</p><p>${t("Recorded profit", "الربح الفعلي")} ${money(r.actual)}</p>`
        : "") +
      t(
        "Scenario cleared. Future answers start with your recorded figures.",
        "تم مسح الافتراضات. سنبدأ من الأرقام الفعلية.",
      );
    page = null;
  } else if (scenario) {
    page = "sim";
    html = `<p class="takeaway">${t("Under these assumptions, your net result would be ", "بهذه الافتراضات، يصبح صافي النتيجة ")}<strong>${money(scenario.profit)}</strong>. ${delta(r.impact)} ${t("versus actuals.", "مقارنة بالفعلي.")}</p><div>${edits(r.changes)}</div><p>${n("cash")} · ${money(scenario.cash)}</p>
 <p>${r.hold ? t("Expenses stay at their adjusted level as volume changes. Incremental sales and expenses settle immediately.", "نثبّت المصروفات عند مستواها المعدّل مع تغيّر الكمية، ونفترض تحصيل وسداد الفروق فوراً.") : t("Volume changes scale variable costs. Expense cuts apply to existing fixed and variable costs. New wages are added separately. Changes settle immediately.", "تتغيّر التكاليف المتغيرة مع الكمية. يسري خفض المصاريف على التكاليف الثابتة والمتغيرة الحالية، ثم تُضاف الرواتب الجديدة. نفترض السداد الفوري.")}</p>
 <details ${p.mode === "professional" ? "open" : ""}><summary>${t("Original and simulated amounts", "الأصل والمحاكاة")}</summary>${keys.map((key) => `<div class="line">${n(key)}<strong><bdi dir="ltr"><bdi>${money(v[key])}</bdi> → <bdi>${money(scenario[key])}</bdi></bdi></strong></div>`).join("")}</details>`;
    if (scenario.profit < 0 || scenario.cash < 0)
      html += `<p class="error">${t("The scenario produces a loss or a cash shortage.", "تنتج عن السيناريو خسارة أو عجز نقدي.")}</p>`;
  } else if (r.projection) {
    html = projection(r);
    page = "cashflow";
  } else if (source === "study") {
    html =
      esc(r.plan) +
      summary(v, ["npv", "irr", "roi"]) +
      summary(v, ["payback", "discounted", "breakUnits"]) +
      `<p>${t("NPV at −20% / +20% volume", "صافي القيمة الحالية عند خفض ورفع الكمية ٢٠٪")} · ${r.sensitivity.map(money).join(" / ")}</p>`;
  } else if (source === "document") {
    page = null;
    html =
      summary(v, keys) +
      t(
        "Recognized fields only. Check the file’s currency and reporting period.",
        "الحقول المعروفة فقط. تحقّق من عملة الملف وفترته.",
      );
  } else if (source === "pricing") {
    html =
      summary(v, keys) +
      t(
        "Cost divided by one minus the target margin, rounded up. Excludes tax, fees and discounts.",
        "التكلفة مقسومة على واحد ناقص الهامش المستهدف مع التقريب للأعلى. دون ضرائب أو رسوم أو خصومات.",
      );
  } else {
    let focus = keys.slice(0, 3);
    if (k === "overview") focus = ["revenue", "profit", "operating"];
    if (k === "compare") focus = ["profit", "revenue", "expenses"];
    if (r.tools?.length > 1)
      focus = [
        ...new Set([
          ...r.tools
            .map(
              (x) =>
                ({
                  profit: "profit",
                  cost: "expenses",
                  sales: "revenue",
                  cash: "cash",
                })[x],
            )
            .filter((x) => x in v),
          ...focus,
        ]),
      ].slice(0, 4);
    if (keys.includes(r.focus) && k !== "breakEven")
      focus = [...new Set([r.focus, ...focus])].slice(0, 4);
    if (r.score != null)
      html += `<strong>${n("health")} · ${num(r.score)} / ${num(100)}</strong>`;
    if (r.count != null)
      html += `<p>${n("transactions")} · ${num(r.count)}</p>`;
    focus = focus.filter((x) => keys.includes(x));
    const direct = insight(r, delta);
    if (direct) html = direct + html;
    if (!direct || r.tools.length > 1 || k === "compare")
      html += summary(v, focus);
    else focus = [];
    if (
      k === "compare" ||
      k === "overview" ||
      k === "profit" ||
      k === "sales" ||
      k === "cost"
    ) {
      const metrics =
        k === "compare"
          ? Object.keys(prior).filter((x) => x !== "margin")
          : [k === "overview" ? "profit" : focus[0]];
      html +=
        `<small>${t("Compared with", "مقارنة مع")} <bdi>${r.previousPeriod.join(" – ")}</bdi></small>` +
        metrics
          .filter((x) => Number.isSafeInteger(prior[x]))
          .map(
            (x) =>
              `<div class="line">${n(x)}<strong>${delta(v[x] - prior[x])}</strong></div>`,
          )
          .join("");
    }
    if (k === "cash" || k === "overview" || r.tools?.includes("cash"))
      html += `<p>${t("Profit includes unpaid invoices. Operating cash reflects collections and payments. Check outstanding customer and supplier balances before committing cash.", "يشمل الربح الفواتير الآجلة، بينما يعكس النقد التشغيلي التحصيل والمدفوعات. راجع المستحقات لدى العملاء وللموردين قبل الالتزام بمصروف جديد.")}</p>`;
    if (k === "branch" && !r.decisionFacts)
      html += t(
        "Test rent, staffing, equipment and slower sales together before expanding.",
        "اختبر أثر الإيجار والرواتب والمعدات وتباطؤ المبيعات معاً قبل التوسع.",
      );
    if (k === "breakEven")
      html += t(
        "Fixed costs divided by contribution margin. A dash means the contribution cannot cover fixed costs.",
        "التكاليف الثابتة مقسومة على نسبة المساهمة. الشرطة تعني أن المساهمة لا تغطي التكاليف الثابتة.",
      );
    if (targets)
      html +=
        Object.entries(targets)
          .map(
            ([name, x]) =>
              `<div class="line">${n(name)} · ${money(x.actual)} / ${money(x.limit)}<strong>Δ ${money(x.variance)}</strong></div>`,
          )
          .join("") +
        t(
          "Actual less target. Positive cost differences are overruns.",
          "الفرق هو الفعلي ناقص المستهدف. فرق المصروفات الموجب يعني تجاوز الحد.",
        );
    if (r.categories?.length) {
      html +=
        `<p>${t("Overall expense change", "التغيّر الكلي للمصروفات")} · ${delta(r.expenseDelta)}</p><details open><summary>${t("All contributing categories", "جميع الفئات المساهمة")}</summary>` +
        r.categories
          .map(
            (x) =>
              `<div class="line">${n(x.category)} · ${money(x.amount)}<strong>${delta(x.delta)}</strong></div>`,
          )
          .join("") +
        t(
          "These movements show where to investigate. Compare quantities and supplier invoices to check the cause.",
          "تبيّن الأرقام أين تغيّر الصرف. قارن الكميات وفواتير الموردين للتحقق من السبب.",
        );
      html += "</details>";
    }
    if (actions?.length && p.mode === "entrepreneur")
      html += `<p>${t("Try one change on a small scale and track gross profit and repeat orders before expanding.", "جرّب تغييراً واحداً على نطاق صغير وتابع إجمالي الربح وتكرار الطلبات قبل التوسع.")}</p>`;
    if (actions?.length)
      html +=
        `<p>${t("Independent ideas, ranked by potential profit impact", "أفكار مستقلة مرتّبة حسب أثرها المحتمل على الربح")}</p>` +
        actions
          .map(
            (a) =>
              `<div class="line">${a.lever === "price" ? t("Test prices +2% at unchanged volume", "اختبر رفع السعر ٢٪ مع ثبات الكمية") : t("Reduce ", "خفّض ") + n(a.lever) + " " + pct(5)}<strong>+ ${money(a.impact)}</strong></div>`,
          )
          .join("") +
        t(
          "Each estimate holds other factors constant. Check demand and service quality first.",
          "نفترض ثبات العوامل الأخرى لكل تقدير. اختبر الطلب وجودة الخدمة أولاً.",
        );
    if (r.sparse)
      html += `<p>${t("No new entries in the selected period.", "لا قيود جديدة للفترة المحددة.")}</p>`;
    if (r.alerts?.length)
      html += `<p>${r.alerts
        .slice(0, k === "alerts" ? 12 : 2)
        .map(n)
        .join(" ")}</p>`;
    const more = keys.filter((x) => !focus.includes(x));
    if (more.length || Object.keys(prior).length)
      html += `<details ${p.mode === "professional" ? "open" : ""}><summary>${t("Supporting figures", "تفاصيل الأرقام")}</summary>${rows(v, more)}${Object.keys(prior).length ? `<p>${t("Previous period", "الفترة السابقة")}</p>${rows(prior, Object.keys(prior))}` : ""}</details>`;
  }
  html += checkpoints(r);
  const plan = r.planningContext;
  if (plan) {
    const context = [];
    if (plan.target)
      context.push(
        t("Monthly profit target", "هدف الربح الشهري") +
          " " +
          money(plan.target),
      );
    if (plan.actualGap != null)
      context.push(
        (plan.actualGap >= 0
          ? t("Gap from recorded profit", "الفجوة من الربح الفعلي")
          : t("Recorded surplus", "الفائض الفعلي")) +
          " " +
          money(Math.abs(plan.actualGap)),
      );
    if (plan.objective)
      context.push(
        t("Planning gap", "الفجوة المستهدفة") + " " + money(plan.objective.gap),
      );
    if (plan.simulated != null)
      context.push(
        t("Simulated profit", "الربح الافتراضي") + " " + money(plan.simulated),
      );
    if (plan.scenarioGap != null)
      context.push(
        (plan.scenarioGap >= 0
          ? t("Remaining under simulation", "المتبقي في المحاكاة")
          : t("Above target in simulation", "فائض المحاكاة عن الهدف")) +
          " " +
          money(Math.abs(plan.scenarioGap)),
      );
    if (plan.expansion)
      context.push(
        t(
          "Cash after reserving three months before expansion",
          "النقد بعد حجز مصروفات ثلاثة أشهر قبل التوسع",
        ) +
          " " +
          money(plan.expansion.afterReserve),
      );
    if (plan.stress)
      context.push(
        t("Stress case ending cash", "النقد الختامي في اختبار الضغط") +
          " " +
          money(plan.stress.values.cash),
      );
    if (context.length)
      html = `<p class="planning">${context.join(" · ")}</p>` + html;
  }
  const intro = lead(r);
  const notes = narrative(r);
  if (intro) {
    html = `<p class="takeaway">${intro}</p>${notes}<details class="evidence" ${p.mode === "professional" || actions?.length || r.targets ? "open" : ""}><summary>${t("Figures and calculations", "الأرقام وطريقة الحساب")}</summary>${html}</details>`;
  } else html += notes;
  if (r.narrativeFailure) {
    const why =
      r.narrativeFailure === "stopped"
        ? t("Explanation stopped.", "أُوقف الشرح.")
        : r.narrativeFailure === "quota"
          ? t("Request limit reached.", "بلغنا حد الطلبات.")
          : r.narrativeFailure === "invalid"
            ? t(
                "The generated wording failed validation.",
                "لم يجتز النص المولّد التحقق.",
              )
            : t("The explanation was unavailable.", "تعذر توليد الشرح.");
    html += `<p class="notice">${why} ${source === "business" ? "" : t("The figures come from SirBusiness.", "الأرقام من محرك حسابات SirBusiness.")}</p>`;
  }
  if (r.fallback && r.fallback !== "facts")
    html += `<p class="notice">${failure(r.providerFault?.includes("Timeout") ? "timeout" : r.fallback)}</p>`;
  const provider =
    r.provider === "gemini"
      ? "Gemini · " + esc(r.providerModel || "Google")
      : engine(r.provider);
  const attribution =
    provider +
    " · " +
    (r.adviceProvider
      ? t("AI commentary", "شرح مولّد")
      : t("Routing only", "تحديد الطلب فقط")) +
    (r.clarify || source === "business"
      ? ""
      : t(" · Figures by SirBusiness", " · الحسابات من SirBusiness"));
  return `<div class="answer" data-tool="${esc(k)}" data-source="${esc(source)}"><small>${title} · ${source === "document" ? t("Attachment", "المرفق") : business() + " · " + (r.period ? `<bdi>${esc(r.period.join(" – "))}</bdi>` : periodName())}</small>${html}<small>${attribution}${r.ms != null ? " · " + num(r.ms) + t(" ms", " مللي ثانية") : ""}</small></div>${page ? btn("go:" + page, n(page), "", "link") : ""}`;
}
