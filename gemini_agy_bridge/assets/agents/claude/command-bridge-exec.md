Pull (if on clipboard) and execute `.bridge/EXECUTION_BRIEF.md` cleanly without bloating context:

1. If the brief is on clipboard (or not pasted in chat), run `agy-looper pull-brief` first (or save pasted brief text to `.bridge/EXECUTION_BRIEF.md`).
2. Read `.bridge/EXECUTION_BRIEF.md` and `.bridge/STATE.md` first. Do NOT perform broad repo scans.
3. Read only the target files named in `## Target Files` and implement the brief.
4. Run the exact `## Verification Command`.
5. **2-Strike Circuit Breaker**: If verification fails 2 consecutive times on the same issue, STOP editing immediately, run `agy-looper pack-error --cmd "<failing_cmd>"`, inform the user `.bridge/ERROR_PACKET.md` is on their clipboard, and stop.
6. On success, update `.bridge/STATE.md` (<= 40 lines: `Completed`, `Key Files`, `Decisions`, `Next`).
