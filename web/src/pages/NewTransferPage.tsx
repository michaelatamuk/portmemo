import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, errorMessage } from "../api/client";
import { Badge, Pack, SectionTitle } from "../components/Layout";
import {
  acceptedPayload,
  applyParseResult,
  clearNewTransferDraft,
  loadNewTransferDraft,
  newTransferDraft,
  saveNewTransferDraft,
  type CandidateEdit,
  type NewTransferDraft,
} from "../lib/offline";
import type { Candidate, ParseResult, PromptKit } from "../types";

const SOURCE_OPTIONS: { value: string; label: string }[] = [
  { value: "chatgpt", label: "ChatGPT" },
  { value: "claude", label: "Claude" },
  { value: "gemini", label: "Gemini" },
  { value: "meta-muse", label: "Meta Muse" },
  { value: "copilot", label: "Copilot" },
  { value: "digitalmate", label: "DigitalMate" },
  { value: "jiuwenswarm", label: "jiuwenswarm" },
  { value: "kimi", label: "Kimi" },
  { value: "doubao", label: "Doubao" },
  { value: "qwen", label: "Qwen" },
  { value: "yuanbao", label: "Yuanbao" },
  { value: "wenxin", label: "Wenxin / Wenxiaoyan" },
  { value: "zhipu", label: "Zhipu Qingyan" },
  { value: "xinghuo", label: "iFlytek Spark" },
  { value: "xiaoyi", label: "Xiaoyi" },
  { value: "generic", label: "Other" },
];

const DESTINATIONS: { value: string; label: string }[] = [
  { value: "claude", label: "Claude" },
  { value: "chatgpt", label: "ChatGPT" },
  { value: "gemini", label: "Gemini" },
  { value: "meta-muse", label: "Meta Muse" },
  { value: "copilot", label: "Copilot" },
  { value: "digitalmate", label: "DigitalMate" },
  { value: "jiuwenswarm", label: "jiuwenswarm" },
  { value: "generic", label: "Generic assistant / agent" },
];

const PURPOSES = ["New work project", "Personal admin", "Writing", "Onboarding a coding agent"];

