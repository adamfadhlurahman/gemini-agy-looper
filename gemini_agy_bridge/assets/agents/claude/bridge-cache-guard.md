# Bridge Cache Guard (Claude Code)

- **Keep `CLAUDE.md` 100% static**: Never write dates, turn counts, or mutable checklists into `CLAUDE.md`. Store rolling progress only in `.bridge/STATE.md` (<= 40 lines).
- **Fast Lane vs Bridge Lane**: Handle simple 1-file tweaks directly. Run `agy-bridge` CLI commands yourself when the user asks in natural language to pack context or pull a brief/fix.
- **2-Strike Circuit Breaker**: After 2 consecutive failures on the same build/lint/test issue, stop editing and run `agy-bridge pack-error`.
