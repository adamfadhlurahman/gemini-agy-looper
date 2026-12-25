# Changelog (`gemini-agy-looper`)

All notable changes in `adamfadhlurahman/gemini-agy-looper`.

## `v0.5.0` (2026-12-25) - Role Separation, Decision Gate & Security Audit (`agy-looper audit`)
- Added **`agy-looper audit`** (`gemini_agy_bridge/security.py`, 100% stdlib, `SEC-001` to `SEC-008`) detecting client-exposed secret env vars (`NEXT_PUBLIC_`/`VITE_`/`PUBLIC_`/`REACT_APP_`/`EXPO_PUBLIC_` + `sb_secret_`), Git-tracked `.env` files, Supabase-aware missing RLS & permissive `USING (true)` policies, hardcoded secrets (reusing `redactor.py`), dangerous execution/XSS/SQLi patterns (`shell=True`, `dangerouslySetInnerHTML`, `eval`, interpolated SQL), production misconfigs (`DEBUG = True`, wildcard CORS + credentials), missing Git/`.env.example`, and newly added dependencies in `git diff` (anti-slopsquatting).
- Supports `--json` (strictly clean stdout; `--write` notice goes to `stderr`), `--strict`, `--write` (`.bridge/exchange/AUDIT_PACKET.md`), `--max-findings`, and inline suppression (`# agy-audit: ignore` / `// agy-audit: ignore` / `-- agy-audit: ignore`).
- Automatically embeds a compact `## Automated Security Audit` summary inside `.bridge/exchange/REVIEW_PACKET.md` on `pack-state --review`, warns non-blockingly on `CRITICAL` secret leaks during `verify`, and surfaces audit counts + `git init` advice in `doctor`.
- Added **Strict Role Boundary** (`Gemini = read-only Ideator & Formal Auditor` with explicit `VERDICT: APPROVED` / `CHANGES_REQUESTED`, `AGY/IDE = Full Executor`), **Fast-Lane Security Exclusion** (logic/config changes only), **Anti-Slopsquatting**, and **Production Destructive Guardrail** across all bundled skills, rules (`bridge-cache-guard.md` stays `12` lines < `25`), and IDE adapters (`claude`, `cursor`, `codex`).
- Added **Adaptive Architecture & Infrastructure Decision Gate** in `agy-architect/SKILL.md` (tailored per profile) and upgraded `EXECUTION_BRIEF.md` (`## Out of Scope`, `## Security Invariants`) plus `roadmap.py` Phase 1 & Phase 3 OWASP 2025/2026 checklists.
- Added **`--profile auto`** project auto-detection for `init` and `checklist`.
- Replaced `.innerHTML` usage in `site/app.js` with safe DOM `createElement`/`textContent`.
- Added 9 unit tests (total `41/41` passing across Ubuntu & Windows Python 3.10-3.13) and bumped version to `0.5.0`.

## `v0.4.0` (2026-12-24) - Session Handoff & Resume (`HANDOFF_LATEST.md`)
- Added **`agy-looper handoff`** (`--note`, `--next`, `--resume`, `--print`, `--max-chars`, `--osc52`) to create a compact, secret/PII-redacted `.bridge/exchange/HANDOFF_LATEST.md` checkpoint right before starting a fresh chat.
- Reuses `.bridge/exchange/STATE.md` as the single source of truth (zero duplicate tracking), includes only the active `ROADMAP.md` phase, numeric strike status (`count/2`, zero raw internal logs), active contract goal/targets, git snapshot, and a ready-to-paste new-chat prompt.
- Added **Mode 5: Session Handoff & Resume** to `gemini-skill/agy-architect/SKILL.md` and bundled `gemini_agy_bridge/assets/gemini/SKILL.md`.
- Added unit test `test_handoff_creates_redacted_checkpoint_and_resume`.
- Bumped package version to `0.4.0` and updated `site/index.html` with `v0.4.0` handoff highlights and refined creator support copy.

## `v0.3.0` (2026-12-21) - Isolated `.bridge/exchange/`, SDLC Roadmap & PII Redaction
- Split `.bridge/exchange/` (safe redacted contracts) from `.bridge/internal/` (raw logs, snapshots, metrics, sync hashes).
- Added 6-profile guided SDLC `checklist`, PII/OS-path/data redaction, `.antigravityignore` automation, 2-Strike circuit breaker, 16-language AST/regex skeletons, and pre-edit `rollback`.