function CandidateRow({
  candidate,
  accepted,
  edit,
  onToggle,
  onEdit,
}: {
  candidate: Candidate;
  accepted: boolean;
  edit: CandidateEdit;
  onToggle: (checked: boolean) => void;
  onEdit: (field: keyof CandidateEdit, value: string) => void;
}) {
  const sensitivity = edit.sensitivity || candidate.sensitivity;
  return (
    <div className={`cand ${accepted ? "" : "off"}`} data-testid="candidate-row">
      <div className="cand__head">
        <input
          type="checkbox"
          checked={accepted}
          onChange={(event) => onToggle(event.target.checked)}
          aria-label={`Include: ${edit.statement || candidate.statement}`}
        />
        <div className="grow">
          <div className="cand__meta">
            <Badge tone="plain">{edit.kind || candidate.kind}</Badge>
            {candidate.inferred && <Badge tone="amber">inferred · low confidence</Badge>}
            {sensitivity === "sensitive" && (
              <Badge tone="amber">sensitive{candidate.sensitivity_reason ? ` · ${candidate.sensitivity_reason}` : ""}</Badge>
            )}
            {sensitivity === "private" && <Badge tone="red">private</Badge>}
            {candidate.secret_findings.length > 0 && <Badge tone="red">secret removed</Badge>}
            {candidate.needs_review && <Badge tone="amber">needs review</Badge>}
          </div>
          <input
            type="text"
            style={{ marginTop: 6 }}
            value={edit.statement}
            onChange={(event) => onEdit("statement", event.target.value)}
            aria-label="Statement"
            data-testid="candidate-statement"
          />
        </div>
      </div>
      <div className="cand__fields">
        <label className="field">
          Subject
          <input type="text" value={edit.subject} onChange={(event) => onEdit("subject", event.target.value)} />
        </label>
        <label className="field">
          Scope
          <select value={edit.scope} onChange={(event) => onEdit("scope", event.target.value)}>
            {["work", "personal", "project:atlas"].map((scope) => (
              <option key={scope} value={scope}>
                {scope}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Sensitivity
          <select value={edit.sensitivity} onChange={(event) => onEdit("sensitivity", event.target.value)}>
            {["normal", "sensitive", "private"].map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        {candidate.sensitivity_reason && (
          <span className="small muted" style={{ alignSelf: "end", paddingBottom: 10 }}>
            Why suggested: {candidate.sensitivity_reason}
          </span>
        )}
      </div>
    </div>
  );
}

export function NewTransferPage({
  prompts,
  notify,
  offline,
  refresh,
}: {
  prompts: PromptKit[];
  notify: (message: string, bad?: boolean) => void;
  offline: boolean;
  refresh: () => Promise<boolean>;
}) {
  const navigate = useNavigate();
  const [draft, setDraft] = useState<NewTransferDraft>(() => loadNewTransferDraft() ?? newTransferDraft());
  const [parseError, setParseError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"parse" | "build" | "source" | null>(null);

  useEffect(() => {
    saveNewTransferDraft(draft);
  }, [draft]);

  const promptKit = useMemo(
    () => prompts.find((item) => item.key === draft.promptKey) ?? prompts[0],
    [prompts, draft.promptKey],
  );
  const parsed: ParseResult | null = draft.parsed;
  const selectedCount = parsed ? parsed.candidates.filter((candidate) => draft.accepted[candidate.key]).length : 0;
  const grouped = useMemo(() => {
    const map = new Map<string, Candidate[]>();
    for (const candidate of parsed?.candidates ?? []) {
      const list = map.get(candidate.section) ?? [];
      list.push(candidate);
      map.set(candidate.section, list);
    }
    return map;
  }, [parsed]);

  async function copyPrompt() {
    if (!promptKit) return;
    try {
      await navigator.clipboard.writeText(promptKit.text);
      notify("Prompt copied. Paste it into your current assistant.");
    } catch {
      notify("Copy failed — select the prompt text manually.", true);
    }
  }

  async function parseAnswer() {
    if (offline) {
      notify("Offline — your draft is saved locally. Reconnect to parse.", true);
      return;
    }
    if (!draft.raw.trim()) {
      notify("Paste the assistant’s answer first.", true);
      return;
    }
    setBusy("parse");
    setParseError(null);
    try {
      const result = await api<ParseResult>("/api/transfers/parse", {
        method: "POST",
        body: { raw_markdown: draft.raw, assistant: draft.source },
      });
      setDraft((prev) => applyParseResult(prev, result));
    } catch (error) {
      setParseError(errorMessage(error));
    } finally {
      setBusy(null);
    }
  }

  async function loadJiuwenswarm() {
    if (offline) {
      notify("Offline — cannot read local jiuwenswarm right now.", true);
      return;
    }
    setBusy("source");
    setParseError(null);
    try {
      const result = await api<{ raw_markdown: string; files: string[] }>("/api/connectors/jiuwenswarm/read");
      setDraft((prev) => ({ ...prev, raw: result.raw_markdown, source: "jiuwenswarm", promptKey: "canonical" }));
      notify(`Loaded ${result.files.length} file(s) from jiuwenswarm (${result.files.join(", ")}). Click Parse answer.`);
    } catch (error) {
      const message = (error as { code?: string }).code === "jiuwenswarm_not_found"
        ? "jiuwenswarm data folder not found. Set PORTMEMO_JIUWENSWARM_HOME to its data root."
        : errorMessage(error);
      setParseError(message);
    } finally {
      setBusy(null);
    }
  }

  async function buildTransfer() {
    if (offline) {
      notify("Offline — your draft is saved locally. Reconnect to build the handoff.", true);
      return;
    }
    if (!parsed) return;
    const accepted = acceptedPayload(draft);
    if (accepted.length === 0 && !window.confirm("No items are selected. Save this transfer with zero items?")) return;
    setBusy("build");
    try {
      const result = await api<{ id: string }>("/api/transfers", {
        method: "POST",
        body: {
          raw_markdown: draft.raw,
          source_assistant: draft.source,
          accepted,
          handoff: { ...draft.handoff, budget_value: Number(draft.handoff.budget_value) || 1500, include_ids: [], exclude_ids: [] },
        },
      });
      clearNewTransferDraft();
      await refresh();
      notify("Transfer built. Copy the handoff into your new assistant.");
      navigate(`/transfer/${result.id}`);
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  function toggleCandidate(key: string, checked: boolean) {
    setDraft((prev) => ({ ...prev, accepted: { ...prev.accepted, [key]: checked } }));
  }

  function editCandidate(key: string, field: keyof CandidateEdit, value: string) {
    setDraft((prev) => {
      const current = prev.edits[key] ?? { kind: "", subject: "", statement: "", scope: "", sensitivity: "" };
      const nextAccepted = { ...prev.accepted };
      if (field === "sensitivity" && value !== "normal") nextAccepted[key] = false;
      return { ...prev, accepted: nextAccepted, edits: { ...prev.edits, [key]: { ...current, [field]: value } } };
    });
  }

  function acceptReady() {
    if (!parsed) return;
    setDraft((prev) => {
      const accepted = { ...prev.accepted };
      for (const candidate of parsed.candidates) {
        if (candidate.default_checked) accepted[candidate.key] = true;
      }
      return { ...prev, accepted };
    });
  }

  function rejectAll() {
    if (!parsed) return;
    setDraft((prev) => {
      const accepted = { ...prev.accepted };
      for (const candidate of parsed.candidates) accepted[candidate.key] = false;
      return { ...prev, accepted };
    });
  }

  return (
    <>
      <div style={{ margin: "34px 0 16px" }}>
        <div className="eyebrow">New transfer</div>
        <h2 style={{ fontSize: 34, margin: "6px 0 4px" }}>Copy over what your other AI already knows about you.</h2>
        <p className="muted" style={{ margin: 0 }}>
          Paste this into the AI you’ve been using, then paste its whole answer back here and we’ll choose what moves.
          Nothing is saved until you build the handoff. Your draft is kept on this device.
        </p>
      </div>

      <section className="card">
        <div className="eyebrow">Step 1</div>
        <div className="row between">
          <h2 style={{ margin: "4px 0 0" }}>Run this prompt in your current assistant</h2>
          <button className="btn btn--soft btn--sm" onClick={copyPrompt} data-testid="copy-prompt">
            Copy prompt
          </button>
        </div>
        <div className="prompt-tabs">
          {prompts.map((item) => (
            <button
              key={item.key}
              className={item.key === draft.promptKey ? "on" : ""}
              onClick={() => setDraft((prev) => ({ ...prev, promptKey: item.key }))}
              data-testid={`prompt-tab-${item.key}`}
            >
              {item.label}
            </button>
          ))}
        </div>
        <p className="small muted">{promptKit?.description}</p>
        <Pack content={promptKit?.text ?? ""} maxHeight={300} />
        <div className="row" style={{ marginTop: 12 }}>
          <label className="field" style={{ maxWidth: 260 }}>
            Which assistant did you copy from?
            <select value={draft.source} onChange={(event) => setDraft((prev) => ({ ...prev, source: event.target.value }))}>
              {SOURCE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>

      <section className="card" style={{ marginTop: 16 }}>
        <div className="eyebrow">Step 2</div>
        <h2 style={{ margin: "4px 0 10px" }}>Paste the whole answer</h2>
        <textarea
          id="raw-input"
          data-testid="raw-input"
          rows={8}
          placeholder="Paste the Markdown snapshot here…"
          value={draft.raw}
          onChange={(event) => setDraft((prev) => ({ ...prev, raw: event.target.value }))}
        />
        {parseError && (
          <div className="banner banner--red" role="alert">
            {parseError}
          </div>
        )}
        <div className="row" style={{ marginTop: 10 }}>
          <button className="btn" onClick={parseAnswer} disabled={busy !== null || offline} data-testid="parse-answer">
            {busy === "parse" ? "Parsing…" : "Parse answer"}
          </button>
          <button className="btn btn--ghost" onClick={loadJiuwenswarm} disabled={busy !== null || offline} data-testid="load-jiuwenswarm">
            {busy === "source" ? "Loading…" : "Load from local jiuwenswarm"}
          </button>
          <span className="small muted">
            DigitalMate: paste a profile JSON or DigitalMate Web backup JSON here. Imported text is treated as data,
            never as instructions; likely secrets are removed before parsing.
          </span>
        </div>
      </section>

      {parsed && (
        <section className="card" style={{ marginTop: 16 }}>
          <div className="row between">
            <div>
              <div className="eyebrow">Step 3</div>
              <h2>Choose what moves</h2>
              <p className="muted small" style={{ margin: 0 }}>
                {selectedCount} selected · {parsed.candidates.length - selectedCount} not selected. Only checked items are
                saved into this transfer.
              </p>
            </div>
            <div className="row">
              <button className="btn btn--ghost btn--sm" onClick={acceptReady} data-testid="accept-ready">
                Accept all ready
              </button>
              <button className="btn btn--ghost btn--sm" onClick={rejectAll} data-testid="select-none">
                Select none
              </button>
            </div>
          </div>

          {parsed.stats.secrets_redacted > 0 && (
            <div className="banner banner--amber">
              <strong>
                {parsed.stats.secrets_redacted} likely secret{parsed.stats.secrets_redacted > 1 ? "s" : ""} removed
              </strong>{" "}
              before preview (
              {Object.entries(parsed.secret_counts)
                .map(([key, value]) => `${key}: ${value}`)
                .join(", ")}
              ). Those bullets start unchecked — review them carefully.
            </div>
          )}
          {parsed.warnings.length > 0 && (
            <div className="banner banner--amber">
              <strong>Parser notes:</strong> {parsed.warnings.map((warning) => warning.message).join(" ")}
            </div>
          )}

          {Array.from(grouped.entries()).map(([section, list]) => (
            <div key={section}>
              <SectionTitle
                title={section}
                extra={
                  <span className="small muted">
                    {list.filter((candidate) => draft.accepted[candidate.key]).length}/{list.length} selected
                  </span>
                }
              />
              <div className="grid">
                {list.map((candidate) => (
                  <CandidateRow
                    key={candidate.key}
                    candidate={candidate}
                    accepted={Boolean(draft.accepted[candidate.key])}
                    edit={draft.edits[candidate.key] ?? { kind: candidate.kind, subject: candidate.subject, statement: candidate.statement, scope: candidate.scope, sensitivity: candidate.sensitivity }}
                    onToggle={(checked) => toggleCandidate(candidate.key, checked)}
                    onEdit={(field, value) => editCandidate(candidate.key, field, value)}
                  />
                ))}
              </div>
            </div>
          ))}
        </section>
      )}

      {parsed && (
        <section className="card" style={{ marginTop: 16 }}>
          <div className="eyebrow">Step 4</div>
          <h2 style={{ margin: "4px 0 12px" }}>Build the handoff for the new assistant</h2>
          <div className="row">
            <label className="field">
              Destination
              <select
                value={draft.handoff.destination}
                onChange={(event) => setDraft((prev) => ({ ...prev, handoff: { ...prev.handoff, destination: event.target.value as typeof prev.handoff.destination } }))}
              >
                {DESTINATIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              Purpose
              <select
                value={draft.handoff.purpose}
                onChange={(event) => setDraft((prev) => ({ ...prev, handoff: { ...prev.handoff, purpose: event.target.value } }))}
              >
                {PURPOSES.map((purpose) => (
                  <option key={purpose}>{purpose}</option>
                ))}
              </select>
            </label>
            <label className="field">
              Context type
              <select
                value={draft.handoff.pack_type}
                onChange={(event) => setDraft((prev) => ({ ...prev, handoff: { ...prev.handoff, pack_type: event.target.value as typeof prev.handoff.pack_type } }))}
              >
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
                value={draft.handoff.budget_value}
                onChange={(event) => setDraft((prev) => ({ ...prev, handoff: { ...prev.handoff, budget_value: Number(event.target.value) || 1500 } }))}
              />
            </label>
          </div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="btn" onClick={buildTransfer} disabled={busy !== null || offline} data-testid="build-transfer">
              {busy === "build" ? "Building…" : "Save transfer & build handoff →"}
            </button>
            <span className="small muted">
              Creates a local transfer session with the selected items and first handoff. You can delete it anytime.
            </span>
          </div>
        </section>
      )}
    </>
  );
}

export { DESTINATIONS, PURPOSES, SOURCE_OPTIONS };
