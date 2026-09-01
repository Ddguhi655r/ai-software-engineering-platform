import { useState } from "react";
import {
  Box,
  Button,
  Chip,
  IconButton,
  MenuItem,
  Paper,
  Select,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import AddIcon from "@mui/icons-material/Add";
import DeleteOutlineIcon from "@mui/icons-material/Delete";

import { humanName } from "./planLanguage";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Edits the planned data model by clicking, not by editing JSON.
 *
 * The review step exists so a person can catch a wrong assumption while
 * it is still free to fix. Reading it was made plain earlier; changing
 * it still meant editing a raw array, so the person most likely to spot
 * the mistake - a registrar who knows a student needs a national ID -
 * still could not correct it.
 *
 * Adding a field is now a button. The JSON editor stays under the
 * Advanced tab for anyone who wants it: it is still the only way to
 * make a change this form does not model.
 */

// The types a non-programmer can choose between meaningfully. Foreign
// keys are deliberately absent: a relationship is not a field you type,
// and offering it here would invite a dangling reference the validator
// would then have to strip.
const FIELD_TYPES = [
  "string",
  "text",
  "integer",
  "decimal",
  "boolean",
  "date",
  "datetime",
  "email",
  "url",
  "choice",
];

const RESERVED = ["id", "created_at", "updated_at"];

function slug(value) {
  return String(value || "")
    .trim()
    .toLowerCase()
    .replace(/[^\w\s]/g, " ")
    .replace(/\s+/g, "_")
    .replace(/_+/g, "_")
    .replace(/^_|_$/g, "")
    .slice(0, 50);
}

function EntityEditor({ architecture, onSave, busy = false }) {
  const { t } = useLanguage();

  const [draft, setDraft] = useState(() =>
    JSON.parse(JSON.stringify(architecture || { entities: [], relationships: [] }))
  );
  const [dirty, setDirty] = useState(false);
  const [newField, setNewField] = useState({});
  const [error, setError] = useState("");

  const entities = draft.entities || [];

  const update = (next) => {
    setDraft(next);
    setDirty(true);
    setError("");
  };

  const addField = (entityIndex) => {
    const pending = newField[entityIndex] || {};
    const name = slug(pending.name);

    if (!name) {
      setError(t("editorNeedsName"));
      return;
    }

    const entity = entities[entityIndex];
    const existing = (entity.fields || []).map((f) => f.name);

    // A duplicate or reserved name produces a model that will not
    // migrate, and the failure would surface much later as a database
    // error nobody could trace back to this screen.
    if (existing.includes(name) || RESERVED.includes(name)) {
      setError(t("editorDuplicate"));
      return;
    }

    const next = { ...draft, entities: [...entities] };
    next.entities[entityIndex] = {
      ...entity,
      fields: [
        ...(entity.fields || []),
        {
          name,
          type: pending.type || "string",
          required: Boolean(pending.required),
          unique: false,
          description: "",
        },
      ],
    };

    update(next);
    setNewField({ ...newField, [entityIndex]: {} });
  };

  const removeField = (entityIndex, fieldName) => {
    const entity = entities[entityIndex];
    const next = { ...draft, entities: [...entities] };
    next.entities[entityIndex] = {
      ...entity,
      fields: (entity.fields || []).filter((f) => f.name !== fieldName),
    };
    update(next);
  };

  const setFieldType = (entityIndex, fieldName, type) => {
    const entity = entities[entityIndex];
    const next = { ...draft, entities: [...entities] };
    next.entities[entityIndex] = {
      ...entity,
      fields: (entity.fields || []).map((f) =>
        f.name === fieldName ? { ...f, type } : f
      ),
    };
    update(next);
  };

  if (!entities.length) return null;

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        {t("editorTitle")}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        {t("editorHelp")}
      </Typography>

      {error && (
        <Typography variant="body2" color="error" sx={{ mb: 1.5 }}>
          {error}
        </Typography>
      )}

      <Stack spacing={2}>
        {entities.map((entity, entityIndex) => {
          const fields = (entity.fields || []).filter(
            (f) => f?.name && !RESERVED.includes(f.name)
          );
          const pending = newField[entityIndex] || {};

          return (
            <Paper key={entity.name} variant="outlined" sx={{ p: 2, borderRadius: 2 }}>
              <Typography variant="subtitle1" fontWeight={700} gutterBottom>
                {humanName(entity.name)}
              </Typography>

              <Stack spacing={1}>
                {fields.map((field) => (
                  <Stack
                    key={field.name}
                    direction="row"
                    spacing={1}
                    alignItems="center"
                    sx={{ flexWrap: "wrap", gap: 1 }}
                  >
                    <Typography variant="body2" sx={{ minWidth: 140, flex: 1 }}>
                      {humanName(field.name)}
                    </Typography>

                    <Select
                      size="small"
                      value={FIELD_TYPES.includes(field.type) ? field.type : "string"}
                      disabled={busy}
                      onChange={(event) =>
                        setFieldType(entityIndex, field.name, event.target.value)
                      }
                      sx={{ minWidth: 140 }}
                    >
                      {FIELD_TYPES.map((type) => (
                        <MenuItem key={type} value={type}>
                          {t(`fieldType_${type}`)}
                        </MenuItem>
                      ))}
                    </Select>

                    {field.required && (
                      <Chip size="small" label={t("editorRequired")} variant="outlined" />
                    )}

                    <Tooltip title={t("editorRemove")}>
                      <span>
                        <IconButton
                          size="small"
                          disabled={busy}
                          onClick={() => removeField(entityIndex, field.name)}
                        >
                          <DeleteOutlineIcon fontSize="small" />
                        </IconButton>
                      </span>
                    </Tooltip>
                  </Stack>
                ))}
              </Stack>

              <Stack
                direction={{ xs: "column", sm: "row" }}
                spacing={1}
                sx={{ mt: 2 }}
              >
                <TextField
                  size="small"
                  placeholder={t("editorNewFieldName")}
                  value={pending.name || ""}
                  disabled={busy}
                  onChange={(event) =>
                    setNewField({
                      ...newField,
                      [entityIndex]: { ...pending, name: event.target.value },
                    })
                  }
                  sx={{ flex: 1 }}
                />
                <Select
                  size="small"
                  value={pending.type || "string"}
                  disabled={busy}
                  onChange={(event) =>
                    setNewField({
                      ...newField,
                      [entityIndex]: { ...pending, type: event.target.value },
                    })
                  }
                  sx={{ minWidth: 150 }}
                >
                  {FIELD_TYPES.map((type) => (
                    <MenuItem key={type} value={type}>
                      {t(`fieldType_${type}`)}
                    </MenuItem>
                  ))}
                </Select>
                <Button
                  startIcon={<AddIcon />}
                  disabled={busy}
                  onClick={() => addField(entityIndex)}
                >
                  {t("editorAddField")}
                </Button>
              </Stack>
            </Paper>
          );
        })}
      </Stack>

      {/* Nothing is sent until the person says so - a form that saved on
          every keystroke would rewrite the plan while they were still
          deciding. */}
      <Stack direction="row" spacing={1} sx={{ mt: 2 }} alignItems="center">
        <Button
          variant="outlined"
          disabled={busy || !dirty}
          onClick={() => {
            onSave({ architecture: draft });
            setDirty(false);
          }}
        >
          {t("editorSave")}
        </Button>
        {dirty && (
          <Typography variant="caption" color="text.secondary">
            {t("editorUnsaved")}
          </Typography>
        )}
      </Stack>
    </Box>
  );
}

export default EntityEditor;
