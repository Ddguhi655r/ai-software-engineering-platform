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

function RiskDialog({
  open,
  onClose,
  onSave,
  risk,
  projectId,
}) {
  const initialForm = {
    project: projectId,
    title: "",
    description: "",
    risk_level: "Medium",
    solution: "",
  };

  const [form, setForm] = useState(initialForm);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (risk) {
      setForm({
        project: risk.project,
        title: risk.title || "",
        description: risk.description || "",
        risk_level: risk.risk_level || "Medium",
        solution: risk.solution || "",
      });
    } else {
      setForm({
        ...initialForm,
        project: projectId,
      });
    }

    setErrors({});
  }, [risk, projectId, open]);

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
      newErrors.title = "Risk title is required.";
    }

    if (!form.solution.trim()) {
      newErrors.solution = "Solution is required.";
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
        {risk ? "Edit Risk" : "Create New Risk"}
      </DialogTitle>

      <DialogContent>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 2 }}
        >
          Enter the risk information below.
        </Typography>

        <Stack spacing={2}>
          <TextField
            label="Risk Title"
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
            label="Risk Level"
            value={form.risk_level}
            onChange={(e) =>
              handleChange("risk_level", e.target.value)
            }
            fullWidth
          >
            <MenuItem value="Low">Low</MenuItem>
            <MenuItem value="Medium">Medium</MenuItem>
            <MenuItem value="High">High</MenuItem>
            <MenuItem value="Critical">Critical</MenuItem>
          </TextField>

          <TextField
            label="Suggested Solution"
            multiline
            rows={4}
            value={form.solution}
            onChange={(e) =>
              handleChange("solution", e.target.value)
            }
            error={!!errors.solution}
            helperText={errors.solution}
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
          {risk ? "Update Risk" : "Create Risk"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default RiskDialog;