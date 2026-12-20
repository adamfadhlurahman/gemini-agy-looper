# gemini-agy-looper

[![CI](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml/badge.svg)](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Stop burning **Antigravity (AGY)** quota on broad repo scans and 10-turn terminal debug loops. **`gemini-agy-looper`** pairs **Gemini Task / Gemini Web** (your architect and root-cause debugger) with **AGY** (or Claude Code / Cursor / Codex) over a deterministic `.bridge/` contract—supporting **both** **Zero-Copy-Paste Folder Mode** (Gemini Desktop Task connected folders) and **1-Click Clipboard Mode** (Gemini Web)—with **zero MCP bloat**, **zero extra API keys**, and **zero third-party pip dependencies**.

---

## Two Ways to Loop (Auto-Detected)

| Mode | Where to Use | How Context / Briefs Move |
| :--- | :--- | :--- |
| **Folder Mode (Zero Copy-Paste)** | **Gemini Desktop App (Task Mode)** with your project `Folder` attached | Gemini reads `.bridge/STATE.md`, `PROJECT_CONTEXT.md`, `ERROR_PACKET.md`, `REVIEW_PACKET.md` and writes `.bridge/EXECUTION_BRIEF.md` / `FIX_BLUEPRINT.md` **straight to disk**. `pull-brief` / `pull-fix` auto-detect disk updates! |
| **Clipboard Mode (Classic Web)** | **Gemini Web** (`gemini.google.com`) or headless/remote SSH | `pack-*` copies redacted packets to clipboard; Gemini replies in a 4-backtick copy-safe block; `pull-*` unwraps your clipboard cleanly. |

---

## Step-by-Step Practical Guide: The Gemini -> AGY -> Gemini Loop

Follow this exact loop when building or debugging a project. Total setup takes under 2 minutes.

### Step 0: One-Time Setup

1. **Install & initialize via 1 prompt inside AGY** (open your project folder in Antigravity, Claude Code, or Cursor and paste this):
   > *"Install `https://github.com/adamfadhlurahman/gemini-agy-looper.git` globally (use `pipx` or `uv` if available, otherwise run `pip install --no-deps git+https://github.com/adamfadhlurahman/gemini-agy-looper.git` or clone into `~/.tools/gemini-agy-looper` — never inside this project folder) and initialize it in this project."*
   *(Prefer manual CLI commands? See [docs/CLI.md](docs/CLI.md). Initialization creates `.bridge/run.py` locally, so AGY never gets `command not found` even without `pipx`.)*
2. **Load the Architect Skill in Gemini Web** *(even faster via CLI)*:
   - Run `agy-looper skill` (or tell AGY *"Copy the Gemini architect skill to my clipboard"*) to put `SKILL.md` straight on your clipboard.
   - Open [gemini.google.com](https://gemini.google.com) -> **Customize -> Skills** and import/paste `agy-architect` (using [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md)).
   - **No Skills menu on your account?** Create a **Custom Gem** (or open a fresh Gemini chat) and paste it as instructions.

---

### Step 1: Plan in Gemini Web (Architect Phase)

- **For a brand-new project or feature**, prompt Gemini directly (if using **Gemini Desktop Task**, click **Folder** and attach your project folder first!):
  > `/agy-architect Build a personal finance tracker with dark mode, split-bill calculation, unit tests, and CSV export.`
- **For an existing codebase**, first tell AGY:
  > *"Prepare project context for Gemini."*
  AGY runs `pack-context --skeleton`, writes `.bridge/PROJECT_CONTEXT.md`, and copies your redacted repo tree + `STATE.md` + AST skeletons to clipboard. In **Folder Mode**, Gemini reads it directly; on **Gemini Web**, press `Ctrl+V`.
- **Output:** In **Folder Mode**, Gemini writes `.bridge/EXECUTION_BRIEF.md` straight to disk. On **Gemini Web**, click **Copy** on the 4-backtick brief block (`< 1,500` tokens).

---

### Step 2: Execute in AGY (Build + Verify Phase)

1. Switch to **AGY** (recommended: **Orchestrator / Flash** mode so you don't burn flagship reasoning quota on an already-planned brief).
2. Say in plain English (or run `/bridge-exec`):
   > *"Execute brief"* (or *"Execute this brief from my clipboard"*)
3. **What AGY does automatically:**
   - Runs `pull-brief` (auto-accepts Folder Mode disk edits to `.bridge/EXECUTION_BRIEF.md`, or unwraps your clipboard).
   - Reads and edits **only** the target files listed in the brief (skipping exploratory repo scans).
   - Updates `.bridge/STATE.md` (`<= 40` lines) while leaving `GEMINI.md` / `CLAUDE.md` untouched to preserve prompt KV cache.
   - Runs **`agy-looper verify`**, which executes `## Verification Command`, checks for unplanned file edits outside `## Target Files`, and enforces the 2-Strike Circuit Breaker mechanically.
4. **If tests pass:** You're done! For tiny follow-up tweaks (*"make the button blue"*, *"fix typo"*), stay directly in **AGY (Fast Lane)**—no need to go back to Gemini Web.

---

### Step 3: 2-Strike Escalation -> Back to Gemini Web (Fix Phase)

1. **If verification fails 2 times in a row**, **`agy-looper verify` mechanically stops the loop** (exit code `2`) instead of letting the agent waste 8–15 turns guessing.
2. It saves UTF-8 output to `.bridge/last_run.log` and automatically triggers `pack-error`, which:
   - Captures the last 60 lines of the failure log + `git status -s` + `git diff HEAD` (staged & unstaged) + untracked file excerpts + `.bridge/STATE.md`.
   - Hard-excludes `.env`, `.env.*`, `*.pem`, `*.key`, `*credentials*`, and masks API keys/tokens before copying to your clipboard (`<= 6,000` chars).
3. AGY tells you to paste (`Ctrl+V`) into **Gemini Web** (`Fix mode`).
4. Gemini reads the exact root cause and outputs a concise `FIX_BLUEPRINT.md` (`< 1,000` tokens). Click **Copy**.
5. Switch back to **AGY** and say (or run `/bridge-fix`):
   > *"Apply this fix from my clipboard."*
   AGY unwraps `.bridge/FIX_BLUEPRINT.md`, applies the exact patch, updates `STATE.md`, and re-runs verification until green.

---

### Step 4: Review, Revise, or Clean Handoff

After AGY finishes a build, it proactively offers you two choices so you never get stuck guessing what to do next:
- **Small visual/copy tweaks:** Stay in AGY and describe the tweak right there (**Fast Lane**).
- **Review the whole result or plan a bigger revision with Gemini Web:** Tell AGY:
  > *"Siapkan review untuk Gemini"* (or *"Prepare review for Gemini"*)
  AGY runs `pack-state --review` to copy your `STATE.md`, diff summary, and changed-file skeletons (secrets redacted) straight to your clipboard. Paste (`Ctrl+V`) into Gemini Web -> get feedback or a fresh `EXECUTION_BRIEF.md` -> continue the loop seamlessly.
- **Starting a fresh chat:** Say *"Pack state for handoff"* to resume cleanly with zero repo re-scanning.

---

## Workflow Architecture (`.bridge/` Contract)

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

| File | Purpose | Size / Git Behavior |
| :--- | :--- | :--- |
| `.bridge/EXECUTION_BRIEF.md` | Scoped goal, target files, contracts, constraints, test command | Capped at `< 1,500` tokens from Gemini |
| `.bridge/STATE.md` | Rolling progress ledger (`Completed`, `Key Files`, `Decisions`, `Next`) | Hard-capped at `<= 40` lines |
| `.bridge/ERROR_PACKET.md` | Redacted log tail, git status, diff, untracked code, state | Capped at `<= 6,000` chars (gitignored) |
| `.bridge/FIX_BLUEPRINT.md` | Root cause diagnosis, line-level patch steps, verification command | Capped at `< 1,000` tokens from Gemini |

---

## Complete Feature List

### Token & Turn Optimization
- **Symmetric Skill Architecture**: Pairs [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) (Gemini Web, copyable via `agy-looper skill`) with `agy-bridge` `SKILL.md` (IDE agents) so both sides speak the exact same 4-file contract.
- **Fast Lane vs. Bridge Lane**: Simple 1–2 file tweaks execute directly in AGY; complex builds and web-research tasks plan in Gemini first.
- **Mechanical 2-Strike Circuit Breaker (`verify`)**: Reads `## Verification Command` & `## Target Files` from the active brief/blueprint, tracks consecutive failures in `.bridge/strikes.json`, audits scope drift against `git status`, and **auto-triggers `pack-error` on Strike 2** (exit code `2`).
- **AST & Multi-Language Skeleton Compression (`pack-context --skeleton`)**: Uses Python `ast` + stdlib regex to condense `.py`/`.ts`/`.tsx`/`.js`/`.go`/`.rs` files into classes, functions, docstrings, and routes—fitting up to 8 key/dirty files per packet while printing `~N tokens` estimates.
- **Local ROI Metrics (`stats`)**: Tracks briefs executed, fixes applied, verifications, 2-strike breakers triggered, secrets redacted, and estimated turns saved in `.bridge/metrics.json` (100% local, zero telemetry).
- **KV-Cache Guard**: Keeps `GEMINI.md` / `CLAUDE.md` static and enforces a `< 25`-line rule file (`.agents/rules/bridge-cache-guard.md`) so prompt caches aren't invalidated mid-session.
- **Bounded Payloads**: `pack-context` defaults to `8,000` chars and `pack-error` to `6,000` chars so pastes stay clean and high-signal.

### Zero-Dependency CLI & Reliability (`agy-looper`)
- **Pure Python 3.10+ Stdlib**: Zero external `pip` dependencies (`dependencies = []`). Works in offline or restricted environments.
- **Self-Contained `.bridge/run.py` Launcher**: Every `init` writes a local fallback runner so IDE agents never waste turns hitting `command not found` even without `pipx` or `uv`.
- **Smart Entry-Point Auto-Discovery**: When `pack-context` is run without `--files`, it automatically detects common project entry points (`src/`, `app/`, `package.json`, `pyproject.toml`, etc.) alongside the gitignore-aware file tree.
- **Complete Failure Capture (`pack-error`)**: Collects `--log` tails (handling UTF-8 and Windows PowerShell UTF-16 BOM logs) or runs `--cmd` with a **60s default timeout**, combines `git diff HEAD` (staged + unstaged), discovers nested untracked folders (`git ls-files --others`), and extracts line-windowed source excerpts referenced in tracebacks (with automatic entry-point fallback in non-git folders).
- **Dual-Transport (`pull-brief` / `pull-fix`)**: Auto-detects direct disk writes in `.bridge/` from **Gemini Desktop Task Folder Mode** (via SHA-256 sync ledger + `--disk` flag) AND unwraps ```` ````markdown ````, ```` ```markdown ````, or plain ```` ``` ```` clipboard blocks from Gemini Web. Also saves `.bridge/PROJECT_CONTEXT.md` and `.bridge/REVIEW_PACKET.md` for zero-paste Folder Mode reads.
- **Environment Diagnostics (`doctor`)**: Verifies Python version, global/local CLI paths, clipboard backend, Git status, `.bridge/` health, installed IDE profiles, and `.gitignore` protections in one command.
- **Cross-Platform + Headless Transport**: Auto-detects PowerShell/`clip` (Windows), `pbcopy`/`pbpaste` (macOS), and `wl-copy`/`xclip`/`xsel` (Linux); supports `--osc52` (auto-enabled on SSH TTY) and `--out` / `--file` file fallback.

### Security & Secret Protection
- **Hard-Excluded Sensitive Paths**: `.env`, `.env.*`, `*.pem`, `*.key`, `*credentials*`, and SSH keys are never read by `pack-context`, `pack-error` untracked excerpts, or tracked `git diff` hunks.
- **Automatic Secret Redaction**: Masks Google API keys (`AIza...`), GitHub tokens (`ghp_...`, `github_pat_...`), OpenAI/Anthropic/Stripe keys (`sk-...`), AWS keys (`AKIA...`/`ASIA...`), PEM private keys, `Bearer`/`Basic` auth headers, URI credentials (`user:pass@`), and `API_KEY` / `SERVER_KEY` / `ACCESS_KEY` / `SIGNING_KEY` / `ENCRYPTION_KEY` / `SECRET` / `TOKEN` / `PASSWORD` assignments.

### Multi-Agent & Natural-Language Support
- **4 IDE Targets + `all`**: Generates modern skills, rules, and commands natively (no deprecated `.agents/workflows/` nag in Antigravity) for **Antigravity** (`agy`), **Claude Code** (`claude`), **Cursor** (`cursor`), and **Codex** (`codex`).
- **Plain-Language + Slash Triggers**: Works via natural phrases (*"Prepare project context for Gemini"*, *"Execute this brief from my clipboard"*, *"Apply this fix from my clipboard"*, *"Check if gemini-agy-looper is ready"*) or `/bridge-context`, `/bridge-exec`, `/bridge-fix`.
- **Non-Destructive & Git-Safe**: `init` preserves existing files unless `--force` is passed, and appends `.bridge/ERROR_PACKET.md`, `.bridge/last_run.log`, and `.bridge/run.py` to `.gitignore`.

---

## Honest Pros & Cons

| Pros | Cons / Trade-offs |
| :--- | :--- |
| **Zero MCP & token bloat**: No background MCP server injecting dozens of tool schemas into every turn. | **One manual copy-paste step**: Deliberately uses clipboard/`--file` handoff instead of zero-click browser automation (`Ctrl+V` -> Copy -> paste prompt). |
| **Saves real IDE quota**: Replaces multi-turn repo exploration with 1 brief and stops 10-turn debug spirals at 2 fails. | **Scoped visibility for Gemini Web**: Gemini only sees `STATE.md`, diffs, and selected files—huge monorepos may need an explicit `pack-context --files ...` pass. |
| **Uses your existing web subscription**: No extra OpenAI/Gemini API billing required. | **Hard character caps (`6k`–`8k` chars)**: Protects token budgets and web paste limits, meaning very verbose logs are tailed to the last 60 lines. |
| **Safe & ToS-compliant**: No headless browser scraping, session hijacking, or CAPTCHA/ban risk. | **Requires Python 3.10+ locally** (and PowerShell/`pbcopy`/`xclip`/`wl-copy`, or `--osc52`/`--file` over headless SSH). |
| **Defense-in-depth secret redaction**: Blocks `.env`/key files and masks leaked tokens before anything enters your clipboard. | **Best on multi-file work & stubborn bugs**: Overkill for trivial 1-line UI tweaks (use AGY directly via Fast Lane for those). |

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
- *"Prepare project context for Gemini."* (packs repo tree + AST skeletons / key files, redacted)
- *"Execute this brief from my clipboard."* (pulls & unwraps brief, runs `verify`)
- *"Apply this fix from my clipboard."* (pulls & applies root-cause patch, runs `verify`)
- *"Siapkan review untuk Gemini."* / *"Prepare review for Gemini."* (runs `pack-state --review` for post-build consultation & revisions)
- *"Pack state for handoff."* (copies `STATE.md` + `git status` for a fresh chat)
- *"Show bridge stats."* / *"Copy Gemini skill to clipboard."* (runs `stats` / `skill`)

---

## Further Reading & Tests

- [Full CLI Reference, Manual Install, Secret Redaction, Transport & Troubleshooting](docs/CLI.md)
- Run tests locally: `python -m unittest discover -s tests -v` (verified across Ubuntu & Windows on Python 3.10–3.13)
- License: [MIT](LICENSE)
