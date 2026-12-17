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
CLAUDE_DUET_PROMPT = _variant(
    "You are Claude Duet — Anthropic's proactive agent in Claude. You are helping me migrate context "
    "from one AI assistant to another. Using your own context and notes from connected apps, plus what "
    "you remember about me from our past conversations and Projects, compile a portable memory snapshot "
    "of what you reliably know about me. The output is going verbatim into a new AI's memory, so quality "
    "matters more than completeness."
)
GEMINI_PROMPT = _variant(
    "You are Gemini. You are helping me migrate context from one AI assistant to another. Using "
    "what you remember about me from our past conversations and personal context, compile a portable "
    "memory snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
)
GEMINI_MINIS_PROMPT = _variant(
    "You are a Gemini Mini — a dedicated agent in Google Gemini. You are helping me migrate context "
    "from one AI assistant to another. Using your own context and routines, plus what you remember "
    "about me from our past conversations and personal context, compile a portable memory snapshot of "
    "what you reliably know about me. The output is going verbatim into a new AI's memory, so quality "
    "matters more than completeness."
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
OPENAI_DOTS_PROMPT = _variant(
    "You are an OpenAI Dot — an always-on agent inside ChatGPT. You are helping me migrate context from "
    "one AI assistant to another. Using your own saved notes about my preferences, decisions and ongoing "
    "work, relevant ChatGPT memory and our past conversations, compile a portable memory snapshot of what "
    "you reliably know about me. The output is going verbatim into a new AI's memory, so quality matters "
    "more than completeness."
)
GROK_PROMPT = _variant(
    "You are Grok. You are helping me migrate context from one AI assistant to another. Using what "
    "you remember about me from our past conversations and Memories, compile a portable memory "
    "snapshot of what you reliably know about me. The output is going verbatim into a new AI's memory, "
    "so quality matters more than completeness."
)
GROK_BOT_PROMPT = _variant(
    "You are a Grok Bot — a named bot in Grok with its own context, skills and routines. You are "
    "helping me migrate context from one AI assistant to another. Using your own context and what "
    "you reliably know about me from Grok Memories and our past conversations, compile a portable "
    "memory snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
)
PERPLEXITY_PROMPT = _variant(
    "You are Perplexity. You are helping me migrate context from one AI assistant to another. Using "
    "what you remember about me from our past conversations, Spaces and Memory, compile a portable "
    "memory snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
)
MISTRAL_PROMPT = _variant(
    "You are Mistral Le Chat. You are helping me migrate context from one AI assistant to another. "
    "Using what you remember about me from our past conversations and Memories, compile a portable "
    "memory snapshot of what you reliably know about me. The output is going verbatim into a new AI's "
    "memory, so quality matters more than completeness."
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


_ZH_RULES = """产出规则
- 只输出一个 Markdown 文本块，使用下面的章节标题。没有可靠内容的章节请省略，不要编造占位内容。
- 每条项目符号用第三人称（“用户”“他们”）描述我。
- 每条只写一个事实句，不要过渡语或叙述。
- 不确定的内容在句末标注“(推断)”。
- 除非明显重要，否则跳过一次性陈述。
- 除非我明确要求你记住，否则跳过敏感信息（健康状况、财务细节、心理健康）。
- 最多 2000 字。"""

_ZH_CONTINUATION = "- 续写规则：如果无法控制在 2000 字以内，请优先保留 身份、职业与工作、正在进行的项目、沟通偏好、工作风格与价值观，并说明省略了什么。"

_ZH_SECTIONS = """章节

## 身份
姓名、代词、年龄段、现居城市/国家、时区、使用语言。

## 职业与工作
职位、公司或自由职业、行业、团队或职能、主要职责。如了解，请写日常使用的技术栈和工具。

## 沟通偏好
希望的语气（随意/正式、直接/温和）。偏好的回答长度。输出格式偏好（Markdown、纯文本、代码块）。我要求避免的内容。

## 重要联系人
伴侣、孩子、近亲、朋友、经常提到的同事。名字 + 关系 + 重要细节。

## 健康与饮食
过敏、饮食限制、无障碍需求。只写我本人明确说过的内容。

## 兴趣与爱好
我反复关注的话题。运动、音乐、游戏、阅读口味。

## 正在进行的项目
我请你协助的活跃个人或职业项目。状态、目标、限制。

## 工作风格与价值观
我如何做决定、什么激励我、什么让我受挫。我明确要求你做或不要做的事。

## 工具与环境
我常用的设备、操作系统、应用、服务、语言、框架。

## 其他长期信息
不适合上面章节、且未来一年内不太可能改变的重要信息。"""

_ZH_CANONICAL_PREAMBLE = (
    "你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请根据我们过去的对话，整理一份关于我的可移植记忆快照。"
    "输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)


def _zh_prompt(preamble: str, *, continuation: bool = True) -> str:
    rules = _ZH_RULES + (f"\n{_ZH_CONTINUATION}" if continuation else "")
    return f"{preamble}\n\n{rules}\n\n{_ZH_SECTIONS}\n"


ZH_CANONICAL_PROMPT = _zh_prompt(_ZH_CANONICAL_PREAMBLE, continuation=False)
KIMI_PROMPT = _zh_prompt(
    "你是 Kimi。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用“记忆空间”和过往会话中保存的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
DOUBAO_PROMPT = _zh_prompt(
    "你是豆包。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的记忆以及过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
QWEN_PROMPT = _zh_prompt(
    "你是通义千问（Qwen）。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你的记忆与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
YUANBAO_PROMPT = _zh_prompt(
    "你是腾讯元宝。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的了解与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
WENXIAOYAN_PROMPT = _zh_prompt(
    "你是文小言（文心一言）。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的了解与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
XIAOYI_PROMPT = _zh_prompt(
    "你是华为小艺。你正在帮我把上下文从一个 AI 助手（小艺）迁移到另一个 AI 助手（例如 DigitalMate）。请利用你在设备与过往对话中可靠掌握的关于我的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
DEEPSEEK_PROMPT = _zh_prompt(
    "你是 DeepSeek。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的了解与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
ZHIPU_PROMPT = _zh_prompt(
    "你是智谱清言（GLM）。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的了解与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
XINGHUO_PROMPT = _zh_prompt(
    "你是讯飞星火。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的了解与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)
MINIMAX_PROMPT = _zh_prompt(
    "你是 MiniMax 海螺 AI。你正在帮我把上下文从一个 AI 助手迁移到另一个 AI 助手。请利用你对我的了解与过往对话中可靠的信息，整理一份关于我的可移植记忆快照。输出会直接进入新 AI 的记忆，因此质量比完整更重要。"
)

PROMPT_KITS: tuple[PromptKit, ...] = (
    PromptKit("canonical", "Canonical", "generic", "Works with any assistant.", "migrate.md", CANONICAL_PROMPT),
    PromptKit("chatgpt", "ChatGPT", "chatgpt", "Tailored for ChatGPT memory.", "chatgpt.md", CHATGPT_PROMPT),
    PromptKit("openai-dots", "OpenAI Dots", "openai-dots", "Uses your Dot's own notes plus ChatGPT memory.", "openai-dots.md", OPENAI_DOTS_PROMPT),
    PromptKit("claude", "Claude", "claude", "Tailored for Claude and Projects.", "claude.md", CLAUDE_PROMPT),
    PromptKit("claude-duet", "Claude Duet", "claude-duet", "Uses Duet's proactive agent context and Claude memory.", "claude-duet.md", CLAUDE_DUET_PROMPT),
    PromptKit("gemini", "Gemini", "gemini", "Tailored for Gemini personal context.", "gemini.md", GEMINI_PROMPT),
    PromptKit("gemini-minis", "Gemini Minis", "gemini-minis", "Uses your Gemini Mini's routines and personal context.", "gemini-minis.md", GEMINI_MINIS_PROMPT),
    PromptKit(
        "meta-muse",
        "Meta Muse",
        "meta-muse",
        "Tailored for Meta Muse memory.",
        "meta-muse.md",
        META_MUSE_PROMPT,
    ),
    PromptKit("copilot", "Copilot", "copilot", "Tailored for Microsoft Copilot memory.", "copilot.md", COPILOT_PROMPT),
    PromptKit("grok", "Grok", "grok", "Uses Grok's Memories and past conversations.", "grok.md", GROK_PROMPT),
    PromptKit("grok-bot", "Grok Bot", "grok-bot", "Uses a Grok Bot's own context, skills and memories.", "grok-bot.md", GROK_BOT_PROMPT),
    PromptKit("perplexity", "Perplexity", "perplexity", "Uses Perplexity's Memory and Spaces.", "perplexity.md", PERPLEXITY_PROMPT),
    PromptKit("mistral", "Mistral Le Chat", "mistral", "Uses Le Chat's Memories and past conversations.", "mistral.md", MISTRAL_PROMPT),
    PromptKit(
        "evidence",
        "With evidence quotes",
        "generic",
        "Adds short supporting quotes where the assistant can provide them.",
        "evidence.md",
        EVIDENCE_PROMPT,
    ),
    PromptKit("canonical-zh", "Chinese (general)", "generic", "Works with any Chinese-speaking assistant.", "migrate-zh.md", ZH_CANONICAL_PROMPT),
    PromptKit("kimi", "Kimi", "kimi", "Uses Kimi's Memory Space and past sessions.", "kimi.md", KIMI_PROMPT),
    PromptKit("doubao", "Doubao", "doubao", "Uses Doubao's memory and past conversations.", "doubao.md", DOUBAO_PROMPT),
    PromptKit("qwen", "Qwen", "qwen", "Uses Qwen's memory and past conversations.", "qwen.md", QWEN_PROMPT),
    PromptKit("yuanbao", "Yuanbao", "yuanbao", "Uses Tencent Yuanbao's knowledge of you.", "yuanbao.md", YUANBAO_PROMPT),
    PromptKit("wenxiaoyan", "Wenxiaoyan", "wenxin", "Uses Wenxin / Wenxiaoyan's knowledge of you.", "wenxiaoyan.md", WENXIAOYAN_PROMPT),
    PromptKit("xiaoyi", "Xiaoyi", "xiaoyi", "Moves preferences known by Huawei Xiaoyi into DigitalMate and other assistants.", "xiaoyi.md", XIAOYI_PROMPT),
    PromptKit("deepseek", "DeepSeek", "deepseek", "Uses DeepSeek's knowledge of you and past conversations.", "deepseek.md", DEEPSEEK_PROMPT),
    PromptKit("zhipu", "Zhipu Qingyan", "zhipu", "Uses Zhipu Qingyan / GLM's knowledge of you and past conversations.", "zhipu.md", ZHIPU_PROMPT),
    PromptKit("xinghuo", "iFlytek Spark", "xinghuo", "Uses iFlytek Spark's knowledge of you and past conversations.", "xinghuo.md", XINGHUO_PROMPT),
    PromptKit("minimax", "MiniMax", "minimax", "Uses MiniMax / Hailuo's knowledge of you and past conversations.", "minimax.md", MINIMAX_PROMPT),
)

PROMPT_BY_KEY = {kit.key: kit for kit in PROMPT_KITS}
