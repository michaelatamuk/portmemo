import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api/client";
import { Bee, DmMemoryProfile, Ico, ProviderTile } from "../components/Dm";
import { PROVIDERS, extractNameFromDraft, previewDigitalMateMemory, providerFor, setLastImportId } from "../lib/dm";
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
import type { Candidate, DigitalMateMemory, ParseResult, PromptKit } from "../types";

const STEPS = ["Source", "Reply", "Review", "Memory"];

function Steps({ active }: { active: number }) {
  return (
    <ol className="dm-steps" aria-label="Import steps">
      {STEPS.map((label, index) => (
        <li key={label} className={index + 1 === active ? "on" : index + 1 < active ? "done" : ""}>
          <span>{index + 1}</span>
          {label}
        </li>
      ))}
    </ol>
  );
}

function MemoryCandidate({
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
    <div className={`mem-card${accepted ? " on" : ""}`} data-testid="candidate-row">
      <div className="mem-card__top">
        <label className="dm-check">
          <input type="checkbox" checked={accepted} onChange={(event) => onToggle(event.target.checked)} aria-label={`Remember: ${edit.statement}`} />
          <span className="dm-check__box" aria-hidden="true">
            <Ico name="check" size={13} />
          </span>
        </label>
        <div className="mem-card__body">
          <div className="mem-card__badges">
            <span className="dm-tag dm-tag--plain">{edit.kind || candidate.kind}</span>
            {candidate.inferred && <span className="dm-tag dm-tag--amber">inferred · confirm</span>}
            {sensitivity === "sensitive" && <span className="dm-tag dm-tag--amber">sensitive</span>}
            {sensitivity === "private" && <span className="dm-tag dm-tag--red">private</span>}
            {candidate.secret_findings.length > 0 && <span className="dm-tag dm-tag--red">secret removed</span>}
          </div>
          <textarea
            className="mem-card__statement"
            rows={2}
            value={edit.statement}
            onChange={(event) => onEdit("statement", event.target.value)}
            aria-label="Memory text"
            data-testid="candidate-statement"
          />
          {candidate.sensitivity_reason && sensitivity !== "normal" && <small className="mem-card__why">Why: {candidate.sensitivity_reason}</small>}
        </div>
      </div>
      <details className="mem-card__more">
        <summary>Adjust details</summary>
        <div className="mem-card__fields">
          <label>
            Subject
            <input type="text" value={edit.subject} onChange={(event) => onEdit("subject", event.target.value)} />
          </label>
          <label>
            Scope
            <select value={edit.scope} onChange={(event) => onEdit("scope", event.target.value)}>
              {["work", "personal", "project:atlas"].map((scope) => (
                <option key={scope} value={scope}>
                  {scope}
                </option>
              ))}
            </select>
          </label>
          <label>
            Privacy
            <select value={edit.sensitivity} onChange={(event) => onEdit("sensitivity", event.target.value)} data-testid="sensitivity-select">
              <option value="normal">normal</option>
              <option value="sensitive">sensitive</option>
              <option value="private">private</option>
            </select>
          </label>
        </div>
      </details>
    </div>
  );
}

