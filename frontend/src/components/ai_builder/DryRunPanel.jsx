import { useState } from "react";
import {
  Box,
  Paper,
  Stack,
  Typography,
  Button,
  Alert,
  LinearProgress,
  Chip,
  Collapse,
} from "@mui/material";
import HealthAndSafetyIcon from "@mui/icons-material/HealthAndSafety";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import CancelIcon from "@mui/icons-material/Cancel";

import api from "../../api/api";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Runs the pipeline offline and reports whether this machine is at fault.
 *
 * Every failed run looks the same from here: nothing comes out. It is
 * either the provider refusing or the pipeline breaking, and telling
 * those apart used to mean reading a terminal, which most people using
 * this will not do. So the check gets a button.
 *
 * It spends no quota and needs no key, which is what makes it safe to
 * offer as the first thing to try when something goes wrong.
 */

const CHECK_ORDER = ["syntax", "imports", "dependencies", "cross_file", "runtime"];

function DryRunPanel() {
  const { t } = useLanguage();

  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const run = async () => {
    setRunning(true);
    setError("");
    setResult(null);

    try {
      const response = await api.post("/api/ai/dry-run/");
      setResult(response.data);
    } catch (err) {
      setError(
        err?.response?.data?.message || err?.message || t("dryRunFailed")
      );
    } finally {
      setRunning(false);
    }
  };

  return (
    <Paper variant="outlined" sx={{ p: { xs: 2, sm: 2.5 }, borderRadius: 3 }}>
      <Stack
        direction="row"
        spacing={1.5}
        alignItems="center"
        sx={{ flexWrap: "wrap", gap: 1 }}
      >
        <HealthAndSafetyIcon color="primary" />
        <Box sx={{ flex: 1, minWidth: 200 }}>
          <Typography variant="subtitle1" fontWeight={700}>
            {t("dryRunTitle")}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {t("dryRunHelp")}
          </Typography>
        </Box>
        <Button variant="outlined" onClick={run} disabled={running}>
          {running ? t("dryRunRunning") : t("dryRunButton")}
        </Button>
      </Stack>

      {/* It builds a virtual environment and installs packages, so it
          takes a while. Saying so stops it looking stuck. */}
      <Collapse in={running}>
        <Box sx={{ mt: 2 }}>
          <LinearProgress />
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: "block" }}>
            {t("dryRunWait")}
          </Typography>
        </Box>
      </Collapse>

      {error && (
        <Alert severity="error" sx={{ mt: 2 }} onClose={() => setError("")}>
          {error}
        </Alert>
      )}

      {result && (
        <Box sx={{ mt: 2 }}>
          <Alert severity={result.success ? "success" : "error"} sx={{ mb: 2 }}>
            {result.success ? t("dryRunPassed") : t("dryRunFailedChecks")}
          </Alert>

          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
            {CHECK_ORDER.map((name) => {
              const score = result.checks?.[name] ?? 0;
              // The server decides the bar per check - runtime's is
              // lower on purpose, because the stand-in models cannot
              // satisfy a generated CRUD suite. Hardcoding 100 here
              // would show a red chip next to a passing result.
              const bar = result.thresholds?.[name] ?? 100;
              const passed = score >= bar;
              return (
                <Chip
                  key={name}
                  size="small"
                  icon={passed ? <CheckCircleIcon /> : <CancelIcon />}
                  color={passed ? "success" : "error"}
                  variant={passed ? "outlined" : "filled"}
                  label={`${t(`dryRunCheck_${name}`)} ${Math.round(score)}%`}
                />
              );
            })}
          </Stack>

          <Typography
            variant="body2"
            color="text.secondary"
            sx={{ mt: 2 }}
          >
            {result.success ? t("dryRunNextPassed") : t("dryRunNextFailed")}
          </Typography>
        </Box>
      )}
    </Paper>
  );
}

export default DryRunPanel;
