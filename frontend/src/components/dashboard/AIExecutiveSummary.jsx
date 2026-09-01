import {
  Card,
  CardContent,
  Typography,
  Box,
  Chip,
  Divider,
} from "@mui/material";
import SmartToyIcon from "@mui/icons-material/SmartToy";
import PsychologyIcon from "@mui/icons-material/Psychology";

export default function AIExecutiveSummary({ results }) {
  const pm = results?.project_manager?.data?.response;

  const summary =
    pm?.summary || "No AI executive summary available.";

  const status =
    pm?.overall_status || "Unknown";

  const priority =
    pm?.priority || "Medium";

  const health =
    pm?.health_score ?? 0;

  const getStatusColor = (value) => {
    switch ((value || "").toLowerCase()) {
      case "completed":
        return "success";

      case "on track":
        return "success";

      case "planning":
        return "info";

      case "at risk":
        return "warning";

      case "delayed":
        return "error";

      default:
        return "default";
    }
  };

  const getPriorityColor = (value) => {
    switch ((value || "").toLowerCase()) {
      case "low":
        return "success";

      case "medium":
        return "warning";

      case "high":
        return "error";

      case "critical":
        return "error";

      default:
        return "default";
    }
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
            <SmartToyIcon color="primary" />

            <Typography variant="h6" fontWeight="bold">
              AI Executive Summary
            </Typography>
          </Box>

          <PsychologyIcon color="action" />
        </Box>

        <Divider sx={{ mb: 2 }} />

        <Box display="flex" gap={1} flexWrap="wrap" mb={2}>

          <Chip
            label={`Status: ${status}`}
            color={getStatusColor(status)}
          />

          <Chip
            label={`Priority: ${priority}`}
            color={getPriorityColor(priority)}
          />

          <Chip
            label={`Health: ${health}%`}
            color="success"
          />

        </Box>

        <Typography
          variant="body1"
          sx={{
            whiteSpace: "pre-line",
            lineHeight: 1.8,
          }}
        >
          {summary}
        </Typography>

      </CardContent>
    </Card>
  );
}