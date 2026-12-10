/**
 * ElderEase floating assistant (content script, isolated world + shadow DOM).
 *
 * The assistant never records without a tap, never speaks a fabricated voice,
 * never submits a form and never ticks a declaration. It fills only values the
 * user has ticked in the review list, using the deterministic filler in fill.ts.
 */

import assistantCss from "./assistant.css";
import { buildPageContext, collectFields } from "./inspect";
import { captureUndo, fillField, undoFill, type UndoEntry } from "./fill";
import { blobToBase64, VoiceRecorder } from "../lib/speech";
import { api, errorText } from "../lib/api";
import { speak, stopSpeaking } from "../lib/tts";
import { getSettings, onSettingsChanged, saveSettings } from "../lib/settings";
import type { Settings } from "../lib/types";
import type {
  ApproveResponse,
  FieldProposal,
  FillResultResponse,
  Language,
  OcrResponse,
  PageContext,
  VoiceTurnResponse,
} from "../../../../shared/contracts";

const HOST_ID = "elderease-root";

const STATE_LABELS: Record<string, Record<"kn" | "en" | "hi", string>> = {
  recognized: { en: "Speech recognized", kn: "ಮಾತು ಗುರುತಿಸಲಾಗಿದೆ", hi: "आवाज़ पहचानी गई" },
  idle: { en: "Ready", kn: "ಸಿದ್ಧ", hi: "तैयार" },
  listening: { en: "Listening", kn: "ಕೇಳುತ್ತಿದೆ", hi: "सुन रहा है" },
  transcribing: { en: "Processing speech", kn: "ಆಲಿಸುತ್ತಿದೆ", hi: "सुन रहा है" },
  understanding: { en: "Processing request", kn: "ಅರ್ಥ ಮಾಡಿಕೊಳ್ಳುತ್ತಿದೆ", hi: "समझ रहा है" },
  inspecting_page: { en: "Reading page", kn: "ಪುಟ ಓದುತ್ತಿದೆ", hi: "पेज पढ़ रहा है" },
  mapping: { en: "Matching details", kn: "ಮಾಹಿತಿ ಹೊಂದಿಸುತ್ತಿದೆ", hi: "जानकारी मिला रहा है" },
  awaiting_confirmation: { en: "Waiting for confirmation", kn: "ಮೌಲ್ಯ ಪರಿಶೀಲಿಸಿ", hi: "मान जाँचें" },
  explained: { en: "Explained", kn: "ವಿವರಿಸಲಾಗಿದೆ", hi: "समझाया" },
  needs_clarification: { en: "Your turn", kn: "ನಿಮ್ಮ ಸರದಿ", hi: "आपकी बारी" },
  filling: { en: "Filling", kn: "ಭರ್ತಿ ಮಾಡುತ್ತಿದೆ", hi: "भर रहा है" },
  completed: { en: "Completed — check the form", kn: "ಮುಗಿಯಿತು — ಪರಿಶೀಲಿಸಿ", hi: "हो गया — जाँचें" },
  cancelled: { en: "Stopped", kn: "ನಿಲ್ಲಿಸಲಾಗಿದೆ", hi: "रुका" },
  error: { en: "Error", kn: "ಸಮಸ್ಯೆ", hi: "समस्या" },
};

const STATUS_LABELS: Record<string, Record<"kn" | "en" | "hi", string>> = {
  proposed: { en: "From your saved information", kn: "ನಿಮ್ಮ ಮಾಹಿತಿಯಿಂದ", hi: "आपकी जानकारी से" },
  missing: { en: "Needs your input", kn: "ನಿಮ್ಮ ಮಾಹಿತಿ ಬೇಕು", hi: "आपकी जानकारी चाहिए" },
  uncertain: { en: "Please check", kn: "ಪರಿಶೀಲಿಸಿ", hi: "जाँचें" },
  existing_value: { en: "Already filled", kn: "ಈಗಾಗಲೇ ಭರ್ತಿ", hi: "पहले से भरा" },
  blocked: { en: "You must do this", kn: "ನೀವೇ ಮಾಡಬೇಕು", hi: "आपको खुद करना है" },
  unsupported: { en: "Fill yourself", kn: "ನೀವೇ ಭರ್ತಿ ಮಾಡಿ", hi: "आप खुद भरें" },
};

function icon(name: "mic" | "close" | "minus"): string {
  if (name === "mic") {
    return `<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z" fill="currentColor"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`;
  }
  return "";
}

