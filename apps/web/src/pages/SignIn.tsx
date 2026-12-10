import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { PublicLayout } from "../components/Shell";
import { Alert } from "../components/ui";
import { authBackend, useAuth } from "../auth/AuthContext";
import type { Language } from "../../../../shared/contracts";

export default function SignIn() {
  const { signIn, signInDemo } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [demoLanguage, setDemoLanguage] = useState<Language>("en");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<"signin" | "demo" | null>(null);

  const destination =
    (location.state as { from?: string } | null)?.from || "/app";

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setBusy("signin");
    try {
      await signIn(email.trim(), password);
      navigate(destination, { replace: true });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const demo = async () => {
    setError("");
    setBusy("demo");
    try {
      await signInDemo(demoLanguage);
      navigate("/app", { replace: true });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <PublicLayout>
      <div className="container page" style={{ maxWidth: "900px" }}>
        <div className="grid grid--2">
          <form className="card" onSubmit={submit} noValidate>
            <h1>Sign in</h1>
            <p className="muted">
              Use the email address and password you created for ElderEase AI.
            </p>
            {error ? (
              <div style={{ marginBottom: "16px" }}>
                <Alert kind="danger">{error}</Alert>
              </div>
            ) : null}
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
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
            <button className="button button--primary button--block" type="submit" disabled={busy !== null}>
              {busy === "signin" ? "Signing in…" : "Sign in"}
            </button>
            <p className="small muted" style={{ marginTop: "12px" }}>
              New here? <Link to="/register">Create an account</Link>. Sign-in is handled by{" "}
              {authBackend === "supabase" ? "Supabase Auth" : "this ElderEase backend"}.
            </p>
          </form>

          <div className="card card--accent">
            <h2>Demo account</h2>
            <p className="muted">
              The demo account uses fictional details (name, address, pension numbers). Choose the
              language you would like the assistant to speak.
            </p>
            <div className="field">
              <label htmlFor="demo-language">Language</label>
              <select
                id="demo-language"
                value={demoLanguage}
                onChange={(event) => setDemoLanguage(event.target.value as Language)}
              >
                <option value="en">English (en-IN)</option>
                <option value="kn">ಕನ್ನಡ (kn-IN)</option>
                <option value="hi">हिन्दी (hi-IN)</option>
              </select>
            </div>
            <button
              className="button button--primary button--block"
              type="button"
              onClick={() => void demo()}
              disabled={busy !== null}
            >
              {busy === "demo" ? "Opening demo…" : "Continue with the demo account"}
            </button>
            <p className="small muted" style={{ marginTop: "12px" }}>
              Demo transcripts and scans are labelled as simulated when no speech provider is
              configured. You can delete the demo account from its Account page.
            </p>
          </div>
        </div>
      </div>
    </PublicLayout>
  );
}
