# SirBusiness · 1.4.0

**Finance, accounting and business analytics in English and Arabic**  
**إدارة الأداء المالي والمحاسبي وتحليل الأعمال بالعربية والإنجليزية**

Why did a café earn **SAR 33,057** yet generate only **SAR 30,399** in operating cash? SirBusiness lets you trace that difference to settlement dates, then test a decision against the same fictional books.

كيف حقّق مقهى ربحاً قدره **٣٣٬٠٥٧ ريالاً** بينما بلغ التدفق النقدي التشغيلي **٣٠٬٣٩٩ ريالاً**؟ يربط سيربزنس الفرق بمواعيد التحصيل والسداد، ويتيح اختبار القرارات على سجلات افتراضية.

[Case study and portfolio copy · دراسة الحالة ومواد العرض](PORTFOLIO.md) · [Validation · التحقق](V14_REPORT.md) · [Release notes · ملاحظات الإصدار](RELEASE_NOTES.md)

![Dune Café dashboard showing monthly performance and spending by category · أداء المقهى وتوزيع المصروفات](screens/v14-dashboard.png)

## A decision from the ledger

1. **Reconcile November 2026.** Open Dune Café. Sales of SAR 100,908 less expenses of SAR 67,851 give profit of SAR 33,057. Subtract SAR 4,051 in uncollected sales and add SAR 1,393 in unpaid expenses to obtain operating cash flow. The closing cash balance is a separate stock of SAR 415,411.
2. **Set a target.** Ask “How can I reach a monthly profit target of 50000?” Review the SAR 16,943 gap. One illustrative mix pairs SAR 8,471.50 in additional sales at constant cost with SAR 8,471.50 in savings. Test demand, capacity and supplier terms before relying on it.
3. **Check resilience.** Start a new chat. Ask “Give me a three-month forecast with baseline, optimistic and pessimistic scenarios.” Expand each table. Compare with “Stress test a 30% revenue drop for six months with unchanged expenses.” The simulation leaves recorded entries intact.

## من السجل إلى القرار

1. افتح مقهى كثيب في نوفمبر ٢٠٢٦. اطرح مصروفات قدرها ٦٧٬٨٥١ ريالاً من مبيعات قدرها ١٠٠٬٩٠٨ ريالات. للوصول من الربح إلى التدفق التشغيلي، اطرح ٤٬٠٥١ ريالاً لم تُحصّل وأضف ١٬٣٩٣ ريالاً لم تُسدّد. أما رصيد النقد في نهاية الشهر فيبلغ ٤١٥٬٤١١ ريالاً.
2. اسأل «كيف أصل إلى ربح شهري قدره ٥٠٠٠٠ ريال؟». الفجوة ١٦٬٩٤٣ ريالاً. يمكن اختبار تغطية نصفها بمبيعات إضافية مع ثبات التكلفة والنصف الآخر بوفر في المصروفات. راجع الطلب والطاقة التشغيلية وعقود التوريد قبل اعتماد الافتراضات.
3. ابدأ محادثة جديدة واسأل «توقع لي الإيرادات والمصروفات وصافي الربح للأشهر الثلاثة القادمة، واعرض سيناريو متفائل وواقعي ومتشائم». افتح الجداول ثم اختبر انخفاض الإيرادات ٣٠٪ لستة أشهر مع ثبات المصروفات. تظل السجلات الفعلية محفوظة.

![Profit goal, assumptions and cumulative checkpoints · هدف الربح وافتراضاته](screens/v14-goal.png)

## How the application works

| Layer · الطبقة | Implementation | آلية العمل |
| --- | --- | --- |
| Interface | JavaScript, HTML and CSS. Simple, Professional and Entrepreneur modes, RTL, light and dark themes | واجهة عربية وإنجليزية بثلاثة أوضاع ومظهر فاتح أو داكن |
| Accounting | FastAPI and Python read SQLite records. Recognition and settlement dates drive profit and cash. Money uses integer minor units and Decimal arithmetic | يفصل المحرك بين تاريخ الاعتراف وتاريخ السداد ويحسب المبالغ بالهللات والأعداد العشرية الدقيقة |
| Analytics | SQL, budget variances, financial statements, CSV and Excel exchange, [Power BI practice extracts](bi/README.md) | استعلامات وقوائم مالية وتحليل انحرافات الميزانية وتبادل ملفات البيانات |
| Modeling | Pricing, break-even, lending schedules, feasibility and [scenario analysis](screens/v14-simulation.png) | التسعير ونقطة التعادل وجداول التمويل ودراسة الجدوى ومحاكاة البدائل |
| AI | Consent-based Gemini 3.5 Flash-Lite, local Qwen3 8B via Ollama and offline routing with E5 or rules when available | يختار المساعد أدوات للقراءة فقط، ويعرض مصدر التعليق مستقلاً عن الحسابات |

