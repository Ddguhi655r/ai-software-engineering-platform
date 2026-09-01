import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Container,
  Typography,
  Paper,
  Button,
  Grid,
  Stack,
  TextField,
  Card,
  CardContent,
  CardActions,
  MenuItem,
} from "@mui/material";

import {
  getProjects,
  createProject,
  updateProject,
  deleteProject,
} from "../services/projectService";

import ProjectDialog from "../components/ProjectDialog";

function Projects() {
  const navigate = useNavigate();

  const [projects, setProjects] = useState([]);

  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedProject, setSelectedProject] = useState(null);

  const [form, setForm] = useState({
    name: "",
    description: "",
    start_date: "",
    deadline: "",
    status: "Planning",
  });

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const data = await getProjects();
      setProjects(data);
    } catch (error) {
      console.error(error);
    }
  };

  const handleEdit = (project) => {
    setSelectedProject(project);
    setDialogOpen(true);
  };

  const handleUpdate = async (projectData) => {
    try {
      await updateProject(selectedProject.id, projectData);

      setDialogOpen(false);
      setSelectedProject(null);

      loadProjects();
    } catch (error) {
      console.error(error);
      alert("Failed to update project.");
    }
  };
    const handleCreate = async () => {
    try {
      if (
        !form.name ||
        !form.description ||
        !form.start_date ||
        !form.deadline
      ) {
        alert("Please complete all required fields.");
        return;
      }

      await createProject(form);

      setForm({
        name: "",
        description: "",
        start_date: "",
        deadline: "",
        status: "Planning",
      });

      loadProjects();
    } catch (error) {
      console.error(error);
      alert("Failed to create project.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this project?")) return;

    try {
      await deleteProject(id);
      loadProjects();
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <Container maxWidth="lg" sx={{ mt: 5 }}>
      <Typography
        variant="h3"
        fontWeight="bold"
        gutterBottom
      >
        Projects
      </Typography>

      <ProjectDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
          setSelectedProject(null);
        }}
        onSave={handleUpdate}
        project={selectedProject}
      />

      <Paper sx={{ p: 3, mb: 5 }}>
        <Stack spacing={2}>
          <TextField
            label="Project Name"
            value={form.name}
            onChange={(e) =>
              setForm({
                ...form,
                name: e.target.value,
              })
            }
          />

          <TextField
            label="Description"
            multiline
            rows={3}
            value={form.description}
            onChange={(e) =>
              setForm({
                ...form,
                description: e.target.value,
              })
            }
          />

          <TextField
            label="Start Date"
            type="date"
            InputLabelProps={{ shrink: true }}
            value={form.start_date}
            onChange={(e) =>
              setForm({
                ...form,
                start_date: e.target.value,
              })
            }
          />
                    <TextField
            label="Deadline"
            type="date"
            InputLabelProps={{ shrink: true }}
            value={form.deadline}
            onChange={(e) =>
              setForm({
                ...form,
                deadline: e.target.value,
              })
            }
          />

          <TextField
            select
            label="Status"
            value={form.status}
            onChange={(e) =>
              setForm({
                ...form,
                status: e.target.value,
              })
            }
          >
            <MenuItem value="Planning">Planning</MenuItem>
            <MenuItem value="Active">Active</MenuItem>
            <MenuItem value="Completed">Completed</MenuItem>
            <MenuItem value="On Hold">On Hold</MenuItem>
          </TextField>

          <Button
            variant="contained"
            onClick={handleCreate}
          >
            Create Project
          </Button>
        </Stack>
      </Paper>

      <Grid container spacing={3}>
        {projects.map((project) => (
          <Grid
            key={project.id}
            size={{ xs: 12, md: 6 }}
          >
            <Card>
              <CardContent>
                <Typography variant="h5">
                  {project.name}
                </Typography>

                <Typography
                  color="text.secondary"
                  sx={{ mb: 2 }}
                >
                  {project.description}
                </Typography>

                <Typography>
                  <strong>Status:</strong> {project.status}
                </Typography>

                <Typography>
                  <strong>Start:</strong> {project.start_date}
                </Typography>

                <Typography>
                  <strong>Deadline:</strong> {project.deadline}
                </Typography>
              </CardContent>

              <CardActions>
                <Button
                  variant="contained"
                  onClick={() =>
                    navigate(`/dashboard/${project.id}`)
                  }
                >
                  Open Dashboard
                </Button>

                <Button
                  color="warning"
                  onClick={() => handleEdit(project)}
                >
                  Edit
                </Button>
                                <Button
                  color="error"
                  onClick={() =>
                    handleDelete(project.id)
                  }
                >
                  Delete
                </Button>
              </CardActions>
            </Card>
          </Grid>
        ))}
      </Grid>
    </Container>
  );
}

export default Projects;