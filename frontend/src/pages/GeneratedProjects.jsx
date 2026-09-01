import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Container,
  Typography,
  Box,
  Stack,
  Paper,
  Chip,
  Button,
  IconButton,
  TextField,
  CircularProgress,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogContentText,
  DialogActions,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
} from "@mui/material";
import DownloadIcon from "@mui/icons-material/Download";
import DeleteOutlineIcon from "@mui/icons-material/Delete";
import RefreshIcon from "@mui/icons-material/Refresh";
import PlayArrowIcon from "@mui/icons-material/PlayArrow";
import AddCircleOutlineIcon from "@mui/icons-material/Add";
import AddIcon from "@mui/icons-material/Add";

import api from "../api/api";
import DryRunPanel from "../components/ai_builder/DryRunPanel";
import { useLanguage } from "../i18n/LanguageContext";

/**
 * Every project this platform has generated.
 *
 * The endpoints for this existed for some time with nothing calling
 * them: a run produced a project, and the only way back to it was to
 * still have the tab open. Generating something you cannot find again
 * is barely better than not keeping it.
 *
 * The list is deliberately a summary. The server sends enough to
 * identify a run and judge its outcome, not the full plan for each -
 * a hundred complete architectures is a lot of payload to render a
 * list nobody has scrolled yet.
 */

const FILTERS = ["all", "completed", "failed", "awaiting_approval"];

function statusColor(status, verified) {
  if (status === "completed") return verified ? "success" : "warning";
  if (status === "failed") return "error";
  if (status === "awaiting_approval") return "info";
  return "default";
}

