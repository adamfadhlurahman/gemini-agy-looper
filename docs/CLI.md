# CLI Reference & Advanced Options (`agy-looper`)

Power users and IDE agents can invoke `agy-looper` directly (or via `python .bridge/run.py` inside any initialized project, or `python scripts/bridge.py` from a cloned repo).

## Commands (`17` Subcommands)

| Command | Options | Description |
| :--- | :--- | :--- |
| `init` | `--target PATH`, `--agent agy,claude,cursor,codex\|all`, `--profile auto\|NAME`, `--no-roadmap`, `--no-tools`, `--force` | Install IDE agent files, `.bridge/exchange/` + `.bridge/internal/` layout, `.bridge/run.py` shim, optional `ROADMAP.md` (**15 profiles**: 6 coding + 9 non-coding; skip via `--no-roadmap`), `DESIGN_TOKENS.md` (UI) or `STYLE_LOCK.md` (non-coding + Role Split), secret-free `AVAILABLE_TOOLS.md` (skip via `--no-tools`), and profile-aware ignore rules |
| `upgrade` | `--target PATH`, `--agent auto\|agy\|claude\|cursor\|codex\|all`, `--no-tools`, `--dry-run` | Non-destructively refresh agent skills/rules, `.bridge/run.py`, `AVAILABLE_TOOLS.md`, and ignore entries without touching `STATE.md`, `ROADMAP.md`, `DESIGN_TOKENS.md`, or active briefs |
| `pack-context` | `--files F ...`, `--changed`, `--around F ...`, `--skeleton`, `--refresh-tools`, `--no-tools`, `--max-chars 8000`, `--out PATH`, `--no-redact`, `--osc52`, `--target PATH` | Collect gitignore-aware file tree, `STATE.md`, active `ROADMAP.md` phase, populated `DESIGN_TOKENS.md`/`STYLE_LOCK.md`, top profile-relevant tools, and target/changed files (with 1-hop import/caller skeletons via `--around`) |
| `pack-error` | `--log FILE`, `--cmd CMD`, `--timeout 60`, `--max-chars 6000`, `--no-redact`, `--osc52`, `--target PATH` | Collect failed log/command output (UTF-8/UTF-16 safe, 60 lines), `git status`, `git diff`, untracked & traceback-referenced files into `.bridge/exchange/ERROR_PACKET.md` |
| `pack-state` | `--review`, `--max-chars 6000`, `--no-redact`, `--osc52`, `--target PATH` | Copy `.bridge/exchange/STATE.md` + `git status -s` (with `--review`, writes `.bridge/exchange/REVIEW_PACKET.md` with diff stat, embedded `## Automated Security Audit`, and changed-file skeletons) |
| `handoff` | `--resume`, `--note TEXT`, `--next TEXT`, `--fresh`, `--max-chars 8000`, `--print`, `--no-redact`, `--osc52`, `--target PATH` | Write or resume compact, redacted `.bridge/exchange/HANDOFF_LATEST.md`; preserves Gemini's `Locked Session Notes`, `Dead Ends / Already Tried`, and `Non-Goals` automatically unless `--fresh` is passed |
| `audit` | `--target PATH`, `--staged`, `--release`, `--json`, `--strict`, `--write`, `--max-findings 50` | Run zero-dependency static security & hygiene scanner (`SEC-001`–`SEC-011`, including env-var drift, silent errors & hardcoded `localhost`; `--release` prints `GREEN/YELLOW/RED` Go-Live Scorecard; `--staged` scans Git staged files only) |
| `hook` | `install\|uninstall\|status`, `--strict`, `--target PATH` | Non-destructively manage the marker-bounded Git pre-commit hook running `audit --staged` (preserves existing user hooks; Python 3.10+ probe avoids Windows Store stubs) |
| `watch` | `--exec none\|agy\|claude\|codex`, `--exec-cmd CMD`, `--model M`, `--effort E`, `--timeout 180`, `--max-runs 3`, `--interval 2.0`, `--debounce 3.0`, `--allow-sensitive`, `--once`, `--no-bell`, `--osc52`, `--target PATH` | Safe local Folder Mode watcher (SHA-256 + debounce, zero UI scraping). Default `--exec none` auto-pulls, snapshots & copies trigger prompt. `--exec agy` runs official sandboxed `agy -p` (no `--dangerously-skip-permissions`), pauses on sensitive briefs, Strike 2 & every `--max-runs` (stay watch or switch manual) |
| `pull-brief` | `--disk`, `--file PATH`, `--raw`, `--force`, `--target PATH` | Auto-accept Folder Mode disk brief, `--file`, or unwrap clipboard markdown fences into `.bridge/exchange/EXECUTION_BRIEF.md` (saves pre-edit snapshot to `.bridge/internal/snapshots/latest/`) |
| `pull-fix` | `--disk`, `--file PATH`, `--raw`, `--force`, `--target PATH` | Auto-accept Folder Mode disk blueprint, `--file`, or unwrap clipboard markdown fences into `.bridge/exchange/FIX_BLUEPRINT.md` (saves pre-edit snapshot to `.bridge/internal/snapshots/latest/`) |
| `verify` | `--cmd CMD`, `--source auto\|brief\|fix`, `--timeout 60`, `--reset`, `--strict-branch`, `--target PATH` | Run verification command, save raw output to `.bridge/internal/last_run.log`, check `Branch:` mismatch (`--strict-branch` exits `3`), audit `## Target Files` drift, warn on CRITICAL secret leaks, and auto-trigger `pack-error` on Strike 2 (exit `2`) |
| `checklist` | `--profile auto\|NAME`, `--list-profiles`, `--status`, `--active`, `--check ID`, `--uncheck ID`, `--force`, `--target PATH` | Create, view, or toggle progressive roadmaps in `.bridge/exchange/ROADMAP.md` (6 coding + 9 non-coding: `creative-media`, `docs-office`, `research-academic`, `spreadsheet-ops`, `content-marketing`, `knowledge-notes`, `automation-nocode`, `writing-publishing`, `education-course`; or `auto`) |
| `stats` | `--json`, `--target PATH` | Show local ROI metrics from `.bridge/internal/metrics.json` (briefs, breakers, secrets/PII redacted, est. turns saved) |
| `rollback` | `--list`, `--target PATH` | Restore pre-brief/pre-fix target files and `.bridge/exchange/STATE.md` from `.bridge/internal/snapshots/latest/` |
| `skill` | `--print`, `--osc52` | Copy (or print) bundled Gemini Web `agy-architect` `SKILL.md` to clipboard |
| `doctor` | `--target PATH` | Check Python, CLI paths, clipboard tool, Git status, `.bridge/exchange/` layout, legacy flat migration warnings, `.gitignore`/`.geminiignore`/`.antigravityignore`, sensitive/data files, and `ROADMAP.md` progress |

