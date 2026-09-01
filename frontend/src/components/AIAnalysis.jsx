import {
  Card,
  CardContent,
  Typography,
  Grid,
  Chip,
  Divider,
} from "@mui/material";

function renderList(items) {
  if (!items || items.length === 0) {
    return (
      <Typography color="text.secondary">
        No data available
      </Typography>
    );
  }

  return (
    <ul>
      {items.map((item, index) => (
        <li key={index}>
          {typeof item === "string"
            ? item
            : item.text ||
              item.task ||
              item.title ||
              JSON.stringify(item)}
        </li>
      ))}
    </ul>
  );
}

function AIAnalysis({ results }) {
  if (!results) return null;

  const pm = results.project_manager?.data?.response;
  const planning = results.planning?.data?.response?.plan;
  const tasks = results.tasks?.data?.response;
  const risks = results.risks?.data?.response;
  const meeting = results.meetings?.data?.response?.meeting;
  const report = results.reports?.data?.response?.report;

  return (
    <Grid container spacing={3} sx={{ mt: 2 }}>

      {pm && (
        <Grid item xs={12}>
          <Card>
            <CardContent>

              <Typography variant="h5" gutterBottom>
                🤖 Executive Summary
              </Typography>

              <Chip
                label={pm.overall_status}
                color="primary"
                sx={{ mr: 1 }}
              />

              <Chip
                label={pm.priority}
                color="warning"
                sx={{ mr: 1 }}
              />

              <Chip
                label={`Health ${pm.health_score}%`}
                color="success"
              />

              <Divider sx={{ my: 2 }} />

              <Typography paragraph>
                {pm.summary}
              </Typography>

              <Typography variant="h6">
                Recommendations
              </Typography>

              {renderList(pm.recommendations)}

            </CardContent>
          </Card>
        </Grid>
      )}

      {planning && (
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>

              <Typography variant="h5">
                📅 Project Plan
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Typography variant="h6">
                Objectives
              </Typography>

              {renderList(planning.objectives)}

              <Typography variant="h6">
                Phases
              </Typography>

              {renderList(planning.phases)}

              <Typography variant="h6">
                Resources
              </Typography>

              {renderList(planning.resources)}

              <Typography variant="h6">
                Recommendations
              </Typography>

              {renderList(planning.recommendations)}

            </CardContent>
          </Card>
        </Grid>
      )}

      {tasks && (
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>

              <Typography variant="h5">
                ✅ Tasks
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Typography>
                Progress: {tasks.progress?.completion_rate ?? 0}%
              </Typography>

              <Typography variant="h6" sx={{ mt: 2 }}>
                High Priority Tasks
              </Typography>

              {renderList(tasks.high_priority_tasks)}

              <Typography variant="h6" sx={{ mt: 2 }}>
                Next Tasks
              </Typography>

              {renderList(tasks.next_tasks)}

              <Typography variant="h6" sx={{ mt: 2 }}>
                Recommendations
              </Typography>

              {renderList(tasks.recommendations)}

            </CardContent>
          </Card>
        </Grid>
      )}

      {risks && (
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>

              <Typography variant="h5">
                ⚠ Risk Analysis
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Typography>
                Risk Level: {risks.overall_risk_level}
              </Typography>

              <Typography variant="h6" sx={{ mt: 2 }}>
                High Risks
              </Typography>

              {renderList(risks.high_risks)}

              <Typography variant="h6" sx={{ mt: 2 }}>
                Mitigation Plan
              </Typography>

              {renderList(risks.mitigation_plan)}

              <Typography variant="h6" sx={{ mt: 2 }}>
                Recommendations
              </Typography>

              {renderList(risks.recommendations)}

            </CardContent>
          </Card>
        </Grid>
      )}

      {meeting && (
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>

              <Typography variant="h5">
                👥 Meeting
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Typography variant="h6">
                {meeting.title}
              </Typography>

              <Typography paragraph>
                {meeting.objective}
              </Typography>

              <Typography variant="h6">
                Agenda
              </Typography>

              {renderList(meeting.agenda)}

              <Typography variant="h6">
                Next Actions
              </Typography>

              {renderList(meeting.next_actions)}

            </CardContent>
          </Card>
        </Grid>
      )}

      {report && (
        <Grid item xs={12}>
          <Card>
            <CardContent>

              <Typography variant="h5">
                📄 Project Report
              </Typography>

              <Divider sx={{ my: 2 }} />

              <Typography>
                Status: {report.overall_status}
              </Typography>

              <Typography>
                Health: {report.health_score}%
              </Typography>

              <Typography>
                Progress: {report.progress_percentage}%
              </Typography>

              <Typography paragraph sx={{ mt: 2 }}>
                {report.summary}
              </Typography>

              <Typography variant="h6">
                Recommendations
              </Typography>

              {renderList(report.recommendations)}

              <Typography variant="h6" sx={{ mt: 2 }}>
                Next Actions
              </Typography>

              {renderList(report.next_actions)}

            </CardContent>
          </Card>
        </Grid>
      )}

    </Grid>
  );
}

export default AIAnalysis;