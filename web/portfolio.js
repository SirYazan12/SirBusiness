import { p, t, save, icon } from "./ui.js";
import { story } from "./story.js";
function render() {
  document.documentElement.dir = t("ltr", "rtl");
  document.documentElement.lang = t("en", "ar");
  document.querySelector("#site").innerHTML =
    `<nav class="row between"><a href="/" class="brand" dir="ltr"><img src="/web/forward.svg" alt="">SirBusiness</a><button id="language">${icon("Globe")}${t("العربية", "English")}</button></nav>
 <section class="hero"><div><h3>${t("Financial intelligence for small businesses", "ذكاء مالي للمنشآت الصغيرة")}</h3><h1>${t("Your business. Smarter decisions.", "أرقامك أوضح، قراراتك أذكى.")}</h1>
 <p>${t("Find the difference between profit and cash, test a price change and see what it would take to open a second café. Explore a Saudi-first portfolio project with fictional books.", "اكتشف الفرق بين الربح والنقد، وجرّب تغيير السعر، واحسب ما تحتاجه لافتتاح فرع آخر لمقهاك. مشروع مصمم للسوق السعودي ببيانات تجريبية.")}</p>
 <div class="row"><a class="cta primary" href="/">${t("Explore local demo", "استكشف التجربة المحلية")}</a><a class="cta soft" href="#case">${t("View case study", "عرض دراسة الحالة")}</a><a class="cta soft" href="#story">${t("Pitch deck", "عرض المشروع")}</a></div></div>
 <img alt="${t("English dashboard for Dune Café", "لوحة مقهى كثيب بالإنجليزية")}" src="/preview/dashboard"></section>
 <section class="grid"><div><h3>${t("The problem", "المشكلة")}</h3><h2>${t("A profitable month can still strain cash.", "قد يربح المشروع وتضيق السيولة.")}</h2><p>${t("A sales total hides unpaid invoices, equipment purchases and the timing of supplier payments. A founder needs to follow each amount back to its source.", "لا يوضح إجمالي المبيعات الفواتير غير المحصّلة وشراء المعدات ومواعيد السداد. يحتاج صاحب المشروع إلى تتبع كل مبلغ إلى مصدره.")}</p></div>
 <div><h3>${t("The approach", "الحل")}</h3><h2>${t("One ledger, two financial views.", "سجل واحد ومنظوران ماليان.")}</h2><p>${t("Log the sale date and the settlement date separately. Check statements, compare budgets and model alternatives. Qwen3 runs locally. With permission, Gemini can request read-only tools for fictional demos. The financial engine calculates the figures. E5 and rules provide offline routing.", "سجّل تاريخ البيع وتاريخ السداد بشكل مستقل. راجع القوائم وقارن الميزانيات واختبر البدائل. يعمل Qwen3 محلياً. بإذن المستخدم يمكن لـ Gemini طلب أدوات للقراءة فقط في التجارب الافتراضية. يتولى المحرك المالي الحسابات مع دعم E5 والقواعد المحلية.")}</p></div></section>
 <section id="case"><div><h3>${t("Case study · Fictional café · November 2026", "دراسة حالة · مقهى افتراضي · نوفمبر ٢٠٢٦")}</h3><h2>${t("Where did the other SAR 2,658 go?", "أين ذهب الفرق البالغ ٢٬٦٥٨ ريالاً؟")}</h2><p>${t("Dune Café recorded SAR 100,908 in sales and SAR 67,851 in costs. One unpaid sale left SAR 4,051 to collect. An unpaid expense kept SAR 1,393 in the bank. Subtract the first and add the second to reconcile profit to operating cash.", "سجّل مقهى كثيب مبيعات بقيمة ١٠٠٬٩٠٨ ريالات وتكاليف ٦٧٬٨٥١ ريالاً. بقي ٤٬٠٥١ ريالاً لدى العملاء و١٬٣٩٣ ريالاً لم تُسدد للموردين. اطرح الأول وأضف الثاني للوصول من الربح إلى التدفق التشغيلي.")}</p>
 <div class="row"><div>${t("Net profit (SAR)", "صافي الربح بالريال")}<strong>33,057</strong></div><div>${t("Operating cash flow (SAR)", "التدفق التشغيلي بالريال")}<strong>30,399</strong></div></div></div><img src="/preview/arabic" alt="${t("Arabic mobile dashboard", "لوحة الهاتف بالعربية")}"></section>
 <section id="story" aria-label="${t("Project presentation", "عرض المشروع")}"></section>
 <section class="grid"><div><h3>${t("Founder and product developer", "المؤسس ومطوّر المنتج")}</h3><h2>${t("The project owner", "صاحب المشروع")}</h2><p>${t("The project owner defined the product vision and financial requirements. Codex assisted with design, implementation, testing and documentation.", "وضع صاحب المشروع رؤية المنتج ومتطلباته المالية، وساعد كوديكس في التصميم والبرمجة والاختبار والتوثيق.")}</p></div>
 <div><h3>${t("Technology and scope", "التقنية ونطاق التجربة")}</h3><h2>FastAPI · SQLite · JavaScript</h2><p>${t("The local demo includes CSV and Excel exchange, printable statements and planning tools. The demonstrations use fictional records and have no independent audit.", "تشمل التجربة المحلية استيراد وتصدير الملفات وطباعة القوائم وأدوات التخطيط. تعتمد التجربة على سجلات افتراضية ولم تخضع لتدقيق مستقل.")}</p></div></section>
 <footer>${t("SirBusiness 1.4.0 · Portfolio demonstration · For education only", "SirBusiness 1.4.0 · تجربة تعريفية لأغراض تعليمية فقط")}</footer>`;
  story();
  document.querySelector("#language").onclick = () => {
    p.ar = !p.ar;
    save();
    render();
  };
}
render();