## `.bridge/` Security Separation

- **`.bridge/exchange/`** (safe to attach directly in Gemini Task Folder Mode): contains **only** redacted contract & roadmap files (`PROJECT_CONTEXT.md`, `STATE.md`, `ERROR_PACKET.md`, `REVIEW_PACKET.md`, `ROADMAP.md`, `EXECUTION_BRIEF.md`, `FIX_BLUEPRINT.md`).
- **`.bridge/internal/`** (never attach to Gemini; ignored by `.gitignore`, `.geminiignore`, and `.antigravityignore`): stores raw `last_run.log`, `snapshots/latest/`, `strikes.json`, `metrics.json`, and `sync.json`.
- **`.bridge/run.py`**: thin local shim outside `exchange/` so `python .bridge/run.py <cmd>` keeps working seamlessly without exposing internals.

## Manual Installation Options

```bash
# Global via pipx
pipx install git+https://github.com/adamfadhlurahman/gemini-agy-looper.git

# Global via uv
uv tool install git+https://github.com/adamfadhlurahman/gemini-agy-looper.git

# Local clone (zero external dependencies)
git clone https://github.com/adamfadhlurahman/gemini-agy-looper.git
python gemini-agy-looper/scripts/bridge.py init --target /path/to/your-project --profile web-fullstack
```

Note that `init` writes `.bridge/run.py` into every initialized project, so `python .bridge/run.py <command>` always works even when `agy-looper` is not on your `PATH`.

## Security, Privacy & Redaction

Before `pack-context`, `pack-error`, or `pack-state` writes to `.bridge/exchange/` or copies to your clipboard, the tool:
1. **Hard-excludes sensitive files**: `.env`, `.env.*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.jks`, `*.keystore`, `*credentials*`, SSH keys (`id_rsa*`, `id_ed25519*`).
2. **Hard-excludes local data/document files**: `*.csv`, `*.tsv`, `*.xlsx`, `*.xls`, `*.pdf`, `*.db`, `*.sqlite`, `*.sqlite3`, `*.parquet`, `*.duckdb`, `*.dump`, `*.bak`, `*.sql.gz` (also added to `.geminiignore`).
3. **Masks credentials, OS usernames & basic PII**:
   - Google API keys (`AIza...`), GitHub tokens (`ghp_...`, `github_pat_...`), OpenAI/Anthropic/Stripe-style keys (`sk-...`), and AWS access keys (`AKIA...` / `ASIA...`)
   - PEM private key blocks (`-----BEGIN ... PRIVATE KEY-----`)
   - `Authorization: Bearer ...` / `Basic ...` headers and URI credentials (`protocol://user:password@host`)
   - Environment assignments matching `*API_KEY`, `*SERVER_KEY`, `*ACCESS_KEY`, `*SIGNING_KEY`, `*ENCRYPTION_KEY`, `*SECRET`, `*TOKEN`, `*PASSWORD`, `*PRIVATE_KEY`, `*CLIENT_SECRET`, or `*AUTH_KEY`
   - OS home paths containing usernames (`C:\Users\<name>\...`, `/Users/<name>/...`, `/home/<name>/...` -> `<USER>`)
   - Real email addresses (preserving `@example.com`/`@example.org` placeholders), Indonesian & international phone numbers (`+62...`, `08...`, `+<cc> ...-...`), and long numeric IDs (`13–19` digits, excluding Unix ms timestamps)

