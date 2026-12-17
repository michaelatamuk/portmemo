import type { CandidateEdit, NewTransferDraft } from "./offline";
import type { Candidate } from "../types";

export interface Provider {
  id: string;
  name: string;
  tile: string;
  color: string;
  hint: string;
  promptKey: string;
  openUrl?: string;
  kind: "prompt" | "jiuwenswarm" | "digitalmate";
}

export const PROVIDERS: Provider[] = [
  { id: "chatgpt", name: "ChatGPT", tile: "GPT", color: "#10a37f", hint: "Memory & past chats", promptKey: "chatgpt", openUrl: "https://chatgpt.com/", kind: "prompt" },
  { id: "claude", name: "Claude", tile: "C", color: "#d97757", hint: "Memory & Projects", promptKey: "claude", openUrl: "https://claude.ai/", kind: "prompt" },
  { id: "gemini", name: "Gemini", tile: "G", color: "#4285f4", hint: "Personal context", promptKey: "gemini", openUrl: "https://gemini.google.com/app", kind: "prompt" },
  { id: "meta-muse", name: "Meta Muse", tile: "M", color: "#5b7cfa", hint: "Muse memory", promptKey: "meta-muse", kind: "prompt" },
  { id: "copilot", name: "Copilot", tile: "Co", color: "#258ffa", hint: "Copilot memory", promptKey: "copilot", openUrl: "https://copilot.microsoft.com/", kind: "prompt" },
  { id: "kimi", name: "Kimi", tile: "K", color: "#1f1f1f", hint: "Memory Space", promptKey: "kimi", openUrl: "https://www.kimi.com/", kind: "prompt" },
  { id: "doubao", name: "Doubao", tile: "D", color: "#2f6bff", hint: "Memory & chats", promptKey: "doubao", openUrl: "https://www.doubao.com/chat/", kind: "prompt" },
  { id: "qwen", name: "Qwen", tile: "Q", color: "#6f4bf2", hint: "Qwen memory", promptKey: "qwen", openUrl: "https://www.qianwen.com/", kind: "prompt" },
  { id: "yuanbao", name: "Yuanbao", tile: "Y", color: "#1aad19", hint: "Yuanbao memory", promptKey: "yuanbao", kind: "prompt" },
  { id: "wenxin", name: "Wenxiaoyan", tile: "W", color: "#2932e1", hint: "Wenxin memory", promptKey: "wenxiaoyan", kind: "prompt" },
  { id: "xiaoyi", name: "Xiaoyi", tile: "X", color: "#c8102e", hint: "Huawei assistant", promptKey: "xiaoyi", kind: "prompt" },
  { id: "jiuwenswarm", name: "jiuwenswarm", tile: "J", color: "#4b5563", hint: "Local workspace", promptKey: "canonical", kind: "jiuwenswarm" },
  { id: "digitalmate", name: "DigitalMate", tile: "DM", color: "#995f4c", hint: "Profile or backup", promptKey: "canonical", kind: "digitalmate" },
];

export function providerFor(id: string): Provider {
  return PROVIDERS.find((provider) => provider.id === id) ?? PROVIDERS[0];
}

export const DESTINATIONS = [
  { value: "claude", label: "Claude" },
  { value: "chatgpt", label: "ChatGPT" },
  { value: "gemini", label: "Gemini" },
  { value: "meta-muse", label: "Meta Muse" },
  { value: "copilot", label: "Copilot" },
  { value: "digitalmate", label: "DigitalMate" },
  { value: "jiuwenswarm", label: "jiuwenswarm" },
  { value: "generic", label: "Generic assistant / agent" },
];

export const PURPOSES = ["New work project", "Personal admin", "Writing", "Onboarding a coding agent"];

export const DM_SECTION_ORDER = [
  "Background",
  "Communication style",
  "Interests and preferences",
  "Current focus",
  "People",
  "Boundaries and do-not-say",
  "Tools and environment",
  "Health and dietary",
  "Other things to remember",
  "Private — only you",
] as const;