export function ImportPage({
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
  const [draft, setDraft] = useState<NewTransferDraft>(() => loadNewTransferDraft() ?? newTransferDraft());
  const [parseError, setParseError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"parse" | "build" | "source" | null>(null);
  const [result, setResult] = useState<DigitalMateMemory | null>(null);
  const reviewRef = useRef<HTMLDivElement | null>(null);
  const screenRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    saveNewTransferDraft(draft);
  }, [draft]);

  useEffect(() => {
    if (!result) return;
    const screen = document.querySelector<HTMLElement>(".dm-screen");
    if (screen) screen.scrollTo({ top: 0 });
  }, [result]);

  const provider = providerFor(draft.source);
  const promptKit = useMemo(() => prompts.find((item) => item.key === provider.promptKey) ?? prompts[0], [prompts, provider.promptKey]);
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
  const preview = useMemo(() => previewDigitalMateMemory(draft), [draft]);
  const previewName = useMemo(() => extractNameFromDraft(draft), [draft]);
  const activeStep = result ? 4 : parsed ? 3 : draft.raw.trim() ? 2 : 1;

  function scrollScreenTop() {
    const screen = document.querySelector<HTMLElement>(".dm-screen");
    if (screen) screen.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function copyPrompt() {
    if (!promptKit) return;
    try {
      await navigator.clipboard.writeText(promptKit.text);
      notify(`Message copied. Paste it into ${provider.name}.`);
    } catch {
      notify("Copy failed — select the message text manually.", true);
    }
  }

  async function pasteFromClipboard() {
    try {
      const text = await navigator.clipboard.readText();
      if (!text.trim()) {
        notify("Clipboard is empty.", true);
        return;
      }
      setDraft((prev) => ({ ...prev, raw: text }));
      setParseError(null);
    } catch {
      notify("Clipboard access was blocked — paste with Ctrl+V instead.", true);
    }
  }

  async function readMemory() {
    if (offline) {
      notify("Offline — your reply is saved as a draft. Reconnect to read it.", true);
      return;
    }
    if (!draft.raw.trim()) {
      notify(`Paste ${provider.name}'s reply first.`, true);
      return;
    }
    setBusy("parse");
    setParseError(null);
    try {
      const response = await api<ParseResult>("/api/transfers/parse", {
        method: "POST",
        body: { raw_markdown: draft.raw, assistant: draft.source },
      });
      setDraft((prev) => applyParseResult(prev, response));
      window.setTimeout(() => reviewRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    } catch (error) {
      setParseError(errorMessage(error));
    } finally {
      setBusy(null);
    }
  }

  async function loadJiuwenswarm() {
    if (offline) {
      notify("Offline — cannot read the local jiuwenswarm workspace right now.", true);
      return;
    }
    setBusy("source");
    setParseError(null);
    try {
      const response = await api<{ raw_markdown: string; files: string[] }>("/api/connectors/jiuwenswarm/read");
      setDraft((prev) => ({ ...prev, raw: response.raw_markdown, source: "jiuwenswarm" }));
      notify(`Found ${response.files.length} memory file(s) in your jiuwenswarm workspace. Tap “Read my memory”.`);
    } catch (error) {
      const message =
        (error as { code?: string }).code === "jiuwenswarm_not_found"
          ? "No jiuwenswarm workspace was found on this machine."
          : errorMessage(error);
      setParseError(message);
    } finally {
      setBusy(null);
    }
  }

  async function addToDigitalMate() {
    if (offline) {
      notify("Offline — your selection is saved locally. Reconnect to add it to DigitalMate.", true);
      return;
    }
    if (!parsed) return;
    const accepted = acceptedPayload(draft);
    if (accepted.length === 0) {
      notify("Choose at least one memory for DigitalMate.", true);
      return;
    }
    setBusy("build");
    try {
      const transfer = await api<{ id: string }>("/api/transfers", {
        method: "POST",
        body: {
          raw_markdown: draft.raw,
          source_assistant: draft.source,
          accepted,
          handoff: {
            destination: "digitalmate",
            purpose: "DigitalMate memory import",
            pack_type: "work",
            budget_mode: "tokens",
            budget_value: 4000,
          },
        },
      });
      const memory = await api<DigitalMateMemory>(`/api/transfers/${transfer.id}/integrate/digitalmate`);
      setLastImportId(transfer.id);
      clearNewTransferDraft();
      setDraft(newTransferDraft());
      setResult(memory);
      await refresh();
      notify(`DigitalMate now remembers ${memory.stats.items} new memories.`);
      scrollScreenTop();
    } catch (error) {
      notify(errorMessage(error), true);
    } finally {
      setBusy(null);
    }
  }

  function startOver() {
    setDraft(newTransferDraft());
    setParseError(null);
    setResult(null);
    clearNewTransferDraft();
    scrollScreenTop();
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
      for (const candidate of parsed.candidates) if (candidate.default_checked) accepted[candidate.key] = true;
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

  if (result) {
    return (
      <div className="imp imp--done" ref={screenRef} data-testid="done-panel">
        <Steps active={4} />
        <div className="done-hero">
          <div className="done-bee">
            <Bee variant="working" size={84} />
            <span className="done-check">
              <Ico name="check" size={18} />
            </span>
          </div>
          <div className="eyebrow">Memory imported</div>
          <h1>You’re all set, {result.profile.name}.</h1>
          <p className="lede">
            DigitalMate now remembers {result.stats.items} things about you, arranged into {result.stats.sections} memory sections.
          </p>
        </div>
        <DmMemoryProfile memory={result} compact />
        <div className="done-actions">
          <Link className="btn btn--block" to={`/memory/${result.transfer_id}`} data-testid="view-memory">
            View DigitalMate memory
          </Link>
          <button className="btn btn--ghost btn--block" onClick={startOver} data-testid="import-again">
            Import from another assistant
          </button>
        </div>
        <p className="imp-id">Import ID · <span className="mono">{result.transfer_id}</span></p>
      </div>
    );
  }

  if (parsed) {
    return (
      <div className="imp" ref={reviewRef}>
        <Steps active={3} />
        <div className="review-top">
          <div className="review-source">
            <ProviderTile id={draft.source} size={34} />
            <div>
              <strong>From {provider.name}</strong>
              <small>
                {parsed.candidates.length} memories found · {selectedCount} chosen for DigitalMate
              </small>
            </div>
          </div>
          <button className="dm-linkbtn" onClick={startOver}>
            Start over
          </button>
        </div>

        <div className="review-head">
          <h1>Choose what DigitalMate remembers</h1>
          <p>Everything here is yours to edit, keep or drop. Only selected memories are added.</p>
          <div className="row">
            <button className="btn btn--soft btn--sm" onClick={acceptReady} data-testid="accept-ready">
              Select all ready
            </button>
            <button className="btn btn--ghost btn--sm" onClick={rejectAll} data-testid="select-none">
              Select none
            </button>
          </div>
        </div>

        {parsed.stats.secrets_redacted > 0 && (
          <div className="dm-banner dm-banner--amber">
            <strong>
              {parsed.stats.secrets_redacted} likely secret{parsed.stats.secrets_redacted > 1 ? "s" : ""} removed
            </strong>{" "}
            before you saw this. Those lines are unselected.
          </div>
        )}
        {parsed.warnings.length > 0 && (
          <div className="dm-banner dm-banner--amber">
            <strong>Notes:</strong> {parsed.warnings.map((warning) => warning.message).join(" ")}
          </div>
        )}

        {Array.from(grouped.entries()).map(([section, list]) => (
          <div className="mem-group" key={section}>
            <div className="mem-group__head">
              <span className="eyebrow">{section}</span>
              <small>
                {list.filter((candidate) => draft.accepted[candidate.key]).length}/{list.length}
              </small>
            </div>
            <div className="mem-list">
              {list.map((candidate) => (
                <MemoryCandidate
                  key={candidate.key}
                  candidate={candidate}
                  accepted={Boolean(draft.accepted[candidate.key])}
                  edit={
                    draft.edits[candidate.key] ?? {
                      kind: candidate.kind,
                      subject: candidate.subject,
                      statement: candidate.statement,
                      scope: candidate.scope,
                      sensitivity: candidate.sensitivity,
                    }
                  }
                  onToggle={(checked) => toggleCandidate(candidate.key, checked)}
                  onEdit={(field, value) => editCandidate(candidate.key, field, value)}
                />
              ))}
            </div>
          </div>
        ))}

        <div className="dm-preview-card" data-testid="dm-preview">
          <div className="dm-preview-card__head">
            <Bee size={34} />
            <div>
              <strong>{previewName} in DigitalMate</strong>
              <small>
                {preview.count} memories · {preview.sections.length} sections
              </small>
            </div>
          </div>
          {preview.sections.length === 0 ? (
            <p className="dm-preview-card__empty">Select memories to preview where DigitalMate will keep them.</p>
          ) : (
            <div className="dm-preview-card__sections">
              {preview.sections.map((section) => (
                <div className="dm-preview-row" key={section.title}>
                  <span>{section.title}</span>
                  <small>{section.statements.slice(0, 2).join(" · ")}</small>
                </div>
              ))}
            </div>
          )}
        </div>

        <button className="btn btn--block btn--lg" onClick={addToDigitalMate} disabled={busy !== null || offline || selectedCount === 0} data-testid="add-to-digitalmate">
          {busy === "build" ? "Adding to DigitalMate…" : `Add ${selectedCount} memories to DigitalMate`}
        </button>
        <p className="imp-privacy">
          <Ico name="memory" size={14} /> Stored locally in DigitalMate. Private memories stay on this device and are never shared with agents.
        </p>
      </div>
    );
  }

  return (
    <div className="imp">
      <div className="imp-hero">
        <div className="imp-hero__bee">
          <Bee size={62} />
        </div>
        <h1>Bring your memory to DigitalMate</h1>
        <p className="lede">Choose where you’ve been talking. We’ll turn what another AI knows about you into DigitalMate memory — you decide what comes in.</p>
      </div>
      <Steps active={activeStep} />

      <section className="imp-block">
        <div className="imp-block__head">
          <h2>Where have you been talking?</h2>
          <small>Step 1</small>
        </div>
        <div className="provider-grid" role="listbox" aria-label="Source assistant">
          {PROVIDERS.map((item) => (
            <button
              key={item.id}
              type="button"
              role="option"
              aria-selected={item.id === draft.source}
              className={`provider-card${item.id === draft.source ? " on" : ""}`}
              onClick={() => setDraft((prev) => ({ ...prev, source: item.id }))}
              data-testid={`provider-${item.id}`}
            >
              <ProviderTile id={item.id} size={36} />
              <span>
                <strong>{item.name}</strong>
                <small>{item.hint}</small>
              </span>
              {item.id === draft.source && (
                <span className="provider-card__check" aria-hidden="true">
                  <Ico name="check" size={12} />
                </span>
              )}
            </button>
          ))}
        </div>
      </section>

      {provider.kind === "prompt" && (
        <section className="imp-card imp-block">
          <div className="imp-card__head">
            <div>
              <h2>Ask {provider.name} for your memory</h2>
              <p>Copy this message into {provider.name}. It asks for a single, structured snapshot of what {provider.name} remembers about you.</p>
            </div>
          </div>
          <pre className="prompt-scroll" data-testid="import-prompt">
            {promptKit?.text ?? ""}
          </pre>
          <div className="row">
            <button className="btn btn--sm" onClick={copyPrompt} data-testid="copy-prompt">
              <Ico name="copy" size={16} /> Copy message
            </button>
            {provider.openUrl && (
              <a className="btn btn--ghost btn--sm" href={provider.openUrl} target="_blank" rel="noreferrer" data-testid="open-provider">
                Open {provider.name} <Ico name="open" size={14} />
              </a>
            )}
          </div>
        </section>
      )}

      {provider.kind === "digitalmate" && (
        <section className="imp-card imp-block">
          <h2>Bring your DigitalMate profile</h2>
          <p>Paste a DigitalMate profile JSON or a DigitalMate Web backup below. Portmemo reads only your “About you” memory profile from it.</p>
        </section>
      )}

      {provider.kind === "jiuwenswarm" && (
        <section className="imp-card imp-block">
          <h2>Import from your jiuwenswarm workspace</h2>
          <p>Portmemo can read your local jiuwenswarm memory — USER.md, project memory and daily notes — directly from this computer.</p>
          <button className="btn btn--sm" onClick={loadJiuwenswarm} disabled={busy !== null || offline} data-testid="load-jiuwenswarm">
            {busy === "source" ? "Reading workspace…" : "Load from jiuwenswarm"}
          </button>
        </section>
      )}

      <section className="dm-composer-card">
        <div className="imp-block__head">
          <h2>Paste {provider.name}’s reply</h2>
          <small>Step 2</small>
        </div>
        <div className="dm-composer">
          <textarea
            id="raw-input"
            data-testid="raw-input"
            rows={5}
            placeholder={
              provider.kind === "digitalmate"
                ? "Paste your DigitalMate profile or backup JSON here…"
                : provider.kind === "jiuwenswarm"
                  ? "Load your workspace above, or paste a snapshot here…"
                  : `Paste ${provider.name}’s whole answer here…`
            }
            value={draft.raw}
            onChange={(event) => setDraft((prev) => ({ ...prev, raw: event.target.value }))}
          />
          <div className="dm-composer__bar">
            <button className="dm-chipbtn" onClick={pasteFromClipboard} disabled={busy !== null} data-testid="paste-clipboard">
              <Ico name="copy" size={14} /> Paste
            </button>
            <button className="btn btn--sm dm-send" onClick={readMemory} disabled={busy !== null || offline || !draft.raw.trim()} data-testid="parse-answer">
              {busy === "parse" ? "Reading…" : "Read my memory"}
              <Ico name="arrow" size={15} />
            </button>
          </div>
        </div>
        {parseError && (
          <div className="dm-banner dm-banner--red" role="alert">
            {parseError}
          </div>
        )}
        <p className="imp-privacy">
          <Ico name="memory" size={14} /> The reply is treated as data. Likely secrets are removed before you review it.
        </p>
      </section>
    </div>
  );
}
