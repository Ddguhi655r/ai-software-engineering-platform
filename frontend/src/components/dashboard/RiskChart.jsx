import {
  Card,
  CardContent,
  Typography,
  Box,
  LinearProgress,
  Chip,
} from "@mui/material";
import WarningAmberIcon from "@mui/icons-material/WarningAmber";

export default function RiskChart({ dashboard }) {
  const totalRisks = dashboard?.statistics?.total_risks ?? 0;
  const highRisks = dashboard?.statistics?.high_risks ?? 0;

  const percentage =
    totalRisks === 0 ? 0 : (highRisks / totalRisks) * 100;

  const getColor = (value) => {
    if (value <= 30) return "success";
    if (value <= 60) return "warning";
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
            <WarningAmberIcon color="error" />
            <Typography variant="h6" fontWeight="bold">
              Risk Overview
            </Typography>
          </Box>

          <Chip
            label={`${highRisks}/${totalRisks}`}
            color={getColor(percentage)}
          />
        </Box>

        <LinearProgress
          variant="determinate"
          value={percentage}
          color={getColor(percentage)}
          sx={{
            height: 12,
            borderRadius: 10,
            mb: 2,
          }}
        />

        <Typography color="text.secondary">
          High-risk items compared with all identified project risks.
        </Typography>

        <Box
          display="flex"
          justifyContent="space-between"
          mt={2}
        >
          <Typography variant="body2">
            High Risks: <strong>{highRisks}</strong>
          </Typography>

          <Typography variant="body2">
            Total Risks: <strong>{totalRisks}</strong>
          </Typography>
        </Box>
      </CardContent>
    </Card>
  );
}
