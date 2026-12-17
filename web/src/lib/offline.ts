import type { HandoffRequestState, ParseResult, Status, PromptKit } from "../types";

export const BOOT_CACHE_KEY = "portmemo.offline.boot.v1";
export const NEW_DRAFT_KEY = "portmemo.offline.new-transfer-draft.v1";

export interface BootCache {
  status: Status;
  prompts: PromptKit[];
  cachedAt: string;
}

export interface CandidateEdit {
  kind: string;
  subject: string;
  statement: string;
  scope: string;
  sensitivity: string;
}

export interface ReviewDraft {
  promptKey: string;
  source: string;
  raw: string;
  parsed: ParseResult | null;
  accepted: Record<string, boolean>;
  edits: Record<string, CandidateEdit>;
}

export interface NewTransferDraft extends ReviewDraft {
  handoff: HandoffRequestState;
}

export function defaultHandoffRequest(): HandoffRequestState {
  return {
    destination: "claude",
    purpose: "New work project",
    pack_type: "work",
    budget_mode: "tokens",
    budget_value: 1500,
    include_ids: [],
    exclude_ids: [],
    allow_sensitive: false,
    allow_private: false,
  };
}

export function newTransferDraft(): NewTransferDraft {
  return {
    promptKey: "canonical",
    source: "chatgpt",
    raw: "",
    parsed: null,
    accepted: {},
    edits: {},
    handoff: { ...defaultHandoffRequest() },
  };
}

export function applyParseResult(draft: NewTransferDraft, parsed: ParseResult): NewTransferDraft {
  const accepted: Record<string, boolean> = {};
  const edits: Record<string, CandidateEdit> = {};
  for (const candidate of parsed.candidates) {
    accepted[candidate.key] = candidate.default_checked;
    edits[candidate.key] = {
      kind: candidate.kind,
      subject: candidate.subject,
      statement: candidate.statement,
      scope: candidate.scope,
      sensitivity: candidate.sensitivity,
    };
  }
  return { ...draft, parsed, accepted, edits };
}

export function acceptedPayload(draft: NewTransferDraft): Record<string, unknown>[] {
  const parsed = draft.parsed;
  if (!parsed) return [];
  return parsed.candidates
    .filter((candidate) => draft.accepted[candidate.key])
    .map((candidate) => {
      const edit = draft.edits[candidate.key] ?? {};
      return {
        section: candidate.section,
        section_known: candidate.section_known,
        kind: edit.kind || candidate.kind,
        subject: edit.subject || candidate.subject,
        statement: edit.statement || candidate.statement,
        details: candidate.details || "",
        tags: candidate.tags || [],
        scope: edit.scope || candidate.scope,
        sensitivity: edit.sensitivity || candidate.sensitivity,
        source: candidate.inferred ? "inferred" : "assistant",
        evidence: candidate.evidence || "",
        confidence: candidate.confidence,
      };
    });
}

function storage(): Storage | null {
  try {
    return typeof window !== "undefined" ? window.localStorage : null;
  } catch {
    return null;
  }
}

export function saveBootCache(status: Status, prompts: PromptKit[]): void {
  const store = storage();
  if (!store) return;
  try {
    const value: BootCache = { status, prompts, cachedAt: new Date().toISOString() };
    store.setItem(BOOT_CACHE_KEY, JSON.stringify(value));
  } catch {
    // Storage can be unavailable (private mode / quota); the app still works online.
  }
}

export function loadBootCache(): BootCache | null {
  const store = storage();
  if (!store) return null;
  try {
    const raw = store.getItem(BOOT_CACHE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as BootCache;
    if (!parsed?.status || !Array.isArray(parsed.prompts)) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function saveNewTransferDraft(draft: NewTransferDraft): void {
  const store = storage();
  if (!store) return;
  try {
    store.setItem(NEW_DRAFT_KEY, JSON.stringify(draft));
  } catch {
    // ignore quota/private mode
  }
}

export function loadNewTransferDraft(): NewTransferDraft | null {
  const store = storage();
  if (!store) return null;
  try {
    const raw = store.getItem(NEW_DRAFT_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<NewTransferDraft>;
    if (!parsed || typeof parsed !== "object" || typeof parsed.raw !== "string") return null;
    return {
      ...newTransferDraft(),
      ...parsed,
      handoff: { ...defaultHandoffRequest(), ...(parsed.handoff ?? {}) },
    } as NewTransferDraft;
  } catch {
    return null;
  }
}

export function clearNewTransferDraft(): void {
  const store = storage();
  if (!store) return;
  try {
    store.removeItem(NEW_DRAFT_KEY);
  } catch {
    // ignore
  }
}
