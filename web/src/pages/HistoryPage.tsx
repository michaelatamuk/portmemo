import { useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage, formatDate } from "../api/client";
import { Bee, Ico, ProviderTile } from "../components/Dm";
import { providerFor } from "../lib/dm";
import type { TransferSummary } from "../types";

export function HistoryPage({
  transfers,
  notify,
  refresh,
  offline,
}: {
  transfers: TransferSummary[];
  notify: (message: string, bad?: boolean) => void;
  refresh: () => Promise<unknown>;
  offline: boolean;
}) {
  const [busyId, setBusyId] = useState<string | null>(null);

  async function remove(transfer: TransferSummary) {
    if (!window.confirm(`Remove the memory imported from ${providerFor(transfer.source_assistant).name}? DigitalMate will forget what came from this import.`)) return;
    setBusyId(transfer.id);
    try {
      await api(`/api/transfers/${transfer.id}`, { method: "DELETE" });
      await refresh();
      notify("Import removed from DigitalMate.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusyId(null);
    }
  }

  async function clearAll() {
    if (!window.confirm("Remove every imported memory and history entry from DigitalMate? This cannot be undone.")) return;
    setBusyId("all");
    try {
      await api("/api/transfers", { method: "DELETE" });
      await refresh();
      notify("All imports removed.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="imp">
      <div className="page-head">
        <div className="eyebrow">Import history</div>
        <h1>Everything you’ve brought in</h1>
        <p className="lede">Each import stays on this device. Open one to see how it lives in DigitalMate, or remove it for good.</p>
      </div>

      {transfers.length === 0 ? (
        <div className="dm-empty">
          <Bee size={64} />
          <h1>No imports yet</h1>
          <p>Bring your memory from ChatGPT, Claude, Gemini, Kimi, Doubao, Qwen or another assistant.</p>
          <Link className="btn btn--block" to="/">
            Import memory
          </Link>
        </div>
      ) : (
        <>
          <div className="history-list">
            {transfers.map((transfer) => (
              <article className="history-card" key={transfer.id} data-testid="history-card">
                <div className="history-card__flow" aria-hidden="true">
                  <ProviderTile id={transfer.source_assistant} size={36} />
                  <span className="history-card__arrow">
                    <Ico name="arrow" size={14} />
                  </span>
                  <span className="history-card__bee">
                    <Bee size={26} />
                  </span>
                </div>
                <div className="history-card__body">
                  <strong>{transfer.title}</strong>
                  <small>
                    {transfer.item_count} memories · {formatDate(transfer.updated_at)}
                    {transfer.demo ? " · sample" : ""}
                  </small>
                  <div className="history-card__actions">
                    <Link className="btn btn--soft btn--sm" to={`/memory/${transfer.id}`}>
                      View memory
                    </Link>
                    <button className="dm-linkbtn dm-linkbtn--danger" onClick={() => remove(transfer)} disabled={busyId !== null || offline}>
                      Remove
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
          <button className="dm-linkbtn dm-linkbtn--danger history-clear" onClick={clearAll} disabled={busyId !== null || offline}>
            Clear all imported memory
          </button>
        </>
      )}
    </div>
  );
}
