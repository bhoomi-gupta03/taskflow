// All communication with the FastAPI backend lives in this one file.
const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const TOKEN_KEY = "taskflow_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (response.status === 204) return null;

  let data = null;
  try {
    data = await response.json();
  } catch {
    // The response had no JSON body.
  }

  if (!response.ok) {
    const detail = data && data.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join(", ")
      : detail || `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}

export const api = {
  register: (email, password) => request("/auth/register", { method: "POST", body: { email, password } }),
  login: (email, password) => request("/auth/login", { method: "POST", body: { email, password } }),
  me: () => request("/auth/me"),
  stats: () => request("/tasks/stats"),
  listTasks: ({ status, q, page }) => {
    const params = new URLSearchParams({ page: String(page), page_size: "6" });
    if (status) params.set("status", status);
    if (q) params.set("q", q);
    return request(`/tasks?${params.toString()}`);
  },
  createTask: (task) => request("/tasks", { method: "POST", body: task }),
  changeStatus: (id, status, reviewNote) =>
    request(`/tasks/${id}/status`, { method: "PATCH", body: { status, review_note: reviewNote || null } }),
  deleteTask: (id) => request(`/tasks/${id}`, { method: "DELETE" }),
};
