import { t, n, num, money, pct, esc, date } from "./ui.js";
const month = (x) => date(x + "-01", { month: "short", year: "numeric" });
const line = (a, b) =>
  `<div class="line"><span>${a}</span><strong>${b}</strong></div>`;
export function failure(x) {
  return (
    {
      configuration: t(
        "Gemini rejected the configuration. Switched to local processing.",
        "رفض Gemini الإعدادات. استُخدمت المعالجة المحلية.",
      ),
      invalid: t(
        "Gemini returned an unusable response. Switched to local processing.",
        "تعذّر التحقق من رد Gemini. استُخدمت المعالجة المحلية.",
      ),
      timeout: t(
        "Gemini timed out. Switched to local processing.",
        "انتهت مهلة Gemini. استُخدمت المعالجة المحلية.",
      ),
      missing: t(
        "Gemini is not configured. Used local processing.",
        "لم يُضبط Gemini. عولج السؤال محلياً.",
      ),
      verify: t(
        "Renew free-tier confirmation in Configure Gemini.cmd. Used local processing.",
        "جدّد تأكيد الخطة المجانية من Configure Gemini.cmd. عولج السؤال محلياً.",
      ),
      consent: t(
        "Cloud consent is off. Used local processing.",
        "الإذن السحابي غير مفعّل. عولج السؤال محلياً.",
      ),
      private: t(
        "This request stays local for privacy. For cloud use, start a new chat on an unchanged demo.",
        "حفاظًا على الخصوصية عولج الطلب محليًا. للسحابة ابدأ محادثة جديدة على تجربة غير معدلة.",
      ),
      quota: t(
        "Cloud request limit reached. Used local processing.",
        "بلغنا حد الطلبات السحابية. عولج السؤال محلياً.",
      ),
      facts: t(
        "Gemini selected tools. Only verified calculations are shown.",
        "اختار Gemini الأدوات. نعرض الحسابات المتحقّق منها فقط.",
      ),
    }[x] ||
    t(
      "Cloud unavailable. Used local processing.",
      "تعذرت الخدمة السحابية. عولج السؤال محلياً.",
    )
  );
}
function timeline(rows) {
  const keys = ["revenue", "expenses", "profit", "operating", "cash"];
  const max = Math.max(1, ...rows.map((x) => Math.abs(x.cash)));
  return `<div class="timegrid" tabindex="0"><table><thead><tr><th>${t("Month", "الشهر")}</th>${keys.map((x) => `<th>${n(x)}</th>`).join("")}</tr></thead><tbody>${rows.map((x) => `<tr><th>${month(x.period || x.day)}</th>${keys.map((k) => `<td>${money(x[k])}${k === "cash" ? `<meter aria-label="${n(k)}" min="-${max}" max="${max}" value="${x.cash}"></meter>` : ""}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
export function projection(r) {
  const stress = r.source === "stress",
    main = r.projection[stress ? "stress" : "base"],
    end = main.at(-1);
  let html = stress
    ? `<strong>${r.firstShortfall ? t("Cash turns negative in ", "يبدأ العجز النقدي في ") + month(r.firstShortfall) : t("Cash covers the full stress period.", "السيولة تكفي طوال فترة الضغط.")}</strong>`
    : `<strong>${t("Estimated net profit in ", "صافي الربح المتوقع في ")}${month(end.period)} · ${money(end.profit)}</strong>`;
  html +=
    line(
      t("Forecast horizon", "مدة التقدير"),
      num(main.length) +
        t(" months", " أشهر") +
        " · " +
        month(main[0].period) +
        " – " +
        month(end.period),
    ) +
    line(t("Starting cash", "رصيد البداية"), money(r.openingCash)) +
    line(t("Closing cash", "رصيد نهاية الفترة"), money(end.cash));
  if (stress)
    html +=
      `<p>${t("Each month repeats the selected month with the following changes applied once. Sales are collected and expenses paid in full. No financing or investment flows.", "نكرّر أرقام الشهر المختار بعد تطبيق التغييرات مرة واحدة، ونفترض التحصيل والسداد بالكامل كل شهر دون تمويل أو استثمار.")}</p>` +
      line(n("revenue"), pct(Number(r.basis.revenue || r.basis.volume || 0))) +
      line(n("expenses"), pct(Number(r.basis.expenses || 0)));
  else
    html += `<p>${t("The base uses three-month averages for sales, profit and operating cash. Expenses reconcile to sales less profit. The range changes sales by ±10% at constant cost with immediate settlement of the difference. No new investment or financing. Demand may differ.", "الأساس متوسط آخر ثلاثة أشهر للمبيعات والربح والتدفق التشغيلي. المصروفات تساوي المبيعات ناقص الربح. نغيّر المبيعات بنسبة ±١٠٪ بتكلفة ثابتة وتحصيل فوري للفرق، دون تمويل أو استثمار جديد. قد يختلف الطلب.")}</p>`;
  for (const key of stress ? ["stress"] : ["base", "low", "high"]) {
    const rows = r.projection[key];
    html += `<details ${["base", "stress"].includes(key) ? "open" : ""}><summary>${{ stress: t("Monthly stress test", "اختبار الضغط الشهري"), base: t("Baseline", "الأساسي"), low: t("Pessimistic", "المتشائم"), high: t("Optimistic", "المتفائل") }[key]} · ${num(rows.length)} ${t("months", "أشهر")} · ${n("profit")} ${money(rows.at(-1).profit)}</summary>${timeline(rows)}</details>`;
  }
  return html;
}
export function insight(r, delta) {
  const v = r.values || {},
    facts = r.decisionFacts,
    has = (x) => r.tools?.includes(x);
  let a = "";
  if (has("unitProfit"))
    a += `<p>${r.perHundred == null ? t("A positive revenue base is required.", "نحتاج إلى إيرادات موجبة.") : t("For every ", "من كل ") + money(10000) + t(" in sales, your net result is ", " مبيعات، صافي نتيجتك ") + money(r.perHundred)}.</p>`;
  if (has("expenseRatio"))
    a += `<p>${t("Expenses as a share of revenue", "نسبة المصروفات إلى الإيرادات")} <strong>${pct(r.expenseRatio)}</strong> · ${money(v.expenses)} ÷ ${money(v.revenue)}</p>`;
  if (has("verify"))
    a += `<p>${r.claim != null && r.claim !== v.profit ? t("The stated amount differs from the ledger by ", "يختلف المبلغ المذكور عن السجلات بمقدار ") + money(Math.abs(r.claim - v.profit)) + ". " : ""}${t("Recorded net profit", "صافي الربح المسجل")} <strong>${money(v.profit)}</strong> · ${n("margin")} ${pct(v.margin)}. ${t("Check the reporting dates and unpaid invoices before changing any records.", "راجع فترة التقرير والفواتير الآجلة قبل تعديل أي قيد.")}</p>`;
  if (has("goal")) {
    a +=
      line(t("Monthly target", "الهدف الشهري"), money(r.target)) +
      line(n("profit"), money(v.profit));
    if (r.gap <= 0)
      a += t(
        "The recorded result already meets your target.",
        "حقّقت النتيجة المسجلة الهدف بالفعل.",
      );
    else {
      a += line(t("Profit gap", "الفجوة المتبقية"), money(r.gap));
      if (r.priceRate != null)
        a += line(
          t(
            "Price increase with no volume loss",
            "رفع الأسعار دون تراجع الكمية",
          ),
          pct(r.priceRate),
        );
      if (r.cutRate != null && r.cutRate <= 100)
        a += line(
          t("Or reduce total expenses", "أو خفض إجمالي المصروفات"),
          pct(r.cutRate),
        );
      if (r.splitCut <= v.expenses)
        a += line(
          t(
            "Or combine extra sales at constant cost with savings",
            "أو اجمع مبيعات إضافية بتكلفة ثابتة مع وفر في النفقات",
          ),
          money(r.splitSales) + " + " + money(r.splitCut),
        );
      a += t(
        "These are independent estimates. Test demand and supplier terms first. Extra variable costs increase the sales needed.",
        "هذه بدائل تقديرية مستقلة. اختبر الطلب وشروط الموردين أولاً، فارتفاع التكلفة المتغيرة يزيد المبيعات المطلوبة.",
      );
    }
  }
  if (r.runway && has("runway")) {
    const x = r.runway;
    a +=
      `<p><strong>${x.remaining >= 0 ? t("Yes, cash covers this period.", "نعم، السيولة تكفي للفترة المطلوبة.") : t("Cash falls short.", "السيولة لا تكفي.")}</strong> ${t("Months covered without new receipts", "عدد الأشهر التي يغطيها النقد دون تحصيل جديد")} · ${num(x.coverage)}</p>` +
      line(
        num(x.months) +
          t(" months of current expenses", " أشهر من المصروفات الحالية"),
        money(x.required),
      ) +
      line(t("Cash remaining", "المتبقي من السيولة"), money(x.remaining)) +
      t(
        "Assumes all current costs are paid monthly and excludes other cash movements.",
        "نفترض دفع المصاريف الحالية بالكامل شهرياً دون حركات نقدية أخرى.",
      );
  }
  if (has("compare") && r.comparison) {
    const x = r.comparison.profit;
    a +=
      `<p>${n("profit")} · ${delta(x.delta)} (${pct(x.growth)})</p>` +
      line(month(r.previousPeriod[0].slice(0, 7)), money(r.prior.profit)) +
      line(month(r.period[0].slice(0, 7)), money(v.profit));
    if (r.before != null)
      a += line(t("Active simulation", "المحاكاة النشطة"), money(r.before));
  }
  if (facts && has("branch")) {
    a +=
      `<p><strong>${t("Wait before committing to a lease.", "أنصحك بالتريّث قبل توقيع عقد إيجار.")}</strong> ${t("Reserve three months of current costs before estimating what is available for expansion.", "خصص مصروفات ثلاثة أشهر للنشاط الحالي قبل تقدير المتاح للتوسع.")}</p>` +
      line(
        t(
          "Cash after this illustrative reserve",
          "النقد بعد الاحتياطي المقترح",
        ),
        money(r.runway.remaining),
      ) +
      line(n("operating"), money(facts.operating)) +
      t(
        "We still need setup cost, deposit, rent, payroll, expected sales, contribution margin and collection timing. Compare the cash needed before opening with a slow start and lost sales at the first branch.",
        "نحتاج تكلفة التجهيز والتأمين والإيجار والرواتب والمبيعات المتوقعة وهامش المساهمة وتوقيت التحصيل. احسب رأس المال المطلوب قبل الافتتاح واختبر بطء الانطلاقة واحتمال انتقال عملاء الفرع الأول.",
      );
  }
  if (facts && has("decisions")) {
    const c = r.categories?.[0];
    a += `<ol><li>${t("Protect liquidity. Compare operating cash with unpaid supplier bills before adding commitments.", "احمِ السيولة بمقارنة النقد التشغيلي بمستحقات الموردين قبل أي التزام جديد.")} ${money(facts.operating)} / ${money(facts.ap)}</li><li>${t("Separate price from quantity in the largest expense movement.", "افصل أثر السعر عن الكمية في أكبر تغيّر بالمصروفات.")} ${c ? n(c.category) + " · " + delta(c.delta) : n("expenses") + " " + money(facts.expenses)}</li><li>${t("Review collection dates to turn unpaid sales into cash without counting them as new profit.", "راجع مواعيد التحصيل لتحويل المبيعات الآجلة إلى نقد دون احتسابها ربحاً جديداً.")} ${money(facts.ar)}</li></ol>`;
  }
  if (r.trend) a += timeline(r.trend);
  return a;
}
