# رفع المشروع على GitHub

هذا الدليل يفترض أنك لم ترفع مشروعًا من قبل. نفّذ الخطوات بالترتيب.

---

## ⚠️ قبل كل شيء: القاعدة الوحيدة التي لا تُكسر

ارفع محتويات **`AI-Platform-SHAREABLE.zip`** فقط.

الحزمة الأخرى (`AI-Project-Management-System-FIXED`) تحتوي على `backend/.env`
بمفاتيحك الحقيقية. ولو رفعتها لحظة واحدة ثم حذفتها، **تبقى في تاريخ Git
للأبد** — وهناك برامج تمسح GitHub باستمرار وتلتقط المفاتيح خلال دقائق.

---

## ١. ثبّت Git

حمّله من https://git-scm.com/download/win وثبّته بالخيارات الافتراضية.

للتأكد، افتح PowerShell واكتب:

```powershell
git --version
```

يجب أن يظهر رقم إصدار.

---

## ٢. أنشئ المستودع على GitHub

1. ادخل https://github.com وسجّل الدخول
2. اضغط **+** أعلى اليمين ← **New repository**
3. الاسم: `ai-software-engineering-platform`
4. الوصف: `Turns a plain-language idea into a verified, runnable Django/FastAPI + React project`
5. اختر **Public**
6. **لا تضع علامة** على "Add a README" ولا "Add .gitignore" ولا "Choose a license"
   — كلها موجودة في مشروعك بالفعل، وإضافتها هنا تسبب تعارضًا
7. اضغط **Create repository**

ستظهر صفحة فيها عنوان مثل:
`https://github.com/اسمك/ai-software-engineering-platform.git`

انسخه.

---

## ٣. جهّز المجلد

فُكّ ضغط `AI-Platform-SHAREABLE.zip` في مكان جديد ونظيف — **ليس** المجلد الذي
تعمل عليه، حتى لا تختلط النسخة التي فيها مفاتيحك.

ثم افتح PowerShell داخل المجلد الناتج:

```powershell
cd "المسار\إلى\AI-Project-Management-System"
```

---

## ٤. تحقق قبل الرفع

هذه الخطوة تمنع أكبر خطأ ممكن. نفّذها ولا تتجاوزها:

```powershell
git init
git add -A
git status
```

اقرأ القائمة التي تظهر. **يجب ألا ترى `backend/.env` فيها.**

للتأكد بأمر واحد:

```powershell
git status --short | Select-String "\.env$"
```

- إن لم يظهر شيء ← آمن، أكمل.
- إن ظهر `backend/.env` ← **توقف**. أنت في المجلد الخطأ. ارجع للخطوة ٣.

يجب أن ترى `backend/.env.example` — هذا صحيح ومقصود، فهو القالب بلا مفاتيح.

---

## ٥. ارفع

```powershell
git commit -m "AI software engineering platform"
git branch -M main
git remote add origin العنوان-الذي-نسخته
git push -u origin main
```

سيطلب منك تسجيل الدخول في المتصفح أول مرة. وافق.

---

## ٦. بعد الرفع

افتح صفحة المستودع وتحقق بنفسك:

- [ ] `README.md` يظهر أسفل قائمة الملفات
- [ ] كلمة **MIT** تظهر بجانب اسم المستودع
- [ ] ابحث في المستودع عن `.env` — يجب أن تجد `.env.example` فقط

---

## ٧. اجعل الصفحة تبيع نفسها

من صفحة المستودع، اضغط **⚙️** بجانب "About" على اليمين، وأضف وسوم
(Topics):

```
ai  code-generation  django  fastapi  react  python  llm  developer-tools
```

الوسوم هي ما يجعل الناس يجدون المشروع في البحث.

---

## ٨. أضف لقطات شاشة — أهم خطوة للانطباع الأول

أنشئ مجلد `docs/images/` وضع فيه:

- شاشة المُنشئ بالخلفية ثلاثية الأبعاد
- خطوة مراجعة الخطة بالعرض المبسّط
- تقرير التحقق بنتيجته

ثم أضف في أعلى `README.md`:

```markdown
![The builder](docs/images/builder.png)
```

وارفعها:

```powershell
git add -A
git commit -m "Add screenshots"
git push
```

**صورة واحدة تقنع أكثر من صفحة شرح.** من يفتح مستودعًا بلا صور يفترض أنه
غير مكتمل.

---

## لو أخطأت ورفعت المفاتيح

لا تكتفِ بحذف الملف — تاريخ Git يحتفظ به. افعل هذا فورًا:

1. **دوّر كل مفتاح**: احذفه من موقع المزوّد وأنشئ جديدًا. هذه الخطوة
   الحقيقية؛ ما دام المفتاح القديم مُلغى، لا يهم من رآه.
2. احذف المستودع من GitHub (Settings ← أسفل الصفحة ← Delete) وأعد الرفع
   من نسخة نظيفة.

بهذا الترتيب: **التدوير أولًا**، لأن الحذف وحده لا يُبطل مفتاحًا مسرّبًا.
