Pull (if on clipboard) and execute `.bridge/EXECUTION_BRIEF.md` cleanly:

1. Run `agy-looper pull-brief` (fallback `python .bridge/run.py pull-brief`), or save pasted brief text to `.bridge/EXECUTION_BRIEF.md`.
2. Read only `.bridge/EXECUTION_BRIEF.md`, `.bridge/STATE.md`, and the named `## Target Files`.
3. Implement and run `## Verification Command` (save failing output to `.bridge/last_run.log`).
4. **2-Strike Circuit Breaker**: After 2 consecutive failures on the same issue, STOP editing, run `agy-looper pack-error --log .bridge/last_run.log --cmd "<failing_cmd>"` (or `python .bridge/run.py pack-error ...`), inform the user `.bridge/ERROR_PACKET.md` is on their clipboard for Gemini Web, and stop.
5. On success, update `.bridge/STATE.md` (<= 40 lines).
