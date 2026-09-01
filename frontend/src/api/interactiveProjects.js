import api from "./api";

const BASE = "/api/ai/interactive/projects";

export async function createProject(idea) {
  const res = await api.post(`${BASE}/`, { idea });
  return res.data;
}

export async function getProject(projectId) {
  const res = await api.get(`${BASE}/${projectId}/`);
  return res.data;
}

export async function getAgentHistory(projectId) {
  const res = await api.get(`${BASE}/${projectId}/agents/`);
  return res.data;
}

export async function regenerateAgent(projectId, agentName) {
  const res = await api.post(`${BASE}/${projectId}/agents/${agentName}/regenerate/`);
  return res.data;
}

export async function editAgent(projectId, agentName, outputData) {
  const res = await api.patch(`${BASE}/${projectId}/agents/${agentName}/edit/`, {
    output_data: outputData,
  });
  return res.data;
}

export async function acceptAgent(projectId, agentName) {
  const res = await api.post(`${BASE}/${projectId}/agents/${agentName}/accept/`);
  return res.data;
}

export async function generateProject(projectId) {
  const res = await api.post(`${BASE}/${projectId}/generate/`);
  return res.data;
}
