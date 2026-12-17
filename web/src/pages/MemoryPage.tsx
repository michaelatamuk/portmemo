import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, errorMessage, formatDate } from "../api/client";
import { Bee, DmMemoryProfile, Ico, ProviderTile } from "../components/Dm";
import { getLastImportId, providerFor } from "../lib/dm";
import type { DigitalMateMemory, TransferSummary } from "../types";

export function MemoryPage({
  transfers,
  offline,
}: {
  transfers: TransferSummary[];
  offline: boolean;
}) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [memory, setMemory] = useState<DigitalMateMemory | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const targetId = useMemo(() => {
    if (id) return id;
    const last = getLastImportId();
    if (last && transfers.some((transfer) => transfer.id === last)) return last;
    return transfers[0]?.id ?? null;
  }, [id, transfers]);

  useEffect(() => {
    let cancelled = false;
    if (!targetId) {
      setMemory(null);
      setError(null);
      return;
    }
    if (offline) {
      setMemory(null);
      setError("DigitalMate memory is not available offline. Reconnect to this computer’s Portmemo server.");
      return;
    }
    setLoading(true);
    setError(null);
    api<DigitalMateMemory>(`/api/transfers/${targetId}/integrate/digitalmate`)
      .then((value) => {
        if (!cancelled) setMemory(value);
      })
      .catch((err) => {
        if (!cancelled) {
          setMemory(null);
          setError(errorMessage(err));
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [targetId, offline]);

  if (transfers.length === 0 && !memory) {
    return (
      <div className="imp">
        <div className="dm-empty">
          <Bee size={64} />
          <h1>DigitalMate is ready to remember you</h1>
          <p>Bring in what another assistant already knows about you. It takes about two minutes.</p>
          <Link className="btn btn--block" to="/">
            Import memory
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="imp">
      <div className="page-head">
        <div className="eyebrow">DigitalMate memory</div>
        <h1>What DigitalMate remembers</h1>
        <p className="lede">Imported from your other assistants and arranged into the places DigitalMate uses every day.</p>
      </div>

      {transfers.length > 1 && (
        <div className="import-switcher" aria-label="Choose an import">
          {transfers.slice(0, 6).map((transfer) => (
            <button
              key={transfer.id}
              className={transfer.id === (targetId ?? "") ? "on" : ""}
              onClick={() => navigate(`/memory/${transfer.id}`)}
            >
              <ProviderTile id={transfer.source_assistant} size={18} /> {providerFor(transfer.source_assistant).name}
              {transfer.demo ? " sample" : ""}
            </button>
          ))}
        </div>
      )}

      {loading && <div className="dm-loading">Opening DigitalMate memory…</div>}
      {error && (
        <div className="dm-banner dm-banner--red" role="alert">
          {error}
        </div>
      )}

      {memory && (
        <>
          <div className="memory-source">
            <ProviderTile id={memory.source_assistant} size={34} />
            <div>
              <strong>From {memory.source_label}</strong>
              <small>
                {formatDate(memory.created_at)} · {memory.stats.items} memories in {memory.stats.sections} sections
              </small>
            </div>
            <span className="memory-source__check">
              <Ico name="check" size={15} />
            </span>
          </div>
          <DmMemoryProfile
            memory={memory}
            actions={
              <Link className="btn btn--block" to="/">
                Import more memory
              </Link>
            }
          />
        </>
      )}
    </div>
  );
}
