# gemini-agy-looper

[![CI](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml/badge.svg)](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Stop burning **Antigravity (AGY)** quota on broad repo scans and 10-turn terminal debug loops. **`gemini-agy-looper`** turns **Gemini** (Desktop Task or Web) into your system architect and root-cause debugger while **AGY** (or Claude Code / Cursor / Codex) executes focused edits over a deterministic `.bridge/` contract—with **zero MCP bloat**, **zero extra API keys**, and **zero external pip dependencies**.

> **Tested & Verified:** `0` pip dependencies (pure Python 3.10+ stdlib), `11` subcommands, `16` language skeleton extractors, `27/27` unit tests, CI-verified across Ubuntu & Windows (Python 3.10–3.13).

## Why Developers Switch to `gemini-agy-looper`

| Superpower | What It Solves | How It Works |
| :--- | :--- | :--- |
| **Zero-Paste Folder Mode + Web Fallback** | Eliminates manual copy-paste on Gemini Desktop while still supporting Gemini Web & SSH | Auto-detects direct disk writes via `.bridge/sync.json` SHA-256 hashes, with 4-backtick clipboard + OSC52 fallback |
| **Bulletproof `.bridge/` OS Isolation** | Prevents attached folder LLMs from reading `.env`, keys, or proprietary source | Attach **only `.bridge/`** in Gemini `Folder` Mode—secrets sit outside the sandbox while packets & briefs sync cleanly |
| **Mechanical 2-Strike Circuit Breaker** | Stops IDE agents from burning 10–15 turns guessing on broken code | `verify` tracks `.bridge/strikes.json`, stops at Strike `2` (`exit 2`), and auto-generates redacted `ERROR_PACKET.md` |
| **Pre-Edit Snapshot `rollback`** | Lets you experiment without fear—even in folders without `git init` | Every `pull-brief` / `pull-fix` snapshots target files + `STATE.md` to `.bridge/snapshots/latest/` for 1-command undo |
| **16-Language AST/Regex Skeletons** | Fits whole multi-file architectures inside strict prompt budgets | Compresses `.py` (AST) & `.ts`/`.tsx`/`.js`/`.go`/`.rs`/`.prisma`/`.sql`/`.vue`/`.svelte`/`.java`/`.rb`/`.php` with `~N tokens` telemetry |
| **Deep Crash & Log Intelligence** | Fixes Windows PowerShell log corruption, untracked blind spots & stale bytecode | Smart UTF-16 BOM decoding, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=.` normalization, `git diff HEAD` + line-window traceback extraction |
| **Zero-Trust Secret Redaction** | Stops accidental credential leaks when sending error logs or code snippets | Hard-excludes `.env*`/`*.pem`/`*.key`/`*credentials*` (even in diff hunks) + masks API/AWS/JWT/server/signing keys |
| **Proactive Post-Build Review Loop** | Guides beginners smoothly after code compiles instead of stopping cold | After `verify` passes, prompts a Fast-Lane tweak or `pack-state --review` into Gemini `Mode 3` + tracks saved turns in `stats` |

Works cleanly across **full-stack web apps, REST/GraphQL backends, CLI tools, data/Python pipelines, database migrations, refactors, and test suites**.

---

## Which Mode Should You Use? (Auto-Detected)

| Your Setup | Mode Used | Experience |
| :--- | :--- | :--- |
| **Gemini Desktop App (Task Mode)** with **`Folder`** | **Folder Mode (Zero Copy-Paste)** | Attach **only `.bridge/`** (recommended when `.env`/secrets exist—100% OS-isolated!) or your project root. Gemini reads redacted `.bridge/` packets & writes `EXECUTION_BRIEF.md` / `FIX_BLUEPRINT.md` **straight to disk**. |
| **Gemini Web** (`gemini.google.com`), Google Workspace, Linux, or SSH | **Clipboard Mode (1-Click Copy/Paste)** | `pack-*` copies secret-redacted packets to your clipboard; Gemini replies in a 4-backtick Copy button block; `pull-*` unwraps it cleanly. |

Both modes share the exact same plain-English commands in AGY—switch between them anytime with zero reconfiguration.

> **Security FAQ — "Wait, can Gemini read my `.env` or confidential files in Folder Mode?"**
> Honest answer: `.geminiignore` (auto-created by `init`) and `SKILL.md` rules guide Gemini tools, **but prompt rules alone are not an OS sandbox** if you attach your entire project root.
> **The 100% Bulletproof Fix:** Attach **ONLY your project's `.bridge/` subfolder** (`your-project/.bridge/`) in Gemini's `Folder` picker instead of the project root!
> - `.env`, `*.pem`, `*.key`, and `credentials.json` live **outside `.bridge/`**, so Gemini physically cannot reach them.
> - You still keep **zero copy-paste**: AGY writes redacted `PROJECT_CONTEXT.md`, `ERROR_PACKET.md`, and `REVIEW_PACKET.md` into `.bridge/`, and Gemini writes `EXECUTION_BRIEF.md` / `FIX_BLUEPRINT.md` straight back into `.bridge/`.

---

## The Optimal Workflow: Step-by-Step (Beginner Friendly)

Total one-time setup takes under **2 minutes**. You never have to memorize terminal commands—just speak normally to AGY.

### Step 0: One-Time Setup

1. **Install & initialize with 1 prompt inside AGY** (open your project folder in Antigravity, Claude Code, or Cursor and paste this):
   > *"Install `https://github.com/adamfadhlurahman/gemini-agy-looper.git` globally (use `pipx` or `uv` if available, otherwise run `pip install --no-deps git+https://github.com/adamfadhlurahman/gemini-agy-looper.git` or clone into `~/.tools/gemini-agy-looper` — never inside this project folder) and initialize it in this project."*
   *(Prefer manual commands? See [docs/CLI.md](docs/CLI.md). Every initialized project also gets `.bridge/run.py`, so AGY never fails with `command not found`.)*
2. **Add the Architect Skill to Gemini**:
   - Tell AGY: *"Copy the Gemini architect skill to my clipboard"* (or run `agy-looper skill`).
   - Open Gemini -> **Customize -> Skills**, create/import `agy-architect`, and paste (`Ctrl+V`).
   - **Don't see a Skills menu?** Create a **Custom Gem** (or open a fresh Gemini chat) and paste [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) as instructions.

---

### Step 1: Plan Your Build in Gemini (Architect Phase)

- **New project from scratch:**
  - *(Folder Mode)* Click **Folder** in Gemini and attach your project folder.
  - Type what you want to build:
    > `/agy-architect Build a personal finance tracker with dark mode, split-bill math, unit tests, and CSV export.`
- **Existing project:**
  - First tell AGY: *"Prepare project context for Gemini."*
  - AGY generates a compact repo tree + AST/signature skeletons (secrets redacted), writes `.bridge/PROJECT_CONTEXT.md`, and copies it to your clipboard.
  - In **Folder Mode**, just ask Gemini directly (it reads `.bridge/PROJECT_CONTEXT.md`). In **Web Mode**, press `Ctrl+V` before your prompt.
- **Result:**
  - **Folder Mode:** Gemini writes `.bridge/EXECUTION_BRIEF.md` straight into your project folder.
  - **Web Mode:** Gemini outputs a single 4-backtick brief block (`< 1,500` tokens). Click **Copy**.

---

### Step 2: Build & Auto-Verify in AGY (Execution Phase)

1. Switch to **AGY** (tip: pick **Orchestrator** or **Flash** mode—the heavy architecture work is already done in the brief).
2. Say simply:
   > *"Execute brief"* (or run `/bridge-exec`)
3. **What happens automatically:**
   - `agy-looper pull-brief` detects whether Gemini wrote directly to `.bridge/EXECUTION_BRIEF.md` (**Folder Mode**) or copied to your clipboard (**Web Mode**).
   - AGY edits **only** the listed `## Target Files` and updates `.bridge/STATE.md` (`<= 40` lines), leaving `GEMINI.md` / `CLAUDE.md` untouched to preserve prompt KV cache.
   - AGY runs **`agy-looper verify`**, which executes `## Verification Command`, catches out-of-scope file edits, and enforces the **2-Strike Circuit Breaker** mechanically.

> **Fast Lane Rule (Save Even More Time):** For tiny tweaks (*"make the button blue"*, *"fix typo"*), don't go back to Gemini—just ask **AGY** directly. The 2-Strike Circuit Breaker still protects you automatically.

---

### Step 3: 2-Strike Auto-Stop -> Root-Cause Fix in Gemini (Debug Phase)

If verification fails **2 times in a row** on the same issue, **`agy-looper verify` stops automatically (exit code `2`)** instead of burning 8–15 turns guessing:

1. It saves clean UTF-8 logs to `.bridge/last_run.log`, extracts git diffs + untracked code + traceback file line-windows, hard-excludes `.env`/keys, masks secrets, writes `.bridge/ERROR_PACKET.md`, and copies it to your clipboard.
2. Switch back to **Gemini**:
   - **Folder Mode:** Type *"Fix the error in `.bridge/ERROR_PACKET.md`"*. Gemini reads it and writes `.bridge/FIX_BLUEPRINT.md` straight to disk.
   - **Web Mode:** Press `Ctrl+V`, then click **Copy** on the 4-backtick fix blueprint (`< 1,000` tokens).
3. Switch to **AGY** and say:
   > *"Apply fix"* (or run `/bridge-fix`)
   AGY patches only the target files and re-runs `verify` until green.

---

### Step 4: Proactive Review, Revisions & Clean Handoff

Once tests pass, AGY doesn't leave beginners guessing what to do next—it proactively offers two clear options:

- **Tiny polish / copy change (Fast Lane):** Ask AGY right in the same chat.
- **Full review or bigger revision with Gemini:** Tell AGY:
  > *"Prepare review for Gemini"* *(Indonesian `"siapkan review untuk Gemini"` also works)*
  AGY runs `pack-state --review`, saving `.bridge/REVIEW_PACKET.md` (with `STATE.md`, diff stats, and redacted skeletons of changed files) and copying it to your clipboard.
  - **Folder Mode:** Tell Gemini *"Review `.bridge/REVIEW_PACKET.md` and suggest improvements"*.
  - **Web Mode:** Press `Ctrl+V` in Gemini and write your feedback.
- **Long session reset:** Say *"Pack state for handoff"* before opening a fresh chat so the next session resumes cleanly with zero re-scanning.

---

## Workflow Architecture (`.bridge/` Contract)

```mermaid
flowchart LR
    CTX["pack-context --skeleton<br/>(.bridge/PROJECT_CONTEXT.md + Clipboard)"] -->|"Folder read OR Ctrl+V"| GEM["Gemini<br/>(/agy-architect)"]
    GEM -->|"Folder write OR Copy -> pull-brief"| BRIEF[".bridge/EXECUTION_BRIEF.md"]
    BRIEF -->|"/bridge-exec"| IDE["IDE Agent<br/>(agy-bridge Skill)"]
    IDE -->|"Updates (<= 40 lines)"| STATE[".bridge/STATE.md"]
    IDE -->|"agy-looper verify PASS"| REV["pack-state --review<br/>(.bridge/REVIEW_PACKET.md)"]
    REV -->|"Optional iteration"| GEM
    IDE -->|"2 consecutive fails<br/>Auto pack-error (Redacted)"| ERR[".bridge/ERROR_PACKET.md<br/>(<= 6,000 chars + Clipboard)"]
    ERR -->|"Folder read OR Ctrl+V"| GEM
    GEM -->|"Folder write OR Copy -> pull-fix"| FIX[".bridge/FIX_BLUEPRINT.md"]
    FIX -->|"/bridge-fix"| IDE
```

| File | Role | Notes |
| :--- | :--- | :--- |
| `.bridge/EXECUTION_BRIEF.md` | Goal, target files, contracts, constraints, test command | Capped at `< 1,500` tokens |
| `.bridge/STATE.md` | Rolling progress ledger (`Completed`, `Key Files`, `Decisions`, `Next`) | Hard-capped at `<= 40` lines |
| `.bridge/ERROR_PACKET.md` | Redacted log tail, git diff, untracked & traceback source windows | Capped at `<= 6,000` chars (gitignored) |
| `.bridge/FIX_BLUEPRINT.md` | Root cause diagnosis, line-level patch instructions, test command | Capped at `< 1,000` tokens |
| `.bridge/PROJECT_CONTEXT.md` | Auto-saved redacted tree + AST skeletons for Folder Mode | Capped at `<= 8,000` chars (gitignored) |
| `.bridge/REVIEW_PACKET.md` | Auto-saved post-build `STATE.md` + diff stat + changed skeletons | Capped at `<= 6,000` chars (gitignored) |

---

## Complete Feature List

### Token & Turn Optimization
- **Symmetric Skill Architecture**: Pairs [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) (Gemini Task / Web, copyable via `agy-looper skill`) with `agy-bridge` `SKILL.md` (IDE agents) over one shared contract, with 3 Gemini modes (**Plan**, **Root-Cause Debug**, **Review & Iterate**).
- **Fast Lane vs. Bridge Lane**: Keeps simple 1-file tweaks directly in AGY; delegates multi-file architecture, post-build reviews, and stubborn bugs to Gemini.
- **Mechanical 2-Strike Circuit Breaker (`verify`)**: Parses `## Verification Command` & `## Target Files` from the active brief/blueprint, tracks consecutive failures in `.bridge/strikes.json`, sets `PYTHONDONTWRITEBYTECODE=1` to prevent stale `.pyc` test races, warns on out-of-scope file drift and bloated `STATE.md` (`> 45` lines), and **auto-triggers `pack-error` on Strike 2** (exit code `2`).
- **AST & Multi-Language Skeleton Compression (`pack-context --skeleton`)**: Uses Python `ast` + stdlib regex to extract classes, functions, docstrings, exports, schemas, and routes across **16 file types** (`.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.mjs`, `.cjs`, `.go`, `.rs`, `.prisma`, `.sql`, `.vue`, `.svelte`, `.java`, `.rb`, `.php`)—fitting up to 8 key/dirty files per packet while reporting `~N tokens` (and dedicating the full remaining character budget to explicit `--files`).
- **Pre-Edit Snapshots & Instant Undo (`rollback`)**: Every `pull-brief` / `pull-fix` automatically snapshots existing target files + `STATE.md` inside `.bridge/snapshots/latest/`, so *"Undo last brief"* restores pre-edit files in one command even without Git (`rollback --list` inspects saved snapshots).
- **Cross-Platform Command Normalization**: Leading Unix-style env vars (`PYTHONPATH=. pytest`, `NODE_ENV=test npm test`) in `## Verification Command` are extracted into `env` automatically so briefs execute identically on Windows `cmd.exe`/PowerShell and Linux/macOS.
- **Proactive Next-Step Handoff (`pack-state --review`)**: `verify` and IDE agent skills prompt beginners to refine small edits locally or run `pack-state --review` (`.bridge/REVIEW_PACKET.md`) into Gemini `Mode 3` instead of stopping silently after a green build.
- **Local ROI Metrics (`stats`)**: Tracks briefs pulled, fixes applied, verifications, 2-strike breakers triggered, secrets redacted, and estimated turns avoided inside `.bridge/metrics.json` (100% local, zero network telemetry).
- **KV-Cache Guard**: Keeps `GEMINI.md` / `CLAUDE.md` static and enforces a `< 25`-line rule file (`.agents/rules/bridge-cache-guard.md`).

### Zero-Dependency CLI & Dual-Transport (`11` Subcommands)
- **Pure Python 3.10+ Stdlib**: Zero external `pip` packages (`dependencies = []`)—runs offline, inside corporate sandboxes, and without virtualenvs if Python is present.
- **Zero-Copy-Paste Folder Mode + Classic Clipboard Mode**: `pull-brief` / `pull-fix` track SHA-256 hashes in `.bridge/sync.json` so direct disk edits from **Gemini Task (`Folder`)** are auto-accepted without losing clipboard fallback (`--disk` and `--file` also supported).
- **Self-Contained `.bridge/run.py` Launcher**: Every `init` drops a local runner so IDE agents never burn turns on `command not found` even without `pipx` or `uv`.
- **Complete Failure Capture (`pack-error`)**: Automatically decodes UTF-8 and Windows PowerShell UTF-16 LE/BE BOM logs, sets a **60s default timeout** on `--cmd`, merges staged + unstaged diffs (`git diff HEAD`), discovers nested untracked files (`git ls-files --others`), and extracts line-windowed traceback files (plus entry-point fallback in non-git folders).
- **Environment Diagnostics (`doctor`)**: Audits Python, CLI paths, clipboard backend, Git status, `.bridge/` health, `STATE.md` line count, installed IDE profiles, legacy deprecated workflows, and `.gitignore` exclusions.
- **Cross-Platform + Headless Transport**: PowerShell/`clip` (Windows), `pbcopy`/`pbpaste` (macOS), `wl-copy`/`xclip`/`xsel` (Linux), automatic OSC52 over SSH TTY, and `--out`/`--file`.

### Security & Secret Protection
- **Hard-Excluded Sensitive Paths & Bridge-Only Isolation**: `.env`, `.env.*`, `*.pem`, `*.key`, `*credentials*`, and SSH keys (`id_rsa`, `id_ed25519`) are blocked from `pack-context`, `pack-error`, `pack-state --review`, and tracked diff hunks. `init` also generates `.geminiignore` automatically, and attaching **only `.bridge/`** in Gemini Task enforces hard OS-level filesystem isolation.
- **Automatic Secret Redaction**: Masks Google API keys (`AIza...`), GitHub tokens (`ghp_...`, `github_pat_...`), `sk-...` keys, AWS keys (`AKIA...`/`ASIA...`), PEM blocks, `Bearer`/`Basic` headers, URI `user:pass@`, and `API_KEY` / `SERVER_KEY` / `ACCESS_KEY` / `SIGNING_KEY` / `ENCRYPTION_KEY` / `SECRET` / `TOKEN` / `PASSWORD` assignments.

### Multi-Agent & Natural-Language Support
- **4 IDE Targets + `all`**: Generates modern skills (`SKILL.md`), rules, and commands natively (auto-archiving deprecated `.agents/workflows/` to `.bak`) for **Antigravity** (`agy`), **Claude Code** (`claude`), **Cursor** (`cursor`), and **Codex** (`codex`).
- **Plain-Language + Slash Triggers**: Supports plain English and Indonesian natural commands alongside `/bridge-context`, `/bridge-exec`, `/bridge-fix`.

---

## Honest Pros & Cons

| Pros | Cons / Trade-offs |
| :--- | :--- |
| **Zero MCP & token bloat**: No always-on MCP server injecting dozens of tool schemas into every turn. | **Manual app switch (or 1 copy-paste on Web)**: Folder Mode removes copy-paste, but you still switch between Gemini and your IDE—intentional to avoid fragile browser scraping and API billing. |
| **Saves real IDE quota**: Replaces multi-turn repo scans with 1 brief and mechanically halts 10-turn debug spirals at 2 fails. | **Scoped context for Gemini Web**: In Web Mode, Gemini only sees `STATE.md`, diffs, and up to 8 selected/skeleton files (huge monorepos may need `--files ...`). |
| **Works with your existing Gemini subscription**: No extra API keys or cloud proxy fees needed. | **Character caps (`6k`–`8k` chars)**: Protects prompt budgets and web paste limits; verbose logs are tailed to the last 60 lines. |
| **Safe & ToS-compliant**: No headless session hijacking, reverse-engineered cookies, or CAPTCHA/ban risk. | **Requires Python 3.10+ locally** (and a desktop clipboard tool, `--osc52`, or Folder Mode/`--file`). |
| **Defense-in-depth secret safety**: Hard-excludes `.env`/keys and masks leaked tokens before packets ever leave the IDE. | **Overkill for trivial 1-line tweaks**: Keep small fixes directly inside AGY via the **Fast Lane**. |

---

## How It Compares

| Capability | `gemini-agy-looper` | MCP Cloud Bridges | Repo Packers (`repomix`) | Raw Copy-Paste |
| :--- | :--- | :--- | :--- | :--- |
| **Zero API Keys & MCP Schema Bloat** | **Yes** (stdlib CLI + `.bridge/`) | Needs server + keys | Yes | Yes |
| **Zero-Paste Folder Mode + Web Fallback** | **Yes** (`.bridge/sync.json` + OSC52) | No | No | No |
| **OS-Isolated `.bridge/` Secret Boundary** | **Yes** (attach `.bridge/` only) | No | No | No |
| **Mechanical 2-Strike Circuit Breaker** | **Yes** (`verify` exits `2` + `pack-error`) | Usually no | No | No |
| **16-Language AST / Regex Skeletons** | **Yes** (`--skeleton` + token count) | Varies | Token dump / partial | No |
| **Pre-Edit Snapshot `rollback` (No Git Needed)** | **Yes** (`.bridge/snapshots/latest/`) | No | No | No |
| **Hard `.env` Exclusion + Token Redaction** | **Yes** (file + hunk + regex) | Varies | Basic / optional | No |
| **Post-Build Review & Handoff Loop** | **Yes** (`pack-state --review` + `Mode 3`) | No | No | No |

---

## Natural-Language Commands You Can Say in AGY

*(Works in both **Folder Mode** and **Clipboard Mode**—English and Indonesian phrases supported)*

- *"Initialize gemini-agy-looper in this project."*
- *"Check if gemini-agy-looper is ready."* (runs `doctor`)
- *"Prepare project context for Gemini."* (packs repo tree + AST skeletons, saves `.bridge/PROJECT_CONTEXT.md` + copies to clipboard)
- *"Execute brief."* (accepts Folder Mode `.bridge/EXECUTION_BRIEF.md` or unwraps clipboard, runs `verify`)
- *"Apply fix."* (accepts Folder Mode `.bridge/FIX_BLUEPRINT.md` or unwraps clipboard, runs `verify`)
- *"Prepare review for Gemini."* / *"Siapkan review untuk Gemini."* (runs `pack-state --review` for post-build consultation & revisions)
- *"Pack state for handoff."* (copies `STATE.md` + `git status` for a fresh chat)
- *"Undo last brief."* / *"Rollback."* (restores target files from pre-brief snapshot via `rollback`)
- *"Show bridge stats."* / *"Copy Gemini skill to clipboard."* (runs `stats` / `skill`)

---

## Further Reading & Tests

- [Full CLI Reference, Manual Install, Secret Redaction, Transport & Troubleshooting](docs/CLI.md)
- Run tests locally: `python -m unittest discover -s tests -v` (verified across Ubuntu & Windows on Python 3.10–3.13)
- License: [MIT](LICENSE)
