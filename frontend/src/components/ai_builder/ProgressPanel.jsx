import {
  Card,
  CardContent,
  Typography,
  LinearProgress,
  Box,
} from "@mui/material";

function stageLabel(progress) {
  if (progress >= 100) return "Project ready!";
  if (progress >= 80) return "Generating code...";
  if (progress >= 70) return "Mapping files...";
  if (progress >= 50) return "Designing architecture...";
  if (progress >= 20) return "Planning implementation...";
  if (progress > 0) return "Analyzing your idea...";
  return "Waiting for your idea...";
}

function progressColor(progress) {
  if (progress >= 100) return "success";
  if (progress >= 50) return "primary";
  return "warning";
}

function ProgressPanel({ progress = 0 }) {
  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h6" fontWeight="bold" gutterBottom>
          Project Progress
        </Typography>

        <LinearProgress
          variant="determinate"
          value={progress}
          color={progressColor(progress)}
          sx={{
            height: 10,
            borderRadius: 5,
            mb: 2,
            transition: "all 0.4s ease",
          }}
        />

        <Box display="flex" justifyContent="space-between" alignItems="center">
          <Typography variant="body2" color="text.secondary">
            {stageLabel(progress)}
          </Typography>

          <Typography fontWeight="bold">{progress}%</Typography>
        </Box>
      </CardContent>
    </Card>
  );
}

export default ProgressPanel;
