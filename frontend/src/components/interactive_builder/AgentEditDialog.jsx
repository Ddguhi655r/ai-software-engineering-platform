import { useState } from "react";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  Alert,
} from "@mui/material";

function AgentEditDialog({ open, agentLabel, initialData, onClose, onSave, saving }) {
  const [text, setText] = useState(() => JSON.stringify(initialData, null, 2));
  const [error, setError] = useState(null);

  const handleSave = () => {
    try {
      const parsed = JSON.parse(text);
      setError(null);
      onSave(parsed);
    } catch {
      setError("This isn't valid JSON - check for a missing comma or bracket.");
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>Edit {agentLabel} Output</DialogTitle>

      <DialogContent>
        <TextField
          multiline
          fullWidth
          minRows={16}
          value={text}
          onChange={(e) => setText(e.target.value)}
          sx={{ mt: 1, "& textarea": { fontFamily: "monospace", fontSize: 13 } }}
        />
        {error && (
          <Alert severity="error" sx={{ mt: 2 }}>
            {error}
          </Alert>
        )}
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button variant="contained" onClick={handleSave} disabled={saving}>
          {saving ? "Saving..." : "Save Changes"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default AgentEditDialog;
