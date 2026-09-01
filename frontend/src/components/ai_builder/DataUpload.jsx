import { useRef, useState } from "react";
import {
  Box,
  Button,
  Stack,
  Typography,
  Chip,
  Paper,
  Alert,
  CircularProgress,
} from "@mui/material";
import UploadFileIcon from "@mui/icons-material/UploadFile";

import api from "../../api/api";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Reads a client's existing spreadsheet and folds it into the idea.
 *
 * Most systems replace a spreadsheet rather than nothing. When a clinic
 * already keeps patients in a file, the columns in that file are the
 * specification - the same names, the same status codes, the same
 * spelling of "Dept" - and describing them in a sentence is slower and
 * less accurate than reading them.
 *
 * The file is parsed on the server and discarded; only the structure
 * comes back. The client's actual records are never stored, which is
 * the right default for data that is often personal and is not needed
 * to design a schema.
 */
function DataUpload({ onColumnsDetected, disabled = false }) {
  const { t } = useLanguage();
  const inputRef = useRef(null);

  const [entities, setEntities] = useState([]);
  const [problems, setProblems] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || []);
    if (!files.length) return;

    setLoading(true);
    setError("");
    setProblems([]);

    const payload = new FormData();
    files.forEach((file) => payload.append("files", file));

    try {
      const response = await api.post("/api/ai/inspect-data/", payload, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      const found = response.data.entities || [];
      setEntities(found);
      setProblems(response.data.problems || []);

      if (found.length) onColumnsDetected(found);
      else if (!response.data.problems?.length) setError(t("uploadNothingFound"));
    } catch (err) {
      setError(
        err?.response?.data?.message || err?.message || t("uploadFailed")
      );
    } finally {
      setLoading(false);
      // Clearing lets the same file be picked again after an edit.
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  return (
    <Box>
      <Stack
        direction="row"
        spacing={1.5}
        alignItems="center"
        sx={{ flexWrap: "wrap", gap: 1 }}
      >
        <Button
          variant="outlined"
          size="small"
          startIcon={loading ? <CircularProgress size={16} /> : <UploadFileIcon />}
          disabled={disabled || loading}
          onClick={() => inputRef.current?.click()}
        >
          {loading ? t("uploadReading") : t("uploadButton")}
        </Button>
        <Typography variant="caption" color="text.secondary">
          {t("uploadHint")}
        </Typography>
      </Stack>

      <input
        ref={inputRef}
        type="file"
        accept=".csv,.tsv,.tab,.txt"
        multiple
        hidden
        onChange={(event) => handleFiles(event.target.files)}
      />

      {error && (
        <Alert severity="error" sx={{ mt: 1.5 }} onClose={() => setError("")}>
          {error}
        </Alert>
      )}

      {problems.map((problem) => (
        <Alert severity="warning" sx={{ mt: 1.5 }} key={problem}>
          {problem}
        </Alert>
      ))}

      {entities.length > 0 && (
        <Paper variant="outlined" sx={{ mt: 2, p: 2, borderRadius: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            {t("uploadDetected")}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {t("uploadNotStored")}
          </Typography>

          <Stack spacing={1.5} sx={{ mt: 1.5 }}>
            {entities.map((entity) => (
              <Box key={entity.name}>
                <Typography variant="body2" fontWeight={700}>
                  {entity.name}
                </Typography>
                <Stack
                  direction="row"
                  sx={{ flexWrap: "wrap", gap: 0.5, mt: 0.5 }}
                >
                  {entity.fields.map((field) => (
                    <Chip
                      key={field.name}
                      size="small"
                      variant="outlined"
                      label={`${field.name} · ${field.type}`}
                      sx={{ fontSize: 11 }}
                    />
                  ))}
                </Stack>
              </Box>
            ))}
          </Stack>
        </Paper>
      )}
    </Box>
  );
}

export default DataUpload;
