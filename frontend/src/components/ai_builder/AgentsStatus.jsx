import {
  Card,
  CardContent,
  Typography,
  Stack,
  Chip,
  Box,
} from "@mui/material";

// Thresholds match the actual progress values set by each stage in the
// backend pipeline (ai_core/agents/*.py and ai_core/codegen/code_generator.py).
const stages = [
  { name: "CEO Agent", threshold: 20 },
  { name: "Planner Agent", threshold: 50 },
  { name: "Architecture Agent", threshold: 70 },
  { name: "File Map Agent", threshold: 80 },
  { name: "Code Generation", threshold: 90 },
  { name: "Validation & Build Verification", threshold: 100 },
];

function statusFor(progress, threshold, index, thresholds) {
  const previousThreshold = index === 0 ? 0 : thresholds[index - 1];

  if (progress >= threshold) return "Completed";
  if (progress > previousThreshold) return "Running";
  return "Waiting";
}

function statusColor(status) {
  switch (status) {
    case "Completed":
      return "success";
    case "Running":
      return "warning";
    default:
      return "default";
  }
}

function AgentsStatus({ progress = 0 }) {
  const thresholds = stages.map((stage) => stage.threshold);

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography
          variant="h6"
          fontWeight="bold"
          gutterBottom
        >
          AI Agents
        </Typography>

        <Stack spacing={2}>
          {stages.map((stage, index) => {
            const status = statusFor(progress, stage.threshold, index, thresholds);

            return (
              <Box
                key={stage.name}
                display="flex"
                justifyContent="space-between"
                alignItems="center"
              >
                <Typography>{stage.name}</Typography>

                <Chip
                  label={status}
                  color={statusColor(status)}
                />
              </Box>
            );
          })}
        </Stack>
      </CardContent>
    </Card>
  );
}

export default AgentsStatus;
