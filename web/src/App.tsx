import { useCallback, useEffect, useRef, useState } from "react";
import { HashRouter, Link, Navigate, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { ApiError, api, errorMessage } from "./api/client";
import { AppShell } from "./components/Layout";
import { loadBootCache, saveBootCache } from "./lib/offline";
import { AgentsPage } from "./pages/AgentsPage";
import { HomePage } from "./pages/HomePage";
import { NewTransferPage } from "./pages/NewTransferPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TransferPage } from "./pages/TransferPage";
import { TransfersPage } from "./pages/TransfersPage";
import type {
  AISettingsView,
  AuditEvent,
  ConnectionsInfo,
  PromptKit,
  Status,
  TokenInfo,
  TransferSummary,
} from "./types";

function isNetworkError(error: unknown): boolean {
  return error instanceof ApiError && error.code === "network_error";
}

function Welcome({ onCreate, onDemo, busy }: { onCreate: () => void; onDemo: () => void; busy: boolean }) {
  return (
    <>
      <div className="hero">
        <div className="eyebrow">Context transfer for AI assistants</div>
        <h1>Move your context to a new AI assistant. Don’t build another memory.</h1>
        <p className="lede">
          Run one prompt in the assistant you’ve been using, paste its answer here, choose what moves, and get a clean
          handoff pack for the next assistant — in about two minutes.
        </p>
        <div className="row">
          <button className="btn" onClick={onCreate} disabled={busy} data-testid="create-workspace">
            Create your workspace
          </button>
          <button className="btn btn--ghost" onClick={onDemo} disabled={busy} data-testid="try-demo">
            Try it with fictional demo data
          </button>
        </div>
      </div>
      <div className="grid g3">
        <div className="card">
          <h3>1 · Copy the prompt</h3>
          <p className="muted small">
            Paste it into ChatGPT, Claude, Gemini, Meta Muse, Doubao, Kimi or Copilot. It asks for a portable snapshot of
            what that assistant knows about you.
          </p>
        </div>
        <div className="card">
          <h3>2 · Choose what moves</h3>
          <p className="muted small">
            Portmemo parses the answer, removes likely secrets, and lets you keep, edit or drop every item. Sensitive items
            start unchecked.
          </p>
        </div>
        <div className="card">
          <h3>3 · Hand off</h3>
          <p className="muted small">
            Build a budgeted pack for the new assistant, copy or download it — or give a coding agent read-only MCP access
            to this transfer only.
          </p>
        </div>
      </div>
      <div className="banner" style={{ marginTop: 18 }}>
        <strong>Not a memory product.</strong> Your assistants keep their own memory. Portmemo only holds the transfer
        session while you use it, then you can delete it.
      </div>
    </>
  );
}

function TransferRoute({
  notify,
  refresh,
  offline,
  aiSettings,
}: {
  notify: (message: string, bad?: boolean) => void;
  refresh: () => Promise<boolean>;
  offline: boolean;
  aiSettings: AISettingsView | null;
}) {
  const { id } = useParams();
  if (!id) return <Navigate to="/transfers" replace />;
  return <TransferPage key={id} id={id} notify={notify} refresh={refresh} offline={offline} aiSettings={aiSettings} />;
}

function AppContent() {
  const navigate = useNavigate();
  const [status, setStatus] = useState<Status | null>(null);
  const [prompts, setPrompts] = useState<PromptKit[]>([]);
  const [transfers, setTransfers] = useState<TransferSummary[]>([]);
  const [tokens, setTokens] = useState<TokenInfo[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [conn, setConn] = useState<ConnectionsInfo | null>(null);
  const [aiSettings, setAiSettings] = useState<AISettingsView | null>(null);
  const [offline, setOffline] = useState(false);
  const [bootError, setBootError] = useState<string | null>(null);
  const [onboardingBusy, setOnboardingBusy] = useState(false);
  const [toast, setToast] = useState<{ message: string; bad: boolean } | null>(null);
  const toastTimer = useRef<number | null>(null);
  const promptsRef = useRef<PromptKit[]>([]);
  const loadingRef = useRef(false);

  useEffect(() => {
    promptsRef.current = prompts;
  }, [prompts]);

  const notify = useCallback((message: string, bad = false) => {
    setToast({ message, bad });
    if (toastTimer.current) window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 3800);
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimer.current) window.clearTimeout(toastTimer.current);
    };
  }, []);

  const loadCore = useCallback(async () => {
    const [transferList, tokenList, auditList, connections, settings] = await Promise.all([
      api<{ transfers: TransferSummary[] }>("/api/transfers"),
      api<{ tokens: TokenInfo[] }>("/api/tokens"),
      api<{ events: AuditEvent[] }>("/api/audit?limit=100"),
      api<ConnectionsInfo>("/api/connections/info"),
      api<AISettingsView>("/api/settings"),
    ]);
    setTransfers(transferList.transfers);
    setTokens(tokenList.tokens);
    setAudit(auditList.events);
    setConn(connections);
    setAiSettings(settings);
  }, []);

  const refresh = useCallback(async (): Promise<boolean> => {
    if (loadingRef.current) return false;
    loadingRef.current = true;
    try {
      const nextStatus = await api<Status>("/api/status");
      setStatus(nextStatus);
      saveBootCache(nextStatus, promptsRef.current);
      await loadCore();
      setOffline(false);
      return true;
    } catch (error) {
      if (isNetworkError(error)) {
        setOffline(true);
        return false;
      }
      notify(errorMessage(error), true);
      return false;
    } finally {
      loadingRef.current = false;
    }
  }, [loadCore, notify]);

  const boot = useCallback(async () => {
    try {
      const [nextStatus, promptResponse] = await Promise.all([
        api<Status>("/api/status"),
        api<{ prompts: PromptKit[] }>("/api/prompts"),
      ]);
      setStatus(nextStatus);
      setPrompts(promptResponse.prompts);
      promptsRef.current = promptResponse.prompts;
      saveBootCache(nextStatus, promptResponse.prompts);
      setOffline(false);
      setBootError(null);
      if (nextStatus.initialized) await loadCore();
    } catch (error) {
      if (isNetworkError(error)) {
        const cache = loadBootCache();
        if (cache) {
          setStatus(cache.status);
          setPrompts(cache.prompts);
          promptsRef.current = cache.prompts;
          setOffline(true);
          setBootError(null);
          return;
        }
      }
      setBootError(errorMessage(error));
    }
  }, [loadCore]);

  useEffect(() => {
    void boot();
    const onOnline = () => {
      void boot();
    };
    window.addEventListener("online", onOnline);
    return () => window.removeEventListener("online", onOnline);
  }, [boot]);

  async function startOnboarding(demo: boolean) {
    setOnboardingBusy(true);
    try {
      await api("/api/onboarding", { method: "POST", body: { demo } });
      const nextStatus = await api<Status>("/api/status");
      setStatus(nextStatus);
      saveBootCache(nextStatus, promptsRef.current);
      await loadCore();
      setOffline(false);
      if (demo) {
        navigate("/");
        notify("Fictional demo transfer loaded.");
      } else {
        navigate("/new");
        notify("Workspace created. Start with the prompt card.");
      }
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setOnboardingBusy(false);
    }
  }

  if (bootError) {
    return (
      <div className="shell" style={{ paddingTop: 48 }}>
        <div className="card">
          <h2>Portmemo server is not reachable</h2>
          <p className="muted">Start it with <span className="mono">portmemo serve</span>, then reload this page.</p>
          <div className="banner banner--red" role="alert">{bootError}</div>
          <button className="btn" onClick={() => void boot()}>
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!status) {
    return <div className="boot">Loading Portmemo…</div>;
  }

  return (
    <AppShell offline={offline}>
      {!status.initialized ? (
        <Welcome onCreate={() => void startOnboarding(false)} onDemo={() => void startOnboarding(true)} busy={onboardingBusy} />
      ) : (
        <Routes>
          <Route path="/" element={<HomePage status={status} transfers={transfers} />} />
          <Route
            path="/new"
            element={<NewTransferPage prompts={prompts} notify={notify} offline={offline} refresh={refresh} />}
          />
          <Route path="/transfers" element={<TransfersPage transfers={transfers} notify={notify} refresh={refresh} />} />
          <Route
            path="/transfer/:id"
            element={<TransferRoute notify={notify} refresh={refresh} offline={offline} aiSettings={aiSettings} />}
          />
          <Route
            path="/agents"
            element={<AgentsPage conn={conn} tokens={tokens} notify={notify} refresh={refresh} offline={offline} />}
          />
          <Route
            path="/settings"
            element={
              <SettingsPage
                status={status}
                audit={audit}
                aiSettings={aiSettings}
                setAiSettings={setAiSettings}
                notify={notify}
                refresh={refresh}
              />
            }
          />
          <Route
            path="*"
            element={
              <div className="card" style={{ marginTop: 30 }}>
                <h2>Not found</h2>
                <Link className="btn btn--soft btn--sm" to="/">
                  Go home
                </Link>
              </div>
            }
          />
        </Routes>
      )}
      <div id="toast" className={`toast${toast?.bad ? " bad" : ""}`} hidden={!toast} role="status" data-testid="toast">
        {toast?.message}
      </div>
    </AppShell>
  );
}

export default function App() {
  return (
    <HashRouter>
      <AppContent />
    </HashRouter>
  );
}
