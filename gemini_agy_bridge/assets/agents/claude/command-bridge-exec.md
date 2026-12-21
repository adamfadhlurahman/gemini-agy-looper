Pull (if on clipboard) and execute `.bridge/exchange/EXECUTION_BRIEF.md` cleanly:

1. Run `agy-looper pull-brief` (fallback `python .bridge/run.py pull-brief`), or save pasted brief text to `.bridge/exchange/EXECUTION_BRIEF.md`.
2. Read only `.bridge/exchange/EXECUTION_BRIEF.md`, `.bridge/exchange/STATE.md`, and the named `## Target Files`.
3. Implement and run `agy-looper verify` (fallback `python .bridge/run.py verify`), which captures UTF-8 logs in `.bridge/internal/last_run.log` and automatically triggers the **2-Strike Circuit Breaker** (`.bridge/exchange/ERROR_PACKET.md` + clipboard) after 2 consecutive failures.
4. On exit code `2` (2-Strike), STOP editing and tell the user `.bridge/exchange/ERROR_PACKET.md` is on their clipboard for Gemini Web.
5. On success, update `.bridge/exchange/STATE.md` (<= 40 lines) and end by offering Fast Lane tweaks here vs. running `pack-state --review` to consult Gemini Web.
