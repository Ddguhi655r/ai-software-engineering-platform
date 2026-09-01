import { Grid, Card, CardContent, Typography, Box } from "@mui/material";

import AssignmentIcon from "@mui/icons-material/Assignment";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import FlagIcon from "@mui/icons-material/Flag";

export default function StatsCards({ dashboard }) {
  const stats = dashboard?.statistics || {};

  const cards = [
    {
      title: "Total Tasks",
      value: stats.total_tasks ?? 0,
      icon: <AssignmentIcon color="primary" fontSize="large" />,
    },
    {
      title: "Completed",
      value: stats.completed_tasks ?? 0,
      icon: <CheckCircleIcon color="success" fontSize="large" />,
    },
    {
      title: "Risks",
      value: stats.total_risks ?? 0,
      icon: <WarningAmberIcon color="warning" fontSize="large" />,
    },
    {
      title: "Milestones",
      value: stats.total_milestones ?? 0,
      icon: <FlagIcon color="secondary" fontSize="large" />,
    },
  ];

  return (
    <Grid container spacing={3}>
      {cards.map((card) => (
        <Grid
          item
          xs={12}
          sm={6}
          md={3}
          key={card.title}
        >
          <Card
            elevation={3}
            sx={{
              borderRadius: 3,
              transition: "0.3s",
              "&:hover": {
                transform: "translateY(-4px)",
              },
            }}
          >
            <CardContent>
              <Box
                display="flex"
                justifyContent="space-between"
                alignItems="center"
              >
                <Box>
                  <Typography
                    variant="body2"
                    color="text.secondary"
                  >
                    {card.title}
                  </Typography>

                  <Typography
                    variant="h4"
                    fontWeight="bold"
                    sx={{ mt: 1 }}
                  >
                    {card.value}
                  </Typography>
                </Box>

                {card.icon}
              </Box>
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
}