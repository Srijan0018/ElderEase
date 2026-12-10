import type { ReactNode } from "react";
import type { FactStatus } from "../../../../shared/contracts";

export function Alert({
  kind = "info",
  title,
  children,
}: {
  kind?: "info" | "success" | "warning" | "danger";
  title?: string;
  children: ReactNode;
}) {
  const icons = { info: "ℹ", success: "✓", warning: "!", danger: "!" };
  return (
    <div className={`alert alert--${kind}`} role={kind === "danger" ? "alert" : undefined}>
      <span className="alert__icon" aria-hidden="true">
        {icons[kind]}
      </span>
      <div>
        {title ? <strong>{title}</strong> : null}
        {title ? <br /> : null}
        {children}
      </div>
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  lead,
  actions,
}: {
  eyebrow?: string;
  title: string;
  lead?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="page-head row row--between">
      <div>
        {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
        <h1>{title}</h1>
        {lead ? <p className="lead">{lead}</p> : null}
      </div>
      {actions ? <div className="row">{actions}</div> : null}
    </header>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <p className="loading-line" role="status">
      <span className="spinner" aria-hidden="true" />
      {label}
    </p>
  );
}

const STATUS_INFO: Record<FactStatus, { label: string; className: string }> = {
  user_confirmed: { label: "Confirmed by you", className: "badge--confirmed" },
  document_confirmed: { label: "Document confirmed", className: "badge--confirmed" },
  unverified: { label: "Not confirmed", className: "badge--unverified" },
  document_extracted: { label: "From a document — confirm", className: "badge--unverified" },
  rejected: { label: "Rejected", className: "badge--rejected" },
};

export function StatusBadge({ status }: { status: FactStatus }) {
  const info = STATUS_INFO[status] || { label: status, className: "" };
  return <span className={`badge ${info.className}`}>{info.label}</span>;
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="card card--flat center">
      <h3>{title}</h3>
      {children ? <p className="muted">{children}</p> : null}
    </div>
  );
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export function formatDateTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
