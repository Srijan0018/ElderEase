import { Link } from "react-router-dom";
import { PageHeader } from "../components/ui";
import { PublicFooter, PublicHeader } from "../components/Shell";

function HelpContent() {
  return (
    <>
      <PageHeader
        eyebrow="Help and privacy"
        title="Questions people ask us"
        lead="Plain answers about what ElderEase can do, what it cannot do, and how your information is handled."
      />

      <div className="grid grid--sidebar">
        <div className="stack">
          <section className="card">
            <h2>Using ElderEase</h2>
            <details className="faq" open>
              <summary>Will ElderEase submit my form for me?</summary>
              <p>
                No. It fills the fields you approve and then stops. You press the submit button on the
                page yourself, so you always see the final state of the form. It also cannot sign,
                pay, or accept a declaration.
              </p>
            </details>
            <details className="faq">
              <summary>What happens when I speak?</summary>
              <p>
                Recording starts only when you press the microphone. It stops when you pause, when you
                press the button again, or after 20 seconds. The audio is sent to the configured speech
                provider for transcription, and the transcript is shown to you before anything is
                filled.
              </p>
            </details>
            <details className="faq">
              <summary>Why does it ask me to confirm my name, date of birth or bank details?</summary>
              <p>
                Speech recognition can confuse similar-sounding names, numbers and dates. For
                sensitive values, ElderEase repeats the value and asks you to confirm it. You can edit
                any value before approving.
              </p>
            </details>
            <details className="faq">
              <summary>Which languages are supported?</summary>
              <p>
                Kannada (kn-IN), English (en-IN) and Hindi (hi-IN). Accuracy varies with the provider,
                microphone, background noise and the kind of value (names and numbers are hardest).
                ElderEase does not claim measured accuracy where no evaluation has been run.
              </p>
            </details>
            <details className="faq">
              <summary>The assistant did not appear on a page.</summary>
              <p>
                Chrome forbids extensions on <code>chrome://</code> pages, the Chrome Web Store, other
                extensions’ pages and the built-in PDF viewer. ElderEase also does not run inside
                iframes. On ordinary websites, check the toolbar popup’s status line, and make sure you
                granted access to that site.
              </p>
            </details>
            <details className="faq">
              <summary>What is the demo account?</summary>
              <p>
                It is a shared account filled with fictional sample information so you can try the flow
                without entering your own details. If the server has no speech provider configured,
                transcripts and scans are clearly marked as simulated.
              </p>
            </details>
          </section>

          <section className="card">
            <h2>Your information</h2>
            <details className="faq">
              <summary>What does ElderEase store?</summary>
              <ul>
                <li>Your account details (name, email, password hash, language preference).</li>
                <li>Only the details you save and confirm, with their source and last-confirmed date.</li>
                <li>Documents you upload, kept private to your account.</li>
                <li>Short activity entries such as “Confirmed information: Full name”.</li>
              </ul>
            </details>
            <details className="faq">
              <summary>Who can see my values?</summary>
              <p>
                You. The backend enforces ownership on every request, database row-level security is
                applied when Supabase is used, and the browser only receives your own data. Server
                logs redact secrets and full identifiers.
              </p>
            </details>
            <details className="faq">
              <summary>How do I delete everything?</summary>
              <p>
                Delete individual values and documents from their pages, or delete the whole account
                from <Link to="/app/account">Account</Link>. The shared demo account cannot be deleted;
                it contains only fictional data.
              </p>
            </details>
            <details className="faq">
              <summary>Does the assistant read my whole page?</summary>
              <p>
                It reads the labels, types and options of visible form fields, plus the page title. It
                does not send the page text, passwords, or values from fields you have not filled.
              </p>
            </details>
          </section>
        </div>

        <div className="stack">
          <section className="card card--flat">
            <h2>Limits we do not hide</h2>
            <ul className="notice-list">
              <li>Names, numbers and dates spoken quickly can be misheard; always check the review list.</li>
              <li>Some browser installations lack Kannada or Hindi voices, so replies may be text only.</li>
              <li>Scanned handwriting and poor photos reduce OCR accuracy; no scan proves a document is genuine.</li>
              <li>Pages inside iframes and Chrome-protected pages cannot be helped by the extension.</li>
              <li>ElderEase is not an official government service and does not provide legal advice.</li>
            </ul>
          </section>

          <section className="card">
            <h2>Accessibility</h2>
            <p className="muted small">
              Text size (normal, large, extra large), high contrast, reduced motion, visible focus,
              large buttons, semantic headings and labelled controls are available in{" "}
              <Link to="/app/settings">Settings</Link>. The extension panel mirrors these choices.
            </p>
          </section>

          <section className="card card--accent">
            <h2>Need a person?</h2>
            <p className="muted small">
              ElderEase is a demonstration project. For a real government form, ask at your local
              office or a trusted helper. Never share your password or one-time codes with anyone who
              calls you.
            </p>
          </section>
        </div>
      </div>
    </>
  );
}

export default function Help({ publicPage = false }: { publicPage?: boolean }) {
  if (publicPage) {
    return (
      <>
        <a className="skip-link" href="#main">
          Skip to main content
        </a>
        <PublicHeader />
        <main id="main" className="page">
          <div className="container">
            <HelpContent />
          </div>
        </main>
        <PublicFooter />
      </>
    );
  }
  return <HelpContent />;
}
