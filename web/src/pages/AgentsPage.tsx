import { useState } from "react";
import { api, errorMessage, formatDate } from "../api/client";
import { Badge } from "../components/Layout";
import type { ConnectionsInfo, TokenInfo } from "../types";

export function AgentsPage({
  conn,
  tokens,
  notify,
  refresh,
  offline,
}: {
  conn: ConnectionsInfo | null;
  tokens: TokenInfo[];
  notify: (message: string, bad?: boolean) => void;
  refresh: () => Promise<unknown>;
  offline: boolean;
}) {
  const [busyId, setBusyId] = useState<string | null>(null);

  async function revoke(id: string) {
    setBusyId(id);
    try {
      await api(`/api/tokens/${id}`, { method: "DELETE" });
      await refresh();
      notify("Token revoked.");
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusyId(null);
    }
  }

  const snippet = `{
  "mcpServers": {
    "portmemo": {
      "type": "http",
      "url": "${conn?.mcp_url ?? "http://127.0.0.1:8765/mcp"}",
      "headers": { "Authorization": "Bearer <TOKEN>" }
    }
  }
}`;

  return (
    <>
      <div style={{ margin: "34px 0 18px" }}>
        <div className="eyebrow">Agents</div>
        <h2 style={{ fontSize: 34, margin: "6px 0 4px" }}>MCP connections</h2>
        <p className="muted" style={{ margin: 0 }}>
          Each token is read-only and bound to one transfer session. Deleting the transfer revokes its tokens and removes
          its data.
        </p>
      </div>
      <div className="grid g2">
        <div className="card">
          <h3>Streamable HTTP endpoint</h3>
          <p className="mono small">{conn?.mcp_url ?? "/mcp"}</p>
          <p className="small muted">
            Header: <span className="mono">Authorization: Bearer &lt;token&gt;</span>. Tools:{" "}
            <span className="mono">get_context</span>, <span className="mono">search_items</span>. Compose a fresh pack per
            call; never a persistent memory backend.
          </p>
          <h3 style={{ marginTop: 16 }}>Stdio (local)</h3>
          <pre className="pack">portmemo mcp --stdio --transfer &lt;tr_id&gt;</pre>
        </div>
        <div className="card">
          <h3>Client config sketch</h3>
          <pre className="pack" style={{ fontSize: 12 }}>{snippet}</pre>
          <p className="small muted">
            Create a token from a built transfer session (Open transfer → Hand off to an agent). Tokens are shown once.
          </p>
        </div>
      </div>

      <section className="card" style={{ marginTop: 16 }}>
        <div className="section-title" style={{ marginTop: 0 }}>
          <h3>Tokens</h3>
          <span className="small muted">{tokens.length} total</span>
        </div>
        {offline ? (
          <p className="muted small">Tokens cannot be loaded offline.</p>
        ) : tokens.length === 0 ? (
          <p className="muted small">No tokens yet. Create one from a built transfer.</p>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Label</th>
                  <th>Transfer</th>
                  <th>Grant</th>
                  <th>Last used</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {tokens.map((token) => (
                  <tr key={token.id}>
                    <td>
                      <strong>{token.label}</strong>
                      <div className="mono muted">{token.prefix}…</div>
                    </td>
                    <td>{token.transfer_title || token.transfer_id}</td>
                    <td>{token.allow_sensitive ? "Normal + sensitive search" : "Normal only"}</td>
                    <td>{formatDate(token.last_used_at)}</td>
                    <td>
                      <Badge tone={token.active ? "default" : "plain"}>{token.active ? "active" : "revoked"}</Badge>
                    </td>
                    <td>
                      {token.active && (
                        <button className="btn btn--ghost btn--sm" onClick={() => revoke(token.id)} disabled={busyId === token.id}>
                          Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
