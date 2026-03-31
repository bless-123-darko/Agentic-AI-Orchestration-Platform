const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type RequestOptions = RequestInit & { params?: Record<string, string> };

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { params, ...init } = options;
  const url = new URL(path.startsWith("http") ? path : `${API_BASE}${path}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
  }
  const res = await fetch(url.toString(), {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...init.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail));
  }
  return res.json() as Promise<T>;
}

export interface User {
  id: string;
  email: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export const authApi = {
  register: (email: string, password: string) =>
    request<User>(`/api/auth/register`, {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  login: (email: string, password: string) =>
    request<TokenResponse>(`/api/auth/login`, {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  logout: () =>
    request<{ message: string }>(`/api/auth/logout`, { method: "POST" }),

  refresh: () =>
    request<TokenResponse>(`/api/auth/refresh`, { method: "POST" }),

  me: () =>
    request<User>(`/api/auth/me`),
};

export interface Project {
  id: string;
  name: string;
  owner_id: string;
}

export interface Workflow {
  id: string;
  project_id: string;
  name: string;
  definition: { nodes: unknown[]; edges: unknown[]; viewport?: unknown };
  version: number;
}

export const projectsApi = {
  list: () => request<Project[]>(`/api/projects`),
  get: (id: string) => request<Project>(`/api/projects/${id}`),
  create: (name: string) =>
    request<Project>(`/api/projects`, {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  update: (id: string, name: string) =>
    request<Project>(`/api/projects/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }),
  delete: (id: string) =>
    request<{ message: string }>(`/api/projects/${id}`, { method: "DELETE" }),
};

export const workflowsApi = {
  list: (projectId: string) =>
    request<Workflow[]>(`/api/workflows?project_id=${projectId}`),
  get: (id: string) => request<Workflow>(`/api/workflows/${id}`),
  create: (projectId: string, name: string) =>
    request<Workflow>(`/api/workflows`, {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, name }),
    }),
  update: (id: string, data: { name?: string; definition?: Workflow["definition"] }) =>
    request<Workflow>(`/api/workflows/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  delete: (id: string) =>
    request<{ message: string }>(`/api/workflows/${id}`, { method: "DELETE" }),
  trigger: (workflowId: string, inputPayload?: object) =>
    request<{ run_id: string; status: string }>(`/api/workflows/${workflowId}/trigger`, {
      method: "POST",
      body: JSON.stringify({ input_payload: inputPayload ?? null }),
    }),
};

export interface Run {
  id: string;
  workflow_id: string;
  user_id: string | null;
  status: string;
  started_at: string;
  completed_at: string | null;
  total_tokens: number | null;
  total_cost_usd: number | null;
}

export const runsApi = {
  get: (id: string) => request<Run>(`/api/runs/${id}`),
  approve: (id: string) => request<{ message: string }>(`/api/runs/${id}/approve`, { method: "POST" }),
  reject: (id: string) => request<{ message: string }>(`/api/runs/${id}/reject`, { method: "POST" }),
  edit: (id: string, modifiedInput: object) =>
    request<{ message: string }>(`/api/runs/${id}/edit`, {
      method: "POST",
      body: JSON.stringify({ modified_input: modifiedInput }),
    }),
};