function t(map: Record<string, Record<"kn" | "en" | "hi", string>>, key: string, language: Language): string {
  return map[key]?.[language] || map[key]?.en || key;
}

class Assistant {
  private shadow: ShadowRoot;
  private settings!: Settings;
  private language: Language = "en";
  private recorder: VoiceRecorder | null = null;
  private captureGeneration = 0;
  private taskId: string | null = null;
  private proposals: FieldProposal[] = [];
  private undoEntries: UndoEntry[] = [];
  private lastMessage = "";
  private lastLanguage: Language = "en";
  private busy = false;
  private dismissed = false;
  private demoMode = false;
  private signedIn = false;

  private panel!: HTMLElement;
  private launcher!: HTMLButtonElement;
  private stateChip!: HTMLElement;
  private demoNote!: HTMLElement;
  private signinNote!: HTMLElement;
  private languageSelect!: HTMLSelectElement;
  private micButton!: HTMLButtonElement;
  private micLabel!: HTMLElement;
  private micHint!: HTMLElement;
  private timer!: HTMLElement;
  private levelBar!: HTMLElement;
  private typedInput!: HTMLInputElement;
  private sendButton!: HTMLButtonElement;
  private reply!: HTMLElement;
  private replyText!: HTMLElement;
  private speechNote!: HTMLElement;
  private transcriptWrap!: HTMLDetailsElement;
  private transcriptArea!: HTMLTextAreaElement;
  private review!: HTMLElement;
  private reviewSummary!: HTMLElement;
  private proposalList!: HTMLUListElement;
  private missingList!: HTMLElement;
  private fillButton!: HTMLButtonElement;
  private undoButton!: HTMLButtonElement;
  private scanResult!: HTMLElement;

  constructor(private host: HTMLElement) {
    this.shadow = host.attachShadow({ mode: "open" });
    this.shadow.innerHTML = this.markup();
    const style = document.createElement("style");
    style.textContent = assistantCss;
    this.shadow.prepend(style);
    this.bindElements();
  }

  private markup(): string {
    return `
      <button class="launcher" id="launcher" type="button" aria-label="Open the ElderEase assistant" aria-expanded="false" aria-controls="panel">
        <span class="launcher__icon">${icon("mic")}</span>
        <span>ElderEase</span>
      </button>
      <section class="panel" id="panel" role="dialog" aria-modal="false" aria-labelledby="panel-title" hidden>
        <header class="panel__head" id="drag-handle">
          <div class="brand"><span class="brand__dot"></span><h2 id="panel-title">ElderEase</h2></div>
          <div class="head-actions">
            <span class="state-chip" id="state-chip" data-state="idle">Ready</span>
            <button class="icon-button" id="minimize" type="button" aria-label="Minimise the assistant">−</button>
            <button class="icon-button" id="close" type="button" aria-label="Hide ElderEase on this website" title="Hide on this site">×</button>
          </div>
        </header>
        <div class="panel__body">
          <p class="notice" id="demo-note" hidden></p>
          <p class="notice notice--info" id="signin-note" hidden>
            Please sign in to ElderEase from the extension menu (toolbar icon) to use voice help.
          </p>

          <div class="row">
            <label for="language">Language · ಭಾಷೆ · भाषा</label>
            <select id="language">
              <option value="kn">ಕನ್ನಡ (Kannada)</option>
              <option value="en">English (US)</option>
              <option value="en-IN">English (India)</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="auto">Automatic language detection</option>
            </select>
          </div>

          <div class="mic-row">
            <button class="mic" id="mic" type="button" data-recording="false" aria-label="Start listening" aria-describedby="mic-hint">
              ${icon("mic")}
            </button>
            <div class="mic-text">
              <strong id="mic-label">Tap the microphone to speak</strong>
              <span id="mic-hint">Your microphone stays off until you tap.</span>
              <span class="timer" id="timer" hidden></span>
              <span class="level" aria-hidden="true"><span id="level-fill"></span></span>
            </div>
          </div>

          <div class="type-row">
            <label for="typed">Or type your request</label>
            <div class="type-input">
              <input id="typed" type="text" placeholder="Help me fill this form" autocomplete="off" />
              <button id="send" type="button">Ask</button>
            </div>
          </div>

          <div class="reply" id="reply" role="status" aria-live="polite" hidden>
            <p id="reply-text"></p>
            <div class="reply-actions">
              <button class="link" id="repeat" type="button">Repeat</button>
              <button class="link" id="stop-speech" type="button">Stop speaking</button>
              <span class="speech-note" id="speech-note"></span>
            </div>
          </div>

          <details class="transcript" id="transcript-wrap" hidden>
            <summary>Show what I heard</summary>
            <textarea id="transcript" rows="3" aria-label="What ElderEase heard"></textarea>
            <p class="help">You can correct the words, then ask again.</p>
            <button class="secondary" id="reask" type="button">Ask again with this text</button>
          </details>

          <section class="review" id="review" hidden aria-labelledby="review-title">
            <h3 id="review-title">Please check before filling</h3>
            <p class="review-summary" id="review-summary"></p>
            <ul class="proposals" id="proposals"></ul>
            <div class="missing" id="missing"></div>
            <div class="fill-actions">
              <button class="primary" id="fill" type="button">Fill ticked fields</button>
              <button class="secondary" id="undo" type="button" hidden>Undo filling</button>
            </div>
            <p class="safety">ElderEase never submits, signs or agrees to anything. You stay in control.</p>
          </section>

          <section class="scan" id="scan">
            <h3>Scan a document (optional)</h3>
            <p class="help">Take a photo or upload a JPG, PNG or PDF. Values are never saved automatically.</p>
            <div class="scan-actions">
              <label class="secondary file-button">
                Take photo / upload
                <input id="scan-file" type="file" accept="image/*,application/pdf" capture="environment" hidden />
              </label>
            </div>
            <div class="scan-result" id="scan-result" hidden></div>
          </section>

          <p class="privacy">
            ElderEase fills only the values you tick. It does not submit forms and does not verify
            identity documents.
          </p>
        </div>
      </section>
    `;
  }

