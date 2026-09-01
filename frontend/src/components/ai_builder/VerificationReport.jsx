import { useState } from "react";

import {
  Paper,
  Stack,
  Typography,
  Chip,
  Collapse,
  Button,
  Box,
  Rating,
} from "@mui/material";

import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ErrorIcon from "@mui/icons-material/Error";
import ExpandMoreIcon from "@mui/icons-material/ExpandMore";
import ExpandLessIcon from "@mui/icons-material/ExpandLess";

import { useLanguage } from "../../i18n/LanguageContext";

const CATEGORY_LABELS = {
  syntax: "Syntax",
  imports: "Imports",
  dependencies: "Dependencies",
  cross_file: "Cross-File Consistency",
  runtime: "Runtime",
  tests: "Tests",
  frontend: "Frontend",
  docker: "Docker",
};

function VerificationReport({ verified, log = [], qualityScore = 0, report = {} }) {
  const { t } = useLanguage();
  const [expanded, setExpanded] = useState(!verified);

  if (!log.length) return null;

  const categoryScores = report.category_scores || {};

  return (
    <Paper
      variant="outlined"
      sx={{
        p: 2,
        mb: 3,
        borderColor: verified ? "success.main" : "error.main",
      }}
    >
      <Stack
        direction="row"
        alignItems="center"
        justifyContent="space-between"
        flexWrap="wrap"
        gap={1}
      >
        <Stack
          direction="row"
          spacing={1.5}
          alignItems="center"
          sx={{ cursor: "pointer" }}
          onClick={() => setExpanded((e) => !e)}
        >
          {verified ? (
            <CheckCircleIcon color="success" />
          ) : (
            <ErrorIcon color="error" />
          )}
          <Typography fontWeight="bold">
            {verified ? t("verifiedTitle") : t("failedTitle")}
          </Typography>
        </Stack>

        <Stack direction="row" spacing={1.5} alignItems="center">
          <Stack direction="row" spacing={0.5} alignItems="center">
            <Typography variant="h6" fontWeight="bold">
              {qualityScore}%
            </Typography>
            <Rating value={qualityScore / 20} precision={0.5} readOnly size="small" />
          </Stack>

          <Button
            size="small"
            onClick={() => setExpanded((e) => !e)}
            endIcon={expanded ? <ExpandLessIcon /> : <ExpandMoreIcon />}
          >
            {expanded ? t("hideDetails") : t("showDetails")}
          </Button>
        </Stack>
      </Stack>

      <Collapse in={expanded}>
        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 2, mb: 1 }}>
          {Object.entries(categoryScores).map(([key, score]) => (
            <Chip
              key={key}
              size="small"
              label={`${CATEGORY_LABELS[key] || key}: ${Math.round(score)}%`}
              color={score >= 100 ? "success" : score > 0 ? "warning" : "error"}
              variant="outlined"
            />
          ))}
        </Stack>

        <Box
          component="pre"
          sx={{
            mt: 1,
            p: 1.5,
            bgcolor: "grey.900",
            color: "grey.100",
            borderRadius: 1,
            fontSize: 12,
            fontFamily: "monospace",
            maxHeight: 300,
            overflow: "auto",
            whiteSpace: "pre-wrap",
          }}
        >
          {log.join("\n")}
        </Box>
      </Collapse>
    </Paper>
  );
}

export default VerificationReport;
