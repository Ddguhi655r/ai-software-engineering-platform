import { useCallback, useEffect, useState } from "react";
import {
  Box,
  Stack,
  Typography,
  TextField,
  Paper,
  Button,
  Chip,
  Divider,
} from "@mui/material";

import api from "../../api/api";

import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Chooses the look and the contact details of the generated project.
 *
 * Generated frontends previously came out with colours written inline
 * and no identity at all, which is fine for proving the code runs and
 * not something you hand to a client. Delivering the same system to two
 * customers should differ by what is typed here, not by editing the
 * generated files afterwards.
 *
 * The palettes mirror the presets defined on the server. They are shown
 * as swatches rather than named in prose because a colour scheme is
 * judged by looking at it.
 */

const PRESETS = [
  { id: "indigo", label: "Indigo", colors: ["#4f46e5", "#f59e0b", "#f7f8fc"] },
  { id: "emerald", label: "Emerald", colors: ["#047857", "#0891b2", "#f4faf7"] },
  { id: "slate", label: "Slate", colors: ["#334155", "#0ea5e9", "#f8fafc"] },
  { id: "amber", label: "Amber", colors: ["#b45309", "#0f766e", "#fdf9f3"] },
  { id: "midnight", label: "Midnight", colors: ["#6366f1", "#22d3ee", "#0f1117"] },
  { id: "rose", label: "Rose", colors: ["#be123c", "#7c3aed", "#fdf6f8"] },
];

const FIELDS = [
  { name: "brand_name", labelKey: "brandName" },
  { name: "tagline", labelKey: "brandTagline" },
  { name: "phone", labelKey: "brandPhone" },
  { name: "email", labelKey: "brandEmail" },
  { name: "website", labelKey: "brandWebsite" },
  { name: "address", labelKey: "brandAddress" },
  { name: "logo_url", labelKey: "brandLogo" },
];

