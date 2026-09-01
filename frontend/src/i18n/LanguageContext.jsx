import { createContext, useContext, useMemo, useState, useEffect } from "react";

import translations from "./translations";

const LanguageContext = createContext({
  lang: "en",
  dir: "ltr",
  t: (key) => key,
  toggle: () => {},
});

export const useLanguage = () => useContext(LanguageContext);

const STORAGE_KEY = "ai-builder-language";

export function LanguageProvider({ children }) {
  const [lang, setLang] = useState(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved === "en" || saved === "ar") return saved;
    } catch {
      // Storage may be unavailable; fall through to browser preference.
    }
    return navigator.language?.startsWith("ar") ? "ar" : "en";
  });

  const dir = lang === "ar" ? "rtl" : "ltr";

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, lang);
    } catch {
      // Persisting the choice is a nicety, not a requirement.
    }
    // MUI reads direction from the document, and native inputs/scrollbars
    // need it too, so set it on <html> rather than only in the theme.
    document.documentElement.setAttribute("dir", dir);
    document.documentElement.setAttribute("lang", lang);
  }, [lang, dir]);

  const value = useMemo(() => {
    const dict = translations[lang] || translations.en;
    return {
      lang,
      dir,
      // Falls back to English, then to the key itself, so a missing
      // translation degrades to readable text instead of blank UI.
      t: (key) => dict[key] ?? translations.en[key] ?? key,
      toggle: () => setLang((l) => (l === "en" ? "ar" : "en")),
    };
  }, [lang, dir]);

  return (
    <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>
  );
}

export default LanguageContext;
