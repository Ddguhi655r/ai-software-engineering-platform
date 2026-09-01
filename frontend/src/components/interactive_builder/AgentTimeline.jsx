import { Paper, Stack, Typography, Box } from "@mui/material";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import RadioButtonUncheckedIcon from "@mui/icons-material/RadioButtonUnchecked";
import ErrorIcon from "@mui/icons-material/Error";
import PendingIcon from "@mui/icons-material/Pending";

const STAGES = [
  { key: "ceo", label: "CEO Agent" },
  { key: "planner", label: "Planner Agent" },
  { key: "architecture", label: "Architecture Agent" },
  { key: "filemap", label: "File Map Agent" },
  { key: "generate", label: "Code Generation & Verification" },
  { key: "download", label: "Download" },
];

// Maps the project's current status string to how far along we are.
function stageState(stageKey, project) {
  const { status, latest_runs } = project;
  const run = latest_runs?.[stageKey];

  if (stageKey === "download") {
    return status === "completed" && project.verified ? "done" : "pending";
  }

  if (stageKey === "generate") {
    if (status === "generating") return "running";
    if (status === "completed") return project.verified ? "done" : "failed";
    if (status === "generation_failed") return "failed";
    return "pending";
  }

  if (!run) return "pending";
  if (run.status === "failed") return "failed";
  if (run.status === "running") return "running";
  if (run.is_accepted) return "done";
  return "review"; // completed but awaiting the user's decision
}

const ICONS = {
  done: <CheckCircleIcon color="success" fontSize="small" />,
  running: <PendingIcon color="warning" fontSize="small" />,
  review: <PendingIcon color="info" fontSize="small" />,
  failed: <ErrorIcon color="error" fontSize="small" />,
  pending: <RadioButtonUncheckedIcon color="disabled" fontSize="small" />,
};

function AgentTimeline({ project, activeStage, onSelectStage }) {
  return (
    <Paper variant="outlined" sx={{ p: 2, position: "sticky", top: 16 }}>
      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
        Timeline
      </Typography>

      <Stack spacing={1.5}>
        {STAGES.map((stage) => {
          const state = stageState(stage.key, project);
          const isActive = stage.key === activeStage;

          return (
            <Box
              key={stage.key}
              onClick={() => onSelectStage?.(stage.key)}
              sx={{
                display: "flex",
                alignItems: "center",
                gap: 1,
                px: 1,
                py: 0.5,
                borderRadius: 1,
                cursor: onSelectStage ? "pointer" : "default",
                bgcolor: isActive ? "action.selected" : "transparent",
                "&:hover": onSelectStage ? { bgcolor: "action.hover" } : undefined,
              }}
            >
              {ICONS[state]}
              <Typography
                variant="body2"
                fontWeight={isActive ? "bold" : "normal"}
              >
                {stage.label}
              </Typography>
            </Box>
          );
        })}
      </Stack>
    </Paper>
  );
}

export default AgentTimeline;
