"""Migration prompt kits. Constants are the single runtime source; root prompts/*.md mirror them."""

from __future__ import annotations

from dataclasses import dataclass

_CANONICAL_PREAMBLE = (
    "You are helping me migrate context from one AI assistant to another. Your job is to compile, "
    "from our past conversations, a portable memory snapshot of what you reliably know about me. "
    "The output is going verbatim into a new AI's memory, so quality matters more than completeness."
)

_OUTPUT_RULES = """OUTPUT RULES
- Output a single Markdown block using the section headers below. Omit any section you have nothing solid for, do not invent placeholders.
- Refer to me in the third person ("the user", "they") inside each bullet.
- One factual sentence per bullet. No transitions, no narrative.
- Mark anything you are uncertain about with "(inferred)" at the end of the bullet.
- Skip one-off statements unless they were clearly important.
- Skip sensitive information (health conditions, financial details, mental health) unless I explicitly asked you to remember it.
- Hard cap: 2000 words."""

_CONTINUATION_RULE = (
    "- Continuation rule: if you cannot fit within 2000 words, prioritise Identity, Profession & work, "
    "Ongoing projects, Communication preferences, Working style & values, and state what you omitted."
)

_EVIDENCE_RULE = (
    "- Evidence variant: after each bullet, add one indented line `  Evidence: \"short quote from our "
    "conversations\"` when you can support it. Never invent a quote."
)

_SECTIONS = """SECTIONS

## Identity
Name, pronouns, age range, current city / country, time zone, languages spoken.

## Profession & work
Role, company or self-employed, industry, team or function, key responsibilities. Tech stack and tools used daily if known.

## Communication preferences
Tone they want (casual / formal, blunt / warm). Preferred response length. Output format preferences (Markdown, plain text, code blocks). Things they have asked you to avoid.

## Recurring people
Partner, children, close family, friends, colleagues they mention regularly. First name + relationship + any salient detail.

## Health & dietary
Allergies, dietary restrictions, accessibility needs. Only include things they have stated themselves.

## Interests & hobbies
Topics they keep returning to. Sports, music, games, reading taste.

## Ongoing projects
Active personal or professional projects they have asked you to help with. State, goal, constraints.

## Working style & values
How they make decisions, what motivates them, what frustrates them. Things they have explicitly asked you to do or not do.

## Tools & environment
Devices, operating systems, apps, services, languages, frameworks they use regularly.

## Anything else durable
Anything important that does not fit above and is unlikely to change in the next year."""

CANONICAL_PROMPT = f"{_CANONICAL_PREAMBLE}\n\n{_OUTPUT_RULES}\n\n{_SECTIONS}\n"


def _variant(preamble: str, *, continuation: bool = True) -> str:
    rules = _OUTPUT_RULES
    if continuation:
        rules = f"{rules}\n{_CONTINUATION_RULE}"
    return f"{preamble}\n\n{rules}\n\n{_SECTIONS}\n"


CHATGPT_PROMPT = _variant(
    "You are ChatGPT. You are helping me migrate context from one AI assistant to another. Using "
    "what you remember about me from our past conversations, compile a portable memory snapshot of "
    "what you reliably know about me. The output is going verbatim into a new AI's memory, so "
    "quality matters more than completeness."
)
CLAUDE_PROMPT = _variant(
    "You are Claude. You are helping me migrate context from one AI assistant to another. Using "
    "what you remember about me from our past conversations and Projects, compile a portable memory "
    "snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
)
GEMINI_PROMPT = _variant(
    "You are Gemini. You are helping me migrate context from one AI assistant to another. Using "
    "what you remember about me from our past conversations and personal context, compile a portable "
    "memory snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
)
META_MUSE_PROMPT = _variant(
    "You are Meta Muse. You are helping me migrate context from one AI assistant to another. Using "
    "what you remember about me from our past conversations and connected context, compile a portable "
    "memory snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
)
COPILOT_PROMPT = _variant(
    "You are Microsoft Copilot. You are helping me migrate context from one AI assistant to another. "
    "Using what you remember about me from our past conversations, compile a portable memory snapshot "
    "of what you reliably know about me. The output is going verbatim into a new AI's memory, so "
    "quality matters more than completeness."
)
EVIDENCE_PROMPT = (
    f"{_CANONICAL_PREAMBLE}\n\n{_OUTPUT_RULES}\n{_EVIDENCE_RULE}\n{_CONTINUATION_RULE}\n\n{_SECTIONS}\n"
)


@dataclass(frozen=True)
class PromptKit:
    key: str
    label: str
    assistant: str
    description: str
    filename: str
    text: str


PROMPT_KITS: tuple[PromptKit, ...] = (
    PromptKit("canonical", "Canonical", "generic", "Works with any assistant.", "migrate.md", CANONICAL_PROMPT),
    PromptKit("chatgpt", "ChatGPT", "chatgpt", "Tailored for ChatGPT memory.", "chatgpt.md", CHATGPT_PROMPT),
    PromptKit("claude", "Claude", "claude", "Tailored for Claude and Projects.", "claude.md", CLAUDE_PROMPT),
    PromptKit("gemini", "Gemini", "gemini", "Tailored for Gemini personal context.", "gemini.md", GEMINI_PROMPT),
    PromptKit(
        "meta-muse",
        "Meta Muse",
        "meta-muse",
        "Tailored for Meta Muse memory.",
        "meta-muse.md",
        META_MUSE_PROMPT,
    ),
    PromptKit("copilot", "Copilot", "copilot", "Tailored for Microsoft Copilot memory.", "copilot.md", COPILOT_PROMPT),
    PromptKit(
        "evidence",
        "With evidence quotes",
        "generic",
        "Adds short supporting quotes where the assistant can provide them.",
        "evidence.md",
        EVIDENCE_PROMPT,
    ),
)

PROMPT_BY_KEY = {kit.key: kit for kit in PROMPT_KITS}