const COMMUNICATION_WORDS = ["communicat", "tone", "answer", "writing", "feedback", "style", "concise", "preamble", "reply", "response", "avoid", "prefer"];

export function dmSectionFor(kind: string, section: string | null | undefined, subject: string, statement: string, tags: string[], sensitivity: string): string {
  if (sensitivity === "private") return "Private — only you";
  if (section === "Health & dietary") return "Health and dietary";
  if (section === "Tools & environment") return "Tools and environment";
  if (kind === "boundary") return "Boundaries and do-not-say";
  if (kind === "person" || kind === "relationship") return "People";
  if (kind === "project" || kind === "goal" || kind === "decision") return "Current focus";
  if (kind === "preference" || kind === "style" || kind === "routine") {
    const haystack = `${section ?? ""} ${subject} ${statement} ${tags.join(" ")}`.toLowerCase();
    return COMMUNICATION_WORDS.some((word) => haystack.includes(word)) ? "Communication style" : "Interests and preferences";
  }
  if (section === "Identity" || section === "Profession & work" || kind === "fact") return "Background";
  return "Other things to remember";
}

export interface MemoryPreviewSection {
  title: string;
  statements: string[];
}

export function previewDigitalMateMemory(draft: NewTransferDraft): { sections: MemoryPreviewSection[]; count: number } {
  const grouped = new Map<string, string[]>();
  const candidates: Candidate[] = draft.parsed?.candidates ?? [];
  let count = 0;
  for (const candidate of candidates) {
    if (!draft.accepted[candidate.key]) continue;
    const edit: CandidateEdit | undefined = draft.edits[candidate.key];
    const statement = (edit?.statement || candidate.statement).trim();
    if (!statement) continue;
    const title = dmSectionFor(
      edit?.kind || candidate.kind,
      candidate.section,
      edit?.subject || candidate.subject,
      statement,
      candidate.tags,
      edit?.sensitivity || candidate.sensitivity,
    );
    const list = grouped.get(title) ?? [];
    list.push(statement);
    grouped.set(title, list);
    count += 1;
  }
  const sections: MemoryPreviewSection[] = [];
  for (const title of DM_SECTION_ORDER) {
    const statements = grouped.get(title);
    if (statements && statements.length > 0) sections.push({ title, statements });
  }
  return { sections, count };
}

export function extractNameFromDraft(draft: NewTransferDraft): string {
  const candidates = draft.parsed?.candidates ?? [];
  for (const candidate of candidates) {
    if (!draft.accepted[candidate.key]) continue;
    const edit = draft.edits[candidate.key];
    const statement = (edit?.statement || candidate.statement).trim();
    const named = /(?:the user(?:'s)? name is|the user is called|姓名是|名字是)\s*([^.,。，;；]+)/i.exec(statement);
    let name = named ? named[1].trim() : "";
    if (!name && ((candidate.section || "") === "Identity" || candidate.kind === "fact")) {
      const en = /^([A-Z][\w'-]+(?:\s+[A-Z][\w'-]+){0,2})\s+(?:is|是)\b/.exec(statement);
      if (en) name = en[1].trim();
    }
    name = name.replace(/^(?:the user|用户)\s*/i, "").replace(/[ .。:：—-]+$/g, "");
    if (name && name.length <= 60) return name;
  }
  return "Your DigitalMate profile";
}

const LAST_IMPORT_KEY = "portmemo.dm.last-import.v1";

export function setLastImportId(id: string): void {
  try {
    window.localStorage.setItem(LAST_IMPORT_KEY, id);
  } catch {
    // ignore storage errors
  }
}

export function getLastImportId(): string | null {
  try {
    return window.localStorage.getItem(LAST_IMPORT_KEY);
  } catch {
    return null;
  }
}
