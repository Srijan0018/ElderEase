import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PublicLayout } from "../components/Shell";
import { Alert } from "../components/ui";
import { useAuth } from "../auth/AuthContext";
import type { Language } from "../../../../shared/contracts";

const LANGUAGES: { value: Language; title: string; hint: string }[] = [
  { value: "kn", title: "ಕನ್ನಡ", hint: "Kannada — assistant speaks and explains in Kannada" },
  { value: "en", title: "English", hint: "English — assistant speaks and explains in English" },
  { value: "hi", title: "हिन्दी", hint: "Hindi — assistant speaks and explains in Hindi" },
];

export default function Register() {
  const { signUp } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (fullName.trim().length < 2) {
      setError("Please enter your name so the assistant can address you politely.");
      return;
    }
    if (password.length < 8) {
      setError("Choose a password with at least 8 characters.");
      return;
    }
    if (!consent) {
      setError("Please confirm that you understand how ElderEase uses your information.");
      return;
    }
    setBusy(true);
    try {
      const result = await signUp({ email: email.trim(), password, fullName: fullName.trim(), language });
      if (result.needsEmailConfirmation) {
        setConfirmation(
          "Your account was created. Check your email inbox to confirm the address, then sign in."
        );
      } else {
        navigate("/onboarding", { replace: true });
      }
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <PublicLayout>
      <div className="container page" style={{ maxWidth: "760px" }}>
        {confirmation ? (
          <div className="stack">
            <Alert kind="success" title="Check your email">
              {confirmation}
            </Alert>
            <Link className="button button--primary" to="/signin">
              Go to sign in
            </Link>
          </div>
        ) : (
          <form className="card" onSubmit={submit} noValidate>
            <h1>Create your account</h1>
            <p className="muted">
              It takes about two minutes. You can change any of this later in Settings.
            </p>
            {error ? (
              <div style={{ marginBottom: "16px" }}>
                <Alert kind="danger">{error}</Alert>
              </div>
            ) : null}

            <div className="field">
              <label htmlFor="full-name">Your full name</label>
              <input
                id="full-name"
                type="text"
                autoComplete="name"
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                required
              />
              <p className="hint">Use the name that appears on your official documents.</p>
            </div>

            <div className="field-row field-row--2">
              <div className="field">
                <label htmlFor="email">Email address</label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>
              <div className="field">
                <label htmlFor="password">Password</label>
                <input
                  id="password"
                  type="password"
                  autoComplete="new-password"
                  minLength={8}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
                <p className="hint">At least 8 characters. You may like to write it down safely.</p>
              </div>
            </div>

            <fieldset style={{ border: 0, padding: 0, margin: "0 0 20px" }}>
              <legend className="field-label" style={{ marginBottom: "10px" }}>
                Which language should the assistant use?
              </legend>
              <div className="radio-cards">
                {LANGUAGES.map((item) => (
                  <label className="radio-card" key={item.value}>
                    <input
                      type="radio"
                      name="language"
                      value={item.value}
                      checked={language === item.value}
                      onChange={() => setLanguage(item.value)}
                    />
                    <span>
                      <strong lang={item.value === "en" ? undefined : item.value}>{item.title}</strong>
                      <span>{item.hint}</span>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>

            <label className="checkbox-row" style={{ marginBottom: "20px" }}>
              <input
                type="checkbox"
                checked={consent}
                onChange={(event) => setConsent(event.target.checked)}
              />
              <span>
                I understand that ElderEase stores the details I confirm so it can help me fill forms,
                that I can delete them at any time, and that ElderEase never submits a form for me.
              </span>
            </label>

            <button className="button button--primary button--block" type="submit" disabled={busy}>
              {busy ? "Creating your account…" : "Create account"}
            </button>
            <p className="small muted" style={{ marginTop: "12px" }}>
              Already have an account? <Link to="/signin">Sign in</Link>
            </p>
          </form>
        )}
      </div>
    </PublicLayout>
  );
}
