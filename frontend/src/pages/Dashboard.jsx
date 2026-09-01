import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import {
  Container,
  Typography,
  CircularProgress,
  Button,
  Divider,
  Paper,
  Alert,
  Snackbar,
  Skeleton,
} from "@mui/material";

import TaskList from "../components/TaskList";
import RiskList from "../components/RiskList";
import MilestoneList from "../components/MilestoneList";
import MeetingList from "../components/MeetingList";
import ReportList from "../components/ReportList";
import AIAnalysis from "../components/AIAnalysis";

import {
  DashboardHeader,
  StatsCards,
  HealthCard,
  ProgressChart,
  RiskChart,
  AIExecutiveSummary,
  AIRecommendations,
} from "../components/dashboard";

import {
  getDashboard,
  analyzeProject,
} from "../services/projectService";

function Dashboard() {
  const { projectId } = useParams();

  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);

  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState(null);

  const [snackbar, setSnackbar] = useState({
    open: false,
    message: "",
    severity: "success",
  });

  useEffect(() => {
    loadDashboard();
  }, [projectId]);

  const loadDashboard = async () => {
    try {
      setLoading(true);

      const data = await getDashboard(projectId);

      setDashboard(data);
    } catch (error) {
      console.error(error);

      setSnackbar({
        open: true,
        severity: "error",
        message: "Failed to load dashboard.",
      });
    } finally {
      setLoading(false);
    }
  };

  const runAnalysis = async () => {
    try {
      setAiLoading(true);

      const result = await analyzeProject(projectId);

      setAiResult(result);

      setSnackbar({
        open: true,
        severity: "success",
        message: "AI analysis completed successfully.",
      });
    } catch (error) {
      console.error(error);

      setSnackbar({
        open: true,
        severity: "error",
        message: "Failed to analyze project.",
      });
    } finally {
      setAiLoading(false);
    }
  };

  if (loading) {
    return (
      <Container maxWidth="xl" sx={{ mt: 4 }}>
        <Skeleton
          variant="rounded"
          height={80}
          sx={{ borderRadius: 3 }}
        />

        <Skeleton
          variant="rounded"
          height={180}
          sx={{ mt: 3, borderRadius: 3 }}
        />

        <Skeleton
          variant="rounded"
          height={250}
          sx={{ mt: 3, borderRadius: 3 }}
        />

        <Skeleton
          variant="rounded"
          height={250}
          sx={{ mt: 3, borderRadius: 3 }}
        />
      </Container>
    );
  }

  if (!dashboard) {
    return (
      <Container maxWidth="xl" sx={{ mt: 5 }}>
        <Alert severity="error">
          Failed to load dashboard.
        </Alert>
      </Container>
    );
  }

  return (
    <>
      <Container
        maxWidth="xl"
        sx={{
          mt: 4,
          mb: 5,
        }}
      >
        <DashboardHeader dashboard={dashboard} />

        <Divider sx={{ my: 3 }} />

        <StatsCards dashboard={dashboard} />

        <Divider sx={{ my: 3 }} />

        <HealthCard health={dashboard.health} />

        <Divider sx={{ my: 3 }} />

        <ProgressChart dashboard={dashboard} />

        <Divider sx={{ my: 3 }} />

        <RiskChart dashboard={dashboard} />

        <Divider sx={{ my: 4 }} />

        <TaskList
          tasks={dashboard.tasks}
          projectId={projectId}
          refreshDashboard={loadDashboard}
        />

        <Divider sx={{ my: 4 }} />

        <RiskList
          risks={dashboard.risks}
          projectId={projectId}
          refreshDashboard={loadDashboard}
        />

        <Divider sx={{ my: 4 }} />

        <MilestoneList
          milestones={dashboard.milestones}
          projectId={projectId}
          refreshDashboard={loadDashboard}
        />

        <Divider sx={{ my: 4 }} />

        <MeetingList
          meetings={dashboard.meetings}
          projectId={projectId}
          refreshDashboard={loadDashboard}
        />

        <Divider sx={{ my: 4 }} />

        <ReportList
          reports={dashboard.reports}
          projectId={projectId}
          refreshDashboard={loadDashboard}
        />

        <Paper
          elevation={3}
          sx={{
            mt: 5,
            p: 4,
            borderRadius: 3,
          }}
        >
          <Typography
            variant="h4"
            fontWeight="bold"
            gutterBottom
          >
            🤖 AI Project Analysis
          </Typography>

          <Typography
            color="text.secondary"
            sx={{ mb: 3 }}
          >
            Run all AI agents to analyze your project,
            detect risks, generate recommendations,
            and produce an executive summary.
          </Typography>

          <Button
            variant="contained"
            size="large"
            onClick={runAnalysis}
            disabled={aiLoading}
          >
            {aiLoading
              ? "Analyzing Project..."
              : "Analyze Project"}
          </Button>

          {aiLoading && (
            <Container
              sx={{
                mt: 4,
                textAlign: "center",
              }}
            >
              <CircularProgress />
            </Container>
          )}

          {aiResult && (
            <>
              <Divider sx={{ my: 4 }} />

              <AIExecutiveSummary
                results={aiResult.results}
              />

              <Divider sx={{ my: 3 }} />

              <AIRecommendations
                results={aiResult.results}
              />

              <Divider sx={{ my: 3 }} />

              <Typography
                variant="body2"
                color="text.secondary"
              >
                Successful Agents:{" "}
                {aiResult.summary.successful_agents}
                {" | "}
                Failed Agents:{" "}
                {aiResult.summary.failed_agents}
                {" | "}
                Execution Time:{" "}
                {aiResult.summary.total_execution_time}s
              </Typography>

              <Divider sx={{ my: 3 }} />

              <AIAnalysis
                results={aiResult.results}
              />
            </>
          )}
        </Paper>
      </Container>

      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={() =>
          setSnackbar((prev) => ({
            ...prev,
            open: false,
          }))
        }
        anchorOrigin={{
          vertical: "bottom",
          horizontal: "right",
        }}
      >
        <Alert
          severity={snackbar.severity}
          variant="filled"
          onClose={() =>
            setSnackbar((prev) => ({
              ...prev,
              open: false,
            }))
          }
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </>
  );
}

export default Dashboard;