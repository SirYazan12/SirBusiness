import { $, t, n, panel, btn, num, submit } from "./ui.js";
const lessons = [
  [
    "Double entry",
    "القيد المزدوج",
    "Every debit has an equal credit. A 1,000 owner deposit increases cash and contributed capital by 1,000. It creates no sales.",
    "لكل مدين دائن مساوٍ. إيداع المالك ١٠٠٠ يزيد النقد ورأس المال بالقيمة نفسها دون إيراد.",
  ],
  [
    "Three statements",
    "القوائم الثلاث",
    "Income measures performance over time, the balance sheet shows resources and claims on one date, and cash flow explains changes in cash. Check that assets equal liabilities plus equity.",
    "يقيس الدخل أداء فترة، ويعرض المركز المالي الموارد والحقوق في تاريخ معين، وتفسر التدفقات تغير النقد. تحقق من تساوي الأصول مع الالتزامات وحقوق الملكية.",
  ],
  [
    "Revenue and cost",
    "الإيراد والتكلفة",
    "Sales of 500 less direct costs of 200 leave 300 gross profit. Deduct operating expenses of 150 for 150 net profit in this model.",
    "مبيعات ٥٠٠ ناقص تكاليف مباشرة ٢٠٠ تعطي مجمل ربح ٣٠٠. بعد مصروفات تشغيلية ١٥٠ يبقى صافي ربح ١٥٠ في هذا النموذج.",
  ],
  [
    "Profit versus cash",
    "الربح والنقد",
    "A 500 unpaid sale raises revenue and receivables by 500. Collection increases cash and removes the receivable without recording a second sale.",
    "بيع آجل بقيمة ٥٠٠ يزيد الإيراد والذمم المدينة. عند التحصيل يزيد النقد وتنخفض الذمم دون إيراد جديد.",
  ],
  [
    "Liquidity",
    "السيولة",
    "Current assets of 600 divided by current liabilities of 300 give 2× coverage. Timing and collectability still matter.",
    "أصول متداولة ٦٠٠ مقسومة على التزامات متداولة ٣٠٠ تعطي نسبة تداول ٢. انتبه لتوقيت التحصيل وإمكانه.",
  ],
  [
    "Budget variance",
    "انحراف الميزانية",
    "Spend 120 against a 100 limit and variance is +20 unfavorable. The same difference on a sales target is favorable.",
    "إنفاق ١٢٠ مقابل حد ١٠٠ يعطي انحرافاً غير مواتٍ ٢٠، بينما فرق المبيعات نفسه مواتٍ.",
  ],
  [
    "Pricing",
    "التسعير",
    "Cost of 80 and price of 100 produce 25% markup on cost and 20% margin on sales before fees.",
    "تكلفة ٨٠ وسعر ١٠٠ يعنيان زيادة على التكلفة ٢٥٪ وهامشاً على المبيعات ٢٠٪ قبل الرسوم.",
  ],
  [
    "Break-even",
    "نقطة التعادل",
    "With fixed costs of 90 and contribution of 6 per unit, 15 units cover costs. Negative contribution cannot cover a positive fixed cost.",
    "عند تكلفة ثابتة ٩٠ ومساهمة ٦ للوحدة تغطي ١٥ وحدة التكاليف. المساهمة السالبة لا تغطي التكاليف الثابتة الموجبة.",
  ],
  [
    "Sensitivity",
    "تحليل الحساسية",
    "Model 100, 80 and 120 orders at the same price. Hold other assumptions constant to isolate volume risk.",
    "جرّب ١٠٠ و٨٠ و١٢٠ طلباً بالسعر ذاته. ثبّت بقية الافتراضات لعزل مخاطر حجم المبيعات.",
  ],
  [
    "Present value",
    "القيمة الحالية",
    "At 10% per year, 110 received in one year is worth 100 today. Subtract the initial investment for NPV.",
    "بمعدل سنوي ١٠٪ تساوي ١١٠ بعد سنة ١٠٠ اليوم. اطرح الاستثمار الأولي لصافي القيمة الحالية.",
  ],
  [
    "Feasibility",
    "الجدوى",
    "Test whether expected demand covers break-even and whether capital lasts until collection. Record what evidence would change your assumptions.",
    "اختبر تغطية الطلب لنقطة التعادل وكفاية رأس المال حتى التحصيل. دوّن الأدلة التي تغيّر افتراضاتك.",
  ],
  [
    "Testing an idea",
    "اختبار الفكرة",
    "Interview potential buyers. Separate stated interest from paid orders before expanding capacity.",
    "قابل المشترين المحتملين. ميّز الاهتمام المعلن عن الطلبات المدفوعة قبل زيادة الطاقة الإنتاجية.",
  ],
];
lessons.push(
  [
    "Profit margin",
    "هامش الربح",
    "Divide profit by sales to see what remains from each 100 of sales.",
    "اقسم الربح على المبيعات لتعرف ما يتبقى من كل مئة.",
  ],
  [
    "Current ratio",
    "نسبة التداول",
    "Compare current assets with current obligations. Check the timing of collections too.",
    "قارن الأصول المتداولة بالالتزامات المتداولة وراجع مواعيد التحصيل.",
  ],
  [
    "Net present value",
    "صافي القيمة الحالية",
    "Subtract the initial outlay from discounted future cash. A positive estimate depends on the assumptions.",
    "اطرح الاستثمار الأولي من التدفقات المستقبلية المخصومة. تعتمد النتيجة الموجبة على الافتراضات.",
  ],
  [
    "Internal rate of return",
    "معدل العائد الداخلي",
    "Find the periodic discount rate at which NPV equals zero. More than one sign reversal can give multiple solutions.",
    "ابحث عن معدل الخصم الدوري الذي يصفّر صافي القيمة الحالية. قد ينتج عن تكرر تغير الإشارة أكثر من حل.",
  ],
  [
    "Return on investment",
    "العائد على الاستثمار",
    "Divide cumulative net gain by initial outlay. ROI alone ignores the timing of cash.",
    "اقسم المكسب الصافي التراكمي على الاستثمار الأولي. لا يراعي هذا المؤشر وحده توقيت النقد.",
  ],
  [
    "Incremental decisions",
    "القرارات التفاضلية",
    "Compare only the cash amounts that change. A cost already incurred cannot change the decision.",
    "قارن فقط التدفقات التي تتغير مع القرار. التكلفة الغارقة لا يمكن استردادها بتغيير الاختيار.",
  ],
);
const quiz = [
  [
    "Deposit 1,000. Cash debit?",
    "إيداع ١٠٠٠. كم مدين النقد؟",
    1000,
    "Dr = Cr = 1,000",
    "statements",
  ],
  [
    "Assets 900, debts 300. Equity?",
    "أصول ٩٠٠ وديون ٣٠٠. كم حقوق الملكية؟",
    600,
    "900 − 300 = 600",
    "statements",
  ],
  [
    "Sales 800, direct cost 350. Gross profit?",
    "مبيعات ٨٠٠ وتكلفة مباشرة ٣٥٠. كم مجمل الربح؟",
    450,
    "800 − 350 = 450",
    "statements",
  ],
  [
    "Unpaid sale of 500. Cash collected?",
    "بيع آجل ٥٠٠. كم النقد المحصّل؟",
    0,
    "500 − 500 = 0",
    "cashflow",
  ],
  [
    "Cash 700, bills 250. Remainder?",
    "نقد ٧٠٠ وفواتير ٢٥٠. كم المتبقي؟",
    450,
    "700 − 250 = 450",
    "cashflow",
  ],
  [
    "Spend 120 against 100. Overrun?",
    "إنفاق ١٢٠ مقابل حد ١٠٠. كم التجاوز؟",
    20,
    "120 − 100 = 20",
    "budgets",
  ],
  [
    "Cost 80, margin 20%, no fees. Price?",
    "تكلفة ٨٠ وهامش ٢٠٪ دون رسوم. كم السعر؟",
    100,
    "80 ÷ (1 − 0.20) = 100",
    "lab",
  ],
  [
    "Fixed 1,000. Contribution 25. Units?",
    "تكاليف ثابتة ١٠٠٠ ومساهمة ٢٥. كم وحدة؟",
    40,
    "1,000 ÷ 25 = 40",
    "studio",
  ],
  [
    "Sales 500 down 20%. New sales?",
    "مبيعات ٥٠٠ انخفضت ٢٠٪. كم أصبحت؟",
    400,
    "500 × 0.8 = 400",
    "sim",
  ],
  [
    "110 in one year at 10%. Value today?",
    "١١٠ بعد سنة بمعدل ١٠٪. كم قيمتها اليوم؟",
    100,
    "110 ÷ 1.1 = 100",
    "lab",
  ],
  [
    "Demand 150 units. Break-even 130. Safety margin in units?",
    "الطلب ١٥٠ وحدة والتعادل ١٣٠. كم هامش الأمان بالوحدات؟",
    20,
    "150 − 130 = 20",
    "studio",
  ],
  [
    "5 paid trials from 50 leads. Conversion %?",
    "خمس تجارب مدفوعة من ٥٠ مهتماً. كم نسبة التحويل؟",
    10,
    "100 × 5 ÷ 50 = 10%",
    "studio",
  ],
  [
    "Profit 60, sales 300. Net margin %?",
    "ربح ٦٠ ومبيعات ٣٠٠. كم نسبة الهامش؟",
    20,
    "100 × 60 ÷ 300 = 20%",
    "statements",
  ],
  [
    "Current assets 600 and current debts 200. Ratio?",
    "أصول متداولة ٦٠٠ وديون متداولة ٢٠٠. كم النسبة؟",
    3,
    "600 ÷ 200 = 3",
    "statements",
  ],
  [
    "Invest 90, receive 110 after a year at 10%. NPV?",
    "استثمر ٩٠ واستلم ١١٠ بعد سنة بخصم ١٠٪. كم صافي القيمة الحالية؟",
    10,
    "110 ÷ 1.10 − 90 = 10",
    "studio",
  ],
  [
    "Invest 100, receive 112 one year later. Annual IRR %?",
    "استثمر ١٠٠ واستلم ١١٢ بعد سنة. كم معدل العائد الداخلي السنوي؟",
    12,
    "112 ÷ 1.12 − 100 = 0",
    "studio",
  ],
  [
    "Invest 200, receive 250 in total. ROI %?",
    "استثمر ٢٠٠ واستلم ٢٥٠ إجمالاً. كم العائد بالمئة؟",
    25,
    "100 × (250 − 200) ÷ 200 = 25%",
    "studio",
  ],
  [
    "Extra sales 900, extra costs 650. Gain?",
    "مبيعات إضافية ٩٠٠ وتكاليف إضافية ٦٥٠. كم المكسب؟",
    250,
    "900 − 650 = 250",
    "sim",
  ],
];
const done = (i) => localStorage.getItem("lesson-" + i) === "1";
const progress = () =>
  num(lessons.filter((_, i) => done(i)).length) + " / " + num(lessons.length);
