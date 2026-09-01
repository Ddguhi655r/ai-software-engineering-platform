import { Box, Typography, Stack, alpha } from "@mui/material";
import BoltIcon from "@mui/icons-material/Bolt";
import VerifiedIcon from "@mui/icons-material/Verified";
import PlayCircleIcon from "@mui/icons-material/PlayCircle";

import { useLanguage } from "../../i18n/LanguageContext";

const HIGHLIGHTS = [
  { icon: <BoltIcon fontSize="small" />, key: "highlightPlan" },
  { icon: <VerifiedIcon fontSize="small" />, key: "highlightVerified" },
  { icon: <PlayCircleIcon fontSize="small" />, key: "highlightRun" },
];

/**
 * The hero.
 *
 * Previously the title was a fixed `h3` with no width limit inside a
 * 1536px container, so on a wide screen it stretched the full width of
 * the page: a headline running past 20 words per line, sitting hard
 * against the gutter, with nothing tying it to the form below.
 *
 * Two changes fix that. Type is fluid, sized against the viewport
 * rather than fixed, so it stays proportionate from a phone to a
 * 4K display. And every text block gets a measure - a maximum line
 * length - because a line only stays readable up to about 60 characters
 * however much room is going spare.
 */
function AIHeader() {
  const { t } = useLanguage();

  return (
    <Box sx={{ mb: { xs: 4, md: 6 }, textAlign: { xs: "start", md: "center" } }}>
      <Typography
        component="h1"
        sx={{
          // Fluid between a phone and a large desktop, instead of one
          // fixed size that is cramped on one and enormous on the other.
          fontSize: "clamp(2rem, 1.2rem + 3vw, 3.5rem)",
          fontWeight: 800,
          letterSpacing: "-0.03em",
          lineHeight: 1.08,
          maxWidth: "16ch",
          mx: { xs: 0, md: "auto" },
          filter: "drop-shadow(0 6px 24px rgba(99,102,241,.25))",
          background: (theme) =>
            `linear-gradient(135deg, ${theme.palette.text.primary}, ${alpha(
              theme.palette.primary.main,
              0.85
            )})`,
          WebkitBackgroundClip: "text",
          WebkitTextFillColor: "transparent",
          backgroundClip: "text",
        }}
      >
        {t("heroTitle")}
      </Typography>

      <Typography
        color="text.secondary"
        sx={{
          mt: 2,
          // ~60 characters: the point past which a line gets hard to
          // track back from.
          maxWidth: "58ch",
          mx: { xs: 0, md: "auto" },
          fontSize: "clamp(0.95rem, 0.9rem + 0.3vw, 1.1rem)",
          lineHeight: 1.6,
        }}
      >
        {t("heroSubtitle")}
      </Typography>

      <Stack
        direction="row"
        useFlexGap
        sx={{
          mt: 3,
          gap: 1,
          flexWrap: "wrap",
          justifyContent: { xs: "flex-start", md: "center" },
        }}
      >
        {HIGHLIGHTS.map((highlight, index) => (
          <Stack
            key={highlight.key}
            direction="row"
            spacing={0.75}
            alignItems="center"
            sx={{
              px: 1.75,
              py: 1,
              borderRadius: 2,
              border: 1,
              borderColor: (theme) => alpha(theme.palette.primary.main, 0.22),
              bgcolor: (theme) => alpha(theme.palette.background.paper, 0.5),
              backdropFilter: "blur(8px)",
              color: "text.secondary",
              fontSize: 14,
              cursor: "default",
              // Entrance is staggered so the three read as a sequence
              // rather than appearing as one block.
              animation: `heroRise 480ms ease-out ${index * 90}ms both`,
              transition: "transform .18s ease, border-color .18s ease",
              "&:hover": {
                transform: "translateY(-2px)",
                borderColor: (theme) => alpha(theme.palette.primary.main, 0.55),
              },
              "@keyframes heroRise": {
                from: { opacity: 0, transform: "translateY(10px)" },
                to: { opacity: 1, transform: "translateY(0)" },
              },
              "@media (prefers-reduced-motion: reduce)": {
                animation: "none",
                "&:hover": { transform: "none" },
              },
              "& svg": { color: "primary.main", fontSize: 18 },
            }}
          >
            {highlight.icon}
            <span>{t(highlight.key)}</span>
          </Stack>
        ))}
      </Stack>
    </Box>
  );
}

export default AIHeader;
