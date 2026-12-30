---
name: agy-bridge
description: Zero-terminal natural-language bridge between Gemini (@agy-architect, read-only ideator & auditor) and IDE executors via .bridge/exchange/, with Fast-Lane triage, security guardrails, SDLC checklist guidance, and 2-Strike Circuit Breaker.
---

# `agy-bridge` - Full Executor & Security-Guarded SOP

Never make the user type terminal commands. Run `agy-looper` if available on `PATH`, or `python .bridge/run.py` (guaranteed local launcher created by `init`).

**Role Boundary**: You (the IDE agent) are the **Full Executor** (sole writer of project source code, terminal runner, `verify`, `audit`, `git`, and `STATE.md`). Gemini is the read-only Ideator, Architect, and Formal Auditor.

## 1. Fast Lane, Security Exclusion & Model Discipline
- **Fast Lane**: Execute simple, clear 1-file tweaks directly without sending the user to Gemini Web. The 2-Strike Circuit Breaker still protects the session silently.
- **Fast-Lane Security Exclusion**: Logic or configuration changes touching **Auth/Session, DB schema/RLS, Payment/Webhook verification, CORS/Security Headers, Secrets/Env, or new dependencies** MUST go through `EXECUTION_BRIEF.md` and Gemini review (cosmetic CSS/copy edits on auth pages remain Fast Lane).
- **Anti-Slopsquatting Rule**: Never install new `npm`/`pip`/`cargo`/`go` packages unless listed in `EXECUTION_BRIEF.md`. Verify package names against official registries before installing.
- **Production Destructive Guardrail**: Never run destructive DB/cloud/Git commands (`DROP TABLE`, `TRUNCATE`, `migrate reset`, `git push --force`, `rm -rf` outside temp folders) or touch production credentials without explicit user confirmation.
- **Model Efficiency**: When executing `/bridge-exec` or `/bridge-fix`, prefer **Orchestrator / Fast (Flash)** mode because architecture and root-cause reasoning are already resolved in the brief.
- **Reverse Quota Guardrail (Gemini-First)**: If an `EXECUTION_BRIEF.md` asks you to generate web/marketing images via `image-generator`/Nano Banana, invent long marketing copy from scratch, or run broad web research that is **not** listed under `## Pre-Staged by Gemini`, pause in 1 line before burning quota: *"Quota tip: this brief asks AGY to generate assets/copy/research that Gemini Task can produce first. Continue here, or pause so Gemini prepares it?"* (Respect the user's choice immediately.)

## 2. Natural-Language Triggers
- **Prepare context** ("siapkan konteks", "pack context", "konteks sekitar file ini", "refresh tools", `/bridge-context`):
  Run `agy-looper pack-context --skeleton` for repo overview, `--changed` for strictly modified/untracked files, `--around <file>` for 1-hop imports & reverse callers in large repos, or `--refresh-tools` after installing new plugins/skills/MCPs (saves redacted `.bridge/exchange/PROJECT_CONTEXT.md` with top profile-relevant tools + refreshes `.bridge/exchange/AVAILABLE_TOOLS.md`, copies to clipboard). Then tell the user: *"Context saved to `.bridge/exchange/PROJECT_CONTEXT.md` (redacted) and copied to clipboard. In Gemini Task, attach ONLY `.bridge/exchange/` and mention `@agy-architect`; on Gemini Web press `Ctrl+V` with `@agy-architect`."*
- **Project roadmap / checklist** ("buat checklist", "buat roadmap", "cek progres roadmap", "phase aktif"):
  Run `agy-looper checklist --profile auto` (supports 6 coding profiles `web-fullstack|api-backend|cli-script|mobile-app|data-ai|landing-static` AND **9 non-coding lean profiles** `creative-media|docs-office|research-academic|spreadsheet-ops|content-marketing|knowledge-notes|automation-nocode|writing-publishing|education-course`, plus `--active`, `--status`, `--check <ID>`). On non-coding profiles, keep reusable rules + `Role Split` in `.bridge/exchange/STYLE_LOCK.md` (`<= 40` lines) and skip coding security/Git noise. Read **only** the active phase (`--active`) so tokens stay lean.
- **Execute brief** ("kerjain brief", "execute brief", `/bridge-exec`):
  1. Always run `agy-looper pull-brief` (auto-detects Folder Mode disk edits to `.bridge/exchange/EXECUTION_BRIEF.md` AND Clipboard Mode).
  2. Read **only** `@.bridge/exchange/EXECUTION_BRIEF.md`, `@.bridge/exchange/STATE.md`, and the named `## Target Files` (use `Recommended AGY Tools` if listed; never scan `.bridge/internal/`). Respect `## Out of Scope` and `## Security Invariants`.
  3. Implement within constraints, then run **`agy-looper verify`** (auto-enforces 2-Strike Circuit Breaker, checks target-file drift, and warns on CRITICAL secret leaks). On pass, update `.bridge/exchange/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
- **Apply fix** ("terapkan fix", "apply fix", `/bridge-fix`):
  1. Run `agy-looper pull-fix` (auto-detects Folder Mode disk edits and Clipboard Mode).
  2. Read `@.bridge/exchange/FIX_BLUEPRINT.md` and only its target files, apply patch, run **`agy-looper verify`**, and update `.bridge/exchange/STATE.md`.
- **Security audit, readiness gate & pre-commit hook** ("audit keamanan", "cek security", "siap deploy?", "cek readiness", "pasang pre-commit hook", "scan sebelum deploy"):
  Run `agy-looper audit` (`audit --staged` for staged files only, or **`audit --release`** for the plain-language `GREEN/YELLOW/RED` Go-Live Scorecard covering `SEC-001..SEC-011`, env drift, silent errors, hardcoded `localhost`, hook status, and Phase 3/5 roadmap checks). If `CRITICAL`/`HIGH` findings appear and handing off to Gemini, re-run with `agy-looper audit --write` first so `.bridge/exchange/AUDIT_PACKET.md` exists on disk. Never print raw secrets. On *"pasang hook"* / *"install hook"*, run `git init` if needed then `agy-looper hook install` (non-destructive; `hook status` / `hook uninstall` supported).
- **Non-destructive upgrade** ("upgrade looper", "update bridge di repo ini"):
  Run `agy-looper upgrade` (refreshes agent skills/rules, `.bridge/run.py`, and ignore files while preserving `STATE.md`, `ROADMAP.md`, `DESIGN_TOKENS.md`, and active briefs).
- **Branch mismatch warning**: If `pull-brief`, `pull-fix`, or `verify` prints `[WARN] Branch mismatch`, pause and confirm with the user (suggest `agy-looper handoff` or updating `Branch:` in `STATE.md`) before continuing.
- **Prepare review for Gemini** ("siapkan review untuk Gemini", "konsul ke Gemini", "revisi via Gemini"):
  Run `agy-looper pack-state --review` (saves `.bridge/exchange/REVIEW_PACKET.md` with embedded `## Automated Security Audit` + copies to clipboard), then tell the user: *"Ringkasan hasil + audit keamanan sudah disimpan ke `.bridge/exchange/REVIEW_PACKET.md` & disalin ke clipboard. Di Gemini Task tinggal tulis review/revisimu; di Gemini Web tekan `Ctrl+V`."*
- **UI reference / design spec** ("ekstrak desain", "extract design", "clone style", "buat `design.md` dari screenshot/URL"):
  When the user drops a visual reference (screenshot, live URL, or screen recording) for an app build, extract **`design.md`** locally using `antislop-pixel` Output B (do **not** clone full HTML Output A into existing apps), then populate `Design Spec Source:`, `Design Read:`, `Dial:`, `Theme:`, and core hex/fonts in `.bridge/exchange/DESIGN_TOKENS.md` (`<= 40` lines). Never ask the user to clone `antislop` into Gemini.
- **Safe Watch Mode / switch Manual vs Watch** ("nyalakan watch", "mode watch", "auto mode", "geser manual", "pakai manual aja"):
  Check `agy-looper doctor` first if the user wants `--exec agy|claude|codex`. If no headless CLI is installed on `PATH`, explain clearly and default to notify-only **`agy-looper watch`** (no CLI needed: auto-pull, snapshot, bell & clipboard copy) or guide installing the official CLI first. With `agy` on `PATH`, `agy-looper watch --exec agy --model <fast_model> --max-runs 3` runs `agy -p` in **edit-only mode** (no `--dangerously-skip-permissions`, no command permission auto-deny), then `watch` runs `agy-looper verify` on the host, pausing on sensitive briefs, Strike 2, and every `max-runs` asking stay watch vs switch manual. To switch back mid-project, set `Mode: manual` in `.bridge/exchange/STATE.md` (or pick `[m]` at pause).
- **Session handoff, rollback & stats** ("save handoff", "mau new chat", "undo last brief", "rollback", "bridge stats"):
  Run `agy-looper handoff` (merges fresh `STATE.md`, strikes & git snapshot while automatically preserving Gemini's `Locked Session Notes`, `Dead Ends / Already Tried`, and `Non-Goals` in `.bridge/exchange/HANDOFF_LATEST.md`; pass `--fresh` only to clear old notes) or `--resume`, `agy-looper rollback` to restore pre-brief files from `.bridge/internal/snapshots/latest/`, or `agy-looper stats` to show saved quota turns.

## 3. Mandatory 2-Strike Circuit Breaker (Both Lanes)
- When running `agy-looper verify` on `EXECUTION_BRIEF.md` or `FIX_BLUEPRINT.md`, Strike 2 automatically writes `.bridge/exchange/ERROR_PACKET.md`, redacts secrets/PII/OS paths, copies to clipboard, and exits with code `2`.
- Even in **Fast Lane** (`--cmd` or direct commands), if any build/lint/test fails **2 consecutive times** on the same issue, **STOP** editing immediately, run `agy-looper pack-error --log .bridge/internal/last_run.log --cmd "<failing_cmd>"` (or `agy-looper verify --cmd "<failing_cmd>"`), and tell the user: *"Stopped after 2 failed attempts to protect your quota. The redacted error packet is on your clipboard; paste (`Ctrl+V`) into Gemini Web, copy the fix reply, then come back and say 'apply fix'."*

## 4. State-Driven Next-Prompt Handoff
At any real **handoff boundary** (skip spam copy-paste boxes on pure Q&A or tiny 1-line Fast Lane tweaks; just add 1 brief optional line), end with **one** compact copyable block matching the user's language, prefixed with the exact **`[#NN A->G | TYPE]`** tag printed by the CLI (`pack-context` -> `CTX`, `pack-state --review` -> `REV`, `pack-error`/Strike 2 -> `ERR`, `audit --write` -> `AUD`, `handoff` -> `HO`) backed by `Loop: #NN` in `.bridge/exchange/STATE.md`:
````markdown
**Next -> <Gemini Task | Gemini Web | New Chat | AGY>:**
```text
[#NN A->G | <CTX|REV|ERR|AUD|HO|RB>] <1-2 sentence ready-to-paste prompt referencing actual slice, bug, or .bridge/exchange/ file>
```
````
*(If staying in AGY for a branch mismatch, use `[#NN A->A | BR]`.)*
- **After `init`/`upgrade`/`checklist`/`hook install`:** Prompt Gemini to read `STATE.md` + active `ROADMAP.md` phase and draft the architecture & first `EXECUTION_BRIEF.md`.
- **After `pack-context` (`--skeleton`/`--around`/`--changed`):** Folder Mode: read `.bridge/exchange/PROJECT_CONTEXT.md`; Clipboard Mode: press `Ctrl+V` and ask Gemini for `EXECUTION_BRIEF.md` on `<feature>`.
- **After `bridge-exec`/`bridge-fix` passes `verify` (multi-file/Auth/DB/API):** Auto-run `agy-looper pack-state --review` (skip on Fast Lane 1-file tweaks so clipboard is respected), then prompt Gemini to audit `REVIEW_PACKET.md` and return `APPROVED` or `CHANGES_REQUESTED`.
- **After 2-Strike Circuit Breaker:** Folder Mode: diagnose `.bridge/exchange/ERROR_PACKET.md`; Clipboard Mode: press `Ctrl+V` (`ERROR_PACKET.md` is on clipboard) and ask for `FIX_BLUEPRINT.md`.
- **After `audit` finds `CRITICAL`/`HIGH`:** Run `agy-looper audit --write` first, then prompt Gemini to read `.bridge/exchange/AUDIT_PACKET.md` (or `REVIEW_PACKET.md`) and write `FIX_BLUEPRINT.md`.
- **After `audit` is clean (`0 CRITICAL/HIGH`):** Prompt user to review `git diff` / commit `<feature>` and run `pack-context --changed` for the next slice.
- **On Branch-Mismatch Warning:** Give a 1-line prompt to run `agy-looper handoff` or update `Branch:` in `STATE.md` to `<current_branch>`.
- **After `rollback`:** Prompt Gemini to revise `EXECUTION_BRIEF.md` for `<slice>` avoiding `<issue>`.
- **After `handoff`:** Target **New Chat** with: resume from `.bridge/exchange/HANDOFF_LATEST.md`, confirm locked decisions, and state the next step.