export function academy() {
  const paths = [
    [t("Accounting and statements", "المحاسبة والقوائم"), [0, 1, 2, 3, 12]],
    [t("Cash and control", "السيولة والرقابة"), [4, 13, 5, 6, 7]],
    [t("Investment decisions", "القرارات الاستثمارية"), [9, 14, 15, 16]],
    [t("Building a business", "تأسيس المشروع"), [8, 10, 11, 17]],
  ];
  return `<div class="row between"><h2>${t("Practice with fictional figures", "تدرّب بأرقام افتراضية")}</h2><strong id="learned">${progress()}</strong></div><div class="grid">${paths
    .map(([title, ids]) =>
      panel(
        title,
        ids
          .map((i) => {
            const [a, b, c, d] = lessons[i],
              [q, r, , , link] = quiz[i];
            return `<details class="lesson"><summary><span id="done-${i}">${done(i) ? "✓" : ""}</span> ${t(a, b)}</summary><p>${t(c, d)}</p><form id="exercise-${i}" data-index="${i}"><label>${t(q, r)}<input inputmode="decimal" required maxlength="12" name="answer"></label><div class="filters">${submit(t("Check", "تحقق"))}${btn("go:" + link, n(link), "", "link")}</div><output aria-live="polite"></output></form></details>`;
          })
          .join(""),
      ),
    )
    .join("")}</div>`;
}
export function exercise(d, f) {
  const i = +f.dataset.index,
    q = quiz[i];
  const val = d.answer
    .replace(/[٠-٩]/g, (c) => c.charCodeAt(0) - 1632)
    .replace("٫", ".")
    .trim();
  const right = /^\d+(\.\d+)?$/.test(val) && Number(val) === q[2];
  if (right) {
    localStorage.setItem("lesson-" + i, "1");
    $("#learned").textContent = progress();
    $("#done-" + i).textContent = "✓";
  }
  f.querySelector("output").innerHTML =
    (right
      ? t("Correct", "صحيح")
      : t("Review the calculation", "راجع الحساب")) +
    " · <bdi dir=ltr>" +
    q[3] +
    "</bdi>";
}
