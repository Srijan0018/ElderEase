/** Browser API client. All requests carry the bearer token; secrets stay server-side. */

const RAW_BASE = (import.meta.env.VITE_BACKEND_URL as string | undefined) || "";
export const API_BASE = RAW_BASE.replace(/\/+$/, "") || "/api";
export const DEMO_SITE_URL =
  (import.meta.env.VITE_DEMO_SITE_URL as string | undefined) || "http://localhost:5174";

const TOKEN_KEY = "elderease.access_token";
const DEMO_KEY = "elderease.demo_user";

export const tokenStore = {
  get(): string | null {
    try {
      return window.localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set(token: string, demoUser: boolean): void {
    window.localStorage.setItem(TOKEN_KEY, token);
    window.localStorage.setItem(DEMO_KEY, demoUser ? "1" : "0");
  },
  demoUser(): boolean {
    return window.localStorage.getItem(DEMO_KEY) === "1";
  },
  clear(): void {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(DEMO_KEY);
  },
};

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  json?: unknown;
  form?: FormData;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const url = `${API_BASE}${path.startsWith("/") ? path : `/${path}`}`;
  const headers: Record<string, string> = { Accept: "application/json" };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let body: BodyInit | undefined;
  if (options.form) body = options.form;
  else if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  }

  let response: Response;
  try {
    response = await fetch(url, { method: options.method || "GET", headers, body });
  } catch {
    throw new ApiError(
      0,
      "The ElderEase server could not be reached. Check that the backend is running."
    );
  }

  if (response.status === 204) return undefined as T;

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!response.ok) {
    if (response.status === 401 && token) {
      tokenStore.clear();
      window.dispatchEvent(new CustomEvent("elderease:unauthorized"));
    }
    const detail =
      data && typeof data === "object" && "detail" in data
        ? String((data as { detail: unknown }).detail)
        : `Request failed (${response.status}).`;
    throw new ApiError(response.status, detail);
  }
  return data as T;
}

export async function requestBlob(path: string): Promise<Blob> {
  const token = tokenStore.get();
  const response = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!response.ok) throw new ApiError(response.status, "The file could not be opened.");
  return response.blob();
}

export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
}
