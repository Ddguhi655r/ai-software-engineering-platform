import { useState } from "react";
import {
  Fab,
  Drawer,
  Box,
  Stack,
  Typography,
  TextField,
  IconButton,
  Chip,
  CircularProgress,
  Paper,
  Divider,
} from "@mui/material";
import HelpOutlineIcon from "@mui/icons-material/Help";
import CloseIcon from "@mui/icons-material/Close";
import SendIcon from "@mui/icons-material/Send";

import api from "../../api/api";
import { useLanguage } from "../../i18n/LanguageContext";

const SUGGESTIONS = {
  en: [
    "How does the generation pipeline work?",
    "Why is my download disabled?",
    "How do I set my API key?",
    "Which frameworks are supported?",
  ],
  ar: [
    "كيف تعمل عملية التوليد؟",
    "لماذا التحميل معطّل؟",
    "كيف أضبط مفتاح API؟",
    "ما الأطر المدعومة؟",
  ],
};

/**
 * Floating help assistant. Answers are retrieval-augmented from the
 * platform's own documentation, so it will say plainly when something
 * isn't covered rather than inventing an answer.
 */
function AssistantWidget() {
  const { t, lang } = useLanguage();
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const ask = async (text) => {
    const q = (text ?? question).trim();
    if (!q || loading) return;

    setMessages((m) => [...m, { role: "user", text: q }]);
    setQuestion("");
    setLoading(true);

    try {
      const res = await api.post("/api/ai/assistant/", { question: q, language: lang });
      setMessages((m) => [
        ...m,
        { role: "assistant", text: res.data.answer, sources: res.data.sources || [] },
      ]);
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          text:
            err.response?.data?.message ||
            "I couldn't reach the assistant. Make sure the backend is running.",
          sources: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Fab
        color="primary"
        onClick={() => setOpen(true)}
        sx={{ position: "fixed", bottom: 24, right: 24 }}
        aria-label="Open help assistant"
      >
        <HelpOutlineIcon />
      </Fab>

      <Drawer anchor="right" open={open} onClose={() => setOpen(false)}>
        <Box sx={{ width: { xs: "100vw", sm: 420 }, display: "flex", flexDirection: "column", height: "100%" }}>
          <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ p: 2 }}>
            <Typography variant="h6" fontWeight="bold">
              {t("assistant")}
            </Typography>
            <IconButton onClick={() => setOpen(false)} aria-label="Close">
              <CloseIcon />
            </IconButton>
          </Stack>
          <Divider />

          <Box sx={{ flex: 1, overflowY: "auto", p: 2 }}>
            {messages.length === 0 && (
              <Stack spacing={1}>
                <Typography variant="body2" color="text.secondary">
                  {t("assistantIntro")}
                </Typography>
                {(SUGGESTIONS[lang] || SUGGESTIONS.en).map((s) => (
                  <Chip key={s} label={s} variant="outlined" onClick={() => ask(s)} sx={{ height: "auto", py: 0.75, "& .MuiChip-label": { whiteSpace: "normal" } }} />
                ))}
              </Stack>
            )}

            <Stack spacing={2}>
              {messages.map((m, i) => (
                <Paper
                  key={i}
                  variant="outlined"
                  sx={{
                    p: 1.5,
                    alignSelf: m.role === "user" ? "flex-end" : "flex-start",
                    bgcolor: m.role === "user" ? "primary.main" : "background.paper",
                    color: m.role === "user" ? "primary.contrastText" : "text.primary",
                    maxWidth: "90%",
                  }}
                >
                  <Typography variant="body2" sx={{ whiteSpace: "pre-wrap" }}>
                    {m.text}
                  </Typography>
                  {m.sources?.length > 0 && (
                    <Stack direction="row" spacing={0.5} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
                      {m.sources.map((s) => (
                        <Chip key={s} label={s} size="small" variant="outlined" />
                      ))}
                    </Stack>
                  )}
                </Paper>
              ))}
              {loading && <CircularProgress size={22} />}
            </Stack>
          </Box>

          <Divider />
          <Stack direction="row" spacing={1} sx={{ p: 2 }}>
            <TextField
              fullWidth
              size="small"
              placeholder={t("assistantPlaceholder")}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  ask();
                }
              }}
              disabled={loading}
            />
            <IconButton color="primary" onClick={() => ask()} disabled={loading || !question.trim()}>
              <SendIcon />
            </IconButton>
          </Stack>
        </Box>
      </Drawer>
    </>
  );
}

export default AssistantWidget;
