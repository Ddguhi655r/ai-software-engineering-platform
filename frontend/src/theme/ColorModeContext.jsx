import { createContext, useContext, useMemo, useState, useEffect } from "react";
import { ThemeProvider, CssBaseline } from "@mui/material";

import createAppTheme from "./index";
import { useLanguage } from "../i18n/LanguageContext";

const ColorModeContext = createContext({ mode: "light", toggle: () => {} });

export const useColorMode = () => useContext(ColorModeContext);

const STORAGE_KEY = "ai-builder-color-mode";

export function ColorModeProvider({ children }) {
  const { dir } = useLanguage();

  const [mode, setMode] = useState(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved === "light" || saved === "dark") return saved;
    } catch {
      // Storage can be unavailable (private mode) - fall through.
    }
    return window.matchMedia?.("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  });

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, mode);
    } catch {
      // Persisting the preference is a nicety, not a requirement.
    }
  }, [mode]);

  const value = useMemo(
    () => ({
      mode,
      toggle: () => setMode((m) => (m === "light" ? "dark" : "light")),
    }),
    [mode]
  );

  const theme = useMemo(() => createAppTheme(mode, dir), [mode, dir]);

  return (
    <ColorModeContext.Provider value={value}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        {children}
      </ThemeProvider>
    </ColorModeContext.Provider>
  );
}

export default ColorModeContext;
