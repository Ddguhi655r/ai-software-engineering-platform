import { useState } from "react";

import {
  Card,
  CardContent,
  Typography,
  Divider,
  Button,
  Stack,
  CardActions,
  Chip,
  Grid,
  Box,
} from "@mui/material";

import RiskDialog from "./RiskDialog";

import {
  createRisk,
  updateRisk,
  deleteRisk,
} from "../services/projectService";

function RiskList({
  risks,
  projectId,
  refreshDashboard,
}) {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selectedRisk, setSelectedRisk] = useState(null);

  const handleCreate = async (risk) => {
    try {
      await createRisk(risk);

      setDialogOpen(false);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to create risk.");
    }
  };

  const handleUpdate = async (risk) => {
    try {
      await updateRisk(selectedRisk.id, risk);

      setDialogOpen(false);
      setSelectedRisk(null);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to update risk.");
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this risk?")) return;

    try {
      await deleteRisk(id);

      if (refreshDashboard) {
        refreshDashboard();
      }
    } catch (error) {
      console.error(error);
      alert("Failed to delete risk.");
    }
  };

  const getRiskColor = (level) => {
    switch (level?.toLowerCase()) {
      case "critical":
        return "error";
      case "high":
        return "warning";
      case "medium":
        return "primary";
      case "low":
        return "success";
      default:
        return "default";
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
          Risks
        </Typography>

        <Button
          variant="contained"
          onClick={() => {
            setSelectedRisk(null);
            setDialogOpen(true);
          }}
        >
          New Risk
        </Button>
      </Stack>

      <RiskDialog
        open={dialogOpen}
        onClose={() => {
          setDialogOpen(false);
          setSelectedRisk(null);
        }}
        risk={selectedRisk}
        projectId={projectId}
        onSave={(risk) => {
          if (selectedRisk) {
            handleUpdate(risk);
          } else {
            handleCreate(risk);
          }
        }}
      />

      {risks.length === 0 ? (
        <Typography color="text.secondary">
          No risks found.
        </Typography>
      ) : (
        <Grid container spacing={2}>
          {risks.map((risk) => (
            <Grid
              item
              xs={12}
              md={6}
              key={risk.id}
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
                    {risk.title}
                  </Typography>

                  <Typography
                    color="text.secondary"
                    sx={{ mb: 2 }}
                  >
                    {risk.description || "No description"}
                  </Typography>

                  <Box
                    display="flex"
                    gap={1}
                    flexWrap="wrap"
                    mb={2}
                  >
                    <Chip
                      label={risk.risk_level}
                      color={getRiskColor(risk.risk_level)}
                    />
                  </Box>

                  <Typography variant="body2">
                    <strong>Impact:</strong>{" "}
                    {risk.impact || "Not specified"}
                  </Typography>

                  <Typography variant="body2">
                    <strong>Probability:</strong>{" "}
                    {risk.probability || "Not specified"}
                  </Typography>
                </CardContent>

                <CardActions>
                  <Button
                    color="warning"
                    onClick={() => {
                      setSelectedRisk(risk);
                      setDialogOpen(true);
                    }}
                  >
                    Edit
                  </Button>

                  <Button
                    color="error"
                    onClick={() => handleDelete(risk.id)}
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

export default RiskList;