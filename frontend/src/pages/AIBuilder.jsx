import { useState } from "react";

import { useLocation } from "react-router-dom";
import { Container, Grid, Fade, Grow, Alert, AlertTitle, Collapse, Box } from "@mui/material";

import {
  AIHeader,
  IdeaInput,
  ProgressPanel,
  PlanningProgress,
  AgentsStatus,
  ProjectOverview,
  ArchitectureCard,
  ModulesCard,
  MilestonesCard,
  TasksCard,
  GeneratedFilesCard,
  DownloadProjectButton,
  RunProjectPanel,
  VerificationReport,
  PlanReviewPanel,
  AssistantWidget,
  EmptyState,
} from "../components/ai_builder";

import api from "../api/api";
import { DEMO_SESSION, IS_DEMO } from "../demo/demoSession";
import DryRunPanel from "../components/ai_builder/DryRunPanel";
import GenerationProgress from "../components/ai_builder/GenerationProgress";
import ErrorExplanation from "../components/ai_builder/ErrorExplanation";

/**
 * Two-phase flow:
 *   1. Plan   -> the planning agents run, then STOP.
 *   2. Review -> the user inspects/edits the plan.
 *   3. Approve -> code generation + verification run.
 */
function AIBuilder() {
  // The public demo has no backend to talk to, so it starts already at
  // the review step with a fixed sample plan. Everything below renders
  // it through exactly the same components as live output.
  // A plan handed over from "My Projects" (the next version of a
  // delivered project) arrives in router state and opens straight at
  // the review step.
  const location = useLocation();
  const [session, setSession] = useState(
    location.state?.session || (IS_DEMO ? DEMO_SESSION : null)
  );
  const [planning, setPlanning] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [explanation, setExplanation] = useState(null);
  const [error, setError] = useState("");
  const [cancelling, setCancelling] = useState(false);

  const awaitingApproval = session?.status === "awaiting_approval";
  const demoNotice = IS_DEMO;
  const completed = session?.status === "completed" || session?.status === "failed";

  const cancelPlanning = async () => {
    // The session id only exists once the backend has created it, so
    // find the newest session for this idea. If planning hasn't reached
    // that point yet, clearing local state is the honest fallback.
    try {
      const res = await api.get("/api/ai/sessions/");
      const latest = res.data.sessions?.[0];
      if (latest) await api.post(`/api/ai/sessions/${latest.id}/cancel/`);
    } catch {
      // Best effort - the run stops at its next safe point either way.
    }
    setError("");
  };

  const handlePlanStart = () => {
    setError("");
    setPlanning(true);
    setSession(null);
  };

  const handlePlanned = (data) => {
    setPlanning(false);
    if (data?.session) setSession(data.session);
  };

  const handlePlanError = (message, detail = null) => {
    setExplanation(detail);
    setPlanning(false);
    setError(message);
  };

  const cancelRun = async () => {
    if (!session?.id || cancelling) return;
    setCancelling(true);
    try {
      await api.post(`/api/ai/sessions/${session.id}/cancel/`);
    } catch {
      // Best effort: the run stops at its next safe point, and the
      // request failing shouldn't leave the button stuck.
    } finally {
      setCancelling(false);
    }
  };

  const saveEdits = async (patch) => {
    setError("");
    try {
      const res = await api.patch(`/api/ai/sessions/${session.id}/`, patch);
      setSession(res.data.session);
    } catch (err) {
      setExplanation(err.response?.data?.explanation || null);
      setError(err.response?.data?.message || "Could not save your changes.");
    }
  };

  // Distinguishes "the run failed" from "this browser lost the
  // connection to a run that is still going".
  const isStillGenerating = async (sessionId) => {
    try {
      const res = await api.get(`/api/ai/sessions/${sessionId}/`);
      return res.data?.session?.status === "generating";
    } catch {
      return false;
    }
  };

  const approve = async () => {
    setError("");
    setGenerating(true);
    try {
      const res = await api.post(`/api/ai/sessions/${session.id}/approve/`);
      setSession(res.data.session);

      // This endpoint answers 200 whether generation worked or not, so
      // a failure has to be read from the body. Without this the run
      // ended silently and the page looked as though nothing happened.
      if (res.data?.success === false) {
        setExplanation(res.data.explanation || null);
        setError(res.data.message || "Generation failed.");
      }
    } catch (err) {
      // Losing the connection is not the same as losing the run.
      // Generation holds one request open for many minutes, and a real
      // session showed the browser giving up while the server carried
      // on generating - the page announced failure over a run that was
      // still working. So ask the server what actually happened before
      // saying anything.
      const stillRunning = await isStillGenerating(session.id);

      if (stillRunning) {
        setError("");
        setExplanation(null);
        // Leave the progress panel up; it polls the same session and
        // will show the result when it finishes.
        return;
      }

      setExplanation(err.response?.data?.explanation || null);
      setError(err.response?.data?.message || "Generation failed.");
    } finally {
      setGenerating(false);
    }
  };

  const reject = async () => {
    setError("");
    try {
      await api.post(`/api/ai/sessions/${session.id}/reject/`);
    } catch {
      // Discarding is best-effort; clearing local state is what matters.
    }
    setSession(null);
  };

  // "xl" is 1536px. At that width a form-led page has nothing holding it
  // together - the eye travels the whole monitor between the headline and
  // the field under it. "lg" keeps the column at a size the content
  // actually fills, and the gutters grow with the viewport instead of
  // staying at a fixed 16px.
  return (
    <Container
      maxWidth="lg"
      sx={{
        py: { xs: 3, sm: 5, md: 7 },
        px: { xs: 2, sm: 3, md: 4 },
      }}
    >
      <AIHeader />

      {!session && (
        <IdeaInput
          onStart={handlePlanStart}
          onPlanned={handlePlanned}
          onError={handlePlanError}
        />
      )}

      <Collapse in={Boolean(error)}>
        <ErrorExplanation
          message={error}
          explanation={explanation}
          onClose={() => {
            setError("");
            setExplanation(null);
          }}
        />
      </Collapse>

      {planning && (
        <Fade in>
          <div>
            <PlanningProgress onCancel={cancelPlanning} />
          </div>
        </Fade>
      )}

      {!planning && !session && (
        <Fade in>
          <div>
            <EmptyState />
          </div>
        </Fade>
      )}

      {demoNotice && (
        <Alert severity="info" sx={{ mb: 3 }}>
          <AlertTitle>{t("demoTitle")}</AlertTitle>
          {t("demoBody")}
        </Alert>
      )}

      {awaitingApproval && (
        <Grow in>
          <div>
            <PlanReviewPanel
              demo={IS_DEMO}
              session={session}
              onSave={saveEdits}
              onApprove={approve}
              onReject={reject}
              busy={generating}
              onCancel={generating ? cancelRun : undefined}
            />
          </div>
        </Grow>
      )}

      {completed && (
        <>
          <VerificationReport
            verified={session.verified}
            log={session.logs}
            qualityScore={session.quality_score}
            report={session.verification_report}
          />

          <RunProjectPanel
            workspaceId={session.workspace_id}
            verified={session.verified}
          />

          <DownloadProjectButton
            workspaceId={session.workspace_id}
            projectName={session.project?.project_name}
            verified={session.verified}
          />

          <Grid container spacing={3}>
            <Grid size={{ xs: 12, md: 8 }}>
              <Grow in timeout={400}>
                <div>
                  <ProjectOverview project={session.project} />
                  <ArchitectureCard architecture={session.architecture} />
                  <ModulesCard modules={session.plan?.modules} />
                  <MilestonesCard milestones={session.plan?.milestones} />
                  <TasksCard tasks={session.plan?.tasks} />
                </div>
              </Grow>
            </Grid>
          </Grid>
        </>
      )}

      <AssistantWidget />
    </Container>
  );
}

export default AIBuilder;
