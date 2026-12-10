import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Alert, PageHeader } from "../components/ui";
import type { FontScale, Language } from "../../../../shared/contracts";

const LANGUAGE_OPTIONS: { value: Language; title: string; hint: string }[] = [
  { value: "kn", title: "ಕನ್ನಡ", hint: "Kannada — the assistant speaks, explains and reads answers in Kannada" },
  { value: "en", title: "English", hint: "English — the assistant speaks and explains in English" },
  { value: "hi", title: "हिन्दी", hint: "Hindi — the assistant speaks and explains in Hindi" },
];

export default function Onboarding() {
  const { user, preferences, savePreferences } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const language = preferences?.language ?? "en";
  const fontScale = preferences?.font_scale ?? "large";

  const update = async (patch: Parameters<typeof savePreferences>[0]) => {
    setSaving(true);
    setError("");
    try {
      await savePreferences(patch);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="container page" style={{ maxWidth: "820px" }}>
      <PageHeader
        eyebrow={`Step ${step} of 3`}
        title={`Welcome, ${user?.full_name || "friend"}`}
        lead="Three short choices, then you can start. You can change all of them later."
      />
      {error ? (
        <div style={{ marginBottom: "16px" }}>
          <Alert kind="danger">{error}</Alert>
        </div>
      ) : null}

      {step === 1 ? (
        <section className="card">
          <h2>Which language do you prefer?</h2>
          <p className="muted">
            The assistant will speak this language and write its explanations in it. You can still
            dictate answers in another language — it will not force a translation of your content.
          </p>
          <div className="radio-cards">
            {LANGUAGE_OPTIONS.map((option) => (
              <label className="radio-card" key={option.value}>
                <input
                  type="radio"
                  name="language"
                  checked={language === option.value}
                  onChange={() => void update({ language: option.value })}
                />
                <span>
                  <strong lang={option.value === "en" ? undefined : option.value}>
                    {option.title}
                  </strong>
                  <span>{option.hint}</span>
                </span>
              </label>
            ))}
          </div>
        </section>
      ) : null}

      {step === 2 ? (
        <section className="card">
          <h2>How would you like the screen to look?</h2>
          <p className="muted">These settings also apply to the floating assistant.</p>
          <fieldset style={{ border: 0, padding: 0, margin: "0 0 20px" }}>
            <legend className="field-label" style={{ marginBottom: "10px" }}>
              Text size
            </legend>
            <div className="radio-cards">
              {(
                [
                  { value: "normal", title: "Normal", hint: "Standard size, the same as most websites" },
                  { value: "large", title: "Large (recommended)", hint: "Comfortable for most people" },
                  { value: "xlarge", title: "Extra large", hint: "For low vision" },
                ] as { value: FontScale; title: string; hint: string }[]
              ).map((option) => (
                <label className="radio-card" key={option.value}>
                  <input
                    type="radio"
                    name="font-scale"
                    checked={fontScale === option.value}
                    onChange={() => void update({ font_scale: option.value })}
                  />
                  <span>
                    <strong>{option.title}</strong>
                    <span>{option.hint}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={preferences?.high_contrast ?? false}
              onChange={(event) => void update({ high_contrast: event.target.checked })}
            />
            <span>Use high contrast colours (stronger borders and darker text)</span>
          </label>
        </section>
      ) : null}

      {step === 3 ? (
        <section className="card">
          <h2>Add the assistant to Chrome</h2>
          <p className="muted">
            The floating assistant is a Chrome extension. The website you are using now is for
            managing your details; the extension is what appears on forms.
          </p>
          <ol className="steps" style={{ marginTop: "20px" }}>
            <li>
              <div>
                <h3>Install the extension</h3>
                <p className="muted">
                  Ask your helper to load the built folder from <code>apps/extension/dist</code> in
                  Chrome’s Extensions page (Developer mode → Load unpacked). The Extension page in
                  this app has the exact steps.
                </p>
              </div>
            </li>
            <li>
              <div>
                <h3>Sign in once inside the extension</h3>
                <p className="muted">
                  Use the same email and password as this website. The extension then receives a
                  session token.
                </p>
              </div>
            </li>
            <li>
              <div>
                <h3>Allow only the sites you choose</h3>
                <p className="muted">
                  By default the assistant asks for the current site only. You can allow all HTTP and
                  HTTPS sites if you prefer, and you can revoke access later.
                </p>
              </div>
            </li>
          </ol>
          <Alert kind="info" title="Protected pages">
            Chrome does not allow any extension to run on <code>chrome://</code> pages, the Chrome Web
            Store, or other browser-internal pages. ElderEase explains this rather than pretending it
            can help there.
          </Alert>
          <div className="actions">
            <button
              type="button"
              className="button button--secondary"
              onClick={() => navigate("/app/extension")}
            >
              Open the install guide
            </button>
          </div>
        </section>
      ) : null}

      <div className="actions">
        {step > 1 ? (
          <button type="button" className="button button--secondary" onClick={() => setStep(step - 1)}>
            Back
          </button>
        ) : null}
        {step < 3 ? (
          <button
            type="button"
            className="button button--primary"
            onClick={() => setStep(step + 1)}
            disabled={saving}
          >
            Continue
          </button>
        ) : (
          <button type="button" className="button button--primary" onClick={() => navigate("/app")}>
            Go to my home page
          </button>
        )}
        <button type="button" className="button--link" onClick={() => navigate("/app")}>
          Skip for now
        </button>
      </div>
    </div>
  );
}
