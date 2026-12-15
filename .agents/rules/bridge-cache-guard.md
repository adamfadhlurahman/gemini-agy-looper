---
trigger: model_decision
description: Keep GEMINI.md static, support natural-language .bridge/ triggers, fast-lane small edits, and enforce the 2-Strike Circuit Breaker.
---

# Bridge Cache Guard

- **Keep `GEMINI.md` 100% static**: Never write dates, turn counts, or mutable checklists into `GEMINI.md`. Track rolling state only in `.bridge/STATE.md`.
- **Pin reads with `@filename`**: Read only `@.bridge/` contract files and named target files. Avoid broad repo scans when targets are known.
- **Keep main context clean**: Use `/btw` for side questions. Handle simple 1-file edits directly (Fast Lane) without unnecessary handoffs.
- **Natural-language bridge & 2-Strike**: Run `agy-bridge` CLI on the user's behalf when they ask to pack context or pull a brief/fix. After 2 consecutive failures on the same issue, stop editing, run `agy-bridge pack-error`, and hand off via clipboard.
