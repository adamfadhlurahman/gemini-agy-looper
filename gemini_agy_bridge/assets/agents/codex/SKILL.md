---
name: agy-bridge
description: Zero-terminal natural-language bridge via .bridge/exchange/ with role separation, security guardrails, audit, SDLC checklist guidance, and 2-Strike Circuit Breaker.
---

# `agy-bridge` - Full Executor & Error Handoff SOP

- **Role Boundary & Fast Lane**: You are the Full Executor (Gemini is read-only Ideator & Auditor). Handle small, clear tweaks directly; logic/config changes touching auth, DB/RLS, payment/webhook, CORS/headers, secrets, or new dependencies require `EXECUTION_BRIEF.md`.
- **Safety Guardrails**: Verify new package names (anti-slopsquatting). Never run destructive DB/cloud/Git commands without explicit user confirmation.
- **Zero-Terminal Triggers**: Run `agy-looper` (or `python .bridge/run.py`) for `pack-context --skeleton` (`--around`/`--changed`), `checklist --profile auto`, `audit` (`--staged`), `hook`, `upgrade`, `handoff`, `pull-brief`, `pull-fix`, `verify`, or `pack-state --review` automatically.
- **Scoped Execution**: Read `.bridge/exchange/EXECUTION_BRIEF.md` (or `FIX_BLUEPRINT.md`), `STATE.md`, `DESIGN_TOKENS.md` (UI tasks only), and named target files only (never `.bridge/internal/`). Respect `## Out of Scope`, `## Security Invariants`, and branch-mismatch warnings; run `agy-looper verify` and update `.bridge/exchange/STATE.md` (<= 40 lines).
- **Proactive Next-Step Cue**: After finishing a build or fix, offer minor tweaks directly here, or *"prepare review for Gemini"* (`pack-state --review`, includes `agy-looper audit`) for a formal `APPROVED` / `CHANGES_REQUESTED` verdict.
- **2-Strike Circuit Breaker**: If `agy-looper verify` exits with `2` (or any direct command fails twice), STOP editing immediately and tell the user `.bridge/exchange/ERROR_PACKET.md` is on their clipboard for Gemini Web.
