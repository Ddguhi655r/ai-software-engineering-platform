import {
  Dialog,
  DialogTitle,
  DialogContent,
  IconButton,
  Table,
  TableHead,
  TableBody,
  TableRow,
  TableCell,
  Chip,
  Typography,
} from "@mui/material";
import CloseIcon from "@mui/icons-material/Close";

const AGENT_LABELS = {
  ceo: "CEO Agent",
  planner: "Planner Agent",
  architecture: "Architecture Agent",
  filemap: "File Map Agent",
};

const STATUS_COLORS = {
  completed: "success",
  failed: "error",
  running: "warning",
};

function AgentHistoryPanel({ open, onClose, runs = [] }) {
  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle sx={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        Agent Run History
        <IconButton onClick={onClose}>
          <CloseIcon />
        </IconButton>
      </DialogTitle>

      <DialogContent dividers>
        {runs.length === 0 ? (
          <Typography color="text.secondary">No runs yet.</Typography>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Agent</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Duration</TableCell>
                <TableCell>Accepted</TableCell>
                <TableCell>Edited</TableCell>
                <TableCell>Started</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {runs.map((run) => (
                <TableRow key={run.id}>
                  <TableCell>{AGENT_LABELS[run.agent_name] || run.agent_name}</TableCell>
                  <TableCell>
                    <Chip
                      size="small"
                      label={run.status}
                      color={STATUS_COLORS[run.status] || "default"}
                    />
                  </TableCell>
                  <TableCell>
                    {run.duration_seconds != null ? `${run.duration_seconds.toFixed(1)}s` : "-"}
                  </TableCell>
                  <TableCell>{run.is_accepted ? "✓" : ""}</TableCell>
                  <TableCell>{run.is_edited ? "✓" : ""}</TableCell>
                  <TableCell>{new Date(run.started_at).toLocaleString()}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </DialogContent>
    </Dialog>
  );
}

export default AgentHistoryPanel;
