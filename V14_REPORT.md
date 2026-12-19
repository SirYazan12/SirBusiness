# SirBusiness 1.4.0 · Validation | تقرير التحقق

19 December 2026 · Windows · Fictional data · Additional spend **0 SAR**

## Scope and evidence

| Check | Observed result |
| --- | --- |
| Focused automated tests | **74 passed** in 22.465 s across eight modules. Ruff passed. Tests cover reference calculations, rounding, negative equity, zero denominators, account isolation, demo operations, SQL exports, context and provider failures. |
| Accounting cross-check | A separate test implementation reconstructs 42 business-months across three seeded businesses. November profit equals 100,908 − 67,851 = 33,057 SAR. Operating cash equals 33,057 − 4,051 + 1,393 = 30,399 SAR. Internal checks only. |
| Forecast | English and Arabic digits and words, including a hyphenated duration and a count after the Arabic noun. Three rows per case from December 2026 to February 2027. Baseline net profit per month SAR 32,313.33. Low SAR 22,910.56. High SAR 41,716.10. |
| Stress | Revenue at 70% of SAR 100,908, fixed total expenses SAR 67,851, no new investing or financing, immediate settlement. Six months add 6 × 2,784.60 to SAR 415,411, giving **SAR 432,118.60**. The explanation turn preserved the series. |
| Goals and context | A SAR 50,000 target requires 16,943 more. Quarter-month cumulative checkpoints are 4,235.75, 8,471.50, 12,707.25 and 16,943. The mocked sequence retained the target, adjusted profit, expansion reserve, stress case and separate actual and simulated gaps in follow-up evidence. |
| [Local Edge workflow](portfolio/v14-browser.json) | Five Qwen3 8B responses passed tool and value checks with cloud disabled. English forecast, goal, follow-up and stress, then Arabic forecast. Three modes, light and dark layouts, 390 px mobile table interaction, desktop captures and no page errors. |
| [Live Edge observation](portfolio/v14-live.json) | One Arabic question on fictional performance. Two authorized Flash-Lite requests, both HTTP 200 with the expected model version. Selection took 1,074 ms and narrative 1,259 ms. Edge displayed the explanation, risk, action and Gemini label. Profit rose SAR 5,788. No fallback. This exhausted the two-request authorization. |
| Recovery | Online SQLite backup and separate restore both passed integrity and foreign-key checks. Both held 2,643 ledger entries and matched byte-for-byte by SHA-256. Databases and secrets are excluded from the source distribution. |

**Rejection analysis.** The Arabic certainty filter matched the same letters in words describing probability. A rejected action could also suppress a valid interpretation and caution. The guard now distinguishes these cases and checks each field separately. Numeric claims, markup and unsupported formula instructions are filtered. Review of the local goal screenshot caught a formula that confused sales revenue with unit volume. The targeted retest produced a supplier-invoice check. All three new V1.4 regression cases passed again after guard changes. The live sample preceded the final formula filter. Faults, quota exhaustion and local fallback were exercised with mocks. No provider-wide reliability claim follows from one conversation.

## Repeat locally

Use the environment described in [README](README.md). The tests use disposable databases and mock cloud calls. The optional browser script requires an already running project Qwen3 8B service, Edge, Node and Playwright. It uses an isolated demo on loopback port 18765, disables cloud access and writes screenshots and evidence. Run it in a working copy to preserve the original captures.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_v13 tests.test_hybrid tests.test_conversation tests.test_reference tests.test_crosscheck tests.test_portfolio tests.test_core tests.test_accounts
.\.venv\Scripts\ruff.exe check server tools tests run.py
.\tools\Run-BrowserTests.ps1 -Portfolio
```

**Boundaries.** Testing was focused. No full regression run, external audit, real records, production hosting, user study or Power BI Desktop execution. Forecasts assume stable costs. Recommendations can be generic or wrong. Signed chat context is temporary and scoped. Local rate limits are estimates for this installation. Cloud availability depends on consent, provider limits and daily verification. Optional runtime files and an installed Python environment are separate from the source. No clean-machine dependency installation was tested.

## خلاصة التحقق

نجح ٧٤ اختباراً آلياً موجهاً. أُعيد بناء النتائج في اختبار منفصل يغطي ٤٢ شهراً محاسبياً موزعة على ثلاث منشآت افتراضية. أظهر كل سيناريو ثلاثة أشهر من ديسمبر ٢٠٢٦ حتى فبراير ٢٠٢٧. بلغ رصيد نهاية اختبار الضغط ٤٣٢٬١١٨٫٦٠ ريالاً مع انخفاض الإيرادات ٣٠٪ لستة أشهر وثبات المصروفات. حافظت المتابعة على الفصل بين فجوة الربح الفعلية والفجوة الافتراضية.

نجحت خمس رسائل محلية عبر Qwen3 في المتصفح، وظهر الشرح العربي والمخاطر والخطوة العملية واسم Gemini بعد طلبين مجانيين مصرح بهما. اختُبرت أعطال الخدمة والتحويل المحلي بالمحاكاة. كان فلتر اليقين يحجب بعض ألفاظ الاحتمال، وكان رفض خطوة واحدة يحجب الشرح كاملاً. أصبح الفحص مستقلاً لكل جزء، مع تشديد فحص الصيغ الحسابية بعد ملاحظة خطأ في اقتراح محلي. نجحت اختبارات الإصدار الثلاثة مجدداً بعد التعديل.

تطابقت النسخة الاحتياطية والمستعادة رقميّاً واحتوت كل منهما على ٢٬٦٤٣ قيداً. التكلفة الإضافية صفر ريال. هذا تحقق داخلي محدود على جهاز مجهّز. لم يُجرَ تدقيق مستقل أو اختبار شامل لكل الحالات أو تثبيت على جهاز جديد. قد يخطئ المساعد وتتغير الحصص، والتوقعات مشروطة بالافتراضات.
