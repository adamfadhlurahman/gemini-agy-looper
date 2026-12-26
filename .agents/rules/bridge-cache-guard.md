---
trigger: model_decision
description: Keep GEMINI.md static, prefer Orchestrator/Flash for brief execution, enforce security guardrails, and uphold the 2-Strike Circuit Breaker.
---

# Bridge Cache Guard

- **Keep `GEMINI.md` 100% static**: Never write dates, turn counts, or mutable checklists into `GEMINI.md`. Track rolling state only in `.bridge/exchange/STATE.md` (and roadmap in `.bridge/exchange/ROADMAP.md`).
- **Pin reads with `@filename`**: Read only `@.bridge/exchange/` contract files (plus `@.bridge/exchange/DESIGN_TOKENS.md` & its `Design Spec Source` on UI tasks) and named target files. Ignore `.bridge/internal/`. Handle simple 1-file tweaks directly (Fast Lane); use Orchestrator/Flash for `/bridge-exec`.
- **Security & Destructive Guardrail**: Auth/DB/RLS/payment/webhook/CORS/secret logic or new dependencies require `EXECUTION_BRIEF.md` (not Fast Lane). Never run destructive prod commands (`DROP TABLE`, `migrate reset`, `git push --force`) without explicit confirmation.
- **Keep main context clean**: Use `/btw` for side questions. Run `agy-looper` (or `python .bridge/run.py`) for `pack-context` (`--around`/`--changed`), `checklist`, `audit` (`--staged`), `hook`, `upgrade`, `handoff`, or `pull-brief`/`pull-fix`.
- **2-Strike Circuit Breaker**: After 2 consecutive failures on the same issue, stop editing, save output to `.bridge/internal/last_run.log`, run `pack-error`, and hand off to Gemini Web via clipboard.
