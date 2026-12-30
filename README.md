# gemini-agy-looper

[![CI](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml/badge.svg)](https://github.com/adamfadhlurahman/gemini-agy-looper/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/adamfadhlurahman/gemini-agy-looper?color=brightgreen)](https://github.com/adamfadhlurahman/gemini-agy-looper/releases/latest)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Stop burning **Antigravity (AGY)** quota on broad repo scans and 10-turn terminal debug loops. **`gemini-agy-looper`** turns **Gemini** (Desktop Task or Web) into your system architect, **guided SDLC project builder**, and root-cause debugger while **AGY** (or Claude Code / Cursor / Codex) executes focused edits over a hardened `.bridge/exchange/` contract—with **zero MCP bloat**, **zero extra API keys**, and **zero external pip dependencies**.

> **Tested & Verified (v1.1.0):** `0` pip dependencies (pure Python 3.10+ stdlib), `17` subcommands (including `watch`, `audit --release`/`--staged`, `hook`, `upgrade`, `handoff --fresh`), `SEC-001`–`SEC-011` checks, **15 profiles** (6 coding + **9 non-coding** with Role Contracts), **auto-detected `AVAILABLE_TOOLS.md`** (secret-free plugins/skills/MCP names), **Gemini-First Pre-Flight Rule**, `16` language skeleton extractors + 1-hop `--around`, `75/75` unit tests, and cross-platform CI (Ubuntu & Windows, Python 3.10–3.13).

## Why Developers Switch to `gemini-agy-looper`

| Superpower | What It Solves | How It Works |
| :--- | :--- | :--- |
| **Hardened `.bridge/exchange/` Isolation** | Prevents attached LLMs from reading raw logs, snapshots, `.env`, keys, or local data files | Splits `.bridge/exchange/` (redacted contracts only, safe to attach) from `.bridge/internal/` (`last_run.log`, `snapshots/`, internal JSONs) |
| **Zero-Paste Folder Mode + Web Fallback** | Eliminates manual copy-paste on Gemini Desktop while still supporting Gemini Web & SSH | Auto-detects direct disk writes via `.bridge/internal/sync.json` SHA-256 hashes, with 4-backtick clipboard + OSC52 fallback |
| **Guided SDLC Project Builder (`checklist`)** | Keeps vibe coders from skipping Architecture, Security, QA, or Deploy hygiene | Generates `.bridge/exchange/ROADMAP.md` for **6 profiles** with **progressive disclosure** (only the active phase enters context) |
| **Mechanical 2-Strike Circuit Breaker** | Stops IDE agents from burning 10–15 turns guessing on broken code | `verify` tracks `.bridge/internal/strikes.json`, stops at Strike `2` (`exit 2`), and auto-generates redacted `ERROR_PACKET.md` |
| **Pre-Edit Snapshot `rollback`** | Lets you experiment without fear—even in folders without `git init` | Every `pull-brief` / `pull-fix` snapshots target files + `STATE.md` to `.bridge/internal/snapshots/latest/` for 1-command undo |
| **16-Language AST/Regex Skeletons** | Fits whole multi-file architectures inside strict prompt budgets | Compresses `.py` (AST) & `.ts`/`.tsx`/`.js`/`.go`/`.rs`/`.prisma`/`.sql`/`.vue`/`.svelte`/`.java`/`.rb`/`.php` with `~N tokens` telemetry |
| **Deep Crash, Secret & PII Protection** | Stops accidental leaks of API keys, `.csv`/`.db` files, OS usernames & PII | Hard-excludes secrets + local data extensions, masks OS home paths, emails, phones & long IDs, and decodes UTF-16 PowerShell logs |
| **Token-Lean Ignore Automation** | Prevents Antigravity & Gemini from double-scanning internal snapshots or packets | `init` auto-updates `.gitignore`, `.geminiignore`, **and `.antigravityignore`** (plus migrates legacy flat `.bridge/` layouts) |

Works cleanly across **full-stack web apps, REST/GraphQL backends, CLI tools, mobile apps, data/AI pipelines, and static landing sites**.

---

## Which Mode Should You Use? (Auto-Detected)

| Your Setup | Mode Used | Experience |
| :--- | :--- | :--- |
| **Gemini Desktop App (Task Mode)** with **`Folder`** | **Folder Mode (Zero Copy-Paste)** | Attach **only `.bridge/exchange/`** (recommended—100% OS-isolated from `.env`, raw logs, snapshots & data files!). Gemini reads redacted packets + active roadmap & writes `EXECUTION_BRIEF.md` / `FIX_BLUEPRINT.md` **straight to disk**. |
| **Gemini Web** (`gemini.google.com`), Google Workspace, Linux, or SSH | **Clipboard Mode (1-Click Copy/Paste)** | `pack-*` copies secret/PII-redacted packets to your clipboard; Gemini replies in a 4-backtick Copy button block; `pull-*` unwraps it cleanly. |

Both modes share the exact same plain-English commands in AGY—switch between them anytime with zero reconfiguration.

> **Security FAQ — "Can Gemini read my `.env`, raw logs, or `.csv`/`.db` files in Folder Mode?"**
> Attach **ONLY `<project>/.bridge/exchange/`** in Gemini's `Folder` picker instead of the project root or `.bridge/`:
> - `.env`, `*.pem`, `*.key`, `*credentials*`, `*.csv`, `*.xlsx`, `*.pdf`, `*.db`/`*.sqlite*`, **plus `.bridge/internal/` (`last_run.log` & `snapshots/`)** all sit **outside `.bridge/exchange/`**, so Gemini physically cannot reach them.
> - You still keep **zero copy-paste**: AGY writes redacted `PROJECT_CONTEXT.md`, `ERROR_PACKET.md`, and `REVIEW_PACKET.md` into `.bridge/exchange/`, and Gemini writes `EXECUTION_BRIEF.md` / `FIX_BLUEPRINT.md` straight back into `.bridge/exchange/`.

---

## The Optimal Workflow: Step-by-Step (Beginner Friendly)

Total one-time setup takes under **2 minutes**. You never have to memorize terminal commands—just speak normally to AGY.

### Step 0: One-Time Setup

1. **Install & initialize with 1 prompt inside AGY** (open your project folder in Antigravity, Claude Code, or Cursor and paste this):
   > *"Install `https://github.com/adamfadhlurahman/gemini-agy-looper.git` globally (use `pipx` or `uv` if available, otherwise run `pip install --no-deps git+https://github.com/adamfadhlurahman/gemini-agy-looper.git` or clone into `~/.tools/gemini-agy-looper` — never inside this project folder) and initialize it in this project."*
   *(Already on an older v0.2 layout? Running `init` automatically migrates flat `.bridge/*` files into `.bridge/exchange/` and `.bridge/internal/` and populates `.antigravityignore`.)*
   *(Prefer manual commands? See [docs/CLI.md](docs/CLI.md). Every initialized project keeps a thin `.bridge/run.py` shim so AGY never fails with `command not found`.)*
2. **Add the Architect Skill to Gemini**:
   - Tell AGY: *"Copy the Gemini architect skill to my clipboard"* (or run `agy-looper skill`).
   - Open Gemini -> **Customize -> Skills**, create/import `agy-architect`, and paste (`Ctrl+V`).
   - **Don't see a Skills menu?** Create a **Custom Gem** (or open a fresh Gemini chat) and paste [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) as instructions.

---

### Step 1: Plan (or Follow the Guided SDLC Roadmap) in Gemini

- **New project from scratch (Guided Builder):**
  - Tell AGY: *"Create a roadmap checklist for a web-fullstack app"* (or run `agy-looper checklist --profile <profile>`).
  - Pick from **6 adaptive profiles**: `web-fullstack`, `api-backend`, `cli-script`, `mobile-app`, `data-ai`, or `landing-static` (lean—skips DB/auth boilerplate).
  - *(Folder Mode)* Click **Folder** in Gemini and attach **`.bridge/exchange/`**.
  - Tell Gemini:
    > `@agy-architect Guide me through the active phase in ROADMAP.md to build a personal finance tracker with dark mode, split-bill math, unit tests, and CSV export.`
  - Gemini guides you phase by phase (Discovery -> Architecture -> Hygiene -> **Security & Privacy** -> Vertical-Slice Build -> **QA & UX** -> Deploy -> Launch), only loading the **active phase** so tokens stay minimal.
- **Existing project:**
  - Tell AGY: *"Prepare project context for Gemini."*
  - AGY generates a compact repo tree + AST/signature skeletons + active roadmap phase (secrets, local data files, OS usernames & PII redacted), writes `.bridge/exchange/PROJECT_CONTEXT.md`, and copies it to your clipboard.
- **Result:**
  - **Folder Mode:** Gemini writes `.bridge/exchange/EXECUTION_BRIEF.md` straight to disk.
  - **Web Mode:** Gemini outputs a single 4-backtick brief block (`< 1,500` tokens). Click **Copy**.

---

### Step 2: Build & Auto-Verify in AGY (Execution Phase)

1. Switch to **AGY** (tip: pick **Orchestrator** or **Flash** mode—the heavy architecture work is already done in the brief).
2. Say simply:
   > *"Execute brief"* (or run `/bridge-exec`)
3. **What happens automatically:**
   - `agy-looper pull-brief` detects whether Gemini wrote directly to `.bridge/exchange/EXECUTION_BRIEF.md` (**Folder Mode**) or copied to your clipboard (**Web Mode**), and saves pre-edit rollback snapshots in `.bridge/internal/snapshots/latest/`.
   - AGY edits **only** the listed `## Target Files` and updates `.bridge/exchange/STATE.md` (`<= 40` lines), leaving `GEMINI.md` / `CLAUDE.md` untouched to preserve prompt KV cache.
   - AGY runs **`agy-looper verify`**, saving raw logs to `.bridge/internal/last_run.log`, checking out-of-scope file drift, and enforcing the **2-Strike Circuit Breaker** mechanically.

> **Fast Lane Rule:** For tiny tweaks (*"make the button blue"*, *"fix typo"*), don't go back to Gemini—just ask **AGY** directly. The 2-Strike Circuit Breaker still protects you automatically.

---

### Step 3: 2-Strike Auto-Stop -> Root-Cause Fix in Gemini (Debug Phase)

If verification fails **2 times in a row** on the same issue, **`agy-looper verify` stops automatically (exit code `2`)** instead of burning 8–15 turns guessing:

1. It decodes UTF-8/UTF-16 logs from `.bridge/internal/last_run.log`, extracts git diffs + untracked code + traceback file line-windows, hard-excludes `.env`/keys/data files, masks secrets/OS usernames/PII, writes `.bridge/exchange/ERROR_PACKET.md`, and copies it to your clipboard.
2. Switch back to **Gemini**:
   - **Folder Mode:** Type *"Fix the error in `ERROR_PACKET.md`"*. Gemini writes `FIX_BLUEPRINT.md` straight back into `.bridge/exchange/`.
   - **Web Mode:** Press `Ctrl+V`, then click **Copy** on the 4-backtick fix blueprint (`< 1,000` tokens).
3. Switch to **AGY** and say:
   > *"Apply fix"* (or run `/bridge-fix`)
   AGY patches only the target files and re-runs `verify` until green.

---

### Step 4: Proactive Review, Checklist Progress & Clean Handoff

Once tests pass, AGY proactively offers two clear options:

- **Tiny polish / copy change (Fast Lane):** Ask AGY right in the same chat.
- **Full review or bigger revision with Gemini:** Tell AGY:
  > *"Prepare review for Gemini"* *(Indonesian `"siapkan review untuk Gemini"` also works)*
  AGY runs `pack-state --review`, saving `.bridge/exchange/REVIEW_PACKET.md` and copying it to your clipboard.
- **Mark roadmap progress:** Say *"Mark P0.1 done"* (runs `agy-looper checklist --check P0.1`), keeping the next phase ready without bloating context.
- **Long session reset (1-Phrase Seamless Handoff, v0.7.1):** In Gemini Task Folder Mode, just say *"Save handoff"* right inside the long chat (zero bounce to AGY!). Gemini writes `.bridge/exchange/HANDOFF_LATEST.md` (`Locked Session Notes`, `Dead Ends / Already Tried`, `Non-Goals`, `Next Step`), then open a New Chat, attach `.bridge/exchange/`, and say *"Resume"*. AGY's `agy-looper handoff` preserves those sections automatically while merging fresh `STATE.md`/git/strikes (pass `--fresh` only to clear old notes).

---

## Workflow Architecture (`.bridge/` Split Contract)

```mermaid
flowchart LR
    CTX["pack-context --skeleton<br/>(.bridge/exchange/PROJECT_CONTEXT.md + Clipboard)"] -->|"Attach exchange/ OR Ctrl+V"| GEM["Gemini<br/>(@agy-architect + ROADMAP)"]
    GEM -->|"Folder write OR Copy -> pull-brief"| BRIEF[".bridge/exchange/EXECUTION_BRIEF.md"]
    BRIEF -->|"/bridge-exec"| IDE["IDE Agent<br/>(agy-bridge Skill)"]
    IDE -->|"Updates (<= 40 lines)"| STATE[".bridge/exchange/STATE.md"]
    IDE -->|"agy-looper verify PASS"| REV["pack-state --review<br/>(.bridge/exchange/REVIEW_PACKET.md)"]
    REV -->|"Optional iteration"| GEM
    IDE -->|"2 consecutive fails<br/>Auto pack-error (Redacted)"| ERR[".bridge/exchange/ERROR_PACKET.md<br/>(<= 6,000 chars + Clipboard)"]
    ERR -->|"Folder read OR Ctrl+V"| GEM
    GEM -->|"Folder write OR Copy -> pull-fix"| FIX[".bridge/exchange/FIX_BLUEPRINT.md"]
    FIX -->|"/bridge-fix"| IDE
```

| Path | Role | Exposed to Gemini? |
| :--- | :--- | :--- |
| `.bridge/exchange/EXECUTION_BRIEF.md` | Goal, target files, contracts, constraints, test command (`< 1,500` tokens) | **Yes** |
| `.bridge/exchange/STATE.md` | Rolling progress ledger (`<= 40` lines) | **Yes** |
| `.bridge/exchange/ROADMAP.md` | Optional 8-phase SDLC checklist (6 adaptive profiles; active phase only injected) | **Yes** |
| `.bridge/exchange/ERROR_PACKET.md` | Redacted log tail, diff, untracked & traceback source windows (`<= 6,000` chars) | **Yes** |
| `.bridge/exchange/FIX_BLUEPRINT.md` | Root cause diagnosis, patch instructions, test command (`< 1,000` tokens) | **Yes** |
| `.bridge/exchange/PROJECT_CONTEXT.md` | Redacted repo tree + AST skeletons + active roadmap phase (`<= 8,000` chars) | **Yes** |
| `.bridge/exchange/REVIEW_PACKET.md` | Post-build `STATE.md` + diff stat + changed skeletons (`<= 6,000` chars) | **Yes** |
| `.bridge/internal/last_run.log` | Raw unredacted `verify` output before redaction | **No (Isolated)** |
| `.bridge/internal/snapshots/latest/` | Raw pre-brief/pre-fix rollback file copies | **No (Isolated)** |
| `.bridge/internal/*.json` | `strikes.json`, `metrics.json`, `sync.json` | **No (Isolated)** |
| `.bridge/run.py` | Thin local CLI shim so `python .bridge/run.py` always works | **No (Outside `exchange/`)** |

---

## Complete Feature List

### Gemini-First Rule, Auto Tool Discovery & 9 Non-Coding Profiles (`v1.1.0`)
- **Gemini-First Pre-Flight Rule + Reverse Quota Guardrail**: Gemini stays read-only on source code while actively producing non-code inputs **first** (initial web images saved straight to target `public/images/` or `assets/`, inline `<svg>`, UX copy/i18n, web/API docs research, seed JSON, SQL drafts, regex/Excel formulas, scripts/SRT, docs/slide copy, and CI/Dockerfile drafts). If a brief still asks AGY to generate un-staged assets/copy/research, AGY pauses in 1 line to protect quota.
- **Zero-Setup `AVAILABLE_TOOLS.md` Discovery**: `init` and `upgrade` automatically scan installed AGY/Claude/Cursor plugins, standalone skills, workspace-local skills, and **`mcpServers` key names only** (never reads `env`, `args`, `headers`, tokens, or OS usernames) into gitignored `.bridge/exchange/AVAILABLE_TOOLS.md` (`<= 60` lines; opt out via `--no-tools`; refresh via `pack-context --refresh-tools`). `pack-context` injects only the **top 12 profile-relevant tools** so token usage stays lean.
- **15 Balanced Profiles (6 Coding + 9 Non-Coding with Role Contracts)**: `creative-media`, `docs-office`, `research-academic`, `spreadsheet-ops`, `content-marketing`, `knowledge-notes`, `automation-nocode`, `writing-publishing`, and `education-course`. Every non-coding profile ships a tailored 5-phase roadmap, smart auto-detection, dedicated `Mandatory Gate`, and explicit `Gemini Owns` / `AGY Owns` Role Split in `STYLE_LOCK.md` (`<= 40` lines).

### Non-Coding Lean Mode: Video, Design & Office Docs (`v1.0.0`)
- **2 New Non-Coding Profiles (`creative-media` & `docs-office`)**: Auto-detected when no coding manifest is present (with explicit Turn-1 choice on empty folders). Stores `Profile: <name>` in `STATE.md`, skips `SEC-001..011` / `git init` / `Phase 3 Security` noise, switches `EXECUTION_BRIEF.md` to **5 lean blocks** (`Goal`, `Out of Scope`, `Inputs & Outputs`, `Creative / Quality Spec`, `Verify`), and swaps `DESIGN_TOKENS.md` for **`STYLE_LOCK.md`** (`<= 40` lines).
- **Split Secret vs Document Boundary**: Secrets (`.env*`, keys, `*credentials*`) and raw DBs (`.db`, `.sqlite*`, `.parquet`, `.dump`, `.bak`) remain **strictly blocked in every profile**. Working documents (`.pdf`, `.docx`, `.pptx`, `.xlsx`, `.csv`, `.tsv`, `.srt`) stay readable inside `docs-office` & `creative-media` (with a clear privacy reminder).
- **Non-Git `REVIEW_PACKET.md` Deltas + Dual Auditor Gates**: Non-Git folders now track file deltas + human sizes (`qc/preview.mp4 (10.1 MB) [new]`) instead of empty lists. Mode 3 enforces **Perceptual / End-User Gate** + **Target-App Reality Check** (`VERIFIED_LOCAL` vs `APPROVED_SHIP`), plus **`Creative Micro-Fix`** (`< 400` tokens) for quick visual/timing tweaks.
- **Canonical `Loop: #NN` Deduper**: Automatically merges duplicate/markdown `Loop:` lines into one single sequential counter across `STATE.md` and every handoff packet.

### Safe Hybrid Watch Mode & Brownfield Adoption (`v0.9.0`)
- **Manual vs Safe Watch Choice Gate (`agy-looper watch`)**: Choose freely before starting (and switch anytime mid-project):
  - **Manual Copy-Paste (`Mode: manual`, default)**: Lowest quota risk, full human confirmation before every edit, works on Gemini Web/SSH/all IDEs.
  - **Safe Watch Mode (`agy-looper watch`, Folder Mode)**: 100% legal local file watcher (SHA-256 + debounce, zero UI scraping or ToS risk). Default `--exec none` auto-pulls, snapshots, notifies & copies trigger prompt; opt-in `--exec agy` runs official sandboxed `agy -p` (**never** `--dangerously-skip-permissions`), pauses on sensitive auth/RLS/payment/dependency briefs & Strike 2, and pauses every **`--max-runs 3`** asking **`[w]` stay in watch (+3 runs)** or **`[m]` switch to manual**.
- **Brownfield / Mid-Project / Already-Released Safety (`init --no-roadmap`)**: `init` automatically detects existing Git commits or source files, never modifies app code, recommends starting on a clean branch + baseline `audit` + `--skeleton`/`--around` context, and lets you skip Phase 0-7 `ROADMAP.md` clutter via `--no-roadmap`.

### Guided SDLC, Role Separation, Pre-Commit & Context Neighborhood (v0.3.0 – v0.6.0)
- **Pre-Commit Security Hook (`audit --staged` & `hook`, v0.6.0)**: Non-destructive marker-bounded `.git/hooks/pre-commit` (`install` / `uninstall` / `status`, `--strict`) blocking secrets and high-severity flaws before commit while preserving existing user hooks.
- **1-Hop Context Neighborhood (`pack-context --around` & `--changed`, v0.6.0)**: Pulls target files plus 1-hop forward imports and reverse callers as compact skeletons (accurate Python AST & JS/TS/Vue/Svelte with `@/` alias; best-effort Dart/PHP/Rust), or focuses strictly on modified Git files.
- **Branch-Mismatch Guard & Non-Destructive `upgrade` (v0.6.0)**: Tracks `Branch:` in `STATE.md` to warn on branch switches (`--strict-branch` exits `3`), and `agy-looper upgrade` (`--agent auto`, `--dry-run`) refreshes skills/rules without ever overwriting `STATE.md`, `ROADMAP.md`, `DESIGN_TOKENS.md`, or active briefs.
- **UI `DESIGN_TOKENS.md` (`<= 40` lines) & Live Schema Pointer (v0.6.0)**: Auto-created only for UI profiles (`web-fullstack`, `mobile-app`, `landing-static`) and injected into context once populated; DB/API schemas use live path pointers in `STATE.md` instead of duplicate `SCHEMA.md` files.
- **Go-Live Readiness Gate (`audit --release`, v0.8.0)**: Prints a plain-language **`GREEN` / `YELLOW` / `RED`** scorecard before deploy checking `SEC-001`–`SEC-011`, Git init, pre-commit hook status, and whether `ROADMAP.md` Phase 3 (Security) & Phase 5 (QA) are complete.
- **Built-in Security & Reliability Scanner (`audit`, v0.5.0–v0.8.0)**: Zero-dependency static scanner (`SEC-001`–`SEC-011`) catching client-exposed secret env vars, tracked `.env` files, Supabase-aware missing RLS / `USING (true)` policies, hardcoded secrets, dangerous execution/XSS/SQLi patterns, `DEBUG = True` / wildcard CORS + credentials, missing Git/`.env.example`, new dependency diffs (anti-slopsquatting), **env-var drift vs `.env.example` (`SEC-009`, keys only)**, **silent empty `catch`/`except: pass` (`SEC-010`)**, and **hardcoded `localhost`/`127.0.0.1` URLs (`SEC-011`)**. Fast dev-time hygiene check (not a replacement for Semgrep/CodeQL/Sentry/load testing).
- **1-Hop Caller Regression Warning & Plain-Language Error Hints (v0.8.0)**: `verify` warns when other files import modified `## Target Files` (reusing `resolve_neighborhood()`), and both `verify` & `ERROR_PACKET.md` attach deterministic 1-line hints for 12 common failures (`EADDRINUSE`, `CORS`, `RLS`, `401`, `Hydration failed`, `ModuleNotFoundError`, `ECONNREFUSED`, etc.).
- **Strict Role Separation & Formal Auditor (v0.5.0)**: Gemini Task/Web stays read-only on source code (ideator, adaptive infra Decision Gate, and formal auditor emitting `VERDICT: APPROVED` / `CHANGES_REQUESTED`); IDE agents remain the sole code executors with Fast-Lane Security Exclusion, Anti-Slopsquatting, and Destructive Prod Guardrails.
- **Auto-Detected Profiles (`--profile auto`, v0.5.0)**: Detects the closest roadmap profile from project files on `init` or `checklist`.
- **1-Phrase Seamless Session Handoff & Resume (`handoff`, v0.7.1)**: No `/compact` in Gemini Task? Just say *"Save handoff"* in Gemini Task (writes `HANDOFF_LATEST.md` directly in Folder Mode with `Locked Session Notes`, `Dead Ends / Already Tried`, `Non-Goals`, and `Next Step`), then open a New Chat and say *"Resume"*. `agy-looper handoff` automatically preserves those chat notes when refreshing `STATE.md`, strikes, and git snapshot (secret/PII-redacted; `--fresh` clears old notes).
- **6 Adaptive Profiles (`checklist`)**: Tailored phase-by-phase checklists for `web-fullstack`, `api-backend`, `cli-script`, `mobile-app`, `data-ai`, and `landing-static` (lean mode omits DB/auth bloat).
- **8 Professional Phases**: Discovery & Scope -> Architecture & Contracts -> Prep & Environment Hygiene -> Security & Privacy Baseline -> Vertical-Slice Build -> QA, Edge Cases & UX Polish -> Deployment & Operability -> Launch, Docs & Handover.
- **Progressive Disclosure Token Guard**: `checklist --active` and `pack-context` expose **only the first incomplete phase** (`<= 600` chars), never dumping full checklists into every turn.
- **Deterministic Tracking**: Toggle any item cleanly via `--check P0.1` / `--uncheck P0.1`, inspect summary with `--status`, or bootstrap straight from `init --profile <name>`.

### Token & Turn Optimization
- **Symmetric Skill Architecture**: Pairs [`gemini-skill/agy-architect/SKILL.md`](gemini-skill/agy-architect/SKILL.md) (**6 modes:** **Mode 0 Discovery & Sparring**, Plan, Root-Cause Debug, Formal Auditor, Guided Project Builder & Decision Gate, Session Handoff & Resume) with `agy-bridge` `SKILL.md` for IDE agents, plus **State-Driven Next-Prompt Handoff** copyable blocks at real transition boundaries.
- **Zero-Duplication `antislop-pixel` Design Bridge (v0.7.0)**: Drop visual references (screenshots, URLs, or recordings) straight into AGY to extract `design.md` via `antislop-pixel` Output B, then point `Design Spec Source:` + `Dial: ENERGY/RHYTHM/MOTION` inside `.bridge/exchange/DESIGN_TOKENS.md` (`<= 40` lines). Gemini reads the compact tokens without cloning `antislop` into Gemini Task.
- **Auto-Managed `.antigravityignore`**: `init` automatically blocks `.bridge/internal/`, `snapshots/`, `last_run.log`, and outgoing packets (`PROJECT_CONTEXT.md`, `ERROR_PACKET.md`, `REVIEW_PACKET.md`) so Antigravity never wastes quota re-scanning them.
- **Fast Lane vs. Bridge Lane**: Keeps simple 1-file tweaks directly in AGY; delegates multi-file architecture, roadmap guidance, post-build reviews, and stubborn bugs to Gemini.
- **Mechanical 2-Strike Circuit Breaker (`verify`)**: Parses `## Verification Command` & `## Target Files`, tracks consecutive failures in `.bridge/internal/strikes.json`, sets `PYTHONDONTWRITEBYTECODE=1`, checks scope drift, and **auto-triggers `pack-error` on Strike 2** (`exit 2`).
- **AST & Multi-Language Skeleton Compression (`pack-context --skeleton`)**: Python `ast` + stdlib regex across **16 file types** (`.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.mjs`, `.cjs`, `.go`, `.rs`, `.prisma`, `.sql`, `.vue`, `.svelte`, `.java`, `.rb`, `.php`) with `~N tokens` telemetry.
- **Pre-Edit Snapshots & Instant Undo (`rollback`)**: Captures target files + `STATE.md` inside `.bridge/internal/snapshots/latest/` before every brief/fix, restoring them in 1 command even without Git.
- **Local ROI Metrics (`stats`) & KV-Cache Guard**: Tracks briefs, breakers, redacted secrets/PII, and estimated turns saved locally with zero telemetry; keeps `GEMINI.md` / `CLAUDE.md` static.

### Security, Privacy & Dual-Transport (`17` Subcommands)
- **Physical `.bridge/exchange/` Isolation**: Raw logs, snapshots, and JSON state stay isolated inside `.bridge/internal/`; attaching only `.bridge/exchange/` guarantees OS-level separation.
- **Secret, Local Data & PII Defense-in-Depth**:
  - Hard-excludes `.env*`, `*.pem`, `*.key`, `*credentials*`, SSH keys, **and local data/DB files** (`*.csv`, `*.tsv`, `*.xlsx`, `*.xls`, `*.pdf`, `*.db`, `*.sqlite*`, `*.parquet`, `*.duckdb`, `*.dump`, `*.bak`).
  - Redacts API/AWS/GitHub/JWT/PEM keys, `SERVER_KEY`/`SIGNING_KEY`/`ENCRYPTION_KEY`/`PASSWORD` assignments, **OS username paths** (`C:\Users\<USER>\...`, `/Users/<USER>/...`, `/home/<USER>/...`), **emails**, **Indonesian/international phone numbers**, and **long numeric IDs** (with false-positive guards for Unix timestamps and `@example.com`).
- **Pure Python 3.10+ Stdlib & Cross-Platform**: Zero pip dependencies, automatic legacy layout migration on `init`, UTF-8/UTF-16 log decoding, POSIX env-prefix normalization on Windows, PowerShell/`pbcopy`/`wl-copy`/`xclip`/`xsel`, OSC52 over SSH, and native profiles for **Antigravity**, **Claude Code**, **Cursor**, and **Codex**.

---

## Honest Pros & Cons

| Pros | Cons / Trade-offs |
| :--- | :--- |
| **Zero MCP & token bloat**: No always-on MCP server injecting dozens of tool schemas into every turn. | **Manual app switch (or 1 copy-paste on Web)**: Folder Mode removes copy-paste, but you still switch between Gemini and your IDE—intentional to avoid fragile browser scraping and API billing. |
| **Real OS isolation via `.bridge/exchange/`**: Raw logs, snapshots, `.env`, and `.csv`/`.db` files stay outside Gemini's attached folder. | **Scoped context for Gemini Web**: In Web Mode, Gemini only sees `STATE.md`, diffs, active roadmap phase, and up to 8 skeleton files (huge monorepos may need `--files ...`). |
| **Guides full SDLC without prompt bloat**: Progressive `ROADMAP.md` catches Security/QA gaps before Deploy while keeping context lean. | **Character caps (`6k`–`8k` chars)**: Protects prompt budgets and web paste limits; verbose logs are tailed to the last 60 lines. |
| **Works with your existing Gemini subscription**: Safe, ToS-compliant, zero extra API keys or cloud proxies. | **Requires Python 3.10+ locally** (and a desktop clipboard tool, `--osc52`, or Folder Mode/`--file`). |
| **Conservative PII & secret masking**: Protects against accidental leaks in tracebacks/logs without breaking debugging context. | **Regex redaction is defense-in-depth, not magic**: Always attach `.bridge/exchange/` (never project root) when sensitive files exist. |

---

## How It Compares

| Capability | `gemini-agy-looper` | MCP Cloud Bridges | Repo Packers (`repomix`) | Raw Copy-Paste |
| :--- | :--- | :--- | :--- | :--- |
| **Zero API Keys & MCP Schema Bloat** | **Yes** (stdlib CLI + `.bridge/`) | Needs server + keys | Yes | Yes |
| **Zero-Paste Folder Mode + Web Fallback** | **Yes** (`sync.json` + OSC52) | No | No | No |
| **Split `exchange/` vs `internal/` Isolation** | **Yes** (raw logs/snapshots isolated) | No | No | No |
| **Auto `.gitignore` / `.geminiignore` / `.antigravityignore`** | **Yes** (`init` + `doctor`) | No | Partial | No |
| **Guided SDLC Roadmap (6 Profiles, Active-Phase)** | **Yes** (`checklist` + `Mode 4`) | No | No | No |
| **Mechanical 2-Strike Circuit Breaker** | **Yes** (`verify` exits `2` + `pack-error`) | Usually no | No | No |
| **16-Language AST / Regex Skeletons** | **Yes** (`--skeleton` + token count) | Varies | Token dump / partial | No |
| **Secret + Local Data + OS-Path + PII Redaction** | **Yes** (hard-exclude + regex) | Varies | Basic / optional | No |

---

## Natural-Language Commands You Can Say in AGY

*(Works in both **Folder Mode** and **Clipboard Mode**—English and Indonesian phrases supported)*

- *"Initialize gemini-agy-looper in this project with a web-fullstack roadmap."*
- *"Extract design spec (`design.md`) from this screenshot/URL and update `DESIGN_TOKENS.md`."* (uses local `antislop-pixel` Output B without cloning `antislop` into Gemini)
- *"Check if gemini-agy-looper is ready."* (runs `doctor`)
- *"Show the active roadmap phase."* / *"Mark P0.1 done."* (runs `checklist --active` / `--check P0.1`)
- *"Prepare project context for Gemini."* / *"Pack context around `src/app.py`."* / *"Pack changed files only."* (runs `pack-context --skeleton`, `--around`, or `--changed`)
- *"Execute brief."* (accepts Folder Mode `EXECUTION_BRIEF.md` or unwraps clipboard, runs `verify`)
- *"Apply fix."* (accepts Folder Mode `FIX_BLUEPRINT.md` or unwraps clipboard, runs `verify`)
- *"Audit security."* / *"Scan staged changes."* / *"Install pre-commit hook."* (runs `audit`, `audit --staged`, or `hook install`)
- *"Upgrade looper in this repo."* (non-destructive `upgrade`, preserves `STATE.md`, `ROADMAP.md`, `DESIGN_TOKENS.md`, and active briefs)
- *"Prepare review for Gemini."* / *"Siapkan review untuk Gemini."* (runs `pack-state --review` with embedded security audit)
- *"Save handoff."* / *"Resume from `HANDOFF_LATEST.md`."* / *"Undo last brief."* / *"Show bridge stats."* / *"Copy Gemini skill to clipboard."*

---

## Further Reading & Tests

- [Full CLI Reference, Security/PII Details, Ignore Files, Transport & Troubleshooting](docs/CLI.md)
- Run tests locally: `python -m unittest discover -s tests -v` (verified across Ubuntu & Windows on Python 3.10–3.13)
- License: [MIT](LICENSE)
- Optional creator support: if this bridge saves your quota, you can support ongoing development via [Saweria](https://saweria.co/adamfadhlurahman) (optional, free forever).
