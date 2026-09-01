import { Button, Stack, Typography, Paper } from "@mui/material";
import DownloadIcon from "@mui/icons-material/Download";
import FolderZipIcon from "@mui/icons-material/FolderZip";
import BlockIcon from "@mui/icons-material/Block";

import api from "../../api/api";
import { useLanguage } from "../../i18n/LanguageContext";

function DownloadProjectButton({ workspaceId, projectName, verified }) {
  const { t } = useLanguage();
  if (!workspaceId) return null;

  const handleDownload = () => {
    const url = `${api.defaults.baseURL}/api/ai/download/${workspaceId}/`;
    window.open(url, "_blank");
  };

  if (!verified) {
    return (
      <Paper
        variant="outlined"
        sx={{
          p: 2,
          mb: 3,
          display: "flex",
          alignItems: "center",
          gap: 1.5,
          borderColor: "error.main",
        }}
      >
        <BlockIcon color="error" />
        <Typography color="error.main">
          {t("downloadDisabled")}
        </Typography>
      </Paper>
    );
  }

  return (
    <Paper
      variant="outlined"
      sx={{
        p: 2,
        mb: 3,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        flexWrap: "wrap",
        gap: 2,
      }}
    >
      <Stack direction="row" spacing={1.5} alignItems="center">
        <FolderZipIcon color="action" />
        <Typography>
          <strong>{projectName}</strong> {t("downloadReady")}
        </Typography>
      </Stack>

      <Button
        variant="contained"
        startIcon={<DownloadIcon />}
        onClick={handleDownload}
      >
        {t("download")}
      </Button>
    </Paper>
  );
}

export default DownloadProjectButton;
