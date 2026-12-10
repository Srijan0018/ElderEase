/**
 * Content-script/popup/options → background API bridge.
 *
 * All network calls happen in the MV3 service worker so that page CORS rules
 * never see the audio, profile data or bearer token.
 */

import type { ApiResponse } from "./types";

export async function api(
  method: "GET" | "POST" | "PUT" | "PATCH" | "DELETE",
  path: string,
  options: { json?: unknown; form?: { fields: Record<string, string>; file?: { name: string; mime: string; base64: string } } } = {}
): Promise<ApiResponse> {
  const message = {
    type: "EE_API_REQUEST",
    method,
    path,
    json: options.json,
    form: options.form,
  };
  const response = (await chrome.runtime.sendMessage(message)) as ApiResponse | undefined;
  if (!response) {
    return { ok: false, status: 0, data: null, error: "The ElderEase background service did not respond." };
  }
  return response;
}

export function errorText(response: ApiResponse): string {
  if (response.error) return response.error;
  const data = response.data as { detail?: string } | null;
  if (data && typeof data.detail === "string") return data.detail;
  if (response.status === 0) return "Could not reach the ElderEase server. Is it running?";
  if (response.status === 401) return "Your session has expired. Please sign in again from the ElderEase extension.";
  if (response.status === 429) return "Too many requests. Please wait a moment.";
  return `ElderEase returned an error (${response.status}). Please try again.`;
}

export async function fetchProviders(): Promise<ApiResponse> {
  return api("GET", "/v1/providers/status");
}

export async function checkHealth(): Promise<{ ok: boolean; status: number; data: unknown }> {
  return api("GET", "/v1/health");
}
