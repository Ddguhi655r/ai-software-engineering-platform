import {
  Card,
  CardContent,
  Grid,
  Typography,
} from "@mui/material";

function ProjectOverview({ project }) {
  if (!project) return null;

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography
          variant="h6"
          fontWeight="bold"
          gutterBottom
        >
          Project Overview
        </Typography>

        <Grid container spacing={2}>

          <Grid size={{ xs: 12, md: 6 }}>
            <Typography color="text.secondary">
              Project Name
            </Typography>

            <Typography fontWeight="bold">
              {project.project_name}
            </Typography>
          </Grid>

          <Grid size={{ xs: 12, md: 6 }}>
            <Typography color="text.secondary">
              Project Type
            </Typography>

            <Typography fontWeight="bold">
              {project.project_type}
            </Typography>
          </Grid>

          <Grid size={{ xs: 12, md: 4 }}>
            <Typography color="text.secondary">
              Frontend
            </Typography>

            <Typography fontWeight="bold">
              {project.frontend?.framework}
            </Typography>
          </Grid>

          <Grid size={{ xs: 12, md: 4 }}>
            <Typography color="text.secondary">
              Backend
            </Typography>

            <Typography fontWeight="bold">
              {project.backend?.framework}
            </Typography>
          </Grid>

          <Grid size={{ xs: 12, md: 4 }}>
            <Typography color="text.secondary">
              Database
            </Typography>

            <Typography fontWeight="bold">
              {project.database?.system}
            </Typography>
          </Grid>

        </Grid>
      </CardContent>
    </Card>
  );
}

export default ProjectOverview;