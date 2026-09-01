import { Link as RouterLink, useLocation } from "react-router-dom";
import {
  AppBar,
  Toolbar,
  Box,
  Button,
  IconButton,
  Typography,
  Tooltip,
  Container,
  Stack,
  alpha,
} from "@mui/material";
import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import DarkModeIcon from "@mui/icons-material/DarkMode";
import LightModeIcon from "@mui/icons-material/LightMode";
import TranslateIcon from "@mui/icons-material/Translate";

import { useColorMode } from "../../theme/ColorModeContext";
import { useLanguage } from "../../i18n/LanguageContext";
import { GridBackground } from "../visuals";

const NAV = [
  { key: "navBuilder", to: "/ai-builder" },
  { key: "navHistory", to: "/my-projects" },
  { key: "navProjects", to: "/" },
];

/**
 * Persistent application chrome: brand, primary navigation and the
 * light/dark toggle. Having one shell keeps every page visually
 * consistent instead of each rendering its own ad-hoc header.
 */
function AppShell({ children }) {
  const { mode, toggle } = useColorMode();
  const { t, lang, toggle: toggleLang } = useLanguage();
  const { pathname } = useLocation();

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <GridBackground dark={mode === "dark"} />

      <AppBar
        position="sticky"
        elevation={0}
        color="transparent"
        sx={{
          backdropFilter: "blur(12px)",
          backgroundColor: (t) => alpha(t.palette.background.default, 0.72),
          borderBottom: (t) => `1px solid ${t.palette.divider}`,
        }}
      >
        <Container maxWidth="xl">
          <Toolbar disableGutters sx={{ gap: 2, minHeight: 66 }}>
            <Stack
              direction="row"
              spacing={1.25}
              alignItems="center"
              component={RouterLink}
              to="/ai-builder"
              sx={{ textDecoration: "none", color: "inherit" }}
            >
              <Box
                sx={{
                  width: 34,
                  height: 34,
                  borderRadius: 2,
                  display: "grid",
                  placeItems: "center",
                  background: (t) =>
                    `linear-gradient(135deg, ${t.palette.primary.main}, ${t.palette.secondary.main})`,
                }}
              >
                <AutoAwesomeIcon sx={{ fontSize: 20, color: "#fff" }} />
              </Box>
              <Typography variant="h6" sx={{ letterSpacing: "-0.02em" }}>
                {t("appName")}
              </Typography>
            </Stack>

            <Box sx={{ flex: 1 }} />

            <Stack direction="row" spacing={0.5} sx={{ display: { xs: "none", sm: "flex" } }}>
              {NAV.map((item) => {
                const active = pathname === item.to;
                return (
                  <Button
                    key={item.to}
                    component={RouterLink}
                    to={item.to}
                    size="small"
                    sx={{
                      color: active ? "primary.main" : "text.secondary",
                      bgcolor: (t) =>
                        active ? alpha(t.palette.primary.main, 0.1) : "transparent",
                    }}
                  >
                    {t(item.key)}
                  </Button>
                );
              })}
            </Stack>

            <Tooltip title={lang === "ar" ? "Switch to English" : "التبديل إلى العربية"}>
              <Button
                size="small"
                onClick={toggleLang}
                startIcon={<TranslateIcon fontSize="small" />}
                sx={{ color: "text.secondary", minWidth: 0 }}
              >
                {t("language")}
              </Button>
            </Tooltip>

            <Tooltip title={mode === "dark" ? t("toggleLight") : t("toggleDark")}>
              <IconButton onClick={toggle} size="small" sx={{ ml: 0.5 }}>
                {mode === "dark" ? <LightModeIcon /> : <DarkModeIcon />}
              </IconButton>
            </Tooltip>
          </Toolbar>
        </Container>
      </AppBar>

      <Box component="main" sx={{ flex: 1 }}>
        {children}
      </Box>
    </Box>
  );
}

export default AppShell;
