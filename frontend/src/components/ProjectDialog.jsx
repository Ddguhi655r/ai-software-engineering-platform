import { useEffect, useState } from "react";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Stack,
  TextField,
  MenuItem,
} from "@mui/material";

function ProjectDialog({
  open,
  onClose,
  onSave,
  project = null,
}) {
  const [form, setForm] = useState({
    name: "",
    description: "",
    start_date: "",
    deadline: "",
    status: "Planning",
  });

  useEffect(() => {
    if (project) {
      setForm({
        name: project.name || "",
        description: project.description || "",
        start_date: project.start_date || "",
        deadline: project.deadline || "",
        status: project.status || "Planning",
      });
    } else {
      setForm({
        name: "",
        description: "",
        start_date: "",
        deadline: "",
        status: "Planning",
      });
    }
  }, [project, open]);

  const handleSave = () => {
    if (
      !form.name ||
      !form.description ||
      !form.start_date ||
      !form.deadline
    ) {
      alert("Please complete all required fields.");
      return;
    }

    onSave(form);
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      fullWidth
      maxWidth="sm"
    >
      <DialogTitle>
        {project ? "Edit Project" : "Create Project"}
      </DialogTitle>

      <DialogContent>
        <Stack spacing={2} sx={{ mt: 2 }}>
          <TextField
            label="Project Name"
            fullWidth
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
            fullWidth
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
            fullWidth
            slotProps={{
              inputLabel: {
                shrink: true,
              },
            }}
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
            fullWidth
            slotProps={{
              inputLabel: {
                shrink: true,
              },
            }}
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
            fullWidth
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
        </Stack>
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose}>
          Cancel
        </Button>

        <Button
          variant="contained"
          onClick={handleSave}
        >
          {project ? "Update" : "Create"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default ProjectDialog;