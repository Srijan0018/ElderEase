import { useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { request } from "../api/client";
import {
  Alert,
  EmptyState,
  PageHeader,
  StatusBadge,
  formatDate,
} from "../components/ui";
import {
  FACT_KEYS,
  type FactStatus,
  type SavedFact,
} from "../../../../shared/contracts";

const APPROVED = new Set<FactStatus>(["user_confirmed", "document_confirmed"]);

export default function Profile() {
  const { facts, preferences, reloadFacts, user } = useAuth();
  const language = preferences?.language ?? "en";
  const [fieldKey, setFieldKey] = useState("full_name");
  const [value, setValue] = useState("");
  const [confirmNow, setConfirmNow] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<SavedFact | null>(null);
  const [editValue, setEditValue] = useState("");
  const [notice, setNotice] = useState("");

  const labelFor = (key: string): string => {
    const entry = FACT_KEYS.find((item) => item.key === key);
    return entry ? entry.labels[language] || entry.label : key;
  };

  const sorted = useMemo(() => {
    const order = new Map(FACT_KEYS.map((item, index) => [item.key, index]));
    return [...facts].sort(
      (a, b) => (order.get(a.field_key) ?? 99) - (order.get(b.field_key) ?? 99)
    );
  }, [facts]);

  const confirmedCount = facts.filter((fact) => APPROVED.has(fact.status)).length;

  const addFact = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setNotice("");
    if (!value.trim()) {
      setError("Please type the value before saving.");
      return;
    }
    setBusy(true);
    try {
      await request("/v1/profile/facts", {
        method: "POST",
        json: {
          field_key: fieldKey,
          label: labelFor(fieldKey),
          value: value.trim(),
          language,
          source: "user_input",
          confirm_now: confirmNow,
        },
      });
      setValue("");
      await reloadFacts();
      setNotice(
        confirmNow
          ? "Saved and confirmed. The assistant may now use this value after showing it to you again."
          : "Saved, but not confirmed. It will not be used until you confirm it."
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const confirmFact = async (fact: SavedFact) => {
    setBusy(true);
    setError("");
    try {
      await request(`/v1/profile/facts/${fact.id}/confirm`, { method: "POST" });
      await reloadFacts();
      setNotice(`Confirmed: ${fact.label}.`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const saveEdit = async (event: FormEvent) => {
    event.preventDefault();
    if (!editing) return;
    if (!editValue.trim()) {
      setError("The value cannot be empty. Use Delete instead.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await request(`/v1/profile/facts/${editing.id}`, {
        method: "PATCH",
        json: { value: editValue.trim(), status: "unverified" },
      });
      setEditing(null);
      setEditValue("");
      await reloadFacts();
      setNotice("Updated. Because the value changed, please confirm it again.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const removeFact = async (fact: SavedFact) => {
    if (!window.confirm(`Delete “${fact.label}” from your saved information? This cannot be undone.`)) {
      return;
    }
    setBusy(true);
    try {
      await request(`/v1/profile/facts/${fact.id}`, { method: "DELETE" });
      await reloadFacts();
      setNotice("Deleted.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Your information"
        title="Details the assistant may use"
        lead="ElderEase only reuses values you have confirmed, and it shows them to you again before filling a form. Change or delete anything at any time."
      />

      {error ? <Alert kind="danger">{error}</Alert> : null}
      {notice ? <Alert kind="success">{notice}</Alert> : null}

      <div className="grid grid--sidebar">
        <section className="card">
          <div className="row row--between">
            <h2>Saved details</h2>
            <span className="badge badge--info">
              {confirmedCount} confirmed · {facts.length} total
            </span>
          </div>

          {sorted.length === 0 ? (
            <div style={{ marginTop: "16px" }}>
              <EmptyState title="Nothing saved yet">
                Add your name, date of birth and address using the form beside this list.
              </EmptyState>
            </div>
          ) : (
            <ul className="list" style={{ marginTop: "16px" }}>
              {sorted.map((fact) => (
                <li className="list-item" key={fact.id}>
                  <div className="list-item__main">
                    <span className="list-item__title">{fact.label}</span>
                    <span style={{ fontSize: "1.05rem", wordBreak: "break-word" }}>{fact.value}</span>
                    <span className="list-item__meta">
                      <StatusBadge status={fact.status} />{" "}
                      {fact.last_confirmed_at
                        ? `Last confirmed ${formatDate(fact.last_confirmed_at)}`
                        : "Not confirmed yet"}
                      {fact.sensitive ? " · sensitive" : ""}
                    </span>
                  </div>
                  <div className="list-item__actions">
                    {!APPROVED.has(fact.status) ? (
                      <button
                        type="button"
                        className="button button--small button--primary"
                        onClick={() => void confirmFact(fact)}
                        disabled={busy}
                      >
                        Confirm
                      </button>
                    ) : null}
                    <button
                      type="button"
                      className="button button--small button--secondary"
                      onClick={() => {
                        setEditing(fact);
                        setEditValue(fact.value);
                        setError("");
                      }}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      className="button button--small button--danger"
                      onClick={() => void removeFact(fact)}
                      disabled={busy}
                    >
                      Delete
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <div className="stack">
          <section className="card card--accent">
            <h2>{editing ? "Edit a detail" : "Add a detail"}</h2>
            {editing ? (
              <form onSubmit={saveEdit}>
                <p className="muted">
                  Changing <strong>{editing.label}</strong>. After saving, you must confirm the new
                  value before it is used again.
                </p>
                <div className="field">
                  <label htmlFor="edit-value">New value</label>
                  <input
                    id="edit-value"
                    type="text"
                    value={editValue}
                    onChange={(event) => setEditValue(event.target.value)}
                    autoFocus
                  />
                </div>
                <div className="actions">
                  <button className="button button--primary" type="submit" disabled={busy}>
                    Save change
                  </button>
                  <button
                    type="button"
                    className="button button--secondary"
                    onClick={() => setEditing(null)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            ) : (
              <form onSubmit={addFact}>
                <div className="field">
                  <label htmlFor="field-key">What is this detail?</label>
                  <select
                    id="field-key"
                    value={fieldKey}
                    onChange={(event) => setFieldKey(event.target.value)}
                  >
                    {FACT_KEYS.map((item) => (
                      <option value={item.key} key={item.key}>
                        {item.labels[language] || item.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="fact-value">Value</label>
                  <input
                    id="fact-value"
                    type="text"
                    value={value}
                    onChange={(event) => setValue(event.target.value)}
                    placeholder={
                      fieldKey === "date_of_birth"
                        ? "For example 14 August 1952"
                        : fieldKey === "phone"
                          ? "10-digit mobile number"
                          : "Type it exactly as it appears on your documents"
                    }
                  />
                  <p className="hint">
                    Spelling and numbers matter. ElderEase repeats sensitive values so you can check
                    them, but it cannot guarantee perfect recognition.
                  </p>
                </div>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={confirmNow}
                    onChange={(event) => setConfirmNow(event.target.checked)}
                  />
                  <span>
                    I have checked this value and confirm it is correct (it may then be offered when
                    filling forms)
                  </span>
                </label>
                <div className="actions">
                  <button className="button button--primary" type="submit" disabled={busy}>
                    {busy ? "Saving…" : "Save detail"}
                  </button>
                </div>
              </form>
            )}
          </section>

          <section className="card card--flat">
            <h3>How your details are used</h3>
            <ul className="notice-list">
              <li>Only confirmed values are matched to form fields.</li>
              <li>You see every proposed value before anything is filled.</li>
              <li>
                The assistant sends only the field labels and the values it proposes — not the whole
                page.
              </li>
              <li>
                You can delete any value here, or delete the whole account from{" "}
                <Link to="/app/account">Account</Link>.
              </li>
            </ul>
            {user ? (
              <p className="small muted" style={{ marginTop: "10px" }}>
                Signed in as {user.email}
              </p>
            ) : null}
          </section>
        </div>
      </div>
    </>
  );
}
