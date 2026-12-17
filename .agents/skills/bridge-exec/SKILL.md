---
name: bridge-exec
description: Pull and execute .bridge/EXECUTION_BRIEF.md with Orchestrator/Flash discipline and mechanical 2-Strike Circuit Breaker.
---

# Bridge Exec

Follow the `agy-bridge` skill's **Execute brief** SOP: pull via `agy-looper pull-brief` (fallback `python .bridge/run.py pull-brief`), read only `@.bridge/EXECUTION_BRIEF.md`, `@.bridge/STATE.md`, and named target files, then run `agy-looper verify` (auto-triggers the **2-Strike Circuit Breaker** on 2 consecutive fails) and update `.bridge/STATE.md` (<= 40 lines).
