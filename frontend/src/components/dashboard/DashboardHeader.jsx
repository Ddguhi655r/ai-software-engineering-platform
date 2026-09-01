import {
  Box,
  Typography,
  Chip,
} from "@mui/material";

import SmartToyIcon from "@mui/icons-material/SmartToy";

export default function DashboardHeader({ dashboard }) {
  const project = dashboard?.project;

  return (
    <Box
      display="flex"
      justifyContent="space-between"
      alignItems="center"
      flexWrap="wrap"
      mb={2}
    >
      <Box>
        <Typography variant="h4" fontWeight="bold">
          {project?.name || "AI Project Dashboard"}
        </Typography>

        <Typography
          variant="body1"
          color="text.secondary"
          sx={{ mt: 1 }}
        >
          {project?.description || "AI Powered Project Management System"}
        </Typography>
      </Box>

      <Chip
        icon={<SmartToyIcon />}
        label="AI Powered"
        color="primary"
        sx={{
          mt: { xs: 2, md: 0 },
          fontWeight: "bold",
        }}
      />
    </Box>
  );
}