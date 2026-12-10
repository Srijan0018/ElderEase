/** Onboarding + settings page: server, sign-in, least-privilege permissions, voice. */

import { api, errorText } from "../lib/api";
import { getSettings, saveSettings } from "../lib/settings";
import type { Session, TtsResponse } from "../../../../shared/contracts";
import type { Settings } from "../lib/types";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;
const BACKEND = $<HTMLInputElement>("backend-url");
const WEB = $<HTMLInputElement>("web-url");
const CONNECTION = $("connection-result");
const SAVE_NOTE = $("save-note");
const PERMISSION_RESULT = $("permission-result");
const ORIGIN_LIST = $("origin-list");
const RATE = $<HTMLInputElement>("rate");
const RATE_VALUE = $("rate-value");
const LANGUAGE = $<HTMLSelectElement>("language");
const FONT = $<HTMLSelectElement>("font-scale");
const CONTRAST = $<HTMLInputElement>("high-contrast");
const AUTOSHOW = $<HTMLInputElement>("auto-show");
const VOICE_RESULT = $("voice-result");

let settings: Settings;
let saveTimer: number | null = null;

function note(message: string, kind: "" | "error" | "success" = ""): void {
  SAVE_NOTE.textContent = message;
  if (kind) SAVE_NOTE.dataset.kind = kind;
  else delete SAVE_NOTE.dataset.kind;
  if (message) {
    if (saveTimer !== null) window.clearTimeout(saveTimer);
    saveTimer = window.setTimeout(() => {
      SAVE_NOTE.textContent = "";
      delete SAVE_NOTE.dataset.kind;
    }, 4000);
  }
}

async function persist(patch: Partial<Settings>, message = "Saved."): Promise<void> {
  settings = await saveSettings(patch);
  note(message);
}

function renderSession(): void {
  const signed = Boolean(settings.token);
  $("account-signed-out").hidden = signed;
  $("account-signed-in").hidden = !signed;
  $("user-name").textContent = settings.userName || "";
  $("user-email").textContent = settings.userEmail || "";
  $("demo-pill").hidden = !settings.demoUser;
  $("open-web").toggleAttribute("disabled", false);
}

function renderForm(): void {
  BACKEND.value = settings.backendUrl;
  WEB.value = settings.webAppUrl;
  LANGUAGE.value = settings.language;
  RATE.value = String(settings.speechRate);
  RATE_VALUE.textContent = String(settings.speechRate);
  FONT.value = settings.fontScale;
  CONTRAST.checked = settings.highContrast;
  AUTOSHOW.checked = settings.autoShow;
}

