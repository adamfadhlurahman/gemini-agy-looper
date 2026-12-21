# Bridge Cache Guard (Claude Code)

- **Keep `CLAUDE.md` 100% static**: Never write dates, turn counts, or mutable checklists into `CLAUDE.md`. Track rolling progress only in `.bridge/exchange/STATE.md` (<= 40 lines) and roadmap in `.bridge/exchange/ROADMAP.md`.
- **Fast Lane vs Bridge Lane**: Handle simple 1-file tweaks directly. Run `agy-looper` (or `python .bridge/run.py`) when the user asks to pack context, check roadmap, or pull a brief/fix.
- **2-Strike Circuit Breaker**: After 2 consecutive failures on the same issue, stop editing, save output to `.bridge/internal/last_run.log`, and run `pack-error`.
