const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export function getStoredToken(): string | null {
  return localStorage.getItem("qa_access_token");
}

export function setStoredTokens(access: string, refresh: string) {
  localStorage.setItem("qa_access_token", access);
  localStorage.setItem("qa_refresh_token", refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem("qa_access_token");
  localStorage.removeItem("qa_refresh_token");
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed with status ${res.status}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}
