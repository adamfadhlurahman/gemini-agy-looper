# gemini-agy-looper

[![CI](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml/badge.svg)](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Stop burning **Antigravity (AGY)** quota on broad repo scans and 10-turn terminal debug loops. Let **Gemini Web** do the planning and root-cause debugging while **AGY** executes focused edits over a 4-file `.bridge/` contract.

- **Zero-terminal setup**: Paste 1 sentence into AGY to install and initialize everything—no `pipx`, `uv`, or terminal skills required.
- **Concrete turn reduction**: Replaces 3–5 exploratory repo-scan turns with 1 scoped brief, and caps stubborn terminal failures at 2 attempts instead of 8–15 turn debug loops.
- **Fast Lane for small tweaks**: Keep simple edits inside AGY; only escalate to Gemini when planning big work or after 2 consecutive failures.
- **Secret-redacted & zero-dependency**: Hard-excludes `.env`/keys/credentials, masks leaked tokens in logs/diffs, and runs on Python 3.10+ stdlib only.

---

## See It in 30 Seconds (4-Step Loop)

1. **You (in Gemini Web)**: `/agy-architect Build a personal finance web app with dark mode, split-bill math, and CSV export.` -> Click **Copy** on the brief.
2. **You (in AGY, Orchestrator/Flash mode)**: *"Execute this brief from my clipboard."* -> AGY builds only the listed files and runs tests.
3. **If tests fail 2 times in a row**: AGY stops automatically, saves & redacts the error + diff/untracked code to your clipboard, and tells you to paste into Gemini.
4. **You**: Paste (`Ctrl+V`) into Gemini -> Click **Copy** on the fix -> Tell AGY: *"Apply this fix from my clipboard."* -> Tests pass.

---

## Quick Start (Beginner-Friendly)

### 1. Install & Initialize in 1 Prompt (Inside AGY)

Open any project folder in **Antigravity** (or Claude Code / Cursor) and paste this prompt:

> *"Install `https://github.com/adamfadhlurahman/gemini-agy-looper.git` globally (use `pipx` or `uv` if available, otherwise run `pip install --no-deps git+https://github.com/adamfadhlurahman/gemini-agy-looper.git` or clone into `~/.tools/gemini-agy-looper` — never inside this project folder) and initialize it in this project."*

*(Prefer running it yourself? See [Manual Installation & CLI Reference](docs/CLI.md). Every initialized project also gets `.bridge/run.py`, so AGY never hits `command not found` even without `pipx`.)*

### 2. Add the Architect Skill to Gemini Web

1. Open [gemini.google.com](https://gemini.google.com) -> **Customize -> Skills**, and import/create a skill named `agy-architect` using [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md).
2. **Don't see the Skills menu?** Create a **Custom Gem** (or paste into a fresh Gemini chat) using the contents of [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) as its instructions.

---

## Which Lane Should I Use?

| Task Type | Where to Start | Model Tip |
| :--- | :--- | :--- |
| **Small tweak** (button color, typo, single helper) | **Fast Lane**: Ask **AGY** directly in plain language. 2-Strike still protects you silently. | Fast / Flash |
| **New project / multi-file feature / needs web research** | **Bridge Lane**: Plan in **Gemini Web** (`/agy-architect`), then hand brief to **AGY**. | **Orchestrator / Flash** in AGY |
| **Stuck after 2 failed test/build runs** | **2-Strike Handoff**: Paste AGY's clipboard error into **Gemini Web**, then say *"Apply this fix from my clipboard"* in **AGY**. | **Orchestrator / Flash** in AGY |

---

## How the 4-File `.bridge/` Contract Works

```mermaid
flowchart LR
    CTX["pack-context<br/>(Tree + Entry Files, Redacted)"] -->|"Paste once"| WEB["Gemini Web<br/>(/agy-architect)"]
    WEB -->|"pull-brief<br/>(Auto-unwraps markdown)"| BRIEF[".bridge/EXECUTION_BRIEF.md"]
    BRIEF -->|"/bridge-exec"| IDE["IDE Agent<br/>(agy-bridge SKILL.md)"]
    IDE -->|"Updates (<= 40 lines)"| STATE[".bridge/STATE.md"]
    IDE -->|"2 consecutive fails<br/>pack-error (Redacted)"| ERR[".bridge/ERROR_PACKET.md<br/>(<= 6,000 chars + Clipboard)"]
    ERR -->|"Paste into Gemini"| WEB
    WEB -->|"pull-fix"| FIX[".bridge/FIX_BLUEPRINT.md"]
    FIX -->|"/bridge-fix"| IDE
```

1. **`.bridge/EXECUTION_BRIEF.md`** — Goal, exact target files, contracts/schemas, constraints, and verification command.
2. **`.bridge/STATE.md`** — Rolling progress ledger capped at 40 lines (`Completed`, `Key Files`, `Decisions`, `Next`) so `GEMINI.md` stays static for KV caching.
3. **`.bridge/ERROR_PACKET.md`** — Redacted debug bundle (`<= 6,000` chars, gitignored) with failed command/log tail, `git status`, `git diff` (staged + unstaged), untracked file excerpts, and `STATE.md`.
4. **`.bridge/FIX_BLUEPRINT.md`** — Root-cause diagnosis, target files, line-level patch instructions, and verification command.

---

## How It Compares

| Approach | Extra API Keys / MCP Bloat? | 2-Strike Loop Breaker? | Secret Redaction? | Works via Web Subscription? |
| :--- | :--- | :--- | :--- | :--- |
| **`gemini-agy-looper`** | **No** (Python stdlib + `.bridge/`) | **Yes** (auto `pack-error`) | **Yes** (`.env` excluded + regex) | **Yes** (Gemini Skills / Gem / Chat) |
| **MCP Cloud Bridges** | Requires MCP server + API key / tunnel | Usually no | Varies | Often API-only |
| **Repo Packers (`repomix`)** | No | No | Basic / optional | Context packing only (no brief/fix loop) |
| **Raw Copy-Paste** | No | No (easy to loop 10+ turns) | No (easy to leak `.env`/logs) | Yes, with manual formatting |

---

## Natural-Language Commands You Can Say in AGY

- *"Initialize gemini-agy-looper in this project."*
- *"Check if gemini-agy-looper is ready."* (runs `doctor`)
- *"Prepare project context for Gemini."* (packs repo tree + key entry files, redacted)
- *"Execute this brief from my clipboard."* (pulls & unwraps brief, runs tests)
- *"Apply this fix from my clipboard."* (pulls & applies root-cause patch)
- *"Pack state for handoff."* (copies `STATE.md` + `git status` for a fresh chat)

Supports **Antigravity** (`agy`), **Claude Code** (`claude`), **Cursor** (`cursor`), **Codex** (`codex`), or `--agent all`.

---

## Further Reading & Tests

- [Full CLI Reference, Secret Redaction, Transport & Troubleshooting](docs/CLI.md)
- Run tests: `python -m unittest discover -s tests -v`
- License: [MIT](LICENSE)
