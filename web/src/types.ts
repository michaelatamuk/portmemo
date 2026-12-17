export type AssistantKey =
  | "chatgpt" | "openai-dots" | "claude" | "claude-duet" | "gemini" | "gemini-minis" | "meta-muse" | "copilot"
  | "grok" | "grok-bot" | "perplexity" | "mistral"
  | "kimi" | "doubao" | "qwen" | "deepseek" | "yuanbao" | "wenxin"
  | "zhipu" | "xinghuo" | "xiaoyi" | "minimax" | "generic";

export type DestinationKey = "claude" | "chatgpt" | "gemini" | "meta-muse" | "copilot" | "digitalmate" | "jiuwenswarm" | "generic";
export type Sensitivity = "normal" | "sensitive" | "private";
export type PackType = "work" | "personal";

export interface PromptKit {
  key: string;
  label: string;
  assistant: string;
  description: string;
  filename: string;
  text: string;
}

export interface Candidate {
  key: string;
  section: string;
  section_known: boolean;
  kind: string;
  subject: string;
  statement: string;
  details: string;
  tags: string[];
  scope: string;
  sensitivity: Sensitivity;
  sensitivity_reason: string;
  inferred: boolean;
  needs_review: boolean;
  default_checked: boolean;
  confidence: number;
  evidence: string;
  validation_errors: string[];
  secret_findings: string[];
}

export interface ParseWarning {
  code: string;
  message: string;
  section?: string | null;
}

export interface ParseResult {
  candidates: Candidate[];
  warnings: ParseWarning[];
  sanitized_markdown: string;
  secret_counts: Record<string, number>;
  sections: { name: string; known: boolean; bullets: number; inferred: number; candidates: number }[];
  stats: { bullets: number; default_checked: number; needs_review: number; inferred: number; secrets_redacted: number };
  connector?: string | null;
}

export interface MemoryItem {
  id: string;
  kind: string;
  subject: string;
  statement: string;
  details: string;
  tags: string[];
  scope: string;
  sensitivity: Sensitivity;
  status: string;
  source: string;
  evidence: string;
  confidence: number;
  created: string;
  updated: string;
  last_confirmed: string;
  section: string | null;
}

export interface SavedPack {
  id: string;
  destination: DestinationKey;
  purpose: string;
  pack_type: PackType;
  budget_mode: "tokens" | "characters";
  budget_value: number;
  allow_sensitive: boolean;
  allow_private: boolean;
  selected_record_ids: string[];
  auto_record_ids: string[];
  manual_record_ids: string[];
  excluded_ids: string[];
  content: string;
  content_hash: string;
  estimated_tokens: number;
  character_count: number;
  generated_at: string;
  source: string;
}

export interface TokenInfo {
  id: string;
  label: string;
  prefix: string;
  transfer_id: string;
  transfer_title?: string | null;
  allow_sensitive: boolean;
  created_at: string;
  last_used_at: string | null;
  revoked_at: string | null;
  active: boolean;
}

export interface TransferSummary {
  id: string;
  title: string;
  source_assistant: string;
  status: string;
  created_at: string;
  updated_at: string;
  built_at: string | null;
  item_count: number;
  pack_count: number;
  private_items: number;
  sensitive_items: number;
  demo: boolean;
  latest_handoff: {
    id: string;
    destination: string;
    purpose: string;
    pack_type: string;
    estimated_tokens: number;
    generated_at: string;
    selected_count: number;
  } | null;
}

export interface TransferDetail {
  id: string;
  title: string;
  source_assistant: string;
  raw_markdown: string;
  status: string;
  items: MemoryItem[];
  packs: SavedPack[];
  created_at: string;
  updated_at: string;
  built_at: string | null;
  demo: boolean;
  tokens?: TokenInfo[];
  sections?: { name: string; known: boolean; bullets: number; inferred: number; candidates: number }[];
}

export interface EligibilityExcluded {
  id: string;
  decision: string;
  reason: string;
  detail: string;
}

export interface PackPreview {
  content: string;
  estimated_tokens: number;
  character_count: number;
  budget_mode: "tokens" | "characters";
  budget_value: number;
  auto_record_ids: string[];
  manual_record_ids: string[];
  included_record_ids: string[];
  skipped_for_budget: string[];
  excluded: EligibilityExcluded[];
  denied_counts: Record<string, number>;
  private_included: string[];
  allow_sensitive: boolean;
  allow_private: boolean;
  generated_at: string;
  destination: DestinationKey;
  destination_label: string;
  purpose: string;
  pack_type: PackType;
  confirmation_nonce: string | null;
  manual_only: { id: string; reason: string; detail: string }[];
}

export interface PackRequest {
  destination: DestinationKey;
  purpose: string;
  pack_type: PackType;
  budget_mode: "tokens" | "characters";
  budget_value: number;
  include_ids: string[];
  exclude_ids: string[];
  allow_sensitive: boolean;
  allow_private: boolean;
  private_confirmation?: string | null;
}

export interface AuditEvent {
  seq: number;
  at: string;
  type: string;
  actor: string;
  data: Record<string, unknown>;
  prev_hash: string;
  hash: string;
}

export interface Status {
  app: string;
  version: string;
  initialized: boolean;
  demo: boolean;
  home: string;
  local_only: boolean;
  api_auth_required: boolean;
  mcp_url: string;
  metrics: {
    demo: boolean;
    transfers_in_vault: number;
    items_in_vault: number;
    transfers: number;
    handoffs_generated: number;
    saved_handoffs_in_vault: number;
    active_mcp_tokens: number;
    time_to_first_transfer_seconds: number | null;
    time_to_first_handoff_seconds: number | null;
  };
  warnings: { path: string; error: string }[];
  privacy: Record<string, unknown>;
}

export interface ConnectionsInfo {
  mcp_path: string;
  mcp_url: string;
  stdio_command: string;
  tools: { name: string; description: string }[];
  note: string;
}

export interface AISettingsView {
  schema_version: number;
  ai: { enabled: boolean; base_url: string; model: string; api_key_configured: boolean; api_key_source: string | null };
  note: string;
}

export interface DigitalMateMemoryItem {
  id: string;
  subject: string;
  statement: string;
  kind: string;
  scope: string;
  sensitivity: Sensitivity;
  source: string;
  inferred: boolean;
}

export interface DigitalMateMemorySection {
  title: string;
  body: string;
  evidence: string;
  item_ids: string[];
  items: DigitalMateMemoryItem[];
}

export interface DigitalMateMemory {
  transfer_id: string;
  title: string;
  source_assistant: string;
  source_label: string;
  created_at: string;
  profile: {
    name: string;
    headline: string;
    summary: string;
    tags: string[];
    mbti: string;
    sections: { title: string; body: string; evidence?: string }[];
  };
  sections: DigitalMateMemorySection[];
  stats: { items: number; sections: number; private: number; sensitive: number };
}

export interface HandoffRequestState {
  destination: DestinationKey;
  purpose: string;
  pack_type: PackType;
  budget_mode: "tokens" | "characters";
  budget_value: number;
  include_ids: string[];
  exclude_ids: string[];
  allow_sensitive: boolean;
  allow_private: boolean;
}
