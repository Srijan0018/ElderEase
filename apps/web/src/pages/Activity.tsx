import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { request } from "../api/client";
import { Alert, EmptyState, PageHeader, Spinner, formatDateTime } from "../components/ui";
import type { ActivityRecord } from "../../../../shared/contracts";

export default function Activity() {
  const [activity, setActivity] = useState<ActivityRecord[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const data = await request<{ activity: ActivityRecord[] }>("/v1/profile/activity");
      setActivity(data.activity);
    } catch (err) {
      setError((err as Error).message);
      setActivity([]);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const clear = async () => {
    if (!window.confirm("Clear your activity history? This only removes the list, not your saved details.")) {
      return;
    }
    setBusy(true);
    setError("");
    try {
      await request("/v1/profile/activity", { method: "DELETE" });
      await load();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Activity"
        title="What happened in your account"
        lead="A simple record of the actions you took. It does not contain your document contents, and you can clear it at any time."
        actions={
          <button
            type="button"
            className="button button--danger"
            onClick={() => void clear()}
            disabled={busy || (activity?.length ?? 0) === 0}
          >
            Clear history
          </button>
        }
      />

      {error ? <Alert kind="danger">{error}</Alert> : null}

      <section className="card">
        {activity === null ? (
          <Spinner label="Loading activity…" />
        ) : activity.length === 0 ? (
          <EmptyState title="No activity yet">
            Saving details, confirming values and scanning documents will appear here.
          </EmptyState>
        ) : (
          <ul className="list">
            {activity.map((item) => (
              <li className="list-item" key={item.id}>
                <div className="list-item__main">
                  <span className="list-item__title">{item.summary}</span>
                  <span className="list-item__meta">
                    {item.kind} · {formatDateTime(item.created_at)}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <Alert kind="info" title="Privacy">
        ElderEase does not record audio on the server by default, does not store document contents in
        the activity list, and never writes your full identification numbers into logs. Read more in{" "}
        <Link to="/app/help">Help and privacy</Link>.
      </Alert>
    </>
  );
}
