import { useState } from "react";
import {
  Alert,
  AlertTitle,
  Box,
  Button,
  Collapse,
  Stack,
  Typography,
} from "@mui/material";

import { useLanguage } from "../../i18n/LanguageContext";

/**
 * Shows a failure in language the person can act on.
 *
 * The platform already diagnoses these correctly - out of credit, daily
 * cap reached, model retired - and then used to print whatever string
 * the provider returned. Someone once saw "Unexpected OpenRouter
 * response: 'choices'", which names a missing JSON key rather than the
 * empty account behind it.
 *
 * The technical text is kept, one click away. It is the only exact
 * record of what happened, and it is what someone needs when reporting
 * a problem or searching for it.
 */
function ErrorExplanation({ message, explanation, onClose }) {
  const { t } = useLanguage();
  const [showDetail, setShowDetail] = useState(false);

  if (!message && !explanation) return null;

  // No recognised cause means no explanation was possible. Showing the
  // raw message alone is right - a confident wrong guess would send
  // someone to fix something that was never broken.
  const understood = Boolean(explanation?.cause);
  const title = understood ? explanation.title : message;
  const steps = explanation?.steps || [];
  const technical = explanation?.technical || message;

  return (
    <Alert severity="error" onClose={onClose} sx={{ mb: 3 }}>
      <AlertTitle sx={{ fontWeight: 700 }}>{title}</AlertTitle>

      {steps.length > 0 && (
        <Box component="ul" sx={{ m: 0, pl: 2.5, mb: 1 }}>
          {steps.map((step) => (
            <Typography component="li" variant="body2" key={step}>
              {step}
            </Typography>
          ))}
        </Box>
      )}

      {understood && technical && (
        <Stack sx={{ mt: 1 }} alignItems="flex-start">
          <Button
            size="small"
            color="inherit"
            onClick={() => setShowDetail((open) => !open)}
            sx={{ textTransform: "none", px: 0 }}
          >
            {showDetail ? t("errorHideDetail") : t("errorShowDetail")}
          </Button>

          <Collapse in={showDetail} sx={{ width: "100%" }}>
            <Box
              dir="ltr"
              sx={{
                mt: 0.5,
                p: 1.25,
                borderRadius: 1,
                bgcolor: "action.hover",
                fontFamily: "monospace",
                fontSize: 12,
                whiteSpace: "pre-wrap",
                wordBreak: "break-word",
              }}
            >
              {technical}
            </Box>
          </Collapse>
        </Stack>
      )}
    </Alert>
  );
}

export default ErrorExplanation;
