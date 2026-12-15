---
description: Pull and execute .bridge/EXECUTION_BRIEF.md with Orchestrator/Flash discipline and 2-Strike Breaker.
---

Follow the `agy-bridge` skill's **Execute brief** SOP: pull via `agy-looper pull-brief` (fallback `python .bridge/run.py pull-brief`), read only `@.bridge/EXECUTION_BRIEF.md`, `@.bridge/STATE.md`, and named target files, verify, update `STATE.md` (<= 40 lines), and trigger the **2-Strike Circuit Breaker** (`pack-error --log .bridge/last_run.log`) after 2 consecutive failures.
