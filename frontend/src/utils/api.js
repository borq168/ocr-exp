import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 60000,
});

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  },
);

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    console.error("API Error:", error);
    return Promise.reject(error);
  },
);

export default {
  // 发票集相关API
  invoiceSets: {
    list: () => api.get("/invoice_sets"),
    create: (data) => api.post("/invoice_sets", data),
    get: (id) => api.get(`/invoice_sets/${id}`),
    getInvoices: (id) => api.get(`/invoice_sets/${id}/invoices`),
    reprocess: (id) => api.post(`/invoice_sets/${id}/reprocess`),
    getRecognitionSummary: (id) =>
      api.get(`/invoice_sets/${id}/recognition_summary`),
    download: async (id) => {
      const response = await axios.get(`/api/invoice_sets/${id}/download`, {
        responseType: 'blob'
      });
      return response.data;
    },
  },

  // 发票相关API
  invoices: {
    upload: (setId, files) => {
      const formData = new FormData();
      formData.append("set_id", setId);
      files.forEach((file) => {
        formData.append("files", file);
      });
      return api.post("/invoices/upload", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
    },
    get: (id) => api.get(`/invoices/${id}`),
    delete: (id) => api.delete(`/invoices/${id}`),
    reprocess: (id) => api.post(`/invoices/${id}/reprocess`),
    updateRecognitionStatus: (id, status) =>
      api.put(`/invoices/${id}/recognition_status?status=${status}`),
  },

  // 审计任务相关API
  auditTasks: {
    create: (data) => api.post("/audit_tasks", data),
    getResults: (taskId) => api.get(`/audit_tasks/${taskId}/results`),
    getBySet: (setId) => api.get(`/invoice_sets/${setId}/audit_tasks`),
    get: (taskId) => api.get(`/audit_tasks/${taskId}`),
  },

  // 审计结果相关API
  auditResults: {
    getBySet: (setId) => api.get(`/invoice_sets/${setId}/audit_results`),
  },

  // 问答相关API
  qa: {
    ask: (data) => api.post("/qa", data),
  },

  // 健康检查
  health: () => api.get("/health"),
};