function GeneratedProjects() {
  const { t, lang } = useLanguage();
  const navigate = useNavigate();

  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const [pendingDelete, setPendingDelete] = useState(null);
  const [resuming, setResuming] = useState(null);
  const [extending, setExtending] = useState(null);
  const [addition, setAddition] = useState("");
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await api.get("/api/ai/sessions/");
      setSessions(response.data.sessions || []);
    } catch (err) {
      // A history page that silently shows nothing is
      // indistinguishable from a history page with nothing in it.
      setError(
        err?.response?.data?.message ||
          err?.message ||
          t("historyLoadFailed")
      );
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    load();
  }, [load]);

  const confirmDelete = async () => {
    if (!pendingDelete) return;
    setDeleting(true);
    try {
      await api.delete(`/api/ai/sessions/${pendingDelete.id}/delete/`);
      setSessions((current) =>
        current.filter((item) => item.id !== pendingDelete.id)
      );
      setPendingDelete(null);
    } catch (err) {
      setError(err?.response?.data?.message || t("historyDeleteFailed"));
    } finally {
      setDeleting(false);
    }
  };

  const resume = async (item) => {
    setResuming(item.id);
    setError("");
    try {
      await api.post(`/api/ai/sessions/${item.id}/resume/`);
      await load();
    } catch (err) {
      setError(err?.response?.data?.message || t("historyResumeFailed"));
    } finally {
      setResuming(null);
    }
  };

  const extend = async () => {
    if (!extending || !addition.trim()) return;
    setError("");
    try {
      const response = await api.post(
        `/api/ai/sessions/${extending.id}/extend/`,
        { addition: addition.trim() }
      );
      setExtending(null);
      setAddition("");
      // The new version needs reviewing before anything is generated.
      // The session travels in router state, because navigating to a
      // blank builder would strand the plan that was just made.
      if (response.data?.session) {
        navigate("/ai-builder", { state: { session: response.data.session } });
        return;
      }
      await load();
    } catch (err) {
      setError(err?.response?.data?.message || t("historyExtendFailed"));
    }
  };

  const term = query.trim().toLowerCase();
  const visible = sessions.filter((item) => {
    if (filter !== "all" && item.status !== filter) return false;
    if (!term) return true;
    return (
      (item.project_name || "").toLowerCase().includes(term) ||
      (item.idea || "").toLowerCase().includes(term)
    );
  });

  const formatDate = (value) => {
    if (!value) return "";
    try {
      return new Date(value).toLocaleDateString(
        lang === "ar" ? "ar" : "en-GB",
        { year: "numeric", month: "short", day: "numeric" }
      );
    } catch {
      return "";
    }
  };

  return (
    <Container maxWidth="lg" sx={{ py: { xs: 3, sm: 5 }, px: { xs: 2, sm: 3 } }}>
      <Stack
        direction="row"
        alignItems="center"
        sx={{ mb: 1, gap: 1, flexWrap: "wrap" }}
      >
        <Typography
          component="h1"
          sx={{
            fontSize: "clamp(1.6rem, 1.2rem + 1.6vw, 2.3rem)",
            fontWeight: 800,
            letterSpacing: "-0.02em",
          }}
        >
          {t("historyTitle")}
        </Typography>
        <Box sx={{ flex: 1 }} />
        <Tooltip title={t("historyRefresh")}>
          <span>
            <IconButton onClick={load} disabled={loading} size="small">
              <RefreshIcon />
            </IconButton>
          </span>
        </Tooltip>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => navigate("/ai-builder")}
        >
          {t("historyNew")}
        </Button>
      </Stack>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        {t("historySubtitle")}
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError("")}>
          {error}
        </Alert>
      )}

      <Stack
        direction={{ xs: "column", sm: "row" }}
        spacing={1.5}
        sx={{ mb: 3 }}
      >
        <TextField
          size="small"
          placeholder={t("historySearch")}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          sx={{ flex: 1, minWidth: 200 }}
        />
        <ToggleButtonGroup
          size="small"
          exclusive
          value={filter}
          onChange={(_, value) => value && setFilter(value)}
          sx={{ flexWrap: "wrap" }}
        >
          {FILTERS.map((key) => (
            <ToggleButton key={key} value={key} sx={{ textTransform: "none" }}>
              {t(`historyFilter_${key}`)}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
      </Stack>

      {loading && (
        <Stack alignItems="center" sx={{ py: 8 }}>
          <CircularProgress />
        </Stack>
      )}

      {!loading && visible.length === 0 && (
        <Paper
          variant="outlined"
          sx={{ p: 5, textAlign: "center", borderRadius: 3 }}
        >
          <Typography variant="h6" gutterBottom>
            {sessions.length === 0
              ? t("historyEmptyTitle")
              : t("historyNoMatchTitle")}
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            {sessions.length === 0
              ? t("historyEmptyBody")
              : t("historyNoMatchBody")}
          </Typography>
          {sessions.length === 0 && (
            <Button variant="contained" onClick={() => navigate("/ai-builder")}>
              {t("historyNew")}
            </Button>
          )}
        </Paper>
      )}

      <Stack spacing={2}>
        {!loading &&
          visible.map((item) => (
            <Paper
              key={item.id}
              variant="outlined"
              sx={{
                p: { xs: 2, sm: 2.5 },
                borderRadius: 3,
                transition: "border-color .18s ease, transform .18s ease",
                "&:hover": {
                  borderColor: "primary.main",
                  transform: "translateY(-2px)",
                },
                "@media (prefers-reduced-motion: reduce)": {
                  "&:hover": { transform: "none" },
                },
              }}
            >
              <Stack
                direction="row"
                sx={{ gap: 1, flexWrap: "wrap", alignItems: "center", mb: 1 }}
              >
                <Typography variant="subtitle1" fontWeight={700}>
                  {item.project_name || t("historyUntitled")}
                </Typography>
                <Chip
                  size="small"
                  label={
                    t(`historyStatus_${item.status}`) === `historyStatus_${item.status}`
                      ? item.status
                      : t(`historyStatus_${item.status}`)
                  }
                  color={statusColor(item.status, item.verified)}
                  variant="outlined"
                />
                {item.verified && (
                  <Chip
                    size="small"
                    label={`${Math.round(item.quality_score)}%`}
                    color="success"
                  />
                )}
                <Box sx={{ flex: 1 }} />
                <Typography variant="caption" color="text.secondary">
                  {formatDate(item.created_at)}
                </Typography>
              </Stack>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{
                  mb: 1.5,
                  display: "-webkit-box",
                  WebkitLineClamp: 2,
                  WebkitBoxOrient: "vertical",
                  overflow: "hidden",
                }}
              >
                {item.idea}
              </Typography>

              <Stack
                direction="row"
                sx={{ gap: 0.75, flexWrap: "wrap", mb: 1.5 }}
              >
                {item.file_count > 0 && (
                  <Chip
                    size="small"
                    variant="outlined"
                    label={`${item.file_count} ${t("historyFiles")}`}
                  />
                )}
                {[...new Set(item.modules || [])].slice(0, 5).map((module) => (
                  <Chip key={module} size="small" label={module} variant="outlined" />
                ))}
              </Stack>

              {item.error && (
                <Alert severity="error" sx={{ mb: 1.5 }}>
                  {item.error}
                </Alert>
              )}

              <Stack direction="row" spacing={1} sx={{ flexWrap: "wrap" }}>
                {/* The server refuses a download for anything unverified,
                    so the button is only offered when it would work. */}
                {item.verified && item.workspace_id && (
                  <Button
                    size="small"
                    variant="contained"
                    startIcon={<DownloadIcon />}
                    href={`${api.defaults.baseURL}/api/ai/download/${item.workspace_id}/`}
                  >
                    {t("historyDownload")}
                  </Button>
                )}
                {/* Offered only where it would help: a run that stopped
                    with work already saved. */}
                {item.status === "failed" && item.generated_count > 0 && (
                  <Button
                    size="small"
                    variant="outlined"
                    startIcon={<PlayArrowIcon />}
                    disabled={resuming === item.id}
                    onClick={() => resume(item)}
                  >
                    {resuming === item.id
                      ? t("historyResuming")
                      : `${t("historyResume")} (${item.generated_count})`}
                  </Button>
                )}
                {/* Only a delivered project has a data model worth
                    building the next version on. */}
                {item.status === "completed" && (
                  <Button
                    size="small"
                    variant="outlined"
                    startIcon={<AddCircleOutlineIcon />}
                    onClick={() => setExtending(item)}
                  >
                    {t("historyExtend")}
                  </Button>
                )}
                <Button
                  size="small"
                  color="error"
                  startIcon={<DeleteOutlineIcon />}
                  onClick={() => setPendingDelete(item)}
                >
                  {t("historyDelete")}
                </Button>
              </Stack>
            </Paper>
          ))}
      </Stack>

      {/* Reachable without waiting for a failure: someone whose run
          died wants to know why, and this is the cheapest answer. */}
      <Box sx={{ mt: 4 }}>
        <DryRunPanel />
      </Box>

      <Dialog
        open={Boolean(extending)}
        onClose={() => setExtending(null)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>{t("historyExtendTitle")}</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ mb: 2 }}>
            {t("historyExtendBody")}
          </DialogContentText>
          <TextField
            autoFocus
            fullWidth
            multiline
            minRows={3}
            placeholder={t("historyExtendPlaceholder")}
            value={addition}
            onChange={(event) => setAddition(event.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setExtending(null)}>{t("cancel")}</Button>
          <Button
            variant="contained"
            disabled={!addition.trim()}
            onClick={extend}
          >
            {t("historyExtendConfirm")}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Deleting a generated project is not undoable, so it asks. */}
      <Dialog open={Boolean(pendingDelete)} onClose={() => setPendingDelete(null)}>
        <DialogTitle>{t("historyDeleteTitle")}</DialogTitle>
        <DialogContent>
          <DialogContentText>
            {t("historyDeleteBody")}
            {pendingDelete?.project_name ? ` (${pendingDelete.project_name})` : ""}
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPendingDelete(null)} disabled={deleting}>
            {t("cancel")}
          </Button>
          <Button color="error" onClick={confirmDelete} disabled={deleting}>
            {deleting ? t("historyDeleting") : t("historyDelete")}
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
}

export default GeneratedProjects;
