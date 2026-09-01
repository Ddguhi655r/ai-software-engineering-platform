import {
  Card,
  CardContent,
  Typography,
  Box,
  LinearProgress,
  Chip,
} from "@mui/material";
import TrendingUpIcon from "@mui/icons-material/TrendingUp";

export default function ProgressChart({ dashboard }) {
  const progress = dashboard?.statistics?.completion_rate ?? 0;

  const getColor = (value) => {
    if (value >= 80) return "success";
    if (value >= 50) return "warning";
    return "error";
  };

  return (
    <Card elevation={3}>
      <CardContent>
        <Box
          display="flex"
          justifyContent="space-between"
          alignItems="center"
          mb={2}
        >
          <Box display="flex" alignItems="center" gap={1}>
            <TrendingUpIcon color="primary" />
            <Typography variant="h6" fontWeight="bold">
              Project Progress
            </Typography>
          </Box>

          <Chip
            label={`${progress.toFixed(0)}%`}
            color={getColor(progress)}
          />
        </Box>

        <LinearProgress
          variant="determinate"
          value={progress}
          color={getColor(progress)}
          sx={{
            height: 12,
            borderRadius: 10,
            mb: 2,
          }}
        />

        <Typography color="text.secondary">
          Overall completion rate based on completed project tasks.
        </Typography>
      </CardContent>
    </Card>
  );
}