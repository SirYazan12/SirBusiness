# SirBusiness · Portfolio materials | مواد العرض

## Case study · Closing the cash gap

**Question.** Dune Café's fictional November profit rose by SAR 5,788. How much operating cash did the café actually generate, and what would it take to earn SAR 50,000 a month?

**Approach.** Separate recognition and settlement dates in SQLite. Reconstruct profit and cash movements from the ledger, then pass only the relevant figures to the assistant for explanation. Keep the target and each simulated change visible so the owner can compare outcomes.

| November 2026 | SAR | نوفمبر ٢٠٢٦ |
| --- | ---: | --- |
| Revenue less expenses | 100,908 − 67,851 = 33,057 | الإيرادات ناقص المصروفات |
| Operating cash flow | 33,057 − 4,051 + 1,393 = 30,399 | التدفق التشغيلي بعد التسويات |
| Monthly profit gap | 50,000 − 33,057 = 16,943 | الفجوة عن هدف الربح |
| Simulated profit | 100,908 × 1.10 − 67,851 × 0.95 = 46,540.35 | الربح الافتراضي مع ثبات حجم المبيعات |
| Remaining simulated gap | 50,000 − 46,540.35 = 3,459.65 | المتبقي في المحاكاة |

**Decision.** Follow up the outstanding sale and confirm the supplier due date. The price and expense scenario still misses the target. Test a limited price change and monitor units sold before expanding. A fall in volume would weaken the result. No realized savings or customer outcomes are claimed.

## دراسة حالة · تفسير الفجوة النقدية

**السؤال.** ارتفع ربح مقهى كثيب الافتراضي في نوفمبر بمقدار ٥٬٧٨٨ ريالاً. كم ولّد التشغيل من نقد؟ وماذا يتطلب الوصول إلى ربح شهري قدره ٥٠ ألف ريال؟

**المنهج.** فُصل تاريخ الاعتراف بكل عملية عن تاريخ تحصيلها أو سدادها في قاعدة البيانات. أُعيد حساب الربح وحركة النقد من السجل، ثم استُخدمت المجاميع ذات الصلة لشرح النتيجة. يوضح الجدول أثر رفع السعر ١٠٪ وخفض إجمالي المصروفات ٥٪ مع ثبات الكمية.

**القرار.** تابع تحصيل البيع الآجل وراجع موعد سداد المورد. يتبقى في المحاكاة ٣٬٤٥٩٫٦٥ ريالاً عن الهدف. اختبر تغيير السعر على نطاق محدود وراقب الكميات المباعة قبل التوسع. النتيجة تعتمد على ثبات حجم المبيعات، ولم تتحقق وفورات فعلية في منشأة حقيقية.

## LinkedIn project description

SirBusiness is a bilingual finance and business analytics portfolio project. I defined the financial questions and modeled how a small business can reconcile profit with operating cash, test pricing decisions and plan toward a profit target. The application combines Python, SQL, SQLite and an Arabic–English dashboard. Gemini and local Qwen3 can explain verified figures. OpenAI Codex assisted with implementation, testing and documentation. All records are fictional.

## وصف المشروع على لينكدإن

سيربزنس مشروع تطبيقي في المالية وتحليل الأعمال بالعربية والإنجليزية. حدّدت الأسئلة المالية وصمّمت حالات تشرح الفرق بين الربح والتدفق التشغيلي وتختبر قرارات التسعير وأهداف الربحية. يجمع التطبيق بين بايثون واستعلامات SQL وقاعدة SQLite ولوحة تفاعلية. يشرح Gemini أو Qwen3 المحلي النتائج التي يحسبها المحرك المالي. استعنت بكوديكس في التنفيذ والاختبارات والتوثيق. جميع البيانات افتراضية.

## LinkedIn launch announcement

A café earned SAR 33,057 last month. Why did operations generate only SAR 30,399 in cash?

That question shaped **SirBusiness**, my bilingual finance and technology portfolio project. In the fictional café's ledger, SAR 4,051 was still due from customers and SAR 1,393 was still owed to suppliers. Those two timing differences explain the entire SAR 2,658 gap.

I wanted the next question to be just as easy to explore. Could a price change and lower expenses close the gap to a monthly profit target? The simulator shows the assumptions and the shortfall. The assistant can explain the trade-off in Arabic or English while the financial engine handles the arithmetic.

I defined the financial brief and used OpenAI Codex to help implement and test the application. The final local demonstration passed 74 focused automated tests. The most useful lesson was to check settlement dates before treating profit as cash available for expansion.

#Finance #Accounting #BusinessAnalytics #SQL