function describeProviders(data: Record<string, unknown>): void {
  const providers = $("providers");
  providers.hidden = false;
  providers.innerHTML = "";
  const speech = data.speech as { provider?: string; simulated?: boolean; model?: string; configured?: boolean };
  const llm = data.llm as { provider?: string; configured?: boolean; model?: string };
  const tts = data.tts as { provider?: string; configured?: boolean };
  const ocr = data.ocr as { provider?: string; simulated?: boolean };
  const rows: Array<[string, string]> = [
    ["Demo mode", data.demo_mode ? "Yes — some provider results may be simulated; see below" : "No"],
    ["Speech recognition", `${speech?.provider ?? "?"} (${speech?.simulated ? "simulated" : speech?.configured ? "configured" : "not configured"}) · ${speech?.model ?? ""}`],
    ["Conversation", `${llm?.provider ?? "?"} (${llm?.configured ? "configured" : "not configured"}) · ${llm?.model ?? ""}`],
    ["Speech output", `${tts?.provider ?? "?"}${tts?.configured ? "" : " (browser fallback)"}`],
    ["Document scan", `${ocr?.provider ?? "?"}${ocr?.simulated ? " (simulated)" : ""}`],
  ];
  for (const [key, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = key;
    const dd = document.createElement("dd");
    dd.textContent = value;
    providers.append(dt, dd);
  }
}

async function testConnection(): Promise<void> {
  CONNECTION.textContent = "Testing…";
  delete CONNECTION.dataset.kind;
  await persist({ backendUrl: BACKEND.value.trim().replace(/\/+$/, "") }, "Server address saved.");
  const response = await api("GET", "/v1/providers/status");
  if (!response.ok) {
    CONNECTION.textContent = errorText(response);
    CONNECTION.dataset.kind = "error";
    return;
  }
  CONNECTION.textContent = "Connected to the ElderEase server.";
  CONNECTION.dataset.kind = "success";
  describeProviders(response.data as Record<string, unknown>);
}

async function refreshOrigins(): Promise<void> {
  const response = (await chrome.runtime.sendMessage({ type: "EE_GET_SETTINGS" })) as {
    origins?: string[];
  };
  const origins = response?.origins || [];
  ORIGIN_LIST.innerHTML = "";
  if (!origins.length) {
    const item = document.createElement("li");
    item.className = "help";
    item.textContent = "No websites allowed yet.";
    ORIGIN_LIST.append(item);
  }
  for (const origin of origins) {
    const item = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = origin;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "chip-button";
    remove.textContent = "Remove";
    remove.addEventListener("click", async () => {
      await chrome.permissions.remove({ origins: [origin] });
      await chrome.runtime.sendMessage({ type: "EE_REFRESH_SCRIPTS" });
      PERMISSION_RESULT.textContent = `Access removed for ${origin}.`;
      await refreshOrigins();
    });
    item.append(label, remove);
    ORIGIN_LIST.append(item);
  }

  const broad = origins.some((origin) => origin === "http://*/*" || origin === "https://*/*");
  const modeSelected = $<HTMLInputElement>("mode-selected");
  const modeBroad = $<HTMLInputElement>("mode-broad");
  modeBroad.checked = broad;
  modeSelected.checked = !broad;
  if (broad !== (settings.permissionMode === "broad")) {
    await saveSettings({ permissionMode: broad ? "broad" : origins.length ? "selected" : "none" });
  }
}

async function currentTabOrigin(): Promise<string | null> {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.url || !/^https?:\/\//i.test(tab.url)) return null;
  return new URL(tab.url).origin;
}

$("allow-site").addEventListener("click", async () => {
  const origin = await currentTabOrigin();
  if (!origin) {
    PERMISSION_RESULT.textContent =
      "Open a normal website (http or https) in another tab, then return to this page.";
    PERMISSION_RESULT.dataset.kind = "error";
    return;
  }
  const granted = await chrome.permissions.request({ origins: [`${origin}/*`] });
  if (!granted) {
    PERMISSION_RESULT.textContent = "Permission was not granted.";
    PERMISSION_RESULT.dataset.kind = "error";
    return;
  }
  await chrome.runtime.sendMessage({ type: "EE_REFRESH_SCRIPTS" });
  await saveSettings({ permissionMode: "selected" });
  PERMISSION_RESULT.textContent = `Allowed ${origin}. The assistant will appear on that site.`;
  PERMISSION_RESULT.dataset.kind = "success";
  await refreshOrigins();
});

$("allow-all").addEventListener("click", async () => {
  const granted = await chrome.permissions.request({
    origins: ["https://*/*", "http://*/*"],
  });
  if (!granted) {
    PERMISSION_RESULT.textContent =
      "Broad access was not granted. You can still allow individual websites.";
    PERMISSION_RESULT.dataset.kind = "error";
    return;
  }
  await chrome.runtime.sendMessage({ type: "EE_REFRESH_SCRIPTS" });
  await saveSettings({ permissionMode: "broad" });
  PERMISSION_RESULT.textContent =
    "All normal websites allowed. ElderEase still only reads a page after you tap the microphone.";
  PERMISSION_RESULT.dataset.kind = "success";
  await refreshOrigins();
});

$("remove-all").addEventListener("click", async () => {
  const response = (await chrome.runtime.sendMessage({ type: "EE_GET_SETTINGS" })) as {
    origins?: string[];
  };
  const origins = response?.origins || [];
  if (origins.length) await chrome.permissions.remove({ origins });
  await chrome.runtime.sendMessage({ type: "EE_REFRESH_SCRIPTS" });
  await saveSettings({ permissionMode: "none" });
  PERMISSION_RESULT.textContent = "All website access removed. The assistant will no longer appear.";
  PERMISSION_RESULT.dataset.kind = "success";
  await refreshOrigins();
});

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const email = $<HTMLInputElement>("email").value.trim();
  const password = $<HTMLInputElement>("password").value;
  if (!email || !password) {
    note("Enter your email and password.", "error");
    return;
  }
  const response = await api("POST", "/v1/auth/login", { json: { email, password } });
  if (!response.ok) {
    note(errorText(response), "error");
    return;
  }
  await applySession(response.data as Session);
});

$("demo-signin").addEventListener("click", async () => {
  const language = LANGUAGE.value === "auto" ? "en" : LANGUAGE.value;
  const response = await api("POST", "/v1/auth/demo", { json: { language } });
  if (!response.ok) {
    note(errorText(response), "error");
    return;
  }
  await applySession(response.data as Session);
  note("Demo account uses fictional information. Check provider status for live or simulated services.", "success");
});

