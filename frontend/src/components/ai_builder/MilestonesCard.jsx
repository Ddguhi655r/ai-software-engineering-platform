import {
  Card,
  CardContent,
  Typography,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  List,
  ListItem,
  ListItemText,
} from "@mui/material";

import ExpandMoreIcon from "@mui/icons-material/ExpandMore";

function MilestonesCard({ milestones }) {
  if (!milestones?.length) return null;

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>

        <Typography
          variant="h6"
          fontWeight="bold"
          gutterBottom
        >
          Milestones
        </Typography>

        {milestones.map((milestone, index) => (
          <Accordion key={index}>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography fontWeight="bold">
                {milestone.title}
              </Typography>
            </AccordionSummary>

            <AccordionDetails>

              <Typography
                color="text.secondary"
                sx={{ mb: 2 }}
              >
                {milestone.description}
              </Typography>

              <List dense>
                {milestone.tasks?.map((task, i) => (
                  <ListItem key={i}>
                    <ListItemText
                      primary={task.title}
                      secondary={`Priority: ${task.priority}`}
                    />
                  </ListItem>
                ))}
              </List>

            </AccordionDetails>
          </Accordion>
        ))}

      </CardContent>
    </Card>
  );
}

export default MilestonesCard;