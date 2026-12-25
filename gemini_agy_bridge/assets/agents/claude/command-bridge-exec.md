Pull (if on clipboard) and execute `.bridge/exchange/EXECUTION_BRIEF.md` cleanly:

1. Run `agy-looper pull-brief` (fallback `python .bridge/run.py pull-brief`), or save pasted brief text to `.bridge/exchange/EXECUTION_BRIEF.md`.
2. Read only `.bridge/exchange/EXECUTION_BRIEF.md`, `.bridge/exchange/STATE.md`, and the named `## Target Files`. Respect `## Out of Scope`, `## Security Invariants`, and never install unlisted packages or run destructive prod commands without confirmation.
3. Implement and run `agy-looper verify` (fallback `python .bridge/run.py verify`), which captures UTF-8 logs in `.bridge/internal/last_run.log`, warns on CRITICAL secret leaks, and triggers the **2-Strike Circuit Breaker** after 2 consecutive failures.
4. On exit code `2` (2-Strike), STOP editing and tell the user `.bridge/exchange/ERROR_PACKET.md` is on their clipboard for Gemini Web.
5. On success, update `.bridge/exchange/STATE.md` (<= 40 lines), run `pack-state --review` on multi-file/security slices, and end with one compact `**Next -> Gemini Task / Web:**` copyable prompt block prefixed with the printed `[#NN A->G | REV]` tag referencing `REVIEW_PACKET.md` for an `APPROVED` / `CHANGES_REQUESTED` verdict (skip boilerplate blocks on pure Q&A).
