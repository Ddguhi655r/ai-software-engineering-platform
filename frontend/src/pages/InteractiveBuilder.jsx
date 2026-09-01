import { useState } from "react";

import {
  Container,
  Grid,
  TextField,
  Button,
  Stack,
  Typography,
  Chip,
  Alert,
  CircularProgress,
} from "@mui/material";
import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import RocketLaunchIcon from "@mui/icons-material/RocketLaunch";

import { AIHeader, VerificationReport, DownloadProjectButton } from "../components/ai_builder";
import { AgentTimeline, AgentReviewCard } from "../components/interactive_builder";

import * as api from "../api/interactiveProjects";

const AGENTS = ["ceo", "planner", "architecture", "filemap"];

function currentAgentName(status) {
  for (const agent of AGENTS) {
    if (status.startsWith(agent)) return agent;
  }
  return null;
}

function InteractiveBuilder() {
  const [idea, setIdea] = useState("");
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const handleCreate = async () => {
    if (!idea.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.createProject(idea);
      if (!data.success) {
        setError(data.message || "Failed to start the project.");
        return;
      }
      setProject(data.project);
    } catch (err) {
      setError(err.response?.data?.message || "Failed to reach the backend.");
    } finally {
      setLoading(false);
    }
  };

  const runAction = async (fn) => {
    setBusy(true);
    setError(null);
    try {
      const data = await fn();
      if (!data.success) {
        setError(data.message || "Something went wrong.");
        return;
      }
      setProject(data.project);
    } catch (err) {
      setError(err.response?.data?.message || "Failed to reach the backend.");
    } finally {
      setBusy(false);
    }
  };

  const handleRegenerate = (agentName) =>
    runAction(() => api.regenerateAgent(project.id, agentName));

  const handleEdit = (agentName) => (editedData) =>
    runAction(() => api.editAgent(project.id, agentName, editedData));

  const handleAccept = (agentName) =>
    runAction(() => api.acceptAgent(project.id, agentName));

  const handleGenerate = () =>
    runAction(() => api.generateProject(project.id));

  if (!project) {
    return (
      <Container maxWidth="md" sx={{ py: 4 }}>
        <AIHeader />

        <Stack spacing={2.5}>
          <TextField
            label="Describe your software idea"
            multiline
            minRows={5}
            fullWidth
            value={idea}
            onChange={(e) => setIdea(e.target.value)}
            placeholder="Example: Build a Hospital Management System using React, Django and PostgreSQL"
            disabled={loading}
          />

          <Button
            variant="contained"
            size="large"
            startIcon={loading ? <CircularProgress size={18} color="inherit" /> : <AutoAwesomeIcon />}
            onClick={handleCreate}
            disabled={loading || !idea.trim()}
          >
            {loading ? "Starting..." : "Start Interactive Build"}
          </Button>

          {error && <Alert severity="error">{error}</Alert>}
        </Stack>
      </Container>
    );
  }

  const activeAgent = currentAgentName(project.status);
  const activeRun = activeAgent ? project.latest_runs[activeAgent] : null;

  return (
    <Container maxWidth="xl" sx={{ py: 4 }}>
      <AIHeader />

      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 2 }}>
        <Typography variant="body2" color="text.secondary">
          Idea:
        </Typography>
        <Chip label={project.idea} />
      </Stack>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 3 }}>
          <AgentTimeline project={project} activeStage={activeAgent || "generate"} />
        </Grid>

        <Grid size={{ xs: 12, md: 9 }}>
          {activeAgent && activeRun && (
            <AgentReviewCard
              agentName={activeAgent}
              run={activeRun}
              busy={busy}
              onRegenerate={() => handleRegenerate(activeAgent)}
              onEdit={handleEdit(activeAgent)}
              onAccept={() => handleAccept(activeAgent)}
            />
          )}

          {project.status === "ready_to_generate" && (
            <Alert
              severity="info"
              action={
                <Button
                  variant="contained"
                  startIcon={busy ? <CircularProgress size={16} color="inherit" /> : <RocketLaunchIcon />}
                  onClick={handleGenerate}
                  disabled={busy}
                >
                  {busy ? "Generating..." : "Generate Project"}
                </Button>
              }
            >
              The File Map is accepted. Ready to generate code, scaffold, and
              verify the project - this can take a few minutes.
            </Alert>
          )}

          {(project.status === "generating") && (
            <Stack direction="row" spacing={1.5} alignItems="center" sx={{ py: 4 }}>
              <CircularProgress size={22} />
              <Typography color="text.secondary">
                Generating and verifying your project - this can take a few minutes...
              </Typography>
            </Stack>
          )}

          {(project.status === "completed" || project.status === "generation_failed") && (
            <>
              <VerificationReport
                verified={project.verified}
                log={project.verification_log}
                qualityScore={project.quality_score}
                report={project.verification_report}
              />
              <DownloadProjectButton
                workspaceId={project.workspace_id}
                projectName={project.project_data?.project_name}
                verified={project.verified}
              />
            </>
          )}
        </Grid>
      </Grid>
    </Container>
  );
}

export default InteractiveBuilder;