async function applySession(session: Session): Promise<void> {
  settings = await saveSettings({
    token: session.access_token,
    userEmail: session.user.email,
    userName: session.user.full_name,
    demoUser: session.demo_user,
    language: session.user.preferred_language,
  });
  LANGUAGE.value = settings.language;
  renderSession();
  note(`Signed in as ${session.user.email}.`, "success");
}

$("sign-out").addEventListener("click", async () => {
  settings = await saveSettings({ token: null, userEmail: null, userName: null, demoUser: false });
  renderSession();
  note("Signed out.");
});

$("open-web").addEventListener("click", () => {
  void chrome.tabs.create({ url: settings.webAppUrl });
});

$("test-voice").addEventListener("click", async () => {
  const samples: Record<string, string> = {
    kn: "ನಮಸ್ಕಾರ. ನಾನು ಎಲ್ಡರ್ಈಸ್. ನಿಮ್ಮ ಅರ್ಜಿ ತುಂಬಲು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.",
    hi: "नमस्ते। मैं एल्डरईज़ हूँ। आपका फ़ॉर्म भरने में मदद करूँगा।",
    en: "Hello. I am ElderEase. I can help you fill this form.",
    auto: "Hello. I am ElderEase. I can help you fill this form.",
  };
  const language = LANGUAGE.value === "auto" ? "en" : LANGUAGE.value;
  VOICE_RESULT.textContent = "Requesting a voice…";
  delete VOICE_RESULT.dataset.kind;
  const response = await api("POST", "/v1/tts/synthesize", {
    json: { text: samples[language], language, speaking_rate: Number(RATE.value) },
  });
  if (!response.ok) {
    VOICE_RESULT.textContent = errorText(response);
    VOICE_RESULT.dataset.kind = "error";
    return;
  }
  const data = response.data as TtsResponse;
  if (data.provider === "google" && data.audio_base64) {
    const audio = new Audio(`data:${data.mime_type};base64,${data.audio_base64}`);
    void audio.play();
    VOICE_RESULT.textContent = `Spoken with ${data.voice_name || "the configured Google voice"}.`;
    VOICE_RESULT.dataset.kind = "success";
    return;
  }
  const voices = window.speechSynthesis?.getVoices?.() || [];
  const match = voices.find((voice) => voice.lang.toLowerCase().startsWith(language));
  if (match) {
    const utterance = new SpeechSynthesisUtterance(samples[language]);
    utterance.voice = match;
    utterance.lang = match.lang;
    utterance.rate = Number(RATE.value);
    window.speechSynthesis.speak(utterance);
    VOICE_RESULT.textContent = `Using your browser voice: ${match.name}.`;
    VOICE_RESULT.dataset.kind = "success";
  } else {
    VOICE_RESULT.textContent =
      data.warning ||
      "No voice was available for this language, so nothing was spoken. The words are shown on screen in the assistant.";
    VOICE_RESULT.dataset.kind = "error";
  }
});

BACKEND.addEventListener("change", async () => {
  await persist({ backendUrl: BACKEND.value.trim().replace(/\/+$/, "") });
});
WEB.addEventListener("change", async () => {
  await persist({ webAppUrl: WEB.value.trim().replace(/\/+$/, "") });
});
LANGUAGE.addEventListener("change", async () => {
  await persist({ language: LANGUAGE.value as Settings["language"] });
});
RATE.addEventListener("input", () => {
  RATE_VALUE.textContent = Number(RATE.value).toFixed(2);
});
RATE.addEventListener("change", async () => {
  await persist({ speechRate: Number(RATE.value) });
});
FONT.addEventListener("change", async () => {
  await persist({ fontScale: FONT.value as Settings["fontScale"] });
});
CONTRAST.addEventListener("change", async () => {
  await persist({ highContrast: CONTRAST.checked });
});
AUTOSHOW.addEventListener("change", async () => {
  await persist({ autoShow: AUTOSHOW.checked });
});
$("mode-selected").addEventListener("change", () => {
  if (($<HTMLInputElement>("mode-selected")).checked) {
    PERMISSION_RESULT.textContent =
      "Choose “Allow the current website” to add only the site you need.";
  }
});
$("mode-broad").addEventListener("change", () => {
  if (($<HTMLInputElement>("mode-broad")).checked) {
    PERMISSION_RESULT.textContent = "Press “Allow all websites” to confirm broad access.";
  }
});
$("test-connection").addEventListener("click", () => void testConnection());

async function init(): Promise<void> {
  settings = await getSettings();
  renderForm();
  renderSession();
  await refreshOrigins();
  if (settings.token) void testConnection();
}

void init();
