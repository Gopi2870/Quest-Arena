const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  detail: string;
  code?: string;
  requestId?: string;

  constructor(status: number, detail: string, code?: string, requestId?: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.code = code;
    this.requestId = requestId;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem("qa_access_token");
}

export function getStoredRefreshToken(): string | null {
  return localStorage.getItem("qa_refresh_token");
}

export function setStoredTokens(access: string, refresh: string) {
  localStorage.setItem("qa_access_token", access);
  localStorage.setItem("qa_refresh_token", refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem("qa_access_token");
  localStorage.removeItem("qa_refresh_token");
}

let refreshInFlight: Promise<string | null> | null = null;

async function attemptTokenRefresh(): Promise<string | null> {
  const refresh = getStoredRefreshToken();
  if (!refresh) return null;

  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refresh }),
        });
        if (!res.ok) {
          clearStoredTokens();
          return null;
        }
        const data = (await res.json()) as { access_token: string; refresh_token: string };
        setStoredTokens(data.access_token, data.refresh_token);
        return data.access_token;
      } catch {
        clearStoredTokens();
        return null;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

const responseCache = new Map<string, { expiresAt: number; data: unknown }>();

export function invalidateCachePrefix(prefix: string) {
  for (const key of responseCache.keys()) {
    if (key.startsWith(prefix)) {
      responseCache.delete(key);
    }
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  _retried = false
): Promise<T> {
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

  if (res.status === 401 && !_retried && !path.startsWith("/auth/login") && !path.startsWith("/auth/refresh")) {
    const newAccess = await attemptTokenRefresh();
    if (newAccess) {
      return apiRequest<T>(path, options, true);
    }
  }

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = body.detail || body.message || `Request failed with status ${res.status}`;
    throw new ApiError(res.status, detail, body.code, res.headers.get("X-Request-ID") || undefined);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export async function getCachedRequest<T>(path: string, ttlMs = 15_000): Promise<T> {
  const now = Date.now();
  const cached = responseCache.get(path);
  if (cached && cached.expiresAt > now) {
    return cached.data as T;
  }
  const data = await apiRequest<T>(path);
  responseCache.set(path, { expiresAt: now + ttlMs, data });
  return data;
}
