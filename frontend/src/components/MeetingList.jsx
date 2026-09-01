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

import MeetingDialog from "./MeetingDialog";

import {
  createMeeting,
  updateMeeting,
  deleteMeeting,
} from "../services/projectService";

function MeetingList({
  meetings,
  projectId,
  refreshDashboard,
}) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedMeeting, setSelectedMeeting] = useState(null);

  const handleCreate = async (meeting) => {
    try {
      await createMeeting(meeting);

      setDialogOpen(false);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to create meeting.");
    }
  };

  const handleUpdate = async (meeting) => {
    try {
      await updateMeeting(selectedMeeting.id, meeting);

      setDialogOpen(false);
      setSelectedMeeting(null);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to update meeting.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this meeting?")) return;

    try {
      await deleteMeeting(id);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to delete meeting.");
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
          Meetings
        </Typography>

        <Button
          variant="contained"
          onClick={() => {
            setSelectedMeeting(null);
            setDialogOpen(true);
          }}
        >
          New Meeting
        </Button>
      </Stack>

      <MeetingDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
          setSelectedMeeting(null);
        }}
        meeting={selectedMeeting}
        projectId={projectId}
        onSave={(meeting) => {
          if (selectedMeeting) {
            handleUpdate(meeting);
          } else {
            handleCreate(meeting);
          }
        }}
      />

      {meetings.length === 0 ? (
        <Typography color="text.secondary">
          No meetings found.
        </Typography>
      ) : (
        <Grid container spacing={2}>
          {meetings.map((meeting) => (
            <Grid
              item
              xs={12}
              md={6}
              key={meeting.id}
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
                    {meeting.title}
                  </Typography>

                  <Typography
                    color="text.secondary"
                    sx={{ mb: 2 }}
                  >
                    {meeting.notes || "No meeting notes."}
                  </Typography>

                  <Box
                    display="flex"
                    gap={1}
                    flexWrap="wrap"
                    mb={2}
                  >
                    <Chip
                      label="Meeting"
                      color="primary"
                    />
                  </Box>

                  <Typography variant="body2">
                    <strong>Date:</strong>{" "}
                    {meeting.meeting_date || "Not specified"}
                  </Typography>

                  {meeting.location && (
                    <Typography variant="body2">
                      <strong>Location:</strong>{" "}
                      {meeting.location}
                    </Typography>
                  )}

                  {meeting.organizer && (
                    <Typography variant="body2">
                      <strong>Organizer:</strong>{" "}
                      {meeting.organizer}
                    </Typography>
                  )}
                </CardContent>

                <CardActions>
                  <Button
                    color="warning"
                    onClick={() => {
                      setSelectedMeeting(meeting);
                      setDialogOpen(true);
                    }}
                  >
                    Edit
                  </Button>

                  <Button
                    color="error"
                    onClick={() => handleDelete(meeting.id)}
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

export default MeetingList;