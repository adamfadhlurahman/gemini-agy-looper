Pull (if on clipboard) and apply `.bridge/FIX_BLUEPRINT.md`:

1. Run `agy-looper pull-fix` (fallback `python .bridge/run.py pull-fix`), or save pasted fix text to `.bridge/FIX_BLUEPRINT.md`.
2. Read only `.bridge/FIX_BLUEPRINT.md` and its named target files, apply the patch, and run `## Verification Command`.
3. **2-Strike Circuit Breaker**: After 2 consecutive failures, STOP editing, run `agy-looper pack-error --log .bridge/last_run.log --cmd "<failing_cmd>"`, inform the user, and stop.
4. On success, update `.bridge/STATE.md` (<= 40 lines).
