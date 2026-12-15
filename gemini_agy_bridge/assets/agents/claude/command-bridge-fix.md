Pull (if on clipboard) and apply `.bridge/FIX_BLUEPRINT.md`:

1. If the fix is on clipboard (or not pasted in chat), run `agy-looper pull-fix` first (or save pasted fix text to `.bridge/FIX_BLUEPRINT.md`).
2. Read `.bridge/FIX_BLUEPRINT.md` and only the target files explicitly listed in it.
3. Apply the exact patch instructions and run `## Verification Command`.
4. **2-Strike Circuit Breaker**: If verification fails twice consecutively, STOP editing, run `agy-looper pack-error --cmd "<failing_cmd>"`, inform the user, and stop.
5. On success, update `.bridge/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
