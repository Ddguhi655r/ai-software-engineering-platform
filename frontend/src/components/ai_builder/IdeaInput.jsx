import { useState } from "react";

import {
  Card,
  CardContent,
  TextField,
  Button,
  Stack,
  Chip,
  Alert,
  Collapse,
  CircularProgress,
  Typography,
  Box,
} from "@mui/material";

import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";

import api from "../../api/api";
import DataUpload from "./DataUpload";
import { useLanguage } from "../../i18n/LanguageContext";

// A chip does not wrap its label, so a full sentence in one made a
// single element wider than the card and pushed it off the edge. The
// short label is what the eye scans; the full idea is what lands in the
// field when it is clicked.
const EXAMPLE_IDEAS = [
  {
    label: "Hospital",
    idea: "Hospital Management System using React, Django and PostgreSQL",
  },
  {
    label: "University",
    idea:
      "University system with students, instructors, departments, courses, " +
      "sections, enrollments and grades, where a student enrolls in sections " +
      "and receives grades",
  },
  {
    label: "Task management",
    idea: "Task management app for small teams with roles and permissions",
  },
  {
    label: "E-commerce",
    idea: "E-commerce platform with product catalog, cart and checkout",
  },
];

function IdeaInput({ onPlanned, onStart, onError }) {
  const { t } = useLanguage();
  const [idea, setIdea] = useState("");
  const [detected, setDetected] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const generateProject = async () => {
    if (!idea.trim() || loading) return;

    setError(null);
    setLoading(true);

    if (onStart) onStart();

    try {
      // Columns read from the client's own file are sent alongside the
      // idea, so the planner works from what they actually hold rather
      // than inventing an approximation of it.
      const response = await api.post("/api/ai/plan/", {
        idea,
        known_entities: detected.length ? detected : undefined,
      });

      if (!response.data?.success) {
        setError(
          response.data?.message ||
            "The AI could not generate this project. Try rephrasing your idea."
        );
        return;
      }

      if (onPlanned) {
        onPlanned(response.data);
      }
    } catch (err) {
      const serverMessage = err.response?.data?.message;
      // The server sends its diagnosis beside the raw text; pass it up
      // so the page can lead with the plain-language version.
      const serverExplanation = err.response?.data?.explanation || null;

      if (onError) onError(serverMessage || "Planning failed.", serverExplanation);
      setError(
        serverMessage ||
          "Failed to reach the backend. Make sure the Django server is running on http://localhost:8000."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
      generateProject();
    }
  };

  return (
    <Card
      sx={{
        mb: 4,
        position: "relative",
        overflow: "hidden",
        "&::before": {
          content: '""',
          position: "absolute",
          insetInline: 0,
          top: 0,
          height: 3,
          background: (t) =>
            `linear-gradient(90deg, ${t.palette.primary.main}, ${t.palette.secondary.main})`,
        },
      }}
    >
      <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
        <Stack spacing={2.5}>
          <TextField
            label={t("ideaLabel")}
            autoFocus
            multiline
            minRows={4}
            fullWidth
            value={idea}
            onChange={(e) => setIdea(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={t("ideaPlaceholder")}
            disabled={loading}
            helperText={t("ideaHint")}
          />

          <DataUpload
            disabled={loading}
            onColumnsDetected={setDetected}
          />

          <Box>
            <Typography
              variant="caption"
              color="text.secondary"
              sx={{ display: "block", mb: 1 }}
            >
              {t("tryExample")}
            </Typography>

            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {EXAMPLE_IDEAS.map((example) => (
                <Chip
                  key={example.label}
                  label={example.label}
                  title={example.idea}
                  variant="outlined"
                  size="small"
                  clickable
                  onClick={() => !loading && setIdea(example.idea)}
                  sx={{
                    maxWidth: "100%",
                    transition: "transform .16s ease, border-color .16s ease",
                    "&:hover": {
                      transform: "translateY(-1px)",
                      borderColor: "primary.main",
                    },
                    "@media (prefers-reduced-motion: reduce)": {
                      "&:hover": { transform: "none" },
                    },
                  }}
                />
              ))}
            </Stack>
          </Box>

          <Button
            variant="contained"
            size="large"
            startIcon={
              loading ? (
                <CircularProgress size={18} color="inherit" />
              ) : (
                <AutoAwesomeIcon />
              )
            }
            onClick={generateProject}
            disabled={loading || !idea.trim()}
          >
            {loading ? t("planning") : t("planButton")}
          </Button>

          {loading && (
            <Typography variant="caption" color="text.secondary" sx={{ textAlign: "center" }}>
              {t("planningHint")}
            </Typography>
          )}

          <Collapse in={Boolean(error)}>
            <Alert
              severity="error"
              onClose={() => setError(null)}
            >
              {error}
            </Alert>
          </Collapse>
        </Stack>
      </CardContent>
    </Card>
  );
}

export default IdeaInput;
