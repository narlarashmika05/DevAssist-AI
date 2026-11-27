import axios from "axios";

export const TOKEN_KEY = "devassist_token";

// One shared Axios instance for the whole app.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 120000, // LLM answers can take a while
});

// Attach the JWT to every request.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// A 401 on an authenticated call means the token expired or was revoked:
// tell the AuthContext to log out (it listens for this event).
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || "";
    const isAuthCall = url.includes("/auth/login") || url.includes("/auth/register");
    if (error.response?.status === 401 && !isAuthCall && localStorage.getItem(TOKEN_KEY)) {
      window.dispatchEvent(new Event("auth:expired"));
    }
    return Promise.reject(error);
  }
);

// Turn any error into a readable message (backend sends {detail, code}).
export function getErrorMessage(error) {
  const data = error?.response?.data;
  if (data?.code === "VALIDATION_ERROR" && Array.isArray(data.errors) && data.errors.length) {
    return data.errors
      .map((e) => {
        const field = e.loc?.filter((p) => p !== "body").join(".");
        return field ? `${field}: ${e.msg}` : e.msg;
      })
      .join("; ");
  }
  if (data?.detail) {
    return typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
  }
  if (error?.code === "ECONNABORTED") return "Request timed out. Please try again.";
  if (error && !error.response) return "Cannot reach the server. Is the backend running?";
  return error?.message || "Something went wrong";
}

export default api;
