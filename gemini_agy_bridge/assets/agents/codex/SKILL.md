---
name: agy-bridge
description: Zero-terminal natural-language bridge via .bridge/ with Fast-Lane triage and 2-Strike Circuit Breaker.
---

# `agy-bridge` — Execution & Error Handoff SOP

- **Fast Lane**: Handle small, clear edits directly without forcing a web handoff.
- **Zero-Terminal Triggers**: Run `agy-bridge pack-context`, `agy-bridge pull-brief`, or `agy-bridge pull-fix` automatically when the user asks in natural language to prepare context, run a brief from clipboard, or apply a fix from clipboard.
- **Scoped Execution**: Read `.bridge/EXECUTION_BRIEF.md` (or `FIX_BLUEPRINT.md`) and `.bridge/STATE.md` plus named target files only, verify, and update `.bridge/STATE.md` (<= 40 lines).
- **2-Strike Circuit Breaker**: If verification fails 2 consecutive times on the same issue, stop editing immediately and run `agy-bridge pack-error --cmd "<failing_cmd>"` (or `--log <logfile>`).
