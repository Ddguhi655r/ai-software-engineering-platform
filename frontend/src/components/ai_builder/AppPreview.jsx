import { useState } from "react";
import { Box, Paper, Stack, Typography, Chip, Tabs, Tab } from "@mui/material";

import { fieldTypeLabel, humanName } from "./planLanguage";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * A preview of the screens the generated project will actually have.
 *
 * Reading a plan is abstract; seeing the screen it produces is not. The
 * columns, tabs and form fields below are taken straight from the
 * planned entities, so if the plan is missing something the person cares
 * about - a phone number, a status - it is visibly missing here, while
 * changing it is still free.
 *
 * This is a mock drawn from the plan, not the running application. It is
 * labelled as such so nobody mistakes it for a finished product.
 */
function AppPreview({ session }) {
  const { t, lang } = useLanguage();
  const [tab, setTab] = useState(0);

  const entities = session?.architecture?.entities || [];
  if (!entities.length) return null;

  const entity = entities[Math.min(tab, entities.length - 1)] || {};
  const fields = (entity.fields || []).filter(
    (f) => f?.name && !["id", "created_at", "updated_at"].includes(f.name)
  );
  const columns = fields.slice(0, 4);

  // Placeholder cells that look like the field, without pretending to be
  // real data. A person should never mistake this for their records.
  const sampleCell = (field) => {
    const type = String(field?.type || "").toLowerCase();
    if (type === "boolean") return lang === "ar" ? "نعم" : "Yes";
    if (type.includes("date")) return "—— / —— / ——";
    if (["integer", "float", "decimal"].includes(type)) return "###";
    if (type === "choice" && field.choices?.length) return field.choices[0];
    return "——————";
  };

  return (
    <Box>
      <Stack
        direction="row"
        spacing={1}
        alignItems="center"
        sx={{ mb: 1.5, flexWrap: "wrap", gap: 1 }}
      >
        <Typography variant="subtitle1" fontWeight={700}>
          {t("previewTitle")}
        </Typography>
        <Chip size="small" label={t("previewMock")} variant="outlined" />
      </Stack>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        {t("previewHelp")}
      </Typography>

      {/* Mock browser frame - signals "this is a picture of a screen". */}
      <Paper
        variant="outlined"
        sx={{ overflow: "hidden", borderRadius: 2, bgcolor: "background.default" }}
      >
        <Stack
          direction="row"
          spacing={0.75}
          alignItems="center"
          sx={{ px: 1.5, py: 1, borderBottom: 1, borderColor: "divider" }}
        >
          {["#ff5f57", "#febc2e", "#28c840"].map((c) => (
            <Box key={c} sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: c }} />
          ))}
          <Box
            sx={{
              flex: 1,
              ml: 1.5,
              px: 1.5,
              py: 0.25,
              borderRadius: 1,
              bgcolor: "action.hover",
              fontSize: 12,
              color: "text.secondary",
              fontFamily: "monospace",
              overflow: "hidden",
              textOverflow: "ellipsis",
              whiteSpace: "nowrap",
            }}
            dir="ltr"
          >
            localhost:5173/{String(entity.module || entity.name || "").toLowerCase()}
          </Box>
        </Stack>

        <Tabs
          value={Math.min(tab, entities.length - 1)}
          onChange={(_, v) => setTab(v)}
          variant="scrollable"
          scrollButtons="auto"
          sx={{ borderBottom: 1, borderColor: "divider", minHeight: 40 }}
        >
          {entities.map((e) => (
            <Tab
              key={e.name}
              label={humanName(e.name)}
              sx={{ minHeight: 40, textTransform: "none" }}
            />
          ))}
        </Tabs>

        <Box sx={{ p: 2 }}>
          <Typography variant="h6" sx={{ mb: 0.5 }}>
            {humanName(entity.name)}
          </Typography>
          {entity.description && (
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              {entity.description}
            </Typography>
          )}

          {columns.length > 0 && (
            <Box sx={{ overflowX: "auto" }}>
              <Box component="table" sx={{ width: "100%", borderCollapse: "collapse" }}>
                <Box component="thead">
                  <Box component="tr">
                    {columns.map((f) => (
                      <Box
                        component="th"
                        key={f.name}
                        sx={{
                          textAlign: "inherit",
                          p: 1,
                          borderBottom: 2,
                          borderColor: "divider",
                          fontSize: 13,
                          fontWeight: 700,
                          whiteSpace: "nowrap",
                        }}
                      >
                        {humanName(f.name)}
                      </Box>
                    ))}
                  </Box>
                </Box>
                <Box component="tbody">
                  {[0, 1, 2].map((row) => (
                    <Box component="tr" key={row}>
                      {columns.map((f) => (
                        <Box
                          component="td"
                          key={f.name}
                          sx={{
                            p: 1,
                            borderBottom: 1,
                            borderColor: "divider",
                            fontSize: 13,
                            color: "text.disabled",
                          }}
                        >
                          {sampleCell(f)}
                        </Box>
                      ))}
                    </Box>
                  ))}
                </Box>
              </Box>
            </Box>
          )}

          {/* Every field, so nothing planned is invisible here. */}
          <Typography variant="caption" color="text.secondary" sx={{ mt: 2, display: "block" }}>
            {t("previewFieldsLabel")}
          </Typography>
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75, mt: 0.75 }}>
            {fields.map((f) => (
              <Chip
                key={f.name}
                size="small"
                label={`${humanName(f.name)} · ${fieldTypeLabel(f, lang)}`}
                variant="outlined"
                sx={{ fontSize: 12 }}
              />
            ))}
          </Stack>
        </Box>
      </Paper>
    </Box>
  );
}

export default AppPreview;
