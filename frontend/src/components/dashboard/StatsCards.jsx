import Grid from "@mui/material/Grid";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

import AssignmentIcon from "@mui/icons-material/Assignment";
import WarningIcon from "@mui/icons-material/Warning";
import FlagIcon from "@mui/icons-material/Flag";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";

const cards = [
  {
    title: "Tasks",
    key: "total_tasks",
    icon: <AssignmentIcon fontSize="large" />,
  },
  {
    title: "Risks",
    key: "total_risks",
    icon: <WarningIcon fontSize="large" />,
  },
  {
    title: "Milestones",
    key: "total_milestones",
    icon: <FlagIcon fontSize="large" />,
  },
  {
    title: "Completed",
    key: "completed_tasks",
    icon: <CheckCircleIcon fontSize="large" />,
  },
];

function StatsCards({ statistics }) {
  return (
    <Grid container spacing={3} sx={{ mb: 4 }}>
      {cards.map((card) => (
        <Grid
          item
          xs={12}
          sm={6}
          md={3}
          key={card.key}
        >
          <Paper
            elevation={4}
            sx={{
              p: 3,
              borderRadius: 3,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <div>
              <Typography
                variant="body2"
                color="text.secondary"
              >
                {card.title}
              </Typography>

              <Typography
                variant="h4"
                fontWeight="bold"
              >
                {statistics?.[card.key] ?? 0}
              </Typography>
            </div>

            {card.icon}
          </Paper>
        </Grid>
      ))}
    </Grid>
  );
}

export default StatsCards;