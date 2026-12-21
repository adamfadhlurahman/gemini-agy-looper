---
name: agy-bridge
description: Zero-terminal natural-language bridge between Gemini Web (/agy-architect) and IDE agents via .bridge/exchange/, with Fast-Lane triage, SDLC checklist guidance, Orchestrator/Flash model tips, and 2-Strike Circuit Breaker.
---

# `agy-bridge` — Execution & Error Handoff SOP

Never make the user type terminal commands. Run `agy-looper` if available on `PATH`, or `python .bridge/run.py` (guaranteed local launcher created by `init`).

## 1. Fast Lane & Model Discipline
- **Fast Lane**: Execute simple, clear 1-file changes directly without sending the user to Gemini Web. The 2-Strike Circuit Breaker below still protects the session silently.
- **Model Efficiency**: When executing `/bridge-exec` or `/bridge-fix`, prefer **Orchestrator / Fast (Flash)** mode because architecture and root-cause reasoning are already resolved in the brief.

## 2. Natural-Language Triggers
- **Prepare context** ("siapkan konteks", "pack context", `/bridge-context`):
  Run `agy-looper pack-context --skeleton` for multi-file repos (saves redacted `.bridge/exchange/PROJECT_CONTEXT.md` + copies to clipboard), then tell the user: *"Context saved to `.bridge/exchange/PROJECT_CONTEXT.md` (redacted) and copied to clipboard. In Gemini Task, attach ONLY `.bridge/exchange/` (OS-isolated from `.env`, data files, and `.bridge/internal/`); on Gemini Web press `Ctrl+V` with `/agy-architect`."*
- **Project roadmap / checklist** ("buat checklist", "buat roadmap", "cek progres roadmap", "phase aktif"):
  Run `agy-looper checklist --profile <web-fullstack|api-backend|cli-script|mobile-app|data-ai|landing-static>` (or `--active`, `--status`, `--check <ID>`). Read **only** the active phase (`--active`) so tokens stay lean.
- **Execute brief** ("kerjain brief", "execute brief", `/bridge-exec`):
  1. Always run `agy-looper pull-brief` (or `python .bridge/run.py pull-brief`)—it **auto-detects Folder Mode** (direct disk edits to `.bridge/exchange/EXECUTION_BRIEF.md`) AND Clipboard Mode!
  2. Read **only** `@.bridge/exchange/EXECUTION_BRIEF.md`, `@.bridge/exchange/STATE.md`, and the named `## Target Files`.
  3. Implement within constraints, then run **`agy-looper verify`** (runs `## Verification Command`, enforces the 2-Strike Circuit Breaker automatically, and checks target-file drift). On pass, update `.bridge/exchange/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
- **Apply fix** ("terapkan fix", "apply fix", `/bridge-fix`):
  1. Run `agy-looper pull-fix` (auto-detects both Folder Mode disk edits and Clipboard Mode).
  2. Read `@.bridge/exchange/FIX_BLUEPRINT.md` and only its target files, apply patch, run **`agy-looper verify`**, and update `.bridge/exchange/STATE.md`.
- **Prepare review for Gemini** ("siapkan review untuk Gemini", "konsul ke Gemini", "revisi via Gemini"):
  Run `agy-looper pack-state --review` (saves `.bridge/exchange/REVIEW_PACKET.md` + copies to clipboard), then tell the user: *"Ringkasan hasil terbaru sudah disimpan ke `.bridge/exchange/REVIEW_PACKET.md` & disalin ke clipboard. Di Gemini Task tinggal tulis review/revisimu; di Gemini Web tekan `Ctrl+V`."*
- **Session handoff, rollback & stats** ("pack state", "undo last brief", "rollback", "bridge stats"):
  Run `agy-looper pack-state` for a clean fresh chat, `agy-looper rollback` if an execution went wrong and the user wants pre-brief files restored from `.bridge/internal/snapshots/latest/`, or `agy-looper stats` to show saved quota turns.

## 3. Mandatory 2-Strike Circuit Breaker (Both Lanes)
- When running `agy-looper verify` on `EXECUTION_BRIEF.md` or `FIX_BLUEPRINT.md`, Strike 2 automatically writes `.bridge/exchange/ERROR_PACKET.md`, redacts secrets/PII/OS paths, copies to clipboard, and exits with code `2`.
- Even in **Fast Lane** (`--cmd` or direct commands), if any build/lint/test fails **2 consecutive times** on the same issue, **STOP** editing immediately, run `agy-looper pack-error --log .bridge/internal/last_run.log --cmd "<failing_cmd>"` (or `agy-looper verify --cmd "<failing_cmd>"`), and tell the user: *"Stopped after 2 failed attempts to protect your quota. The redacted error packet is on your clipboard—paste (`Ctrl+V`) into Gemini Web, copy the fix reply, then come back and say 'apply fix'."*

## 4. Proactive Next-Step Cue (Never Leave the User Hanging)
After finishing `/bridge-exec`, `/bridge-fix`, or any noticeable Fast Lane build/UI milestone, ALWAYS close your response with a short, plain-language choice (matching the user's language):
1. **Revisi kecil / lanjut di sini (Fast Lane):** Mention they can ask directly here for small UI/copy/bug tweaks.
2. **Konsul / review / revisi besar di Gemini Web:** Tell them to reply *"siapkan review untuk Gemini"* so you can copy the latest build summary to their clipboard for Gemini Web.
