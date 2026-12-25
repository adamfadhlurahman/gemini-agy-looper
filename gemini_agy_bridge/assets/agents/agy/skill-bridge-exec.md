---
name: bridge-exec
description: Pull and execute .bridge/exchange/EXECUTION_BRIEF.md with Orchestrator/Flash discipline and mechanical 2-Strike Circuit Breaker.
---

# Bridge Exec

Follow the `agy-bridge` skill's **Execute brief** SOP: pull via `agy-looper pull-brief` (fallback `python .bridge/run.py pull-brief`), read only `@.bridge/exchange/EXECUTION_BRIEF.md`, `@.bridge/exchange/STATE.md`, and named target files, run `agy-looper verify` (auto-triggers the **2-Strike Circuit Breaker** on 2 consecutive fails), update `.bridge/exchange/STATE.md` (<= 40 lines), and close with the `agy-bridge` **State-Driven Next-Prompt Handoff** block (auto-run `pack-state --review` first on multi-file/security slices).
