# Changelog (`gemini-agy-looper`)

All notable changes in `adamfadhlurahman/gemini-agy-looper`.

## `v1.1.0` (2026-12-30) - Gemini-First Rule, 9 Non-Coding Profiles & Auto Tool Discovery
- Added **7 new non-coding lean profiles** (total **15 profiles**: 6 coding + **9 non-coding**): **`research-academic`**, **`spreadsheet-ops`**, **`content-marketing`**, **`knowledge-notes`**, **`automation-nocode`**, **`writing-publishing`**, and **`education-course`** alongside `creative-media` & `docs-office`, each with a tailored 5-phase roadmap, smart auto-detection (`.obsidian/`, `.canvas`/`.base`, `appsscript.json`, n8n JSON, `.bib`/`.ris`, `glossary.md`, `.epub`, `.xlsx`/`.csv`), and an explicit **`Role Split`** contract (`Gemini Owns`, `AGY Owns`, `Mandatory Gate`) inside `STYLE_LOCK.md` (`<= 40` lines), `PROJECT_CONTEXT.md`, and `REVIEW_PACKET.md`.
- Added **`gemini_agy_bridge/tools.py`** (zero-dependency, secret-free scanner) auto-generating **`.bridge/exchange/AVAILABLE_TOOLS.md`** (`<= 60` lines, gitignored) on `init` and `upgrade` (opt out via `--no-tools`; refresh via `pack-context --refresh-tools`). Reads plugin names/counts/status (`enabled`/`disabled`, 30s TTL cache on `agy plugin list`), standalone skill frontmatter names, workspace-local skills (`.agents/skills`, `.claude/skills`, `.cursor/rules`), and **`mcpServers` key names ONLY** (never reads `env`, `args`, `headers`, URLs, tokens, or OS usernames).
- Added **profile-aware tool relevance injection** in `pack-context` (`## Relevant AGY Tools`, top 12 matches) so Gemini empowers the user's real installed skills/MCPs without dumping 80+ items into every loop.
- Added the **`Gemini-First Pre-Flight Rule`** + optional **`## Pre-Staged by Gemini`** (`Recommended AGY Tools:`) block to `EXECUTION_BRIEF.md` and `agy-architect/SKILL.md`: Gemini produces initial image assets (saved by user directly to target `public/images/` or `assets/`), inline `<svg>`, UX copy/i18n, web research & package verification, seed JSON, SQL drafts, formulas/regex, video scripts/SRT, docs/slide prose, and CI/Dockerfile drafts FIRST before handing execution to AGY.
- Added **`Reverse Quota Guardrail`** to `agy-bridge/SKILL.md`: if a brief still asks AGY to generate un-staged web images, long copy, or broad web research, AGY pauses in 1 line offering to let Gemini Task prepare it first.
- Added 5 `v1.1.0` unit tests (`75/75` unit tests passing; self-audit `CRITICAL=0 HIGH=0 MEDIUM=0` on 47 files).

