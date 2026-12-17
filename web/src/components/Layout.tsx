import { NavLink, Link } from "react-router-dom";
import type { ReactNode } from "react";

const NAV = [
  { to: "/", label: "Home", end: true },
  { to: "/new", label: "New transfer" },
  { to: "/transfers", label: "Transfers" },
  { to: "/agents", label: "Agents" },
  { to: "/settings", label: "Audit & settings" },
];

export function AppShell({ children, offline }: { children: ReactNode; offline: boolean }) {
  return (
    <>
      <header className="topbar">
        <div className="topbar__in">
          <Link className="brand" to="/">
            <img src="/icons/icon.svg" alt="" />
            <span>
              Portmemo<small>hand off your AI context</small>
            </span>
          </Link>
          <nav className="nav" aria-label="Main navigation">
            {NAV.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => (isActive ? "on" : "")}>
                {item.label}
              </NavLink>
            ))}
          </nav>
          <span className="local-chip">{offline ? "Offline" : "● Local only"}</span>
        </div>
      </header>
      {offline && (
        <div className="offline-banner" role="status">
          Offline — showing the cached app shell. Drafts are saved on this device; parsing, building handoffs and saving need
          the local Portmemo server.
        </div>
      )}
      <main className="shell">
        {children}
        <footer className="footer">
          <span>Portmemo is a transfer wizard, not a memory vault. Transfer sessions stay on this computer and can be deleted anytime.</span>
          <span>No account · no telemetry · nothing leaves your machine by default</span>
        </footer>
      </main>
    </>
  );
}

export function Badge({ children, tone = "default" }: { children: ReactNode; tone?: "default" | "amber" | "red" | "plain" }) {
  const cls = tone === "amber" ? "badge badge--amber" : tone === "red" ? "badge badge--red" : tone === "plain" ? "badge badge--plain" : "badge";
  return <span className={cls}>{children}</span>;
}

export function Pack({ content, maxHeight, testId = "pack-content" }: { content: string; maxHeight?: number; testId?: string }) {
  return (
    <pre className="pack" style={maxHeight ? { maxHeight } : undefined} data-testid={testId}>
      {content}
    </pre>
  );
}

export function SectionTitle({ title, extra }: { title: string; extra?: ReactNode }) {
  return (
    <div className="section-title">
      <h3>{title}</h3>
      {extra}
    </div>
  );
}
