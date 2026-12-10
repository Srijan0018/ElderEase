import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { request } from "../api/client";
import { Alert, PageHeader, formatDate } from "../components/ui";

export default function Account() {
  const { user, demoUser, signOut } = useAuth();
  const navigate = useNavigate();
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const remove = async () => {
    setError("");
    if (confirmation.trim().toUpperCase() !== "DELETE") {
      setError("Type DELETE in the box to confirm.");
      return;
    }
    setBusy(true);
    try {
      await request("/v1/profile/account/delete", {
        method: "POST",
        json: { confirm: confirmation.trim().toUpperCase() },
      });
      signOut();
      navigate("/", { replace: true });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Account"
        title="Your ElderEase account"
        lead="Account details and the option to remove everything."
      />

      <div className="grid grid--2">
        <section className="card">
          <h2>Details</h2>
          <dl className="stack-sm">
            <div>
              <dt className="muted small">Name</dt>
              <dd style={{ margin: 0, fontWeight: 700 }}>{user?.full_name || "—"}</dd>
            </div>
            <div>
              <dt className="muted small">Email</dt>
              <dd style={{ margin: 0, fontWeight: 700 }}>{user?.email}</dd>
            </div>
            <div>
              <dt className="muted small">Preferred language</dt>
              <dd style={{ margin: 0, fontWeight: 700 }}>
                {user?.preferred_language === "kn"
                  ? "Kannada"
                  : user?.preferred_language === "hi"
                    ? "Hindi"
                    : "English"}
              </dd>
            </div>
            <div>
              <dt className="muted small">Sign-in method</dt>
              <dd style={{ margin: 0 }}>
                {user?.auth_provider === "supabase"
                  ? "Supabase Auth"
                  : user?.auth_provider === "demo"
                    ? "Shared demo account"
                    : "ElderEase backend (email and password)"}
              </dd>
            </div>
            <div>
              <dt className="muted small">Member since</dt>
              <dd style={{ margin: 0 }}>{formatDate(user?.created_at)}</dd>
            </div>
          </dl>
          <div className="actions">
            <Link className="button button--secondary" to="/app/settings">
              Change settings
            </Link>
            <button
              type="button"
              className="button button--secondary"
              onClick={() => {
                signOut();
                navigate("/");
              }}
            >
              Sign out
            </button>
          </div>
        </section>

        <section className="card">
          <h2>Delete this account</h2>
          {demoUser || user?.auth_provider === "demo" ? (
            <Alert kind="warning" title="Shared demo account">
              The demo account cannot be deleted because other visitors use it. It contains only
              fictional sample information. Create your own account if you want a private one.
            </Alert>
          ) : (
            <>
              <p className="muted">
                This removes your saved details, your uploaded documents, your activity and your
                sign-in. It cannot be undone.
              </p>
              {error ? <Alert kind="danger">{error}</Alert> : null}
              <div className="field" style={{ marginTop: "12px" }}>
                <label htmlFor="delete-confirm">Type DELETE to confirm</label>
                <input
                  id="delete-confirm"
                  type="text"
                  value={confirmation}
                  onChange={(event) => setConfirmation(event.target.value)}
                  autoComplete="off"
                />
              </div>
              <button
                type="button"
                className="button button--danger"
                onClick={() => void remove()}
                disabled={busy}
              >
                {busy ? "Deleting…" : "Permanently delete my account"}
              </button>
            </>
          )}
        </section>
      </div>

      <Alert kind="info" title="Before you delete">
        If the extension is still signed in on another computer, sign out there too. Deleting the
        account invalidates the session and removes stored documents from the configured storage.
      </Alert>
    </>
  );
}