**Forecast method.** The baseline repeats trailing three-month averages for revenue, profit and operating cash flow. Implied expenses stay fixed. The low and high cases shift baseline revenue by −10% and +10% and assume immediate collection of the difference. Stress testing repeats one adjusted monthly run rate. There is no learned seasonality or forecast accuracy claim.

**منهج التوقع.** يتكرر متوسط آخر ثلاثة أشهر للإيرادات والربح والتدفق التشغيلي مع ثبات المصروفات الضمنية. يتغير الإيراد بنسبة ١٠٪ صعوداً أو هبوطاً مع افتراض تحصيل الفرق فوراً. يكرر اختبار الضغط أثر الصدمة الشهرية دون تراكم أثرها. لا يمثل النموذج الموسمية.

![Arabic three-month scenarios in dark mode · توقعات ثلاثة أشهر بالعربية](screens/v14-forecast-ar.png)

[Arabic mobile · الهاتف](screens/v14-arabic.png) · [Dark mode · الوضع الداكن](screens/v14-dark.png) · [Feasibility · الجدوى](screens/v14-studio.png) · [English forecast · التوقع بالإنجليزية](screens/v14-assistant.png)

## Run locally on Windows · التشغيل المحلي

For a fresh copy use Python 3.12 in the project folder. The prepared workstation can start directly with **Start SirBusiness.cmd**.  
لنسخة جديدة استخدم بايثون ٣٫١٢ من مجلد المشروع. في الجهاز المجهّز يكفي تشغيل ملف البدء مباشرة.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
& '.\Start SirBusiness.cmd'
```

Open the [application](http://127.0.0.1:8765/) or its [interactive portfolio and slides](http://127.0.0.1:8765/portfolio). Keep the console open. Use **Stop SirBusiness.cmd** to exit. Use **Backup SirBusiness.cmd** before editing fixtures and **Restore SirBusiness.cmd** to create a separate verified copy. Keep all data and backups private.

افتح التطبيق أو العرض التفاعلي من الرابطين أعلاه وأبقِ نافذة التشغيل مفتوحة. استخدم ملف الإيقاف للخروج. ينشئ ملف النسخ الاحتياطي نسخة محلية ويستعيدها ملف الاستعادة في مسار مستقل. احتفظ بالبيانات والنسخ خارج المستودع العام.

**Demo boundaries.** Fictional data only. The source starts without an API key. Weights, Ollama, credentials and local databases are excluded. The prepared machine supports the model demonstrations. A fresh copy can use the rules path with narrower language coverage. Cloud use requires explicit consent, current free-tier verification and disabled billing. The question and limited context or aggregates may be reviewed by the provider. Never enter sensitive records. The application labels the route, generated commentary and engine figures. Filters can reject text or miss a weak suggestion. Verify any decision against the ledger.

**حدود العرض.** البيانات افتراضية فقط. تعمل النسخة المصدرية دون مفتاح عبر قواعد محدودة الفهم، ولا تضم نماذج محلية أو بيانات اعتماد أو قواعد بيانات خاصة. يتطلب استخدام الخدمة السحابية موافقة صريحة وحصة مجانية سارية مع تعطيل الفوترة. قد يراجع المزوّد السؤال والسياق المحدود أو المجاميع. يوضح التطبيق مصدر الشرح والأرقام. قد تُحجب بعض العبارات أو تمر توصية ضعيفة، لذا راجع القرار بالرجوع إلى السجل.

**Evidence.** 74 focused automated tests passed on the prepared Windows machine, including reconstruction of 42 fictional business-months. Edge exercised five local Qwen turns and one authorized Arabic Gemini conversation. See the [validation report](V14_REPORT.md) for scope, reproduction and limitations. This is an educational portfolio demonstration. Independent accounting review, production security assurance and real-world outcomes remain outside the evidence.

**التحقق.** نجح ٧٤ اختباراً آلياً موجهاً، منها إعادة احتساب ٤٢ فترة شهرية لمنشآت افتراضية. شملت تجربة المتصفح خمس رسائل محلية ومحادثة عربية مصرحاً بها مع Gemini. هذا مشروع تعليمي لم يخضع لتدقيق محاسبي خارجي أو اعتماد أمني للإنتاج.

The project owner defined the product and financial requirements. OpenAI Codex assisted with design, implementation, tests and documentation.  
وضع صاحب المشروع الرؤية والمتطلبات المالية بمساعدة كوديكس في التصميم والتنفيذ والاختبار والتوثيق.
