---
description: Pull (if on clipboard) and execute .bridge/EXECUTION_BRIEF.md with scoped reads and 2-Strike Breaker.
---

1. If the user mentions clipboard or has not pasted a brief in chat, run `agy-looper pull-brief` first (if they pasted a brief directly in chat, write it to `.bridge/EXECUTION_BRIEF.md`).
2. Read `@.bridge/EXECUTION_BRIEF.md` and `@.bridge/STATE.md` only (do not scan the entire repository).
3. Read only the target files listed under `## Target Files` and implement strictly within `## Contracts / Schemas` and `## Constraints`.
4. Run the exact `## Verification Command`.
5. **2-Strike Circuit Breaker**: If verification fails 2 consecutive times on the same issue, stop all edits immediately, run `agy-looper pack-error --cmd "<failing_cmd>"`, tell the user the redacted error is on their clipboard for Gemini Task, and end the turn.
6. On success, update `.bridge/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
