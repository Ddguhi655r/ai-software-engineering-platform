import { useState, useEffect } from "react";
import {
  Paper,
  Stack,
  Button,
  Typography,
  Chip,
  CircularProgress,
  Collapse,
  Box,
  Alert,
  Link,
} from "@mui/material";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import StopIcon from "@mui/icons-material/Stop";
import OpenInNewIcon from "@mui/icons-material/OpenInNew";
import TerminalIcon from "@mui/icons-material/Terminal";

import api from "../../api/api";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Starts/stops the generated project's dev servers so the user can open
 * it in the browser without touching a terminal.
 */
function RunProjectPanel({ workspaceId, verified }) {
  const { t } = useLanguage();
  const [state, setState] = useState({ running: false });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showLogs, setShowLogs] = useState(false);

  useEffect(() => {
    if (!workspaceId || !verified) return;
    let cancelled = false;

    const check = async () => {
      try {
        const res = await api.get(`/api/ai/run/${workspaceId}/status/`);
        if (cancelled) return;
        setState(res.data);
        if (res.data.crashed) {
          setError(
            res.data.message ||
              "The project stopped unexpectedly. See the logs for details."
          );
          setShowLogs(true);
        }
      } catch {
        // Status polling is best-effort.
      }
    };

    check();
    const timer = setInterval(check, 5000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [workspaceId, verified]);

  if (!workspaceId || !verified) return null;

  const start = async () => {
    setBusy(true);
    setError("");
    try {
      const res = await api.post(`/api/ai/run/${workspaceId}/`);
      if (res.data.success) {
        setState({
          running: true,
          backend_url: res.data.backend_url,
          frontend_url: res.data.frontend_url,
          logs: res.data.logs,
        });
      } else {
        setError(
          res.data.error || res.data.message || "Could not start the project."
        );
        setState({ running: false, logs: res.data.logs });
        setShowLogs(true);
      }
    } catch (err) {
      const data = err.response?.data;
      setError(
        data?.error ||
          data?.message ||
          (err.code === "ECONNABORTED"
            ? "Starting the project timed out. The first run installs dependencies and can take several minutes - try again."
            : "Could not start the project. Is the platform backend still running?")
      );
      if (data?.logs?.length) {
        setState((s) => ({ ...s, logs: data.logs }));
        setShowLogs(true);
      }
    } finally {
      setBusy(false);
    }
  };

  const stop = async () => {
    setBusy(true);
    try {
      await api.post(`/api/ai/run/${workspaceId}/stop/`);
      setState({ running: false });
    } catch {
      setError("Could not stop the project.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
      <Stack
        direction="row"
        alignItems="center"
        justifyContent="space-between"
        flexWrap="wrap"
        gap={2}
      >
        <Stack direction="row" spacing={1.5} alignItems="center">
          <TerminalIcon color="action" />
          <Typography>
            {state.running ? t("runningTitle") : t("runTitle")}
          </Typography>
          {state.running && <Chip size="small" color="success" label={t("running")} />}
        </Stack>

        <Stack direction="row" spacing={1}>
          {!state.running ? (
            <Button
              variant="contained"
              color="success"
              startIcon={busy ? <CircularProgress size={18} color="inherit" /> : <PlayArrowIcon />}
              onClick={start}
              disabled={busy}
            >
              {busy ? t("starting") : t("runButton")}
            </Button>
          ) : (
            <Button
              variant="outlined"
              color="error"
              startIcon={<StopIcon />}
              onClick={stop}
              disabled={busy}
            >
              {t("stop")}
            </Button>
          )}

          {state.logs?.length > 0 && (
            <Button size="small" onClick={() => setShowLogs((s) => !s)}>
              {showLogs ? t("hideDetails") : t("logs")}
            </Button>
          )}
        </Stack>
      </Stack>

      {state.running && (
        <Stack direction="row" spacing={2} sx={{ mt: 2 }} flexWrap="wrap" useFlexGap>
          {state.frontend_url && (
            <Button
              variant="contained"
              endIcon={<OpenInNewIcon />}
              href={state.frontend_url}
              target="_blank"
              rel="noopener"
            >
              {t("openApp")}
            </Button>
          )}
          {state.backend_url && (
            <Button
              variant="outlined"
              endIcon={<OpenInNewIcon />}
              href={`${state.backend_url}/admin/`}
              target="_blank"
              rel="noopener"
            >
              {t("djangoAdmin")}
            </Button>
          )}
          {state.backend_url && (
            <Typography variant="caption" color="text.secondary" sx={{ alignSelf: "center" }}>
              API: <Link href={state.backend_url} target="_blank" rel="noopener">{state.backend_url}</Link>
            </Typography>
          )}
        </Stack>
      )}

      <Collapse in={Boolean(error)}>
        <Alert severity="error" sx={{ mt: 2 }} onClose={() => setError("")}>
          {error}
        </Alert>
      </Collapse>

      <Collapse in={showLogs}>
        <Box
          component="pre"
          sx={{
            mt: 2, p: 1.5, bgcolor: "grey.900", color: "grey.100",
            borderRadius: 1, fontSize: 12, fontFamily: "monospace",
            maxHeight: 260, overflow: "auto", whiteSpace: "pre-wrap",
          }}
        >
          {(state.logs || []).join("\n") || "(no output yet)"}
        </Box>
      </Collapse>
    </Paper>
  );
}

export default RunProjectPanel;
