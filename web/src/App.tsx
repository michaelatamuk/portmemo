import { useCallback, useEffect, useRef, useState } from "react";
import { HashRouter, Navigate, Route, Routes, useParams } from "react-router-dom";
import { ApiError, api, errorMessage } from "./api/client";
import { Bee } from "./components/Dm";
import { Shell } from "./components/Layout";
import { loadBootCache, saveBootCache } from "./lib/offline";
import { AgentsPage } from "./pages/AgentsPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ImportPage } from "./pages/ImportPage";
import { MemoryPage } from "./pages/MemoryPage";
import { ServicePage } from "./pages/ServicePage";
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
  if (!id) return <Navigate to="/service/sessions" replace />;
  return <TransferPage key={id} id={id} notify={notify} refresh={refresh} offline={offline} aiSettings={aiSettings} />;
}

function AppContent() {
  const [status, setStatus] = useState<Status | null>(null);
  const [prompts, setPrompts] = useState<PromptKit[]>([]);
  const [transfers, setTransfers] = useState<TransferSummary[]>([]);
  const [tokens, setTokens] = useState<TokenInfo[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [conn, setConn] = useState<ConnectionsInfo | null>(null);
  const [aiSettings, setAiSettings] = useState<AISettingsView | null>(null);
  const [offline, setOffline] = useState(false);
  const [bootError, setBootError] = useState<string | null>(null);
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
      const [statusResponse, promptResponse] = await Promise.all([
        api<Status>("/api/status"),
        api<{ prompts: PromptKit[] }>("/api/prompts"),
      ]);
      let nextStatus = statusResponse;
      if (!nextStatus.initialized) {
        // The GUI is a DigitalMate experience first: provision the fictional sample so it opens
        // directly inside the assistant, never on a landing page.
        await api("/api/onboarding", { method: "POST", body: { demo: true } });
        nextStatus = await api<Status>("/api/status");
      }
      setStatus(nextStatus);
      setPrompts(promptResponse.prompts);
      promptsRef.current = promptResponse.prompts;
      saveBootCache(nextStatus, promptResponse.prompts);
      setOffline(false);
      setBootError(null);
      await loadCore();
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

  if (bootError) {
    return (
      <div className="dm-stage">
        <div className="dm-backdrop" aria-hidden="true" />
        <div className="dm-phone dm-phone--message">
          <div className="dm-empty">
            <Bee size={64} />
            <h1>Connecting to DigitalMate…</h1>
            <p>Start the local Portmemo service, then try again.</p>
            <div className="dm-banner dm-banner--red" role="alert">
              {bootError}
            </div>
            <button className="btn btn--block" onClick={() => void boot()}>
              Try again
            </button>
          </div>
        </div>
      </div>
    );
  }
  if (!status) {
    return (
      <div className="dm-stage">
        <div className="dm-backdrop" aria-hidden="true" />
        <div className="dm-phone dm-phone--message">
          <div className="dm-empty">
            <Bee size={64} />
            <h1>Opening DigitalMate…</h1>
          </div>
        </div>
      </div>
    );
  }

  return (
    <>
      <Shell offline={offline}>
        <Routes>
          <Route path="/" element={<ImportPage prompts={prompts} notify={notify} offline={offline} refresh={refresh} />} />
          <Route path="/memory" element={<MemoryPage transfers={transfers} offline={offline} />} />
          <Route path="/memory/:id" element={<MemoryPage transfers={transfers} offline={offline} />} />
          <Route path="/history" element={<HistoryPage transfers={transfers} notify={notify} refresh={refresh} offline={offline} />} />
          <Route path="/service" element={<ServicePage status={status} />} />
          <Route
            path="/service/mcp"
            element={<AgentsPage conn={conn} tokens={tokens} notify={notify} refresh={refresh} offline={offline} />}
          />
          <Route
            path="/service/sessions"
            element={<TransfersPage transfers={transfers} notify={notify} refresh={refresh} />}
          />
          <Route
            path="/service/sessions/:id"
            element={<TransferRoute notify={notify} refresh={refresh} offline={offline} aiSettings={aiSettings} />}
          />
          <Route
            path="/service/settings"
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
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Shell>
      <div id="toast" className={`toast${toast?.bad ? " bad" : ""}`} hidden={!toast} role="status" data-testid="toast">
        {toast?.message}
      </div>
    </>
  );
}

export default function App() {
  return (
    <HashRouter>
      <AppContent />
    </HashRouter>
  );
}
