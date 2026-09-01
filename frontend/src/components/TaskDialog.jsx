import { useEffect, useState } from "react";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  MenuItem,
  Stack,
  Typography,
} from "@mui/material";

function TaskDialog({
  open,
  onClose,
  onSave,
  task,
  projectId,
}) {
  const initialForm = {
    project: projectId,
    title: "",
    description: "",
    status: "To Do",
    priority: "Medium",
    deadline: "",
    assigned_to: null,
  };

  const [form, setForm] = useState(initialForm);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (task) {
      setForm({
        project: task.project,
        title: task.title || "",
        description: task.description || "",
        status: task.status || "To Do",
        priority: task.priority || "Medium",
        deadline: task.deadline || "",
        assigned_to: task.assigned_to || null,
      });
    } else {
      setForm({
        ...initialForm,
        project: projectId,
      });
    }

    setErrors({});
  }, [task, projectId, open]);

  const handleChange = (field, value) => {
    setForm((prev) => ({
      ...prev,
      [field]: value,
    }));

    if (errors[field]) {
      setErrors((prev) => ({
        ...prev,
        [field]: "",
      }));
    }
  };

  const validate = () => {
    const newErrors = {};

    if (!form.title.trim()) {
      newErrors.title = "Task title is required.";
    }

    if (!form.deadline) {
      newErrors.deadline = "Deadline is required.";
    }

    setErrors(newErrors);

    return Object.keys(newErrors).length === 0;
  };

  const handleSave = () => {
    if (!validate()) return;

    onSave({
      ...form,
      assigned_to: null,
    });
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="sm"
    >
      <DialogTitle>
        {task ? "Edit Task" : "Create New Task"}
      </DialogTitle>

      <DialogContent>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 2 }}
        >
          Enter the task information below.
        </Typography>

        <Stack spacing={2}>
          <TextField
            label="Task Title"
            value={form.title}
            onChange={(e) =>
              handleChange("title", e.target.value)
            }
            error={!!errors.title}
            helperText={errors.title}
            fullWidth
          />

          <TextField
            label="Description"
            multiline
            rows={4}
            value={form.description}
            onChange={(e) =>
              handleChange("description", e.target.value)
            }
            fullWidth
          />

          <TextField
            select
            label="Status"
            value={form.status}
            onChange={(e) =>
              handleChange("status", e.target.value)
            }
            fullWidth
          >
            <MenuItem value="To Do">To Do</MenuItem>
            <MenuItem value="In Progress">
              In Progress
            </MenuItem>
            <MenuItem value="Completed">
              Completed
            </MenuItem>
          </TextField>

          <TextField
            select
            label="Priority"
            value={form.priority}
            onChange={(e) =>
              handleChange("priority", e.target.value)
            }
            fullWidth
          >
            <MenuItem value="Low">Low</MenuItem>
            <MenuItem value="Medium">Medium</MenuItem>
            <MenuItem value="High">High</MenuItem>
          </TextField>

          <TextField
            label="Deadline"
            type="date"
            value={form.deadline}
            onChange={(e) =>
              handleChange("deadline", e.target.value)
            }
            error={!!errors.deadline}
            helperText={errors.deadline}
            InputLabelProps={{
              shrink: true,
            }}
            fullWidth
          />
        </Stack>
      </DialogContent>

      <DialogActions sx={{ p: 2 }}>
        <Button
          color="inherit"
          onClick={onClose}
        >
          Cancel
        </Button>

        <Button
          variant="contained"
          onClick={handleSave}
        >
          {task ? "Update Task" : "Create Task"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default TaskDialog;