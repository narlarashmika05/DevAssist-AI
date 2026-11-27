import api from "./client";

const data = (r) => r.data;

export const authApi = {
  register: (body) => api.post("/auth/register", body).then(data),
  login: (username, password) => api.post("/auth/login", { username, password }).then(data),
  logout: () => api.post("/auth/logout"),
};

export const userApi = {
  me: () => api.get("/users/me").then(data),
  update: (body) => api.patch("/users/me", body).then(data),
  changePassword: (current_password, new_password) =>
    api.put("/users/me/password", { current_password, new_password }),
};

export const chatApi = {
  send: (body) => api.post("/chat", body).then(data),
};

export const codeApi = {
  explain: (body) => api.post("/code/explain", body).then(data),
  debug: (body) => api.post("/code/debug", body).then(data),
  generate: (body) => api.post("/code/generate", body).then(data),
};

export const conversationApi = {
  list: (params) => api.get("/conversations", { params }).then(data),
  get: (id) => api.get(`/conversations/${id}`).then(data),
  messages: (id, params) => api.get(`/conversations/${id}/messages`, { params }).then(data),
  create: (body) => api.post("/conversations", body).then(data),
  update: (id, body) => api.patch(`/conversations/${id}`, body).then(data),
  remove: (id) => api.delete(`/conversations/${id}`),
};

export const folderApi = {
  list: () => api.get("/folders").then(data),
  create: (name) => api.post("/folders", { name }).then(data),
  rename: (id, name) => api.patch(`/folders/${id}`, { name }).then(data),
  remove: (id) => api.delete(`/folders/${id}`),
};

export const documentApi = {
  list: () => api.get("/documents").then(data),
  upload: (file, subject, onUploadProgress) => {
    const form = new FormData();
    form.append("file", file);
    if (subject) form.append("subject", subject);
    return api.post("/documents", form, { onUploadProgress }).then(data);
  },
  remove: (id) => api.delete(`/documents/${id}`),
  search: (body) => api.post("/search", body).then(data),
};

export const analyticsApi = {
  summary: () => api.get("/analytics/summary").then(data),
};

export const healthApi = {
  get: () => api.get("/health").then(data),
};
