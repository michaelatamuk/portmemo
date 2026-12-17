import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, downloadText, errorMessage, formatDate } from "../api/client";
import { Badge, Pack, SectionTitle } from "../components/Layout";
import { defaultHandoffRequest } from "../lib/offline";
import type { AISettingsView, HandoffRequestState, PackPreview, SavedPack, Sensitivity, TransferDetail } from "../types";
import { DESTINATIONS, PURPOSES } from "../lib/dm";

function itemTone(sensitivity: Sensitivity): "default" | "amber" | "red" {
  return sensitivity === "private" ? "red" : sensitivity === "sensitive" ? "amber" : "default";
}

export function TransferPage({
  id,
  notify,
  refresh,
  offline,
  aiSettings,
}: {
  id: string;
  notify: (message: string, bad?: boolean) => void;
  refresh: () => Promise<boolean>;
  offline: boolean;
  aiSettings: AISettingsView | null;
}) {
  const navigate = useNavigate();
  const [transfer, setTransfer] = useState<TransferDetail | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [request, setRequest] = useState<HandoffRequestState>(() => defaultHandoffRequest());
  const [preview, setPreview] = useState<PackPreview | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [selectedPackId, setSelectedPackId] = useState<string | null>(null);
  const [tokenLabel, setTokenLabel] = useState("");
  const [tokenSensitive, setTokenSensitive] = useState(false);
  const [rawToken, setRawToken] = useState<string | null>(null);
  const [aiResult, setAiResult] = useState<{ content: string; model: string; secrets_redacted: number } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const previewSeq = useRef(0);

  const loadTransfer = useCallback(async () => {
    try {
      const data = await api<TransferDetail>(`/api/transfers/${id}`);
      setTransfer(data);
      setLoadError(null);
      setSelectedPackId((current) => {
        if (current && data.packs.some((pack) => pack.id === current)) return current;
        return data.packs.length > 0 ? data.packs[data.packs.length - 1].id : null;
      });
    } catch (error) {
      setLoadError(errorMessage(error));
    }
  }, [id]);

  useEffect(() => {
    setTransfer(null);
    setPreview(null);
    setRequest(defaultHandoffRequest());
    setRawToken(null);
    setAiResult(null);
    if (offline) {
      setLoadError("Transfer details are not available offline. Reconnect to the local Portmemo server.");
      return;
    }
    void loadTransfer();
  }, [id, offline, loadTransfer]);

  useEffect(() => {
    if (offline || !transfer) return;
    const seq = ++previewSeq.current;
    const timer = window.setTimeout(async () => {
      try {
        const result = await api<PackPreview>(`/api/transfers/${id}/handoffs/preview`, {
          method: "POST",
          body: { ...request, budget_value: Number(request.budget_value) || 1500 },
        });
        if (seq === previewSeq.current) {
          setPreview(result);
          setPreviewError(null);
        }
      } catch (error) {
        if (seq === previewSeq.current) {
          setPreview(null);
          setPreviewError(errorMessage(error));
        }
      }
    }, 220);
    return () => window.clearTimeout(timer);
  }, [id, request, transfer, offline]);

  const selectedPack: SavedPack | null = useMemo(() => {
    if (!transfer) return null;
    return transfer.packs.find((pack) => pack.id === selectedPackId) ?? transfer.packs[transfer.packs.length - 1] ?? null;
  }, [transfer, selectedPackId]);

  function patchRequest(patch: Partial<HandoffRequestState>) {
    setPreview(null);
    setRequest((prev) => ({ ...prev, ...patch, include_ids: [], exclude_ids: [] }));
  }

  function changePackType(packType: HandoffRequestState["pack_type"]) {
    setPreview(null);
    setRequest((prev) => ({
      ...prev,
      pack_type: packType,
      allow_private: packType === "work" ? false : prev.allow_private,
      include_ids: [],
      exclude_ids: [],
    }));
  }

  function toggleItem(itemId: string, checked: boolean) {
    if (!preview) return;
    const isAuto = preview.auto_record_ids.includes(itemId);
    setRequest((prev) => {
      if (checked) {
        const exclude = prev.exclude_ids.filter((value) => value !== itemId);
        const include = !isAuto && !prev.include_ids.includes(itemId) ? [...prev.include_ids, itemId] : prev.include_ids;
        return { ...prev, exclude_ids: exclude, include_ids: include };
      }
      const include = prev.include_ids.filter((value) => value !== itemId);
      const exclude = prev.exclude_ids.includes(itemId) ? prev.exclude_ids : [...prev.exclude_ids, itemId];
      return { ...prev, include_ids: include, exclude_ids: exclude };
    });
  }

  async function saveHandoff() {
    if (!preview || offline) return;
    setBusy("save-handoff");
    try {
      const pack = await api<SavedPack>(`/api/transfers/${id}/handoffs`, {
        method: "POST",
        body: {
          ...request,
          budget_value: Number(request.budget_value) || 1500,
          private_confirmation: preview.confirmation_nonce,
        },
      });
      setSelectedPackId(pack.id);
      setRequest(defaultHandoffRequest());
      setPreview(null);
      await loadTransfer();
      await refresh();
      notify("Handoff saved.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function deleteHandoff(pack: SavedPack) {
    if (!window.confirm("Delete this handoff from the transfer? The transfer and its items stay.")) return;
    setBusy("delete-handoff");
    try {
      await api(`/api/transfers/${id}/handoffs/${pack.id}`, { method: "DELETE" });
      if (selectedPackId === pack.id) setSelectedPackId(null);
      await loadTransfer();
      await refresh();
      notify("Handoff deleted.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function deleteTransfer() {
    if (!window.confirm("Delete this transfer session, its snapshot, items and handoffs? MCP tokens bound to it are revoked. This cannot be undone.")) return;
    setBusy("delete-transfer");
    try {
      await api(`/api/transfers/${id}`, { method: "DELETE" });
      await refresh();
      notify("Transfer deleted.");
      navigate("/service/sessions");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function appendJiuwenswarm(pack: SavedPack) {
    if (!window.confirm("Append this handoff to the local jiuwenswarm USER.md? A backup of the current USER.md is created first.")) return;
    setBusy("deliver");
    try {
      const result = await api<{ backup: string | null }>(`/api/transfers/${id}/handoffs/${pack.id}/deliver/jiuwenswarm`, { method: "POST", body: {} });
      await refresh();
      notify(result.backup ? "Added to jiuwenswarm USER.md. Backup created." : "Added to jiuwenswarm USER.md.");
    } catch (error) {
      const code = (error as { code?: string }).code;
      notify(
        code === "jiuwenswarm_not_found"
          ? "jiuwenswarm workspace not found on this machine. Set PORTMEMO_JIUWENSWARM_HOME."
          : errorMessage(error),
        true,
      );
    } finally {
      setBusy(null);
    }
  }

  async function createToken() {
    if (!transfer) return;
    setBusy("token");
    try {
      const result = await api<{ raw_token: string }>("/api/tokens", {
        method: "POST",
        body: { label: tokenLabel.trim() || "MCP agent", transfer_id: transfer.id, allow_sensitive: tokenSensitive },
      });
      setRawToken(result.raw_token);
      setTokenLabel("");
      await loadTransfer();
      await refresh();
      notify("Token created — copy it now, it is shown once.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function polishWithAi(pack: SavedPack) {
    setBusy("ai-polish");
    try {
      const result = await api<{ content: string; model: string; secrets_redacted: number }>(
        `/api/transfers/${id}/handoffs/${pack.id}/ai-polish`,
        { method: "POST", body: {} },
      );
      setAiResult(result);
      await refresh();
      notify("AI-polished copy is ready. Review it before sharing; nothing was saved.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function copyPack(pack: SavedPack) {
    try {
      await navigator.clipboard.writeText(pack.content);
      notify("Handoff copied. Paste it into your new assistant.");
    } catch {
      notify("Copy failed — use Download .md.", true);
    }
  }

  if (loadError && !transfer) {
    return (
      <div className="card" style={{ marginTop: 30 }}>
        <div className="banner banner--red" role="alert">
          {loadError}
        </div>
        <Link className="btn btn--ghost btn--sm" to="/service/sessions">
          Back to transfers
        </Link>
      </div>
    );
  }
  if (!transfer) {
    return (
      <div className="card" style={{ marginTop: 30 }}>
        Loading transfer…
      </div>
    );
  }

  const aiEnabled = Boolean(aiSettings?.ai.enabled);
  const canUseAiPolish = aiEnabled && selectedPack != null && !selectedPack.selected_record_ids.some((recordId) => transfer.items.find((item) => item.id === recordId)?.sensitivity === "private");

  return (
    <>
      <div className="row between" style={{ margin: "30px 0 16px" }}>
        <div>
          <div className="eyebrow">Transfer session</div>
          <h2 style={{ fontSize: 32, margin: "6px 0 4px" }} data-testid="transfer-title">
            {transfer.title}
          </h2>
          <p className="muted small" style={{ margin: 0 }}>
            From {transfer.source_assistant} · {transfer.items.length} items · {transfer.packs.length} handoffs · created{" "}
            {formatDate(transfer.created_at)} · local working copy only
          </p>
        </div>
        <div className="row">
          <Link className="btn btn--ghost btn--sm" to="/service/sessions">
            All transfers
          </Link>
          <button className="btn btn--danger btn--sm" onClick={deleteTransfer} disabled={busy !== null} data-testid="delete-transfer">
            Delete transfer
          </button>
        </div>
      </div>

      {transfer.demo && (
        <div className="banner">
          This is fictional demo data (Maya). Delete it or create your own transfer — demo items never count toward your real
          metrics.
        </div>
      )}

      <div className="grid g2">
        <div>
          <div className="card">
            <div className="eyebrow">Built handoff</div>
            {transfer.packs.length > 1 && (
              <div className="prompt-tabs" aria-label="Saved handoffs">
                {[...transfer.packs].reverse().map((pack) => (
                  <button
                    key={pack.id}
                    className={pack.id === selectedPack?.id ? "on" : ""}
                    onClick={() => {
                      setSelectedPackId(pack.id);
                      setAiResult(null);
                    }}
                  >
                    {pack.destination} · {pack.purpose}
                  </button>
                ))}
              </div>
            )}
            <div className="row between" style={{ margin: "6px 0 10px" }}>
              <h3 style={{ margin: 0 }}>{selectedPack ? `${selectedPack.destination} · ${selectedPack.purpose}` : "No handoff yet"}</h3>
              {selectedPack && (
                <Badge>
                  ~{selectedPack.estimated_tokens} tokens · {selectedPack.pack_type}
                </Badge>
              )}
            </div>
            {selectedPack ? (
              <>
                <Pack content={selectedPack.content} testId="built-pack" />
                <div className="row" style={{ marginTop: 10 }}>
                  <button className="btn btn--soft btn--sm" onClick={() => copyPack(selectedPack)} data-testid="copy-pack">
                    Copy pack
                  </button>
                  <a className="btn btn--ghost btn--sm" href={`/api/transfers/${transfer.id}/handoffs/${selectedPack.id}/download?format=md`}>
                    Download .md
                  </a>
                  <a className="btn btn--ghost btn--sm" href={`/api/transfers/${transfer.id}/handoffs/${selectedPack.id}/download?format=json`}>
                    Download .json
                  </a>
                  <a className="btn btn--soft btn--sm" href={`/api/transfers/${transfer.id}/handoffs/${selectedPack.id}/export/digitalmate`}>
                    DigitalMate profile (.json)
                  </a>
                  <a className="btn btn--soft btn--sm" href={`/api/transfers/${transfer.id}/handoffs/${selectedPack.id}/export/digitalmate-chat`}>
                    DigitalMate first message (.md)
                  </a>
                  <a className="btn btn--soft btn--sm" href={`/api/transfers/${transfer.id}/handoffs/${selectedPack.id}/export/jiuwenswarm`}>
                    jiuwenswarm handoff (.md)
                  </a>
                  <button className="btn btn--soft btn--sm" onClick={() => appendJiuwenswarm(selectedPack)} disabled={busy !== null || offline} data-testid="deliver-jiuwenswarm">
                    Append to local jiuwenswarm USER.md
                  </button>
                  <button className="btn btn--ghost btn--sm" onClick={() => deleteHandoff(selectedPack)} disabled={busy !== null} data-testid="delete-handoff">
                    Delete
                  </button>
                </div>
              </>
            ) : (
              <p className="muted small">Use the form below to build a handoff from this transfer.</p>
            )}
          </div>

          {selectedPack && (
            <div className="card" style={{ marginTop: 16 }}>
              <div className="eyebrow">Optional AI assistance</div>
              <h3 style={{ margin: "6px 0 8px" }}>Polish this handoff with AI</h3>
              <p className="small muted">
                Off by default. When you enable an endpoint in Audit &amp; settings, this explicit action sends only this
                handoff’s selected text (never private items) to your endpoint and returns an editable copy for you to review.
                Nothing is saved or changed automatically.
              </p>
              <div className="row" style={{ marginTop: 8 }}>
                <button className="btn btn--ghost btn--sm" onClick={() => polishWithAi(selectedPack)} disabled={!canUseAiPolish || busy !== null || offline} data-testid="ai-polish">
                  {busy === "ai-polish" ? "Polishing…" : "Polish with AI"}
                </button>
                {!aiEnabled && <span className="small muted">AI endpoint is off — enable it in Audit &amp; settings.</span>}
                {aiEnabled && !canUseAiPolish && <span className="small muted">Not available when this handoff includes private items.</span>}
              </div>
              {aiResult && (
                <div className="banner" style={{ marginTop: 12 }}>
                  <div className="row between">
                    <strong>AI-polished copy · {aiResult.model}{aiResult.secrets_redacted > 0 ? ` · ${aiResult.secrets_redacted} secret(s) redacted` : ""}</strong>
                    <div className="row">
                      <button
                        className="btn btn--soft btn--sm"
                        onClick={async () => {
                          try {
                            await navigator.clipboard.writeText(aiResult.content);
                            notify("AI-polished text copied.");
                          } catch {
                            notify("Copy failed — use Download.", true);
                          }
                        }}
                      >
                        Copy
                      </button>
                      <button className="btn btn--ghost btn--sm" onClick={() => downloadText("portmemo-ai-polished-handoff.md", aiResult.content, "text/markdown;charset=utf-8")}>
                        Download
                      </button>
                    </div>
                  </div>
                  <Pack content={aiResult.content} testId="ai-pack" />
                </div>
              )}
            </div>
          )}

          <div className="card" style={{ marginTop: 16 }} data-testid="agent-handoff">
            <div className="eyebrow">Hand off to an agent</div>
            <h3 style={{ margin: "6px 0 8px" }}>Read-only MCP access to this transfer</h3>
            <p className="small muted">
              Create a token bound to this session only. The agent can call <code>get_context</code> and <code>search_items</code>;
              private items are never returned, sensitive items only for search when granted.
            </p>
            <div className="row">
              <label className="field">
                Token label
                <input type="text" id="token-label" placeholder="e.g. Claude Code — Atlas" value={tokenLabel} onChange={(event) => setTokenLabel(event.target.value)} />
              </label>
              <label className="row small" style={{ gap: 6, alignSelf: "end", paddingBottom: 10 }}>
                <input type="checkbox" id="token-sensitive" checked={tokenSensitive} onChange={(event) => setTokenSensitive(event.target.checked)} /> Allow sensitive in search
              </label>
              <button className="btn btn--soft btn--sm" style={{ alignSelf: "end", marginBottom: 2 }} onClick={createToken} disabled={busy !== null || offline} data-testid="create-token">
                Create token
              </button>
            </div>
            {rawToken && (
              <div className="banner banner--amber" data-testid="raw-token-banner">
                <strong>Copy this token now — it is shown once:</strong>
                <Pack content={rawToken} testId="raw-token" />
                <div className="small muted" style={{ marginTop: 6 }}>
                  MCP URL: <span className="mono">{window.location.origin}/mcp</span> · header <span className="mono">Authorization: Bearer &lt;token&gt;</span>
                </div>
              </div>
            )}
            {transfer.tokens && transfer.tokens.length > 0 && (
              <div className="small muted" style={{ marginTop: 8 }}>
                Tokens for this transfer:{" "}
                {transfer.tokens.map((token) => (
                  <Badge key={token.id} tone={token.active ? "default" : "plain"}>
                    {token.label} {token.active ? "active" : "revoked"}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </div>

        <div>
          <div className="card card--flat" style={{ padding: 14 }}>
            <div className="eyebrow">Curated items · {transfer.items.length}</div>
            <p className="small muted">Saved inside this transfer session only. Delete the transfer to remove all of it.</p>
            {transfer.items.map((item) => (
              <div className="item" style={{ marginBottom: 7 }} key={item.id} data-testid="transfer-item">
                <div className="grow">
                  <strong>{item.subject}</strong> <Badge tone="plain">{item.kind}</Badge>{" "}
                  {item.sensitivity !== "normal" && <Badge tone={itemTone(item.sensitivity)}>{item.sensitivity}</Badge>}
                  <div className="small">{item.statement}</div>
                  <div className="small muted">
                    {item.scope} · {item.source}
                    {item.source === "inferred" ? " · low confidence" : ""}
                    {item.section ? ` · ${item.section}` : ""}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <section className="card" style={{ marginTop: 16 }}>
        <div className="eyebrow">New handoff</div>
        <h2 style={{ margin: "4px 0 12px" }}>Build another handoff from this transfer</h2>
        <div className="row">
          <label className="field">
            Destination
            <select value={request.destination} onChange={(event) => patchRequest({ destination: event.target.value as HandoffRequestState["destination"] })} data-testid="handoff-destination">
              {DESTINATIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Purpose
            <select value={request.purpose} onChange={(event) => patchRequest({ purpose: event.target.value })} data-testid="handoff-purpose">
              {PURPOSES.map((purpose) => (
                <option key={purpose}>{purpose}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Context type
            <select value={request.pack_type} onChange={(event) => changePackType(event.target.value as HandoffRequestState["pack_type"])} data-testid="handoff-pack-type">
              <option value="work">Work</option>
              <option value="personal">Personal</option>
            </select>
          </label>
          <label className="field">
            Budget (tokens)
            <input
              type="number"
              min={50}
              max={200000}
              value={request.budget_value}
              onChange={(event) => patchRequest({ budget_value: Number(event.target.value) || 1500 })}
              data-testid="handoff-budget"
            />
          </label>
        </div>

        <div className="row" style={{ marginTop: 12 }}>
          <label className="row small" style={{ gap: 6 }}>
            <input type="checkbox" checked={request.allow_sensitive} onChange={(event) => patchRequest({ allow_sensitive: event.target.checked })} data-testid="handoff-allow-sensitive" /> Allow sensitive items (never auto-selected)
          </label>
          {request.pack_type === "personal" && (
            <label className="row small" style={{ gap: 6 }}>
              <input type="checkbox" checked={request.allow_private} onChange={(event) => patchRequest({ allow_private: event.target.checked })} data-testid="handoff-allow-private" /> Allow private items I explicitly select (personal only)
            </label>
          )}
        </div>

        {previewError && (
          <div className="banner banner--red" role="alert" style={{ marginTop: 10 }}>
            {previewError}
          </div>
        )}
        {preview && (
          <>
            <SectionTitle
              title="Items in this transfer"
              extra={
                <span className="small muted">
                  {preview.included_record_ids.length} included · {preview.excluded.length} not included
                </span>
              }
            />
            <div className="grid">
              {transfer.items.map((item) => {
                const included = preview.included_record_ids.includes(item.id);
                const privateBlocked = item.sensitivity === "private" && (request.pack_type !== "personal" || !request.allow_private);
                const sensitiveBlocked = item.sensitivity === "sensitive" && !request.allow_sensitive;
                const disabled = privateBlocked || sensitiveBlocked;
                return (
                  <label className={`item ${included ? "" : "off"}`} style={{ cursor: disabled ? "not-allowed" : "pointer" }} key={item.id} data-testid={`handoff-item-${item.id}`}>
                    <input type="checkbox" checked={included} disabled={disabled} onChange={(event) => toggleItem(item.id, event.target.checked)} />
                    <span className="grow">
                      <strong>{item.subject}</strong> <Badge tone="plain">{item.kind}</Badge>{" "}
                      {item.sensitivity !== "normal" && <Badge tone={itemTone(item.sensitivity)}>{item.sensitivity}</Badge>}
                      <br />
                      <span className="small">
                        {item.subject} — {item.statement}
                      </span>
                    </span>
                  </label>
                );
              })}
            </div>
            <div className="row" style={{ marginTop: 10 }}>
              <button className="btn" onClick={saveHandoff} disabled={busy !== null || offline} data-testid="save-handoff">
                {busy === "save-handoff" ? "Saving…" : "Save this handoff"}
              </button>
              <span className="small muted">
                ~{preview.estimated_tokens} / {preview.budget_value} tokens
                {preview.confirmation_nonce ? " · private preview confirmed — save is single-use" : ""}
              </span>
            </div>
            <Pack content={preview.content} testId="preview-pack" />
          </>
        )}
      </section>

      <details className="card" style={{ marginTop: 16 }}>
        <summary>
          <strong>Pasted snapshot (source)</strong>
        </summary>
        <Pack content={transfer.raw_markdown} testId="snapshot-pack" />
      </details>
    </>
  );
}
