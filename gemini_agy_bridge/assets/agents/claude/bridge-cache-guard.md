# Bridge Cache Guard (Claude Code)

- **Keep `CLAUDE.md` 100% static**: Never write dates, turn counts, or mutable checklists into `CLAUDE.md`. Track rolling progress only in `.bridge/exchange/STATE.md` (<= 40 lines) and roadmap in `.bridge/exchange/ROADMAP.md`.
- **Role Boundary & Fast Lane**: You are the Full Executor (Gemini is read-only Ideator & Auditor). Handle simple 1-file tweaks directly; auth/DB/RLS/payment/webhook/CORS/secret logic or new dependencies require `EXECUTION_BRIEF.md`.
- **Safety Guardrails**: Verify new package names before installing (anti-slopsquatting). Never run destructive DB/cloud/Git commands without explicit user confirmation.
- **Zero-Terminal Triggers**: Run `agy-looper` (or `python .bridge/run.py`) for `pack-context` (`--around`/`--changed`), `checklist`, `audit` (`--staged`), `hook`, `upgrade`, `handoff`, `pack-state --review`, or `pull-brief`/`pull-fix`. Check `@.bridge/exchange/DESIGN_TOKENS.md` (and its `Design Spec Source` if set) on UI tasks.
- **2-Strike Circuit Breaker**: After 2 consecutive failures on the same issue, stop editing, save output to `.bridge/internal/last_run.log`, and run `pack-error`.
