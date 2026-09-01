import { useState } from "react";

import {
  Card,
  CardContent,
  Typography,
  Divider,
  Button,
  Stack,
  CardActions,
  Chip,
  Grid,
  Box,
} from "@mui/material";

import TaskDialog from "./TaskDialog";

import {
  createTask,
  updateTask,
  deleteTask,
} from "../services/projectService";

function TaskList({
  tasks,
  projectId,
  refreshDashboard,
}) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState(null);

  const handleCreate = async (task) => {
    try {
      await createTask(task);

      setDialogOpen(false);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to create task.");
    }
  };

  const handleUpdate = async (task) => {
    try {
      await updateTask(selectedTask.id, task);

      setDialogOpen(false);
      setSelectedTask(null);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to update task.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this task?")) return;

    try {
      await deleteTask(id);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);

      if (error.response) {
        console.log(error.response.data);
        alert(JSON.stringify(error.response.data));
      } else {
        alert(error.message);
      }
    }
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case "completed":
        return "success";
      case "in progress":
        return "warning";
      case "planning":
        return "info";
      case "pending":
        return "default";
      default:
        return "default";
    }
  };

  const getPriorityColor = (priority) => {
    switch (priority?.toLowerCase()) {
      case "critical":
        return "error";
      case "high":
        return "warning";
      case "medium":
        return "primary";
      case "low":
        return "success";
      default:
        return "default";
    }
  };

  return (
    <>
      <Divider sx={{ my: 4 }} />

      <Stack
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        sx={{ mb: 3 }}
      >
        <Typography variant="h5" fontWeight="bold">
          Tasks
        </Typography>

        <Button
          variant="contained"
          onClick={() => {
            setSelectedTask(null);
            setDialogOpen(true);
          }}
        >
          New Task
        </Button>
      </Stack>

      <TaskDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
          setSelectedTask(null);
        }}
        task={selectedTask}
        projectId={projectId}
        onSave={(task) => {
          if (selectedTask) {
            handleUpdate(task);
          } else {
            handleCreate(task);
          }
        }}
      />

      {tasks.length === 0 ? (
        <Typography color="text.secondary">
          No tasks found.
        </Typography>
      ) : (
        <Grid container spacing={2}>
          {tasks.map((task) => (
            <Grid
              item
              xs={12}
              md={6}
              key={task.id}
            >
              <Card
                elevation={3}
                sx={{
                  height: "100%",
                  borderRadius: 3,
                }}
              >
                <CardContent>
                  <Typography
                    variant="h6"
                    fontWeight="bold"
                    gutterBottom
                  >
                    {task.title}
                  </Typography>

                  <Typography
                    color="text.secondary"
                    sx={{ mb: 2 }}
                  >
                    {task.description || "No description"}
                  </Typography>

                  <Box
                    display="flex"
                    gap={1}
                    flexWrap="wrap"
                    mb={2}
                  >
                    <Chip
                      label={task.status}
                      color={getStatusColor(task.status)}
                    />

                    <Chip
                      label={task.priority}
                      color={getPriorityColor(task.priority)}
                    />
                  </Box>

                  <Typography variant="body2">
                    <strong>Deadline:</strong>{" "}
                    {task.deadline || "Not set"}
                  </Typography>
                </CardContent>

                <CardActions>
                  <Button
                    color="warning"
                    onClick={() => {
                      setSelectedTask(task);
                      setDialogOpen(true);
                    }}
                  >
                    Edit
                  </Button>

                  <Button
                    color="error"
                    onClick={() => handleDelete(task.id)}
                  >
                    Delete
                  </Button>
                </CardActions>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
    </>
  );
}

export default TaskList;