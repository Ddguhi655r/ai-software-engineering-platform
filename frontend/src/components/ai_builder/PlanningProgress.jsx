import { useEffect, useState } from "react";
import {
  Paper,
  Stack,
  Box,
  Typography,
  LinearProgress,
  CircularProgress,
  Button,
  alpha,
} from "@mui/material";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import StopCircleIcon from "@mui/icons-material/StopCircle";
import RadioButtonUncheckedIcon from "@mui/icons-material/RadioButtonUnchecked";
import CloseIcon from "@mui/icons-material/Close";

import { useLanguage } from "../../i18n/LanguageContext";

const AGENTS = [
  { key: "agentCEO" },
  { key: "agentPlanner" },
  { key: "agentArchitecture" },
  { key: "agentFileMap" },
];

/**
 * Shown while planning runs. The backend completes planning in a single
 * request, so exact per-agent progress isn't streamed - this advances on
 * a realistic schedule and, importantly, never claims a later stage is
 * finished. The final agent stays "in progress" until the response
 * actually arrives.
 */
function PlanningProgress({ onCancel }) {
  const { t } = useLanguage();
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  // Roughly 15s per agent, capped so the last one never shows as done.
  const stage = Math.min(Math.floor(elapsed / 15), AGENTS.length - 1);
  const percent = Math.min(8 + (elapsed / (AGENTS.length * 15)) * 88, 96);

  return (
    <Paper variant="outlined" sx={{ p: 3, mb: 3 }}>
      <Stack direction="row" alignItems="center" spacing={1.5} sx={{ mb: 2 }}>
        <CircularProgress size={20} />
        <Typography fontWeight={700}>{t("planningTitle")}</Typography>
        <Box sx={{ flex: 1 }} />
        <Typography variant="caption" color="text.secondary">
          {Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, "0")}
        </Typography>

        {onCancel && (
          <Button
            size="small"
            color="inherit"
            startIcon={<CloseIcon fontSize="small" />}
            onClick={onCancel}
            sx={{ color: "text.secondary" }}
          >
            {t("cancel")}
          </Button>
        )}

        {onCancel && (
          <Button
            size="small"
            color="error"
            startIcon={<StopCircleIcon fontSize="small" />}
            onClick={onCancel}
          >
            {t("cancel")}
          </Button>
        )}
      </Stack>

      <LinearProgress variant="determinate" value={percent} sx={{ mb: 3 }} />

      <Stack spacing={1.25}>
        {AGENTS.map((agent, index) => {
          const done = index < stage;
          const active = index === stage;
          return (
            <Stack
              key={agent.key}
              direction="row"
              spacing={1.5}
              alignItems="center"
              sx={{ opacity: done || active ? 1 : 0.45 }}
            >
              {done ? (
                <CheckCircleIcon fontSize="small" color="success" />
              ) : active ? (
                <CircularProgress size={16} />
              ) : (
                <RadioButtonUncheckedIcon fontSize="small" color="disabled" />
              )}

              <Box>
                <Typography
                  variant="body2"
                  fontWeight={active ? 700 : 500}
                  color={active ? "primary.main" : "text.primary"}
                >
                  {t(agent.key)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {t(agent.key + "Detail")}
                </Typography>
              </Box>
            </Stack>
          );
        })}
      </Stack>

      <Box
        sx={{
          mt: 2.5,
          p: 1.5,
          borderRadius: 2,
          bgcolor: (t) => alpha(t.palette.primary.main, 0.06),
        }}
      >
        <Typography variant="caption" color="text.secondary">
          {t("nothingGeneratedYet")}
        </Typography>
      </Box>
    </Paper>
  );
}

export default PlanningProgress;
