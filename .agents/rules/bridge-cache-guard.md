---
trigger: model_decision
description: Keep GEMINI.md static, prefer Orchestrator/Flash for brief execution, support .bridge/run.py fallback, and enforce the 2-Strike Circuit Breaker.
---

# Bridge Cache Guard

- **Keep `GEMINI.md` 100% static**: Never write dates, turn counts, or mutable checklists into `GEMINI.md`. Track rolling state only in `.bridge/STATE.md`.
- **Pin reads with `@filename`**: Read only `@.bridge/` contract files and named target files. Handle simple 1-file edits directly (Fast Lane); use Orchestrator/Flash for `/bridge-exec`.
- **Keep main context clean**: Use `/btw` for side questions. Run `agy-looper` (or `python .bridge/run.py`) when the user asks to pack context or pull a brief/fix.
- **2-Strike Circuit Breaker**: After 2 consecutive failures on the same issue, stop editing, save output to `.bridge/last_run.log`, run `pack-error`, and hand off to Gemini Web via clipboard.
