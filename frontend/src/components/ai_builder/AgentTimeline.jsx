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

function stageState(stageKey, project) {
  if (!project) return "pending";

  const run = project.latest_runs?.[stageKey];

  if (stageKey === "generate") {
    if (project.status === "generating") return "running";
    if (project.status === "completed") return project.verified ? "done" : "failed";
    if (project.status === "generation_failed") return "failed";
    return "pending";
  }

  if (stageKey === "download") {
    return project.status === "completed" && project.verified ? "done" : "pending";
  }

  if (!run) return "pending";
  if (run.status === "failed") return "failed";
  if (run.is_accepted) return "done";
  if (project.status === `${stageKey}_review`) return "review";
  return "running";
}

function StageIcon({ state }) {
  switch (state) {
    case "done":
      return <CheckCircleIcon color="success" fontSize="small" />;
    case "failed":
      return <ErrorIcon color="error" fontSize="small" />;
    case "running":
      return <PendingIcon color="warning" fontSize="small" />;
    case "review":
      return <PendingIcon color="info" fontSize="small" />;
    default:
      return <RadioButtonUncheckedIcon color="disabled" fontSize="small" />;
  }
}

function AgentTimeline({ project, activeStage, onSelectStage }) {
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="subtitle2" color="text.secondary" gutterBottom>
        Pipeline
      </Typography>

      <Stack spacing={1.5}>
        {STAGES.map((stage) => {
          const state = stageState(stage.key, project);
          const isActive = stage.key === activeStage;

          return (
            <Box
              key={stage.key}
              onClick={() => onSelectStage && onSelectStage(stage.key)}
              sx={{
                display: "flex",
                alignItems: "center",
                gap: 1,
                cursor: onSelectStage ? "pointer" : "default",
                px: 1,
                py: 0.5,
                borderRadius: 1,
                bgcolor: isActive ? "action.selected" : "transparent",
              }}
            >
              <StageIcon state={state} />
              <Typography
                variant="body2"
                fontWeight={isActive ? "bold" : "normal"}
                color={state === "pending" ? "text.disabled" : "text.primary"}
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
