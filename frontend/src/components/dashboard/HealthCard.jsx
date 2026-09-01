import {
  Card,
  CardContent,
  Typography,
  Box,
  LinearProgress,
  Chip,
} from "@mui/material";

import FavoriteIcon from "@mui/icons-material/Favorite";

export default function HealthCard({ health }) {
  const score = health?.health_score ?? 0;

  const getColor = (value) => {
    if (value >= 80) return "success";
    if (value >= 60) return "warning";
    return "error";
  };

  const getStatus = (value) => {
    if (value >= 80) return "Excellent";
    if (value >= 60) return "Good";
    if (value >= 40) return "Needs Attention";
    return "Critical";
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
            <FavoriteIcon color="error" />

            <Typography variant="h6" fontWeight="bold">
              Project Health
            </Typography>
          </Box>

          <Chip
            label={getStatus(score)}
            color={getColor(score)}
          />
        </Box>

        <Typography
          variant="h3"
          fontWeight="bold"
          mb={2}
        >
          {score}%
        </Typography>

        <LinearProgress
          variant="determinate"
          value={score}
          color={getColor(score)}
          sx={{
            height: 12,
            borderRadius: 10,
            mb: 2,
          }}
        />

        <Typography color="text.secondary">
          Health score is calculated from task completion,
          overdue work, milestones and project risks.
        </Typography>
      </CardContent>
    </Card>
  );
}