  private q<T extends Element>(selector: string): T {
    const node = this.shadow.querySelector(selector);
    if (!node) throw new Error(`ElderEase UI element missing: ${selector}`);
    return node as T;
  }

  private bindElements(): void {
    this.panel = this.q<HTMLElement>("#panel");
    this.launcher = this.q<HTMLButtonElement>("#launcher");
    this.stateChip = this.q<HTMLElement>("#state-chip");
    this.demoNote = this.q<HTMLElement>("#demo-note");
    this.signinNote = this.q<HTMLElement>("#signin-note");
    this.languageSelect = this.q<HTMLSelectElement>("#language");
    this.micButton = this.q<HTMLButtonElement>("#mic");
    this.micLabel = this.q<HTMLElement>("#mic-label");
    this.micHint = this.q<HTMLElement>("#mic-hint");
    this.timer = this.q<HTMLElement>("#timer");
    this.levelBar = this.q<HTMLElement>("#level-fill");
    this.typedInput = this.q<HTMLInputElement>("#typed");
    this.sendButton = this.q<HTMLButtonElement>("#send");
    this.reply = this.q<HTMLElement>("#reply");
    this.replyText = this.q<HTMLElement>("#reply-text");
    this.speechNote = this.q<HTMLElement>("#speech-note");
    this.transcriptWrap = this.q<HTMLDetailsElement>("#transcript-wrap");
    this.transcriptArea = this.q<HTMLTextAreaElement>("#transcript");
    this.review = this.q<HTMLElement>("#review");
    this.reviewSummary = this.q<HTMLElement>("#review-summary");
    this.proposalList = this.q<HTMLUListElement>("#proposals");
    this.missingList = this.q<HTMLElement>("#missing");
    this.fillButton = this.q<HTMLButtonElement>("#fill");
    this.undoButton = this.q<HTMLButtonElement>("#undo");
    this.scanResult = this.q<HTMLElement>("#scan-result");
  }

