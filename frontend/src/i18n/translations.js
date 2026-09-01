/**
 * UI translations.
 *
 * Deliberately a small hand-rolled dictionary rather than an i18n
 * library: the app has one screen and ~60 strings, so adding a
 * dependency (and its bundle cost) would buy nothing. Arabic is a
 * first-class language here, including full RTL layout.
 */

export const translations = {
  en: {
    // Shell
    appName: "AI Software Engineer",
    navBuilder: "AI Builder",
    navProjects: "Projects",
    toggleDark: "Switch to dark mode",
    toggleLight: "Switch to light mode",
    language: "العربية",

    // Hero
    heroTitle: "Turn an idea into a running project",
    heroSubtitle:
      "Describe what you want to build. AI agents design the project, you review and edit the plan, then the code is generated, verified and ready to run.",
    highlightPlan: "Plan before you build",
    highlightVerified: "Verified before download",
    highlightRun: "Run it in one click",

    // Idea input
    ideaLabel: "Describe your software idea",
    ideaPlaceholder:
      "Example: Simple contact list app to store names, emails and phone numbers",
    ideaHint: "Tip: press Ctrl/Cmd + Enter to build",
    tryExample: "Or try an example:",
    planButton: "Plan Project",
    planning: "Planning your project...",
    planningHint:
      "The planning agents are designing your project. You'll be able to review and edit everything before any code is generated.",

    // Planning progress
    planningTitle: "Planning your project…",
    agentCEO: "CEO Agent",
    agentCEODetail: "Defining the project",
    agentPlanner: "Planner Agent",
    agentPlannerDetail: "Modules, milestones and tasks",
    agentArchitecture: "Architecture Agent",
    agentArchitectureDetail: "Layers, APIs and data model",
    agentFileMap: "File Map Agent",
    agentFileMapDetail: "Deciding which files to generate",
    nothingGeneratedYet:
      "Nothing is generated yet — you'll review and edit the plan before any code is written.",
    cancel: "Cancel",

    // Review
    reviewTitle: "Review before generating",
    reviewBody:
      "The planning agents have finished. Nothing has been generated yet — review the plan below, edit anything you want to change, then approve.",
    sectionProject: "Project",
    sectionArchitecture: "Architecture",
    sectionPlan: "Plan",
    sectionFiles: "Files to generate",
    edit: "Edit",
    save: "Save",
    approve: "Approve & Generate",
    generating: "Generating & verifying...",
    discard: "Discard",
    generatingHint:
      "This can take a few minutes — the project is generated, then actually validated and build-tested before it's handed to you.",

    // Verification
    verifiedTitle: "Project verified - it builds and runs successfully",
    failedTitle: "Project failed verification - download is disabled",
    showDetails: "Show details",
    hideDetails: "Hide details",

    // Run & download
    runTitle: "Run this project locally — no terminal needed.",
    runningTitle: "Your project is running locally.",
    runButton: "Run Project",
    starting: "Starting (first run installs dependencies)...",
    stop: "Stop",
    openApp: "Open App",
    djangoAdmin: "Django Admin",
    logs: "Logs",
    running: "Running",
    downloadReady: "is verified and ready, including a runnable Django + React project structure, Docker files, and CI workflow.",
    download: "Download Project (.zip)",
    downloadDisabled:
      "Download is disabled because this project did not pass automatic verification. See the report below for details.",

    // Empty state
    howItWorks: "How it works",
    step1: "Understand",
    step1Body: "Agents turn your idea into a project definition.",
    step2: "Design",
    step2Body: "Modules, architecture, data model and file map.",
    step3: "Review",
    step3Body: "You edit and approve before anything is generated.",
    step4: "Generate",
    step4Body: "Django + React code written against the approved plan.",
    step5: "Verify",
    step5Body: "Installed, migrated and built for real before download.",

    // Assistant
    assistant: "Help Assistant",
    assistantIntro: "Ask me anything about using this platform. Try:",
    assistantPlaceholder: "Ask a question...",
    // Plan review - plain language view
    viewSimple: "Simple view",
    viewAdvanced: "Advanced (JSON)",
    summaryWhatYouGet: "What you will get",
    summaryEntities: "Kinds of records",
    summaryModules: "Sections",
    summaryScreens: "Screens",
    summaryFiles: "Files",
    summaryTracked: "What the system will keep track of",
    summaryTrackedHelp:
      "Check that nothing important is missing. Changing it now is free; changing it after the code is written is not.",
    summaryConnections: "How they relate to each other",
    summaryScreensTitle: "Screens you will get",
    previewTitle: "Preview of the finished app",
    previewMock: "Mock-up, not live",
    previewHelp:
      "A sketch of the screens, drawn from the plan. Real data appears once the project is generated and running.",
    previewFieldsLabel: "Every field on this screen",

    // Public demo build
    demoTitle: "Live demo",
    demoBody:
      "This is the review step with a sample plan, so you can see how a project is presented before any code is written. Generating a project runs installs and executes code, which needs the full version on your own machine.",
    demoApproveDisabled: "Generation is off in the demo",

    // Branding the generated project
    brandingTitle: "Look and branding",
    brandingHelp:
      "Choose a colour scheme and add the details that should appear in the generated app. Leave anything blank to skip it.",
    brandName: "Business or client name",
    brandTagline: "Tagline",
    brandPhone: "Phone",
    brandEmail: "Email",
    brandWebsite: "Website",
    brandAddress: "Address",
    brandLogo: "Logo image link",
    brandingPreview: "How it will look",
    brandNamePlaceholder: "Your business name",
    brandingSampleButton: "Sign out",
    brandingSave: "Save branding",
    brandingSaved: "Saved",

    // Generated projects history
    navHistory: "My Projects",
    historyTitle: "My Projects",
    historySubtitle: "Every project generated on this machine, newest first.",
    historyNew: "New project",
    historyRefresh: "Refresh",
    historySearch: "Search by name or idea",
    historyFilter_all: "All",
    historyFilter_completed: "Completed",
    historyFilter_failed: "Failed",
    historyFilter_awaiting_approval: "Awaiting review",
    historyStatus_completed: "Completed",
    historyStatus_failed: "Failed",
    historyStatus_awaiting_approval: "Awaiting review",
    historyStatus_planning: "Planning",
    historyStatus_generating: "Generating",
    historyStatus_cancelled: "Cancelled",
    historyStatus_rejected: "Discarded",
    historyFiles: "files",
    historyUntitled: "Untitled project",
    historyDownload: "Download",
    historyDelete: "Delete",
    historyDeleting: "Deleting...",
    historyDeleteTitle: "Delete this project?",
    historyDeleteBody:
      "This removes it from your history and cannot be undone.",
    historyEmptyTitle: "No projects yet",
    historyEmptyBody:
      "Describe an idea in the builder and it will appear here once planning starts.",
    historyNoMatchTitle: "Nothing matches",
    historyNoMatchBody: "Try a different search or filter.",
    historyLoadFailed:
      "Could not load your projects. Check that the backend is running.",
    historyDeleteFailed: "Could not delete that project.",

    // Saved client identities
    templatesTitle: "Saved clients",
    templatesHelp:
      "Save this identity under a client's name and reuse it on their next project. Click one to apply it.",
    templateNamePlaceholder: "Client name",
    templateSave: "Save as client",
    templateNeedsName: "Give the client a name first.",
    templateSaveFailed: "Could not save that client.",
    templateDeleteFailed: "Could not remove that client.",

    // Building from the client's existing data
    uploadButton: "Use existing data",
    uploadReading: "Reading...",
    uploadHint: "CSV or TSV. The system will match your columns.",
    uploadDetected: "Columns found",
    uploadNotStored:
      "Only the column structure is read. Your rows are not uploaded or stored.",
    uploadNothingFound: "No table could be read from that file.",
    uploadFailed: "That file could not be read. Check that it is a CSV.",

    // Resuming an interrupted run
    historyResume: "Resume",
    historyResuming: "Resuming...",
    historyResumeFailed: "Could not resume that run.",

    // Offline pipeline check
    dryRunTitle: "Check this machine",
    dryRunHelp:
      "Runs the whole build offline, with no API key and no quota, to show whether the problem is your setup or the AI provider.",
    dryRunButton: "Run check",
    dryRunRunning: "Checking...",
    dryRunWait:
      "This builds a real project and installs its packages, so it takes up to a minute.",
    dryRunPassed: "Everything works on this machine.",
    dryRunFailedChecks: "The build itself failed here.",
    dryRunNextPassed:
      "So the failure above came from the AI provider, not your setup. Try again later, add credit, or switch provider in backend/.env.",
    dryRunNextFailed:
      "This is not a provider problem. Send the failed checks below to whoever maintains this platform.",
    dryRunFailed: "The check could not run. Is the backend server running?",
    dryRunCheck_syntax: "Syntax",
    dryRunCheck_imports: "Imports",
    dryRunCheck_dependencies: "Packages",
    dryRunCheck_cross_file: "File links",
    dryRunCheck_runtime: "Runs",

    // Live generation progress
    progressTitle: "Building your project",
    progressStarting: "Starting...",
    progressDontClose:
      "This takes a few minutes. Keep this tab open - if it is interrupted you can resume from My Projects.",

    // Error detail toggle
    errorShowDetail: "Show technical detail",
    errorHideDetail: "Hide technical detail",

    // Click-based plan editing
    editorTitle: "Change what is stored",
    editorHelp:
      "Add anything the plan missed, or remove what you do not need. Changing it now is free; changing it after the code is written is not.",
    editorAddField: "Add",
    editorNewFieldName: "New field name",
    editorRemove: "Remove this field",
    editorRequired: "Required",
    editorSave: "Save changes",
    editorUnsaved: "You have unsaved changes.",
    editorNeedsName: "Give the field a name first.",
    editorDuplicate: "That field already exists on this record.",
    fieldType_string: "Text",
    fieldType_text: "Long text",
    fieldType_integer: "Whole number",
    fieldType_decimal: "Decimal number",
    fieldType_boolean: "Yes or no",
    fieldType_date: "Date",
    fieldType_datetime: "Date and time",
    fieldType_email: "Email address",
    fieldType_url: "Web link",
    fieldType_choice: "One of a set list",

    // Building the next version of a delivered project
    historyExtend: "Add a feature",
    historyExtendTitle: "Plan the next version",
    historyExtendBody:
      "Describe what to add. Everything this project already stores is kept, and a new version is planned beside it - the delivered one is not touched. Note that hand edits made to the generated code are not carried over.",
    historyExtendPlaceholder: "e.g. add a fines system for overdue books",
    historyExtendConfirm: "Plan it",
    historyExtendFailed: "Could not plan the next version.",

  },

  ar: {
    // Shell
    appName: "مهندس البرمجيات الذكي",
    navBuilder: "المُنشئ الذكي",
    navProjects: "المشاريع",
    toggleDark: "التبديل للوضع الليلي",
    toggleLight: "التبديل للوضع النهاري",
    language: "English",

    // Hero
    heroTitle: "حوّل فكرتك إلى مشروع يعمل",
    heroSubtitle:
      "صِف ما تريد بناءه. وكلاء الذكاء الاصطناعي يصممون المشروع، وأنت تراجع الخطة وتعدّلها، ثم يُولَّد الكود ويُتحقق منه ويصبح جاهزًا للتشغيل.",
    highlightPlan: "خطّط قبل أن تبني",
    highlightVerified: "تحقُّق قبل التحميل",
    highlightRun: "شغّله بضغطة واحدة",

    // Idea input
    ideaLabel: "صِف فكرة مشروعك",
    ideaPlaceholder:
      "مثال: تطبيق بسيط لحفظ جهات الاتصال بالأسماء والبريد وأرقام الهواتف",
    ideaHint: "نصيحة: اضغط Ctrl/Cmd + Enter للبدء",
    tryExample: "أو جرّب مثالًا:",
    planButton: "خطّط المشروع",
    planning: "جارٍ التخطيط...",
    planningHint:
      "وكلاء التخطيط يصممون مشروعك. ستتمكن من مراجعة وتعديل كل شيء قبل توليد أي كود.",

    // Planning progress
    planningTitle: "جارٍ تخطيط مشروعك…",
    agentCEO: "وكيل الإدارة",
    agentCEODetail: "تحديد ماهية المشروع",
    agentPlanner: "وكيل التخطيط",
    agentPlannerDetail: "الوحدات والمراحل والمهام",
    agentArchitecture: "وكيل المعمارية",
    agentArchitectureDetail: "الطبقات وواجهات API ونموذج البيانات",
    agentFileMap: "وكيل خريطة الملفات",
    agentFileMapDetail: "تحديد الملفات المطلوب توليدها",
    nothingGeneratedYet:
      "لم يُولَّد شيء بعد — ستراجع الخطة وتعدّلها قبل كتابة أي كود.",
    cancel: "إلغاء",

    // Review
    reviewTitle: "راجع قبل التوليد",
    reviewBody:
      "انتهى وكلاء التخطيط. لم يُولَّد أي كود بعد — راجع الخطة أدناه، وعدّل ما تشاء، ثم وافق.",
    sectionProject: "المشروع",
    sectionArchitecture: "المعمارية",
    sectionPlan: "الخطة",
    sectionFiles: "الملفات المطلوب توليدها",
    edit: "تعديل",
    save: "حفظ",
    approve: "موافقة وتوليد",
    generating: "جارٍ التوليد والتحقق...",
    discard: "إلغاء المشروع",
    generatingHint:
      "قد يستغرق هذا بضع دقائق — يُولَّد المشروع ثم يُتحقق منه ويُختبر بناؤه فعليًا قبل تسليمه لك.",

    // Verification
    verifiedTitle: "تم التحقق من المشروع — يُبنى ويعمل بنجاح",
    failedTitle: "فشل التحقق من المشروع — التحميل معطّل",
    showDetails: "عرض التفاصيل",
    hideDetails: "إخفاء التفاصيل",

    // Run & download
    runTitle: "شغّل المشروع محليًا — بلا حاجة إلى الطرفية.",
    runningTitle: "مشروعك يعمل الآن محليًا.",
    runButton: "تشغيل المشروع",
    starting: "جارٍ التشغيل (أول مرة تُثبَّت التبعيات)...",
    stop: "إيقاف",
    openApp: "افتح التطبيق",
    djangoAdmin: "لوحة Django",
    logs: "السجلات",
    running: "يعمل",
    downloadReady: "تم التحقق منه وجاهز، ويتضمن مشروع Django + React قابلًا للتشغيل وملفات Docker وسير عمل CI.",
    download: "تحميل المشروع (.zip)",
    downloadDisabled:
      "التحميل معطّل لأن هذا المشروع لم يجتز التحقق التلقائي. راجع التقرير أدناه للتفاصيل.",

    // Empty state
    howItWorks: "كيف يعمل",
    step1: "الفهم",
    step1Body: "الوكلاء يحوّلون فكرتك إلى تعريف مشروع.",
    step2: "التصميم",
    step2Body: "الوحدات والمعمارية ونموذج البيانات وخريطة الملفات.",
    step3: "المراجعة",
    step3Body: "أنت تعدّل وتوافق قبل توليد أي شيء.",
    step4: "التوليد",
    step4Body: "كود Django و React مكتوب وفق الخطة المعتمدة.",
    step5: "التحقق",
    step5Body: "يُثبَّت ويُهاجَر ويُبنى فعليًا قبل التحميل.",

    // Assistant
    assistant: "المساعد",
    assistantIntro: "اسألني أي شيء عن استخدام المنصة. جرّب:",
    assistantPlaceholder: "اكتب سؤالك...",
    // مراجعة الخطة - العرض المبسط
    viewSimple: "عرض مبسط",
    viewAdvanced: "متقدم (JSON)",
    summaryWhatYouGet: "ما الذي ستحصل عليه",
    summaryEntities: "أنواع السجلات",
    summaryModules: "الأقسام",
    summaryScreens: "الشاشات",
    summaryFiles: "الملفات",
    summaryTracked: "ما الذي سيحفظه النظام",
    summaryTrackedHelp:
      "تأكد أن شيئًا مهمًا لم يُنسَ. التعديل الآن بلا تكلفة، أما بعد كتابة الكود فلا.",
    summaryConnections: "كيف ترتبط ببعضها",
    summaryScreensTitle: "الشاشات التي ستحصل عليها",
    previewTitle: "معاينة التطبيق النهائي",
    previewMock: "نموذج توضيحي، ليس حيًّا",
    previewHelp:
      "رسم تقريبي للشاشات مبني على الخطة. البيانات الحقيقية تظهر بعد توليد المشروع وتشغيله.",
    previewFieldsLabel: "كل الحقول في هذه الشاشة",

    // نسخة العرض العلنية
    demoTitle: "عرض تجريبي",
    demoBody:
      "هذه خطوة المراجعة بخطة نموذجية، لترى كيف يُعرض المشروع قبل كتابة أي كود. أما التوليد فيثبّت حزمًا وينفّذ كودًا، وهو يحتاج النسخة الكاملة على جهازك.",
    demoApproveDisabled: "التوليد معطّل في العرض التجريبي",

    // هوية المشروع المولَّد
    brandingTitle: "المظهر والهوية",
    brandingHelp:
      "اختر مجموعة ألوان وأضف البيانات التي تريد ظهورها في التطبيق المولَّد. اترك أي حقل فارغًا لتجاهله.",
    brandName: "اسم الشركة أو العميل",
    brandTagline: "الشعار النصي",
    brandPhone: "الهاتف",
    brandEmail: "البريد الإلكتروني",
    brandWebsite: "الموقع",
    brandAddress: "العنوان",
    brandLogo: "رابط صورة الشعار",
    brandingPreview: "كيف سيبدو",
    brandNamePlaceholder: "اسم شركتك",
    brandingSampleButton: "تسجيل الخروج",
    brandingSave: "حفظ الهوية",
    brandingSaved: "تم الحفظ",

    // سجل المشاريع المولَّدة
    navHistory: "مشاريعي",
    historyTitle: "مشاريعي",
    historySubtitle: "كل مشروع وُلِّد على هذا الجهاز، الأحدث أولًا.",
    historyNew: "مشروع جديد",
    historyRefresh: "تحديث",
    historySearch: "ابحث بالاسم أو الفكرة",
    historyFilter_all: "الكل",
    historyFilter_completed: "مكتمل",
    historyFilter_failed: "فشل",
    historyFilter_awaiting_approval: "بانتظار المراجعة",
    historyStatus_completed: "مكتمل",
    historyStatus_failed: "فشل",
    historyStatus_awaiting_approval: "بانتظار المراجعة",
    historyStatus_planning: "قيد التخطيط",
    historyStatus_generating: "قيد التوليد",
    historyStatus_cancelled: "أُلغي",
    historyStatus_rejected: "مُستبعد",
    historyFiles: "ملفًا",
    historyUntitled: "مشروع بلا اسم",
    historyDownload: "تحميل",
    historyDelete: "حذف",
    historyDeleting: "جارٍ الحذف...",
    historyDeleteTitle: "حذف هذا المشروع؟",
    historyDeleteBody: "سيُزال من سجلك، ولا يمكن التراجع عن ذلك.",
    historyEmptyTitle: "لا مشاريع بعد",
    historyEmptyBody: "اكتب فكرة في المُنشئ وستظهر هنا فور بدء التخطيط.",
    historyNoMatchTitle: "لا نتائج مطابقة",
    historyNoMatchBody: "جرّب بحثًا أو تصفية مختلفة.",
    historyLoadFailed: "تعذّر تحميل مشاريعك. تأكد أن الخادم يعمل.",
    historyDeleteFailed: "تعذّر حذف هذا المشروع.",

    // هويات العملاء المحفوظة
    templatesTitle: "العملاء المحفوظون",
    templatesHelp:
      "احفظ هذه الهوية باسم العميل وأعد استخدامها في مشروعه التالي. اضغط على أحدها لتطبيقها.",
    templateNamePlaceholder: "اسم العميل",
    templateSave: "حفظ كعميل",
    templateNeedsName: "اكتب اسم العميل أولًا.",
    templateSaveFailed: "تعذّر حفظ هذا العميل.",
    templateDeleteFailed: "تعذّر حذف هذا العميل.",

    // البناء على بيانات العميل الموجودة
    uploadButton: "استخدم بيانات موجودة",
    uploadReading: "جارٍ القراءة...",
    uploadHint: "ملف CSV أو TSV. سيطابق النظام أعمدتك.",
    uploadDetected: "الأعمدة المكتشفة",
    uploadNotStored:
      "تُقرأ بنية الأعمدة فقط. صفوف بياناتك لا تُرفع ولا تُحفظ.",
    uploadNothingFound: "تعذّر قراءة جدول من هذا الملف.",
    uploadFailed: "تعذّرت قراءة الملف. تأكد أنه بصيغة CSV.",

    // استئناف توليد متوقف
    historyResume: "استئناف",
    historyResuming: "جارٍ الاستئناف...",
    historyResumeFailed: "تعذّر استئناف هذا التوليد.",

    // فحص خط الإنتاج بلا إنترنت
    dryRunTitle: "افحص هذا الجهاز",
    dryRunHelp:
      "يشغّل عملية البناء كاملة بلا مفتاح وبلا حصة، ليبيّن هل المشكلة في جهازك أم في مزوّد الذكاء الاصطناعي.",
    dryRunButton: "ابدأ الفحص",
    dryRunRunning: "جارٍ الفحص...",
    dryRunWait:
      "يبني مشروعًا حقيقيًا ويثبّت حزمه، لذا قد يستغرق حتى دقيقة.",
    dryRunPassed: "كل شيء يعمل على هذا الجهاز.",
    dryRunFailedChecks: "عملية البناء نفسها فشلت هنا.",
    dryRunNextPassed:
      "إذن الفشل أعلاه من مزوّد الذكاء الاصطناعي لا من جهازك. أعد المحاولة لاحقًا، أو أضف رصيدًا، أو غيّر المزوّد في backend/.env.",
    dryRunNextFailed:
      "هذه ليست مشكلة مزوّد. أرسل الفحوص الفاشلة أدناه لمن يصون هذه المنصة.",
    dryRunFailed: "تعذّر تشغيل الفحص. هل خادم الواجهة الخلفية يعمل؟",
    dryRunCheck_syntax: "الصياغة",
    dryRunCheck_imports: "الاستيرادات",
    dryRunCheck_dependencies: "الحزم",
    dryRunCheck_cross_file: "الروابط بين الملفات",
    dryRunCheck_runtime: "التشغيل",

    // تقدّم التوليد المباشر
    progressTitle: "جارٍ بناء مشروعك",
    progressStarting: "بدء التشغيل...",
    progressDontClose:
      "يستغرق هذا بضع دقائق. أبقِ هذه الصفحة مفتوحة — وإن انقطع يمكنك استئنافه من \"مشاريعي\".",

    // تفاصيل الخطأ التقنية
    errorShowDetail: "عرض التفاصيل التقنية",
    errorHideDetail: "إخفاء التفاصيل التقنية",

    // تحرير الخطة بالنقر
    editorTitle: "غيّر ما يُحفظ",
    editorHelp:
      "أضف ما فات الخطة، أو احذف ما لا تحتاجه. التعديل الآن بلا تكلفة، أما بعد كتابة الكود فلا.",
    editorAddField: "إضافة",
    editorNewFieldName: "اسم الحقل الجديد",
    editorRemove: "احذف هذا الحقل",
    editorRequired: "مطلوب",
    editorSave: "حفظ التغييرات",
    editorUnsaved: "لديك تغييرات غير محفوظة.",
    editorNeedsName: "اكتب اسم الحقل أولًا.",
    editorDuplicate: "هذا الحقل موجود بالفعل في هذا السجل.",
    fieldType_string: "نص",
    fieldType_text: "نص طويل",
    fieldType_integer: "رقم صحيح",
    fieldType_decimal: "رقم عشري",
    fieldType_boolean: "نعم أو لا",
    fieldType_date: "تاريخ",
    fieldType_datetime: "تاريخ ووقت",
    fieldType_email: "بريد إلكتروني",
    fieldType_url: "رابط",
    fieldType_choice: "اختيار من قائمة",

    // بناء النسخة التالية من مشروع مُسلَّم
    historyExtend: "أضف ميزة",
    historyExtendTitle: "خطّط النسخة التالية",
    historyExtendBody:
      "صف ما تريد إضافته. كل ما يحفظه هذا المشروع يبقى، وتُخطَّط نسخة جديدة بجانبه — والمُسلَّمة لا تُمس. لاحظ أن التعديلات اليدوية على الكود المولَّد لا تُنقل.",
    historyExtendPlaceholder: "مثال: أضف نظام غرامات للكتب المتأخرة",
    historyExtendConfirm: "خطّط",
    historyExtendFailed: "تعذّر تخطيط النسخة التالية.",

  },
};

export default translations;
