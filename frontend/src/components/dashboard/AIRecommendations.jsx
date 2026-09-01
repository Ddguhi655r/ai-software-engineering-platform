import {
  Card,
  CardContent,
  Typography,
  Box,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Divider,
} from "@mui/material";

import LightbulbIcon from "@mui/icons-material/Lightbulb";
import TipsAndUpdatesIcon from "@mui/icons-material/TipsAndUpdates";

export default function AIRecommendations({ results }) {

  const pm = results?.project_manager?.data?.response;

  const recommendations = pm?.recommendations ?? [];

  return (
    <Card elevation={3}>
      <CardContent>

        <Box
          display="flex"
          alignItems="center"
          gap={1}
          mb={2}
        >
          <TipsAndUpdatesIcon color="warning" />

          <Typography variant="h6" fontWeight="bold">
            AI Recommendations
          </Typography>
        </Box>

        <Divider sx={{ mb: 2 }} />

        {recommendations.length === 0 ? (
          <Typography color="text.secondary">
            No recommendations available.
          </Typography>
        ) : (
          <List disablePadding>
            {recommendations.map((item, index) => (
              <ListItem
                key={index}
                alignItems="flex-start"
                sx={{
                  px: 0,
                  py: 1,
                }}
              >
                <ListItemIcon sx={{ minWidth: 36 }}>
                  <LightbulbIcon color="warning" />
                </ListItemIcon>

                <ListItemText
                  primary={
                    typeof item === "string"
                      ? item
                      : item.text || JSON.stringify(item)
                  }
                  primaryTypographyProps={{
                    fontSize: 15,
                    lineHeight: 1.7,
                  }}
                />
              </ListItem>
            ))}
          </List>
        )}

      </CardContent>
    </Card>
  );
}