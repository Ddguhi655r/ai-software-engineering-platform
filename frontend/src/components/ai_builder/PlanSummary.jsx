import { Box, Paper, Stack, Typography, Chip, Divider } from "@mui/material";
import StorageIcon from "@mui/icons-material/Storage";
import ViewModuleIcon from "@mui/icons-material/ViewModule";
import DescriptionIcon from "@mui/icons-material/Description";
import MonitorIcon from "@mui/icons-material/Monitor";
import LinkIcon from "@mui/icons-material/Link";

import {
  fieldTypeLabel,
  humanName,
  relationshipSentence,
  screensFromFileMap,
  planScale,
} from "./planLanguage";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * The plan, in language anyone can check.
 *
 * The point of the review step is to catch a wrong assumption while it
 * is still free to fix. That only works if the reader can tell what the
 * plan says, so this describes the same data the agents produced without
 * requiring the reader to parse a schema.
 */
function PlanSummary({ session }) {
  const { t, lang } = useLanguage();
  if (!session) return null;

  const entities = session?.architecture?.entities || [];
  const relationships = session?.architecture?.relationships || [];
  const screens = screensFromFileMap(session?.file_map || []);
  const scale = planScale(session);

  const stat = (icon, value, label) => (
    <Paper
      variant="outlined"
      sx={{ p: 1.5, flex: "1 1 130px", minWidth: 130, borderRadius: 2 }}
    >
      <Stack direction="row" spacing={1} alignItems="center">
        {icon}
        <Box>
          <Typography variant="h6" lineHeight={1.1}>
            {value}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {label}
          </Typography>
        </Box>
      </Stack>
    </Paper>
  );

  return (
    <Stack spacing={3}>
      <Box>
        <Typography variant="h6" gutterBottom>
          {t("summaryWhatYouGet")}
        </Typography>
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1.5 }}>
          {stat(<StorageIcon color="primary" />, scale.entities, t("summaryEntities"))}
          {stat(<ViewModuleIcon color="primary" />, scale.modules, t("summaryModules"))}
          {stat(<MonitorIcon color="primary" />, scale.screens, t("summaryScreens"))}
          {stat(<DescriptionIcon color="primary" />, scale.files, t("summaryFiles"))}
        </Stack>
      </Box>

      {entities.length > 0 && (
        <Box>
          <Typography variant="h6" gutterBottom>
            {t("summaryTracked")}
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
            {t("summaryTrackedHelp")}
          </Typography>

          <Stack spacing={1.5}>
            {entities.map((entity) => {
              const fields = (entity.fields || []).filter(
                (f) => f?.name && !["id", "created_at", "updated_at"].includes(f.name)
              );
              return (
                <Paper key={entity.name} variant="outlined" sx={{ p: 2, borderRadius: 2 }}>
                  <Typography variant="subtitle1" fontWeight={700}>
                    {humanName(entity.name)}
                  </Typography>
                  {entity.description && (
                    <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                      {entity.description}
                    </Typography>
                  )}
                  <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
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
                  {Array.isArray(entity.business_rules) && entity.business_rules.length > 0 && (
                    <>
                      <Divider sx={{ my: 1.5 }} />
                      <Stack component="ul" sx={{ m: 0, pl: 2.5, gap: 0.5 }}>
                        {entity.business_rules.map((rule, i) => (
                          <Typography component="li" variant="body2" key={i} color="text.secondary">
                            {rule}
                          </Typography>
                        ))}
                      </Stack>
                    </>
                  )}
                </Paper>
              );
            })}
          </Stack>
        </Box>
      )}

      {relationships.length > 0 && (
        <Box>
          <Typography variant="h6" gutterBottom>
            {t("summaryConnections")}
          </Typography>
          <Stack spacing={1}>
            {relationships.map((rel, i) => (
              <Stack
                key={i}
                direction="row"
                spacing={1}
                alignItems="flex-start"
                sx={{ p: 1.25, borderRadius: 2, bgcolor: "action.hover" }}
              >
                <LinkIcon fontSize="small" color="primary" sx={{ mt: 0.25 }} />
                <Box>
                  <Typography variant="body2">{relationshipSentence(rel, lang)}</Typography>
                  {rel.description && (
                    <Typography variant="caption" color="text.secondary">
                      {rel.description}
                    </Typography>
                  )}
                </Box>
              </Stack>
            ))}
          </Stack>
        </Box>
      )}

      {screens.length > 0 && (
        <Box>
          <Typography variant="h6" gutterBottom>
            {t("summaryScreensTitle")}
          </Typography>
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
            {screens.map((s) => (
              <Chip key={s} label={s} size="small" color="primary" variant="outlined" />
            ))}
          </Stack>
        </Box>
      )}
    </Stack>
  );
}

export default PlanSummary;
