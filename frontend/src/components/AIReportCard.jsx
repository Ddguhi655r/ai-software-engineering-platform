import {
  Card,
  CardContent,
  Typography,
  Button,
  CircularProgress,
} from "@mui/material";

function AIReportCard({
  report,
  loadingReport,
  generateReport,
}) {
  return (
    <Card sx={{ mt: 4, mb: 5 }}>
      <CardContent>

        <Typography variant="h5" gutterBottom>
          📄 AI Project Report
        </Typography>

        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 3 }}
        >
          Generate a complete AI report for the current project.
        </Typography>

        <Button
          variant="contained"
          color="success"
          onClick={generateReport}
          disabled={loadingReport}
        >
          {loadingReport
            ? "Generating..."
            : "Generate Report"}
        </Button>

        {loadingReport && (
          <CircularProgress
            size={28}
            sx={{ ml: 2 }}
          />
        )}

        <Typography
          sx={{
            mt: 4,
            whiteSpace: "pre-wrap",
          }}
        >
          {report ||
            "Click 'Generate Report' to create an AI-generated project report."}
        </Typography>

      </CardContent>
    </Card>
  );
}

export default AIReportCard;