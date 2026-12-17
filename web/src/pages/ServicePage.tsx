import { Link } from "react-router-dom";
import { Bee } from "../components/Dm";
import type { Status } from "../types";

/** Developer/evaluator hub for the Portmemo service embedded behind DigitalMate. */
export function ServicePage({ status }: { status: Status }) {
  const metrics = status.metrics;
  return (
    <>
      <div className="svc-hero">
        <div className="eyebrow">Portmemo Service</div>
        <h1>The import engine behind DigitalMate</h1>
        <p className="lede">
          The screens in DigitalMate are powered by this local service: prompt kits, extraction, secret removal, source
          connectors, DigitalMate memory mapping, read-only MCP access and audit. Everything runs on this machine.
        </p>
      </div>

      <div className="grid g3">
        <Link className="svc-card" to="/service/mcp">
          <span className="eyebrow">Agents</span>
          <h2>MCP access</h2>
          <p>Give a coding agent read-only access to one imported profile through scoped, revocable tokens.</p>
          <span className="svc-card__link">Open MCP connections →</span>
        </Link>
        <Link className="svc-card" to="/service/sessions">
          <span className="eyebrow">Import sessions</span>
          <h2>Handoffs &amp; exports</h2>
          <p>Inspect a transfer, rebuild a handoff with a token budget, export DigitalMate / jiuwenswarm artifacts or polish it with AI.</p>
          <span className="svc-card__link">Open import sessions →</span>
        </Link>
        <Link className="svc-card" to="/service/settings">
          <span className="eyebrow">Operations</span>
          <h2>Audit, backup &amp; AI endpoint</h2>
          <p>Review the hash-chained audit log, download encrypted backups, restore data and configure the optional AI endpoint.</p>
          <span className="svc-card__link">Open audit &amp; settings →</span>
        </Link>
      </div>

      <div className="card svc-metrics">
        <div className="metrics">
          <div className="metric">
            <b>{metrics.transfers_in_vault}</b>
            <span>imports on this device</span>
          </div>
          <div className="metric">
            <b>{metrics.items_in_vault}</b>
            <span>memories imported</span>
          </div>
          <div className="metric">
            <b>{metrics.active_mcp_tokens}</b>
            <span>active MCP tokens</span>
          </div>
          <div className="metric">
            <b>{status.version}</b>
            <span>Portmemo service</span>
          </div>
        </div>
        <div className="svc-metrics__note">
          <Bee size={28} /> Data folder: <span className="mono">{status.home}</span>
        </div>
      </div>
    </>
  );
}
