import { useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api/client";
import { Badge } from "../components/Layout";
import type { TransferSummary } from "../types";

export function TransfersPage({
  transfers,
  notify,
  refresh,
}: {
  transfers: TransferSummary[];
  notify: (message: string, bad?: boolean) => void;
  refresh: () => Promise<unknown>;
}) {
  const [busy, setBusy] = useState(false);

  async function clearAll() {
    if (!window.confirm("Delete ALL transfer sessions and revoke their MCP tokens? Export a backup first if you need one. This cannot be undone.")) return;
    setBusy(true);
    try {
      await api("/api/transfers", { method: "DELETE" });
      await refresh();
      notify("All transfer sessions deleted.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="row between" style={{ margin: "34px 0 18px" }}>
        <div>
          <div className="eyebrow">History</div>
          <h2 style={{ fontSize: 34, margin: "6px 0 4px" }}>Import sessions</h2>
          <p className="muted" style={{ margin: 0 }}>
            Each DigitalMate import stored by the Portmemo service. Open one to inspect handoffs, exports and agent tokens.
          </p>
        </div>
        <div className="row">
          <Link className="btn btn--ghost" to="/">
            Back to DigitalMate
          </Link>
          {transfers.length > 0 && (
            <button className="btn btn--ghost" onClick={clearAll} disabled={busy}>
              Clear all
            </button>
          )}
        </div>
      </div>
      {transfers.length === 0 ? (
        <div className="card">
          <p className="muted">
            No imports yet.{" "}
            <Link className="link-btn" to="/">
              Import memory in DigitalMate
            </Link>
            .
          </p>
        </div>
      ) : (
        <div className="grid g2">
          {transfers.map((transfer) => (
            <div className="card" key={transfer.id}>
              <div className="row between">
                <h3>{transfer.title}</h3>
                <Badge tone={transfer.status === "built" ? "default" : "amber"}>{transfer.status}</Badge>
              </div>
              <p className="muted small">
                From {transfer.source_assistant} · {transfer.item_count} items · {transfer.pack_count} handoffs
                {transfer.demo ? " · fictional demo" : ""}
              </p>
              <p className="small">
                {transfer.latest_handoff ? (
                  <>
                    Latest handoff → <strong>{transfer.latest_handoff.destination}</strong> for “{transfer.latest_handoff.purpose}” · ~
                    {transfer.latest_handoff.estimated_tokens} tokens
                  </>
                ) : (
                  "No handoff yet"
                )}
              </p>
              <div className="row">
                <Link className="btn btn--soft btn--sm" to={`/service/sessions/${transfer.id}`}>
                  Open transfer
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