  async init(): Promise<void> {
    this.settings = await getSettings();
    this.language = (this.settings.language === "auto" ? "en" : this.settings.language) as Language;
    this.signedIn = Boolean(this.settings.token);
    this.dismissed = this.settings.dismissedSites.includes(location.host);
    if (this.dismissed) {
      this.host.style.display = "none";
      return;
    }

    this.languageSelect.value = this.settings.language;
    this.applyAccessibility(this.settings);
    this.bindEvents();
    this.setState("idle");
    this.launcher.hidden = !this.settings.autoShow;

    // Health/providers: show a truthful demo banner.
    const status = await api("GET", "/v1/providers/status");
    if (status.ok) {
      const data = status.data as { demo_mode?: boolean; speech?: { provider?: string; configured?: boolean; simulated?: boolean }; ocr?: { simulated?: boolean }; llm?: { provider?: string; configured?: boolean } };
      this.demoMode = Boolean(data.demo_mode || data.speech?.simulated || data.ocr?.simulated);
      this.demoNote.hidden = false;
      this.demoNote.textContent = `Speech: ${data.speech?.provider || "unknown"} (${data.speech?.configured ? "configured" : "not configured"}). Conversation: ${data.llm?.provider || "unknown"} (${data.llm?.configured ? "configured" : "not configured"}). Audio, transcript and form context are sent to the configured backend providers. ${this.demoMode ? "Document scans may be simulated." : ""}`;
    } else {
      this.showError(errorText(status));
    }
    this.signinNote.hidden = this.signedIn;
    this.micButton.disabled = !this.signedIn;
    this.positionFromSettings();

    onSettingsChanged((settings) => {
      this.settings = settings;
      this.signedIn = Boolean(settings.token);
      this.signinNote.hidden = this.signedIn;
      this.micButton.disabled = !this.signedIn || this.busy;
      this.applyAccessibility(settings);
      const dismissedNow = settings.dismissedSites.includes(location.host);
      if (dismissedNow) {
        this.stopRecording();
        this.host.style.display = "none";
        this.dismissed = true;
      } else if (this.dismissed) {
        this.host.style.display = "";
        this.dismissed = false;
        this.launcher.hidden = false;
      }
    });
  }

  private applyAccessibility(settings: Settings): void {
    this.host.dataset.font = settings.fontScale;
    this.host.dataset.contrast = settings.highContrast ? "high" : "normal";
  }

