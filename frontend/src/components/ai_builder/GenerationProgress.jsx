import { useEffect, useState } from "react";
import { Box, Paper, Stack, Typography, LinearProgress, Chip } from "@mui/material";

import api from "../../api/api";
import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Shows what generation is doing while it does it.
 *
 * Generation is a single request that runs for minutes. Until now the
 * only feedback was a spinner, which is indistinguishable from a hang -
 * so people close the tab, and closing the tab is the most common way a
 * run gets lost.
 *
 * The filename matters more than the percentage. A bar that moves says
 * "still alive"; "34/60 - books/serializers.py" says the system is
 * working on something recognisable, which is what actually persuades
 * someone to wait.
 */
function GenerationProgress({ sessionId, active }) {
  const { t } = useLanguage();

  const [progress, setProgress] = useState(0);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!active || !sessionId) return undefined;

    let cancelled = false;

    const poll = async () => {
      try {
        const response = await api.get(`/api/ai/sessions/${sessionId}/`);
        if (cancelled) return;

        const session = response.data.session || {};
        setProgress(session.progress || 0);
        setMessage(session.progress_message || "");
      } catch {
        // A failed poll is not worth interrupting the run for - the
        // generation request itself will report the real outcome.
      }
    };

    poll();
    // Two seconds: often enough to look live, rare enough that it adds
    // no meaningful load next to the generation itself.
    const timer = setInterval(poll, 2000);

    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [sessionId, active]);

  if (!active) return null;

  return (
    <Paper variant="outlined" sx={{ p: 2, borderRadius: 3, mb: 3 }}>
      <Stack
        direction="row"
        alignItems="center"
        sx={{ gap: 1, flexWrap: "wrap", mb: 1.5 }}
      >
        <Typography variant="subtitle2" fontWeight={700}>
          {t("progressTitle")}
        </Typography>
        <Box sx={{ flex: 1 }} />
        {progress > 0 && <Chip size="small" label={`${progress}%`} />}
      </Stack>

      {/* Determinate only once there is a real number: a bar sitting at
          zero looks more broken than one that is simply moving. */}
      <LinearProgress
        variant={progress > 0 ? "determinate" : "indeterminate"}
        value={progress}
        sx={{ height: 8, borderRadius: 4 }}
      />

      <Typography
        variant="caption"
        color="text.secondary"
        sx={{
          mt: 1.5,
          display: "block",
          fontFamily: message ? "monospace" : "inherit",
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
        }}
        dir={message ? "ltr" : undefined}
      >
        {message || t("progressStarting")}
      </Typography>

      <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: "block" }}>
        {t("progressDontClose")}
      </Typography>
    </Paper>
  );
}

export default GenerationProgress;
