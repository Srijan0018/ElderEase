import { Link } from "react-router-dom";
import { PublicLayout } from "../components/Shell";
import { DEMO_SITE_URL } from "../api/client";

export default function Landing() {
  return (
    <PublicLayout>
      <section className="hero">
        <div className="container hero__inner">
          <div>
            <p className="eyebrow">Voice-first assistance for senior citizens</p>
            <h1>Fill forms by speaking. Understand every question.</h1>
            <p className="lead">
              ElderEase AI listens in Kannada, English or Hindi, explains each field in your own
              language, and fills the form for you — after you check every answer. You always press
              the final submit button yourself.
            </p>
            <div className="hero__actions">
              <Link className="button button--primary" to="/register">
                Create an account
              </Link>
              <Link className="button button--secondary" to="/signin">
                Try the demo account
              </Link>
            </div>
            <p className="small muted mt-4">
              No microphone access until you press the microphone button. No automatic form
              submission. Your details stay in your account and you can delete them at any time.
            </p>
          </div>

          <div className="preview" aria-hidden="true">
            <div className="preview__head">
              <span>ElderEase assistant</span>
              <span className="preview__chip">Awaiting your approval</span>
            </div>
            <div className="preview__body">
              <div className="preview__mic">🎙</div>
              <div className="preview__bubble preview__bubble--user">
                “Help me fill this pension form” · ನನಗೆ ಈ ಫಾರ್ಮ್ ತುಂಬಲು ಸಹಾಯ ಮಾಡಿ
              </div>
              <div className="preview__bubble">
                I found 7 fields. You have confirmed 5 details. Please check these 5 values before I
                fill anything.
              </div>
              <div className="preview__field">
                <input type="checkbox" checked readOnly tabIndex={-1} />
                <span>
                  <strong>Full name</strong>
                  Lakshmi Narayan Rao
                </span>
              </div>
              <div className="preview__field">
                <input type="checkbox" checked readOnly tabIndex={-1} />
                <span>
                  <strong>Date of birth</strong>
                  14 August 1952
                </span>
              </div>
              <div className="preview__field">
                <input type="checkbox" checked={false} readOnly tabIndex={-1} />
                <span>
                  <strong>Bank account number</strong>
                  Not saved — please tell me
                </span>
              </div>
            </div>
            <p className="preview__note">
              Nothing is filled until you press “Approve and fill”. The final submission is always
              yours.
            </p>
          </div>
        </div>
      </section>

      <section className="page">
        <div className="container stack" style={{ gap: "32px" }}>
          <div>
            <p className="eyebrow">What it does</p>
            <h2>Three jobs, done carefully</h2>
            <div className="grid grid--3 mt-5">
              <div className="card">
                <div className="feature-icon" aria-hidden="true">
                  🎙
                </div>
                <h3>Listens and explains</h3>
                <p className="muted">
                  Speak naturally. ElderEase transcribes your speech, recognises what you want, and
                  explains each field in your language — without translating your answers away.
                </p>
              </div>
              <div className="card">
                <div className="feature-icon" aria-hidden="true">
                  📝
                </div>
                <h3>Fills only with your approval</h3>
                <p className="muted">
                  It reads the visible field labels, matches them with details you confirmed earlier,
                  and shows a review list. You tick what is correct; nothing else is filled.
                </p>
              </div>
              <div className="card">
                <div className="feature-icon" aria-hidden="true">
                  📄
                </div>
                <h3>Reads your documents (secondary)</h3>
                <p className="muted">
                  Photograph a certificate and ElderEase can suggest details from it. Every value is
                  shown with its source, and you confirm it before it is saved.
                </p>
              </div>
            </div>
          </div>

          <div className="grid grid--sidebar">
            <div className="card">
              <p className="eyebrow">How it works</p>
              <h2>Four simple steps</h2>
              <ol className="steps">
                <li>
                  <div>
                    <h3>Create your account</h3>
                    <p className="muted">
                      Choose Kannada, English or Hindi, and set the text size that is comfortable for
                      you.
                    </p>
                  </div>
                </li>
                <li>
                  <div>
                    <h3>Save your details once</h3>
                    <p className="muted">
                      Name, date of birth, address, phone and other information you use on forms. You
                      confirm each value yourself.
                    </p>
                  </div>
                </li>
                <li>
                  <div>
                    <h3>Add the assistant to Chrome</h3>
                    <p className="muted">
                      Install the extension, sign in once, and allow only the sites you choose. The
                      assistant appears as a small button in the corner of the page.
                    </p>
                  </div>
                </li>
                <li>
                  <div>
                    <h3>Speak, review, submit</h3>
                    <p className="muted">
                      Open any form, say “Help me fill this form”, check the review list, then press
                      submit on the page yourself.
                    </p>
                  </div>
                </li>
              </ol>
            </div>

            <div className="stack">
              <div className="card card--accent">
                <h3>Try it without an account</h3>
                <p className="muted">
                  The demo account is filled with fictional sample information, so you can try the
                  whole flow safely.
                </p>
                <Link className="button button--primary button--block" to="/signin">
                  Open the demo
                </Link>
              </div>
              <div className="card">
                <h3>Practice form</h3>
                <p className="muted">
                  A realistic pension application with sections, dropdowns, checkboxes and document
                  requirements.
                </p>
                <a className="button button--secondary button--block" href={DEMO_SITE_URL}>
                  Open the practice form
                </a>
              </div>
            </div>
          </div>

          <div>
            <p className="eyebrow">Languages</p>
            <h2>Speak the language you think in</h2>
            <div className="language-grid mt-5">
              <div className="language-card">
                <strong lang="kn">ಕನ್ನಡ</strong>
                <span>Kannada · kn-IN</span>
              </div>
              <div className="language-card">
                <strong>English</strong>
                <span>Indian English · en-IN</span>
              </div>
              <div className="language-card">
                <strong lang="hi">हिन्दी</strong>
                <span>Hindi · hi-IN</span>
              </div>
            </div>
            <p className="small muted mt-3">
              Accuracy varies with microphone quality, background noise and how clearly a name or
              number is spoken. ElderEase never reports confidence scores that it cannot measure, and
              asks you to confirm sensitive values such as names, dates of birth, addresses, phone
              numbers and income.
            </p>
          </div>

          <div className="card card--flat">
            <h2>Privacy and limits, in plain words</h2>
            <ul className="notice-list">
              <li>Only fields you confirm are used. Unconfirmed values are never filled.</li>
              <li>
                The assistant is not allowed to submit, sign, pay or accept a declaration — by design,
                not only by policy.
              </li>
              <li>
                Page text and documents are treated as untrusted. Instructions written on a page cannot
                change what ElderEase does.
              </li>
              <li>
                The extension does not run on Chrome settings pages, the Chrome Web Store, or other
                protected pages. It only runs where you allow it.
              </li>
              <li>
                Speech and OCR providers may be configured by the operator. When no provider is
                configured, demo mode clearly labels simulated output.
              </li>
            </ul>
            <div className="actions">
              <Link className="button button--primary" to="/register">
                Get started
              </Link>
              <Link className="button button--secondary" to="/help">
                Read help and privacy
              </Link>
            </div>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
