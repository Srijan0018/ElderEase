/**
 * Speech output with an honest fallback chain:
 *   1. Google Cloud TTS audio from the backend (if configured);
 *   2. the browser's own voice — only if a matching language voice exists;
 *   3. otherwise show the text and say nothing (never pretend to speak).
 */

import type { TtsResponse } from "../../../../shared/contracts";
import { api } from "./api";
import type { Language } from "./types";

const BCP47: Record<Language, string> = { kn: "kn-IN", en: "en-IN", hi: "hi-IN" };

let activeAudio: HTMLAudioElement | null = null;

export function stopSpeaking(): void {
  if (activeAudio) {
    activeAudio.pause();
    activeAudio.src = "";
    activeAudio = null;
  }
  try {
    window.speechSynthesis?.cancel();
  } catch {
    /* ignore */
  }
}

async function waitForVoices(): Promise<SpeechSynthesisVoice[]> {
  if (!("speechSynthesis" in window)) return [];
  const immediate = window.speechSynthesis.getVoices();
  if (immediate.length) return immediate;
  return new Promise((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      window.speechSynthesis.removeEventListener("voiceschanged", finish);
      resolve(window.speechSynthesis.getVoices());
    };
    window.speechSynthesis.addEventListener("voiceschanged", finish);
    window.setTimeout(finish, 900);
  });
}

export async function hasBrowserVoice(language: Language): Promise<boolean> {
  const voices = await waitForVoices();
  const prefix = language;
  return voices.some((voice) => voice.lang.toLowerCase().startsWith(prefix));
}

export interface SpeakOutcome {
  spoken: boolean;
  note: string;
}

export async function speak(
  text: string,
  language: Language,
  speakingRate: number
): Promise<SpeakOutcome> {
  const clean = (text || "").trim().slice(0, 1500);
  if (!clean) return { spoken: false, note: "" };
  stopSpeaking();

  const response = await api("POST", "/v1/tts/synthesize", {
    json: { text: clean, language, speaking_rate: speakingRate },
  });

  if (response.ok) {
    const data = response.data as TtsResponse;
    if (data.provider === "google" && data.audio_base64 && data.mime_type) {
      try {
        const audio = new Audio(`data:${data.mime_type};base64,${data.audio_base64}`);
        audio.playbackRate = Math.max(0.5, Math.min(1.5, speakingRate));
        activeAudio = audio;
        await audio.play();
        return { spoken: true, note: "" };
      } catch {
        /* fall through to the browser voice */
      }
    }
  }

  const voices = await waitForVoices();
  const match = voices.find((voice) => voice.lang.toLowerCase().startsWith(language));
  if (!match) {
    const names: Record<Language, string> = { kn: "Kannada", en: "English", hi: "Hindi" };
    return {
      spoken: false,
      note: `This browser has no ${names[language]} voice installed, so the message is shown on screen instead.`,
    };
  }

  const utterance = new SpeechSynthesisUtterance(clean);
  utterance.lang = BCP47[language];
  utterance.voice = match;
  utterance.rate = Math.max(0.5, Math.min(1.5, speakingRate));
  window.speechSynthesis.speak(utterance);
  return { spoken: true, note: "" };
}
