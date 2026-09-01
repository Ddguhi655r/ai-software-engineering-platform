import { useState } from "react";
import {
  Card,
  CardContent,
  Typography,
  Stack,
  Chip,
  Button,
  Box,
  Alert,
  CircularProgress,
  TextField,
} from "@mui/material";
import CheckIcon from "@mui/icons-material/Check";
import EditIcon from "@mui/icons-material/Edit";
import ReplayIcon from "@mui/icons-material/Replay";
import SaveIcon from "@mui/icons-material/Save";
import CloseIcon from "@mui/icons-material/Close";

import ProjectOverview from "./ProjectOverview";
import ArchitectureCard from "./ArchitectureCard";
import ModulesCard from "./ModulesCard";
import MilestonesCard from "./MilestonesCard";
import TasksCard from "./TasksCard";
import FileMapTree from "./FileMapTree";

const AGENT_LABELS = {
  ceo: "CEO Agent",
  planner: "Planner Agent",
  architecture: "Architecture Agent",
  filemap: "File Map Agent",
};

function OutputPreview({ agentName, outputData }) {
  if (!outputData) return null;

  if (agentName === "ceo") {
    return <ProjectOverview project={outputData} />;
  }

  if (agentName === "planner") {
    return (
      <>
        <ModulesCard modules={outputData.modules} />
        <MilestonesCard milestones={outputData.milestones} />
        <TasksCard tasks={outputData.tasks} />
      </>
    );
  }

  if (agentName === "architecture") {
    return <ArchitectureCard architecture={outputData} />;
  }

  if (agentName === "filemap") {
    return <FileMapTree files={outputData} />;
  }

  return null;
}

function AgentReviewCard({
  agentName,
  run,
  onAccept,
  onRegenerate,
  onSaveEdit,
  busy,
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [jsonError, setJsonError] = useState(null);

  if (!run) return null;

  const label = AGENT_LABELS[agentName] || agentName;

  const startEditing = () => {
    setDraft(JSON.stringify(run.output_data, null, 2));
    setJsonError(null);
    setEditing(true);
  };

  const saveEdit = () => {
    try {
      const parsed = JSON.parse(draft);
      setJsonError(null);
      setEditing(false);
      onSaveEdit(parsed);
    } catch {
      setJsonError("This isn't valid JSON - fix the syntax and try again.");
    }
  };

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="h6" fontWeight="bold">
            {label}
          </Typography>

          <Stack direction="row" spacing={1} alignItems="center">
            {run.duration_seconds != null && (
              <Chip size="small" label={`${run.duration_seconds.toFixed(1)}s`} variant="outlined" />
            )}
            {run.is_edited && <Chip size="small" label="Edited" color="info" variant="outlined" />}
            <Chip
              size="small"
              label={run.status}
              color={run.status === "completed" ? "success" : run.status === "failed" ? "error" : "warning"}
            />
          </Stack>
        </Stack>

        {run.status === "failed" && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {run.error_message || "This agent failed to produce a result."}
          </Alert>
        )}

        {run.status === "completed" && !editing && (
          <Box sx={{ mb: 2 }}>
            <OutputPreview agentName={agentName} outputData={run.output_data} />
          </Box>
        )}

        {editing && (
          <Box sx={{ mb: 2 }}>
            <TextField
              multiline
              fullWidth
              minRows={10}
              maxRows={24}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              sx={{ fontFamily: "monospace" }}
              error={Boolean(jsonError)}
              helperText={jsonError || "Edit the raw JSON output, then Save."}
            />
          </Box>
        )}

        <Stack direction="row" spacing={1.5} flexWrap="wrap" useFlexGap>
          {editing ? (
            <>
              <Button
                variant="contained"
                startIcon={<SaveIcon />}
                onClick={saveEdit}
                disabled={busy}
              >
                Save
              </Button>
              <Button
                variant="outlined"
                startIcon={<CloseIcon />}
                onClick={() => setEditing(false)}
                disabled={busy}
              >
                Cancel
              </Button>
            </>
          ) : (
            <>
              <Button
                variant="contained"
                color="success"
                startIcon={busy ? <CircularProgress size={16} color="inherit" /> : <CheckIcon />}
                onClick={onAccept}
                disabled={busy || run.status !== "completed"}
              >
                Accept &amp; Continue
              </Button>

              <Button
                variant="outlined"
                startIcon={<EditIcon />}
                onClick={startEditing}
                disabled={busy || run.status !== "completed"}
              >
                Edit
              </Button>

              <Button
                variant="outlined"
                startIcon={<ReplayIcon />}
                onClick={onRegenerate}
                disabled={busy}
              >
                Regenerate
              </Button>
            </>
          )}
        </Stack>
      </CardContent>
    </Card>
  );
}

export default AgentReviewCard;
