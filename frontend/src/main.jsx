import React from "react";
import ReactDOM from "react-dom/client";

import App from "./App";
import { ColorModeProvider } from "./theme/ColorModeContext";
import { LanguageProvider } from "./i18n/LanguageContext";

// Note: Bootstrap's global CSS was previously imported here and fought
// with MUI's baseline (conflicting resets, button and typography rules).
// MUI's CssBaseline inside ColorModeProvider is the single source of
// truth for global styling now.

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <LanguageProvider>
      <ColorModeProvider>
        <App />
      </ColorModeProvider>
    </LanguageProvider>
  </React.StrictMode>
);
