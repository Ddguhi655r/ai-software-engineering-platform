import { useEffect, useState } from "react";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  Checkbox,
  FormControlLabel,
  Stack,
  Typography,
} from "@mui/material";

function MilestoneDialog({
  open,
  onClose,
  onSave,
  milestone,
  projectId,
}) {
  const initialForm = {
    project: projectId,
    title: "",
    description: "",
    deadline: "",
    completed: false,
  };

  const [form, setForm] = useState(initialForm);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (milestone) {
      setForm({
        project: milestone.project,
        title: milestone.title || "",
        description: milestone.description || "",
        deadline: milestone.deadline || "",
        completed: milestone.completed || false,
      });
    } else {
      setForm({
        ...initialForm,
        project: projectId,
      });
    }

    setErrors({});
  }, [milestone, projectId, open]);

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
      newErrors.title = "Milestone title is required.";
    }

    if (!form.deadline) {
      newErrors.deadline = "Deadline is required.";
    }

    setErrors(newErrors);

    return Object.keys(newErrors).length === 0;
  };

  const handleSave = () => {
    if (!validate()) return;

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
        {milestone ? "Edit Milestone" : "Create New Milestone"}
      </DialogTitle>

      <DialogContent>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 2 }}
        >
          Enter the milestone information below.
        </Typography>

        <Stack spacing={2}>
          <TextField
            label="Milestone Title"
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

          <FormControlLabel
            control={
              <Checkbox
                checked={form.completed}
                onChange={(e) =>
                  handleChange("completed", e.target.checked)
                }
              />
            }
            label="Completed"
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
          {milestone ? "Update Milestone" : "Create Milestone"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default MilestoneDialog;