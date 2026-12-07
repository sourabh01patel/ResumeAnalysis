import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("resumeiq_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname;
      if (path !== "/login" && path !== "/register" && path !== "/") {
        localStorage.removeItem("resumeiq_token");
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  register: (data) => apiClient.post("/api/auth/register", data),
  login: (data) => apiClient.post("/api/auth/login", data),
  me: () => apiClient.get("/api/auth/me"),
  updateProfile: (data) => apiClient.put("/api/auth/me", data),
};

export const resumeApi = {
  upload: (file) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiClient.post("/api/resumes/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  list: () => apiClient.get("/api/resumes"),
  get: (id) => apiClient.get(`/api/resumes/${id}`),
  updateText: (id, extracted_text) =>
    apiClient.put(`/api/resumes/${id}`, { extracted_text }),
  remove: (id) => apiClient.delete(`/api/resumes/${id}`),
};

export const analysisApi = {
  analyze: (data) => apiClient.post("/api/analysis/analyze", data),
  reanalyze: (id) => apiClient.post(`/api/analysis/${id}/reanalyze`),
  dashboard: () => apiClient.get("/api/analysis/dashboard"),
  history: () => apiClient.get("/api/analysis/history"),
  get: (id) => apiClient.get(`/api/analysis/${id}`),
  remove: (id) => apiClient.delete(`/api/analysis/${id}`),
  downloadPdf: (id) =>
    apiClient.get(`/api/reports/${id}/pdf`, { responseType: "blob" }),
};

export const chatApi = {
  assist: (data) => apiClient.post("/api/chat/assist", data),
};

export default apiClient;
