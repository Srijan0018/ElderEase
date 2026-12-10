/** Extension-local types shared by the background, content script and pages. */

export type Language = "kn" | "en" | "hi";
export type LanguageRequest = Language | "auto";

export interface Settings {
  backendUrl: string;
  webAppUrl: string;
  language: LanguageRequest;
  speechRate: number;
  autoShow: boolean;
  highContrast: boolean;
  fontScale: "normal" | "large" | "xlarge";
  dismissedSites: string[];
  token: string | null;
  userEmail: string | null;
  userName: string | null;
  demoUser: boolean;
  permissionMode: "selected" | "broad" | "none";
  panelPosition?: { left: number; top: number } | null;
}

export const DEFAULT_SETTINGS: Settings = {
  backendUrl: "http://localhost:8000",
  webAppUrl: "http://localhost:5173",
  language: "en",
  speechRate: 0.95,
  autoShow: true,
  highContrast: false,
  fontScale: "normal",
  dismissedSites: [],
  token: null,
  userEmail: null,
  userName: null,
  demoUser: false,
  permissionMode: "none",
  panelPosition: null,
};

export interface ApiRequestMessage {
  type: "EE_API_REQUEST";
  method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  path: string;
  json?: unknown;
  form?: {
    fields: Record<string, string>;
    file?: { name: string; mime: string; base64: string };
  };
}

export interface ApiResponse {
  ok: boolean;
  status: number;
  data: unknown;
  error?: string;
}

export type Message =
  | ApiRequestMessage
  | { type: "EE_GET_SETTINGS" }
  | { type: "EE_SET_SETTINGS"; settings: Partial<Settings> }
  | { type: "EE_REFRESH_SCRIPTS" }
  | { type: "EE_SITE_STATE"; origin: string }
  | { type: "EE_GRANT_SITE"; origin: string }
  | { type: "EE_REVOKE_SITE"; origin: string }
  | { type: "EE_TOGGLE_TAB"; tabId?: number }
  | { type: "EE_OPEN_OPTIONS" }
  | { type: "EE_PING" };

export interface Tab {
  id?: number;
  url?: string;
}

export interface ProviderSummary {
  demo_mode: boolean;
  speech: { provider: string; simulated: boolean; configured: boolean; model: string | null };
  tts: { provider: string; configured: boolean };
  llm: { provider: string; configured: boolean };
  ocr: { provider: string; simulated: boolean };
}

export function originPattern(origin: string): string {
  return `${origin}/*`;
}

export function isSupportedUrl(url: string | undefined): boolean {
  if (!url) return false;
  return /^https?:\/\//i.test(url);
}

export function hostOf(url: string | undefined): string {
  if (!url) return "";
  try {
    return new URL(url).host;
  } catch {
    return "";
  }
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
