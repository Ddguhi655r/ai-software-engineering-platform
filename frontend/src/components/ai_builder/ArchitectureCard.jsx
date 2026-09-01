import {
  Card,
  CardContent,
  Typography,
  Chip,
  Stack,
  Table,
  TableHead,
  TableBody,
  TableRow,
  TableCell,
  Divider,
  Box,
} from "@mui/material";

const METHOD_COLORS = {
  GET: "info",
  POST: "success",
  PUT: "warning",
  PATCH: "warning",
  DELETE: "error",
};

function ArchitectureCard({ architecture }) {
  if (!architecture) return null;

  const {
    layers = [],
    components = [],
    apis = [],
    database,
    relationships = [],
  } = architecture;

  return (
    <Card sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h6" fontWeight="bold" gutterBottom>
          Architecture
        </Typography>

        {layers.length > 0 && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Layers
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {layers.map((layer, index) => (
                <Chip key={index} label={layer.name} sx={{ mb: 1 }} />
              ))}
            </Stack>
          </Box>
        )}

        {components.length > 0 && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Components
            </Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {components.map((component, index) => (
                <Chip
                  key={index}
                  label={component.name}
                  color={component.type === "backend" ? "primary" : "secondary"}
                  variant="outlined"
                  sx={{ mb: 1 }}
                />
              ))}
            </Stack>
          </Box>
        )}

        {apis.length > 0 && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              API Endpoints
            </Typography>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Method</TableCell>
                  <TableCell>Path</TableCell>
                  <TableCell>Description</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {apis.map((api, index) => (
                  <TableRow key={index}>
                    <TableCell>
                      <Chip
                        size="small"
                        label={api.method}
                        color={METHOD_COLORS[api.method] || "default"}
                      />
                    </TableCell>
                    <TableCell sx={{ fontFamily: "monospace" }}>
                      {api.path}
                    </TableCell>
                    <TableCell>{api.description}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        )}

        {database && (database.name || database.engine) && (
          <Box sx={{ mb: 3 }}>
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Database
            </Typography>
            <Typography>
              <strong>{database.engine}</strong>
              {database.name ? ` — ${database.name}` : ""}
            </Typography>
            {database.tables?.length > 0 && (
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
                {database.tables.map((table, index) => (
                  <Chip key={index} size="small" variant="outlined" label={table} sx={{ mb: 1 }} />
                ))}
              </Stack>
            )}
          </Box>
        )}

        {relationships.length > 0 && (
          <>
            <Divider sx={{ my: 2 }} />
            <Typography variant="subtitle2" color="text.secondary" gutterBottom>
              Relationships
            </Typography>
            <Stack spacing={0.5}>
              {relationships.map((rel, index) => (
                <Typography key={index} variant="body2">
                  <strong>{rel.source}</strong> → <strong>{rel.target}</strong>
                  {rel.type ? ` (${rel.type})` : ""}
                </Typography>
              ))}
            </Stack>
          </>
        )}
      </CardContent>
    </Card>
  );
}

export default ArchitectureCard;
