/**
 * ElderEase AI — MV3 service worker.
 *
 * Responsibilities:
 *  - persist settings/session (chrome.storage.local);
 *  - proxy API calls so page CORS never sees tokens/audio;
 *  - register the floating assistant as a *dynamic* content script, only for
 *    origins the user has explicitly granted;
 *  - survive service-worker suspension: every handler re-reads storage and the
 *    content-script registrations are persisted by Chrome.
 */

import { getSettings, saveSettings } from "./lib/settings";
import type { ApiRequestMessage, ApiResponse, Message, Settings } from "./lib/types";

const SCRIPT_ID = "elderease-assistant";

function sanitizeBase(url: string): string {
  const value = (url || "").trim().replace(/\/+$/, "");
  if (!/^https?:\/\/[^\s]+$/i.test(value)) return "";
  return value;
}

function base64ToBytes(base64: string): Uint8Array {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
  return bytes;
}

async function grantedOrigins(): Promise<string[]> {
  const permissions = await chrome.permissions.getAll();
  return (permissions.origins || []).filter((origin) => /^https?:\/\//i.test(origin));
}

async function syncContentScripts(): Promise<string[]> {
  try {
    const registered = await chrome.scripting.getRegisteredContentScripts();
    if (registered.some((script) => script.id === SCRIPT_ID)) {
      await chrome.scripting.unregisterContentScripts({ ids: [SCRIPT_ID] });
    }
    const origins = await grantedOrigins();
    if (origins.length === 0) return [];
    await chrome.scripting.registerContentScripts([
      {
        id: SCRIPT_ID,
        matches: origins,
        js: ["content.js"],
        runAt: "document_idle",
        allFrames: false,
        persistAcrossSessions: true,
      },
    ]);
    return origins;
  } catch (error) {
    console.warn("ElderEase could not register the assistant content script.", error);
    return [];
  }
}

async function performApi(message: ApiRequestMessage, settings: Settings): Promise<ApiResponse> {
  const base = sanitizeBase(settings.backendUrl);
  if (!base) {
    return {
      ok: false,
      status: 0,
      data: null,
      error: "Set the ElderEase server address in the extension settings.",
    };
  }
  const url = `${base}${message.path.startsWith("/") ? message.path : `/${message.path}`}`;
  const headers: Record<string, string> = {};
  if (settings.token) headers.Authorization = `Bearer ${settings.token}`;
  let body: BodyInit | undefined;

  if (message.form) {
    const form = new FormData();
    for (const [key, value] of Object.entries(message.form.fields)) form.append(key, value);
    if (message.form.file) {
      const bytes = base64ToBytes(message.form.file.base64);
      form.append(
        "file",
        new Blob([bytes as unknown as BlobPart], { type: message.form.file.mime }),
        message.form.file.name
      );
    }
    body = form;
  } else if (message.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(message.json);
  }

  try {
    const response = await fetch(url, { method: message.method, headers, body });
    const text = await response.text();
    let data: unknown = null;
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = text;
      }
    }
    return { ok: response.ok, status: response.status, data };
  } catch {
    return {
      ok: false,
      status: 0,
      data: null,
      error: `Could not reach the ElderEase server at ${base}. Check that it is running and the address is correct.`,
    };
  }
}

async function canAccessUrl(url: string | undefined): Promise<boolean> {
  if (!url || !/^https?:\/\//i.test(url)) return false;
  const target = new URL(url).origin;
  const origins = await grantedOrigins();
  return origins.some((pattern) => {
    if (pattern === "<all_urls>" || pattern === "*://*/*") return true;
    if (pattern.endsWith("/*")) {
      const prefix = pattern.slice(0, -1);
      return `${target}/`.startsWith(prefix) || target === pattern.replace("/*", "");
    }
    return false;
  });
}

async function toggleOnTab(tabId: number | undefined, url: string | undefined): Promise<{ ok: boolean; error?: string }> {
  if (tabId === undefined) return { ok: false, error: "No active tab." };
  if (!(await canAccessUrl(url))) {
    return {
      ok: false,
      error: "ElderEase does not have permission for this site yet. Open Settings and allow this website.",
    };
  }
  try {
    return (await chrome.tabs.sendMessage(tabId, { type: "EE_TOGGLE" })) as { ok: boolean };
  } catch {
    try {
      await chrome.scripting.executeScript({ target: { tabId }, files: ["content.js"] });
      await new Promise((resolve) => setTimeout(resolve, 250));
      return (await chrome.tabs.sendMessage(tabId, { type: "EE_TOGGLE" })) as { ok: boolean };
    } catch {
      return { ok: false, error: "The assistant cannot appear on this page (browser or protected page)." };
    }
  }
}

async function handleMessage(message: Message, sender: chrome.runtime.MessageSender): Promise<unknown> {
  const settings = await getSettings();

  switch (message.type) {
    case "EE_PING":
      return { ok: true, version: chrome.runtime.getManifest().version };

    case "EE_GET_SETTINGS":
      return { ok: true, settings, origins: await grantedOrigins() };

    case "EE_SET_SETTINGS": {
      const next = await saveSettings(message.settings);
      return { ok: true, settings: next };
    }

    case "EE_API_REQUEST":
      return performApi(message, settings);

    case "EE_REFRESH_SCRIPTS":
      return { ok: true, origins: await syncContentScripts() };

    case "EE_SITE_STATE": {
      const origins = await grantedOrigins();
      return {
        ok: true,
        granted: origins.some((pattern) => {
          if (pattern === "<all_urls>" || pattern === "*://*/*") return true;
          if (!pattern.endsWith("/*")) return false;
          return message.origin === pattern.replace("/*", "") || `${message.origin}/`.startsWith(pattern.slice(0, -1));
        }),
        origins,
      };
    }

    case "EE_GRANT_SITE":
      return { ok: true, origins: await syncContentScripts() };

    case "EE_REVOKE_SITE": {
      try {
        await chrome.permissions.remove({ origins: [`${message.origin}/*`] });
      } catch {
        /* origin may have come from a broader grant */
      }
      const origins = await syncContentScripts();
      return { ok: true, origins };
    }

    case "EE_TOGGLE_TAB": {
      const tabId = message.tabId ?? sender.tab?.id;
      let url = sender.tab?.url;
      if (tabId !== undefined && !url) {
        try {
          url = (await chrome.tabs.get(tabId)).url;
        } catch {
          url = undefined;
        }
      }
      return toggleOnTab(tabId, url);
    }

    case "EE_OPEN_OPTIONS":
      await chrome.runtime.openOptionsPage();
      return { ok: true };

    default:
      return { ok: false, error: "Unknown ElderEase message." };
  }
}

chrome.runtime.onMessage.addListener((message: Message, sender, sendResponse) => {
  handleMessage(message, sender)
    .then((response) => sendResponse(response))
    .catch((error) => {
      console.warn("ElderEase background error", error);
      sendResponse({ ok: false, status: 0, data: null, error: "ElderEase hit an unexpected error." });
    });
  return true;
});

chrome.runtime.onInstalled.addListener(async (details) => {
  await getSettings();
  await syncContentScripts();
  if (details.reason === "install") {
    await chrome.runtime.openOptionsPage();
  }
});

chrome.runtime.onStartup.addListener(() => {
  void syncContentScripts();
});

chrome.permissions.onAdded.addListener(() => {
  void syncContentScripts();
});
chrome.permissions.onRemoved.addListener(() => {
  void syncContentScripts();
});

chrome.commands.onCommand.addListener(async (command) => {
  if (command !== "toggle-assistant") return;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  await toggleOnTab(tab?.id, tab?.url);
});
