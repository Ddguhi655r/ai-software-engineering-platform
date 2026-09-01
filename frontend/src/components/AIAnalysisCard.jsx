import {
  Card,
  CardContent,
  Typography,
  Button,
} from "@mui/material";

function AIAnalysisCard({
  analysis,
  loadingAI,
  generateAnalysis,
}) {
  return (
    <Card sx={{ mb: 5 }}>
      <CardContent>
        <Typography variant="h5" gutterBottom>
          AI Project Analysis
        </Typography>

        <Button
          variant="contained"
          onClick={generateAnalysis}
          disabled={loadingAI}
          sx={{ mb: 3 }}
        >
          {loadingAI ? "Generating..." : "Generate AI Analysis"}
        </Button>

        <Typography sx={{ whiteSpace: "pre-wrap" }}>
          {analysis || "Press the button to generate AI analysis."}
        </Typography>
      </CardContent>
    </Card>
  );
}

export default AIAnalysisCard;