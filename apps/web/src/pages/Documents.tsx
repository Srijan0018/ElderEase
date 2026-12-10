import { useEffect, useRef, useState, type FormEvent } from "react";
import { useAuth } from "../auth/AuthContext";
import { downloadBlob, request, requestBlob } from "../api/client";
import { Alert, EmptyState, PageHeader, Spinner, formatDate } from "../components/ui";
import type {
  DocumentListResponse,
  DocumentRecord,
  OcrResponse,
} from "../../../../shared/contracts";

const DOC_TYPES = [
  { value: "other", label: "Other document" },
  { value: "aadhaar", label: "Aadhaar card" },
  { value: "ration_card", label: "Ration card" },
  { value: "income_certificate", label: "Income certificate" },
  { value: "pension_order", label: "Pension order" },
  { value: "bank_passbook", label: "Bank passbook" },
  { value: "disability_certificate", label: "Disability certificate" },
];

const MAX_BYTES_FALLBACK = 10 * 1024 * 1024;

export default function Documents() {
  const { preferences, reloadFacts } = useAuth();
  const language = preferences?.language ?? "en";
  const [data, setData] = useState<DocumentListResponse | null>(null);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [docType, setDocType] = useState("other");
  const [ocrTarget, setOcrTarget] = useState<string | null>(null);
  const [ocr, setOcr] = useState<OcrResponse | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const fileRef = useRef<HTMLInputElement>(null);

  const maxBytes = (data?.max_upload_mb ?? 10) * 1024 * 1024 || MAX_BYTES_FALLBACK;

  const load = async () => {
    try {
      const response = await request<DocumentListResponse>("/v1/documents");
      setData(response);
    } catch (err) {
      setLoadError((err as Error).message);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const upload = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    setNotice("");
    const file = fileRef.current?.files?.[0];
    if (!file) {
      setError("Choose a JPG, PNG or PDF file first.");
      return;
    }
    const allowed = ["image/jpeg", "image/png", "application/pdf"];
    if (!allowed.includes(file.type)) {
      setError("Only JPG, PNG and PDF files are accepted.");
      return;
    }
    if (file.size > maxBytes) {
      setError(`That file is too large. The limit is ${Math.round(maxBytes / (1024 * 1024))} MB.`);
      return;
    }
    setBusy(true);
    const form = new FormData();
    form.append("file", file);
    form.append("doc_type", docType);
    try {
      await request<DocumentRecord>("/v1/documents", { method: "POST", form });
      if (fileRef.current) fileRef.current.value = "";
      await load();
      setNotice("Uploaded. Your file is private to your account.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const view = async (record: DocumentRecord) => {
    setError("");
    try {
      const blob = await requestBlob(`/v1/documents/${record.id}/file`);
      const url = URL.createObjectURL(blob);
      window.open(url, "_blank", "noopener");
      window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const download = async (record: DocumentRecord) => {
    setError("");
    try {
      const blob = await requestBlob(`/v1/documents/${record.id}/file`);
      downloadBlob(blob, record.filename);
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const scan = async (record: DocumentRecord) => {
    setError("");
    setNotice("");
    setOcr(null);
    setSelected(new Set());
    setOcrTarget(record.id);
    setBusy(true);
    try {
      const response = await request<OcrResponse>(
        `/v1/documents/${record.id}/ocr?language=${language}`,
        { method: "POST" }
      );
      setOcr(response);
      setSelected(new Set(response.fields.map((field) => field.field_key)));
      await load();
    } catch (err) {
      setError((err as Error).message);
      setOcrTarget(null);
    } finally {
      setBusy(false);
    }
  };

  const saveExtracted = async () => {
    if (!ocr) return;
    setError("");
    setBusy(true);
    let saved = 0;
    try {
      for (const field of ocr.fields) {
        if (!selected.has(field.field_key)) continue;
        await request("/v1/profile/facts", {
          method: "POST",
          json: {
            field_key: field.field_key,
            label: field.label,
            value: field.value,
            language,
            source: "document_ocr",
            status: "document_extracted",
          },
        });
        saved += 1;
      }
      await reloadFacts();
      setNotice(
        `${saved} value${saved === 1 ? "" : "s"} saved as “from a document — confirm”. Please check them on the My information page before they can be used.`
      );
      setOcr(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async (record: DocumentRecord) => {
    if (!window.confirm(`Delete “${record.filename}”? It will be removed from your account.`)) return;
    setBusy(true);
    try {
      await request(`/v1/documents/${record.id}`, { method: "DELETE" });
      if (ocrTarget === record.id) {
        setOcrTarget(null);
        setOcr(null);
      }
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
        eyebrow="Private documents"
        title="Certificates and papers"
        lead="Upload a clear photo or PDF. Scanning is a secondary feature: it suggests details, shows where each one came from, and never claims a document is genuine."
      />

      {error ? <Alert kind="danger">{error}</Alert> : null}
      {notice ? <Alert kind="success">{notice}</Alert> : null}
      {loadError ? <Alert kind="danger">{loadError}</Alert> : null}

      <div className="grid grid--sidebar">
        <section className="card">
          <div className="row row--between">
            <h2>Your documents</h2>
            {data ? <span className="badge badge--info">{data.documents.length} stored</span> : null}
          </div>
          {data === null ? (
            <Spinner label="Loading your documents…" />
          ) : data.documents.length === 0 ? (
            <div style={{ marginTop: "16px" }}>
              <EmptyState title="No documents yet">
                Upload a pension order, ration card or income certificate using the form beside this
                list.
              </EmptyState>
            </div>
          ) : (
            <ul className="list" style={{ marginTop: "16px" }}>
              {data.documents.map((record) => (
                <li className="list-item" key={record.id}>
                  <div className="list-item__main">
                    <span className="list-item__title">{record.filename}</span>
                    <span className="list-item__meta">
                      {record.doc_type.replace(/_/g, " ")} · {(record.size_bytes / 1024).toFixed(0)} KB ·{" "}
                      {formatDate(record.created_at)} ·{" "}
                      {record.ocr_status === "completed"
                        ? `scanned (${record.ocr_provider || "provider"})`
                        : record.ocr_status === "failed"
                          ? "scan failed"
                          : "not scanned"}
                    </span>
                  </div>
                  <div className="list-item__actions">
                    <button
                      type="button"
                      className="button button--small button--secondary"
                      onClick={() => void view(record)}
                    >
                      View
                    </button>
                    <button
                      type="button"
                      className="button button--small button--secondary"
                      onClick={() => void download(record)}
                    >
                      Download
                    </button>
                    <button
                      type="button"
                      className="button button--small button--primary"
                      onClick={() => void scan(record)}
                      disabled={busy}
                    >
                      {busy && ocrTarget === record.id ? "Scanning…" : "Scan"}
                    </button>
                    <button
                      type="button"
                      className="button button--small button--danger"
                      onClick={() => void remove(record)}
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

        <section className="card card--accent">
          <h2>Upload a document</h2>
          <form onSubmit={upload}>
            <div className="field">
              <label htmlFor="doc-file">File (JPG, PNG or PDF)</label>
              <input
                id="doc-file"
                ref={fileRef}
                type="file"
                accept="image/jpeg,image/png,application/pdf"
              />
              <p className="hint">Maximum {Math.round(maxBytes / (1024 * 1024))} MB.</p>
            </div>
            <div className="field">
              <label htmlFor="doc-type">What kind of document is it?</label>
              <select
                id="doc-type"
                value={docType}
                onChange={(event) => setDocType(event.target.value)}
              >
                {DOC_TYPES.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            <button className="button button--primary button--block" type="submit" disabled={busy}>
              {busy && !ocrTarget ? "Uploading…" : "Upload privately"}
            </button>
          </form>
          <p className="small muted" style={{ marginTop: "12px" }}>
            Files are stored in your own account area. Do not upload documents that do not belong to
            you.
          </p>
        </section>
      </div>

      {ocr ? (
        <section className="card" aria-live="polite">
          <div className="row row--between">
            <h2>What the scan found</h2>
            <button type="button" className="button--link" onClick={() => setOcr(null)}>
              Close
            </button>
          </div>
          {ocr.simulated ? (
            <Alert kind="warning" title="Simulated scan">
              No document-scanning provider is configured, so these values are a demonstration sample,
              not a reading of your file.
            </Alert>
          ) : (
            <Alert kind="info" title={`Scanned with ${ocr.provider}`}>
              Machine reading is imperfect, especially for handwritten or photographed documents.
              Check every value before saving. A scan says nothing about whether a document is
              genuine.
            </Alert>
          )}
          {ocr.warnings.length > 0 ? (
            <ul className="notice-list">
              {ocr.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          ) : null}
          {ocr.fields.length === 0 ? (
            <p className="muted">
              No structured details were found. You can read the extracted text below and add values
              manually on the My information page.
            </p>
          ) : (
            <ul className="list" style={{ margin: "16px 0" }}>
              {ocr.fields.map((field) => (
                <li className="list-item" key={field.field_key}>
                  <label className="checkbox-row" style={{ flex: 1 }}>
                    <input
                      type="checkbox"
                      checked={selected.has(field.field_key)}
                      onChange={(event) => {
                        const next = new Set(selected);
                        if (event.target.checked) next.add(field.field_key);
                        else next.delete(field.field_key);
                        setSelected(next);
                      }}
                    />
                    <span>
                      <strong>{field.label}</strong>
                      <br />
                      {field.value}
                      <br />
                      <span className="small muted">Needs your confirmation before reuse</span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          )}
          <details className="faq">
            <summary>Show the raw extracted text</summary>
            <p style={{ whiteSpace: "pre-wrap" }}>{ocr.text || "No text was extracted."}</p>
          </details>
          <div className="actions">
            <button
              type="button"
              className="button button--primary"
              onClick={() => void saveExtracted()}
              disabled={busy || selected.size === 0 || ocr.fields.length === 0}
            >
              Save selected values for review
            </button>
            <button type="button" className="button button--secondary" onClick={() => setOcr(null)}>
              Discard
            </button>
          </div>
        </section>
      ) : null}

      <Alert kind="info" title="Scanning limits">
        Printed text in Kannada, English and Hindi works best. Handwriting, shadows, blurred photos
        and rotated pages reduce accuracy, and some scripts may not be supported by the configured
        provider at all. ElderEase tells you which provider ran and labels simulated results.
      </Alert>
    </>
  );
}
