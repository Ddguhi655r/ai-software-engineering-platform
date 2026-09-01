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

import MilestoneDialog from "./MilestoneDialog";

import {
  createMilestone,
  updateMilestone,
  deleteMilestone,
} from "../services/projectService";

function MilestoneList({
  milestones,
  projectId,
  refreshDashboard,
}) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedMilestone, setSelectedMilestone] = useState(null);

  const handleCreate = async (milestone) => {
    try {
      await createMilestone(milestone);

      setDialogOpen(false);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to create milestone.");
    }
  };

  const handleUpdate = async (milestone) => {
    try {
      await updateMilestone(selectedMilestone.id, milestone);

      setDialogOpen(false);
      setSelectedMilestone(null);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to update milestone.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this milestone?")) return;

    try {
      await deleteMilestone(id);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to delete milestone.");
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
          Milestones
        </Typography>

        <Button
          variant="contained"
          onClick={() => {
            setSelectedMilestone(null);
            setDialogOpen(true);
          }}
        >
          New Milestone
        </Button>
      </Stack>

      <MilestoneDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
          setSelectedMilestone(null);
        }}
        milestone={selectedMilestone}
        projectId={projectId}
        onSave={(milestone) => {
          if (selectedMilestone) {
            handleUpdate(milestone);
          } else {
            handleCreate(milestone);
          }
        }}
      />

      {milestones.length === 0 ? (
        <Typography color="text.secondary">
          No milestones found.
        </Typography>
      ) : (
        <Grid container spacing={2}>
          {milestones.map((milestone) => (
            <Grid
              item
              xs={12}
              md={6}
              key={milestone.id}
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
                    {milestone.title}
                  </Typography>

                  <Typography
                    color="text.secondary"
                    sx={{ mb: 2 }}
                  >
                    {milestone.description || "No description"}
                  </Typography>

                  <Box
                    display="flex"
                    gap={1}
                    flexWrap="wrap"
                    mb={2}
                  >
                    <Chip
                      label={
                        milestone.completed
                          ? "Completed"
                          : "Pending"
                      }
                      color={
                        milestone.completed
                          ? "success"
                          : "warning"
                      }
                    />
                  </Box>

                  <Typography variant="body2">
                    <strong>Due Date:</strong>{" "}
                    {milestone.deadline || "Not specified"}
                  </Typography>
                </CardContent>

                <CardActions>
                  <Button
                    color="warning"
                    onClick={() => {
                      setSelectedMilestone(milestone);
                      setDialogOpen(true);
                    }}
                  >
                    Edit
                  </Button>

                  <Button
                    color="error"
                    onClick={() => handleDelete(milestone.id)}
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

export default MilestoneList;