import { Box, Typography, Chip, Stack } from "@mui/material";
import FolderIcon from "@mui/icons-material/Folder";
import DescriptionIcon from "@mui/icons-material/Description";

// Builds a nested tree from a flat list of {path: "backend/tasks/models.py", ...}
function buildTree(files) {
  const root = {};
  for (const file of files) {
    const parts = file.path.split("/");
    let node = root;
    parts.forEach((part, i) => {
      const isFile = i === parts.length - 1;
      if (!node[part]) {
        node[part] = isFile ? { __file: file } : { __children: {} };
      }
      if (!isFile) node = node[part].__children;
    });
  }
  return root;
}

function TreeNode({ name, node, depth }) {
  if (node.__file) {
    return (
      <Stack
        direction="row"
        spacing={1}
        alignItems="center"
        sx={{ pl: depth * 2.5, py: 0.25 }}
      >
        <DescriptionIcon fontSize="small" color="action" />
        <Typography variant="body2" sx={{ fontFamily: "monospace" }}>
          {name}
        </Typography>
        {node.__file.generator && (
          <Chip size="small" variant="outlined" label={node.__file.generator} />
        )}
      </Stack>
    );
  }

  return (
    <Box>
      <Stack
        direction="row"
        spacing={1}
        alignItems="center"
        sx={{ pl: depth * 2.5, py: 0.25 }}
      >
        <FolderIcon fontSize="small" color="primary" />
        <Typography variant="body2" fontWeight="bold">
          {name}/
        </Typography>
      </Stack>
      {Object.entries(node.__children).map(([childName, childNode]) => (
        <TreeNode key={childName} name={childName} node={childNode} depth={depth + 1} />
      ))}
    </Box>
  );
}

function FileMapTree({ files }) {
  if (!files?.length) return null;

  const tree = buildTree(files);

  return (
    <Box>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
        {files.length} file(s) planned
      </Typography>
      {Object.entries(tree).map(([name, node]) => (
        <TreeNode key={name} name={name} node={node} depth={0} />
      ))}
    </Box>
  );
}

export default FileMapTree;