  private bindEvents(): void {
    this.launcher.addEventListener("click", () => this.togglePanel());
    this.q<HTMLButtonElement>("#minimize").addEventListener("click", () => this.closePanel());
    this.q<HTMLButtonElement>("#close").addEventListener("click", () => void this.hideOnSite());
    this.micButton.addEventListener("click", () => void this.toggleRecording());
    this.sendButton.addEventListener("click", () => void this.sendTyped());
    this.typedInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        void this.sendTyped();
      }
    });
    this.languageSelect.addEventListener("change", () => {
      const value = this.languageSelect.value;
      this.language = value === "auto" || value === "en-IN" ? "en" : (value as Language);
      if (value !== "en-IN") void saveSettings({ language: value as Settings["language"] });
    });
    this.q<HTMLButtonElement>("#repeat").addEventListener("click", () => {
      if (this.lastMessage) void this.speakText(this.lastMessage, this.lastLanguage);
    });
    this.q<HTMLButtonElement>("#stop-speech").addEventListener("click", () => {
      stopSpeaking();
      this.speechNote.textContent = "Stopped speaking.";
    });
    this.q<HTMLButtonElement>("#reask").addEventListener("click", () => {
      const text = this.transcriptArea.value.trim();
      if (text) void this.sendTurn({ transcript: text });
    });
    this.fillButton.addEventListener("click", () => void this.approveAndFill());
    this.undoButton.addEventListener("click", () => this.undo());
    this.q<HTMLInputElement>("#scan-file").addEventListener("change", (event) => {
      const input = event.target as HTMLInputElement;
      const file = input.files?.[0];
      if (file) void this.scanDocument(file);
      input.value = "";
    });
    this.panel.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        this.closePanel();
        this.launcher.focus();
      }
    });
    this.enableDrag();
  }

  private enableDrag(): void {
    const handle = this.q<HTMLElement>("#drag-handle");
    let startX = 0;
    let startY = 0;
    let startLeft = 0;
    let startTop = 0;
    let dragging = false;

    handle.addEventListener("pointerdown", (event) => {
      if ((event.target as HTMLElement).closest("button")) return;
      dragging = true;
      const rect = this.panel.getBoundingClientRect();
      startX = event.clientX;
      startY = event.clientY;
      startLeft = rect.left;
      startTop = rect.top;
      this.panel.setPointerCapture(event.pointerId);
      this.panel.style.right = "auto";
      this.panel.style.bottom = "auto";
      this.panel.style.left = `${startLeft}px`;
      this.panel.style.top = `${startTop}px`;
    });

    handle.addEventListener("pointermove", (event) => {
      if (!dragging) return;
      const width = this.panel.offsetWidth;
      const left = Math.min(Math.max(8, startLeft + event.clientX - startX), window.innerWidth - width - 8);
      const top = Math.min(Math.max(8, startTop + event.clientY - startY), window.innerHeight - 80);
      this.panel.style.left = `${left}px`;
      this.panel.style.top = `${top}px`;
    });

    const finish = async (event: PointerEvent) => {
      if (!dragging) return;
      dragging = false;
      try {
        this.panel.releasePointerCapture(event.pointerId);
      } catch {
        /* ignore */
      }
      await saveSettings({
        panelPosition: {
          left: parseInt(this.panel.style.left || "0", 10),
          top: parseInt(this.panel.style.top || "0", 10),
        },
      });
    };
    handle.addEventListener("pointerup", (event) => void finish(event));
    handle.addEventListener("pointercancel", (event) => void finish(event));
  }

  private positionFromSettings(): void {
    const position = this.settings.panelPosition;
    if (!position || typeof position.left !== "number" || typeof position.top !== "number") return;
    this.panel.style.right = "auto";
    this.panel.style.bottom = "auto";
    this.panel.style.left = `${Math.max(8, Math.min(position.left, window.innerWidth - 120))}px`;
    this.panel.style.top = `${Math.max(8, Math.min(position.top, window.innerHeight - 80))}px`;
  }

  private togglePanel(): void {
    if (this.panel.hidden) this.openPanel();
    else this.closePanel();
  }

  private openPanel(): void {
    this.panel.hidden = false;
    this.launcher.setAttribute("aria-expanded", "true");
    this.launcher.hidden = true;
    this.panel.style.display = "flex";
  }

  private closePanel(): void {
    this.stopRecording();
    stopSpeaking();
    this.panel.hidden = true;
    this.panel.style.display = "";
    this.launcher.setAttribute("aria-expanded", "false");
    this.launcher.hidden = !this.settings.autoShow;
    this.launcher.focus?.();
  }

  private async hideOnSite(): Promise<void> {
    this.closePanel();
    const dismissedSites = Array.from(new Set([...this.settings.dismissedSites, location.host]));
    await saveSettings({ dismissedSites });
    this.dismissed = true;
    this.host.style.display = "none";
  }

  private setState(state: string): void {
    this.stateChip.dataset.state = state;
    this.stateChip.textContent = t(STATE_LABELS, state, this.language);
    this.busy = state === "transcribing" || state === "understanding" || state === "mapping" || state === "filling";
    this.micButton.disabled = this.busy || !this.signedIn;
  }

  private showError(message: string): void {
    this.reply.hidden = false;
    this.replyText.textContent = message;
    this.replyText.classList.add("error-text");
    this.setState("error");
  }

  private setReply(message: string, language: Language): void {
    this.lastMessage = message;
    this.lastLanguage = language;
    this.reply.hidden = false;
    this.replyText.classList.remove("error-text");
    this.replyText.textContent = message;
    this.transcriptWrap.hidden = false;
  }

  private async speakText(text: string, language: Language): Promise<void> {
    this.speechNote.textContent = "";
    const outcome = await speak(text, language, this.settings.speechRate);
    if (outcome.note) this.speechNote.textContent = outcome.note;
  }

  private effectiveLanguage(): Language {
    return this.languageSelect.value === "auto"
      ? this.language
      : (this.languageSelect.value === "en-IN" ? "en" : this.languageSelect.value as Language);
  }

  private toggleRecording(): void {
    if (this.recorder?.active) { this.recorder.stop(); return; }
    if (this.busy) return;
    stopSpeaking();
    this.transcriptArea.value = "";
    const generation = ++this.captureGeneration;
    const selectedLanguage = this.languageSelect.value === "en-IN" ? "en" : this.languageSelect.value;
    this.recorder = new VoiceRecorder({
      onStart: () => { this.setRecordingUI(true); this.setState("listening"); },
      onProcessing: () => { this.setState("transcribing"); },
      onRecording: (blob) => { this.setRecordingUI(false); void this.transcribeRecording(blob, selectedLanguage, generation); },
      onError: (message) => { this.setRecordingUI(false); this.showError(message); },
    });
    void this.recorder.start();
    if (this.recorder.active) this.setRecordingUI(true);
  }

  private async transcribeRecording(blob: Blob, language: string, generation: number): Promise<void> {
    this.setState("transcribing");
    try {
      const base64 = await blobToBase64(blob);
      if (generation !== this.captureGeneration) return;
      const response = await api("POST", "/v1/voice/transcribe", {
        form: { fields: { language }, file: { name: "speech.webm", mime: blob.type, base64 } },
      });
      if (generation !== this.captureGeneration) return;
      if (!response.ok) { this.showError(errorText(response)); return; }
      const data = response.data as { transcript?: string; simulated?: boolean; provider?: string; language?: string | null };
      const text = data.transcript?.trim();
      if (!text || data.simulated) { this.showError("No live speech transcript was returned. Please try again."); return; }
      this.transcriptArea.value = text;
      this.transcriptWrap.hidden = false; this.transcriptWrap.open = true;
      this.setState("recognized");
      await this.sendTurn({ transcript: text, language, transcriptionLanguage: language === "auto" && ["en", "hi", "kn"].includes(data.language || "") ? data.language! : undefined });
    } catch {
      if (generation === this.captureGeneration) this.showError("Could not send the recorded audio. Please try again.");
    }
  }

  private setRecordingUI(recording: boolean): void {
    this.languageSelect.disabled = recording;
    this.sendButton.disabled = recording;
    this.micButton.dataset.recording = recording ? "true" : "false";
    this.micButton.setAttribute("aria-label", recording ? "Stop listening" : "Start listening");
    this.micLabel.textContent = recording ? "Listening… tap to stop" : "Tap the microphone to speak";
    this.micHint.textContent = recording
      ? "Speak normally, then tap the microphone to stop. Audio is sent to the configured speech service."
      : "Your microphone stays off until you tap.";
    this.timer.hidden = true;
    if (!recording) this.levelBar.style.width = "0%";
  }

  private stopRecording(): void {
    ++this.captureGeneration;
    this.recorder?.abort();
    this.setRecordingUI(false);
    if (this.stateChip.dataset.state === "listening" || this.stateChip.dataset.state === "transcribing") this.setState("idle");
  }

  private async sendTyped(): Promise<void> {
    const text = this.typedInput.value.trim();
    if (!text) {
      this.typedInput.focus();
      return;
    }
    await this.sendTurn({ transcript: text });
    this.typedInput.value = "";
  }

  private async sendTurn(options: { transcript: string; language?: string; transcriptionLanguage?: string }): Promise<void> {
    if (this.busy || this.recorder?.active) return;
    if (!this.signedIn) {
      this.showError("Please sign in to ElderEase from the extension menu first.");
      return;
    }
    this.setState("inspecting_page");
    const page: PageContext = buildPageContext();
    collectFields(); // warm the stable field-id registry before analysing
    this.setState("understanding");

    const fields: Record<string, string> = {
      language: options.language || (this.languageSelect.value === "en-IN" ? "en" : this.languageSelect.value),
      page_context: JSON.stringify(page),
      ...(this.taskId ? { task_id: this.taskId } : {}),
      ...(options.transcriptionLanguage ? { transcription_language: options.transcriptionLanguage } : {}),
    };
    if (options.transcript) fields.transcript = options.transcript;

    const response = await api("POST", "/v1/voice/turn", {
      form: {
        fields,
      },
    });

    if (!response.ok) {
      this.showError(errorText(response));
      return;
    }

    const data = response.data as VoiceTurnResponse;
    this.taskId = data.task_id;
    this.proposals = data.proposals || [];
    this.language = data.language;
    if (this.languageSelect.value === "auto") this.language = data.language;
    this.setState(data.state);
    this.setReply(data.assistant_message.text, data.language);
    if (data.transcript?.original) {
      this.transcriptArea.value = data.transcript.corrected || data.transcript.original;
      this.transcriptWrap.hidden = false;
    }
    this.renderProposals(data);
    if (data.simulated) {
      this.demoNote.hidden = false;
      this.demoNote.textContent =
        "Demo mode: this transcript is a pre-written sample, not recognition of your audio.";
    }
    this.undoButton.hidden = true;
    void this.speakText(data.tts_text, data.language);
  }

  private renderProposals(data: VoiceTurnResponse): void {
    this.proposalList.innerHTML = "";
    this.missingList.innerHTML = "";
    this.undoEntries = [];
    const fillable = this.proposals.filter((item) => ["proposed", "missing", "uncertain"].includes(item.status));
    if (!fillable.length) {
      this.review.hidden = true;
      return;
    }
    this.review.hidden = false;
    const { counts } = data;
    this.reviewSummary.textContent = `${counts.proposed} ready to fill · ${counts.missing + counts.uncertain} need your attention · ${counts.unsupported} cannot be filled automatically`;

    for (const proposal of this.proposals) {
      const item = document.createElement("li");
      item.className = "proposal";
      item.dataset.fieldId = proposal.field_id;
      const blocked = proposal.status === "blocked" || proposal.status === "unsupported";
      const existing = proposal.status === "existing_value";
      if (blocked || existing) item.classList.add("proposal--blocked");

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = proposal.status === "proposed";
      checkbox.disabled = blocked || existing;
      checkbox.setAttribute("aria-label", `Use ElderEase value for ${proposal.label}`);

      const main = document.createElement("div");
      main.className = "proposal__main";

      const label = document.createElement("span");
      label.className = "proposal__label";
      label.textContent = proposal.label;
      main.append(label);

      const meta = document.createElement("div");
      meta.className = "proposal__meta";
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.dataset.status = proposal.status;
      badge.textContent = proposal.source === "user_speech" || proposal.source === "user_input" ? "From your request — please check" : t(STATUS_LABELS, proposal.status, this.language);
      meta.append(badge);
      if (proposal.requires_confirmation && ["proposed", "missing"].includes(proposal.status)) {
        const sensitive = document.createElement("span");
        sensitive.className = "badge";
        sensitive.textContent = "Please confirm";
        meta.append(sensitive);
      }
      main.append(meta);

      let valueInput: HTMLInputElement | null = null;
      if (!blocked && !existing) {
        valueInput = document.createElement("input");
        valueInput.type = "text";
        valueInput.value = proposal.proposed_value || "";
        valueInput.placeholder = "Type the value";
        valueInput.setAttribute("aria-label", `Value for ${proposal.label}`);
        main.append(valueInput);
        valueInput.addEventListener("input", () => {
          if (valueInput?.value.trim()) {
            if (proposal.status === "missing" || proposal.status === "uncertain") checkbox.checked = true;
          } else {
            checkbox.checked = false;
          }
          this.updateFillButton();
        });
      }

      if (proposal.explanation) {
        const note = document.createElement("p");
        note.className = "proposal__note";
        note.textContent = proposal.explanation;
        main.append(note);
      }

      item.append(checkbox, main);
      checkbox.addEventListener("change", () => this.updateFillButton());
      this.proposalList.append(item);
    }

    for (const missing of data.missing) {
      const question = document.createElement("p");
      question.textContent = missing.question;
      this.missingList.append(question);
    }

    this.fillButton.disabled = !this.proposalList.querySelector<HTMLInputElement>("input[type=checkbox]:checked");
    this.updateFillButton();
  }

  private updateFillButton(): void {
    const anyChecked = Array.from(
      this.proposalList.querySelectorAll<HTMLInputElement>("input[type=checkbox]")
    ).some((checkbox) => checkbox.checked);
    this.fillButton.disabled = !anyChecked;
  }

  private collectApproved(): Array<{ field_id: string; value: string }> {
    const approved: Array<{ field_id: string; value: string }> = [];
    this.proposalList.querySelectorAll<HTMLElement>(".proposal").forEach((item) => {
      const checkbox = item.querySelector<HTMLInputElement>("input[type=checkbox]");
      const input = item.querySelector<HTMLInputElement>("input[type=text]");
      if (!checkbox?.checked || !input) return;
      const value = input.value.trim();
      if (!value) return;
      const fieldId = item.dataset.fieldId;
      if (fieldId) approved.push({ field_id: fieldId, value });
    });
    return approved;
  }

  private async approveAndFill(): Promise<void> {
    if (!this.taskId) {
      this.showError("Please ask me to help with the form first.");
      return;
    }
    const approved = this.collectApproved();
    if (!approved.length) {
      this.showError("Please tick at least one field with a value before filling.");
      return;
    }
    this.setState("filling");
    this.fillButton.disabled = true;

    const response = await api("POST", `/v1/tasks/${this.taskId}/approve`, {
      json: { approved, declined: [] },
    });
    if (!response.ok) {
      this.showError(errorText(response));
      this.fillButton.disabled = false;
      return;
    }
    const plan = (response.data as ApproveResponse).fill_plan;
    const current = collectFields();
    const filled: string[] = [];
    const failed: Array<{ field_id: string; error: string }> = [];
    const skipped: string[] = [];
    this.undoEntries = [];

    for (const item of plan) {
      const element = current.registry.get(item.field_id);
      if (!element) {
        failed.push({ field_id: item.field_id, error: "Field is no longer on the page." });
        continue;
      }
      const undoEntry = captureUndo(element);
      const outcome = fillField(element, item.value, item.field_type);
      if (outcome.ok) {
        filled.push(item.field_id);
        this.undoEntries.push(undoEntry);
      } else {
        failed.push({ field_id: item.field_id, error: outcome.error || "Could not fill." });
      }
    }

    const report = await api("POST", `/v1/tasks/${this.taskId}/fill-result`, {
      json: { filled, skipped, failed },
    });
    if (!report.ok) {
      this.showError(errorText(report));
      return;
    }
    const result = report.data as FillResultResponse;
    const resultLanguage = result.assistant_message.language;
    this.setReply(result.assistant_message.text, resultLanguage);
    this.setState(result.state);
    this.undoButton.hidden = filled.length === 0;
    void this.speakText(result.tts_text, resultLanguage);
  }

  private undo(): void {
    undoFill(this.undoEntries);
    this.undoEntries = [];
    this.undoButton.hidden = true;
    this.setReply("Undo complete. The fields I filled have been restored to their previous values.", this.language);
    this.speechNote.textContent = "";
  }

  private async scanDocument(file: File): Promise<void> {
    if (file.size > 10 * 1024 * 1024) {
      this.showError("That file is larger than 10 MB. Please choose a smaller photo or PDF.");
      return;
    }
    this.setState("transcribing");
    this.scanResult.hidden = false;
    this.scanResult.textContent = "Scanning…";
    let base64 = "";
    try {
      base64 = await blobToBase64(file);
    } catch {
      this.showError("The file could not be read.");
      return;
    }
    const response = await api("POST", "/v1/ocr/extract", {
      form: {
        fields: { language: this.effectiveLanguage(), doc_type: "auto" },
        file: { name: file.name || "document.jpg", mime: file.type || "image/jpeg", base64 },
      },
    });
    if (!response.ok) {
      this.scanResult.textContent = "";
      this.showError(errorText(response));
      return;
    }
    this.renderScan(response.data as OcrResponse);
    this.setState("idle");
  }

  private renderScan(data: OcrResponse): void {
    this.scanResult.innerHTML = "";
    const intro = document.createElement("p");
    intro.className = "help";
    intro.textContent = data.simulated
      ? "Simulated demo scan (fictional sample document). Tick values to keep them."
      : "Extracted values must be checked. Nothing is saved automatically.";
    this.scanResult.append(intro);

    const list = document.createElement("div");
    list.className = "scan-result";
    const checkboxes: Array<{ key: string; value: string; checked: HTMLInputElement }> = [];
    for (const field of data.fields) {
      const row = document.createElement("label");
      row.className = "scan-field";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = true;
      const text = document.createElement("span");
      const strong = document.createElement("strong");
      strong.textContent = field.label;
      text.append(strong, document.createTextNode(field.value));
      row.append(checkbox, text);
      list.append(row);
      checkboxes.push({ key: field.field_key, value: field.value, checked: checkbox });
    }
    this.scanResult.append(list);

    if (data.fields.length) {
      const save = document.createElement("button");
      save.type = "button";
      save.className = "secondary";
      save.textContent = "Save ticked values to my information";
      save.addEventListener("click", async () => {
        save.disabled = true;
        const chosen = checkboxes.filter((item) => item.checked.checked);
        let saved = 0;
        for (const item of chosen) {
          const created = await api("POST", "/v1/profile/facts", {
            json: {
              field_key: item.key,
              value: item.value,
              status: "unverified",
              source: "document_ocr",
            },
          });
          if (created.ok) saved += 1;
        }
        const note = document.createElement("p");
        note.className = "help";
        note.textContent = `${saved} value(s) saved as unconfirmed. Open ElderEase to confirm them before they can be used in a form.`;
        this.scanResult.append(note);
      });
      this.scanResult.append(save);
    }

    for (const warning of data.warnings) {
      const note = document.createElement("p");
      note.className = "help";
      note.textContent = warning;
      this.scanResult.append(note);
    }
  }
}

async function boot(): Promise<void> {
  if (window.top !== window) return; // avoid duplicated assistants in iframes
  if (document.getElementById(HOST_ID)) return;
  try {
    const host = document.createElement("div");
    host.id = HOST_ID;
    host.setAttribute("data-elderease", "assistant");
    document.documentElement.append(host);
    const assistant = new Assistant(host);
    await assistant.init();

    chrome.runtime.onMessage.addListener((message: { type?: string }, _sender, sendResponse) => {
      if (message?.type === "EE_TOGGLE") {
        const panel = host.shadowRoot?.getElementById("panel") as HTMLElement | null;
        const launcher = host.shadowRoot?.getElementById("launcher") as HTMLButtonElement | null;
        if (panel?.hidden) launcher?.click();
        else host.shadowRoot?.getElementById("minimize")?.dispatchEvent(new MouseEvent("click"));
        sendResponse({ ok: true });
        return true;
      }
      return false;
    });
  } catch (error) {
    console.warn("ElderEase assistant could not start on this page.", error);
  }
}

void boot();
