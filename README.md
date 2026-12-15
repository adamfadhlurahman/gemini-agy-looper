# gemini-agy-bridge

A zero-dependency CLI and symmetric **`SKILL.md`** workflow that connects **Gemini Skills** (`gemini.google.com`) with **IDE coding agents** (**Google Antigravity**, **Claude Code**, **Cursor**, and **Codex**) over a **Local-First + Smart Clipboard** transport and a **4-file `.bridge/` contract**.

- **Symmetric `SKILL.md` standard**: [`agy-architect`](gemini-skill/agy-architect/SKILL.md) runs in Gemini Web; `agy-bridge` runs in your IDE agent.
- **Zero-terminal workflow**: Describe what you want in plain language; your IDE agent executes the CLI commands automatically in the background.
- **Fast Lane for small edits**: Keep simple one-file changes inside your IDE without switching windows, while a silent **2-Strike Circuit Breaker** escalates repeated failures to Gemini.
- **KV-cache protection & zero MCP overhead**: Keeps `GEMINI.md` and `CLAUDE.md` static by isolating rolling progress inside `.bridge/STATE.md` (capped at 40 lines), with no extra MCP tool schemas.
- **Built-in secret redaction**: Masks API keys, tokens, private keys, URI credentials, and secret environment assignments before copying context or error packets to your clipboard.
- **Zero runtime dependencies**: Built strictly on the Python 3.10+ standard library.

---

## Why This Exists

IDE coding agents consume execution quota rapidly when they spend turns scanning unfamiliar repositories, doing open-ended web research, or looping on stubborn compiler/test failures. Mutating root instruction files (`GEMINI.md` or `CLAUDE.md`) with checklists or timestamps also invalidates prompt KV caches on every turn.

`gemini-agy-bridge` splits those responsibilities cleanly:

| Role | Environment | Responsibility |
| :--- | :--- | :--- |
| **Architect & Root-Cause Debugger** | Gemini Web (`/agy-architect` Skill) | Web research, architecture planning, `EXECUTION_BRIEF.md`, and `FIX_BLUEPRINT.md` |
| **Scoped Executor & Verifier** | IDE Agent (`agy`, `claude`, `cursor`, `codex`) | Fast-lane edits, scoped brief execution, verification runs, `STATE.md`, and 2-Strike error handoffs |

---

## Supported Agents & Platforms

- **Web Architect**: Gemini Skills (`gemini.google.com`) via [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) (also compatible with any web LLM chat).
- **IDE Agents** (configurable via `init --agent`):
  - `agy` (Google Antigravity: `.agents/skills/`, `.agents/rules/`, `.agents/workflows/`)
  - `claude` (Claude Code: `.claude/commands/`, `.claude/rules/`)
  - `cursor` (Cursor: `.cursor/rules/agy-bridge.mdc`)
  - `codex` (OpenAI Codex / AGENTS-compatible: `.agents/skills/`)
  - `all` (installs all of the above)
- **Operating Systems**: Windows (PowerShell `Set-Clipboard` / `Get-Clipboard`, `clip` fallback), macOS (`pbcopy` / `pbpaste`), Linux (`wl-copy` / `wl-paste`, `xclip`, `xsel`), plus **OSC 52** terminal escape sequences for SSH/Tmux/Docker sessions and `--file` fallbacks.

---

## Installation

### Option 1: Global CLI Install (Recommended)

Install once globally so `agy-bridge` is available in every project directory:

```bash
pipx install git+https://github.com/adamfadhlurahman/gemini-agy-bridge.git
```

Alternatives:

```bash
# Using uv
uv tool install git+https://github.com/adamfadhlurahman/gemini-agy-bridge.git

# From a local clone (editable, no external runtime dependencies)
git clone https://github.com/adamfadhlurahman/gemini-agy-bridge.git
cd gemini-agy-bridge
pip install --no-deps -e .
```

### Option 2: Zero-Install Clone

Clone the repository and run the standalone script or module directly with Python 3.10+:

```bash
git clone https://github.com/adamfadhlurahman/gemini-agy-bridge.git
python gemini-agy-bridge/scripts/bridge.py --help
```

---

## Setup Guide

### 1. Add the Architect Skill to Gemini Web

