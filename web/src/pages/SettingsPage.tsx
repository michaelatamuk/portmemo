import { useEffect, useState } from "react";
import { api, errorMessage, formatDate } from "../api/client";
import { SectionTitle } from "../components/Layout";
import type { AISettingsView, AuditEvent, Status } from "../types";

export function SettingsPage({
  status,
  audit,
  aiSettings,
  setAiSettings,
  notify,
  refresh,
}: {
  status: Status;
  audit: AuditEvent[];
  aiSettings: AISettingsView | null;
  setAiSettings: (value: AISettingsView) => void;
  notify: (message: string, bad?: boolean) => void;
  refresh: () => Promise<boolean>;
}) {
  const metrics = status.metrics;
  const [backupPassword, setBackupPassword] = useState("");
  const [restorePassword, setRestorePassword] = useState("");
  const [restoreEnvelope, setRestoreEnvelope] = useState("");
  const [restoreConfirm, setRestoreConfirm] = useState(false);
  const [aiUrl, setAiUrl] = useState(aiSettings?.ai.base_url ?? "");
  const [aiModel, setAiModel] = useState(aiSettings?.ai.model ?? "");
  const [aiEnabled, setAiEnabled] = useState(aiSettings?.ai.enabled ?? false);
  const [busy, setBusy] = useState<string | null>(null);

  useEffect(() => {
    if (!aiSettings) return;
    setAiUrl(aiSettings.ai.base_url);
    setAiModel(aiSettings.ai.model);
    setAiEnabled(aiSettings.ai.enabled);
  }, [aiSettings]);

  async function downloadBackup() {
    if (backupPassword.length < 12) {
      notify("Use a backup password of at least 12 characters.", true);
      return;
    }
    setBusy("backup");
    try {
      const response = await fetch("/api/backup/encrypted", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Portmemo-Client": "web" },
        body: JSON.stringify({ password: backupPassword }),
      });
      if (!response.ok) {
        const body = (await response.json().catch(() => null)) as { error?: { message?: string } } | null;
        throw new Error(body?.error?.message ?? "Backup failed");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "portmemo-backup.json";
      anchor.click();
      URL.revokeObjectURL(url);
      setBackupPassword("");
      await refresh();
      notify("Encrypted backup downloaded.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function restoreBackup() {
    if (!restoreConfirm) {
      notify("Tick the replace confirmation first.", true);
      return;
    }
    if (!restorePassword || !restoreEnvelope.trim()) {
      notify("Password and backup JSON are required.", true);
      return;
    }
    let envelope: unknown;
    try {
      envelope = JSON.parse(restoreEnvelope);
    } catch {
      notify("Backup JSON is not valid JSON.", true);
      return;
    }
    setBusy("restore");
    try {
      const result = await api<{ counts: { transfers: number; tokens_revoked: number } }>("/api/restore/encrypted", {
        method: "POST",
        body: { password: restorePassword, envelope, confirm: "replace" },
      });
      setRestorePassword("");
      setRestoreEnvelope("");
      setRestoreConfirm(false);
      await refresh();
      notify(`Restored ${result.counts.transfers} transfer sessions. Tokens revoked.`);
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function saveAi() {
    setBusy("ai-save");
    try {
      const updated = await api<AISettingsView>("/api/settings", {
        method: "PATCH",
        body: { ai: { enabled: aiEnabled, base_url: aiUrl.trim(), model: aiModel.trim() } },
      });
      setAiSettings(updated);
      await refresh();
      notify("AI settings saved.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  async function testAi() {
    setBusy("ai-test");
    try {
      const result = await api<{ status_code: number }>("/api/settings/ai/test", { method: "POST", body: {} });
      await refresh();
      notify(`Connection OK (HTTP ${result.status_code}).`);
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      <div style={{ margin: "34px 0 18px" }}>
        <div className="eyebrow">Audit &amp; settings</div>
        <h2 style={{ fontSize: 34, margin: "6px 0 4px" }}>Control, export, delete</h2>
        <p className="muted" style={{ margin: 0 }}>
          Local-only data controls. Portmemo never calls out unless you explicitly use the optional AI endpoint.
        </p>
      </div>

      <div className="grid g2">
        <div className="card">
          <h3>Local metrics</h3>
          <dl className="kv">
            <dt>Transfer sessions</dt>
            <dd>{metrics.transfers_in_vault}</dd>
            <dt>Items in transfer sessions</dt>
            <dd>{metrics.items_in_vault}</dd>
            <dt>Real handoffs generated</dt>
            <dd>{metrics.handoffs_generated}</dd>
            <dt>Time to first transfer</dt>
            <dd>{metrics.time_to_first_transfer_seconds != null ? `${metrics.time_to_first_transfer_seconds}s` : "—"}</dd>
            <dt>Time to first handoff</dt>
            <dd>{metrics.time_to_first_handoff_seconds != null ? `${metrics.time_to_first_handoff_seconds}s` : "—"}</dd>
            <dt>Data folder</dt>
            <dd className="mono">{status.home}</dd>
          </dl>
          <p className="small muted" style={{ marginTop: 10 }}>
            Metrics never include fictional demo items and never leave this computer.
          </p>
        </div>

        <div className="card">
          <h3>Export &amp; encrypted backup</h3>
          <div className="row">
            <a className="btn btn--ghost btn--sm" href="/api/export?format=json">
              Export transfers JSON
            </a>
            <a className="btn btn--ghost btn--sm" href="/api/export?format=markdown">
              Export readable Markdown
            </a>
          </div>
          <hr className="hr" />
          <label className="field">
            Backup password (min 12 characters) — never stored
            <input type="password" autoComplete="new-password" value={backupPassword} onChange={(event) => setBackupPassword(event.target.value)} />
          </label>
          <div className="row" style={{ marginTop: 8 }}>
            <button className="btn btn--soft btn--sm" onClick={downloadBackup} disabled={busy !== null}>
              {busy === "backup" ? "Encrypting…" : "Download encrypted backup"}
            </button>
          </div>
          <hr className="hr" />
          <label className="field">
            Restore backup (replaces all transfers; revokes tokens; resets AI settings)
            <input type="password" autoComplete="new-password" value={restorePassword} onChange={(event) => setRestorePassword(event.target.value)} />
          </label>
          <textarea rows={3} placeholder="Paste encrypted backup JSON here…" style={{ marginTop: 8 }} value={restoreEnvelope} onChange={(event) => setRestoreEnvelope(event.target.value)} />
          <label className="row small" style={{ gap: 6, marginTop: 6 }}>
            <input type="checkbox" checked={restoreConfirm} onChange={(event) => setRestoreConfirm(event.target.checked)} /> I understand this replaces all current transfer sessions
          </label>
          <div className="row" style={{ marginTop: 8 }}>
            <button className="btn btn--danger btn--sm" onClick={restoreBackup} disabled={busy !== null}>
              {busy === "restore" ? "Restoring…" : "Restore (replace)"}
            </button>
          </div>
        </div>
      </div>

      <div className="grid g2" style={{ marginTop: 16 }}>
        <div className="card">
          <h3>Privacy</h3>
          <p>
            <strong>What leaves your machine: nothing by default.</strong>
          </p>
          <p className="small muted">
            Transfer sessions, handoffs and audit live in the local folder above. No account, no telemetry, no phone-home.
            MCP tokens are hashed and only read the one transfer they are bound to. Files are plaintext at rest — use
            full-disk encryption for a stolen-device threat.
          </p>
          <p className="small muted">
            Portmemo is a transfer wizard, not a memory vault. Delete a transfer session to remove its snapshot, items and
            handoffs; delete tokens or revoke them from Agents.
          </p>
        </div>

        <div className="card">
          <h3>Optional AI endpoint</h3>
          <p className="small muted">
            Off by default. Explicit actions only: Test connection sends a fixed “Reply with OK” and no user data; Polish
            this handoff with AI sends that handoff’s selected text (never private items) and returns a reviewable copy
            without saving it. Put an API key in <span className="mono">PORTMEMO_AI_API_KEY</span>, never here.
          </p>
          <div className="row">
            <label className="field">
              Base URL
              <input type="text" placeholder="https://api.example.com/v1" value={aiUrl} onChange={(event) => setAiUrl(event.target.value)} />
            </label>
            <label className="field">
              Model
              <input type="text" placeholder="model-name" value={aiModel} onChange={(event) => setAiModel(event.target.value)} />
            </label>
          </div>
          <div className="row" style={{ marginTop: 8 }}>
            <label className="row small" style={{ gap: 6 }}>
              <input type="checkbox" checked={aiEnabled} onChange={(event) => setAiEnabled(event.target.checked)} /> Enable endpoint
            </label>
            <button className="btn btn--soft btn--sm" onClick={saveAi} disabled={busy !== null} data-testid="save-ai">
              Save AI settings
            </button>
            <button className="btn btn--ghost btn--sm" onClick={testAi} disabled={busy !== null || !aiEnabled} data-testid="test-ai">
              Test connection
            </button>
            {aiSettings?.ai.api_key_configured && <span className="small muted">API key configured via environment</span>}
          </div>
        </div>
      </div>

      <section className="card" style={{ marginTop: 16 }}>
        <SectionTitle title="Audit log" extra={<span className="small muted">local, hash-chained, content-free · {audit.length} recent events</span>} />
        <div style={{ overflow: "auto", maxHeight: 420 }}>
          <table className="table">
            <thead>
              <tr>
                <th>When</th>
                <th>Event</th>
                <th>Actor</th>
                <th>Data</th>
              </tr>
            </thead>
            <tbody>
              {audit.map((event) => (
                <tr key={event.seq}>
                  <td className="small">{formatDate(event.at)}</td>
                  <td>
                    <span className="badge badge--plain">{event.type}</span>
                  </td>
                  <td className="mono">{event.actor}</td>
                  <td className="mono" style={{ fontSize: 11.5, maxWidth: 420, wordBreak: "break-word" }}>
                    {JSON.stringify(event.data)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
