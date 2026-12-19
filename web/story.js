import { t, num } from "./ui.js";
let i = 0;
const slides = () => [
  [
    t("The question", "السؤال"),
    t(
      "Can a profitable café afford another shift?",
      "هل يستطيع المقهى المربح تحمّل وردية إضافية؟",
    ),
    t(
      "Start with a fictional Saudi café. Its owner has sales data, unpaid invoices and a staffing decision. A single profit total leaves out the timing of collections.",
      "نبدأ بمقهى سعودي افتراضي. لدى مالكه مبيعات وفواتير غير محصّلة وقرار توظيف. لا يوضح الربح وحده توقيت التحصيل.",
    ),
    "dashboard",
  ],
  [
    t("Cash bridge", "تسوية النقد"),
    t("SAR 2,658 is tied up in timing.", "فرق التوقيت يساوي ٢٬٦٥٨ ريالاً."),
    t(
      "November profit was SAR 33,057. Deduct SAR 4,051 in new receivables and add SAR 1,393 in unpaid costs. Operations generated SAR 30,399.",
      "بلغ ربح نوفمبر ٣٣٬٠٥٧ ريالاً. نطرح ٤٬٠٥١ من الذمم المدينة ونضيف ١٬٣٩٣ من التكاليف غير المسددة لنصل إلى نقد تشغيلي قدره ٣٠٬٣٩٩ ريالاً.",
    ),
    "dark",
  ],
  [
    t("Decision test", "اختبار القرار"),
    t("What would a new hire change?", "كيف يؤثر التوظيف؟"),
    t(
      "If an extra SAR 5,000 wage is paid in November and sales remain unchanged, profit falls to SAR 28,057 and closing cash to SAR 410,411. Future demand remains uncertain.",
      "إذا دفعنا راتباً إضافياً قدره ٥٬٠٠٠ ريال في نوفمبر وبقيت المبيعات ثابتة، ينخفض الربح إلى ٢٨٬٠٥٧ والنقد إلى ٤١٠٬٤١١ ريالاً. يظل الطلب المستقبلي غير مؤكد.",
    ),
    "simulation",
  ],
  [
    t("Local intelligence", "الذكاء المحلي"),
    t(
      "Ask in Saudi Arabic or English.",
      "اسأل باللهجة السعودية أو الإنجليزية.",
    ),
    t(
      "A small multilingual model selects a financial tool. The application checks permissions and computes the answer. Ambiguous phrasing still needs review.",
      "يختار نموذج محلي متعدد اللغات أداة مالية. يتحقق التطبيق من الصلاحيات ويحسب الإجابة. تبقى مراجعة العبارات الملتبسة ضرورية.",
    ),
    "assistant",
  ],
  [
    t("Investment case", "دراسة الاستثمار"),
    t(
      "The example needs 1,116 units a month.",
      "يحتاج المثال إلى ١٬١١٦ وحدة شهرياً.",
    ),
    t(
      "At SAR 22 per unit and SAR 9 in variable costs, contribution is SAR 13. To cover SAR 14,500 a month, divide by 13 and round up. Test demand before committing capital.",
      "عند سعر ٢٢ ريالاً وتكلفة متغيرة ٩ ريالات تصبح المساهمة ١٣ ريالاً. نقسم ١٤٬٥٠٠ على ١٣ ونقرّب للأعلى. اختبر الطلب قبل تخصيص رأس المال.",
    ),
    "studio",
  ],
  [
    t("Next experiment", "التجربة التالية"),
    t(
      "Can owners explain the difference themselves?",
      "هل يشرح أصحاب المشاريع الفرق بأنفسهم؟",
    ),
    t(
      "Test the cash bridge and a hiring scenario with fictional records. Measure errors and time to an answer. Demand and willingness to pay remain hypotheses. The project owner defined the product and financial brief. Codex assisted implementation and testing.",
      "اختبر تسوية النقد وسيناريو التوظيف بسجلات افتراضية وقِس الأخطاء ووقت الإجابة. ما زال الطلب والاستعداد للدفع فرضيتين. حدّد صاحب المشروع الرؤية والمتطلبات المالية وساعد كوديكس في التنفيذ والاختبار.",
    ),
    "dashboard",
  ],
];
export function story() {
  const wrap = document.querySelector("#story");
  const draw = () => {
    const list = slides(),
      [topic, title, description, img] = list[i];
    wrap.innerHTML = `<div class="row between"><strong dir="ltr">SirBusiness · ${num(i + 1)} / ${num(list.length)}</strong><div class="row"><button id="previous" aria-label="${t("Back", "السابق")}">${t("Back", "السابق")}</button><button class="primary" id="next">${i === list.length - 1 ? t("Restart", "إعادة") : t("Next", "التالي")}</button></div></div>
 <div class="storyBody" aria-live="polite"><div><h3>${topic}</h3><h2>${title}</h2><p>${description}</p></div><img alt="${topic}" src="/preview/${img}"></div><progress max="${list.length}" value="${i + 1}" aria-label="${t("Slide", "الشريحة")}"></progress>`;
    wrap.querySelector("#previous").onclick = () => {
      i = (i + list.length - 1) % list.length;
      draw();
      wrap.querySelector("#previous").focus({ preventScroll: true });
    };
    wrap.querySelector("#next").onclick = () => {
      i = (i + 1) % list.length;
      draw();
      wrap.querySelector("#next").focus({ preventScroll: true });
    };
  };
  draw();
  if (location.hash === "#story") wrap.scrollIntoView();
}
