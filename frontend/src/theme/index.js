import { createTheme, alpha } from "@mui/material/styles";

/**
 * Design system for the AI Software Engineer platform.
 *
 * Deliberately not MUI's stock blue: this is a developer tool, so the
 * palette is a deep indigo/violet with a warm amber accent, on a
 * near-black surface in dark mode. Radii, shadows and typography are
 * tuned once here rather than being re-specified ad hoc per component.
 */

const brand = {
  50: "#eef2ff",
  100: "#e0e7ff",
  200: "#c7d2fe",
  300: "#a5b4fc",
  400: "#818cf8",
  500: "#6366f1",
  600: "#4f46e5",
  700: "#4338ca",
  800: "#3730a3",
  900: "#312e81",
};

export const createAppTheme = (mode = "light", direction = "ltr") => {
  const isDark = mode === "dark";

  return createTheme({
    // MUI mirrors its own components (drawers, alerts, inputs) from this.
    direction,

    palette: {
      mode,
      primary: {
        main: isDark ? brand[400] : brand[600],
        light: brand[400],
        dark: brand[700],
        contrastText: "#fff",
      },
      secondary: { main: "#f59e0b", contrastText: "#1f2937" },
      success: { main: isDark ? "#34d399" : "#059669" },
      warning: { main: "#f59e0b" },
      error: { main: isDark ? "#f87171" : "#dc2626" },
      background: {
        default: isDark ? "#0b0d12" : "#f7f8fc",
        paper: isDark ? "#141821" : "#ffffff",
      },
      divider: isDark ? alpha("#fff", 0.08) : alpha("#0b0d12", 0.08),
      text: {
        primary: isDark ? "#e8eaf0" : "#111827",
        secondary: isDark ? alpha("#e8eaf0", 0.62) : "#6b7280",
      },
    },

    shape: { borderRadius: 14 },

    typography: {
      // Arabic needs a font stack that actually renders it well; the
      // Latin faces are kept first so English is unchanged.
      fontFamily:
        '"Inter", "Segoe UI", "Noto Naskh Arabic", "Tahoma", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif',
      h4: { fontWeight: 800, letterSpacing: "-0.02em" },
      h5: { fontWeight: 700, letterSpacing: "-0.01em" },
      h6: { fontWeight: 700, letterSpacing: "-0.01em" },
      subtitle1: { fontWeight: 600 },
      button: { fontWeight: 600, textTransform: "none", letterSpacing: 0 },
    },

    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: {
            backgroundImage: isDark
              ? `radial-gradient(1200px 600px at 15% -10%, ${alpha(brand[600], 0.20)}, transparent 60%),
                 radial-gradient(900px 500px at 100% 0%, ${alpha("#f59e0b", 0.10)}, transparent 55%)`
              : `radial-gradient(1100px 550px at 10% -15%, ${alpha(brand[400], 0.16)}, transparent 60%),
                 radial-gradient(800px 450px at 100% 0%, ${alpha("#f59e0b", 0.10)}, transparent 55%)`,
            backgroundAttachment: "fixed",
          },
          "*::-webkit-scrollbar": { width: 10, height: 10 },
          "*::-webkit-scrollbar-thumb": {
            borderRadius: 8,
            backgroundColor: isDark ? alpha("#fff", 0.16) : alpha("#000", 0.18),
          },
        },
      },

      MuiPaper: {
        styleOverrides: {
          root: {
            backgroundImage: "none",
            // Translucent surfaces let the animated background show
            // through, which is what makes the layers read as depth
            // rather than flat panels stacked on a picture.
            backgroundColor: isDark
              ? alpha("#141821", 0.72)
              : alpha("#ffffff", 0.78),
            backdropFilter: "blur(16px) saturate(140%)",
            border: `1px solid ${isDark ? alpha("#fff", 0.09) : alpha("#0b0d12", 0.06)}`,
          },
        },
      },

      MuiCard: {
        defaultProps: { elevation: 0 },
        styleOverrides: {
          root: {
            // Layered shadows (tight + wide) read as a real object above
            // the surface instead of a single flat drop shadow.
            boxShadow: isDark
              ? "0 1px 2px rgba(0,0,0,.6), 0 12px 40px rgba(0,0,0,.5)"
              : "0 1px 2px rgba(16,24,40,.05), 0 14px 40px rgba(16,24,40,.09)",
            transition: "transform .25s cubic-bezier(.2,.8,.2,1), box-shadow .25s",
            "&:hover": {
              transform: "translateY(-3px)",
              boxShadow: isDark
                ? "0 2px 4px rgba(0,0,0,.6), 0 22px 60px rgba(0,0,0,.6)"
                : "0 2px 6px rgba(16,24,40,.07), 0 24px 60px rgba(16,24,40,.14)",
            },
            "@media (prefers-reduced-motion: reduce)": {
              transition: "none",
              "&:hover": { transform: "none" },
            },
          },
        },
      },

      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: { borderRadius: 10, paddingInline: 18, paddingBlock: 9 },
          containedPrimary: {
            background: `linear-gradient(135deg, ${brand[600]}, ${brand[500]})`,
            boxShadow: `0 6px 20px ${alpha(brand[600], 0.35)}`,
            "&:hover": {
              background: `linear-gradient(135deg, ${brand[700]}, ${brand[600]})`,
              transform: "translateY(-1px)",
              boxShadow: `0 10px 28px ${alpha(brand[600], 0.45)}`,
            },
            "&:active": { transform: "translateY(0)" },
            transition: "transform .18s, box-shadow .18s, background .18s",
          },
          sizeLarge: { paddingBlock: 13, fontSize: "1rem" },
        },
      },

      MuiChip: { styleOverrides: { root: { borderRadius: 8, fontWeight: 600 } } },

      MuiLinearProgress: {
        styleOverrides: { root: { borderRadius: 999, height: 10 } },
      },

      MuiTextField: { defaultProps: { variant: "outlined" } },

      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            borderRadius: 12,
            backgroundColor: isDark ? alpha("#fff", 0.03) : alpha("#0b0d12", 0.015),
          },
        },
      },

      MuiTooltip: {
        styleOverrides: { tooltip: { borderRadius: 8, fontSize: 12, padding: "6px 10px" } },
      },

      MuiAlert: { styleOverrides: { root: { borderRadius: 12 } } },
    },
  });
};

export default createAppTheme;
