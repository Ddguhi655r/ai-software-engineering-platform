import {
  Card,
  CardContent,
  Typography,
  Chip,
  Stack,
} from "@mui/material";

function TasksCard({ tasks }) {
  if (!tasks?.length) return null;

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>

        <Typography
          variant="h6"
          fontWeight="bold"
          gutterBottom
        >
          Main Tasks
        </Typography>

        <Stack spacing={2}>
          {tasks.map((task, index) => (
            <Chip
              key={index}
              label={`${task.title} (${task.priority})`}
              color={
                task.priority === "High"
                  ? "error"
                  : "primary"
              }
            />
          ))}
        </Stack>

      </CardContent>
    </Card>
  );
}

export default TasksCard;