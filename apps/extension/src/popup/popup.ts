/** Toolbar popup: sign-in, site permission and a small status panel. */

import { api, errorText, fetchProviders } from "../lib/api";
import { getSettings, saveSettings } from "../lib/settings";
import type { Session } from "../../../../shared/contracts";
import type { ProviderSummary, Settings } from "../lib/types";

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

const statusEl = $("status");
const modePill = $("mode-pill");
const signedOut = $("signed-out");
const signedIn = $("signed-in");
const emailInput = $<HTMLInputElement>("email");
const passwordInput = $<HTMLInputElement>("password");
const siteHost = $("site-host");
const siteState = $("site-state");
const siteToggle = $<HTMLButtonElement>("site-toggle");
const languageSelect = $<HTMLSelectElement>("language");
const reEnable = $<HTMLButtonElement>("re-enable");

let settings: Settings;
let tab: chrome.tabs.Tab | undefined;
let origin = "";
let granted = false;

function setStatus(message: string, kind: "" | "error" | "success" = ""): void {
  statusEl.textContent = message;
  if (kind) statusEl.dataset.kind = kind;
  else delete statusEl.dataset.kind;
}

function openUrl(url: string): void {
  if (url) chrome.tabs.create({ url });
}

async function activeTab(): Promise<chrome.tabs.Tab | undefined> {
  const [current] = await chrome.tabs.query({ active: true, currentWindow: true });
  return current;
}

function updateModePill(): void {
  modePill.hidden = !settings.demoUser;
}

async function renderProviders(): Promise<void> {
  const list = $("provider-list");
  const note = $("provider-note");
  const response = await fetchProviders();
  if (!response.ok) {
    note.textContent = "Could not read the server configuration. Check the server address in Settings.";
    return;
  }
  const data = response.data as ProviderSummary;
  list.innerHTML = "";
  const rows: Array<[string, string]> = [
    ["Speech", `${data.speech.provider} (${data.speech.simulated ? "simulated" : data.speech.configured ? "configured" : "not configured"})`],
    ["Conversation", `${data.llm.provider} (${data.llm.configured ? "configured" : "not configured"})`],
    ["Voice", `${data.tts.provider}${data.tts.configured ? "" : " (browser fallback)"}`],
    ["Document scan", `${data.ocr.provider}${data.ocr.simulated ? " (simulated)" : ""}`],
  ];
  for (const [key, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = key;
    const dd = document.createElement("dd");
    dd.textContent = value;
    list.append(dt, dd);
  }
  note.textContent = "Configured does not mean tested. The microphone requires live speech; demo scans may be simulated. Accuracy has not been benchmarked.";
}

function renderSession(): void {
  const signed = Boolean(settings.token);
  signedOut.hidden = signed;
  signedIn.hidden = !signed;
  if (signed) {
    $("user-name").textContent = settings.userName || "Signed in";
    $("user-email").textContent = settings.userEmail || "";
  }
  updateModePill();
}

async function refreshSite(): Promise<void> {
  tab = await activeTab();
  const url = tab?.url || "";
  siteHost.textContent = url ? new URL(url).host : "This page";
  if (!/^https?:\/\//i.test(url)) {
    siteState.textContent = "ElderEase cannot run on browser or protected pages.";
    siteToggle.disabled = true;
    origin = "";
    return;
  }
  origin = new URL(url).origin;
  granted = await chrome.permissions.contains({ origins: [`${origin}/*`] });
  siteToggle.disabled = false;
  siteToggle.textContent = granted ? "Remove access" : "Allow this site";
  const dismissed = settings.dismissedSites.includes(new URL(url).host);
  reEnable.hidden = !(granted && dismissed);
  siteState.textContent = granted
    ? dismissed
      ? "Allowed, but hidden on this page until you re-enable it."
      : "Allowed — the assistant appears automatically on this site."
    : "Not allowed yet. ElderEase cannot see or fill this page until you allow it.";
}

async function refresh(): Promise<void> {
  settings = await getSettings();
  languageSelect.value = settings.language;
  $("web-link").setAttribute("href", settings.webAppUrl);
  $("open-web").setAttribute("href", settings.webAppUrl);
  renderSession();
  await refreshSite();
  if (settings.token) void renderProviders();
}

async function completeSignIn(session: Session): Promise<void> {
  await saveSettings({
    token: session.access_token,
    userEmail: session.user.email,
    userName: session.user.full_name,
    demoUser: session.demo_user,
  });
  setStatus(`Signed in as ${session.user.email}.`, "success");
  await refresh();
}

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const email = emailInput.value.trim();
  const password = passwordInput.value;
  if (!email || !password) {
    setStatus("Enter your email and password.", "error");
    return;
  }
  setStatus("Signing in…");
  const response = await api("POST", "/v1/auth/login", { json: { email, password } });
  if (!response.ok) {
    setStatus(errorText(response), "error");
    return;
  }
  await completeSignIn(response.data as Session);
});

