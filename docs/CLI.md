# CLI Reference & Advanced Options (`agy-looper`)

Power users and IDE agents can invoke `agy-looper` directly (or via `python .bridge/run.py` inside any initialized project, or `python scripts/bridge.py` from a cloned repo).

## Commands

| Command | Options | Description |
| :--- | :--- | :--- |
| `init` | `--target PATH`, `--agent agy,claude,cursor,codex\|all`, `--force` | Install IDE agent files, `.bridge/` templates, `.bridge/run.py` launcher, and `.gitignore` entries |
| `pack-context` | `--files F ...`, `--skeleton`, `--max-chars 8000`, `--out PATH`, `--no-redact`, `--osc52`, `--target PATH` | Collect gitignore-aware file tree, `STATE.md`, and active/entry files (with AST/regex skeletons, redacted) |
| `pack-error` | `--log FILE`, `--cmd CMD`, `--timeout 60`, `--max-chars 6000`, `--no-redact`, `--osc52`, `--target PATH` | Collect failed log/command output (UTF-8/UTF-16 safe, 60 lines), `git status`, `git diff`, untracked & traceback-referenced files |
| `pack-state` | `--review`, `--max-chars 6000`, `--no-redact`, `--osc52`, `--target PATH` | Copy `.bridge/STATE.md` + `git status -s` (with `--review`, adds diff stat and changed-file skeletons for Gemini Web revisions) |
| `pull-brief` | `--disk`, `--file PATH`, `--raw`, `--force`, `--target PATH` | Auto-accept Folder Mode disk brief, `--file`, or unwrap clipboard markdown fences into `.bridge/EXECUTION_BRIEF.md` |
| `pull-fix` | `--disk`, `--file PATH`, `--raw`, `--force`, `--target PATH` | Auto-accept Folder Mode disk blueprint, `--file`, or unwrap clipboard markdown fences into `.bridge/FIX_BLUEPRINT.md` |
| `verify` | `--cmd CMD`, `--source auto\|brief\|fix`, `--timeout 60`, `--reset`, `--target PATH` | Run verification command, audit `## Target Files` drift, track consecutive strikes, and auto-trigger `pack-error` on Strike 2 (exit `2`) |
| `stats` | `--json`, `--target PATH` | Show local ROI metrics from `.bridge/metrics.json` (briefs, breakers, secrets redacted, est. turns saved) |
| `rollback` | `--list`, `--target PATH` | Restore pre-brief/pre-fix target files and `.bridge/STATE.md` from `.bridge/snapshots/latest/` |
| `skill` | `--print`, `--osc52` | Copy (or print) bundled Gemini Web `agy-architect` `SKILL.md` to clipboard |
| `doctor` | `--target PATH` | Check Python version, global/local CLI, clipboard tool, git status, and `.bridge/` health |

## Manual Installation Options

```bash
# Global via pipx
pipx install git+https://github.com/adamfadhlurahman/gemini-agy-looper.git

# Global via uv
uv tool install git+https://github.com/adamfadhlurahman/gemini-agy-looper.git

# Local clone (zero external dependencies)
git clone https://github.com/adamfadhlurahman/gemini-agy-looper.git
python gemini-agy-looper/scripts/bridge.py init --target /path/to/your-project
```

Note that `init` writes `.bridge/run.py` into every initialized project, so `python .bridge/run.py <command>` always works even when `agy-looper` is not on your `PATH`.

## Security & Secret Redaction

Before `pack-context`, `pack-error`, or `pack-state` writes `.bridge/PROJECT_CONTEXT.md`, `.bridge/ERROR_PACKET.md`, or `.bridge/REVIEW_PACKET.md`, or copies to your clipboard, the tool hard-excludes sensitive files (`.env`, `.env.*`, `*.pem`, `*.key`, `*credentials*`, SSH keys) from context/untracked excerpts and tracked diff hunks, and automatically masks:
- Google API keys (`AIza...`), GitHub tokens (`ghp_...`, `github_pat_...`), OpenAI/Anthropic/Stripe-style keys (`sk-...`), and AWS access keys (`AKIA...` / `ASIA...`)
- PEM private key blocks (`-----BEGIN ... PRIVATE KEY-----`)
- `Authorization: Bearer ...` / `Basic ...` headers
- URI credentials (`protocol://user:password@host`)
- Environment assignments matching `*API_KEY`, `*SERVER_KEY`, `*ACCESS_KEY`, `*SIGNING_KEY`, `*ENCRYPTION_KEY`, `*SECRET`, `*TOKEN`, `*PASSWORD`, `*PRIVATE_KEY`, `*CLIENT_SECRET`, or `*AUTH_KEY`

Pass `--no-redact` if you explicitly need raw unmasked text in an offline environment.

## Clipboard & Transport Notes

- **OS Clipboard**: Uses PowerShell `Set-Clipboard`/`Get-Clipboard` (`clip` fallback) on Windows, `pbcopy`/`pbpaste` on macOS, and `wl-copy`/`wl-paste`, `xclip`, or `xsel` on Linux.
- **Headless / SSH / Docker**: Pass `--osc52` to `pack-*` commands (auto-enabled on SSH TTY sessions) or use `--out FILE` and `--file FILE` with `pull-brief` / `pull-fix`.

| Transport | Latency & Setup | Read/Write Flow | Verdict |
| :--- | :--- | :--- | :--- |
| **Gemini Task Bridge-Only Folder Mode (Zero-Trust)** | Zero copy-paste + **100% OS-isolated from `.env`/secrets** | Attach only `<project>/.bridge/`; Gemini reads redacted `PROJECT_CONTEXT.md`/`ERROR_PACKET.md`/`REVIEW_PACKET.md` and writes briefs straight back | **Best when `.env` / secrets exist** |
| **Gemini Task Root Folder Mode** | Zero copy-paste; requires trusting `.geminiignore` inside project root | Gemini reads `.bridge/*` + non-sensitive code & writes `EXECUTION_BRIEF.md` / `FIX_BLUEPRINT.md` straight to disk | **Great for scratch/non-secret repos** |
| **Local-First + Smart Clipboard** | Instant, works everywhere (Web, Workspace, Linux, SSH) | Natural-language agent triggers with 4-backtick Copy-safe unwrapping | **Universal Default** |
| **GitHub Repo (Read-Only Context)** | Requires Git remote and push | Useful for inspecting public/connected repos; noisy for debug loops | **Optional complement** |
| **Google Drive + Symlink** | Sync delays, symlink per project, conflict risk | Web AI cannot write `.bridge/` files back locally | **Not recommended** |

## Troubleshooting

- **`agy-looper: command not found`**: Run `python .bridge/run.py <command>` inside any initialized project, or install globally with `pipx` / `uv`.
- **`pack-error --cmd` takes too long**: Prefer running `agy-looper verify` (uses `--timeout 60` and saves `.bridge/last_run.log` automatically), or lower `--timeout 15`.
- **`pull-brief` or `pull-fix` ignores disk file or rejects clipboard**: If Gemini Task wrote directly to `.bridge/`, pass `--disk` to force accepting the on-disk file; if pasting from Gemini Web, ensure you copied the brief/blueprint block (`## Goal` / `## Root Cause`), or pass `--force`.
