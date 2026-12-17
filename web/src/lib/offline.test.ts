import { beforeEach, describe, expect, it } from "vitest";
import type { Candidate, ParseResult, PromptKit, Status } from "../types";
import {
  acceptedPayload,
  applyParseResult,
  clearNewTransferDraft,
  loadBootCache,
  loadNewTransferDraft,
  newTransferDraft,
  saveBootCache,
  saveNewTransferDraft,
} from "./offline";

function candidate(overrides: Partial<Candidate>): Candidate {
  return {
    key: "cand_000",
    section: "Identity",
    section_known: true,
    kind: "fact",
    subject: "Role",
    statement: "The user leads product.",
    details: "",
    tags: ["identity"],
    scope: "personal",
    sensitivity: "normal",
    sensitivity_reason: "",
    inferred: false,
    needs_review: false,
    default_checked: true,
    confidence: 0.85,
    evidence: "- The user leads product.",
    validation_errors: [],
    secret_findings: [],
    ...overrides,
  };
}

function parseResult(candidates: Candidate[]): ParseResult {
  return {
    candidates,
    warnings: [],
    sanitized_markdown: "",
    secret_counts: {},
    sections: [],
    stats: {
      bullets: candidates.length,
      default_checked: candidates.filter((c) => c.default_checked).length,
      needs_review: candidates.filter((c) => !c.default_checked).length,
      inferred: candidates.filter((c) => c.inferred).length,
      secrets_redacted: 0,
    },
  };
}

describe("new-transfer draft helpers", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("checks only default-checked candidates after parsing", () => {
    const normal = candidate({ key: "cand_000" });
    const inferred = candidate({
      key: "cand_001",
      statement: "The user may prefer mornings. (inferred)",
      inferred: true,
      default_checked: false,
      confidence: 0.55,
    });
    const sensitive = candidate({
      key: "cand_002",
      statement: "The user is vegetarian.",
      sensitivity: "sensitive",
      default_checked: false,
    });
    const draft = applyParseResult(newTransferDraft(), parseResult([normal, inferred, sensitive]));
    expect(draft.accepted).toEqual({ cand_000: true, cand_001: false, cand_002: false });
    const payload = acceptedPayload(draft);
    expect(payload).toHaveLength(1);
    expect(payload[0]).toMatchObject({
      kind: "fact",
      subject: "Role",
      statement: "The user leads product.",
      scope: "personal",
      sensitivity: "normal",
      source: "assistant",
    });
  });

  it("uses edited fields and the inferred source when building accepted payloads", () => {
    const inferred = candidate({
      key: "cand_001",
      inferred: true,
      default_checked: false,
      confidence: 0.55,
    });
    let draft = applyParseResult(newTransferDraft(), parseResult([inferred]));
    draft = {
      ...draft,
      accepted: { cand_001: true },
      edits: {
        cand_001: {
          kind: "style",
          subject: "Tone",
          statement: "The user prefers blunt feedback.",
          scope: "work",
          sensitivity: "normal",
        },
      },
    };
    const [payload] = acceptedPayload(draft);
    expect(payload).toMatchObject({
      kind: "style",
      subject: "Tone",
      statement: "The user prefers blunt feedback.",
      scope: "work",
      source: "inferred",
      confidence: 0.55,
    });
  });

  it("persists and restores draft text offline, and clears it after build", () => {
    const draft = { ...newTransferDraft(), raw: "## Identity\n- The user likes tea.\n", source: "kimi" };
    saveNewTransferDraft(draft);
    const restored = loadNewTransferDraft();
    expect(restored?.raw).toBe(draft.raw);
    expect(restored?.source).toBe("kimi");
    expect(restored?.handoff).toMatchObject({ destination: "claude", pack_type: "work", budget_value: 1500 });
    clearNewTransferDraft();
    expect(loadNewTransferDraft()).toBeNull();
  });

  it("caches boot status and prompts for offline shell reloads", () => {
    const status = { initialized: true, version: "test", prompts: [] } as unknown as Status;
    const prompts = [{ key: "canonical", label: "Canonical", text: "prompt" }] as unknown as PromptKit[];
    saveBootCache(status, prompts);
    const cache = loadBootCache();
    expect(cache?.status.initialized).toBe(true);
    expect(cache?.prompts[0].key).toBe("canonical");
  });
});
