import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";

import {
  Box,
  Button,
  Container,
  Typography,
} from "@mui/material";

import AppShell from "./components/layout/AppShell";
import GeneratedProjects from "./pages/GeneratedProjects";
import Projects from "./pages/Projects";
import Dashboard from "./pages/Dashboard";
import AIBuilder from "./pages/AIBuilder";
import InteractiveBuilder from "./pages/InteractiveBuilder";

function NotFound() {
  return (
    <Container
      maxWidth="md"
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <Box textAlign="center">
        <Typography
          variant="h1"
          fontWeight="bold"
          color="primary"
        >
          404
        </Typography>

        <Typography
          variant="h4"
          sx={{ mt: 2 }}
        >
          Page Not Found
        </Typography>

        <Typography
          color="text.secondary"
          sx={{ mt: 1, mb: 4 }}
        >
          The page you are looking for doesn't exist or has been moved.
        </Typography>

        <Button
          variant="contained"
          size="large"
          href="/"
        >
          Back to Projects
        </Button>
      </Box>
    </Container>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AppShell>
        <Routes>

        <Route
          path="/"
          element={<Projects />}
        />

        <Route
          path="/dashboard/:projectId"
          element={<Dashboard />}
        />

        <Route
          path="/my-projects"
          element={<GeneratedProjects />}
        />

        <Route
          path="/ai-builder"
          element={<AIBuilder />}
        />

        <Route
          path="/ai-builder/interactive"
          element={<InteractiveBuilder />}
        />

        <Route
          path="*"
          element={<NotFound />}
        />

        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}

export default App;