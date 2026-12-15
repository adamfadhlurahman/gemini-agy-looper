---
description: Pull (if on clipboard) and apply .bridge/FIX_BLUEPRINT.md root-cause patch.
---

1. If the user mentions clipboard or has not pasted a fix in chat, run `agy-bridge pull-fix` first (if they pasted a fix directly in chat, write it to `.bridge/FIX_BLUEPRINT.md`).
2. Read `@.bridge/FIX_BLUEPRINT.md` and only the target files explicitly listed in it.
3. Apply the patch instructions strictly and run `## Verification Command`.
4. **2-Strike Circuit Breaker**: If it still fails twice consecutively, stop editing, run `agy-bridge pack-error --cmd "<failing_cmd>"`, notify the user, and end the turn.
5. On success, update `.bridge/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
