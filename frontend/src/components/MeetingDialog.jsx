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

function MeetingDialog({
  open,
  onClose,
  onSave,
  meeting,
  projectId,
}) {
  const initialForm = {
    project: projectId,
    title: "",
    meeting_date: "",
    notes: "",
  };

  const [form, setForm] = useState(initialForm);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (meeting) {
      setForm({
        project: meeting.project,
        title: meeting.title || "",
        meeting_date: meeting.meeting_date || "",
        notes: meeting.notes || "",
      });
    } else {
      setForm({
        ...initialForm,
        project: projectId,
      });
    }

    setErrors({});
  }, [meeting, projectId, open]);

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
      newErrors.title = "Meeting title is required.";
    }

    if (!form.meeting_date) {
      newErrors.meeting_date = "Meeting date is required.";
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
        {meeting ? "Edit Meeting" : "Create New Meeting"}
      </DialogTitle>

      <DialogContent>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mb: 2 }}
        >
          Enter the meeting details below.
        </Typography>

        <Stack spacing={2}>
          <TextField
            label="Meeting Title"
            value={form.title}
            onChange={(e) =>
              handleChange("title", e.target.value)
            }
            error={!!errors.title}
            helperText={errors.title}
            fullWidth
          />

          <TextField
            label="Meeting Date"
            type="datetime-local"
            value={form.meeting_date}
            onChange={(e) =>
              handleChange("meeting_date", e.target.value)
            }
            error={!!errors.meeting_date}
            helperText={errors.meeting_date}
            InputLabelProps={{
              shrink: true,
            }}
            fullWidth
          />

          <TextField
            label="Meeting Notes"
            multiline
            rows={5}
            value={form.notes}
            onChange={(e) =>
              handleChange("notes", e.target.value)
            }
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
          {meeting ? "Update Meeting" : "Create Meeting"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default MeetingDialog;