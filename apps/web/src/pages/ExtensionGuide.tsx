import { useState } from "react";
import { Link } from "react-router-dom";
import { Alert, PageHeader } from "../components/ui";

const BACKEND_URL =
  (import.meta.env.VITE_BACKEND_URL as string | undefined) || "http://localhost:8000";

export default function ExtensionGuide() {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(BACKEND_URL);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Chrome extension"
        title="Add the floating assistant"
        lead="The extension is the part of ElderEase that appears on a form page. It signs in separately, uses only the sites you allow, and never submits anything."
      />

      <div className="grid grid--sidebar">
        <section className="card">
          <h2>Install in five steps</h2>
          <ol className="steps" style={{ marginTop: "18px" }}>
            <li>
              <div>
                <h3>Build the extension (once)</h3>
                <p className="muted">
                  On the computer that has the project, open a terminal in the repository and run:
                </p>
                <pre className="card card--flat small" style={{ overflowX: "auto", padding: "10px 12px" }}>
                  npm install{"\n"}
                  npm run build:extension
                </pre>
                <p className="muted small">
                  The ready folder is <code>apps/extension/dist</code>.
                </p>
              </div>
            </li>
            <li>
              <div>
                <h3>Open Chrome’s Extensions page</h3>
                <p className="muted">
                  Type <code>chrome://extensions</code> in the address bar. Turn on{" "}
                  <strong>Developer mode</strong> (top-right).
                </p>
              </div>
            </li>
            <li>
              <div>
                <h3>Load the folder</h3>
                <p className="muted">
                  Press <strong>Load unpacked</strong> and choose <code>apps/extension/dist</code>. A
                  small ElderEase icon appears in the toolbar.
                </p>
              </div>
            </li>
            <li>
              <div>
                <h3>Sign in inside the extension</h3>
                <p className="muted">
                  Click the toolbar icon → <strong>Sign in with ElderEase</strong>. Use the same email
                  and password as this website. Then press <strong>Save</strong>.
                </p>
                <p className="muted small">
                  Server address for this installation: <code>{BACKEND_URL}</code>
                </p>
                <button type="button" className="button button--secondary button--small" onClick={() => void copy()}>
                  {copied ? "Copied" : "Copy server address"}
                </button>
              </div>
            </li>
            <li>
              <div>
                <h3>Allow the sites you choose</h3>
                <p className="muted">
                  Open a form page, click the ElderEase toolbar icon, and choose either{" "}
                  <strong>Only this site</strong> (recommended) or <strong>All HTTP/HTTPS sites</strong>.
                  Chrome asks you to confirm. You can revoke access at any time.
                </p>
              </div>
            </li>
          </ol>
        </section>

        <div className="stack">
          <section className="card card--accent">
            <h2>Practice safely</h2>
            <p className="muted">
              The repository includes a realistic pension form. It uses fictional details, validates
              like a real form, and has a review step but no real submission.
            </p>
            <Link className="button button--primary button--block" to="/app">
              Back to home to open it
            </Link>
          </section>

          <section className="card">
            <h2>Using the assistant</h2>
            <ul className="notice-list">
              <li>Click the round microphone button once to start listening; press it again to stop.</li>
              <li>Recording also stops automatically after a pause or 20 seconds.</li>
              <li>Use the language selector inside the panel to switch language.</li>
              <li>Use <strong>Repeat</strong> to hear the last reply again, and <strong>Stop</strong> to stop speaking.</li>
              <li>Drag the panel by its top bar; the position is remembered.</li>
              <li>Close hides the assistant for that site only.</li>
            </ul>
          </section>

          <section className="card card--flat">
            <h2>Where it will not run</h2>
            <p className="muted small">
              Chrome blocks all extensions on <code>chrome://</code> pages, the Chrome Web Store,
              other extensions’ pages, and the browser’s PDF viewer. ElderEase also does not run inside
              embedded frames (iframes) because a form inside a frame could belong to another site. The
              popup explains which situation you are in instead of failing silently.
            </p>
          </section>
        </div>
      </div>

      <Alert kind="info" title="Permissions in plain words">
        The extension requests <strong>storage</strong> (to remember your settings and session),{" "}
        <strong>scripting</strong> and <strong>activeTab</strong> (to add the assistant when you ask),
        and <strong>tabs</strong> (to tell whether a page can be helped). Site access is optional: it is
        requested only after your click, and only for what you selected.
      </Alert>

      <Alert kind="warning" title="Troubleshooting">
        <ul className="notice-list">
          <li>Assistant does not appear? Check the toolbar popup’s status line and re-save settings.</li>
          <li>“Cannot run on this page”? That page is protected by Chrome; open a normal website instead.</li>
          <li>“Sign-in expired”? Sign in again in the popup; sessions are short-lived.</li>
          <li>Voice not heard? Open Settings → Spoken replies → Test the voice.</li>
          <li>After rebuilding the extension, press the reload button on its card in chrome://extensions.</li>
        </ul>
      </Alert>
    </>
  );
}
