---
name: agy-bridge
description: Zero-terminal natural-language bridge via .bridge/exchange/ with Fast-Lane triage, SDLC checklist guidance, .bridge/run.py fallback, and 2-Strike Circuit Breaker.
---

# `agy-bridge` — Execution & Error Handoff SOP

- **Fast Lane**: Handle small, clear edits directly without forcing a web handoff.
- **Zero-Terminal Triggers**: Run `agy-looper` (or `python .bridge/run.py`) for `pack-context --skeleton`, `checklist`, `pull-brief`, `pull-fix`, `verify`, or `pack-state --review` automatically (`pull-brief`/`pull-fix` auto-detect both Gemini Task Folder Mode disk edits in `.bridge/exchange/` and Clipboard Mode).
- **Scoped Execution**: Read `.bridge/exchange/EXECUTION_BRIEF.md` (or `FIX_BLUEPRINT.md`) and `.bridge/exchange/STATE.md` plus named target files only (never `.bridge/internal/`), run `agy-looper verify` (auto-enforces 2-Strike Circuit Breaker and checks scope drift), and update `.bridge/exchange/STATE.md` (<= 40 lines).
- **Proactive Next-Step Cue**: After finishing a build or fix, always offer the user a clear choice: ask for minor tweaks directly here, or say *"prepare review for Gemini"* (`pack-state --review`) to consult/revise in Gemini Web.
- **2-Strike Circuit Breaker**: If `agy-looper verify` exits with `2` (or any direct command fails twice), STOP editing immediately and tell the user `.bridge/exchange/ERROR_PACKET.md` is on their clipboard for Gemini Web.
