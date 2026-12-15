---
name: agy-bridge
description: Zero-terminal natural-language bridge between Web AI Architects (Gemini Task) and IDE agents via .bridge/, with Fast-Lane triage and 2-Strike Circuit Breaker.
---

# `agy-bridge` — Natural-Language & Zero-Terminal SOP

The user should **never have to type terminal commands** for bridge operations. Run `agy-bridge` (or fallback `python -m gemini_agy_bridge` / `python scripts/bridge.py`) yourself whenever natural-language intent matches:

## 1. Fast Lane vs Bridge Lane (Skip Bridge for Simple Tasks)
- **Fast Lane**: If the user asks for a small, clear change (UI tweak, copy change, single-file helper, minor refactor), **execute directly** without asking them to go to Gemini Task. The 2-Strike Circuit Breaker below still protects the session silently.
- **Bridge Lane**: Use `.bridge/` when executing a brief, packing context for a complex feature, or escalating a 2-Strike error.

## 2. Natural-Language Triggers (Run CLI Automatically)
- **Prepare context** ("siapkan konteks buat Gemini", "pack context", `/bridge-context`):
  Run `agy-bridge pack-context` (pass `--files` if specific files were discussed), then tell the user: *"Context is copied to your clipboard (secrets redacted). Paste it into Gemini Task."*
- **Execute brief** ("kerjain brief dari clipboard", "execute brief", `/bridge-exec`):
  1. If the user didn't paste the brief directly in chat, run `agy-bridge pull-brief` first to pull it from their clipboard. (If the user pasted the brief text directly in chat, save it into `.bridge/EXECUTION_BRIEF.md`.)
  2. Read **only** `@.bridge/EXECUTION_BRIEF.md`, `@.bridge/STATE.md`, and the named `## Target Files`. Do not scan the whole repo.
  3. Implement within constraints, run `## Verification Command`, and update `.bridge/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
- **Apply fix** ("terapkan fix dari clipboard", "apply fix", `/bridge-fix`):
  1. Run `agy-bridge pull-fix` (or save pasted fix text to `.bridge/FIX_BLUEPRINT.md`).
  2. Read `@.bridge/FIX_BLUEPRINT.md` and only its target files, apply patch, run `## Verification Command`, and update `.bridge/STATE.md`.

## 3. Mandatory 2-Strike Circuit Breaker (Both Lanes)
If any build, lint, or test command fails **2 consecutive times** on the same issue:
1. **STOP** all file edits immediately.
2. Run `agy-bridge pack-error --cmd "<failing_cmd>"` (or `--log <logfile>`).
3. Tell the user in plain language: *"Stopped after 2 failed attempts so we don't burn quota. The redacted error summary is already on your clipboard—paste it (`Ctrl+V`) into Gemini Task, copy its reply, then come back here and say 'apply fix'."*