Pass `--no-redact` if you explicitly need raw unmasked text in an offline environment.

## Auto-Managed Ignore Files

`init` safely appends missing entries (idempotent, never overwrites existing rules) to:
- **`.gitignore`**: ignores ephemeral packets (`ERROR_PACKET.md`, `PROJECT_CONTEXT.md`, `REVIEW_PACKET.md`), `.bridge/internal/`, and `.bridge/run.py`.
- **`.geminiignore`**: blocks `.env*`, keys, `*credentials*`, `*secret*`, local data/DB files (`*.csv`, `*.xlsx`, `*.pdf`, `*.db`, `*.sqlite*`, `*.parquet`, etc.), `.bridge/internal/`, and `.bridge/run.py`.
- **`.antigravityignore`**: prevents Antigravity from re-scanning `.bridge/internal/`, `snapshots/`, `last_run.log`, and outgoing packets (`PROJECT_CONTEXT.md`, `ERROR_PACKET.md`, `REVIEW_PACKET.md`) while keeping `EXECUTION_BRIEF.md`, `FIX_BLUEPRINT.md`, `STATE.md`, and `ROADMAP.md` readable.

## Clipboard & Transport Notes

- **OS Clipboard**: Uses PowerShell `Set-Clipboard`/`Get-Clipboard` (`clip` fallback) on Windows, `pbcopy`/`pbpaste` on macOS, and `wl-copy`/`wl-paste`, `xclip`, or `xsel` on Linux.
- **Headless / SSH / Docker**: Pass `--osc52` to `pack-*` commands (auto-enabled on SSH TTY sessions) or use `--out FILE` and `--file FILE` with `pull-brief` / `pull-fix`.

| Transport | Latency & Setup | Read/Write Flow | Verdict |
| :--- | :--- | :--- | :--- |
| **Gemini Task `.bridge/exchange/` Folder Mode (Zero-Trust)** | Zero copy-paste + **100% OS-isolated from `.env`, raw logs, snapshots & data files** | Attach only `<project>/.bridge/exchange/`; Gemini reads redacted packets + active roadmap and writes briefs straight back | **Best default for real projects** |
| **Gemini Task Root Folder Mode** | Zero copy-paste; requires trusting `.geminiignore` inside project root | Gemini reads `.bridge/exchange/*` + non-sensitive code & writes briefs straight to disk | **Great for scratch/non-secret repos** |
| **Local-First + Smart Clipboard** | Instant, works everywhere (Web, Workspace, Linux, SSH) | Natural-language agent triggers with 4-backtick Copy-safe unwrapping | **Universal fallback** |
| **GitHub Repo (Read-Only Context)** | Requires Git remote and push | Useful for inspecting public/connected repos; noisy for debug loops | **Optional complement** |
| **Google Drive + Symlink** | Sync delays, symlink per project, conflict risk | Web AI cannot write `.bridge/` files back locally | **Not recommended** |

## Troubleshooting

- **`agy-looper: command not found`**: Run `python .bridge/run.py <command>` inside any initialized project, or install globally with `pipx` / `uv`.
- **Upgrading from an older flat `.bridge/` project**: Run `agy-looper init` (or `python .bridge/run.py init`) to auto-migrate contracts into `.bridge/exchange/` and internals into `.bridge/internal/`, and populate `.antigravityignore`.
- **`pack-error --cmd` takes too long**: Prefer running `agy-looper verify` (uses `--timeout 60` and saves `.bridge/internal/last_run.log` automatically), or lower `--timeout 15`.
- **`pull-brief` or `pull-fix` ignores disk file or rejects clipboard**: If Gemini Task wrote directly to `.bridge/exchange/`, pass `--disk` to force accepting the on-disk file; if pasting from Gemini Web, ensure you copied the brief/blueprint block (`## Goal` / `## Root Cause`), or pass `--force`.
