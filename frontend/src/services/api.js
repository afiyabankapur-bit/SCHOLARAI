import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 25000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('scholarai_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const detail =
      error?.response?.data?.detail ||
      error?.response?.data?.message ||
      error?.message ||
      'An unexpected network error occurred.';
    return Promise.reject(new Error(typeof detail === 'string' ? detail : JSON.stringify(detail)));
  }
);

export const authAPI = {
  register: (payload) => api.post('/auth/register', payload).then((r) => r.data),
  login: (payload) => api.post('/auth/login', payload).then((r) => r.data),
  forgotPassword: (payload) => api.post('/auth/forgot-password', payload).then((r) => r.data),
  resetPassword: (payload) => api.post('/auth/reset-password', payload).then((r) => r.data),
  me: () => api.get('/auth/me').then((r) => r.data),
  changePassword: (payload) => api.post('/auth/change-password', payload).then((r) => r.data),
};

export const profileAPI = {
  get: () => api.get('/profile').then((r) => r.data),
  update: (payload) => api.put('/profile', payload).then((r) => r.data),
};

export const scholarshipsAPI = {
  list: (params = {}) => api.get('/scholarships', { params }).then((r) => r.data),
  getById: (id) => api.get(`/scholarships/${id}`).then((r) => r.data),
  savedIds: () => api.get('/scholarships/saved/list').then((r) => r.data),
  toggleSave: (id) => api.post(`/scholarships/${id}/save`).then((r) => r.data),
};

export const recommendationsAPI = {
  predict: () => api.get('/recommendations/predict').then((r) => r.data),
};

export const documentsAPI = {
  list: () => api.get('/documents').then((r) => r.data),
  upload: (formData) =>
    api.post('/documents/verify', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data),
  requestManualReview: (docId, reason) =>
    api.post(`/documents/${docId}/manual-review`, { reason }).then((r) => r.data),
  delete: (docId) => api.delete(`/documents/${docId}`).then((r) => r.data),
};

export const applicationsAPI = {
  list: () => api.get('/applications').then((r) => r.data),
  createOrUpdate: (payload) => api.post('/applications', payload).then((r) => r.data),
  update: (appId, payload) => api.put(`/applications/${appId}`, payload).then((r) => r.data),
  remove: (appId) => api.delete(`/applications/${appId}`).then((r) => r.data),
};

export const notificationsAPI = {
  list: () => api.get('/notifications').then((r) => r.data),
  markRead: (id) => api.post(`/notifications/${id}/read`).then((r) => r.data),
  markAllRead: () => api.post('/notifications/read-all').then((r) => r.data),
};

export const chatbotAPI = {
  history: () => api.get('/chatbot/history').then((r) => r.data),
  ask: (payload) => api.post('/chatbot/ask', payload).then((r) => r.data),
  clearHistory: () => api.delete('/chatbot/history').then((r) => r.data),
};

export const adminAPI = {
  overview: () => api.get('/admin/overview').then((r) => r.data),
  students: () => api.get('/admin/students').then((r) => r.data),
  toggleStudentStatus: (userId) => api.patch(`/admin/students/${userId}/toggle`).then((r) => r.data),
  createScholarship: (payload) => api.post('/admin/scholarships', payload).then((r) => r.data),
  updateScholarship: (id, payload) => api.put(`/admin/scholarships/${id}`, payload).then((r) => r.data),
  deleteScholarship: (id) => api.delete(`/admin/scholarships/${id}`).then((r) => r.data),
  documentsQueue: () => api.get('/admin/documents').then((r) => r.data),
  reviewDocument: (docId, payload) => api.post(`/admin/documents/${docId}/review`, payload).then((r) => r.data),
  broadcastNotification: (payload) => api.post('/admin/notifications/broadcast', payload).then((r) => r.data),
  activityLogs: () => api.get('/admin/activity').then((r) => r.data),
};

export const contactAPI = {
  submit: (payload) => api.post('/contact', payload).then((r) => r.data),
};

export default api;