## `v1.0.0` (2026-12-29) - Coding + Non-Coding (`creative-media` & `docs-office`) & Canonical Loop Fix
- Added **2 non-coding lean profiles**: **`creative-media`** (CapCut, FFmpeg, Remotion, design) and **`docs-office`** (Word, PDF, PPTX, Excel, research) with 5-phase tailored roadmaps (no `Phase 3 Security`, `Client vs Server Boundary`, or `git init` noise).
- Upgraded **`detect_project_profile_with_confidence()`** in `security.py`: preserves coding-manifest priority, detects media/CapCut (`draft_content.json`, `.mp4`, `.wav`, `.srt`) and Office docs (`.docx`, `.pdf`, `.pptx`, `.xlsx`, `.csv`), and flags empty/ambiguous folders cleanly instead of guessing silently.
- Added **`Profile:`** in `STATE.md` (100% backward-compatible: existing projects without `Profile:` remain strict coding mode), **`STYLE_LOCK.md`** (`<= 40` lines, auto-injected into `pack-context` once populated), **5-block non-coding `EXECUTION_BRIEF.md`**, and `## Verify` heading support in `cmd_verify`.
- **Split Secret vs Document Boundary**: secrets (`.env*`, keys, `*credentials*`) and raw DBs (`.db`, `.sqlite*`, `.parquet`, `.dump`, `.bak`) stay **blocked in every profile**; working documents (`.pdf`, `.docx`, `.pptx`, `.xlsx`, `.csv`, `.tsv`) remain readable on `docs-office` & `creative-media` with an explicit privacy notice.
- Added **non-Git file delta tracking** (`review_snapshot.json`) in `pack-state --review`: shows created/modified files with human sizes (`10.1 MB`, `2.0 KB`) and replaces coding audit blocks with `## End-User & Target-App Gate` on non-coding profiles.
- Fixed **duplicate/jumping `Loop: #NN` bug**: `_STATE_LOOP_RE` now matches loose markdown variants (`- **Loop:** #03`), takes `max()`, strips duplicates, and writes one canonical `Loop: #NN` line.
- Updated `agy-architect/SKILL.md` with **Perceptual / End-User Gate**, **Target-App Reality Check (`VERIFIED_LOCAL` vs `APPROVED_SHIP`)**, and **`Creative Micro-Fix` (`< 400` tokens)**.
- Added 6 comprehensive `v1.0.0` unit tests (`70/70` unit tests passing; self-audit `CRITICAL=0 HIGH=0 MEDIUM=0`).

## `v0.9.3` (2026-12-26) - Block `mcp` Calls in Headless `agy -p` & Generic Permission Guard
- Fixed the second headless `agy -p` permission auto-deny discovered during live Windows testing: when global MCP routing plugins (such as `agy-fast_fast`) are active, `agy -p` attempts `mcp_*` calls and gets auto-denied (`required the "mcp" permission`). Now `watch --exec agy` instructs `agy -p` to use **only built-in `read_file`, `edit_file`, and `write_file`** (no shell commands and no `mcp_*` calls).
- Generalized the permission-denied detector in `cmd_watch` to catch **any** `required the "<type>" permission` / `no output produced ... permission` message (`command`, `mcp`, etc.), **skipping host `verify`** so untouched files are never falsely reported as PASS, and automatically copying the manual trigger prompt to clipboard.

## `v0.9.2` (2026-12-26) - Headless `agy -p` Edit-Then-Verify Fix & Beginner Choice Gate
- Fixed real-world Windows dogfooding bug in `agy-looper watch --exec agy`: headless `agy -p` auto-denies `"command"` tool permissions when skills tell it to run `pull-brief`/`verify`. Now `watch` runs `agy -p` in **edit-only mode** (no `--dangerously-skip-permissions`, no popup prompts) and immediately executes **`agy-looper verify` on the host** (keeping the 2-Strike Circuit Breaker, drift checks, and secret warnings intact!).
- Added explicit **permission-denied fallback** in `watch --exec agy`: detects `required the "command" permission`, prints a plain-language explanation, and automatically copies the manual trigger prompt to clipboard.
- Rewrote the **Execution Mode Choice Gate** in `agy-architect/SKILL.md` in plain beginner language explaining how terminal `watch` works and proactively detailing **both** ways to run `agy-looper doctor` (zero-terminal via AGY chat or PowerShell copy-paste).
- Added `test_watch_exec_agy_edit_only_then_host_verify_and_perm_hint_v092` (`64/64` unit tests passing; self-audit `CRITICAL=0 HIGH=0 MEDIUM=0`).

## `v0.9.1` (2026-12-26) - Watch CLI Startup Guard & Clear 3-Option Choice Gate
- Added a **fail-fast startup check** in `agy-looper watch --exec agy|claude|codex`: if the requested CLI is missing from `PATH`, it exits `1` immediately (without switching `STATE.md` to `watch`) and guides users to either run notify-only `agy-looper watch` (no CLI needed) or install the official CLI first.
- Added **`[INFO] Headless CLIs on PATH`** reporting to `agy-looper doctor` so agents and users immediately see whether `watch --exec` is available.
- Expanded the **Execution Mode Choice Gate** in `agy-architect/SKILL.md` (and `agy-bridge/SKILL.md`) into 3 explicit choices: **Manual Copy-Paste**, **Safe Watch Notify-Only (no CLI needed)**, and **Safe Watch Auto-Exec (requires `agy`/`claude`/`codex` CLI on `PATH`)**.
- Added `test_watch_missing_cli_fails_fast_and_doctor_reports_clis_v091` (`63/63` unit tests passing; self-audit `CRITICAL=0 HIGH=0 MEDIUM=0`).

