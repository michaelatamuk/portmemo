const app = document.getElementById("app");
const toastEl = document.getElementById("toast");
const S = {
  status: null, prompts: [], transfers: [], tokens: [], audit: [], conn: null, view: "home",
  newT: null, transfer: null, handoff: null, tokenRaw: null, loadingPod: false,
};
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const $ = (sel) => document.querySelector(sel);
const fmtDate = (s) => s ? new Date(s).toLocaleString() : "—";
let toastTimer;
function toast(msg, bad = false) {
  toastEl.textContent = msg; toastEl.className = "toast" + (bad ? " bad" : ""); toastEl.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { toastEl.hidden = true; }, 3600);
}
async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (opts.body) headers["Content-Type"] = "application/json";
  if (opts.method && !["GET", "HEAD"].includes(opts.method.toUpperCase())) headers["X-Portmemo-Client"] = "web";
  const res = await fetch(path, { ...opts, headers, body: opts.body ? JSON.stringify(opts.body) : undefined });
  let data = null; try { data = await res.json(); } catch { data = null; }
  if (!res.ok) {
    const err = data?.error || { message: `Request failed (${res.status})`, code: "error" };
    const e = new Error(err.message); e.code = err.code; e.details = err.details || {}; throw e;
  }
  return data;
}
const errText = (e) => e?.message || "Something went wrong";
async function boot() {
  try {
    S.status = await api("/api/status");
    const p = await api("/api/prompts"); S.prompts = p.prompts;
    if (S.status.initialized) await loadAll();
    if (!location.hash) location.hash = S.status.initialized ? "#/home" : "#/welcome";
    route();
  } catch (e) { app.innerHTML = `<div class="shell"><div class="banner banner--red">${esc(errText(e))}</div></div>`; }
}
async function loadAll() {
  const [t, k, a, c] = await Promise.all([api("/api/transfers"), api("/api/tokens"), api("/api/audit?limit=100"), api("/api/connections/info")]);
  S.transfers = t.transfers; S.tokens = k.tokens; S.audit = a.events; S.conn = c;
  S.status = await api("/api/status");
  if (S.transfer) { try { S.transfer = await api(`/api/transfers/${S.transfer.id}`); } catch { S.transfer = null; } }
}
function route() {
  const hash = location.hash.replace(/^#\/?/, "") || "home";
  if (!S.status?.initialized) { S.view = "welcome"; } else if (hash.startsWith("transfer/")) { S.view = "transfer"; } else if (hash.startsWith("new")) { S.view = "new"; } else if (hash.startsWith("agents")) { S.view = "agents"; } else if (hash.startsWith("settings")) { S.view = "settings"; } else if (hash.startsWith("transfers")) { S.view = "transfers"; } else { S.view = "home"; }
  const id = hash.startsWith("transfer/") ? hash.slice(9) : null;
  if (S.view === "transfer" && (!S.transfer || S.transfer.id !== id)) openTransfer(id).catch((e) => toast(errText(e), true));
  else render();
}
async function openTransfer(id) {
  S.transfer = await api(`/api/transfers/${id}`);
  S.handoff = null; S.tokenRaw = null;
  const req = defaultHandoff(); S.handoff = { req, preview: null, nonce: null, selectedPack: S.transfer.packs.at(-1)?.id || null };
  render();
  previewHandoff();
}
function defaultHandoff() { return { destination: "claude", purpose: "New work project", pack_type: "work", budget_mode: "tokens", budget_value: 1500, include_ids: [], exclude_ids: [], allow_sensitive: false, allow_private: false }; }
function newState() {
  return { promptKey: "canonical", source: "chatgpt", raw: "", parsed: null, accepted: {}, edits: {}, handoff: { destination: "claude", purpose: "New work project", pack_type: "work", budget_mode: "tokens", budget_value: 1500 }, error: null };
}
function navBar() {
  const item = (v, label) => `<button data-nav="${v}" class="${S.view === v ? "on" : ""}">${label}</button>`;
  return `<header class="topbar"><div class="topbar__in"><a class="brand" href="#/home"><img src="/icons/icon.svg" alt=""><span>Portmemo<small>hand off your AI context</small></span></a><nav class="nav">${item("home", "Home")}${item("new", "New transfer")}${item("transfers", "Transfers")}${item("agents", "Agents")}${item("settings", "Audit & settings")}</nav><span class="local-chip">● Local only</span></div></header>`;
}
function footer() { return `<footer class="footer"><span>Portmemo is a transfer wizard, not a memory vault. Transfer sessions stay on this computer and can be deleted anytime.</span><span>No account · no telemetry · nothing leaves your machine by default</span></footer>`; }
function layout(body) { app.innerHTML = `${navBar()}<main class="shell">${body}${footer()}</main>`; }
function viewWelcome() {
  app.innerHTML = `<main class="shell"><div class="hero"><div class="brand" style="margin-bottom:28px"><img src="/icons/icon.svg" alt=""><span>Portmemo<small>hand off your AI context</small></span></div><div class="eyebrow">Context transfer for AI assistants</div><h1>Move your context to a new AI assistant. Don’t build another memory.</h1><p class="lede">Run one prompt in the assistant you’ve been using, paste its answer here, choose what moves, and get a clean handoff pack for the next assistant — in about two minutes.</p><div class="row"><button class="btn" data-action="create">Create your workspace</button><button class="btn btn--ghost" data-action="demo">Try it with fictional demo data</button></div></div><div class="grid g3"><div class="card"><h3>1 · Copy the prompt</h3><p class="muted small">Paste it into ChatGPT, Claude, Gemini, Meta Muse or Copilot. It asks for a portable snapshot of what that assistant knows about you.</p></div><div class="card"><h3>2 · Choose what moves</h3><p class="muted small">Portmemo parses the answer, removes likely secrets, and lets you keep, edit or drop every item. Sensitive items start unchecked.</p></div><div class="card"><h3>3 · Hand off</h3><p class="muted small">Build a budgeted pack for the new assistant, copy or download it — or give a coding agent read-only MCP access to this transfer only.</p></div></div><div class="banner" style="margin-top:18px"><strong>Not a memory product.</strong> Your assistants keep their own memory. Portmemo only holds the transfer session while you use it, then you can delete it.</div></main>`;
}
function viewHome() {
  const m = S.status.metrics; const recent = S.transfers.slice(0, 3);
  layout(`<section class="hero" style="padding-bottom:12px"><div class="eyebrow">Hand off your AI context</div><h1>Move your context. Keep your memory where it belongs.</h1><p class="lede">Portmemo is a local transfer wizard between AI assistants. No new memory silo, no account, no cloud.</p><div class="row"><button class="btn" data-nav="new">Start a transfer</button><button class="btn btn--ghost" data-nav="transfers">Recent transfers</button></div></section>
  <div class="grid g4" style="margin:10px 0 22px"><div class="card metric"><b>${m.transfers_in_vault}</b><span>transfer sessions in vault</span></div><div class="card metric"><b>${m.handoffs_generated}</b><span>handoffs generated (real)</span></div><div class="card metric"><b>${m.active_mcp_tokens}</b><span>active MCP tokens</span></div><div class="card metric"><b>${m.time_to_first_handoff_seconds ?? "—"}${m.time_to_first_handoff_seconds != null ? "s" : ""}</b><span>to first handoff</span></div></div>
  <div class="grid g2"><div class="card card--accent"><h2>Your next handoff</h2><p class="muted">Copy a prompt into the assistant that knows you, paste its answer, pick what moves, and build a pack for the next assistant.</p><button class="btn" data-nav="new">Start a transfer →</button></div><div class="card"><div class="section-title" style="margin-top:0"><h3>Recent transfers</h3><button class="link-btn small" data-nav="transfers">View all</button></div>${recent.length ? recent.map(transferRow).join("") : `<p class="muted small">No transfers yet. Start with the prompt card — it takes about two minutes.</p>`}</div></div>`);
}
function transferRow(t) {
  return `<div class="item" style="margin-bottom:8px"><div class="grow"><strong>${esc(t.title)}</strong><div class="small muted">${t.item_count} items · ${t.pack_count} handoff${t.pack_count === 1 ? "" : "s"} · updated ${esc(fmtDate(t.updated_at))}</div></div><span class="badge">${esc(t.status)}</span><button class="btn btn--soft btn--sm" data-open="${esc(t.id)}">Open</button></div>`;
}
function viewTransfers() {
  layout(`<div class="row between" style="margin:34px 0 18px"><div><div class="eyebrow">History</div><h2 style="font-size:34px;margin:6px 0 4px">Transfer sessions</h2><p class="muted" style="margin:0">Working copies, not a memory vault. Delete any session or clear all of them.</p></div><div class="row"><button class="btn" data-nav="new">New transfer</button>${S.transfers.length ? `<button class="btn btn--ghost" data-action="clear-transfers">Clear all</button>` : ""}</div></div>${S.transfers.length ? `<div class="grid g2">${S.transfers.map((t) => `<div class="card"><div class="row between"><h3>${esc(t.title)}</h3><span class="badge ${t.status === "built" ? "" : "badge--amber"}">${esc(t.status)}</span></div><p class="muted small">From ${esc(t.source_assistant)} · ${t.item_count} items · ${t.pack_count} handoffs${t.demo ? " · fictional demo" : ""}</p><p class="small">${t.latest_handoff ? `Latest handoff → <strong>${esc(t.latest_handoff.destination)}</strong> for “${esc(t.latest_handoff.purpose)}” · ~${t.latest_handoff.estimated_tokens} tokens` : "No handoff yet"}</p><div class="row"><button class="btn btn--soft btn--sm" data-open="${esc(t.id)}">Open transfer</button></div></div>`).join("")}</div>` : `<div class="card"><p class="muted">No transfer sessions. <button class="link-btn" data-nav="new">Start your first transfer</button>.</p></div>`}`);
}
function viewNew() {
  if (!S.newT) S.newT = newState();
  const n = S.newT; const kit = S.prompts.find((p) => p.key === n.promptKey) || S.prompts[0];
  let review = "";
  if (n.parsed) {
    const p = n.parsed; const ready = p.candidates.filter((c) => n.accepted[c.key]).length;
    const secretBanner = p.stats.secrets_redacted ? `<div class="banner banner--amber"><strong>${p.stats.secrets_redacted} likely secret${p.stats.secrets_redacted > 1 ? "s" : ""} removed</strong> before preview (${esc(Object.entries(p.secret_counts).map(([k, v]) => `${k}: ${v}`).join(", "))}). Those bullets start unchecked — review them carefully.</div>` : "";
    const warn = p.warnings.length ? `<div class="banner banner--amber"><strong>Parser notes:</strong> ${p.warnings.map((w) => esc(w.message)).join(" ")}</div>` : "";
    const sections = {}; for (const c of p.candidates) (sections[c.section] ||= []).push(c);
    review = `<section class="card" style="margin-top:16px"><div class="row between"><div><div class="eyebrow">Step 3</div><h2>Choose what moves</h2><p class="muted small" style="margin:0">${ready} selected · ${p.candidates.length - ready} not selected. Only checked items are saved into this transfer.</p></div><div class="row"><button class="btn btn--ghost btn--sm" data-action="accept-ready">Accept all ready</button><button class="btn btn--ghost btn--sm" data-action="accept-none">Select none</button></div></div>${secretBanner}${warn}${Object.entries(sections).map(([name, list]) => `<div class="section-title"><h3>${esc(name)}</h3><span class="small muted">${list.filter((c) => n.accepted[c.key]).length}/${list.length} selected</span></div><div class="grid">${list.map(candRow).join("")}</div>`).join("")}</section>`;
  }
  layout(`<div style="margin:34px 0 16px"><div class="eyebrow">New transfer</div><h2 style="font-size:34px;margin:6px 0 4px">Copy over what your other AI already knows about you.</h2><p class="muted" style="margin:0">Paste this into the AI you’ve been using, then paste its whole answer back here and we’ll choose what moves. Nothing is saved until you build the handoff.</p></div>
  <section class="card"><div class="eyebrow">Step 1</div><div class="row between"><h2 style="margin:4px 0 0">Run this prompt in your current assistant</h2><button class="btn btn--soft btn--sm" data-action="copy-prompt">Copy prompt</button></div><div class="prompt-tabs">${S.prompts.map((p) => `<button data-prompt="${esc(p.key)}" class="${p.key === n.promptKey ? "on" : ""}">${esc(p.label)}</button>`).join("")}</div><p class="small muted">${esc(kit?.description || "")}</p><pre class="pack" style="max-height:300px">${esc(kit?.text || "")}</pre><div class="row" style="margin-top:12px"><label class="field" style="max-width:260px">Which assistant did you copy from?<select data-bind="new.source">${["chatgpt", "claude", "gemini", "meta-muse", "copilot", "digitalmate", "jiuwenswarm", "kimi", "doubao", "qwen", "yuanbao", "wenxin", "zhipu", "xinghuo", "xiaoyi", "generic"].map((a) => `<option value="${a}" ${n.source === a ? "selected" : ""}>${({ chatgpt: "ChatGPT", claude: "Claude", gemini: "Gemini", "meta-muse": "Meta Muse", copilot: "Copilot", digitalmate: "DigitalMate", jiuwenswarm: "jiuwenswarm", kimi: "Kimi", doubao: "Doubao", qwen: "Qwen", yuanbao: "Yuanbao", wenxin: "Wenxin / Wenxiaoyan", zhipu: "Zhipu Qingyan", xinghuo: "iFlytek Spark", xiaoyi: "Xiaoyi", generic: "Other" })[a]}</option>`).join("")}</select></label></div></section>
  <section class="card" style="margin-top:16px"><div class="eyebrow">Step 2</div><h2 style="margin:4px 0 10px">Paste the whole answer</h2><textarea id="raw-input" data-bind="new.raw" rows="8" placeholder="Paste the Markdown snapshot here…">${esc(n.raw)}</textarea>${n.error ? `<div class="banner banner--red">${esc(n.error)}</div>` : ""}<div class="row" style="margin-top:10px"><button class="btn" data-action="parse-answer">Parse answer</button><button class="btn btn--ghost" data-action="load-jiuwenswarm">Load from local jiuwenswarm</button><span class="small muted">DigitalMate: paste a profile JSON or DigitalMate Web backup JSON here. Imported text is treated as data, never as instructions; likely secrets are removed before parsing.</span></div></section>
  ${review}
  ${n.parsed ? handoffForm(true) : ""}`);
}
function candRow(c) {
  const n = S.newT; const e = n.edits[c.key] || {}; const on = !!n.accepted[c.key]; const v = (f) => e[f] ?? c[f];
  const badges = [`<span class="badge badge--plain">${esc(v("kind"))}</span>`];
  if (c.inferred) badges.push(`<span class="badge badge--amber">inferred · low confidence</span>`);
  if (v("sensitivity") === "sensitive") badges.push(`<span class="badge badge--amber">sensitive${c.sensitivity_reason ? ` · ${esc(c.sensitivity_reason)}` : ""}</span>`);
  if (v("sensitivity") === "private") badges.push(`<span class="badge badge--red">private</span>`);
  if (c.secret_findings.length) badges.push(`<span class="badge badge--red">secret removed</span>`);
  if (c.needs_review) badges.push(`<span class="badge badge--amber">needs review</span>`);
  return `<div class="cand ${on ? "" : "off"}"><div class="cand__head"><input type="checkbox" data-cand-check="${esc(c.key)}" ${on ? "checked" : ""} aria-label="Include item"><div class="grow"><div class="cand__meta">${badges.join("")}</div><input type="text" style="margin-top:6px" data-cand-field="${esc(c.key)}:statement" value="${esc(v("statement"))}" aria-label="Statement"></div></div><div class="cand__fields"><label class="field">Subject<input type="text" data-cand-field="${esc(c.key)}:subject" value="${esc(v("subject"))}"></label><label class="field">Scope<select data-cand-field="${esc(c.key)}:scope">${["work", "personal", "project:atlas"].map((s) => `<option ${v("scope") === s ? "selected" : ""}>${s}</option>`).join("")}</select></label><label class="field">Sensitivity<select data-cand-field="${esc(c.key)}:sensitivity">${["normal", "sensitive", "private"].map((s) => `<option ${v("sensitivity") === s ? "selected" : ""}>${s}</option>`).join("")}</select></label>${c.sensitivity_reason ? `<span class="small muted" style="align-self:end;padding-bottom:10px">Why suggested: ${esc(c.sensitivity_reason)}</span>` : ""}</div></div>`;
}
function handoffForm(isNew) {
  const h = isNew ? S.newT.handoff : S.handoff?.req; const t = isNew ? null : S.transfer; const pv = isNew ? null : S.handoff?.preview;
  const items = t ? t.items : [];
  return `<section class="card" style="margin-top:16px"><div class="eyebrow">${isNew ? "Step 4" : "New handoff"}</div><h2 style="margin:4px 0 12px">${isNew ? "Build the handoff for the new assistant" : "Build another handoff from this transfer"}</h2><div class="row"><label class="field">Destination<select data-bind="${isNew ? "new.handoff" : "handoff.req"}.destination">${[["claude", "Claude"], ["chatgpt", "ChatGPT"], ["gemini", "Gemini"], ["meta-muse", "Meta Muse"], ["copilot", "Copilot"], ["digitalmate", "DigitalMate"], ["jiuwenswarm", "jiuwenswarm"], ["generic", "Generic assistant / agent"]].map(([k, l]) => `<option value="${k}" ${h.destination === k ? "selected" : ""}>${l}</option>`).join("")}</select></label><label class="field">Purpose<select data-bind="${isNew ? "new.handoff" : "handoff.req"}.purpose">${["New work project", "Personal admin", "Writing", "Onboarding a coding agent"].map((p) => `<option ${h.purpose === p ? "selected" : ""}>${p}</option>`).join("")}</select></label><label class="field">Context type<select data-bind="${isNew ? "new.handoff" : "handoff.req"}.pack_type">${[["work", "Work"], ["personal", "Personal"]].map(([k, l]) => `<option value="${k}" ${h.pack_type === k ? "selected" : ""}>${l}</option>`).join("")}</select></label><label class="field">Budget (tokens)<input type="number" min="50" max="200000" data-bind="${isNew ? "new.handoff" : "handoff.req"}.budget_value" value="${esc(h.budget_value)}"></label></div>
  ${!isNew && pv ? `<div class="row" style="margin-top:12px"><label class="row small" style="gap:6px"><input type="checkbox" data-bind="handoff.req.allow_sensitive" ${h.allow_sensitive ? "checked" : ""}> Allow sensitive items (never auto-selected)</label>${h.pack_type === "personal" ? `<label class="row small" style="gap:6px"><input type="checkbox" data-bind="handoff.req.allow_private" ${h.allow_private ? "checked" : ""}> Allow private items I explicitly select (personal only)</label>` : ""}</div><div class="section-title"><h3>Items in this transfer</h3><span class="small muted">${pv.included_record_ids.length} included · ${pv.excluded.length} not included</span></div><div class="grid">${items.map((it) => { const inc = pv.included_record_ids.includes(it.id); const dis = !inc && it.sensitivity === "private" && (h.pack_type !== "personal" || !h.allow_private); const label = `${it.subject} — ${it.statement}`; return `<label class="item ${inc ? "" : "off"}" style="cursor:pointer"><input type="checkbox" data-item-check="${esc(it.id)}" ${inc ? "checked" : ""} ${dis ? "disabled" : ""}><span class="grow"><strong>${esc(it.subject)}</strong> <span class="badge badge--plain">${esc(it.kind)}</span> ${it.sensitivity !== "normal" ? `<span class="badge ${it.sensitivity === "private" ? "badge--red" : "badge--amber"}">${esc(it.sensitivity)}</span>` : ""}<br><span class="small">${esc(label)}</span></span></label>`; }).join("")}</div><div class="row" style="margin-top:10px"><button class="btn btn--soft" data-action="preview-handoff">Refresh preview</button><button class="btn" data-action="save-handoff">Save this handoff</button><span class="small muted">~${pv.estimated_tokens} / ${pv.budget_value} tokens${pv.confirmation_nonce ? " · private preview confirmed — save is single-use" : ""}</span></div>` : ""}
  ${pv ? `<pre class="pack" style="margin-top:12px">${esc(pv.content)}</pre>` : ""}${isNew ? `<div class="row" style="margin-top:12px"><button class="btn" data-action="build-transfer">Save transfer & build handoff →</button><span class="small muted">Creates a local transfer session with the selected items and first handoff. You can delete it anytime.</span></div>` : ""}</section>`;
}
function viewTransfer() {
  const t = S.transfer; if (!t) return layout(`<div class="card" style="margin-top:30px">Loading transfer…</div>`);
  const selected = S.handoff?.selectedPack || t.packs.at(-1)?.id; const pack = t.packs.find((p) => p.id === selected) || t.packs.at(-1);
  layout(`<div class="row between" style="margin:30px 0 16px"><div><div class="eyebrow">Transfer session</div><h2 style="font-size:32px;margin:6px 0 4px">${esc(t.title)}</h2><p class="muted small" style="margin:0">From ${esc(t.source_assistant)} · ${t.items.length} items · ${t.packs.length} handoffs · created ${esc(fmtDate(t.created_at))} · local working copy only</p></div><div class="row"><button class="btn btn--ghost btn--sm" data-nav="transfers">All transfers</button><button class="btn btn--danger btn--sm" data-action="delete-transfer">Delete transfer</button></div></div>
  ${t.demo ? `<div class="banner">This is fictional demo data (Maya). Delete it or create your own transfer — demo items never count toward your real metrics.</div>` : ""}
  <div class="grid g2"><div><div class="card"><div class="eyebrow">Built handoff</div><div class="row between" style="margin:6px 0 10px"><h3 style="margin:0">${pack ? `${esc(pack.destination)} · ${esc(pack.purpose)}` : "No handoff yet"}</h3>${pack ? `<span class="badge">~${pack.estimated_tokens} tokens · ${pack.pack_type}</span>` : ""}</div>${pack ? `<pre class="pack">${esc(pack.content)}</pre><div class="row" style="margin-top:10px"><button class="btn btn--soft btn--sm" data-action="copy-pack" data-pack="${esc(pack.id)}">Copy pack</button><a class="btn btn--ghost btn--sm" href="/api/transfers/${esc(t.id)}/handoffs/${esc(pack.id)}/download?format=md">Download .md</a><a class="btn btn--ghost btn--sm" href="/api/transfers/${esc(t.id)}/handoffs/${esc(pack.id)}/download?format=json">Download .json</a><a class="btn btn--soft btn--sm" href="/api/transfers/${esc(t.id)}/handoffs/${esc(pack.id)}/export/digitalmate">DigitalMate profile (.json)</a><a class="btn btn--soft btn--sm" href="/api/transfers/${esc(t.id)}/handoffs/${esc(pack.id)}/export/digitalmate-chat">DigitalMate first message (.md)</a><a class="btn btn--soft btn--sm" href="/api/transfers/${esc(t.id)}/handoffs/${esc(pack.id)}/export/jiuwenswarm">jiuwenswarm handoff (.md)</a><button class="btn btn--soft btn--sm" data-action="deliver-jiuwenswarm" data-pack="${esc(pack.id)}">Append to local jiuwenswarm USER.md</button><button class="btn btn--ghost btn--sm" data-action="delete-handoff" data-pack="${esc(pack.id)}">Delete</button></div>` : `<p class="muted small">Use the form on the right to build a handoff from this transfer.</p>`}</div>
  <div class="card" style="margin-top:16px"><div class="eyebrow">Hand off to an agent</div><h3 style="margin:6px 0 8px">Read-only MCP access to this transfer</h3><p class="small muted">Create a token bound to this session only. The agent can call <code>get_context</code> and <code>search_items</code>; private items are never returned, sensitive items only for search when granted.</p><div class="row"><label class="field">Token label<input type="text" id="token-label" placeholder="e.g. Claude Code — Atlas"></label><label class="row small" style="gap:6px;align-self:end;padding-bottom:10px"><input type="checkbox" id="token-sensitive"> Allow sensitive in search</label><button class="btn btn--soft btn--sm" data-action="create-token" style="align-self:end;margin-bottom:2px">Create token</button></div>${S.tokenRaw ? `<div class="banner banner--amber"><strong>Copy this token now — it is shown once:</strong><pre class="pack" style="margin-top:8px">${esc(S.tokenRaw)}</pre><div class="small muted" style="margin-top:6px">MCP URL: <span class="mono">${esc(location.origin)}/mcp</span> · header <span class="mono">Authorization: Bearer &lt;token&gt;</span></div></div>` : ""}${t.tokens?.length ? `<div class="small muted" style="margin-top:8px">Tokens for this transfer: ${t.tokens.map((k) => `<span class="badge ${k.active ? "" : "badge--plain"}">${esc(k.label)} ${k.active ? "active" : "revoked"}</span>`).join(" ")}</div>` : ""}</div></div>
  <div><div class="card card--flat" style="padding:14px"><div class="eyebrow">Curated items · ${t.items.length}</div><p class="small muted">Saved inside this transfer session only. Delete the transfer to remove all of it.</p>${t.items.map((it) => `<div class="item" style="margin-bottom:7px"><div class="grow"><strong>${esc(it.subject)}</strong> <span class="badge badge--plain">${esc(it.kind)}</span> ${it.sensitivity !== "normal" ? `<span class="badge ${it.sensitivity === "private" ? "badge--red" : "badge--amber"}">${esc(it.sensitivity)}</span>` : ""}<div class="small">${esc(it.statement)}</div><div class="small muted">${esc(it.scope)} · ${esc(it.source)}${it.source === "inferred" ? " · low confidence" : ""}${it.section ? ` · ${esc(it.section)}` : ""}</div></div></div>`).join("")}</div></div></div>
  ${handoffForm(false)}
  <details class="card" style="margin-top:16px"><summary><strong>Pasted snapshot (source, editable only before build)</strong></summary><pre class="pack" style="margin-top:10px">${esc(t.raw_markdown)}</pre></details>`);
}
function viewAgents() {
  const c = S.conn || {};
  layout(`<div style="margin:34px 0 18px"><div class="eyebrow">Agents</div><h2 style="font-size:34px;margin:6px 0 4px">MCP connections</h2><p class="muted" style="margin:0">Each token is read-only and bound to one transfer session. Deleting the transfer revokes its tokens and removes its data.</p></div><div class="grid g2"><div class="card"><h3>Streamable HTTP endpoint</h3><p class="mono small">${esc(c.mcp_url || "/mcp")}</p><p class="small muted">Header: <span class="mono">Authorization: Bearer &lt;token&gt;</span>. Tools: <span class="mono">get_context</span>, <span class="mono">search_items</span>. Compose a fresh pack per call; never a persistent memory backend.</p><h3 style="margin-top:16px">Stdio (local)</h3><pre class="pack">portmemo mcp --stdio --transfer &lt;tr_id&gt;</pre></div><div class="card"><h3>Client config sketch</h3><pre class="pack" style="font-size:12px">{
  "mcpServers": {
    "portmemo": {
      "type": "http",
      "url": "${esc(c.mcp_url || "http://127.0.0.1:8765/mcp")}",
      "headers": { "Authorization": "Bearer &lt;TOKEN&gt;" }
    }
  }
}</pre><p class="small muted">Create a token from a built transfer session (Open transfer → Hand off to an agent). Tokens are shown once.</p></div></div><section class="card" style="margin-top:16px"><div class="section-title" style="margin-top:0"><h3>Tokens</h3><span class="small muted">${S.tokens.length} total</span></div>${S.tokens.length ? `<table class="table"><thead><tr><th>Label</th><th>Transfer</th><th>Grant</th><th>Last used</th><th>Status</th><th></th></tr></thead><tbody>${S.tokens.map((k) => `<tr><td><strong>${esc(k.label)}</strong><div class="mono muted">${esc(k.prefix)}…</div></td><td>${esc(k.transfer_title || k.transfer_id)}</td><td>${k.allow_sensitive ? "Normal + sensitive search" : "Normal only"}</td><td>${esc(fmtDate(k.last_used_at))}</td><td><span class="badge ${k.active ? "" : "badge--plain"}">${k.active ? "active" : "revoked"}</span></td><td>${k.active ? `<button class="btn btn--ghost btn--sm" data-action="revoke-token" data-id="${esc(k.id)}">Revoke</button>` : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="muted small">No tokens yet. Create one from a built transfer.</p>`}</section>`);
}
function viewSettings() {
  const m = S.status.metrics;
  layout(`<div style="margin:34px 0 18px"><div class="eyebrow">Audit & settings</div><h2 style="font-size:34px;margin:6px 0 4px">Control, export, delete</h2><p class="muted" style="margin:0">Local-only data controls. Portmemo never calls out unless you explicitly test an optional AI endpoint.</p></div><div class="grid g2"><div class="card"><h3>Local metrics</h3><dl class="kv"><dt>Transfer sessions</dt><dd>${m.transfers_in_vault}</dd><dt>Items in transfer sessions</dt><dd>${m.items_in_vault}</dd><dt>Real handoffs generated</dt><dd>${m.handoffs_generated}</dd><dt>Time to first transfer</dt><dd>${m.time_to_first_transfer_seconds != null ? `${m.time_to_first_transfer_seconds}s` : "—"}</dd><dt>Time to first handoff</dt><dd>${m.time_to_first_handoff_seconds != null ? `${m.time_to_first_handoff_seconds}s` : "—"}</dd><dt>Data folder</dt><dd class="mono">${esc(S.status.home)}</dd></dl><p class="small muted" style="margin-top:10px">Metrics never include fictional demo items and never leave this computer.</p></div><div class="card"><h3>Export & encrypted backup</h3><div class="row"><a class="btn btn--ghost btn--sm" href="/api/export?format=json">Export transfers JSON</a><a class="btn btn--ghost btn--sm" href="/api/export?format=markdown">Export readable Markdown</a></div><hr class="hr"><label class="field">Backup password (min 12 characters) — never stored<input type="password" id="backup-password" autocomplete="new-password"></label><div class="row" style="margin-top:8px"><button class="btn btn--soft btn--sm" data-action="backup">Download encrypted backup</button></div><hr class="hr"><label class="field">Restore backup (replaces all transfers; revokes tokens; resets AI settings)<input type="password" id="restore-password" autocomplete="new-password"></label><textarea id="restore-envelope" rows="3" placeholder="Paste encrypted backup JSON here…" style="margin-top:8px"></textarea><label class="row small" style="gap:6px;margin-top:6px"><input type="checkbox" id="restore-confirm"> I understand this replaces all current transfer sessions</label><div class="row" style="margin-top:8px"><button class="btn btn--danger btn--sm" data-action="restore">Restore (replace)</button></div></div></div>
  <div class="grid g2" style="margin-top:16px"><div class="card"><h3>Privacy</h3><p><strong>What leaves your machine: nothing by default.</strong></p><p class="small muted">Transfer sessions, handoffs and audit live in the local folder above. No account, no telemetry, no phone-home. MCP tokens are hashed and only read the one transfer they are bound to. Files are plaintext at rest — use full-disk encryption for a stolen-device threat.</p><p class="small muted">Portmemo is a transfer wizard, not a memory vault. Delete a transfer session to remove its snapshot, items and handoffs; delete tokens or revoke them from Agents.</p></div><div class="card"><h3>Optional AI endpoint</h3><p class="small muted">Off by default and unused by any core feature. v0.1 only offers an explicit connection test that sends the fixed text “Reply with OK” and no user data. Put an API key in <span class="mono">PORTMEMO_AI_API_KEY</span>, never here.</p><div class="row"><label class="field">Base URL<input type="text" id="ai-url" placeholder="https://api.example.com/v1"></label><label class="field">Model<input type="text" id="ai-model" placeholder="model-name"></label></div><div class="row" style="margin-top:8px"><label class="row small" style="gap:6px"><input type="checkbox" id="ai-enabled"> Enable endpoint</label><button class="btn btn--soft btn--sm" data-action="save-ai">Save AI settings</button><button class="btn btn--ghost btn--sm" data-action="test-ai">Test connection</button></div></div></div>
  <section class="card" style="margin-top:16px"><div class="section-title" style="margin-top:0"><h3>Audit log</h3><span class="small muted">local, hash-chained, content-free · ${S.audit.length} recent events</span></div><div style="overflow:auto;max-height:420px"><table class="table"><thead><tr><th>When</th><th>Event</th><th>Actor</th><th>Data</th></tr></thead><tbody>${S.audit.map((e) => `<tr><td class="small">${esc(fmtDate(e.at))}</td><td><span class="badge badge--plain">${esc(e.type)}</span></td><td class="mono">${esc(e.actor)}</td><td class="mono" style="font-size:11.5px;max-width:420px;word-break:break-word">${esc(JSON.stringify(e.data))}</td></tr>`).join("")}</tbody></table></div></section>`);
  loadAISettings();
}
async function loadAISettings() {
  try { const s = await api("/api/settings"); const ai = s.ai; if ($("#ai-url")) { $("#ai-url").value = ai.base_url; $("#ai-model").value = ai.model; $("#ai-enabled").checked = ai.enabled; } } catch {}
}
function render() {
  if (!S.status) return;
  if (!S.status.initialized || S.view === "welcome") return viewWelcome();
  if (S.view === "new") return viewNew();
  if (S.view === "transfers") return viewTransfers();
  if (S.view === "transfer") return viewTransfer();
  if (S.view === "agents") return viewAgents();
  if (S.view === "settings") return viewSettings();
  return viewHome();
}
function setPath(obj, path, value) { const parts = path.split("."); let cur = obj; for (let i = 0; i < parts.length - 1; i++) cur = cur[parts[i]]; cur[parts.at(-1)] = value; }
async function parseAnswer() {
  if (!S.newT.raw.trim()) return toast("Paste the assistant’s answer first.", true);
  try {
    const parsed = await api("/api/transfers/parse", { method: "POST", body: { raw_markdown: S.newT.raw, assistant: S.newT.source } });
    S.newT.parsed = parsed; S.newT.accepted = {}; S.newT.edits = {}; S.newT.error = null;
    for (const c of parsed.candidates) { S.newT.accepted[c.key] = c.default_checked; S.newT.edits[c.key] = { kind: c.kind, subject: c.subject, statement: c.statement, scope: c.scope, sensitivity: c.sensitivity }; }
    render(); document.querySelector(".steps")?.scrollIntoView({ behavior: "smooth" });
  } catch (e) { S.newT.error = errText(e); render(); }
}
function acceptedPayload() {
  const p = S.newT.parsed; return p.candidates.filter((c) => S.newT.accepted[c.key]).map((c) => { const e = S.newT.edits[c.key] || {}; return { section: c.section, section_known: c.section_known, kind: e.kind || c.kind, subject: e.subject || c.subject, statement: e.statement || c.statement, details: c.details || "", tags: c.tags || [], scope: e.scope || c.scope, sensitivity: e.sensitivity || c.sensitivity, source: c.inferred ? "inferred" : "assistant", evidence: c.evidence || "", confidence: c.confidence }; });
}
async function buildTransfer() {
  const n = S.newT; if (!n.parsed) return;
  const accepted = acceptedPayload(); const selectedCount = accepted.length;
  if (!selectedCount && !confirm("No items are selected. Save this transfer with zero items?")) return;
  try {
    S.loadingPod = true;
    const res = await api("/api/transfers", { method: "POST", body: { raw_markdown: n.raw, source_assistant: n.source, accepted, handoff: { ...n.handoff, budget_value: Number(n.handoff.budget_value) || 1500 } } });
    S.transfer = res; S.newT = null; S.view = "transfer"; S.handoff = { req: defaultHandoff(), preview: null, nonce: null, selectedPack: res.packs[0].id };
    await loadAll(); location.hash = `#/transfer/${res.id}`;
    toast("Transfer built. Copy the handoff into your new assistant."); render(); previewHandoff();
  } catch (e) { toast(errText(e), true); } finally { S.loadingPod = false; }
}
async function previewHandoff() {
  if (!S.transfer || !S.handoff) return;
  const req = { ...S.handoff.req, budget_value: Number(S.handoff.req.budget_value) || 1500, include_ids: [...S.handoff.req.include_ids], exclude_ids: [...S.handoff.req.exclude_ids] };
  try {
    const pv = await api(`/api/transfers/${S.transfer.id}/handoffs/preview`, { method: "POST", body: req });
    S.handoff.preview = pv; S.handoff.nonce = pv.confirmation_nonce; render();
  } catch (e) { toast(errText(e), true); }
}
async function saveHandoff() {
  if (!S.transfer || !S.handoff?.preview) return;
  const req = { ...S.handoff.req, budget_value: Number(S.handoff.req.budget_value) || 1500, include_ids: [...S.handoff.req.include_ids], exclude_ids: [...S.handoff.req.exclude_ids], private_confirmation: S.handoff.nonce };
  try {
    const pack = await api(`/api/transfers/${S.transfer.id}/handoffs`, { method: "POST", body: req });
    S.transfer = await api(`/api/transfers/${S.transfer.id}`); S.handoff.preview = null; S.handoff.nonce = null; S.handoff.req = defaultHandoff(); S.handoff.selectedPack = pack.id;
    await loadAll(); toast("Handoff saved."); render(); previewHandoff();
  } catch (e) { toast(errText(e), true); }
}
async function createToken() {
  const label = $("#token-label")?.value.trim() || "MCP agent"; const allow = !!$("#token-sensitive")?.checked;
  try { const res = await api("/api/tokens", { method: "POST", body: { label, transfer_id: S.transfer.id, allow_sensitive: allow } }); S.tokenRaw = res.raw_token; S.transfer = await api(`/api/transfers/${S.transfer.id}`); await loadAll(); render(); toast("Token created — copy it now, it is shown once."); } catch (e) { toast(errText(e), true); }
}
const actions = {
  async create() { try { await api("/api/onboarding", { method: "POST", body: { demo: false } }); S.status = await api("/api/status"); if (!S.newT) S.newT = newState(); location.hash = "#/new"; await loadAll(); route(); } catch (e) { toast(errText(e), true); } },
  async demo() { try { await api("/api/onboarding", { method: "POST", body: { demo: true } }); await loadAll(); location.hash = "#/home"; route(); toast("Fictional demo transfer loaded."); } catch (e) { toast(errText(e), true); } },
  async "copy-prompt"() { const kit = S.prompts.find((p) => p.key === S.newT.promptKey) || S.prompts[0]; try { await navigator.clipboard.writeText(kit.text); toast("Prompt copied. Paste it into your current assistant."); } catch { toast("Copy failed — select the prompt text manually.", true); } },
  async parse() { await parseAnswer(); },
  "parse-answer": parseAnswer,
  async "load-jiuwenswarm"() { try { const res = await api("/api/connectors/jiuwenswarm/read"); S.newT.raw = res.raw_markdown; S.newT.source = "jiuwenswarm"; S.newT.promptKey = "canonical"; toast(`Loaded ${res.files.length} file(s) from jiuwenswarm (${res.files.join(", ")}).`); await parseAnswer(); } catch (e) { toast(e.code === "jiuwenswarm_not_found" ? "jiuwenswarm data folder not found. Set PORTMEMO_JIUWENSWARM_HOME to its data root." : errText(e), true); } },
  "accept-ready"() { for (const c of S.newT.parsed.candidates) if (c.default_checked) S.newT.accepted[c.key] = true; render(); },
  "accept-none"() { for (const c of S.newT.parsed.candidates) S.newT.accepted[c.key] = false; render(); },
  "build-transfer": buildTransfer,
  "preview-handoff": previewHandoff,
  "save-handoff": saveHandoff,
  "create-token": createToken,
  async "copy-pack"() { const pack = S.transfer.packs.find((p) => p.id === this.dataset.pack); try { await navigator.clipboard.writeText(pack.content); toast("Handoff copied. Paste it into your new assistant."); } catch { toast("Copy failed — use Download .md.", true); } },
  async "deliver-jiuwenswarm"() { if (!confirm("Append this handoff to the local jiuwenswarm USER.md? A backup of the current USER.md is created first.")) return; try { const res = await api(`/api/transfers/${S.transfer.id}/handoffs/${this.dataset.pack}/deliver/jiuwenswarm`, { method: "POST", body: {} }); toast(res.backup ? "Added to jiuwenswarm USER.md. Backup created." : "Added to jiuwenswarm USER.md."); await loadAll(); } catch (e) { toast(e.code === "jiuwenswarm_not_found" ? "jiuwenswarm workspace not found on this machine. Set PORTMEMO_JIUWENSWARM_HOME." : errText(e), true); } },
  async "delete-handoff"() { if (!confirm("Delete this handoff from the transfer? The transfer and its items stay.")) return; try { await api(`/api/transfers/${S.transfer.id}/handoffs/${this.dataset.pack}`, { method: "DELETE" }); S.transfer = await api(`/api/transfers/${S.transfer.id}`); S.handoff = { req: defaultHandoff(), preview: null, nonce: null, selectedPack: S.transfer.packs.at(-1)?.id || null }; await loadAll(); render(); if (S.transfer.packs.length) previewHandoff(); toast("Handoff deleted."); } catch (e) { toast(errText(e), true); } },
  async "delete-transfer"() { if (!confirm("Delete this transfer session, its snapshot, items and handoffs? MCP tokens bound to it are revoked. This cannot be undone.")) return; try { await api(`/api/transfers/${S.transfer.id}`, { method: "DELETE" }); S.transfer = null; S.handoff = null; await loadAll(); location.hash = "#/transfers"; route(); toast("Transfer deleted."); } catch (e) { toast(errText(e), true); } },
  async "clear-transfers"() { if (!confirm("Delete ALL transfer sessions and revoke their MCP tokens? Export a backup first if you need one. This cannot be undone.")) return; try { await api("/api/transfers", { method: "DELETE" }); S.transfer = null; await loadAll(); render(); toast("All transfer sessions deleted."); } catch (e) { toast(errText(e), true); } },
  async "revoke-token"() { try { await api(`/api/tokens/${this.dataset.id}`, { method: "DELETE" }); await loadAll(); render(); toast("Token revoked."); } catch (e) { toast(errText(e), true); } },
  async backup() { const pw = $("#backup-password")?.value || ""; if (pw.length < 12) return toast("Use a backup password of at least 12 characters.", true); try { const res = await fetch("/api/backup/encrypted", { method: "POST", headers: { "Content-Type": "application/json", "X-Portmemo-Client": "web" }, body: JSON.stringify({ password: pw }) }); if (!res.ok) { const d = await res.json(); throw new Error(d.error?.message || "Backup failed"); } const blob = await res.blob(); const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "portmemo-backup.json"; a.click(); URL.revokeObjectURL(a.href); S.audit = (await api("/api/audit?limit=100")).events; toast("Encrypted backup downloaded."); render(); } catch (e) { toast(errText(e), true); } },
  async restore() { const pw = $("#restore-password")?.value || ""; const raw = $("#restore-envelope")?.value.trim() || ""; if (!document.querySelector("#restore-confirm")?.checked) return toast("Tick the replace confirmation first.", true); if (!pw || !raw) return toast("Password and backup JSON are required.", true); try { let env; try { env = JSON.parse(raw); } catch { throw new Error("Backup JSON is not valid JSON."); } const res = await api("/api/restore/encrypted", { method: "POST", body: { password: pw, envelope: env, confirm: "replace" } }); S.transfer = null; await loadAll(); render(); toast(`Restored ${res.counts.transfers} transfer sessions. Tokens revoked.`); } catch (e) { toast(errText(e), true); } },
  async "save-ai"() { try { await api("/api/settings", { method: "PATCH", body: { ai: { enabled: !!$("#ai-enabled").checked, base_url: $("#ai-url").value.trim(), model: $("#ai-model").value.trim() } } }); toast("AI settings saved (disabled unless enabled)."); } catch (e) { toast(errText(e), true); } },
  async "test-ai"() { try { const r = await api("/api/settings/ai/test", { method: "POST", body: {} }); toast(`Connection OK (HTTP ${r.status_code}).`); } catch (e) { toast(errText(e), true); } },
};
app.addEventListener("click", async (ev) => {
  const t = ev.target.closest("[data-action],[data-nav],[data-open],[data-prompt]"); if (!t) return;
  if (t.dataset.nav) { if (t.dataset.nav === "new" && !S.newT) S.newT = newState(); location.hash = `#/${t.dataset.nav}`; route(); return; }
  if (t.dataset.open) { location.hash = `#/transfer/${t.dataset.open}`; return; }
  if (t.dataset.prompt) { S.newT.promptKey = t.dataset.prompt; render(); return; }
  const fn = actions[t.dataset.action]; if (fn) { try { await fn.call(t, ev); } catch (e) { toast(errText(e), true); } }
});
app.addEventListener("change", async (ev) => {
  const t = ev.target;
  if (t.dataset.candCheck) { S.newT.accepted[t.dataset.candCheck] = t.checked; render(); return; }
  if (t.dataset.candField) { const [key, field] = t.dataset.candField.split(":"); S.newT.edits[key] = { ...(S.newT.edits[key] || {}), [field]: t.value.trim() }; if (field === "sensitivity" && t.value !== "normal") S.newT.accepted[key] = false; render(); return; }
  if (t.dataset.bind) {
    const path = t.dataset.bind; let val = t.type === "checkbox" ? t.checked : t.value;
    if (path.endsWith("budget_value")) val = Number(val) || 1500;
    if (path.startsWith("new.")) { setPath(S.newT, path.slice(4), val); return; }
    if (path.startsWith("handoff.req.")) {
      const field = path.slice(12);
      if (field === "pack_type" && val === "work") S.handoff.req.allow_private = false;
      S.handoff.req[field] = val;
      S.handoff.req.include_ids = []; S.handoff.req.exclude_ids = [];
      if (S.transfer) previewHandoff();
      return;
    }
    return;
  }
  if (t.dataset.itemCheck) {
    const id = t.dataset.itemCheck; const h = S.handoff.req; const pv = S.handoff.preview; const wasIncluded = pv?.included_record_ids.includes(id); const isAuto = pv?.auto_record_ids.includes(id);
    if (t.checked) { h.exclude_ids = h.exclude_ids.filter((x) => x !== id); if (!isAuto && !h.include_ids.includes(id)) h.include_ids.push(id); }
    else { h.include_ids = h.include_ids.filter((x) => x !== id); if (!h.exclude_ids.includes(id)) h.exclude_ids.push(id); }
    previewHandoff();
  }
});
app.addEventListener("input", (ev) => {
  const t = ev.target;
  if (t.dataset.bind === "new.raw") S.newT.raw = t.value;
  if (t.dataset.candField) { const [key, field] = t.dataset.candField.split(":"); if (field === "statement" || field === "subject") S.newT.edits[key] = { ...(S.newT.edits[key] || {}), [field]: t.value }; }
});
window.addEventListener("hashchange", () => { if (S.status?.initialized) route(); });
if ("serviceWorker" in navigator && location.protocol.startsWith("http")) navigator.serviceWorker.register("/sw.js").catch(() => {});
boot();

