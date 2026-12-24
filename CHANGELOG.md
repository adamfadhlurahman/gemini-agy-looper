# Changelog (`gemini-agy-looper`)

All notable changes in `adamfadhlurahman/gemini-agy-looper`.

## `v0.4.0` (2026-12-24) - Session Handoff & Resume (`HANDOFF_LATEST.md`)
- Added **`agy-looper handoff`** (`--note`, `--next`, `--resume`, `--print`, `--max-chars`, `--osc52`) to create a compact, secret/PII-redacted `.bridge/exchange/HANDOFF_LATEST.md` checkpoint right before starting a fresh chat.
- Reuses `.bridge/exchange/STATE.md` as the single source of truth (zero duplicate tracking), includes only the active `ROADMAP.md` phase, numeric strike status (`count/2`, zero raw internal logs), active contract goal/targets, git snapshot, and a ready-to-paste new-chat prompt.
- Added **Mode 5: Session Handoff & Resume** to `gemini-skill/agy-architect/SKILL.md` and bundled `gemini_agy_bridge/assets/gemini/SKILL.md`.
- Added unit test `test_handoff_creates_redacted_checkpoint_and_resume`.
- Bumped package version to `0.4.0` and updated `site/index.html` with `v0.4.0` handoff highlights and refined creator support copy.

## `v0.3.0` (2026-12-21) - Isolated `.bridge/exchange/`, SDLC Roadmap & PII Redaction
- Split `.bridge/exchange/` (safe redacted contracts) from `.bridge/internal/` (raw logs, snapshots, metrics, sync hashes).
- Added 6-profile guided SDLC `checklist`, PII/OS-path/data redaction, `.antigravityignore` automation, 2-Strike circuit breaker, 16-language AST/regex skeletons, and pre-edit `rollback`.