## `v0.9.0` (2026-12-26) - Safe Watch Mode (`agy-looper watch`) & Brownfield Adoption
- Added **`agy-looper watch`** (subcommand #17): 100% legal local SHA-256 + debounce watcher for `.bridge/exchange/` (zero UI scraping, zero API key required).
  - Default `--exec none`: auto-pulls new `EXECUTION_BRIEF.md`/`FIX_BLUEPRINT.md` (with rollback snapshot & `Loop: #NN` bump), rings bell, and copies trigger prompt.
  - Opt-in `--exec agy` (or `claude`/`codex`/`--exec-cmd`): invokes official sandboxed `agy -p` (`--mode accept-edits --sandbox --print-timeout`, **never** `--dangerously-skip-permissions`) with optional `--model`/`--effort` fast-executor lock.
  - **Hard Safety Fuses**: pauses on sensitive keywords (`auth`, `rls`, `payment`, `webhook`, `migration`, `drop table`, `rm -rf`, `git push --force`, new installs), pauses on Strike 2 (`exit 2`), and pauses every **`--max-runs 3`** asking `[w]` stay watch (+3 runs) or `[m]` switch to `Mode: manual` in `STATE.md`.
- Added **Manual vs Safe Watch Choice Gate** in `agy-architect/SKILL.md` (Mode 4) explicitly outlining pros/cons before starting any build, plus **Brownfield / Mid-Project / Already-Released Adoption** rules (`init --no-roadmap`, automatic existing-repo detection printing 3-step safe onboarding: clean branch, baseline `audit`, `--skeleton`/`--around`).
- Updated `STATE.md` template with `Mode: manual` (still `17` lines `<= 40`), synced `agy-bridge/SKILL.md`, `docs/CLI.md`, `README.md`, `site/index.html`, and `site/app.js` (`17` commands, `6` modes).
- Added 4 new `v0.9.0` unit tests and updated subcommand-count test (`62/62` unit tests passing; self-audit `CRITICAL=0 HIGH=0 MEDIUM=0`).

## `v0.8.0` (2026-12-26) - Universal Reliability Guards & Beginner Go-Live Gate
- Added **`SEC-009` (Env-Var Drift)** in `security.py`: compares key names across `.env`, `.env.local`, and code (`process.env.*`, `import.meta.env.*`, `os.getenv`, `os.environ`) against `.env.example` (never prints secret values; ignores OS/terminal runtime vars like `NODE_ENV`, `PATH`, `SSH_TTY`, `TMUX`; skips duplicate warnings when `SEC-007` applies).
- Added **`SEC-010` (Silent Failure Detector)** in `security.py`: flags empty `catch {}`, `.catch(() => {})`, and bare `except: pass` / `except Exception: pass` without comments (self-audit dogfooding caught and documented 3 best-effort cleanup handlers in `cli.py`!).
- Added **`SEC-011` (Hardcoded `localhost`/`127.0.0.1` Leak Check)** in `security.py`: catches dev URLs left in production source files while skipping tests, docs, dev configs (`vite.config.*`, `next.config.*`), and env-var fallbacks (`process.env.API_URL || "http://localhost:3000"`).
- Added **`agy-looper audit --release`** (plain-language **`GREEN` / `YELLOW` / `RED`** Go-Live Readiness Scorecard, JSON-supported, checking `SEC-001`–`SEC-011`, Git init, pre-commit hook status, and `ROADMAP.md` Phase 3/5 completion).
- Added **1-Hop Caller Regression Warning** in `verify` (reusing `skeleton.resolve_neighborhood()` on modified `## Target Files`) and **deterministic plain-language error hints** (`_diagnose_common_error()`) for 12 common failures (`EADDRINUSE`, `CORS`, `RLS`, `401`, `Hydration failed`, `ModuleNotFoundError`, `ECONNREFUSED`, etc.) inside `verify` and `ERROR_PACKET.md`.
- Updated `EXECUTION_BRIEF.md`, `agy-architect/SKILL.md`, `agy-bridge/SKILL.md`, and `roadmap.py` (`P3.3` adds `idempotency/atomic updates`) with double-submit mutation safety, negative/edge-case verification rules, and the **Client vs Server Boundary** check.
- Added 4 comprehensive test suites (`58/58` unit tests passing; self-audit `CRITICAL=0 HIGH=0 MEDIUM=0`).

## `v0.7.1` (2026-12-26) - Seamless 1-Phrase Session Handoff (Zero Bounce to AGY)
- Upgraded **Mode 5 (`HANDOFF_LATEST.md`)** in `gemini-skill/agy-architect/SKILL.md` (and bundled `gemini_agy_bridge/assets/gemini/SKILL.md`): in Folder Mode, Gemini Task can now write `.bridge/exchange/HANDOFF_LATEST.md` **directly** when you say *"Save handoff"* / *"mau new chat"* (still strictly read-only on source code!) with `Locked Session Notes`, `Dead Ends / Already Tried`, `Non-Goals`, and `Next Step`. In a New Chat, attach `.bridge/exchange/` and just say *"Resume"*.
- Added a subtle **proactive long-chat cue** in Mode 5 (~15-20 turns or after major `APPROVED` milestones) reminding users they can type `Save handoff` before context degrades.
- Upgraded `agy-looper handoff` in `cli.py` to **automatically preserve** Gemini-authored `Locked Session Notes`, `Dead Ends / Already Tried`, `Non-Goals`, and `Next Step` (all still passed through `redact_secrets()`) while merging fresh `STATE.md`, active `ROADMAP.md` phase, strike count, and git snapshot; added `--fresh` to clear carried-over notes explicitly.
- Updated `docs/CLI.md`, `README.md`, `site/index.html`, and `site/app.js`, and added `test_handoff_preserves_gemini_notes_and_fresh_clears_v071` (`54/54` unit tests).

## `v0.7.0` (2026-12-26) - Mode 0 Discovery Sparring & Zero-Duplication `antislop-pixel` Design Bridge
- Added **Mode 0: Product Discovery & Sparring** to `gemini-skill/agy-architect/SKILL.md` (and bundled `gemini_agy_bridge/assets/gemini/SKILL.md`) with an explicit Anti-Premature-Spec Gate: stay divergent (2-3 directions with trade-offs, blind spots, non-goals, max 1-2 decisive questions/turn) until the user explicitly locks scope (*"kunci"* / *"lanjut ke brief"*), then emit a crisp 5-8 line **Product Lock** before entering Mode 4/Mode 1.
- Upgraded **`DESIGN_TOKENS.md`** (still `<= 40` lines) with `Design Spec Source:` (pointer to measured `antislop-pixel` Output B `design.md`), `Design Read`, `Dial: ENERGY/RHYTHM/MOTION`, `Theme`, and `Identity Motif` so Gemini stays visually aligned **without** cloning `antislop` into Gemini Task.
- Extended `_is_design_tokens_populated()` in `cli.py` to detect real `Design Spec Source:` paths, `Dial:` levels, and `Design Read:` lines (ignoring untouched `<...>` placeholders) and raised the `pack-context` injection cap from `900` to `1,250` chars so populated token files never clip.
- Synced `EXECUTION_BRIEF.md`, `agy-bridge/SKILL.md`, `bridge-cache-guard.md` (still `12` lines < `25`), and `claude`/`cursor`/`codex` adapters with the `Design Spec Source` pointer and `[#NN G->A | UI]` route for visual references.
- Added `test_design_tokens_populated_detection_and_mode0_sync_v070` (`53/53` unit tests).

## `v0.6.2` (2026-12-25) - Sequential Directional Handoff Tags (`[#NN A->G | TYPE]`) & `@agy-architect`
- Added deterministic **`Loop: #00`** tracking in `.bridge/exchange/STATE.md` (auto-inserted on legacy `STATE.md` files) and sequential directional tags across packets and CLI outputs:
  - `pack-context` -> `[#NN A->G | CTX]`
  - `pull-brief` / `pull-fix` -> `[#NN G->A | BRIEF]` / `[#NN G->A | FIX]`
  - `pack-state --review` -> `[#NN A->G | REV]`
  - `pack-error` / `verify` Strike 2 -> `[#NN A->G | ERR]`
  - `handoff` -> `[#NN A->G | HO]` (also prefixes `Prompt Siap Tempel untuk Chat Baru`)
  - `audit --write` (on `CRITICAL`/`HIGH`) -> `[#NN A->G | AUD]`
- Updated `agy-architect/SKILL.md`, `agy-bridge/SKILL.md`, and `claude`/`cursor`/`codex` adapters to prefix every handoff prompt box with `[#NN A->G | TYPE]` / `[#NN G->A | TYPE]` (`G->G | Q` / `A->A | BR` when staying inside the same app).
- Fixed Gemini Task/Web trigger syntax from `/agy-architect` to **`@agy-architect`** (`adda4d0` + regression test guard).
- Added `test_state_loop_counter_and_directional_handoff_tags` (`52/52` unit tests).

## `v0.6.1` (2026-12-25) - State-Driven Next-Prompt Handoff
- Added compact **State-Driven Next-Prompt Handoff** guidance to `agy-architect/SKILL.md`, `agy-bridge/SKILL.md`, `bridge-{context,exec,fix}/SKILL.md`, and `claude`/`cursor`/`codex` adapters.
- Emits **one** contextual, copy-ready `Next -> <App>` prompt block at real handoff boundaries (matching user language, Folder vs Clipboard aware) while skipping boilerplate copy boxes on pure Q&A or tiny Fast Lane edits.
- Fixed edge cases before shipping: `git init` before `hook install` on new repos, `agy-looper audit --write` before referencing `AUDIT_PACKET.md`, no blind auto-commit after `APPROVED`, and kept `pack-state --review` auto-run scoped to multi-file/security slices.
- Updated `README.md` (`5 modes` + full natural-language trigger list), bumped version in `pyproject.toml` + `__init__.py` to `0.6.1`, synced `site/index.html` (`51/51 tes`), and added `test_mandatory_next_prompt_handoff_rules_present_and_synced`.

## `v0.6.0` (2026-12-25) - Pre-Commit Guard, 1-Hop Context, Branch Guard, Upgrade & Design Tokens
- Added **`audit --staged`** and **`agy-looper hook`** (`install`, `uninstall`, `status`, subcommand #15) for non-destructive Git pre-commit security checks. Uses marker-bounded injection (`# >>> agy-looper pre-commit >>>`), preserves existing user hooks, checks Python 3.10+ cleanly on Windows/POSIX (avoiding Store stubs and duplicate `||` retries), and propagates exit codes faithfully.
- Added **`pack-context --changed`** (strict modified/untracked focus without README/package padding) and **`--around FILE...`** powered by `skeleton.resolve_neighborhood()` (1-hop forward imports + reverse callers; accurate Python AST & JS/TS/Vue/Svelte with `@/` alias, best-effort Dart/PHP/Rust, respects secret/data exclusions and `--max-chars`).
- Added **Branch-Mismatch Guard** via `Branch:` metadata in `STATE.md`, warning on `pull-brief`, `pull-fix`, and `verify` (with optional `--strict-branch` exit `3`) without silently overwriting a mismatched branch.
- Added **`agy-looper upgrade`** (subcommand #16, `--agent auto|...`, `--dry-run`) to refresh skills/rules, `.bridge/run.py`, and ignore files while leaving all stateful contracts (`STATE.md`, `ROADMAP.md`, `DESIGN_TOKENS.md`, briefs, metrics) untouched.
- Added compact **`DESIGN_TOKENS.md`** (`<= 40` lines), auto-created only for UI profiles (`web-fullstack`, `mobile-app`, `landing-static`) and injected into `pack-context` only once populated; documented live `Schema Source:` pointers in `STATE.md`.
- Added 9 unit tests (total **`50/50`** passing across Ubuntu & Windows Python 3.10-3.13) and synced `site/index.html` (`16 perintah`, `50/50 tes`, `v0.6.0`).

## `v0.5.0` (2026-12-25) - Role Separation, Decision Gate & Security Audit (`agy-looper audit`)
- Added **`agy-looper audit`** (`gemini_agy_bridge/security.py`, 100% stdlib, `SEC-001` to `SEC-008`) detecting client-exposed secret env vars (`NEXT_PUBLIC_`/`VITE_`/`PUBLIC_`/`REACT_APP_`/`EXPO_PUBLIC_` + `sb_secret_`), Git-tracked `.env` files, Supabase-aware missing RLS & permissive `USING (true)` policies, hardcoded secrets (reusing `redactor.py`), dangerous execution/XSS/SQLi patterns (`shell=True`, `dangerouslySetInnerHTML`, `eval`, interpolated SQL), production misconfigs (`DEBUG = True`, wildcard CORS + credentials), missing Git/`.env.example`, and newly added dependencies in `git diff` (anti-slopsquatting).
- Supports `--json` (strictly clean stdout; `--write` notice goes to `stderr`), `--strict`, `--write` (`.bridge/exchange/AUDIT_PACKET.md`), `--max-findings`, and inline suppression (`# agy-audit: ignore` / `// agy-audit: ignore` / `-- agy-audit: ignore`).
- Automatically embeds a compact `## Automated Security Audit` summary inside `.bridge/exchange/REVIEW_PACKET.md` on `pack-state --review`, warns non-blockingly on `CRITICAL` secret leaks during `verify`, and surfaces audit counts + `git init` advice in `doctor`.
- Added **Strict Role Boundary** (`Gemini = read-only Ideator & Formal Auditor` with explicit `VERDICT: APPROVED` / `CHANGES_REQUESTED`, `AGY/IDE = Full Executor`), **Fast-Lane Security Exclusion** (logic/config changes only), **Anti-Slopsquatting**, and **Production Destructive Guardrail** across all bundled skills, rules (`bridge-cache-guard.md` stays `12` lines < `25`), and IDE adapters (`claude`, `cursor`, `codex`).
- Added **Adaptive Architecture & Infrastructure Decision Gate** in `agy-architect/SKILL.md` (tailored per profile) and upgraded `EXECUTION_BRIEF.md` (`## Out of Scope`, `## Security Invariants`) plus `roadmap.py` Phase 1 & Phase 3 OWASP 2025/2026 checklists.
- Added **`--profile auto`** project auto-detection for `init` and `checklist`.
- Replaced `.innerHTML` usage in `site/app.js` with safe DOM `createElement`/`textContent`.
- Added 9 unit tests (total `41/41` passing across Ubuntu & Windows Python 3.10-3.13) and bumped version to `0.5.0`.

## `v0.4.0` (2026-12-24) - Session Handoff & Resume (`HANDOFF_LATEST.md`)
- Added **`agy-looper handoff`** (`--note`, `--next`, `--resume`, `--print`, `--max-chars`, `--osc52`) to create a compact, secret/PII-redacted `.bridge/exchange/HANDOFF_LATEST.md` checkpoint right before starting a fresh chat.
- Reuses `.bridge/exchange/STATE.md` as the single source of truth (zero duplicate tracking), includes only the active `ROADMAP.md` phase, numeric strike status (`count/2`, zero raw internal logs), active contract goal/targets, git snapshot, and a ready-to-paste new-chat prompt.
- Added **Mode 5: Session Handoff & Resume** to `gemini-skill/agy-architect/SKILL.md` and bundled `gemini_agy_bridge/assets/gemini/SKILL.md`.
- Added unit test `test_handoff_creates_redacted_checkpoint_and_resume`.
- Bumped package version to `0.4.0` and updated `site/index.html` with `v0.4.0` handoff highlights and refined creator support copy.

## `v0.3.0` (2026-12-21) - Isolated `.bridge/exchange/`, SDLC Roadmap & PII Redaction
- Split `.bridge/exchange/` (safe redacted contracts) from `.bridge/internal/` (raw logs, snapshots, metrics, sync hashes).
- Added 6-profile guided SDLC `checklist`, PII/OS-path/data redaction, `.antigravityignore` automation, 2-Strike circuit breaker, 16-language AST/regex skeletons, and pre-edit `rollback`.
