import { useEffect, useState } from "react";
import { useAuth } from "../auth/AuthContext";
import { request } from "../api/client";
import { Alert, PageHeader } from "../components/ui";
import type {
  FontScale,
  Language,
  Preferences,
  TtsResponse,
} from "../../../../shared/contracts";

interface VoiceInfo {
  provider: string;
  configured: boolean;
  languages: {
    language: string;
    bcp47: string;
    google_voice: string | null;
    browser_detection_required: boolean;
  }[];
  notes: string;
}

const LANGUAGES: { value: Language; bcp47: string; title: string; hint: string }[] = [
  { value: "kn", bcp47: "kn-IN", title: "ಕನ್ನಡ", hint: "Kannada" },
  { value: "en", bcp47: "en-IN", title: "English", hint: "Indian English" },
  { value: "hi", bcp47: "hi-IN", title: "हिन्दी", hint: "Hindi" },
];

const FONT_OPTIONS: { value: FontScale; title: string; hint: string }[] = [
  { value: "normal", title: "Normal", hint: "Same as most websites" },
  { value: "large", title: "Large", hint: "Recommended for comfortable reading" },
  { value: "xlarge", title: "Extra large", hint: "For low vision" },
];

export default function Settings() {
  const { preferences, savePreferences } = useAuth();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);
  const [voices, setVoices] = useState<VoiceInfo | null>(null);
  const [testing, setTesting] = useState(false);
  const [testMessage, setTestMessage] = useState("");

  useEffect(() => {
    request<VoiceInfo>("/v1/tts/voices")
      .then(setVoices)
      .catch(() => setVoices(null));
  }, []);

  if (!preferences) return null;

  const update = async (patch: Partial<Preferences>) => {
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await savePreferences(patch);
      setNotice("Saved. This applies to the website and to the floating assistant.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  };

  const testVoice = async () => {
    setTesting(true);
    setTestMessage("");
    const text =
      preferences.language === "kn"
        ? "ನಮಸ್ಕಾರ. ನಾನು ನಿಮಗೆ ಈ ಫಾರ್ಮ್ ತುಂಬಲು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ."
        : preferences.language === "hi"
          ? "नमस्ते। मैं इस फ़ॉर्म को भरने में आपकी मदद करूँगा।"
          : "Hello. I will help you fill this form. You can check every answer before I fill it.";
    try {
      const result = await request<TtsResponse>("/v1/tts/synthesize", {
        method: "POST",
        json: {
          text,
          language: preferences.language,
          speaking_rate: preferences.speech_rate,
          voice_name: preferences.voice_name,
        },
      });
      if (result.audio_base64) {
        const audio = new Audio(`data:${result.mime_type || "audio/mpeg"};base64,${result.audio_base64}`);
        await audio.play();
        setTestMessage(`Playing a ${result.provider} voice.`);
        return;
      }
      if ("speechSynthesis" in window) {
        const voicesAvailable = window.speechSynthesis.getVoices();
        const bcp47 = LANGUAGES.find((item) => item.value === preferences.language)?.bcp47 || "en-IN";
        const match = voicesAvailable.find((voice) => voice.lang.replace("_", "-") === bcp47);
        if (match) {
          const utterance = new SpeechSynthesisUtterance(text);
          utterance.voice = match;
          utterance.lang = bcp47;
          utterance.rate = preferences.speech_rate;
          window.speechSynthesis.cancel();
          window.speechSynthesis.speak(utterance);
          setTestMessage(
            `No server voice is configured, so the browser voice “${match.name}” is speaking.`
          );
          return;
        }
        setTestMessage(
          `No server voice is configured and this browser has no ${bcp47} voice installed, so the assistant will show text only.`
        );
        return;
      }
      setTestMessage("No speech output is available in this browser.");
    } catch (err) {
      setTestMessage((err as Error).message);
    } finally {
      setTesting(false);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Settings"
        title="Language, voice and comfort"
        lead="These choices are saved to your account and used by the extension too."
      />

      {error ? <Alert kind="danger">{error}</Alert> : null}
      {notice ? <Alert kind="success">{notice}</Alert> : null}

      <section className="card">
        <h2>Language</h2>
        <p className="muted">
          The assistant explains in this language and uses it for spoken replies. If you speak a
          different language, your words are kept as you said them — ElderEase does not translate your
          answers.
        </p>
        <div className="radio-cards">
          {LANGUAGES.map((option) => (
            <label className="radio-card" key={option.value}>
              <input
                type="radio"
                name="language"
                checked={preferences.language === option.value}
                onChange={() => void update({ language: option.value })}
                disabled={saving}
              />
              <span>
                <strong lang={option.value === "en" ? undefined : option.value}>
                  {option.title}
                </strong>
                <span>
                  {option.hint} · {option.bcp47}
                </span>
              </span>
            </label>
          ))}
        </div>
      </section>

      <section className="card">
        <h2>Spoken replies</h2>
        <div className="grid grid--2">
          <div>
            <label className="checkbox-row" style={{ marginBottom: "16px" }}>
              <input
                type="checkbox"
                checked={preferences.tts_enabled}
                onChange={(event) => void update({ tts_enabled: event.target.checked })}
                disabled={saving}
              />
              <span>Read the assistant’s replies aloud</span>
            </label>
            <div className="field">
              <label htmlFor="speech-rate">
                Speaking speed: {preferences.speech_rate.toFixed(2)}×
              </label>
              <input
                id="speech-rate"
                type="range"
                min={0.5}
                max={1.5}
                step={0.05}
                value={preferences.speech_rate}
                onChange={(event) =>
                  void update({ speech_rate: Number(event.target.value) })
                }
                disabled={saving}
              />
              <p className="hint">0.5 is slower, 1.5 is faster. Most people prefer about 0.95.</p>
            </div>
            <div className="actions">
              <button
                type="button"
                className="button button--secondary"
                onClick={() => void testVoice()}
                disabled={testing}
              >
                {testing ? "Preparing…" : "Test the voice"}
              </button>
            </div>
            {testMessage ? (
              <p className="small muted" role="status" style={{ marginTop: "10px" }}>
                {testMessage}
              </p>
            ) : null}
          </div>
          <div className="card card--flat">
            <h3>Which voice will speak?</h3>
            {voices ? (
              <>
                <p className="muted small">
                  {voices.provider === "google"
                    ? "A Google Cloud voice is configured on the server. Keys never reach your browser."
                    : voices.provider === "browser"
                      ? "No server voice is configured, so the browser’s own speech engine is used when it has the right language installed."
                      : "No speech output is available right now. Replies will be shown as text."}
                </p>
                <ul className="notice-list">
                  {voices.languages.map((item) => (
                    <li key={item.language}>
                      {item.bcp47}:{" "}
                      {item.google_voice
                        ? `server voice ${item.google_voice}`
                        : "detected at runtime in this browser — cannot be guaranteed"}
                    </li>
                  ))}
                </ul>
                <p className="small muted">{voices.notes}</p>
              </>
            ) : (
              <p className="muted small">Voice information is not available right now.</p>
            )}
          </div>
        </div>
      </section>

      <section className="card">
        <h2>Reading comfort</h2>
        <fieldset style={{ border: 0, padding: 0, margin: "0 0 20px" }}>
          <legend className="field-label" style={{ marginBottom: "10px" }}>
            Text size
          </legend>
          <div className="radio-cards">
            {FONT_OPTIONS.map((option) => (
              <label className="radio-card" key={option.value}>
                <input
                  type="radio"
                  name="font-scale"
                  checked={preferences.font_scale === option.value}
                  onChange={() => void update({ font_scale: option.value })}
                  disabled={saving}
                />
                <span>
                  <strong>{option.title}</strong>
                  <span>{option.hint}</span>
                </span>
              </label>
            ))}
          </div>
        </fieldset>
        <div className="stack-sm">
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={preferences.high_contrast}
              onChange={(event) => void update({ high_contrast: event.target.checked })}
              disabled={saving}
            />
            <span>High contrast colours</span>
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={preferences.reduce_motion}
              onChange={(event) => void update({ reduce_motion: event.target.checked })}
              disabled={saving}
            />
            <span>Reduce animation and movement</span>
          </label>
        </div>
      </section>

      <Alert kind="info" title="Keyboard and screen readers">
        The website and the floating assistant can both be used with the Tab key, Enter and Space.
        The microphone button is announced as a button, recording is announced when it starts, and
        every review item has a proper label. Nothing records unless you activate the microphone.
      </Alert>
    </>
  );
}
