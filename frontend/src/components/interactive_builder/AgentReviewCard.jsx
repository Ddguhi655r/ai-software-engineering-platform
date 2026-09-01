import { useState } from "react";

import {
  Card,
  CardContent,
  Stack,
  Typography,
  Chip,
  Button,
  Alert,
  CircularProgress,
  Box,
} from "@mui/material";

import EditIcon from "@mui/icons-material/Edit";
import RefreshIcon from "@mui/icons-material/Refresh";
import CheckIcon from "@mui/icons-material/Check";

import AgentOutputView from "./AgentOutputView";
import AgentEditDialog from "./AgentEditDialog";

const STATUS_COLOR = { completed: "success", failed: "error", running: "warning" };

function formatDuration(seconds) {
  if (seconds == null) return "";
  return seconds < 1 ? "<1s" : `${seconds.toFixed(1)}s`;
}

function AgentReviewCard({ agentName, run, onRegenerate, onEdit, onAccept, busy }) {
  const [editOpen, setEditOpen] = useState(false);

  if (!run) return null;

  const isReviewable = run.status === "completed" && !run.is_accepted;

  const handleSaveEdit = async (parsed) => {
    await onEdit(parsed);
    setEditOpen(false);
  };

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="flex-start" flexWrap="wrap" gap={1}>
          <Stack direction="row" spacing={1.5} alignItems="center">
            <Typography variant="h6" fontWeight="bold">
              {run.agent_label}
            </Typography>
            <Chip
              size="small"
              label={run.status}
              color={STATUS_COLOR[run.status] || "default"}
            />
            {run.is_edited && <Chip size="small" variant="outlined" label="Edited" />}
            {run.is_accepted && <Chip size="small" color="success" variant="outlined" label="Accepted" />}
          </Stack>

          {run.duration_seconds != null && (
            <Typography variant="caption" color="text.secondary">
              Took {formatDuration(run.duration_seconds)}
            </Typography>
          )}
        </Stack>

        {run.status === "failed" && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {run.error_message || "This agent failed."}
          </Alert>
        )}

        {run.status === "running" && (
          <Box sx={{ display: "flex", alignItems: "center", gap: 1, mt: 2 }}>
            <CircularProgress size={18} />
            <Typography color="text.secondary">Running...</Typography>
          </Box>
        )}

        {run.status === "completed" && (
          <Box sx={{ mt: 2 }}>
            <AgentOutputView agentName={agentName} outputData={run.output_data} />
          </Box>
        )}

        {isReviewable && (
          <Stack direction="row" spacing={1.5} sx={{ mt: 2 }} flexWrap="wrap" useFlexGap>
            <Button
              startIcon={<EditIcon />}
              onClick={() => setEditOpen(true)}
              disabled={busy}
            >
              Edit
            </Button>
            <Button
              startIcon={<RefreshIcon />}
              onClick={onRegenerate}
              disabled={busy}
            >
              Regenerate
            </Button>
            <Button
              variant="contained"
              startIcon={<CheckIcon />}
              onClick={onAccept}
              disabled={busy}
            >
              Accept & Continue
            </Button>
          </Stack>
        )}

        {run.status === "failed" && (
          <Stack direction="row" spacing={1.5} sx={{ mt: 2 }}>
            <Button
              startIcon={<RefreshIcon />}
              variant="contained"
              onClick={onRegenerate}
              disabled={busy}
            >
              Retry
            </Button>
          </Stack>
        )}
      </CardContent>

      <AgentEditDialog
        open={editOpen}
        agentLabel={run.agent_label}
        initialData={run.output_data}
        onClose={() => setEditOpen(false)}
        onSave={handleSaveEdit}
        saving={busy}
      />
    </Card>
  );
}

export default AgentReviewCard;
