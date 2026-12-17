import type { ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { Bee, Ico } from "./Dm";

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

const TABS: { to: string; label: string; icon: "import" | "memory" | "history" | "service"; end?: boolean }[] = [
  { to: "/", label: "Import", icon: "import", end: true },
  { to: "/memory", label: "Memory", icon: "memory" },
  { to: "/history", label: "History", icon: "history" },
  { to: "/service", label: "Service", icon: "service" },
];

function screenTitle(pathname: string): string {
  if (pathname === "/" || pathname === "") return "Memory import";
  if (pathname.startsWith("/memory")) return "Memory";
  if (pathname.startsWith("/history")) return "Import history";
  return "Service";
}

/** Simulated DigitalMate phone surface: primary GUI lives inside the assistant, not on a landing page. */
function DmPhoneShell({ children, offline }: { children: ReactNode; offline: boolean }) {
  const location = useLocation();
  return (
    <div className="dm-stage">
      <div className="dm-backdrop" aria-hidden="true" />
      <div className="dm-phone" data-testid="dm-phone">
        <div className="dm-status" aria-hidden="true">
          <span>9:41</span>
          <span className="dm-status__island" />
          <span className="dm-status__icons">
            <i />
            <i />
            <i />
          </span>
        </div>
        <header className="dm-apphead">
          <span className="dm-apphead__bee">
            <Bee size={36} />
          </span>
          <div className="dm-apphead__title">
            <strong>DigitalMate</strong>
            <small>{screenTitle(location.pathname)}</small>
          </div>
          <span className="dm-local-dot" title="Runs locally on this device">
            Local
          </span>
        </header>
        {offline && (
          <div className="dm-offline" role="status">
            Offline — your draft is saved on this device. Reconnect to read or add memories.
          </div>
        )}
        <div className="dm-screen" data-testid="dm-screen">
          {children}
        </div>
        <nav className="dm-tabbar" aria-label="DigitalMate sections">
          {TABS.map((tab) => (
            <NavLink key={tab.to} to={tab.to} end={tab.end} className={({ isActive }) => (isActive ? "on" : "")}>
              <Ico name={tab.icon} size={21} />
              <span>{tab.label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
      <p className="dm-stage__note">
        DigitalMate memory import <span>·</span> powered by <strong>Portmemo</strong>
      </p>
    </div>
  );
}

/** Developer/evaluator console for the underlying import service. */
function ServiceShell({ children, offline }: { children: ReactNode; offline: boolean }) {
  return (
    <div className="svc">
      <header className="svc-top">
        <div className="svc-top__in">
          <Link className="svc-brand" to="/service">
            <span className="svc-brand__bee">
              <Bee size={30} />
            </span>
            <span>
              <strong>Portmemo Service</strong>
              <small>Memory import engine behind DigitalMate</small>
            </span>
          </Link>
          <Link className="btn btn--ghost btn--sm" to="/" data-testid="back-to-dm">
            ← Back to DigitalMate
          </Link>
        </div>
      </header>
      {offline && (
        <div className="offline-banner" role="status">
          Offline — service tools need the local Portmemo server.
        </div>
      )}
      <main className="svc-main">
        {children}
        <footer className="svc-footer">
          <span>Portmemo · Memory import for AI assistants</span>
          <span>Runs locally · no account · no telemetry</span>
        </footer>
      </main>
    </div>
  );
}

export function Shell({ children, offline }: { children: ReactNode; offline: boolean }) {
  const location = useLocation();
  if (location.pathname.startsWith("/service")) {
    return <ServiceShell offline={offline}>{children}</ServiceShell>;
  }
  return <DmPhoneShell offline={offline}>{children}</DmPhoneShell>;
}
