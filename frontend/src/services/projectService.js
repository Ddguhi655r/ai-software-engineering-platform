import api from "../api/api";

// ================= Projects =================

export const getProjects = async () => {
  const response = await api.get("/api/projects/");
  return response.data;
};

export const getProject = async (projectId) => {
  const response = await api.get(`/api/projects/${projectId}/`);
  return response.data;
};

export const createProject = async (project) => {
  const response = await api.post("/api/projects/", project);
  return response.data;
};

export const updateProject = async (projectId, project) => {
  const response = await api.put(`/api/projects/${projectId}/`, project);
  return response.data;
};

export const deleteProject = async (projectId) => {
  const response = await api.delete(`/api/projects/${projectId}/`);
  return response.data;
};

// ================= Dashboard =================

export const getDashboard = async (projectId) => {
  const response = await api.get(`/ai/dashboard/${projectId}/`);
  return response.data;
};

// ================= Full AI Analysis =================

export const analyzeProject = async (projectId) => {
  const response = await api.get(`/ai/full-analysis/${projectId}/`);
  return response.data;
};

// ================= AI Analysis =================

export const getProjectAnalysis = async (projectId) => {
  const response = await api.get(`/ai/analyze/${projectId}/`);
  return response.data;
};

// ================= AI Report =================

export const getProjectReport = async (projectId) => {
  const response = await api.get(`/ai/report/${projectId}/`);
  return response.data;
};

// ================= AI Chat =================

export const askAI = async (projectId, question) => {
  const response = await api.get(`/ai/chat/${projectId}/`, {
    params: {
      message: question,
    },
  });

  return response.data.answer;
};

// ================= AI Risks =================

export const getRiskAnalysis = async (projectId) => {
  const response = await api.get(`/ai/risks/${projectId}/`);
  return response.data;
};

// ================= AI Tasks =================

export const getTaskSuggestions = async (projectId) => {
  const response = await api.get(`/ai/tasks/${projectId}/`);
  return response.data;
};

// ================= AI Meeting =================

export const getMeetingSummary = async (projectId, notes) => {
  const response = await api.get(`/ai/meeting/${projectId}/`, {
    params: {
      notes,
    },
  });

  return response.data;
};

// ================= Tasks =================

export const getTasks = async () => {
  const response = await api.get("/api/tasks/");
  return response.data;
};

export const getTask = async (taskId) => {
  const response = await api.get(`/api/tasks/${taskId}/`);
  return response.data;
};

export const createTask = async (task) => {
  const response = await api.post("/api/tasks/", task);
  return response.data;
};

export const updateTask = async (taskId, task) => {
  const response = await api.put(`/api/tasks/${taskId}/`, task);
  return response.data;
};

export const deleteTask = async (taskId) => {
  const response = await api.delete(`/api/tasks/${taskId}/`);
  return response.data;
};

// ================= Risks =================

export const getRisks = async () => {
  const response = await api.get("/api/risks/");
  return response.data;
};

export const getRisk = async (riskId) => {
  const response = await api.get(`/api/risks/${riskId}/`);
  return response.data;
};

export const createRisk = async (risk) => {
  const response = await api.post("/api/risks/", risk);
  return response.data;
};

export const updateRisk = async (riskId, risk) => {
  const response = await api.put(`/api/risks/${riskId}/`, risk);
  return response.data;
};

export const deleteRisk = async (riskId) => {
  const response = await api.delete(`/api/risks/${riskId}/`);
  return response.data;
};

// ================= Milestones =================

export const getMilestones = async () => {
  const response = await api.get("/api/milestones/");
  return response.data;
};

export const getMilestone = async (milestoneId) => {
  const response = await api.get(`/api/milestones/${milestoneId}/`);
  return response.data;
};

export const createMilestone = async (milestone) => {
  const response = await api.post("/api/milestones/", milestone);
  return response.data;
};

export const updateMilestone = async (milestoneId, milestone) => {
  const response = await api.put(
    `/api/milestones/${milestoneId}/`,
    milestone
  );
  return response.data;
};

export const deleteMilestone = async (milestoneId) => {
  const response = await api.delete(
    `/api/milestones/${milestoneId}/`
  );
  return response.data;
};

// ================= Meetings =================

export const getMeetings = async () => {
  const response = await api.get("/api/meetings/");
  return response.data;
};

export const getMeeting = async (meetingId) => {
  const response = await api.get(`/api/meetings/${meetingId}/`);
  return response.data;
};

export const createMeeting = async (meeting) => {
  const response = await api.post("/api/meetings/", meeting);
  return response.data;
};

export const updateMeeting = async (meetingId, meeting) => {
  const response = await api.put(
    `/api/meetings/${meetingId}/`,
    meeting
  );
  return response.data;
};

export const deleteMeeting = async (meetingId) => {
  const response = await api.delete(
    `/api/meetings/${meetingId}/`
  );
  return response.data;
};

// ================= Reports =================

export const getReports = async () => {
  const response = await api.get("/api/reports/");
  return response.data;
};

export const getReport = async (reportId) => {
  const response = await api.get(`/api/reports/${reportId}/`);
  return response.data;
};

export const createReport = async (report) => {
  const response = await api.post("/api/reports/", report);
  return response.data;
};

export const updateReport = async (reportId, report) => {
  const response = await api.put(
    `/api/reports/${reportId}/`,
    report
  );
  return response.data;
};

export const deleteReport = async (reportId) => {
  const response = await api.delete(
    `/api/reports/${reportId}/`
  );
  return response.data;
};