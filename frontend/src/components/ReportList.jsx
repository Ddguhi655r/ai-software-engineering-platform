import { useState } from "react";

import {
  Card,
  CardContent,
  CardActions,
  Typography,
  Divider,
  Button,
  Stack,
  Chip,
  Grid,
  Box,
} from "@mui/material";

import ReportDialog from "./ReportDialog";

import {
  createReport,
  updateReport,
  deleteReport,
} from "../services/projectService";

function ReportList({
  reports,
  projectId,
  refreshDashboard,
}) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState(null);

  const handleCreate = async (report) => {
    try {
      await createReport(report);

      setDialogOpen(false);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to create report.");
    }
  };

  const handleUpdate = async (report) => {
    try {
      await updateReport(selectedReport.id, report);

      setDialogOpen(false);
      setSelectedReport(null);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to update report.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this report?")) return;

    try {
      await deleteReport(id);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to delete report.");
    }
  };

  return (
    <>
      <Divider sx={{ my: 4 }} />

      <Stack
        direction="row"
        justifyContent="space-between"
        alignItems="center"
        sx={{ mb: 3 }}
      >
        <Typography variant="h5" fontWeight="bold">
          Reports
        </Typography>

        <Button
          variant="contained"
          onClick={() => {
            setSelectedReport(null);
            setDialogOpen(true);
          }}
        >
          New Report
        </Button>
      </Stack>

      <ReportDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
          setSelectedReport(null);
        }}
        report={selectedReport}
        projectId={projectId}
        onSave={(report) => {
          if (selectedReport) {
            handleUpdate(report);
          } else {
            handleCreate(report);
          }
        }}
      />

      {reports.length === 0 ? (
        <Typography color="text.secondary">
          No reports found.
        </Typography>
      ) : (
        <Grid container spacing={2}>
          {reports.map((report) => (
            <Grid
              item
              xs={12}
              md={6}
              key={report.id}
            >
              <Card
                elevation={3}
                sx={{
                  height: "100%",
                  borderRadius: 3,
                }}
              >
                <CardContent>
                  <Typography
                    variant="h6"
                    fontWeight="bold"
                    gutterBottom
                  >
                    {report.title}
                  </Typography>

                  <Typography
                    color="text.secondary"
                    sx={{
                      mb: 2,
                      whiteSpace: "pre-line",
                    }}
                  >
                    {report.content || "No report content."}
                  </Typography>

                  <Box
                    display="flex"
                    gap={1}
                    flexWrap="wrap"
                    mb={2}
                  >
                    <Chip
                      label="Report"
                      color="primary"
                    />
                  </Box>

                  <Typography variant="body2">
                    <strong>Created:</strong>{" "}
                    {report.created_at || "Not available"}
                  </Typography>

                  {report.author && (
                    <Typography variant="body2">
                      <strong>Author:</strong>{" "}
                      {report.author}
                    </Typography>
                  )}

                  {report.report_type && (
                    <Typography variant="body2">
                      <strong>Type:</strong>{" "}
                      {report.report_type}
                    </Typography>
                  )}
                </CardContent>

                <CardActions>
                  <Button
                    color="warning"
                    onClick={() => {
                      setSelectedReport(report);
                      setDialogOpen(true);
                    }}
                  >
                    Edit
                  </Button>

                  <Button
                    color="error"
                    onClick={() => handleDelete(report.id)}
                  >
                    Delete
                  </Button>
                </CardActions>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
    </>
  );
}

export default ReportList;