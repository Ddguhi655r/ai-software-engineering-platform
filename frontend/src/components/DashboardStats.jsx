import { Grid, Card, CardContent, Typography } from "@mui/material";

function DashboardStats({ dashboard }) {
  return (
    <Grid container spacing={3}>
      <Grid item xs={12} md={3}>
        <Card>
          <CardContent>
            <Typography variant="h6">Total Tasks</Typography>
            <Typography variant="h3">
              {dashboard.total_tasks}
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={3}>
        <Card>
          <CardContent>
            <Typography variant="h6">Completed</Typography>
            <Typography variant="h3">
              {dashboard.completed}
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={3}>
        <Card>
          <CardContent>
            <Typography variant="h6">In Progress</Typography>
            <Typography variant="h3">
              {dashboard.in_progress}
            </Typography>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={3}>
        <Card>
          <CardContent>
            <Typography variant="h6">To Do</Typography>
            <Typography variant="h3">
              {dashboard.todo}
            </Typography>
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  );
}

export default DashboardStats;