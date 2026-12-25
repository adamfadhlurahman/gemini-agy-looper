Pull (if on clipboard) and apply `.bridge/exchange/FIX_BLUEPRINT.md`:

1. Run `agy-looper pull-fix` (fallback `python .bridge/run.py pull-fix`), or save pasted fix text to `.bridge/exchange/FIX_BLUEPRINT.md`.
2. Read only `.bridge/exchange/FIX_BLUEPRINT.md` and its named target files, apply the patch, and run `agy-looper verify` (fallback `python .bridge/run.py verify`).
3. On exit code `2` (2-Strike Circuit Breaker), STOP editing and tell the user the updated `ERROR_PACKET.md` is on their clipboard for Gemini Web.
4. On success, update `.bridge/exchange/STATE.md` (<= 40 lines), run `pack-state --review`, and end with one compact `**Next -> Gemini Task / Web:**` copyable prompt block prefixed with the printed `[#NN A->G | REV]` tag referencing `REVIEW_PACKET.md` for re-audit.
