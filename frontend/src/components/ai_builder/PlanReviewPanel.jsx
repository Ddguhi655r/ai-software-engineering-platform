import { useState } from "react";
import {
  Card,
  CardContent,
  Typography,
  Stack,
  Button,
  Alert,
  AlertTitle,
  Box,
  TextField,
  CircularProgress,
  Divider,
} from "@mui/material";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import EditIcon from "@mui/icons-material/Edit";
import SaveIcon from "@mui/icons-material/Save";
import CloseIcon from "@mui/icons-material/Close";
import DeleteOutlineIcon from "@mui/icons-material/Delete";

import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";

import BrandingEditor from "./BrandingEditor";
import EntityEditor from "./EntityEditor";
import PlanSummary from "./PlanSummary";
import AppPreview from "./AppPreview";
import ProjectOverview from "./ProjectOverview";
import ArchitectureCard from "./ArchitectureCard";
import ModulesCard from "./ModulesCard";
import MilestonesCard from "./MilestonesCard";
import TasksCard from "./TasksCard";
import FileMapTree from "./FileMapTree";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Shown after the planning agents finish and before any code is
 * generated. The user can review every section, edit any of them as
 * raw JSON, then approve or discard. Nothing is generated until
 * "Approve & Generate" is pressed.
 */
function PlanReviewPanel({ session, onSave, onApprove, onReject, onCancel, busy, demo = false }) {
  const { t } = useLanguage();
  // Default to the plain-language view. The JSON editor stays one
  // click away rather than being removed: it is the only way to make a
  // precise change, and developers rely on it.
  const [view, setView] = useState("simple");
  const [editingSection, setEditingSection] = useState(null);
  const [draft, setDraft] = useState("");
  const [jsonError, setJsonError] = useState("");

  if (!session) return null;

  const startEditing = (section) => {
    setEditingSection(section);
    setDraft(JSON.stringify(session[section], null, 2));
    setJsonError("");
  };

  const cancelEditing = () => {
    setEditingSection(null);
    setDraft("");
    setJsonError("");
  };

  const saveEditing = () => {
    let parsed;
    try {
      parsed = JSON.parse(draft);
    } catch (err) {
      setJsonError(`Invalid JSON: ${err.message}`);
      return;
    }
    onSave({ [editingSection]: parsed });
    cancelEditing();
  };

  const section = (key, title, children) => (
    <Box sx={{ mb: 3 }}>
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
        <Typography variant="subtitle1" fontWeight="bold">
          {title}
        </Typography>
        {editingSection !== key && (
          <Button size="small" startIcon={<EditIcon />} onClick={() => startEditing(key)} disabled={busy}>
            {t("edit")}
          </Button>
        )}
      </Stack>

      {editingSection === key ? (
        <Stack spacing={1}>
          <TextField
            multiline
            minRows={10}
            fullWidth
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            slotProps={{ input: { sx: { fontFamily: "monospace", fontSize: 13 } } }}
          />
          {jsonError && <Alert severity="error">{jsonError}</Alert>}
          <Stack direction="row" spacing={1}>
            <Button variant="contained" size="small" startIcon={<SaveIcon />} onClick={saveEditing}>
              {t("save")}
            </Button>
            <Button size="small" startIcon={<CloseIcon />} onClick={cancelEditing}>
              {t("cancel")}
            </Button>
          </Stack>
        </Stack>
      ) : (
        children
      )}
    </Box>
  );

  return (
    <Card sx={{ mb: 3, borderColor: "warning.main", borderWidth: 1, borderStyle: "solid" }}>
      <CardContent>
        <Alert severity="info" sx={{ mb: 3 }}>
          <AlertTitle>{t("reviewTitle")}</AlertTitle>
          {t("reviewBody")}
        </Alert>

        <ToggleButtonGroup
          value={view}
          exclusive
          size="small"
          onChange={(_, v) => v && setView(v)}
          sx={{ mb: 3 }}
        >
          <ToggleButton value="simple">{t("viewSimple")}</ToggleButton>
          <ToggleButton value="advanced">{t("viewAdvanced")}</ToggleButton>
        </ToggleButtonGroup>

        {view === "simple" ? (
          <Stack spacing={4} sx={{ mb: 3 }}>
            <PlanSummary session={session} />
            <EntityEditor
              architecture={session.architecture}
              onSave={onSave}
              busy={busy}
            />
            <AppPreview session={session} />
            <BrandingEditor
              branding={session.branding}
              onSave={onSave}
              busy={busy}
            />
          </Stack>
        ) : (
        <>
        {section("project", t("sectionProject"), <ProjectOverview project={session.project} />)}
        <Divider sx={{ mb: 3 }} />

        {section("architecture", t("sectionArchitecture"), <ArchitectureCard architecture={session.architecture} />)}
        <Divider sx={{ mb: 3 }} />

        {section(
          "plan",
          t("sectionPlan"),
          <>
            <ModulesCard modules={session.plan?.modules} />
            <MilestonesCard milestones={session.plan?.milestones} />
            <TasksCard tasks={session.plan?.tasks} />
          </>
        )}
        <Divider sx={{ mb: 3 }} />

        {section("file_map", t("sectionFiles"), <FileMapTree files={session.file_map} />)}
        </>
        )}

        <Divider sx={{ my: 3 }} />

        <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
          <Button
            variant="contained"
            size="large"
            startIcon={busy ? <CircularProgress size={18} color="inherit" /> : <CheckCircleIcon />}
            onClick={onApprove}
            disabled={busy || demo || editingSection !== null}
          >
            {busy ? t("generating") : demo ? t("demoApproveDisabled") : t("approve")}
          </Button>

          <Button
            variant="outlined"
            color="error"
            size="large"
            startIcon={<DeleteOutlineIcon />}
            onClick={onReject}
            disabled={busy}
          >
            {t("discard")}
          </Button>
        </Stack>

        {busy && (
          <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 2 }}>
            {t("generatingHint")}
          </Typography>
        )}
      </CardContent>
    </Card>
  );
}

export default PlanReviewPanel;
