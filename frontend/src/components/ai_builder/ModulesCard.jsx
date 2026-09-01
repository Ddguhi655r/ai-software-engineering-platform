import {
  Card,
  CardContent,
  Typography,
  List,
  ListItem,
  ListItemText,
} from "@mui/material";

function ModulesCard({ modules }) {
  if (!modules?.length) return null;

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>

        <Typography
          variant="h6"
          fontWeight="bold"
          gutterBottom
        >
          Modules
        </Typography>

        <List>
          {modules.map((module, index) => (
            <ListItem key={index}>
              <ListItemText
                primary={module.name}
                secondary={module.description}
              />
            </ListItem>
          ))}
        </List>

      </CardContent>
    </Card>
  );
}

export default ModulesCard;