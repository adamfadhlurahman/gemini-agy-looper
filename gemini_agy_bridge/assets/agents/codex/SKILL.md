---
name: agy-bridge
description: Zero-terminal natural-language bridge via .bridge/ with Fast-Lane triage, .bridge/run.py fallback, and 2-Strike Circuit Breaker.
---

# `agy-bridge` — Execution & Error Handoff SOP

- **Fast Lane**: Handle small, clear edits directly without forcing a web handoff.
- **Zero-Terminal Triggers**: Run `agy-looper` (or `python .bridge/run.py`) for `pack-context --files <2-3 entry files>`, `pull-brief`, or `pull-fix` automatically on natural-language requests.
- **Scoped Execution**: Read `.bridge/EXECUTION_BRIEF.md` (or `FIX_BLUEPRINT.md`) and `.bridge/STATE.md` plus named target files only, verify, and update `.bridge/STATE.md` (<= 40 lines).
- **2-Strike Circuit Breaker**: After 2 consecutive failures on the same issue, stop editing immediately, save output to `.bridge/last_run.log`, and run `agy-looper pack-error --log .bridge/last_run.log --cmd "<failing_cmd>"` (or `python .bridge/run.py ...`).
