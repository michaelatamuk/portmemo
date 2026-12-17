import { Link } from "react-router-dom";
import { formatDate } from "../api/client";
import { Badge } from "../components/Layout";
import type { Status, TransferSummary } from "../types";

export function HomePage({ status, transfers }: { status: Status; transfers: TransferSummary[] }) {
  const metrics = status.metrics;
  const recent = transfers.slice(0, 3);
  return (
    <>
      <section className="hero" style={{ paddingBottom: 12 }}>
        <div className="eyebrow">Hand off your AI context</div>
        <h1>Move your context. Keep your memory where it belongs.</h1>
        <p className="lede">
          Portmemo is a local transfer wizard between AI assistants. No new memory silo, no account, no cloud.
        </p>
        <div className="row">
          <Link className="btn" to="/new">
            Start a transfer
          </Link>
          <Link className="btn btn--ghost" to="/transfers">
            Recent transfers
          </Link>
        </div>
      </section>

      <div className="grid g4" style={{ margin: "10px 0 22px" }}>
        <div className="card metric">
          <b>{metrics.transfers_in_vault}</b>
          <span>transfer sessions in vault</span>
        </div>
        <div className="card metric">
          <b>{metrics.handoffs_generated}</b>
          <span>handoffs generated (real)</span>
        </div>
        <div className="card metric">
          <b>{metrics.active_mcp_tokens}</b>
          <span>active MCP tokens</span>
        </div>
        <div className="card metric">
          <b>{metrics.time_to_first_handoff_seconds != null ? `${metrics.time_to_first_handoff_seconds}s` : "—"}</b>
          <span>to first handoff</span>
        </div>
      </div>

      <div className="grid g2">
        <div className="card card--accent">
          <h2>Your next handoff</h2>
          <p className="muted">
            Copy a prompt into the assistant that knows you, paste its answer, pick what moves, and build a pack for the
            next assistant.
          </p>
          <Link className="btn" to="/new">
            Start a transfer →
          </Link>
        </div>
        <div className="card">
          <div className="section-title" style={{ marginTop: 0 }}>
            <h3>Recent transfers</h3>
            <Link className="link-btn small" to="/transfers">
              View all
            </Link>
          </div>
          {recent.length === 0 ? (
            <p className="muted small">No transfers yet. Start with the prompt card — it takes about two minutes.</p>
          ) : (
            recent.map((transfer) => (
              <div className="item" style={{ marginBottom: 8 }} key={transfer.id}>
                <div className="grow">
                  <strong>{transfer.title}</strong>
                  <div className="small muted">
                    {transfer.item_count} items · {transfer.pack_count} handoff{transfer.pack_count === 1 ? "" : "s"} · updated{" "}
                    {formatDate(transfer.updated_at)}
                  </div>
                </div>
                <Badge>{transfer.status}</Badge>
                <Link className="btn btn--soft btn--sm" to={`/transfer/${transfer.id}`}>
                  Open
                </Link>
              </div>
            ))
          )}
        </div>
      </div>
    </>
  );
}
