import { Card, CardContent, Typography, Button } from "@mui/material";

function AITaskCard({
  taskAnalysis,
  loadingTasks,
  generateTaskSuggestions,
}) {
  return (
    <Card sx={{ mb: 5 }}>
      <CardContent>
        <Typography variant="h5" gutterBottom>
          🎯 AI Task Suggestions
        </Typography>

        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 3 }}
        >
          Analyze all project tasks and receive intelligent recommendations.
        </Typography>

        <Button
          variant="contained"
          color="primary"
          onClick={generateTaskSuggestions}
          disabled={loadingTasks}
          sx={{ mb: 3 }}
        >
          {loadingTasks
            ? "Generating..."
            : "Generate Task Suggestions"}
        </Button>

        <Typography sx={{ whiteSpace: "pre-wrap" }}>
          {taskAnalysis ||
            "Press the button to generate AI task suggestions."}
        </Typography>
      </CardContent>
    </Card>
  );
}

export default AITaskCard;