function BrandingEditor({ branding = {}, onSave, busy = false }) {
  const { t } = useLanguage();
  const [draft, setDraft] = useState({ theme: "indigo", ...branding });
  const [saved, setSaved] = useState(false);
  const [templates, setTemplates] = useState([]);
  const [templateName, setTemplateName] = useState("");
  const [templateError, setTemplateError] = useState("");

  const loadTemplates = useCallback(async () => {
    try {
      const response = await api.get("/api/ai/brand-templates/");
      setTemplates(response.data.templates || []);
    } catch {
      // Saved identities are a convenience. If they cannot be loaded the
      // form still works, so this stays quiet rather than throwing an
      // error banner over a page about something else.
      setTemplates([]);
    }
  }, []);

  useEffect(() => {
    loadTemplates();
  }, [loadTemplates]);

  const applyTemplate = (template) => {
    setDraft({ theme: "indigo", ...template.branding });
    setSaved(false);
  };

  const saveTemplate = async () => {
    const name = templateName.trim();
    if (!name) {
      setTemplateError(t("templateNeedsName"));
      return;
    }
    setTemplateError("");
    try {
      await api.post("/api/ai/brand-templates/", { name, branding: draft });
      setTemplateName("");
      await loadTemplates();
    } catch (err) {
      setTemplateError(err?.response?.data?.message || t("templateSaveFailed"));
    }
  };

  const deleteTemplate = async (template) => {
    try {
      await api.delete(`/api/ai/brand-templates/${template.id}/delete/`);
      await loadTemplates();
    } catch (err) {
      setTemplateError(err?.response?.data?.message || t("templateDeleteFailed"));
    }
  };

  const set = (key, value) => {
    setDraft((current) => ({ ...current, [key]: value }));
    setSaved(false);
  };

  const active = PRESETS.find((p) => p.id === draft.theme) || PRESETS[0];

  return (
    <Stack spacing={3}>
      <Box>
        <Typography variant="h6" gutterBottom>
          {t("brandingTitle")}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          {t("brandingHelp")}
        </Typography>

        <Box
          sx={{
            display: "grid",
            gap: 1.5,
            gridTemplateColumns: {
              xs: "repeat(2, 1fr)",
              sm: "repeat(3, 1fr)",
              md: "repeat(6, 1fr)",
            },
          }}
        >
          {PRESETS.map((preset) => {
            const selected = preset.id === draft.theme;
            return (
              <Paper
                key={preset.id}
                variant="outlined"
                onClick={() => !busy && set("theme", preset.id)}
                role="radio"
                aria-checked={selected}
                tabIndex={0}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    if (!busy) set("theme", preset.id);
                  }
                }}
                sx={{
                  p: 1.25,
                  cursor: busy ? "default" : "pointer",
                  borderRadius: 2,
                  borderWidth: selected ? 2 : 1,
                  borderColor: selected ? "primary.main" : "divider",
                  transition: "transform .15s ease, border-color .15s ease",
                  "&:hover": { transform: busy ? "none" : "translateY(-2px)" },
                  "@media (prefers-reduced-motion: reduce)": {
                    "&:hover": { transform: "none" },
                  },
                }}
              >
                <Stack direction="row" spacing={0.5} sx={{ mb: 0.75 }}>
                  {preset.colors.map((color) => (
                    <Box
                      key={color}
                      sx={{
                        width: 18,
                        height: 18,
                        borderRadius: "4px",
                        bgcolor: color,
                        border: 1,
                        borderColor: "divider",
                      }}
                    />
                  ))}
                </Stack>
                <Typography variant="caption" fontWeight={selected ? 700 : 400}>
                  {preset.label}
                </Typography>
              </Paper>
            );
          })}
        </Box>
      </Box>

      <Box
        sx={{
          display: "grid",
          gap: 2,
          gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
        }}
      >
        {FIELDS.map((field) => (
          <TextField
            key={field.name}
            label={t(field.labelKey)}
            value={draft[field.name] || ""}
            onChange={(event) => set(field.name, event.target.value)}
            disabled={busy}
            size="small"
            fullWidth
          />
        ))}
      </Box>

      {/* The header and footer exactly as the generated app will show
          them, so the choice is judged by looking rather than guessing. */}
      <Box>
        <Typography variant="subtitle2" gutterBottom>
          {t("brandingPreview")}
        </Typography>
        <Paper
          variant="outlined"
          sx={{ borderRadius: 2, overflow: "hidden", bgcolor: active.colors[2] }}
        >
          <Stack
            direction="row"
            spacing={1.5}
            alignItems="center"
            sx={{
              p: 1.5,
              bgcolor: active.id === "midnight" ? "#171a23" : "#fff",
              borderBottom: 1,
              borderColor: "divider",
              flexWrap: "wrap",
            }}
          >
            {draft.logo_url ? (
              <Box
                component="img"
                src={draft.logo_url}
                alt=""
                sx={{ height: 28 }}
                onError={(event) => {
                  event.currentTarget.style.display = "none";
                }}
              />
            ) : (
              <Box
                sx={{
                  width: 28,
                  height: 28,
                  borderRadius: 1,
                  bgcolor: active.colors[0],
                }}
              />
            )}
            <Box>
              <Typography
                sx={{
                  fontWeight: 700,
                  fontSize: 14,
                  color: active.id === "midnight" ? "#e8eaf2" : "#1a1c23",
                }}
              >
                {draft.brand_name || t("brandNamePlaceholder")}
              </Typography>
              {draft.tagline && (
                <Typography sx={{ fontSize: 12, color: "#8a90a2" }}>
                  {draft.tagline}
                </Typography>
              )}
            </Box>
            <Box sx={{ flex: 1 }} />
            <Box
              sx={{
                px: 1.5,
                py: 0.5,
                borderRadius: 1,
                fontSize: 12,
                bgcolor: active.colors[0],
                color: "#fff",
              }}
            >
              {t("brandingSampleButton")}
            </Box>
          </Stack>

          <Stack
            direction="row"
            spacing={2}
            sx={{
              p: 1.5,
              flexWrap: "wrap",
              fontSize: 12,
              color: "#6b7280",
            }}
          >
            {[draft.phone, draft.email, draft.website, draft.address]
              .filter(Boolean)
              .map((item) => (
                <span key={item}>{item}</span>
              ))}
          </Stack>
        </Paper>
      </Box>

      <Divider />

      {/* Saving the client rather than the project: the same identity is
          reused across every system built for them. */}
      <Box>
        <Typography variant="subtitle2" gutterBottom>
          {t("templatesTitle")}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
          {t("templatesHelp")}
        </Typography>

        {templates.length > 0 && (
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75, mb: 2 }}>
            {templates.map((template) => (
              <Chip
                key={template.id}
                label={template.name}
                onClick={() => !busy && applyTemplate(template)}
                onDelete={() => !busy && deleteTemplate(template)}
                variant="outlined"
                clickable
              />
            ))}
          </Stack>
        )}

        <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
          <TextField
            size="small"
            placeholder={t("templateNamePlaceholder")}
            value={templateName}
            onChange={(event) => setTemplateName(event.target.value)}
            disabled={busy}
            error={Boolean(templateError)}
            helperText={templateError || " "}
            sx={{ flex: 1 }}
          />
          <Box>
            <Button variant="outlined" onClick={saveTemplate} disabled={busy}>
              {t("templateSave")}
            </Button>
          </Box>
        </Stack>
      </Box>

      <Box>
        <Button
          variant="outlined"
          disabled={busy}
          onClick={() => {
            onSave({ branding: draft });
            setSaved(true);
          }}
        >
          {saved ? t("brandingSaved") : t("brandingSave")}
        </Button>
      </Box>
    </Stack>
  );
}

export default BrandingEditor;