$("demo").addEventListener("click", async () => {
  setStatus("Starting the demo…");
  const language = languageSelect.value === "auto" ? "en" : languageSelect.value;
  const response = await api("POST", "/v1/auth/demo", { json: { language } });
  if (!response.ok) {
    setStatus(errorText(response), "error");
    return;
  }
  await completeSignIn(response.data as Session);
  setStatus("Demo signed in with fictional sample information. Provider status determines whether services are simulated.", "success");
});

$("sign-out").addEventListener("click", async () => {
  await saveSettings({ token: null, userEmail: null, userName: null, demoUser: false });
  setStatus("Signed out.");
  await refresh();
});

siteToggle.addEventListener("click", async () => {
  if (!origin) return;
  try {
    if (granted) {
      await chrome.permissions.remove({ origins: [`${origin}/*`] });
      await chrome.runtime.sendMessage({ type: "EE_REFRESH_SCRIPTS" });
      setStatus("Access removed for this site.", "success");
    } else {
      const didGrant = await chrome.permissions.request({ origins: [`${origin}/*`] });
      if (!didGrant) {
        setStatus("Permission was not granted, so ElderEase will not run here.", "error");
        return;
      }
      await chrome.runtime.sendMessage({ type: "EE_REFRESH_SCRIPTS" });
      if (tab?.id !== undefined) {
        try {
          await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
        } catch {
          /* the script is registered for future page loads */
        }
      }
      const next = await getSettings();
      await saveSettings({
        dismissedSites: next.dismissedSites.filter((host) => host !== new URL(origin).host),
      });
      setStatus("Allowed. The ElderEase floating button will appear on this site.", "success");
    }
  } catch {
    setStatus("Chrome did not allow that permission change.", "error");
  }
  await refresh();
});

reEnable.addEventListener("click", async () => {
  const host = new URL(origin).host;
  const next = settings.dismissedSites.filter((item) => item !== host);
  await saveSettings({ dismissedSites: next });
  setStatus("ElderEase is enabled again on this site.");
  await refresh();
});

$("toggle-assistant").addEventListener("click", async () => {
  if (!granted) {
    setStatus("Allow this site first.", "error");
    return;
  }
  const response = (await chrome.runtime.sendMessage({
    type: "EE_TOGGLE_TAB",
    tabId: tab?.id,
  })) as { ok: boolean; error?: string };
  if (!response?.ok) {
    setStatus(response?.error || "The assistant could not be shown on this page.", "error");
    return;
  }
  window.close();
});

languageSelect.addEventListener("change", async () => {
  await saveSettings({ language: languageSelect.value as Settings["language"] });
  setStatus("Language preference saved.", "success");
});

$("open-options").addEventListener("click", () => chrome.runtime.openOptionsPage());
$("open-web").addEventListener("click", (event) => {
  event.preventDefault();
  openUrl(settings.webAppUrl);
});

void refresh();
