import {
  Card,
  CardContent,
  Typography,
  Chip,
  Stack,
  Divider,
} from "@mui/material";

function AIProjectManager({ data }) {

  if (!data?.success) return null;

  const result = data.data;

  return (
    <Card sx={{ mt: 4 }}>
      <CardContent>

        <Typography
          variant="h5"
          gutterBottom
        >
          🤖 AI Executive Summary
        </Typography>

        <Stack
          direction="row"
          spacing={2}
          sx={{ mb: 2 }}
        >
          <Chip
            label={`Status: ${result.overall_status}`}
            color="primary"
          />

          <Chip
            label={`Priority: ${result.priority}`}
            color="warning"
          />

          <Chip
            label={`Health: ${result.health_score}%`}
            color="success"
          />
        </Stack>

        <Divider sx={{ mb: 2 }} />

        <Typography paragraph>
          {result.summary}
        </Typography>

        <Typography variant="h6">
          Recommendations
        </Typography>

        <ul>
          {result.recommendations?.map((item, index) => (
            <li key={index}>
              {item}
            </li>
          ))}
        </ul>

      </CardContent>
    </Card>
  );
}

export default AIProjectManager;