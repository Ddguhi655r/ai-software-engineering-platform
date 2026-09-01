/**
 * Turns the planning agents' technical output into plain language.
 *
 * The plan review step exists so a person can catch a wrong assumption
 * before any code is written - but it was showing raw JSON, which only a
 * developer can read. Someone who knows the actual subject, a registrar
 * who knows a student needs a national ID, is exactly the reader most
 * likely to spot the mistake and least likely to read a field type.
 *
 * Everything here is derived from the plan the agents already produced.
 * Nothing is invented, and nothing is hidden: the raw JSON is still one
 * toggle away for anyone who wants it.
 */

const TYPE_LABELS = {
  en: {
    string: "Text",
    text: "Long text",
    integer: "Number",
    float: "Decimal number",
    decimal: "Money or decimal",
    boolean: "Yes or no",
    date: "Date",
    datetime: "Date and time",
    time: "Time",
    email: "Email address",
    url: "Web link",
    file: "File",
    image: "Image",
    choice: "One of a set list",
    foreignkey: "Link to another record",
    json: "Structured data",
    uuid: "Unique code",
  },
  ar: {
    string: "نص",
    text: "نص طويل",
    integer: "رقم",
    float: "رقم عشري",
    decimal: "مبلغ أو رقم عشري",
    boolean: "نعم أو لا",
    date: "تاريخ",
    datetime: "تاريخ ووقت",
    time: "وقت",
    email: "بريد إلكتروني",
    url: "رابط",
    file: "ملف",
    image: "صورة",
    choice: "اختيار من قائمة",
    foreignkey: "ارتباط بسجل آخر",
    json: "بيانات مركبة",
    uuid: "رمز فريد",
  },
};

/** "Text", not "CharField(max_length=100)". */
export function fieldTypeLabel(field, lang = "en") {
  const table = TYPE_LABELS[lang] || TYPE_LABELS.en;
  const type = String(field?.type || "").toLowerCase();

  if (type === "choice" && Array.isArray(field.choices) && field.choices.length) {
    return field.choices.slice(0, 3).join(" / ") +
      (field.choices.length > 3 ? " …" : "");
  }
  if (type === "foreignkey" && field.related_entity) {
    return lang === "ar"
      ? `مرتبط بـ ${humanName(field.related_entity)}`
      : `Linked to ${humanName(field.related_entity)}`;
  }
  return table[type] || table.string;
}

// Words that look wrong in sentence case. "National Id" reads like a
// typo where "National ID" reads like a label on a form.
const ACRONYMS = new Set(["id", "url", "api", "uuid", "ip", "sms", "pdf", "gpa"]);

/** "date_of_birth" -> "Date of birth"; "nationalId" -> "National ID". */
export function humanName(raw) {
  if (!raw) return "";

  const words = String(raw)
    .replace(/[_-]+/g, " ")
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .trim()
    .split(/\s+/)
    .filter(Boolean);

  return words
    .map((word, index) => {
      const lower = word.toLowerCase();
      if (ACRONYMS.has(lower)) return lower.toUpperCase();
      if (index === 0) return lower.charAt(0).toUpperCase() + lower.slice(1);
      return lower;
    })
    .join(" ");
}

/**
 * A relationship as a sentence, not a schema line.
 * "Each Enrollment belongs to one Student."
 */
export function relationshipSentence(rel, lang = "en") {
  const source = humanName(rel?.source);
  const target = humanName(rel?.target);
  const type = String(rel?.type || "").toLowerCase().replace(/[\s_-]/g, "");

  if (lang === "ar") {
    if (type.includes("manytomany")) return `كل ${source} يمكن أن يرتبط بعدة ${target}، والعكس صحيح.`;
    if (type.includes("onetoone")) return `كل ${source} يقابله ${target} واحد فقط.`;
    if (type.includes("onetomany")) return `كل ${source} يمكن أن يملك عدة ${target}.`;
    return `كل ${source} مرتبط بـ ${target}.`;
  }

  if (type.includes("manytomany")) return `Each ${source} can be linked to many ${target}, and the other way round.`;
  if (type.includes("onetoone")) return `Each ${source} has exactly one ${target}.`;
  if (type.includes("onetomany")) return `Each ${source} can have many ${target}.`;
  return `Each ${source} is linked to ${target}.`;
}

/**
 * The screens the person will actually get. Derived from the file map
 * so it reflects what will really be generated, not a guess.
 */
export function screensFromFileMap(fileMap = []) {
  return fileMap
    .filter((f) => String(f?.path || "").includes("/pages/"))
    .map((f) => {
      const file = String(f.path).split("/").pop() || "";
      return humanName(file.replace(/Page\.(jsx|js|tsx)$/, ""));
    })
    .filter(Boolean);
}

/** Counts worth showing a non-technical reader. */
export function planScale(session = {}) {
  const entities = session?.architecture?.entities || [];
  const modules = session?.plan?.modules || [];
  const fileMap = session?.file_map || [];

  return {
    entities: entities.length,
    modules: modules.length,
    files: fileMap.length,
    screens: screensFromFileMap(fileMap).length,
  };
}
