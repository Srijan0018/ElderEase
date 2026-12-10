/** chrome.storage helpers (never store page content or documents here). */

import { DEFAULT_SETTINGS, type Settings } from "./types";

const KEY = "elderease_settings_v1";

export async function getSettings(): Promise<Settings> {
  const stored = await chrome.storage.local.get(KEY);
  const raw = stored[KEY] as Partial<Settings> | undefined;
  return { ...DEFAULT_SETTINGS, ...(raw || {}) };
}

export async function saveSettings(patch: Partial<Settings>): Promise<Settings> {
  const current = await getSettings();
  const next: Settings = { ...current, ...patch };
  await chrome.storage.local.set({ [KEY]: next });
  return next;
}

export async function clearSession(): Promise<Settings> {
  return saveSettings({ token: null, userEmail: null, userName: null, demoUser: false });
}

export function onSettingsChanged(callback: (settings: Settings) => void): () => void {
  const listener = (
    changes: Record<string, chrome.storage.StorageChange>,
    areaName: string
  ) => {
    if (areaName !== "local" || !changes[KEY]) return;
    callback({ ...DEFAULT_SETTINGS, ...(changes[KEY].newValue || {}) });
  };
  chrome.storage.onChanged.addListener(listener);
  return () => chrome.storage.onChanged.removeListener(listener);
}
