import { Link, NavLink, useNavigate } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "../auth/AuthContext";
import { useProviders } from "../api/useProviders";
import { Alert } from "./ui";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link className="brand" to="/" aria-label="ElderEase AI home">
      <span className="brand__mark" aria-hidden="true">
        ಇ
      </span>
      <span>
        <span className="brand__name">ElderEase AI</span>
        {compact ? null : <span className="brand__tag">Voice help for forms · Kannada · English · Hindi</span>}
      </span>
    </Link>
  );
}

export function PublicHeader() {
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Brand />
        <nav className="nav" aria-label="Main">
          <Link to="/signin">Sign in</Link>
          <Link to="/register">Create account</Link>
        </nav>
      </div>
    </header>
  );
}

export function PublicFooter() {
  return (
    <footer className="site-footer">
      <div className="container site-footer__inner">
        <div>
          <p>
            <strong>ElderEase AI</strong> — a voice-first accessibility assistant for senior citizens.
          </p>
          <p className="small">
            ElderEase helps you understand and fill forms. It never submits, signs or pays for you,
            and it is not an official government service. Always check your answers.
          </p>
        </div>
        <div className="stack-sm small">
          <Link to="/signin">Sign in</Link>
          <Link to="/register">Create an account</Link>
          <Link to="/help">Help and privacy</Link>
        </div>
      </div>
    </footer>
  );
}

export function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <PublicHeader />
      <main id="main">{children}</main>
      <PublicFooter />
    </>
  );
}

const NAV_ITEMS = [
  { to: "/app", label: "Home", end: true },
  { to: "/app/profile", label: "My information" },
  { to: "/app/documents", label: "Documents" },
  { to: "/app/settings", label: "Settings" },
  { to: "/app/activity", label: "Activity" },
  { to: "/app/extension", label: "Extension" },
  { to: "/app/help", label: "Help" },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const { user, signOut, demoUser } = useAuth();
  const { providers } = useProviders();
  const navigate = useNavigate();

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <header className="site-header">
        <div className="container header-inner">
          <Brand compact />
          <nav className="nav" aria-label="Main">
            {NAV_ITEMS.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end}>
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="header-user">
            <span>
              Signed in as <strong>{user?.full_name || user?.email}</strong>
            </span>
            <button
              type="button"
              className="button button--small button--secondary"
              onClick={() => {
                signOut();
                navigate("/");
              }}
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main id="main" className="page">
        <div className="container stack">
          {demoUser ? (
            <Alert kind="warning" title="Demo account">
              You are using the demonstration account with fictional sample information. Speech
              transcripts and document scans are clearly labelled as simulated.
            </Alert>
          ) : null}
          {providers?.demo_mode ? (
            <Alert kind="info" title="Demo mode is active">
              No speech provider is configured, so the floating assistant will show pre-written
              sample transcripts. Everything else (mapping, confirmation, filling) is real.
            </Alert>
          ) : null}
          {children}
        </div>
      </main>
      <PublicFooter />
    </>
  );
}
