import { Box, Typography, Stack, Paper, alpha } from "@mui/material";
import PsychologyIcon from "@mui/icons-material/Psychology";
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import EditNoteIcon from "@mui/icons-material/EditNote";
import CodeIcon from "@mui/icons-material/Code";
import VerifiedIcon from "@mui/icons-material/Verified";

import { useLanguage } from "../../i18n/LanguageContext";
import { TiltCard } from "../visuals";

const STEPS = [
  { icon: <PsychologyIcon />, key: "step1" },
  { icon: <AccountTreeIcon />, key: "step2" },
  { icon: <EditNoteIcon />, key: "step3" },
  { icon: <CodeIcon />, key: "step4" },
  { icon: <VerifiedIcon />, key: "step5" },
];

function EmptyState() {
  const { t } = useLanguage();

  return (
    <Box sx={{ py: 2 }}>
      <Typography variant="subtitle1" color="text.secondary" sx={{ mb: 2.5 }}>
        {t("howItWorks")}
      </Typography>

      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={2}
        alignItems="stretch"
      >
        {STEPS.map((step, index) => (
          <TiltCard key={step.key} maxTilt={10} sx={{ flex: 1 }}>
          <Paper
            variant="outlined"
            sx={{
              height: "100%",
              p: 2.5,
              position: "relative",
              overflow: "hidden",
              transition: "transform .2s ease, border-color .2s ease",
              "&:hover": {
                transform: "translateY(-3px)",
                borderColor: (t) => alpha(t.palette.primary.main, 0.4),
              },
            }}
          >
            <Typography
              sx={{
                position: "absolute",
                top: -10,
                right: 8,
                fontSize: 64,
                fontWeight: 800,
                lineHeight: 1,
                color: (t) => alpha(t.palette.primary.main, 0.07),
                pointerEvents: "none",
              }}
            >
              {index + 1}
            </Typography>

            <Box
              sx={{
                width: 40,
                height: 40,
                borderRadius: 2,
                display: "grid",
                placeItems: "center",
                mb: 1.5,
                bgcolor: (t) => alpha(t.palette.primary.main, 0.1),
                color: "primary.main",
              }}
            >
              {step.icon}
            </Box>

            <Typography fontWeight={700} gutterBottom>
              {t(step.key)}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {t(step.key + "Body")}
            </Typography>
          </Paper>
          </TiltCard>
        ))}
      </Stack>
    </Box>
  );
}

export default EmptyState;
