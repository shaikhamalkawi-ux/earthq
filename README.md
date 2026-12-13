## Ghassan Malkawi — current research companion (R34 / EP16)

**[Research code, exact review algorithms, synthetic benchmark and source-linked replays](publication/Ghassan_Malkawi/README.md)**. **[Open the R28 English application](https://shaikhamalkawi-ux.github.io/earthq/publication/Ghassan_Malkawi/app/)** — self-contained HTML, downloadable and re-importable Excel example, two-site strategy comparison and repeated-reading review. [Offline HTML](publication/Ghassan_Malkawi/app/index.html) · [Workbook](publication/Ghassan_Malkawi/app/earthQ_Example.xlsx). The R27 application and all earlier public releases remain unchanged. The new companion contains selected code and source identifiers, not restricted measurement data, unpublished manuscript files or a full independent empirical reproduction.

---

## Previous application — R27 decision stability

**[Open the updated HTML/JavaScript checkshot decision studio](https://shaikhamalkawi-ux.github.io/earthq/publication/R27/)**. Run the worked example; then compare the declared 1 ms perturbation box with the optional 3 ms example. The new exact diagnostic computes always/possibly compatible named sets, open/closed stability thresholds, directed witnesses and outer target projections. Stable rejection remains REVIEW. The original planning core is unchanged. [Source and verification](publication/R27/README.md). The R26 synthetic mesh study remains available below; the guard is not a calibrated or continuum-error bound. The prior R23 app remains accessible.

---

## Finite-mesh decision stability — research companion R26

[Replay from archived synthetic seismic arrivals and frozen predictions](publication/R26/README.md). The compact companion includes the original ttcrpy/Devito scripts, 180 synthetic arrival values, exact decision-stability code, numerical-gate records and a reproducible decision replay. It does not establish a continuum-error enclosure or field validation. **[Open the current HTML/JavaScript application](https://shaikhamalkawi-ux.github.io/earthq/publication/R23/)**; its scope remains the nominal-grid planner.

---

## Current research application — R23

**[Open the checkshot decision studio](https://shaikhamalkawi-ux.github.io/earthq/publication/R23/)** — the current English HTML/JavaScript application with a one-click worked example, editable nominal grid, depth/time and uncertainty plots, fixed-design and allowance sensitivity, pass witnesses, protected-anchor hypothetical review, and exact JSON/CSV export. No calculation server or Python runtime required. [Application documentation and tests](publication/R23/README.md). [Pinned research archive](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19) and [extended supplementary controls](https://github.com/shaikhamalkawi-ux/earthq/tree/ca30bf2da30f356fbd8cfaa5ec093f4cc795d047/publication/R22). Research use only; no calibrated physical accuracy or permission to stop field acquisition. The earlier R20 example is retained unchanged.

---

## R22 unified-supplement research companion

[Extended aggregate controls, five relocated tables and software verification notes](publication/R22/README.md). The journal manuscript now has one supplementary PDF. **[Open the public HTML/JavaScript application](https://shaikhamalkawi-ux.github.io/earthq/publication/R20/)**; Python is retained for scientific reference and reproduction. The pinned R19 research archive and R20 app remain unchanged. No new field-data release or empirical findings.

---

## Interactive research application (R20)

**[Open the English checkshot decision planner](https://shaikhamalkawi-ux.github.io/earthq/publication/R20/)** — a one-click synthetic worked example, editable nominal-grid inputs, conditional precision/discrimination certificates, HOLD/REVIEW states and JSON export. See [application source and tests](publication/R20/README.md) and [pinned R19 research code, data-source links and extended notes](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19). Research use only; no physical admission or field stopping authorization.

---

## Research publication companion (R19)

[Checkshot decision certificates — research code, source links, synthetic data and extended notes](publication/R19/README.md). This is a screened companion to the manuscript under author review; not a complete empirical data release. Earlier tools and their documentation remain below.

---

# earthQ — حاسبة قياسات الآبار

**افتح الأداة مباشرة:** [shaikhamalkawi-ux.github.io/earthq](https://shaikhamalkawi-ux.github.io/earthq/)

واجهة عربية تعمل في المتصفح لحساب حدود زمن الوصول عند عمق محدد، ومقارنة **قياس إضافي واحد** حسب دقة الجهاز والتكلفة والميزانية. تفتح بمثال جاهز، ولا تحتاج إلى تسجيل دخول أو تثبيت أو خادم حسابات.

## الاستخدام

1. حدّد عمق الهدف والخطأ المقبول حول منتصف نطاق الزمن والميزانية.
2. عدّل قراءات البئر، أو استورد ملف CSV لبئر واحد.
3. راجع حدود سرعة الطبقات من السطح إلى أقصى عمق.
4. حدّد مواقع القياس الممكنة ودقة كل جهاز وتكلفته؛ عطّل الخيارات غير المتاحة.
5. اضغط **احسب وقارن**. احفظ المدخلات والنتائج بصيغة JSON أو اطبع التقرير إلى PDF.

أعمدة CSV المطلوبة، بأي ترتيب:

```csv
depth_m,time_ms,error_ms
400,200,2
900,400,2
1400,566.667,2
```

العمق بالمتر، والزمن **أحادي الاتجاه بالملّي ثانية**، والسرعة بالمتر/ثانية. `error_ms` حد أقصى مطلق مفترض، وليس انحرافًا معياريًا. يتعين تصحيح مرجع الزمن والمسار قبل الإدخال. الحاسبة لا تحول الوحدات أو الأزمنة ثنائية الاتجاه تلقائيًا.

## المثال الجاهز

الأرقام والسرعات والتكاليف التالية تعليمية مصطنعة، وليست بيانات بئر حقيقي.

| العنصر | القيمة |
|---|---:|
| عمق الهدف | 1100 m |
| الخطأ المطلوب | ±3.5 ms |
| ميزانية القياس الواحد | 200 وحدة تكلفة افتراضية |
| نطاق الزمن الحالي، قبل تقريب العرض | 456.8235294118–478.9230769231 ms |
| نصف عرض النطاق الحالي | 11.0497737557 ms |
| أرخص خيار مؤكد حسابيًا يحقق الهدف | 1050 m، جهاز ±0.75 ms، كلفة 160 |
| أكبر نصف عرض بعد هذا القياس | 3.0124434389 ms |
| انخفاض عرض النطاق | 72.73751024% |

في الواجهة تُقرّب الحدود إلى الخارج: النطاق المعروض **456.82–478.93 ms**، والخطأ بعد القياس **±3.013 ms**. التوصية تستخدم القيم الكاملة.

الخيار الموجود عند الهدف نفسه، 1100 m، يستخدم جهازًا بحد خطأ ±4 ms؛ لذلك لا يحقق هدف ±3.5 ms. الخيار عند 1080 m يعطي نطاقًا أضيق، لكنه يكلف 320 وحدة ويتجاوز الميزانية. رفع الميزانية أو تعديل الدقة يتيح إعادة المقارنة فورًا.

## النطاق العلمي

هذه أداة تجريبية ضمن نموذج **رأسي أحادي البعد ثابت المسار**، مع حدود للسرعة تتغير بحسب الطبقة، ومرجع `T(0)=0`. تستعمل قيود الفروق وأقصر المسارات للحصول على الحدود الدقيقة **في الحساب الحقيقي الرياضي**، ثم تقيمها عدديًا باستخدام أعداد IEEE-754. الاشتقاق في [METHOD.md](METHOD.md).

النتيجة مشروطة بصحة الحدود الجيولوجية وحدود أخطاء الأجهزة. ليست نسبة ثقة إحصائية، ولا تحققًا ميدانيًا، ولا شهادة حساب بفواصل مضمونة التقريب. الحالات القريبة من حدود الدقة العددية لا تحصل على حكم نجاح.

المقارنة تخص قياسًا واحدًا من القائمة المدخلة؛ لا تحل اختيار عدة أجهزة معًا أو كل مواقع القياس الممكنة. لا تُنمذج المسارات المنكسرة أو الانتشار ثنائي/ثلاثي الأبعاد أو الانحيازات المشتركة صراحة. يجب أن تشمل حدود الخطأ كل مصادر الخطأ المراد تغطيتها.

هذه واجهة محدودة مستقلة عن ادعاء نقل ضمانات earthQ ثنائية الأبعاد إلى الوسط الفيزيائي. ذلك النقل ما يزال يحتاج إلى إثبات مستقل. لا ندعي أصالة جديدة لطريقة قيود الفروق أو تفوقًا تجاريًا من هذا المثال.

## التحقق المستقل

توجد المدخلات والبروتوكول والنتائج في [verification/](verification/). استخدم المرجع صياغة برمجة خطية مستقلة على أزمنة مقاطع العمق، وصياغة بنسختين كاملتين لفحص القراءة المستقبلية؛ لا يعيد تطبيق خوارزمية أقصر المسارات.

- 67 سيناريو صالحًا و23 حالة مدخلات غير صالحة أو متعارضة.
- 268 مقارنة للحدود الحالية و277 مقارنة للغموض بعد القياس.
- 67 فحصًا للتكلفة والترتيب و960 مقارنة لحدود الرسم.
- 10 حالات إضافية للحدود العددية.
- أكبر اختلاف عددي مع مرجع LP: نحو `2.274e-13 ms`، عند تسامح تحقق `2e-7 ms`.

هذه اختبارات تنفيذ ببيانات اصطناعية؛ لا تثبت صلاحية جيولوجية ميدانية. اختبارات استيراد الملفات والبيانات في [tests/verify_io.cjs](tests/verify_io.cjs).

## الملفات والتطوير

`index.html` ملف مستقل كامل؛ يمكن فتحه مباشرة حتى دون اتصال بعد تنزيله. لا يستدعي مكتبات أو خطوطًا أو تحليلات خارجية. البيانات المستوردة تبقى في ذاكرة المتصفح؛ تحفظ فقط عند طلب تنزيل ملف الحساب. GitHub يستضيف ملفات الأداة نفسها.

مصادر الواجهة: `ui.template.html`, `style.css`, `app.js`, `io.js`.
المحرك: `engine.js`.

لإعادة بناء ملف النشر دون تثبيت حزم:

```sh
node build.cjs
```

للتحقق:

```sh
node tests/verify_io.cjs
python -m pip install -r tests/requirements.txt
python tests/verify_engine.py
python tests/verify_boundaries.py
```

الحدود المعلنة: 100 قراءة، و20 طبقة، و16 خيار قياس. لا تختصر الحاسبة الصفوف تلقائيًا.

## GitHub Pages

يُنشَر `index.html` من جذر فرع `main` باستخدام **Settings → Pages → Deploy from a branch → main → /(root)**. يوجد `.nojekyll` لتعطيل معالجة Jekyll. تحديث الملف على الفرع يعيد نشر الصفحة. [تعليمات GitHub الرسمية](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

نسخة الويب: 1.0.0 — 2026-11-28.


## تخطيط عدة أهداف (نسخة 1.1)

[افتح مخطط القياسات متعدد الأهداف](https://shaikhamalkawi-ux.github.io/earthq/planner.html). يدعم 12 هدفًا و16 خيارًا، ويبحث جميع المجموعات بتكلفة جمعيّة، مع تمييز عدم كفاية الميزانية من عدم كفاية المواقع. المثال تعليمي. [الطريقة والحدود](PLANNER_METHOD.md).

## Portfolio 2.0 — عدة آبار

[افتح أداة الميزانية المشتركة](https://shaikhamalkawi-ux.github.io/earthq/portfolio.html). حساب كسري دقيق للمدخلات العشرية، أهداف بدقات مختلفة، تخفيض المسألة إلى تغطية فترات، أقل تكلفة أو أقل تجاوز أقصى للهدف. حدود النموذج الرأسي مستمرة؛ [المنهج](PORTFOLIO_METHOD.md). مثال تعليمي فقط.

## Admission 1.0 — مراجعة توافق القياسات

[افتح أداة التدقيق](https://shaikhamalkawi-ux.github.io/earthq/admission.html). فحص مشروط لمجموعات القراءات المتوافقة، ونطاق الهدف عبر كل المجموعات الممكنة. لا حذف ولا قبول ميداني تلقائي، لا نقل مباشر للتخطيط. [المنهج](ADMISSION_METHOD.md).
