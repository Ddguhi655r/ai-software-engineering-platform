import { useMemo } from "react";
import { Box, Typography, Chip, Stack } from "@mui/material";
import FolderIcon from "@mui/icons-material/Folder";
import DescriptionIcon from "@mui/icons-material/Description";

function buildTree(files) {
  const root = {};

  for (const file of files) {
    const parts = file.path.split("/");
    let node = root;
    parts.forEach((part, index) => {
      if (index === parts.length - 1) {
        node.__files = node.__files || [];
        node.__files.push(file);
      } else {
        node[part] = node[part] || {};
        node = node[part];
      }
    });
  }

  return root;
}

function TreeNode({ node, depth }) {
  const folders = Object.keys(node).filter((k) => k !== "__files");
  const files = node.__files || [];

  return (
    <>
      {folders.map((folder) => (
        <Box key={folder} sx={{ ml: depth * 2 }}>
          <Stack direction="row" spacing={0.5} alignItems="center" sx={{ py: 0.25 }}>
            <FolderIcon fontSize="small" color="action" />
            <Typography variant="body2" fontWeight="bold">
              {folder}/
            </Typography>
          </Stack>
          <TreeNode node={node[folder]} depth={depth + 1} />
        </Box>
      ))}
      {files.map((file) => (
        <Stack
          key={file.path}
          direction="row"
          spacing={0.5}
          alignItems="center"
          sx={{ ml: depth * 2 + 2.5, py: 0.25 }}
        >
          <DescriptionIcon fontSize="small" color="disabled" />
          <Typography variant="body2" sx={{ fontFamily: "monospace" }}>
            {file.path.split("/").pop()}
          </Typography>
          {file.generator && (
            <Chip size="small" label={file.generator} variant="outlined" />
          )}
        </Stack>
      ))}
    </>
  );
}

function FileMapTree({ files = [] }) {
  const tree = useMemo(() => buildTree(files), [files]);

  if (!files.length) {
    return <Typography color="text.secondary">No files planned yet.</Typography>;
  }

  return (
    <Box>
      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 1 }}>
        {files.length} file(s) planned
      </Typography>
      <TreeNode node={tree} depth={0} />
    </Box>
  );
}

export default FileMapTree;
