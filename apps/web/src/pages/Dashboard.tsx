import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { DEMO_SITE_URL, request } from "../api/client";
import { useProviders } from "../api/useProviders";
import { Alert, EmptyState, PageHeader, Spinner, formatDateTime } from "../components/ui";
import type {
  ActivityRecord,
  DocumentListResponse,
  ProviderState,
} from "../../../../shared/contracts";

const APPROVED = new Set(["user_confirmed", "document_confirmed"]);

export default function Dashboard() {
  const { user, facts, preferences, demoUser } = useAuth();
  const { providers, error: providersError } = useProviders();
  const [activity, setActivity] = useState<ActivityRecord[] | null>(null);
  const [documents, setDocuments] = useState<DocumentListResponse | null>(null);

  useEffect(() => {
    let active = true;
    request<{ activity: ActivityRecord[] }>("/v1/profile/activity")
      .then((data) => active && setActivity(data.activity))
      .catch(() => active && setActivity([]));
    request<DocumentListResponse>("/v1/documents")
      .then((data) => active && setDocuments(data))
      .catch(() => active && setDocuments({ documents: [], max_upload_mb: 10 }));
    return () => {
      active = false;
    };
  }, []);

  const confirmed = facts.filter((fact) => APPROVED.has(fact.status));
  const waiting = facts.filter((fact) => !APPROVED.has(fact.status) && fact.status !== "rejected");
  const firstName = (user?.full_name || "friend").split(" ")[0];
  const languageLabel =
    preferences?.language === "kn" ? "ಕನ್ನಡ" : preferences?.language === "hi" ? "हिन्दी" : "English";

  const nextSteps: { title: string; body: string; to: string; label: string }[] = [];
  if (confirmed.length === 0) {
    nextSteps.push({
      title: "Save your first confirmed detail",
      body: "Start with your full name and date of birth. Only values you confirm are ever used.",
      to: "/app/profile",
      label: "Add details",
    });
  }
  if (waiting.length > 0) {
    nextSteps.push({
      title: `${waiting.length} detail${waiting.length === 1 ? "" : "s"} waiting for your check`,
      body: "Values that are not confirmed will not be filled into forms.",
      to: "/app/profile",
      label: "Review now",
    });
  }
  if ((documents?.documents.length ?? 0) === 0) {
    nextSteps.push({
      title: "Add a document (optional)",
      body: "Upload a certificate or ration card so ElderEase can suggest details from it. Scans are secondary and always confirmed by you.",
      to: "/app/documents",
      label: "Add a document",
    });
  }
  nextSteps.push({
    title: "Install the assistant in Chrome",
    body: "The floating assistant is what appears on forms. The install guide takes about two minutes.",
    to: "/app/extension",
    label: "Install guide",
  });

  return (
    <>
      <PageHeader
        eyebrow={new Date().toLocaleDateString(undefined, {
          weekday: "long",
          day: "numeric",
          month: "long",
        })}
        title={`Namaskara, ${firstName}`}
        lead={`Your assistant will speak and explain in ${languageLabel}. Everything here is under your control.`}
        actions={
          <Link className="button button--primary" to="/app/extension">
            Open assistant setup
          </Link>
        }
      />

      <div className="grid grid--3">
        <div className="card">
          <div className="stat">
            <span className="stat__value">{confirmed.length}</span>
            <span className="stat__label">details confirmed for reuse</span>
          </div>
          <Link className="button--link" to="/app/profile">
            Manage my information
          </Link>
        </div>
        <div className="card">
          <div className="stat">
            <span className="stat__value">{waiting.length}</span>
            <span className="stat__label">waiting for your confirmation</span>
          </div>
          <Link className="button--link" to="/app/profile">
            Review them
          </Link>
        </div>
        <div className="card">
          <div className="stat">
            <span className="stat__value">{documents?.documents.length ?? "—"}</span>
            <span className="stat__label">private documents stored</span>
          </div>
          <Link className="button--link" to="/app/documents">
            Open documents
          </Link>
        </div>
      </div>

      <div className="grid grid--sidebar">
        <div className="stack">
          <section className="card">
            <h2>What to do next</h2>
            <ol className="steps mt-4">
              {nextSteps.slice(0, 3).map((step) => (
                <li key={step.title}>
                  <div className="stack-sm">
                    <h3>{step.title}</h3>
                    <p className="muted">{step.body}</p>
                    <div>
                      <Link className="button button--secondary button--small" to={step.to}>
                        {step.label}
                      </Link>
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          </section>

          <section className="card">
            <div className="row row--between">
              <h2>How the assistant works on a form</h2>
              <Link className="button--link" to="/app/help">
                Full explanation
              </Link>
            </div>
            <ol className="steps mt-4">
              <li>
                <div>
                  <h3>You press the microphone</h3>
                  <p className="muted">
                    Say “Help me fill this form” in Kannada, English or Hindi. Recording stops
                    automatically when you pause, and never continues in the background.
                  </p>
                </div>
              </li>
              <li>
                <div>
                  <h3>ElderEase reads the page and prepares a review list</h3>
                  <p className="muted">
                    It uses only details you confirmed. Missing or uncertain fields are listed as
                    questions, and sensitive values are always re-checked with you.
                  </p>
                </div>
              </li>
              <li>
                <div>
                  <h3>You approve, it fills, you submit</h3>
                  <p className="muted">
                    After filling, the assistant tells you what was filled, skipped and failed. The
                    final submit button is always pressed by you.
                  </p>
                </div>
              </li>
            </ol>
          </section>
        </div>

        <div className="stack">
          <section className="card">
            <h2>Recent activity</h2>
            {activity === null ? (
              <Spinner label="Loading activity…" />
            ) : activity.length === 0 ? (
              <p className="muted">Nothing yet. Your actions will appear here.</p>
            ) : (
              <ul className="list">
                {activity.slice(0, 4).map((item) => (
                  <li key={item.id} className="list-item">
                    <div className="list-item__main">
                      <span>{item.summary}</span>
                      <span className="list-item__meta">{formatDateTime(item.created_at)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
            <Link className="button--link" to="/app/activity">
              See all activity
            </Link>
          </section>

          <section className="card card--flat">
            <h2>Practice form</h2>
            <p className="muted">
              Open a realistic pension application and try the assistant end to end. It never submits
              itself.
            </p>
            <a className="button button--secondary button--block" href={DEMO_SITE_URL}>
              Open practice form
            </a>
          </section>

          <section className="card">
            <h2>Service status</h2>
            {providersError ? (
              <Alert kind="warning">{providersError}</Alert>
            ) : providers ? (
              <div className="stack-sm small">
                {(
                  [
                    ["Speech recognition", providers.speech],
                    ["Spoken replies", providers.tts],
                    ["Document scanning", providers.ocr],
                  ] as [string, ProviderState][]
                ).map(([label, state]) => (
                  <div className="row row--between" key={label}>
                    <span>{label}</span>
                    <span className={`badge ${state.configured ? "badge--confirmed" : "badge--unverified"}`}>
                      {state.simulated ? "Demo output" : state.configured ? "Configured" : "Not configured"}
                    </span>
                  </div>
                ))}
                <p className="muted mt-2">
                  {providers.demo_mode
                    ? "The backend is running in demo mode. Simulated transcripts are labelled."
                    : "Providers are configured on the server. Keys are never sent to this page."}
                </p>
                {demoUser ? (
                  <p className="muted">Demo account: all personal data is fictional.</p>
                ) : null}
              </div>
            ) : (
              <Spinner label="Checking services…" />
            )}
          </section>
        </div>
      </div>

      {facts.length === 0 ? (
        <EmptyState title="No saved details yet">
          Add the information you usually write on forms — name, date of birth, address, phone. You
          confirm each value, and nothing is used without your approval.
        </EmptyState>
      ) : null}
    </>
  );
}