## منشور الإعلان على لينكدإن

حقق مقهى ربحاً قدره ٣٣٬٠٥٧ ريالاً، لكن تشغيله ولّد ٣٠٬٣٩٩ ريالاً فقط. أين ذهب الفرق؟

من هذا السؤال بدأت فكرة **سيربزنس**، مشروعي التطبيقي في المالية والتقنية. في سجلات المقهى الافتراضي بقي ٤٬٠٥١ ريالاً لدى العملاء، وتأجّل سداد ١٬٣٩٣ ريالاً للموردين. يفسّر توقيت العمليتين كامل الفارق البالغ ٢٬٦٥٨ ريالاً.

ثم اختبرت سؤالاً آخر. هل يكفي رفع الأسعار وخفض المصروفات للوصول إلى هدف الربح؟ تعرض المحاكاة الافتراضات والفجوة المتبقية، ويشرح المساعد النتائج بالعربية أو الإنجليزية بينما يتولى المحرك المالي الحسابات.

حدّدت المتطلبات المالية واستعنت بكوديكس في البرمجة والاختبار. اجتازت النسخة المحلية ٧٤ اختباراً آلياً موجهاً. وأهم ما خرجت به هو ضرورة مراجعة مواعيد التحصيل والسداد قبل اعتبار الربح سيولة متاحة للتوسع.

#المالية #المحاسبة #تحليل_الأعمال

## CV · SirBusiness | Finance and technology portfolio, Codex-assisted

- Modeled accrual profit and operating cash flow in Python and SQLite, reconciling a SAR 2,658 timing difference in fictional café records.
- Built bilingual scenario analysis for profit targets, three forecast cases and six-month cash stress tests.
- Integrated Gemini and local Qwen3 with read-only financial tools and checked results through focused tests and browser workflows.

## السيرة الذاتية · سيربزنس | مشروع مالي وتقني بمساعدة كوديكس

- نمذجت الربح على أساس الاستحقاق والتدفق التشغيلي باستخدام بايثون وSQLite، وفسّرت فرقاً زمنياً بقيمة ٢٬٦٥٨ ريالاً في سجلات افتراضية.
- طوّرت تحليلاً ثنائي اللغة لأهداف الربح وثلاثة سيناريوهات للتوقع واختبار ضغط للسيولة لستة أشهر.
- دمجت Gemini وQwen3 المحلي مع أدوات مالية للقراءة فقط وتحققت من النتائج باختبارات موجّهة وتجارب متصفح.

## One-minute demonstration · نص عرض في دقيقة

Record one language per take. Use the fictional November dashboard and local responses. Prepare the chats before recording. Keep provider labels visible.  
سجّل كل لغة في مقطع مستقل. جهّز المحادثات المحلية مسبقاً واترك اسم المزوّد ظاهراً.

| Time | Screen | English voice-over | التعليق العربي |
| --- | --- | --- | --- |
| 0–10s | [Dashboard](screens/v14-dashboard.png) | This fictional café earned just over thirty-three thousand riyals. How much did operations bring in? | ربح هذا المقهى الافتراضي أكثر من ثلاثة وثلاثين ألف ريال. كم ولّد التشغيل من نقد؟ |
| 10–23s | Cash flow and transactions | Operating cash came to thirty thousand three hundred and ninety-nine. An unpaid sale and a pending supplier bill explain the difference. | بلغ التدفق التشغيلي ثلاثين ألفاً وثلاثمئة وتسعة وتسعين ريالاً. يفسّر الفرق بيع آجل وفاتورة مورد لم تُسدّد. |
| 23–37s | [Goal](screens/v14-goal.png) | To reach fifty thousand in monthly profit, the café needs another sixteen thousand nine hundred and forty-three. Here are four checkpoints to track progress. | للوصول إلى خمسين ألف ريال ربحاً شهرياً، نحتاج إلى ستة عشر ألفاً وتسعمئة وثلاثة وأربعين ريالاً إضافية. هذه أربع محطات للمتابعة. |
| 37–51s | [Forecast](screens/v14-forecast-ar.png) | Switch to Arabic. Each case covers three months. Expand the downside case and inspect closing cash before considering a new branch. | لكل سيناريو ثلاثة أشهر. نفتح السيناريو المتشائم ونفحص الرصيد الختامي قبل التفكير في فرع جديد. |
| 51–60s | Answer footer | The engine calculates. The named assistant explains. I developed this portfolio with Codex support using fictional records. | المحرك يحسب، والمساعد الموضّح اسمه يشرح. طوّرت المشروع بمساعدة كوديكس وبيانات افتراضية. |