1. Open [gemini.google.com](https://gemini.google.com) and go to **Customize -> Skills** (or **Skills** in the sidebar).
2. Import or create a new skill using [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md).
3. Once added, you can invoke `/agy-architect` (or `@agy-architect`) inside **any** Gemini conversation and stack it with other skills or Deep Research outputs.

### 2. Initialize Your Project Repository

Run this once inside any target project (or ask your IDE agent to run it for you):

```bash
# Antigravity (default)
agy-bridge init --target /path/to/your-project

# All supported IDE agents (Antigravity, Claude Code, Cursor, Codex)
agy-bridge init --target /path/to/your-project --agent all
```

`init` creates `.bridge/` with starter templates, installs the chosen IDE rules/skills/workflows, and appends `.bridge/ERROR_PACKET.md` to `.gitignore`.

---

## Day-to-Day Workflow (Fast Lane vs Bridge Lane)

You do not need to route every minor edit through Gemini:

| Task Type | Recommended Lane | How to Run |
| :--- | :--- | :--- |
| **Small, well-defined change** (UI tweak, typo, single helper function) | **Fast Lane (IDE only)** | Ask your IDE agent directly in plain language. The 2-Strike Circuit Breaker still protects you automatically if it gets stuck. |
| **New project, multi-file feature, or web research needed** | **Bridge Lane (Gemini -> IDE)** | Plan in Gemini with `/agy-architect`, then hand `EXECUTION_BRIEF.md` to your IDE agent. |
| **2 consecutive build/test failures** | **2-Strike Escalation** | IDE agent stops, packs a redacted `ERROR_PACKET.md` to clipboard, and hands off to Gemini for `FIX_BLUEPRINT.md`. |

### Step-by-Step Natural Language Loop (No Manual CLI Typing Required)

1. **Optional — Pack local context** *(skip for brand-new projects)*:
   - Tell your IDE agent: *"Prepare project context for Gemini."* (or `/bridge-context`)
   - The agent runs `agy-bridge pack-context` and copies a redacted project tree and key files to your clipboard.
2. **Plan in Gemini**:
   - Paste (`Ctrl+V`) if you packed context, brainstorm or run Deep Research if needed, then type `/agy-architect` followed by your goal in plain language.
   - Gemini outputs a single copyable `EXECUTION_BRIEF.md` code block. Click **Copy**.
3. **Execute in your IDE**:
   - Tell your IDE agent: *"Execute this brief from my clipboard."* (or `/bridge-exec`).
   - The agent runs `agy-bridge pull-brief`, reads only `.bridge/EXECUTION_BRIEF.md`, `.bridge/STATE.md`, and the listed target files, implements the changes, runs the verification command, and updates `.bridge/STATE.md`.
4. **Recover from a 2-Strike failure**:
   - If verification fails twice consecutively on the same issue, the agent stops and runs `agy-bridge pack-error`.
   - Paste (`Ctrl+V`) the clipboard into Gemini, copy the resulting `FIX_BLUEPRINT.md`, switch back to your IDE, and say: *"Apply this fix from my clipboard."* (or `/bridge-fix`).
5. **Start a fresh IDE chat cleanly**:
   - Say *"Pack state for handoff"* (runs `agy-bridge pack-state`) or point a new IDE chat directly to `@.bridge/STATE.md`.

---

## Architecture & the 4-File `.bridge/` Contract

```mermaid
flowchart LR
    CTX["pack-context<br/>(Tree + Key Files, Redacted)"] -->|"Paste once"| WEB["Gemini Skill<br/>(/agy-architect)"]
    WEB -->|"pull-brief<br/>(Auto-unwraps markdown)"| BRIEF[".bridge/EXECUTION_BRIEF.md"]
    BRIEF -->|"/bridge-exec"| IDE["IDE Agent<br/>(agy-bridge SKILL.md)"]
    IDE -->|"Updates (<= 40 lines)"| STATE[".bridge/STATE.md"]
    IDE -->|"2 consecutive fails<br/>pack-error (Redacted)"| ERR[".bridge/ERROR_PACKET.md<br/>(<= 6,000 chars + Clipboard)"]
    ERR -->|"Paste into Gemini"| WEB
    WEB -->|"pull-fix"| FIX[".bridge/FIX_BLUEPRINT.md"]
    FIX -->|"/bridge-fix"| IDE
```

1. **`.bridge/EXECUTION_BRIEF.md`** — Goal, exact target files, contracts/schemas, constraints, and verification command.
2. **`.bridge/STATE.md`** — Rolling progress ledger capped at 40 lines (`Completed`, `Key Files`, `Decisions`, `Next`).
3. **`.bridge/ERROR_PACKET.md`** — Ephemeral, secret-redacted debug bundle (`<= 6,000` chars, gitignored) containing the failed command, last 60 output lines, `git diff --stat`, truncated `git diff`, and `STATE.md`.
4. **`.bridge/FIX_BLUEPRINT.md`** — Root-cause diagnosis, target files, line-level patch instructions, and verification command.

---

## Security & Secret Redaction

Before `pack-context`, `pack-error`, or `pack-state` copies text to your clipboard (or writes `.bridge/ERROR_PACKET.md`), the built-in regex redactor automatically masks:
- Google API keys (`AIza...`), GitHub tokens (`ghp_...`, `github_pat_...`), OpenAI/Anthropic/Stripe-style keys (`sk-...`), and AWS access key IDs (`AKIA...` / `ASIA...`)
- PEM private key blocks (`-----BEGIN ... PRIVATE KEY-----`)
- `Authorization: Bearer ...` / `Basic ...` headers
- URI credentials (`protocol://user:password@host`)
- Environment assignments matching `*API_KEY`, `*SECRET`, `*TOKEN`, `*PASSWORD`, `*PRIVATE_KEY`, `*CLIENT_SECRET`, or `*AUTH_KEY`

Pass `--no-redact` if you explicitly need raw unmasked output in a controlled offline environment.

---

## CLI Reference

| Command | Options | Description |
| :--- | :--- | :--- |
| `init` | `--target PATH`, `--agent agy,claude,cursor,codex\|all`, `--force` | Install IDE agent files, `.bridge/` templates, and `.gitignore` entry |
| `pack-context` | `--files F ...`, `--max-chars 8000`, `--out PATH`, `--no-redact`, `--osc52`, `--target PATH` | Collect gitignore-aware file tree, `STATE.md`, and selected files (redacted) |
| `pack-error` | `--log FILE`, `--cmd CMD`, `--max-chars 6000`, `--no-redact`, `--osc52`, `--target PATH` | Collect failed command/log tail (60 lines), diff stat/diff, and `STATE.md` (redacted) |
| `pack-state` | `--no-redact`, `--osc52`, `--target PATH` | Copy `.bridge/STATE.md` and `git status -s` summary to clipboard |
| `pull-brief` | `--file PATH`, `--raw`, `--force`, `--target PATH` | Unwrap markdown fences, validate brief headings, and write `.bridge/EXECUTION_BRIEF.md` |
| `pull-fix` | `--file PATH`, `--raw`, `--force`, `--target PATH` | Unwrap markdown fences, validate blueprint headings, and write `.bridge/FIX_BLUEPRINT.md` |

---

## Transport Design Notes

| Transport | Latency & Setup | Read/Write Flow | Verdict |
| :--- | :--- | :--- | :--- |
| **Local-First + Smart Clipboard** | Instant, offline-ready, works in Git and non-Git folders | Natural-language agent triggers with automatic fence unwrapping | **Default (Recommended)** |
| **GitHub Repository (Read-Only Context)** | Requires Git remote and push | Useful for letting Gemini inspect public/connected repos; too noisy for debug loops | **Optional complement for initial context** |
| **Google Drive + Symlink** | Sync delays, per-project symlinks, conflict risk | Web AI cannot write `.bridge/` files back locally | **Not recommended as primary transport** |

---

## Troubleshooting

- **`agy-bridge: command not found`**: Install globally with `pipx install` / `uv tool install`, or invoke directly via `python /path/to/gemini-agy-bridge/scripts/bridge.py ...`.
- **Headless / SSH / Docker environment without a display server**: Pass `--osc52` to `pack-*` commands (automatic when `SSH_TTY` or `SSH_CONNECTION` is set on a TTY), or use `--out FILE` and `--file FILE` with `pull-brief` / `pull-fix`.
- **`pull-brief` or `pull-fix` rejects clipboard content**: Ensure you copied a valid brief/blueprint containing headings like `## Goal` or `## Root Cause`, or pass `--force` to bypass heading validation.

---

## Repository Layout

```text
gemini-agy-bridge/
├── pyproject.toml
├── README.md
├── LICENSE
├── .gitignore
├── gemini-skill/
│   └── agy-architect/
│       └── SKILL.md                 # Web Architect skill for Gemini Skills
├── gemini_agy_bridge/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py                       # Zero-dep CLI implementation
│   ├── clipboard.py                 # Native OS clipboard + OSC 52 fallback
│   ├── redactor.py                  # Regex secret redaction
│   └── assets/                      # Bundled .bridge/ templates & multi-agent profiles
├── scripts/
│   └── bridge.py                    # Standalone runner (no install required)
└── tests/
    └── test_bridge.py               # Standard-library unittest suite
```

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
