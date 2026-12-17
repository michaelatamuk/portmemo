"""Structural guards inspired by Engram's test_layout: allowlisted top-level modules, no junk drawers, no broken imports."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "portmemo"
ROOT_MODULES = {"__init__.py", "__main__.py", "config.py", "version.py"}
JUNK = {"utils", "common", "shared", "helpers", "misc", "stuff"}


def test_top_level_modules_are_allowlisted() -> None:
    offenders = sorted(p.name for p in SRC.glob("*.py") if p.name not in ROOT_MODULES)
    assert offenders == [], f"move top-level modules into a domain package: {offenders}"


def test_no_junk_drawer_packages() -> None:
    offenders = [str(p.relative_to(SRC)) for p in SRC.rglob("*") if p.is_dir() and p.name in JUNK]
    assert offenders == []


def test_python_packages_have_init() -> None:
    offenders = []
    for directory in SRC.rglob("*"):
        if not directory.is_dir() or directory.name == "__pycache__":
            continue
        if any(child.suffix == ".py" for child in directory.iterdir() if child.is_file()) and not (directory / "__init__.py").is_file():
            offenders.append(str(directory.relative_to(SRC)))
    assert offenders == []


def test_bundled_ui_and_prompts_exist() -> None:
    dist = SRC / "api" / "static" / "dist"
    for name in ("index.html", "manifest.webmanifest", "sw.js", "registerSW.js"):
        assert (dist / name).is_file(), f"missing bundled UI file: {name}"
    assets = dist / "assets"
    assert assets.is_dir(), "missing Vite assets directory"
    assert list(assets.glob("index-*.js")), "missing built JS bundle"
    assert list(assets.glob("index-*.css")), "missing built CSS bundle"
    for icon in ("icon.svg", "icon-192.png", "icon-512.png", "icon-maskable-512.png"):
        assert (dist / "icons" / icon).is_file(), f"missing PWA icon: {icon}"
    for name in (
        "migrate.md",
        "migrate-zh.md",
        "chatgpt.md",
        "openai-dots.md",
        "claude.md",
        "claude-duet.md",
        "gemini.md",
        "gemini-minis.md",
        "meta-muse.md",
        "copilot.md",
        "grok.md",
        "grok-bot.md",
        "perplexity.md",
        "mistral.md",
        "evidence.md",
        "kimi.md",
        "doubao.md",
        "qwen.md",
        "deepseek.md",
        "yuanbao.md",
        "wenxiaoyan.md",
        "xiaoyi.md",
        "zhipu.md",
        "xinghuo.md",
        "minimax.md",
        "grok.md",
        "perplexity.md",
        "mistral.md",
    ):
        assert (ROOT / "prompts" / name).is_file(), f"missing prompt kit: {name}"
