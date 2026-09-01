import { useEffect, useState } from "react";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  Stack,
  Typography,
} from "@mui/material";

function ReportDialog({
  open,
  onClose,
  onSave,
  report,
  projectId,
}) {
  const initialForm = {
    project: projectId,
    title: "",
    content: "",
  };

  const [form, setForm] = useState(initialForm);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (report) {
      setForm({
        project: report.project,
        title: report.title || "",
        content: report.content || "",
      });
    } else {
      setForm({
        ...initialForm,
        project: projectId,
      });
    }

    setErrors({});
  }, [report, projectId, open]);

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
      newErrors.title = "Report title is required.";
    }

    if (!form.content.trim()) {
      newErrors.content = "Report content is required.";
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
      maxWidth="md"
    >
      <DialogTitle>
        {report ? "Edit Report" : "Create New Report"}
      </DialogTitle>

      <DialogContent>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 2 }}
        >
          Write the report details below.
        </Typography>

        <Stack spacing={2}>
          <TextField
            label="Report Title"
            value={form.title}
            onChange={(e) =>
              handleChange("title", e.target.value)
            }
            error={!!errors.title}
            helperText={errors.title}
            fullWidth
          />

          <TextField
            label="Report Content"
            multiline
            rows={10}
            value={form.content}
            onChange={(e) =>
              handleChange("content", e.target.value)
            }
            error={!!errors.content}
            helperText={errors.content}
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
          {report ? "Update Report" : "Create Report"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default ReportDialog;