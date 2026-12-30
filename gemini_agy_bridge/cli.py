#!/usr/bin/env python3
"""Zero-dependency CLI for gemini-agy-bridge (Python 3.10+ stdlib only)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .clipboard import copy_to_clipboard, detect_clipboard_tool, read_from_clipboard
from .redactor import filter_sensitive_diff, is_data_path, is_excluded_path, is_sensitive_path, redact_secrets
from .roadmap import (
    PROFILES as ROADMAP_PROFILES,
    ROLE_CONTRACTS,
    format_active_phase,
    format_role_contract,
    format_status as format_roadmap_status,
    render_roadmap,
    toggle_item as toggle_roadmap_item,
)
from .security import (
    NON_CODING_PROFILES,
    audit_project,
    detect_project_profile,
    detect_project_profile_with_confidence,
    format_audit_json,
    format_audit_summary_md,
    format_audit_text,
)
from .skeleton import extract_skeleton, resolve_neighborhood
from .tools import (
    render_available_tools_md,
    scan_installed_tools,
    select_relevant_tools,
)

PACKAGE_ROOT = Path(__file__).resolve().parent
ASSETS_ROOT = PACKAGE_ROOT / "assets"

DEFAULT_MAX_ERROR_CHARS = 6000
DEFAULT_MAX_CONTEXT_CHARS = 8000
DEFAULT_CMD_TIMEOUT = 60
MAX_LOG_LINES = 60
MAX_DIFF_CHARS = 2500
MAX_UNTRACKED_CHARS = 1200
MAX_REFERENCED_CHARS = 1200
MAX_STATE_CHARS = 1000
MAX_ROADMAP_CHARS = 600
MAX_TREE_ENTRIES = 120

EXCHANGE_FILES = (
    "EXECUTION_BRIEF.md",
    "STATE.md",
    "ERROR_PACKET.md",
    "FIX_BLUEPRINT.md",
    "PROJECT_CONTEXT.md",
    "REVIEW_PACKET.md",
    "ROADMAP.md",
    "HANDOFF_LATEST.md",
    "DESIGN_TOKENS.md",
    "STYLE_LOCK.md",
    "AVAILABLE_TOOLS.md",
)

STATEFUL_EXCHANGE_FILES = (
    "STATE.md",
    "ROADMAP.md",
    "EXECUTION_BRIEF.md",
    "FIX_BLUEPRINT.md",
    "ERROR_PACKET.md",
    "REVIEW_PACKET.md",
    "HANDOFF_LATEST.md",
    "DESIGN_TOKENS.md",
    "STYLE_LOCK.md",
)

UI_PROFILES = {"web-fullstack", "mobile-app", "landing-static"}

HOOK_START = "# >>> agy-looper pre-commit >>>"
HOOK_END = "# <<< agy-looper pre-commit <<<"
_STATE_BRANCH_RE = re.compile(r"(?im)^branch:\s*([^\r\n]+)$")
_STATE_LOOP_RE = re.compile(r"(?im)^[ \t]*(?:[-*]\s+)?(?:\*\*)?loop:(?:\*\*)?\s*#?(\d+)\s*$")
_STATE_MODE_RE = re.compile(r"(?im)^mode:\s*(manual|watch)\s*$")
_STATE_PROFILE_RE = re.compile(r"(?im)^[ \t]*(?:[-*]\s+)?(?:\*\*)?profile:(?:\*\*)?\s*([a-z0-9\-]+)\s*$")
_REAL_HEX_RE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")

NON_CODING_BRIEF_TEMPLATE = """# EXECUTION_BRIEF

## Goal
- Describe the deliverable or revision in 1-2 plain sentences.

## Out of Scope
- List 1-2 items NOT to touch in this pass.

## Pre-Staged by Gemini (Optional)
- Already prepared assets/copy/formulas/scripts saved to target folder or inline (leave blank if N/A).
- Recommended AGY Tools: `<max 1-3 relevant tools from AVAILABLE_TOOLS.md, or none>`

## Inputs & Outputs
- Inputs: `<source files, media, PDF, spreadsheet, or references>`
- Outputs: `<target draft/export path>`

## Creative / Quality Spec
- Follow `.bridge/exchange/STYLE_LOCK.md` (tone, fonts, safe zones/margins, platform/contest rules).
- Note any specific timing, layout, citation, formula, or visual adjustments for this slice.

## Verify
```bash
# Quick check command or preview output step (followed by Perceptual & Target-App Reality Check)
```
"""

_WATCH_SENSITIVE_RE = re.compile(
    r"(?i)\b(?:auth(?:entication|orization)?|oauth|jwt|session|rls|row[- ]level security|"
    r"payment|webhook|stripe|midtrans|xendit|migration|drop\s+table|truncate\s+table|"
    r"migrate\s+reset|rm\s+-rf|git\s+push\s+--force|npm\s+install|pnpm\s+add|"
    r"yarn\s+add|pip\s+install|cargo\s+add|service_role|sb_secret_)\b"
)
_CODE_FILE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".rb", ".php", ".dart", ".swift", ".kt", ".vue", ".svelte"}

INTERNAL_FILES = (
    "last_run.log",
    "strikes.json",
    "metrics.json",
    "sync.json",
)

BRIDGE_GITIGNORE_ENTRIES = (
    ".bridge/exchange/ERROR_PACKET.md",
    ".bridge/exchange/PROJECT_CONTEXT.md",
    ".bridge/exchange/REVIEW_PACKET.md",
    ".bridge/exchange/AVAILABLE_TOOLS.md",
    ".bridge/internal/",
    ".bridge/run.py",
)

GEMINIIGNORE_SECRET_AND_DB_ENTRIES = (
    ".env",
    ".env.*",
    "!.env.example",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.keystore",
    "*credentials*",
    "*secret*",
    "id_rsa*",
    "id_ed25519*",
    "*.db",
    "*.sqlite",
    "*.sqlite3",
    "*.parquet",
    "*.duckdb",
    "*.dump",
    "*.bak",
    ".bridge/internal/",
    ".bridge/run.py",
)

GEMINIIGNORE_DOC_DATA_ENTRIES = (
    "*.csv",
    "*.tsv",
    "*.xlsx",
    "*.xls",
    "*.pdf",
)

GEMINIIGNORE_ENTRIES = GEMINIIGNORE_SECRET_AND_DB_ENTRIES + GEMINIIGNORE_DOC_DATA_ENTRIES

ANTIGRAVITYIGNORE_ENTRIES = (
    ".bridge/internal/",
    ".bridge/snapshots/",
    ".bridge/last_run.log",
    ".bridge/exchange/PROJECT_CONTEXT.md",
    ".bridge/exchange/ERROR_PACKET.md",
    ".bridge/exchange/REVIEW_PACKET.md",
    ".bridge/PROJECT_CONTEXT.md",
    ".bridge/ERROR_PACKET.md",
    ".bridge/REVIEW_PACKET.md",
)

BRIDGE_TEMPLATE_FILES = (
    "EXECUTION_BRIEF.md",
    "STATE.md",
    "ERROR_PACKET.md",
    "FIX_BLUEPRINT.md",
)

AGENT_FILE_MAP: dict[str, tuple[tuple[str, str], ...]] = {
    "agy": (
        ("agents/agy/SKILL.md", ".agents/skills/agy-bridge/SKILL.md"),
        ("agents/agy/bridge-cache-guard.md", ".agents/rules/bridge-cache-guard.md"),
        ("agents/agy/skill-bridge-context.md", ".agents/skills/bridge-context/SKILL.md"),
        ("agents/agy/skill-bridge-exec.md", ".agents/skills/bridge-exec/SKILL.md"),
        ("agents/agy/skill-bridge-fix.md", ".agents/skills/bridge-fix/SKILL.md"),
    ),
    "claude": (
        ("agents/claude/command-bridge-context.md", ".claude/commands/bridge-context.md"),
        ("agents/claude/command-bridge-exec.md", ".claude/commands/bridge-exec.md"),
        ("agents/claude/command-bridge-fix.md", ".claude/commands/bridge-fix.md"),
        ("agents/claude/bridge-cache-guard.md", ".claude/rules/bridge-cache-guard.md"),
    ),
    "cursor": (
        ("agents/cursor/agy-bridge.mdc", ".cursor/rules/agy-bridge.mdc"),
    ),
    "codex": (
        ("agents/codex/SKILL.md", ".agents/skills/agy-bridge/SKILL.md"),
    ),
}

IGNORED_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "env",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "target",
    ".bridge",
    ".agents",
    ".claude",
    ".cursor",
}

DEFAULT_CONTEXT_CANDIDATES = (
    "README.md",
    "pyproject.toml",
    "requirements.txt",
    "package.json",
    "tsconfig.json",
    "vite.config.ts",
    "vite.config.js",
    "prisma/schema.prisma",
    "Cargo.toml",
    "go.mod",
    "GEMINI.md",
    "CLAUDE.md",
    "AGENTS.md",
)

ENTRY_POINT_CANDIDATES = (
    "main.py",
    "app.py",
    "server.py",
    "manage.py",
    "backend/main.py",
    "api/index.py",
    "index.html",
    "src/main.py",
    "src/app.py",
    "src/main.ts",
    "src/main.tsx",
    "src/App.tsx",
    "src/App.jsx",
    "src/App.ts",
    "src/server.ts",
    "src/index.ts",
    "src/index.js",
    "server/index.ts",
    "app/page.tsx",
    "app/layout.tsx",
    "pages/index.tsx",
    "main.go",
    "src/main.rs",
)

BRIEF_MARKERS = ("# execution_brief", "## goal", "## target files", "## verification command")
FIX_MARKERS = ("# fix_blueprint", "## root cause", "## patch instructions", "## target files")


def _truncate_text(text: str, limit: int, marker: str = "\n... [truncated]") -> str:
    """Truncate text so its length never exceeds limit."""
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit <= len(marker):
        return text[:limit]
    return text[: limit - len(marker)] + marker


def _truncate_head(text: str, limit: int, marker: str = "... [truncated]\n") -> str:
    """Keep the tail of text within limit characters."""
    if limit <= 0:
        return ""
    if len(text) <= limit:
        return text
    if limit <= len(marker):
        return text[-limit:]
    return marker + text[-(limit - len(marker)) :]


def _tail_lines(text: str, max_lines: int = MAX_LOG_LINES) -> str:
    """Return the last max_lines lines from text."""
    if not text:
        return ""
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return "\n".join(lines)
    return "\n".join(lines[-max_lines:])


def _run_git(target: Path, args: list[str]) -> tuple[bool, str]:
    """Run a read-only git command inside target, failing gracefully."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=target,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        if result.returncode == 0:
            return True, result.stdout.rstrip()
        err = (result.stderr or result.stdout or "").strip()
        return False, err or f"git exited with {result.returncode}"
    except FileNotFoundError:
        return False, "git not found"
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)


def _is_git_repo(target: Path) -> bool:
    ok, out = _run_git(target, ["rev-parse", "--is-inside-work-tree"])
    return ok and out.strip() == "true"


def _ensure_ignore_entry(target: Path, entry: str, filename: str = ".gitignore") -> bool:
    """Ensure entry exists in target/<filename>. Returns True if modified."""
    ignore_path = target / filename
    if ignore_path.exists():
        existing = ignore_path.read_text(encoding="utf-8", errors="replace")
        lines = [line.strip() for line in existing.splitlines()]
        if entry in lines:
            return False
        prefix = "" if (not existing or existing.endswith("\n")) else "\n"
        ignore_path.write_text(f"{existing}{prefix}{entry}\n", encoding="utf-8")
        return True

    ignore_path.write_text(f"{entry}\n", encoding="utf-8")
    return True


def _ensure_gitignore_entry(target: Path, entry: str = ".bridge/exchange/ERROR_PACKET.md") -> bool:
    """Backwards-compatible wrapper for .gitignore entry insertion."""
    return _ensure_ignore_entry(target, entry, ".gitignore")


def _bridge_dir(target: Path) -> Path:
    return target / ".bridge"


def _exchange_dir(target: Path) -> Path:
    return target / ".bridge" / "exchange"


def _internal_dir(target: Path) -> Path:
    return target / ".bridge" / "internal"


def _find_files_matching(target: Path, predicate, limit: int = 4) -> list[str]:
    """Find up to limit files inside target matching predicate (skipping IGNORED_DIRS)."""
    found: list[str] = []
    for root, dirs, files in os.walk(target):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for fname in sorted(files):
            rel = (Path(root) / fname).relative_to(target).as_posix()
            if predicate(rel):
                found.append(rel)
                if len(found) >= limit:
                    return found
        # Cap walk depth to 3 levels to keep doctor instantaneous on huge repos
        depth = len(Path(root).relative_to(target).parts)
        if depth >= 3:
            dirs[:] = []
    return found


def _find_sensitive_files(target: Path, limit: int = 4) -> list[str]:
    """Find up to limit sensitive credential/key files inside target."""
    return _find_files_matching(target, is_sensitive_path, limit=limit)


def _find_data_files(target: Path, limit: int = 4) -> list[str]:
    """Find up to limit local data/document/db files inside target."""
    return _find_files_matching(target, is_data_path, limit=limit)


def _migrate_legacy_bridge_layout(target: Path) -> list[str]:
    """Migrate flat .bridge/* files into .bridge/exchange/ and .bridge/internal/."""
    bridge_dir = _bridge_dir(target)
    if not bridge_dir.is_dir():
        return []
    exchange_dir = _exchange_dir(target)
    internal_dir = _internal_dir(target)
    migrated: list[str] = []

    for name in EXCHANGE_FILES:
        legacy_path = bridge_dir / name
        dst_path = exchange_dir / name
        if legacy_path.is_file() and not dst_path.exists():
            exchange_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(legacy_path), str(dst_path))
            migrated.append(f"{name} -> exchange/{name}")

    for name in INTERNAL_FILES:
        legacy_path = bridge_dir / name
        dst_path = internal_dir / name
        if legacy_path.is_file() and not dst_path.exists():
            internal_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(legacy_path), str(dst_path))
            migrated.append(f"{name} -> internal/{name}")

    legacy_snaps = bridge_dir / "snapshots"
    dst_snaps = internal_dir / "snapshots"
    if legacy_snaps.is_dir() and not dst_snaps.exists():
        internal_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(legacy_snaps), str(dst_snaps))
        migrated.append("snapshots/ -> internal/snapshots/")

    return migrated


def _find_legacy_bridge_entries(target: Path) -> list[str]:
    """Detect remaining legacy flat .bridge/* files/dirs."""
    bridge_dir = _bridge_dir(target)
    if not bridge_dir.is_dir():
        return []
    found: list[str] = []
    for name in (*EXCHANGE_FILES, *INTERNAL_FILES):
        if (bridge_dir / name).is_file():
            found.append(name)
    if (bridge_dir / "snapshots").is_dir():
        found.append("snapshots/")
    return found


def _resolve_agents(raw_agent: str) -> list[str]:
    """Parse --agent flag (single, comma-separated, or 'all')."""
    tokens = [tok.strip().lower() for tok in raw_agent.split(",") if tok.strip()]
    if not tokens:
        return ["agy"]
    if "all" in tokens:
        return ["agy", "claude", "cursor", "codex"]

    valid = set(AGENT_FILE_MAP.keys())
    unknown = [tok for tok in tokens if tok not in valid]
    if unknown:
        raise ValueError(
            f"Unknown agent(s): {', '.join(unknown)}. Choose from: agy, claude, cursor, codex, all"
        )
    # Deduplicate preserving order
    seen: set[str] = set()
    ordered: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            ordered.append(tok)
    return ordered


def _write_local_runner(bridge_dir: Path) -> Path:
    """Write .bridge/run.py so IDE agents always have a deterministic local runner."""
    runner_path = bridge_dir / "run.py"
    pkg_parent = repr(str(PACKAGE_ROOT.parent))
    runner_code = (
        "#!/usr/bin/env python3\n"
        '"""Local zero-config runner generated by gemini-agy-looper init."""\n\n'
        "from __future__ import annotations\n\n"
        "import sys\n"
        "from pathlib import Path\n\n"
        f"PACKAGE_PARENT = Path({pkg_parent})\n"
        "if PACKAGE_PARENT.is_dir() and str(PACKAGE_PARENT) not in sys.path:\n"
        "    sys.path.insert(0, str(PACKAGE_PARENT))\n\n"
        "from gemini_agy_bridge.cli import main\n\n"
        'if __name__ == "__main__":\n'
        "    raise SystemExit(main())\n"
    )
    runner_path.write_text(runner_code, encoding="utf-8")
    return runner_path


def cmd_init(args: argparse.Namespace) -> int:
    """Initialize agent skills/rules and .bridge/ contract files in target directory."""
    try:
        agents = _resolve_agents(args.agent)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    target = Path(args.target).resolve()
    target.mkdir(parents=True, exist_ok=True)

    installed_paths: list[str] = []
    copied_destinations: set[Path] = set()

    for agent_name in agents:
        for src_rel, dst_rel in AGENT_FILE_MAP[agent_name]:
            src = ASSETS_ROOT / src_rel
            dst = target / dst_rel
            if not src.exists():
                print(f"Error: missing bundled asset {src}", file=sys.stderr)
                return 1
            if dst in copied_destinations:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            copied_destinations.add(dst)
            installed_paths.append(dst_rel)

    bridge_dir = _bridge_dir(target)
    exchange_dir = _exchange_dir(target)
    internal_dir = _internal_dir(target)
    bridge_dir.mkdir(parents=True, exist_ok=True)
    exchange_dir.mkdir(parents=True, exist_ok=True)
    internal_dir.mkdir(parents=True, exist_ok=True)

    migrated_legacy = _migrate_legacy_bridge_layout(target)

    templates_dir = ASSETS_ROOT / "bridge"
    for name in BRIDGE_TEMPLATE_FILES:
        src = templates_dir / name
        dst = exchange_dir / name
        if not src.exists():
            print(f"Error: missing bundled template {src}", file=sys.stderr)
            return 1
        if args.force or not dst.exists():
            shutil.copy2(src, dst)
            if name in ("EXECUTION_BRIEF.md", "FIX_BLUEPRINT.md"):
                _record_contract_hash(target, name, _read_text_smart(dst))
        elif name in ("EXECUTION_BRIEF.md", "FIX_BLUEPRINT.md"):
            sync_data = _load_json(internal_dir / "sync.json", {})
            if name not in sync_data:
                _record_contract_hash(target, name, _read_text_smart(dst))

    _write_local_runner(bridge_dir)
    current_branch = _current_git_branch(target)
    _set_state_branch_if_unset(exchange_dir / "STATE.md", current_branch)

    roadmap_created = False
    design_tokens_created = False
    style_lock_created = False
    no_roadmap = bool(getattr(args, "no_roadmap", False))
    brownfield, brownfield_reason = _detect_brownfield(target)
    raw_profile = getattr(args, "profile", None)
    detected_profile, profile_confident = detect_project_profile_with_confidence(target)
    profile = detected_profile if raw_profile == "auto" else raw_profile
    effective_profile = profile or (detected_profile if profile_confident else "")
    is_non_coding = effective_profile in NON_CODING_PROFILES

    if profile:
        if profile not in ROADMAP_PROFILES:
            valid = ", ".join(ROADMAP_PROFILES.keys())
            print(f"Error: Unknown profile '{profile}'. Choose from: {valid}", file=sys.stderr)
            return 1
        _set_state_profile(exchange_dir / "STATE.md", profile)
        if not no_roadmap:
            roadmap_text = render_roadmap(profile)
            roadmap_path = exchange_dir / "ROADMAP.md"
            if args.force or not roadmap_path.exists():
                roadmap_path.write_text(roadmap_text, encoding="utf-8")
                roadmap_created = True
        if _maybe_create_design_tokens(target, profile, force=args.force):
            design_tokens_created = True
        if _maybe_create_style_lock(target, profile, force=args.force):
            style_lock_created = True
        if is_non_coding:
            brief_dst = exchange_dir / "EXECUTION_BRIEF.md"
            if args.force or not brief_dst.exists() or "## Security Invariants" in _read_text_smart(brief_dst):
                brief_dst.write_text(NON_CODING_BRIEF_TEMPLATE, encoding="utf-8")
                _record_contract_hash(target, "EXECUTION_BRIEF.md", NON_CODING_BRIEF_TEMPLATE)
    elif not no_roadmap and not (exchange_dir / "ROADMAP.md").exists():
        if profile_confident:
            print(
                f"- Detected project profile: {detected_profile} "
                "(run `agy-looper checklist --profile auto` to generate ROADMAP.md)."
            )
            if detected_profile in NON_CODING_PROFILES:
                _set_state_profile(exchange_dir / "STATE.md", detected_profile)
                if _maybe_create_style_lock(target, detected_profile, force=args.force):
                    style_lock_created = True
                brief_dst = exchange_dir / "EXECUTION_BRIEF.md"
                if args.force or "## Security Invariants" in _read_text_smart(brief_dst):
                    brief_dst.write_text(NON_CODING_BRIEF_TEMPLATE, encoding="utf-8")
                    _record_contract_hash(target, "EXECUTION_BRIEF.md", NON_CODING_BRIEF_TEMPLATE)
        else:
            print(
                "- Folder is empty or ambiguous; choose mode explicitly via "
                "`--profile web-fullstack|cli-script|creative-media|docs-office|research-academic|"
                "spreadsheet-ops|content-marketing|knowledge-notes|automation-nocode|writing-publishing|education-course` "
                "(or tell @agy-architect what you are building in Turn 1)."
            )
    if design_tokens_created:
        print(f"- Created UI design tokens template: {exchange_dir / 'DESIGN_TOKENS.md'}")
    if style_lock_created:
        print(f"- Created non-coding style lock template: {exchange_dir / 'STYLE_LOCK.md'}")
    tools_manifest_note = ""
    if not bool(getattr(args, "no_tools", False)):
        inv = scan_installed_tools(target)
        tools_path = exchange_dir / "AVAILABLE_TOOLS.md"
        tools_path.write_text(render_available_tools_md(inv), encoding="utf-8")
        tc = inv.counts()
        tools_manifest_note = (
            f"- Generated .bridge/exchange/AVAILABLE_TOOLS.md "
            f"({tc['plugins']} plugins, {tc['skills']} skills, {tc['mcps']} MCPs, {tc['workspace']} local)"
        )

    # Archive deprecated .agents/workflows/bridge-*.md if upgrading from an older install
    archived_workflows: list[str] = []
    if "agy" in agents:
        legacy_dir = target / ".agents" / "workflows"
        for legacy_name in ("bridge-context.md", "bridge-exec.md", "bridge-fix.md"):
            legacy_file = legacy_dir / legacy_name
            if legacy_file.is_file():
                backup_file = legacy_dir / f"{legacy_name}.bak"
                if not backup_file.exists():
                    legacy_file.rename(backup_file)
                else:
                    legacy_file.unlink()
                archived_workflows.append(legacy_name)

    added_ignores: list[str] = []
    for entry in BRIDGE_GITIGNORE_ENTRIES:
        if _ensure_ignore_entry(target, entry, ".gitignore"):
            added_ignores.append(entry)

    active_gemini_ignores = (
        GEMINIIGNORE_SECRET_AND_DB_ENTRIES if is_non_coding else GEMINIIGNORE_ENTRIES
    )
    added_gemini_ignores: list[str] = []
    for entry in active_gemini_ignores:
        if _ensure_ignore_entry(target, entry, ".geminiignore"):
            added_gemini_ignores.append(entry)

    added_agy_ignores: list[str] = []
    for entry in ANTIGRAVITYIGNORE_ENTRIES:
        if _ensure_ignore_entry(target, entry, ".antigravityignore"):
            added_agy_ignores.append(entry)

    if is_non_coding:
        print(
            f"[INFO] Non-coding profile `{effective_profile}` active: secrets (.env/keys) and raw DBs stay blocked, "
            "while working docs (.pdf/.docx/.pptx/.xlsx/.csv/.srt) remain readable. Never place IDs or bank statements in this folder."
        )
        rc_text = format_role_contract(effective_profile)
        if rc_text:
            print(rc_text)

    print(f"Initialized gemini-agy-looper in {target}")
    print(f"- Agents configured: {', '.join(agents)} ({len(installed_paths)} file(s))")
    print(
        "- .bridge/exchange/ (safe folder for Gemini Task) + .bridge/internal/ "
        "+ .bridge/run.py shim ready"
    )
    if tools_manifest_note:
        print(tools_manifest_note)
    if migrated_legacy:
        print(f"- Migrated legacy .bridge/ layout ({len(migrated_legacy)} item(s))")
    if roadmap_created:
        print(f"- Created .bridge/exchange/ROADMAP.md (profile: {profile})")
    if archived_workflows:
        print(
            "- Archived deprecated .agents/workflows/: "
            f"{', '.join(archived_workflows)} (migrated to .agents/skills/)"
        )
    if added_ignores:
        print(f"- Added {', '.join(added_ignores)} to {target / '.gitignore'}")
    if added_gemini_ignores:
        print(
            f"- Added {len(added_gemini_ignores)} secret/data protection pattern(s) to "
            f"{target / '.geminiignore'}"
        )
    if added_agy_ignores:
        print(
            f"- Added {len(added_agy_ignores)} internal/packet exclusion(s) to "
            f"{target / '.antigravityignore'}"
        )
    if shutil.which("agy-looper") is None:
        print(
            "- Global `agy-looper` not on PATH; IDE agents can run `python .bridge/run.py` directly "
            "(or install globally via `pipx install .`)."
        )
    if brownfield:
        print(f"[INFO] Existing / brownfield project detected ({brownfield_reason}); zero app source files modified.")
        print("  1. Safe start: use a branch (`git checkout -b chore/add-looper`) or verify `git status`.")
        print("  2. Baseline: run `agy-looper audit` (do not blindly rewrite old code).")
        print("  3. Context: run `agy-looper pack-context --skeleton` (or `--around <entry_file>`) so Gemini respects existing code.")
    print(
        "- Workflow mode: default is `manual` (safe copy/paste). "
        "For semi-auto Folder Mode, run `agy-looper watch` (or `--exec agy`)."
    )
    return 0


def _collect_repo_tree(target: Path, max_entries: int = MAX_TREE_ENTRIES) -> str:
    """Collect a compact relative file list, respecting gitignore when available."""
    rel_paths: list[str] = []
    if _is_git_repo(target):
        ok, out = _run_git(target, ["ls-files", "--cached", "--others", "--exclude-standard"])
        if ok and out:
            for raw in out.splitlines():
                p = raw.strip()
                if not p:
                    continue
                top_dir = p.split("/", 1)[0]
                if top_dir in IGNORED_DIRS:
                    continue
                rel_paths.append(p)

    if not rel_paths:
        for root, dirs, files in os.walk(target):
            dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
            for fname in sorted(files):
                full = Path(root) / fname
                rel = full.relative_to(target).as_posix()
                rel_paths.append(rel)
                if len(rel_paths) >= max_entries + 1:
                    break
            if len(rel_paths) >= max_entries + 1:
                break

    if not rel_paths:
        return "(empty directory)"

    truncated = len(rel_paths) > max_entries
    shown = rel_paths[:max_entries]
    tree_text = "\n".join(shown)
    if truncated:
        tree_text += f"\n... ({len(rel_paths) - max_entries} more files omitted)"
    return tree_text


def _decode_stream(data: str | bytes | None) -> str:
    """Decode subprocess stdout/stderr output safely."""
    if data is None:
        return ""
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return data


def _read_text_smart(path: Path) -> str:
    """Read text file handling UTF-8, UTF-8 BOM, UTF-16 BOM, and universal newlines."""
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    elif raw.startswith(b"\xef\xbb\xbf"):
        text = raw.decode("utf-8-sig", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _split_leading_env_vars(cmd: str) -> tuple[dict[str, str], str]:
    """Extract leading POSIX VAR=VAL tokens so Unix-style test commands also work on Windows."""
    extra_env: dict[str, str] = {}
    rest = cmd.lstrip()
    env_tok_re = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(\"[^\"]*\"|'[^']*'|[^\s]+)(?:\s+|$)")
    while True:
        m = env_tok_re.match(rest)
        if not m:
            break
        remainder = rest[m.end() :]
        if not remainder.strip():
            break
        val = m.group(2)
        if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
            val = val[1:-1]
        extra_env[m.group(1)] = val
        rest = remainder.lstrip()
    return extra_env, rest


def _collect_error_output(args: argparse.Namespace, target: Path) -> tuple[str, str]:
    """Collect failed command label and last 60 lines of output."""
    cmd_label = args.cmd or "(not specified)"
    timeout_sec = max(1, getattr(args, "timeout", DEFAULT_CMD_TIMEOUT))

    if args.log:
        log_path = Path(args.log)
        if not log_path.is_absolute():
            candidate = target / log_path
            if candidate.exists():
                log_path = candidate
        if not log_path.exists():
            return cmd_label, f"(log file not found: {args.log})"
        raw = _read_text_smart(log_path)
        return cmd_label, _tail_lines(raw, MAX_LOG_LINES) or "(log file is empty)"

    if args.cmd:
        extra_env, run_cmd = _split_leading_env_vars(args.cmd)
        cmd_env = os.environ.copy()
        cmd_env.update(extra_env)
        try:
            proc = subprocess.run(  # agy-audit: ignore (intentional shell execution for user pack-error --cmd)
                run_cmd,
                shell=True,
                cwd=target,
                env=cmd_env,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=timeout_sec,
                check=False,
            )
            combined_parts = []
            if proc.stdout:
                combined_parts.append(proc.stdout.rstrip())
            if proc.stderr:
                combined_parts.append(proc.stderr.rstrip())
            combined = "\n".join(part for part in combined_parts if part)
            cmd_label = f"{args.cmd} (exit {proc.returncode})"
            return cmd_label, _tail_lines(combined, MAX_LOG_LINES) or "(no stdout/stderr)"
        except subprocess.TimeoutExpired as exc:
            combined_parts = [
                part.rstrip()
                for part in (_decode_stream(exc.stdout), _decode_stream(exc.stderr))
                if part and part.strip()
            ]
            combined = "\n".join(combined_parts)
            cmd_label = f"{args.cmd} (timed out after {timeout_sec}s)"
            return cmd_label, _tail_lines(combined, MAX_LOG_LINES) or "(timed out with no output)"
        except (OSError, subprocess.SubprocessError) as exc:
            return cmd_label, f"(failed to execute command: {exc})"

    if not sys.stdin.isatty():
        raw = sys.stdin.read()
        return cmd_label, _tail_lines(raw, MAX_LOG_LINES) or "(stdin was empty)"

    return cmd_label, "(no --log, --cmd, or stdin output provided)"


_TRACE_PY_RE = re.compile(r'File\s+["\']([^"\']+)["\']\s*,\s*line\s+(\d+)')
_TRACE_COLON_RE = re.compile(r'(?<![A-Za-z0-9_])([A-Za-z0-9_./\\-]+\.[A-Za-z0-9]{1,8}):(\d+)(?::\d+)?')
_DIFF_FILE_RE = re.compile(r'^diff --git (?:"a/(.+?)"|a/(\S+)) (?:"b/(.+?)"|b/(\S+))$', re.MULTILINE)


def _resolve_repo_file(raw_path: str, target: Path) -> str | None:
    """Normalize a candidate file path from logs into a safe target-relative POSIX path."""
    cleaned = raw_path.strip().strip("\"'()[]").replace("\\", "/")
    if not cleaned or cleaned.startswith(("http://", "https://")):
        return None
    p = Path(cleaned)
    try:
        resolved = p.resolve() if p.is_absolute() else (target / cleaned).resolve()
        rel = resolved.relative_to(target.resolve()).as_posix()
    except (OSError, ValueError):
        return None
    top_dir = rel.split("/", 1)[0]
    if top_dir in IGNORED_DIRS or is_excluded_path(rel) or not resolved.is_file():
        return None
    return rel


def _extract_traceback_refs(
    log_tail: str, target: Path, excluded_rels: set[str]
) -> list[tuple[str, int | None]]:
    """Extract existing non-sensitive repo files (and line numbers) referenced in log_tail."""
    refs: list[tuple[str, int | None]] = []
    seen: set[str] = set(excluded_rels)
    for pattern in (_TRACE_PY_RE, _TRACE_COLON_RE):
        for match in pattern.finditer(log_tail):
            rel = _resolve_repo_file(match.group(1), target)
            if not rel or rel in seen:
                continue
            seen.add(rel)
            try:
                line_no = int(match.group(2))
            except (TypeError, ValueError):
                line_no = None
            refs.append((rel, line_no))
    return refs


def _format_source_window(path: Path, rel: str, line_no: int | None, budget: int) -> str:
    """Format a compact file excerpt centered around line_no when provided."""
    raw = _read_text_smart(path).strip()
    if not raw:
        return ""
    lines = raw.splitlines()
    if line_no and line_no > 0 and len(lines) > 35:
        start = max(1, line_no - 12)
        end = min(len(lines), line_no + 15)
        numbered = "\n".join(f"{idx}: {lines[idx - 1]}" for idx in range(start, end + 1))
        excerpt = _truncate_text(numbered, max(120, budget - 48))
        return f"### `{rel}` (around line {line_no})\n```text\n{excerpt}\n```"
    excerpt = _truncate_text(raw, max(120, budget - 40))
    return f"### `{rel}`\n```text\n{excerpt}\n```"


def _collect_referenced_sources(
    target: Path,
    log_tail: str,
    excluded_rels: set[str],
    allow_entry_fallback: bool,
) -> str:
    """Collect focused source excerpts referenced by traceback or entry points (non-git fallback)."""
    candidates = _extract_traceback_refs(log_tail, target, excluded_rels)
    if not candidates and allow_entry_fallback:
        seen = set(excluded_rels)
        for entry in ENTRY_POINT_CANDIDATES:
            if entry in seen or is_excluded_path(entry):
                continue
            if (target / entry).is_file():
                candidates.append((entry, None))
                seen.add(entry)
            if len(candidates) >= 2:
                break

    if not candidates:
        return ""

    snippets: list[str] = []
    budget = MAX_REFERENCED_CHARS
    for rel, line_no in candidates[:2]:
        if budget <= 120:
            break
        block = _format_source_window(target / rel, rel, line_no, min(budget, MAX_REFERENCED_CHARS // 2 + 200))
        if not block:
            continue
        snippets.append(block)
        budget -= len(block)
    return "\n\n".join(snippets)


def _collect_git_error_context(target: Path, log_tail: str) -> tuple[str, str, str, str]:
    """Collect git status/diff-stat, diff, untracked excerpts, and traceback-referenced files."""
    if not _is_git_repo(target):
        referenced = _collect_referenced_sources(
            target, log_tail, excluded_rels=set(), allow_entry_fallback=True
        )
        return "(not a git repository)", "(not a git repository)", "", referenced

    ok_head, _ = _run_git(target, ["rev-parse", "--verify", "HEAD"])
    diff_args = ["diff", "HEAD"] if ok_head else ["diff", "--cached"]
    stat_args = ["diff", "--stat", "HEAD"] if ok_head else ["diff", "--cached", "--stat"]

    ok_status, status_out = _run_git(target, ["status", "-s"])
    ok_stat, stat_out = _run_git(target, stat_args)
    ok_diff, diff_out = _run_git(target, diff_args)

    stat_parts = []
    if ok_status and status_out:
        stat_parts.append(f"Status:\n{status_out}")
    if ok_stat and stat_out:
        stat_parts.append(f"Diff stat:\n{stat_out}")
    diff_stat = "\n".join(stat_parts) if stat_parts else "(clean working tree)"
    diff_body = diff_out or "(no tracked diff)" if ok_diff else f"(git unavailable: {diff_out})"

    diff_rels: set[str] = set()
    if ok_diff and diff_out:
        for m in _DIFF_FILE_RE.finditer(diff_out):
            for grp in m.groups():
                if grp:
                    diff_rels.add(grp.replace("\\", "/"))

    untracked_rel: list[str] = []
    ok_untracked, untracked_out = _run_git(
        target, ["ls-files", "--others", "--exclude-standard"]
    )
    if ok_untracked and untracked_out:
        for raw_line in untracked_out.splitlines():
            rel = raw_line.strip().strip('"')
            if not rel:
                continue
            top_dir = rel.split("/", 1)[0]
            base_name = Path(rel).name.lower()
            if (
                top_dir in IGNORED_DIRS
                or is_excluded_path(rel)
                or base_name in {".gitignore", ".geminiignore", ".antigravityignore"}
            ):
                continue
            full = target / rel
            if full.is_file():
                untracked_rel.append(rel)

    # Prioritize untracked files mentioned in the stack trace/log output
    log_lower = log_tail.lower()
    untracked_rel.sort(
        key=lambda r: (0 if (r.lower() in log_lower or Path(r).name.lower() in log_lower) else 1, r)
    )

    snippets: list[str] = []
    shown_untracked: set[str] = set()
    budget = MAX_UNTRACKED_CHARS
    for rel in untracked_rel[:2]:
        if budget <= 120:
            break
        raw = _read_text_smart(target / rel).strip()
        if not raw:
            continue
        excerpt = _truncate_text(raw, min(budget, MAX_UNTRACKED_CHARS // 2 + 200))
        block = f"### `{rel}` (untracked)\n```text\n{excerpt}\n```"
        snippets.append(block)
        shown_untracked.add(rel)
        budget -= len(block)

    referenced = _collect_referenced_sources(
        target,
        log_tail,
        excluded_rels=diff_rels | shown_untracked,
        allow_entry_fallback=False,
    )
    return diff_stat, diff_body, "\n\n".join(snippets), referenced


_COMMON_ERROR_HINTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)\bEADDRINUSE\b|address already in use"), "Port is already in use by another running process; stop the old dev server or pick another port."),
    (re.compile(r"(?i)\b(?:ModuleNotFoundError|ERR_MODULE_NOT_FOUND|Cannot find module)\b"), "Missing package or wrong import path; check relative path spelling or install the dependency in the active environment."),
    (re.compile(r"(?i)\bCORS\b|Access-Control-Allow-Origin"), "Backend CORS policy blocked the frontend origin; add the exact frontend URL to the server allowlist."),
    (re.compile(r"(?i)\b(?:401|Unauthorized|Invalid API key|Authentication required)\b"), "Auth token or API key is missing, expired, or misnamed in env vars."),
    (re.compile(r"(?i)\b(?:row-level security|RLS policy|403 Forbidden|permission denied)\b"), "Database RLS policy or permission check blocked this request; verify auth session and policy rules."),
    (re.compile(r"(?i)Hydration failed|did not match\. Server:|hydrating"), "SSR/client HTML mismatch; avoid rendering non-deterministic values (Date.now, Math.random, window) during initial render."),
    (re.compile(r"(?i)\bECONNREFUSED\b|connection refused"), "Target server or database is not running (or host/port env var is wrong)."),
    (re.compile(r"(?i)\b(?:SyntaxError|Unexpected token)\b"), "Code syntax typo (missing bracket, comma, quote, or invalid ESM/CJS syntax) near the reported line."),
    (re.compile(r"(?i)Cannot read propert(?:y|ies) of (?:undefined|null)|'NoneType' object has no attribute"), "Missing null/undefined check before accessing a nested field; handle loading/empty states."),
    (re.compile(r"(?i)\b(?:JSONDecodeError|Unexpected end of JSON|Unexpected token < in JSON)\b"), "Response was HTML or empty instead of JSON; check API route URL, status code, or server error logs."),
    (re.compile(r"(?i)\b(?:ENOENT|FileNotFoundError)\b"), "Referenced file/directory does not exist at that path or command ran from the wrong working directory."),
    (re.compile(r"(?i)\b(?:PermissionError|EACCES)\b"), "Insufficient OS file permissions or file is locked by another running process."),
)


def _diagnose_common_error(log_tail: str) -> str:
    """Return a concise 1-line deterministic hint for common beginner failures, or ''."""
    for pattern, hint in _COMMON_ERROR_HINTS:
        if pattern.search(log_tail):
            return hint
    return ""


def _format_error_packet(
    cmd_label: str,
    log_tail: str,
    diff_stat: str,
    diff_body: str,
    state_body: str,
    max_chars: int,
    untracked_body: str = "",
    referenced_body: str = "",
) -> str:
    """Build ERROR_PACKET.md strictly capped at max_chars."""
    quick_hint = _diagnose_common_error(log_tail)
    hint_section = f"## Quick Hint (Deterministic)\n- {quick_hint}\n\n" if quick_hint else ""

    def render(
        cur_log: str,
        cur_stat: str,
        cur_diff: str,
        cur_untracked: str,
        cur_referenced: str,
        cur_state: str,
    ) -> str:
        untracked_section = (
            f"\n## Untracked Files\n{cur_untracked}\n" if cur_untracked else ""
        )
        referenced_section = (
            f"\n## Referenced Source Files\n{cur_referenced}\n" if cur_referenced else ""
        )
        return (
            "# ERROR_PACKET\n\n"
            f"## Failed Command\n`{cmd_label}`\n\n"
            f"{hint_section}"
            "## Last 60 Lines of Output\n"
            f"```text\n{cur_log}\n```\n\n"
            "## Git Status & Diff Stat\n"
            f"```text\n{cur_stat}\n```\n\n"
            "## Truncated Git Diff\n"
            f"```diff\n{cur_diff}\n```\n"
            f"{untracked_section}"
            f"{referenced_section}\n"
            "## Current State (.bridge/exchange/STATE.md)\n"
            f"```markdown\n{cur_state}\n```\n"
        )

    cur_diff = _truncate_text(diff_body, MAX_DIFF_CHARS)
    cur_untracked = _truncate_text(untracked_body, MAX_UNTRACKED_CHARS) if untracked_body else ""
    cur_referenced = _truncate_text(referenced_body, MAX_REFERENCED_CHARS) if referenced_body else ""
    cur_state = _truncate_text(state_body, MAX_STATE_CHARS)
    cur_log = log_tail
    cur_stat = _truncate_text(diff_stat, 800)

    packet = render(cur_log, cur_stat, cur_diff, cur_untracked, cur_referenced, cur_state)
    if len(packet) <= max_chars:
        return packet

    for field_name, shrink_fn in (
        ("referenced", _truncate_text),
        ("untracked", _truncate_text),
        ("diff", _truncate_text),
        ("log", _truncate_head),
        ("stat", _truncate_text),
        ("state", _truncate_text),
    ):
        if field_name == "referenced":
            if not cur_referenced:
                continue
            overhead = len(packet) - len(cur_referenced)
            cur_referenced = shrink_fn(cur_referenced, max_chars - overhead) if overhead < max_chars else ""
        elif field_name == "untracked":
            if not cur_untracked:
                continue
            overhead = len(packet) - len(cur_untracked)
            cur_untracked = shrink_fn(cur_untracked, max_chars - overhead) if overhead < max_chars else ""
        elif field_name == "diff":
            overhead = len(packet) - len(cur_diff)
            cur_diff = shrink_fn(cur_diff, max_chars - overhead) if overhead < max_chars else "... [omitted]"
        elif field_name == "log":
            overhead = len(packet) - len(cur_log)
            cur_log = shrink_fn(cur_log, max_chars - overhead) if overhead < max_chars else "... [omitted]"
        elif field_name == "stat":
            overhead = len(packet) - len(cur_stat)
            cur_stat = shrink_fn(cur_stat, max_chars - overhead) if overhead < max_chars else "... [omitted]"
        else:
            overhead = len(packet) - len(cur_state)
            cur_state = shrink_fn(cur_state, max_chars - overhead) if overhead < max_chars else "... [omitted]"

        packet = render(cur_log, cur_stat, cur_diff, cur_untracked, cur_referenced, cur_state)
        if len(packet) <= max_chars:
            return packet

    return _truncate_text(packet, max_chars)


DEFAULT_METRICS = {
    "context_packs": 0,
    "briefs_pulled": 0,
    "fixes_pulled": 0,
    "verifications_passed": 0,
    "verifications_failed": 0,
    "breakers_triggered": 0,
    "secrets_redacted": 0,
}


def _estimate_tokens(text: str) -> int:
    """Rough ~4 chars/token estimate for packet sizing output."""
    return max(1, (len(text) + 3) // 4) if text else 0


def _load_json(path: Path, default: dict) -> dict:
    if not path.is_file():
        return dict(default)
    try:
        loaded = json.loads(_read_text_smart(path))
        if isinstance(loaded, dict):
            merged = dict(default)
            merged.update(loaded)
            return merged
    except (OSError, ValueError):  # agy-audit: ignore - fall back to default state JSON
        pass
    return dict(default)


def _save_json(path: Path, payload: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except OSError:  # agy-audit: ignore - best-effort telemetry/metrics persistence
        pass


def _sha256_text(text: str) -> str:
    """Return hex SHA-256 of normalized text."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _record_contract_hash(target: Path, filename: str, content: str) -> None:
    """Persist last known SHA-256 hash of a .bridge/exchange/ contract file for Folder Mode."""
    sync_path = _internal_dir(target) / "sync.json"
    sync_data = _load_json(sync_path, {})
    sync_data[filename] = _sha256_text(content)
    _save_json(sync_path, sync_data)


def _detect_external_disk_contract(
    target: Path,
    filename: str,
    expected_markers: tuple[str, ...],
) -> tuple[bool, str]:
    """Return (is_externally_updated_valid_contract, disk_content)."""
    dst_path = _exchange_dir(target) / filename
    if not dst_path.is_file():
        return False, ""
    disk_content = _read_text_smart(dst_path)
    if not disk_content.strip():
        return False, ""
    # Skip starter template files bundled in assets/bridge/
    template_path = ASSETS_ROOT / "bridge" / filename
    if template_path.is_file() and _sha256_text(disk_content) == _sha256_text(_read_text_smart(template_path)):
        return False, disk_content

    sync_data = _load_json(_internal_dir(target) / "sync.json", {})
    last_hash = sync_data.get(filename)
    if last_hash and _sha256_text(disk_content) == last_hash:
        return False, disk_content

    lowered = disk_content.lower()
    if any(marker in lowered for marker in expected_markers):
        return True, disk_content
    return False, disk_content


def _record_metrics(target: Path, **deltas: int) -> None:
    """Update local .bridge/internal/metrics.json counters without affecting exit status."""
    bridge_dir = _bridge_dir(target)
    if not bridge_dir.is_dir():
        return
    metrics_path = _internal_dir(target) / "metrics.json"
    data = _load_json(metrics_path, DEFAULT_METRICS)
    for key, delta in deltas.items():
        if delta:
            data[key] = int(data.get(key, 0)) + int(delta)
    _save_json(metrics_path, data)


def _extract_markdown_section(markdown_text: str, heading: str) -> str:
    """Extract the body of a ## Heading section up to the next ## Heading."""
    lines = markdown_text.splitlines()
    target_heading = f"## {heading}".lower()
    in_section = False
    collected: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            if in_section:
                break
            if stripped.lower() == target_heading:
                in_section = True
            continue
        if in_section:
            collected.append(line)
    return "\n".join(collected).strip()


def _parse_verification_command(markdown_text: str) -> str | None:
    """Extract a runnable verification command from ## Verification Command (or ## Verify)."""
    section = (
        _extract_markdown_section(markdown_text, "Verification Command")
        or _extract_markdown_section(markdown_text, "Verify")
    )
    if not section:
        return None

    in_fence = False
    fenced_lines: list[str] = []
    plain_lines: list[str] = []
    for raw in section.splitlines():
        s = raw.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if not s or s.startswith("#"):
            continue
        if in_fence:
            fenced_lines.append(s)
        else:
            plain_lines.append(s.strip("`"))

    candidates = fenced_lines or plain_lines
    return candidates[0] if candidates else None


def _parse_target_files(markdown_text: str) -> set[str]:
    """Extract planned relative file paths from ## Target Files."""
    section = _extract_markdown_section(markdown_text, "Target Files")
    if not section:
        return set()
    targets: set[str] = set()
    for line in section.splitlines():
        s = line.strip()
        if not s:
            continue
        backticked = re.findall(r"`([^`]+)`", s)
        if backticked:
            for item in backticked:
                cleaned = item.replace("\\", "/").removeprefix("./")
                if "/" in cleaned or "." in cleaned:
                    targets.add(cleaned)
            continue
        if s.startswith(("-", "*")):
            token = s[1:].strip().split()[0].strip("`:,")
            cleaned = token.replace("\\", "/").removeprefix("./")
            if "/" in cleaned or "." in cleaned:
                targets.add(cleaned)
    return targets


def _resolve_active_contract(target: Path, source: str) -> tuple[Path | None, str]:
    """Pick the active brief/blueprint file (auto chooses newer non-template file)."""
    exchange_dir = _exchange_dir(target)
    brief_path = exchange_dir / "EXECUTION_BRIEF.md"
    fix_path = exchange_dir / "FIX_BLUEPRINT.md"

    if source == "brief":
        return (brief_path if brief_path.is_file() else None), "brief"
    if source == "fix":
        return (fix_path if fix_path.is_file() else None), "fix"

    candidates: list[tuple[float, Path, str]] = []
    for path, kind in ((fix_path, "fix"), (brief_path, "brief")):
        if not path.is_file():
            continue
        text = _read_text_smart(path)
        if _parse_verification_command(text):
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = 0.0
            candidates.append((mtime, path, kind))

    if not candidates:
        return None, source
    # Prefer newer file; on tie prefer fix
    candidates.sort(key=lambda item: (item[0], 1 if item[2] == "fix" else 0), reverse=True)
    _, chosen, kind = candidates[0]
    return chosen, kind


def _run_pack_error_internal(
    target: Path,
    cmd_label: str,
    log_tail: str,
    max_chars: int = DEFAULT_MAX_ERROR_CHARS,
    no_redact: bool = False,
    use_osc52: bool = False,
) -> tuple[Path, str, int, bool, str]:
    """Build redacted .bridge/exchange/ERROR_PACKET.md, copy to clipboard, and record metrics."""
    exchange_dir = _exchange_dir(target)
    exchange_dir.mkdir(parents=True, exist_ok=True)

    diff_stat, diff_body, untracked_body, referenced_body = _collect_git_error_context(target, log_tail)

    state_path = exchange_dir / "STATE.md"
    if state_path.exists():
        state_body = _read_text_smart(state_path).strip() or "(empty STATE.md)"
    else:
        state_body = "(no .bridge/exchange/STATE.md found)"

    redactions = 0
    if not no_redact:
        cmd_label, n0 = redact_secrets(cmd_label)
        log_tail, n1 = redact_secrets(log_tail)
        diff_body, omitted_diffs = filter_sensitive_diff(diff_body)
        diff_body, n2 = redact_secrets(diff_body)
        untracked_body, n3 = redact_secrets(untracked_body)
        referenced_body, n4 = redact_secrets(referenced_body)
        state_body, n5 = redact_secrets(state_body)
        redactions = n0 + n1 + n2 + n3 + n4 + n5 + omitted_diffs

    packet = _format_error_packet(
        cmd_label=cmd_label,
        log_tail=log_tail,
        diff_stat=diff_stat,
        diff_body=diff_body,
        state_body=state_body,
        max_chars=max_chars,
        untracked_body=untracked_body,
        referenced_body=referenced_body,
    )

    out_path = exchange_dir / "ERROR_PACKET.md"
    err_seq = _bump_state_loop(state_path)
    err_tag = _format_handoff_tag(err_seq, "A->G", "ERR")
    if packet.startswith("# ERROR_PACKET"):
        first_nl = packet.find("\n")
        if first_nl != -1:
            packet = packet[: first_nl + 1] + f"\n**Handoff Tag:** `{err_tag}`\n" + packet[first_nl + 1 :]
            packet = _truncate_text(packet, max_chars)
    out_path.write_text(packet, encoding="utf-8")
    copied, info = copy_to_clipboard(packet, use_osc52=use_osc52)
    _record_metrics(target, secrets_redacted=redactions)
    return out_path, packet, redactions, copied, info


def cmd_pack_error(args: argparse.Namespace) -> int:
    """Build .bridge/exchange/ERROR_PACKET.md (secret/PII-redacted) and copy to clipboard."""
    if args.max_chars <= 0:
        print("Error: --max-chars must be positive", file=sys.stderr)
        return 1

    target = Path(args.target).resolve()
    cmd_label, log_tail = _collect_error_output(args, target)
    out_path, packet, redactions, copied, info = _run_pack_error_internal(
        target=target,
        cmd_label=cmd_label,
        log_tail=log_tail,
        max_chars=args.max_chars,
        no_redact=args.no_redact,
        use_osc52=args.osc52,
    )
    err_tag = _format_handoff_tag(_read_state_loop(_exchange_dir(target) / "STATE.md"), "A->G", "ERR")
    print(f"Wrote {out_path} ({len(packet)} chars, ~{_estimate_tokens(packet)} tokens) | Handoff tag: {err_tag}")
    if redactions:
        print(f"Redacted {redactions} potential secret(s).")
    if copied:
        print(f"Copied ERROR_PACKET.md to clipboard via {info}.")
    else:
        print(f"Warning: clipboard copy unavailable ({info}). Paste from {out_path}.")
    return 0


def cmd_pack_context(args: argparse.Namespace) -> int:
    """Build a compact, secret-redacted project context packet for web architects."""
    if args.max_chars <= 0:
        print("Error: --max-chars must be positive", file=sys.stderr)
        return 1

    target = Path(args.target).resolve()
    tree_text = _collect_repo_tree(target)

    state_path = _exchange_dir(target) / "STATE.md"
    if state_path.exists():
        state_text = _truncate_text(
            state_path.read_text(encoding="utf-8", errors="replace").strip(),
            MAX_STATE_CHARS,
        )
    else:
        state_text = "(no .bridge/exchange/STATE.md found)"

    roadmap_path = _exchange_dir(target) / "ROADMAP.md"
    roadmap_section = ""
    if roadmap_path.is_file():
        active_snippet = format_active_phase(_read_text_smart(roadmap_path))
        if active_snippet:
            roadmap_section = (
                "\n## Active Roadmap Phase (.bridge/exchange/ROADMAP.md)\n"
                f"{_truncate_text(active_snippet, MAX_ROADMAP_CHARS)}\n"
            )

    selected_files: list[Path] = []
    around_raw = getattr(args, "around", None) or []
    changed_only = bool(getattr(args, "changed", False))
    max_auto_files = 8 if getattr(args, "skeleton", False) else 6
    neighbor_section = ""

    if around_raw:
        for raw_file in around_raw:
            candidate = Path(raw_file)
            resolved = candidate if candidate.is_absolute() else (target / candidate)
            if not resolved.is_file():
                print(f"Error: --around file not found: {raw_file}", file=sys.stderr)
                return 1
            selected_files.append(resolved)
        forward_deps, reverse_deps = resolve_neighborhood(target, selected_files, max_neighbors=12)
        neighbor_lines: list[str] = []
        neighbor_budget = max(600, args.max_chars // 3)
        for group_label, paths in (("Forward Imports", forward_deps), ("Reverse Callers", reverse_deps)):
            if not paths:
                continue
            neighbor_lines.append(f"### {group_label}")
            for npath in paths:
                if neighbor_budget <= 120:
                    break
                try:
                    nrel = npath.resolve().relative_to(target).as_posix()
                except ValueError:
                    nrel = npath.name
                if is_excluded_path(nrel):
                    continue
                nraw = _read_text_smart(npath).strip()
                if not nraw:
                    continue
                condensed, was_cond = extract_skeleton(npath, nraw)
                excerpt = _truncate_text(condensed, min(neighbor_budget, 700))
                tag = " (skeleton)" if was_cond else ""
                block = f"#### `{nrel}`{tag}\n```text\n{excerpt}\n```"
                neighbor_lines.append(block)
                neighbor_budget -= len(block)
        if neighbor_lines:
            neighbor_section = "\n## 1-Hop Neighborhood (Imports & Callers)\n" + "\n\n".join(neighbor_lines) + "\n"
    elif args.files:
        for raw_file in args.files:
            candidate = Path(raw_file)
            resolved = candidate if candidate.is_absolute() else (target / candidate)
            if not resolved.is_file():
                print(f"Error: context file not found: {raw_file}", file=sys.stderr)
                return 1
            selected_files.append(resolved)
    else:
        seen_paths: set[Path] = set()
        # 1. Prioritize active modified/untracked files from git status
        if _is_git_repo(target):
            ok_st, status_out = _run_git(target, ["status", "--porcelain"])
            if ok_st and status_out:
                limit_git = 12 if changed_only else (max_auto_files // 2 + 1)
                for line in status_out.splitlines():
                    if len(line) < 4:
                        continue
                    rel_part = line[3:].strip().strip('"')
                    if " -> " in rel_part:
                        rel_part = rel_part.split(" -> ", 1)[1].strip('"')
                    candidate = target / rel_part
                    if candidate.is_file() and candidate.resolve() not in seen_paths:
                        top_dir = rel_part.replace("\\", "/").split("/", 1)[0]
                        if top_dir not in IGNORED_DIRS and not is_excluded_path(rel_part):
                            seen_paths.add(candidate.resolve())
                            selected_files.append(candidate)
                    if len(selected_files) >= limit_git:
                        break
        # 2. Add repo metadata defaults & entry points (skipped in strict --changed mode)
        if not changed_only:
            for name in DEFAULT_CONTEXT_CANDIDATES:
                if len(selected_files) >= max_auto_files:
                    break
                candidate = target / name
                if candidate.is_file() and candidate.resolve() not in seen_paths:
                    seen_paths.add(candidate.resolve())
                    selected_files.append(candidate)
            # 3. Add framework entry points
            entry_added = 0
            for name in ENTRY_POINT_CANDIDATES:
                if entry_added >= 3 or len(selected_files) >= max_auto_files:
                    break
                candidate = target / name
                if candidate.is_file() and candidate.resolve() not in seen_paths:
                    seen_paths.add(candidate.resolve())
                    selected_files.append(candidate)
                    entry_added += 1

    use_skeleton = bool(getattr(args, "skeleton", False))
    file_sections: list[str] = []
    design_tokens_path = _exchange_dir(target) / "DESIGN_TOKENS.md"
    design_tokens_section = ""
    if design_tokens_path.is_file():
        dt_text = _read_text_smart(design_tokens_path).strip()
        if _is_design_tokens_populated(dt_text):
            design_tokens_section = (
                "\n## Design Tokens (.bridge/exchange/DESIGN_TOKENS.md)\n"
                f"```markdown\n{_truncate_text(dt_text, 1600)}\n```\n"
            )
    style_lock_path = _exchange_dir(target) / "STYLE_LOCK.md"
    if style_lock_path.is_file():
        sl_text = _read_text_smart(style_lock_path).strip()
        if _is_style_lock_populated(sl_text):
            design_tokens_section += (
                "\n## Style Lock (.bridge/exchange/STYLE_LOCK.md)\n"
                f"```markdown\n{_truncate_text(sl_text, 1600)}\n```\n"
            )
    if args.files or around_raw or changed_only:
        reserved = len(tree_text) + len(state_text) + len(neighbor_section) + len(design_tokens_section) + 300
        remaining = max(800, args.max_chars - reserved)
        per_file_budget = max(400, remaining // max(1, len(selected_files)))
    else:
        per_file_budget = max(400, (args.max_chars // 2) // max(1, len(selected_files)))
    for path in selected_files:
        try:
            rel = path.resolve().relative_to(target).as_posix()
        except ValueError:
            rel = path.name
        if not args.no_redact and is_excluded_path(rel):
            print(f"Skipped sensitive/data file: {rel}")
            continue
        content = _read_text_smart(path).strip()
        label = f"### `{rel}`"
        if use_skeleton:
            condensed, was_condensed = extract_skeleton(path, content)
            if was_condensed:
                content = condensed
                label = f"### `{rel}` (skeleton)"
        excerpt = _truncate_text(content, per_file_budget)
        file_sections.append(f"{label}\n```text\n{excerpt}\n```")

    files_block = "\n\n".join(file_sections) if file_sections else "(no files selected)"

    ctx_tag = _format_handoff_tag(_bump_state_loop(state_path), "A->G", "CTX")
    active_profile = _read_state_profile(state_path)
    role_contract_section = ""
    if active_profile in NON_CODING_PROFILES:
        rc_body = format_role_contract(active_profile)
        if rc_body:
            role_contract_section = (
                f"\n## Non-Coding Role Contract (`{active_profile}`)\n"
                f"{rc_body}\n"
            )
    tools_section = ""
    if not bool(getattr(args, "no_tools", False)):
        tools_path = _exchange_dir(target) / "AVAILABLE_TOOLS.md"
        if bool(getattr(args, "refresh_tools", False)) or not tools_path.is_file():
            inv = scan_installed_tools(target)
            if _bridge_dir(target).is_dir():
                tools_path.write_text(render_available_tools_md(inv), encoding="utf-8")
        else:
            inv = scan_installed_tools(target)
        top_tools = select_relevant_tools(inv, active_profile or None, limit=12)
        if top_tools:
            tools_section = (
                "\n## Relevant AGY Tools (Top Match for Profile)\n"
                f"- {', '.join(top_tools)}\n"
                "- Full secret-free list: `.bridge/exchange/AVAILABLE_TOOLS.md` (Gemini-First applies: use AGY tools only for local execution/QA/extraction).\n"
            )
    raw_packet = (
        "# PROJECT_CONTEXT\n\n"
        f"**Handoff Tag:** `{ctx_tag}`\n\n"
        f"## Repository Tree (`{target.name}`)\n"
        f"```text\n{tree_text}\n```\n\n"
        "## Current State (.bridge/exchange/STATE.md)\n"
        f"```markdown\n{state_text}\n```\n"
        f"{role_contract_section}"
        f"{roadmap_section}"
        f"{design_tokens_section}"
        f"{tools_section}\n"
        f"## Key Files\n{files_block}\n"
        f"{neighbor_section}"
    )

    redactions = 0
    if not args.no_redact:
        raw_packet, redactions = redact_secrets(raw_packet)

    packet = _truncate_text(raw_packet, args.max_chars)
    _record_metrics(target, context_packs=1, secrets_redacted=redactions)

    folder_ctx_path: Path | None = None
    if args.out:
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = target / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(packet, encoding="utf-8")
        print(f"Wrote context packet to {out_path} ({len(packet)} chars, ~{_estimate_tokens(packet)} tokens)")
    elif _bridge_dir(target).is_dir():
        exchange_dir = _exchange_dir(target)
        exchange_dir.mkdir(parents=True, exist_ok=True)
        folder_ctx_path = exchange_dir / "PROJECT_CONTEXT.md"
        folder_ctx_path.write_text(packet, encoding="utf-8")
        print(
            f"Wrote {folder_ctx_path} for Folder Mode ({len(packet)} chars, ~{_estimate_tokens(packet)} tokens) "
            f"| Handoff tag: {ctx_tag}"
        )

    copied, info = copy_to_clipboard(packet, use_osc52=args.osc52)
    if redactions:
        print(f"Redacted {redactions} potential secret(s).")
    if copied:
        print(
            f"Copied PROJECT_CONTEXT ({len(packet)} chars, ~{_estimate_tokens(packet)} tokens) "
            f"to clipboard via {info}."
        )
    else:
        print(f"Warning: clipboard copy unavailable ({info}).")
        if not args.out and folder_ctx_path is None:
            print("\n" + packet)
    return 0


def cmd_pack_state(args: argparse.Namespace) -> int:
    """Combine .bridge/exchange/STATE.md and git status -s (plus diff/skeletons with --review)."""
    target = Path(args.target).resolve()
    state_path = _exchange_dir(target) / "STATE.md"
    if state_path.exists():
        state_text = _read_text_smart(state_path).strip() or "(empty STATE.md)"
    else:
        state_text = "(no .bridge/exchange/STATE.md found)"

    is_review = bool(getattr(args, "review", False))
    max_chars = max(500, int(getattr(args, "max_chars", DEFAULT_MAX_ERROR_CHARS)))
    is_git = _is_git_repo(target)
    non_coding = _is_non_coding_profile(target)

    changed_files: list[Path] = []
    diff_stat_text = ""
    non_git_delta_lines: list[str] = []
    if is_git:
        ok_status, status_out = _run_git(target, ["status", "-s"])
        git_status = status_out or "(clean)" if ok_status else f"(git unavailable: {status_out})"
        if is_review:
            ok_head, _ = _run_git(target, ["rev-parse", "--verify", "HEAD"])
            stat_args = ["diff", "--stat", "HEAD"] if ok_head else ["diff", "--cached", "--stat"]
            ok_stat, stat_out = _run_git(target, stat_args)
            if ok_stat and stat_out:
                diff_stat_text = stat_out
            ok_porcelain, porcelain_out = _run_git(target, ["status", "--porcelain"])
            if ok_porcelain and porcelain_out:
                seen_p: set[Path] = set()
                for line in porcelain_out.splitlines():
                    if len(line) < 4:
                        continue
                    rel_part = line[3:].strip().strip('"')
                    if " -> " in rel_part:
                        rel_part = rel_part.split(" -> ", 1)[1].strip('"')
                    rel_norm = rel_part.replace("\\", "/").removeprefix("./").rstrip("/")
                    top_dir = rel_norm.split("/", 1)[0]
                    if top_dir in IGNORED_DIRS or is_excluded_path(rel_norm):
                        continue
                    candidate = target / rel_norm
                    if candidate.is_file() and candidate.resolve() not in seen_p:
                        seen_p.add(candidate.resolve())
                        changed_files.append(candidate)
    else:
        git_status = "(not a git repository)"
        if is_review:
            non_git_delta_lines = _collect_non_git_delta(target, _internal_dir(target))
            for entry in ENTRY_POINT_CANDIDATES:
                candidate = target / entry
                if candidate.is_file() and not is_excluded_path(entry):
                    changed_files.append(candidate)
                if len(changed_files) >= 4:
                    break

    if is_review:
        blocks: list[str] = []
        budget = max(800, max_chars // 2)
        for path in changed_files[:5]:
            if budget <= 150:
                break
            try:
                rel = path.resolve().relative_to(target).as_posix()
            except ValueError:
                rel = path.name
            raw = _read_text_smart(path).strip()
            if not raw:
                continue
            condensed, was_condensed = extract_skeleton(path, raw)
            label = f"### `{rel}` (skeleton)" if was_condensed else f"### `{rel}`"
            excerpt = _truncate_text(condensed, min(budget, 900))
            block = f"{label}\n```text\n{excerpt}\n```"
            blocks.append(block)
            budget -= len(block)

        if non_coding:
            active_prof = _read_state_profile(state_path)
            rc_gate = ROLE_CONTRACTS.get(active_prof, {}).get("gate", "")
            gate_line = f"- Profile Gate (`{active_prof}`): {rc_gate}\n" if rc_gate else ""
            audit_section = (
                "\n## End-User & Target-App Gate (Non-Coding Profile)\n"
                f"{gate_line}"
                "- Perceptual check: verify readability, aesthetics, pacing, and zero AI-slop feel.\n"
                "- Reality check: mark `VERIFIED_LOCAL` (script/preview OK) vs `APPROVED_SHIP` (opened inside target app).\n"
            )
        else:
            audit_res = audit_project(target, max_findings=20)
            audit_section = f"\n## Automated Security Audit\n{format_audit_summary_md(audit_res, max_lines=20)}\n"

        if blocks:
            changed_section = "\n\n".join(blocks)
        elif non_git_delta_lines:
            changed_section = "\n".join(non_git_delta_lines)
        else:
            changed_section = "(no changed source files detected)"
        diff_section = (
            f"\n## Diff Stat\n```text\n{diff_stat_text}\n```\n" if diff_stat_text else ""
        )
        git_section = f"## Git Status\n```text\n{git_status}\n```\n" if (is_git or not non_coding) else ""
        rev_tag = _format_handoff_tag(_bump_state_loop(state_path), "A->G", "REV")
        summary = (
            "# BRIDGE_REVIEW_PACKET\n\n"
            f"**Handoff Tag:** `{rev_tag}`\n\n"
            "## STATE.md\n"
            f"{state_text}\n\n"
            f"{git_section}"
            f"{diff_section}"
            f"{audit_section}\n"
            f"## Changed / Key Files\n{changed_section}\n"
        )
        summary = _truncate_text(summary, max_chars)
    else:
        rev_tag = ""
        summary = (
            "# BRIDGE_STATE_HANDOFF\n\n"
            "## STATE.md\n"
            f"{state_text}\n\n"
            "## Git Status\n"
            f"```text\n{git_status}\n```\n"
        )

    redactions = 0
    if not args.no_redact:
        summary, redactions = redact_secrets(summary)

    if is_review and _bridge_dir(target).is_dir():
        exchange_dir = _exchange_dir(target)
        exchange_dir.mkdir(parents=True, exist_ok=True)
        review_path = exchange_dir / "REVIEW_PACKET.md"
        review_path.write_text(summary, encoding="utf-8")
        print(
            f"Wrote {review_path} for Folder Mode ({len(summary)} chars, ~{_estimate_tokens(summary)} tokens) "
            f"| Handoff tag: {rev_tag}"
        )

    _record_metrics(target, secrets_redacted=redactions)
    copied, info = copy_to_clipboard(summary, use_osc52=args.osc52)
    if redactions:
        print(f"Redacted {redactions} potential secret(s).")
    if copied:
        print(
            f"Copied compact state handoff ({len(summary)} chars, ~{_estimate_tokens(summary)} tokens) "
            f"to clipboard via {info}."
        )
    else:
        print(f"Warning: clipboard copy unavailable ({info}). Summary follows:\n")
        print(summary)
    return 0


def cmd_handoff(args: argparse.Namespace) -> int:
    """Create or resume a compact, redacted .bridge/exchange/HANDOFF_LATEST.md checkpoint."""
    target = Path(args.target).resolve()
    exchange_dir = _exchange_dir(target)
    handoff_path = exchange_dir / "HANDOFF_LATEST.md"

    if bool(getattr(args, "resume", False)):
        if not handoff_path.exists():
            print(f"No {handoff_path} found yet. Run `agy-looper handoff` before switching chats.", file=sys.stderr)
            return 1
        text = _read_text_smart(handoff_path).strip()
        redactions = 0
        if not args.no_redact:
            text, redactions = redact_secrets(text)
        if getattr(args, "print", False):
            print(text)
            return 0
        copied, info = copy_to_clipboard(text, use_osc52=args.osc52)
        if redactions:
            print(f"Redacted {redactions} potential secret(s).")
        if copied:
            print(f"Copied resume handoff ({len(text)} chars, ~{_estimate_tokens(text)} tokens) via {info}.")
        else:
            print(text)
        return 0

    max_chars = max(800, int(getattr(args, "max_chars", DEFAULT_MAX_CONTEXT_CHARS)))
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    proj_name = target.name

    state_path = exchange_dir / "STATE.md"
    current_branch = _current_git_branch(target)
    _set_state_branch_if_unset(state_path, current_branch)
    state_text = (
        _truncate_text(_read_text_smart(state_path).strip(), MAX_STATE_CHARS)
        if state_path.exists()
        else "(no .bridge/exchange/STATE.md yet)"
    )

    roadmap_path = exchange_dir / "ROADMAP.md"
    active_phase = "(no ROADMAP.md)"
    if roadmap_path.exists():
        phase_raw = format_active_phase(_read_text_smart(roadmap_path))
        if phase_raw:
            active_phase = _truncate_text(phase_raw.strip(), MAX_ROADMAP_CHARS)

    # Numeric strike summary only (never exposes raw internal logs)
    strikes_path = _internal_dir(target) / "strikes.json"
    strike_data = _load_json(strikes_path, {})
    strike_count = int(strike_data.get("count", 0)) if isinstance(strike_data, dict) else 0
    strike_line = f"Consecutive strikes: {strike_count}/2"

    # Active contract brief/blueprint summary
    active_contract_lines: list[str] = []
    for cname in ("FIX_BLUEPRINT.md", "EXECUTION_BRIEF.md"):
        cpath = exchange_dir / cname
        if cpath.exists():
            ctext = _read_text_smart(cpath)
            goal = _extract_markdown_section(ctext, "Goal") or _extract_markdown_section(ctext, "Root Cause")
            tfiles = _parse_target_files(ctext)
            active_contract_lines.append(f"- `{cname}`: {_truncate_text(goal.strip(), 220) if goal else '(present)'}")
            if tfiles:
                active_contract_lines.append(f"  - Targets: {', '.join(f'`{f}`' for f in sorted(tfiles)[:6])}")
            break
    active_contract_md = "\n".join(active_contract_lines) if active_contract_lines else "(no active brief or fix blueprint)"

    if _is_git_repo(target):
        ok_st, st_out = _run_git(target, ["status", "-s"])
        git_status = st_out or "(clean)" if ok_st else "(git unavailable)"
        ok_lg, lg_out = _run_git(target, ["log", "-n", "3", "--oneline"])
        git_log = lg_out or "(no commits yet)" if ok_lg else "(git log unavailable)"
    else:
        git_status = "(not a git repository)"
        git_log = "(not a git repository)"

    note = (getattr(args, "note", None) or "").strip()
    next_arg = (getattr(args, "next", None) or "").strip()
    fresh = bool(getattr(args, "fresh", False))

    # Preserve Gemini-authored or prior session notes unless --fresh is passed
    prev_locked = ""
    prev_dead_ends = ""
    prev_non_goals = ""
    prev_next = ""
    preserved_any = False
    if not fresh and handoff_path.exists():
        prev_text = _read_text_smart(handoff_path)
        prev_locked = _extract_markdown_section(prev_text, "Locked Session Notes")
        prev_dead_ends = _extract_markdown_section(prev_text, "Dead Ends / Already Tried")
        prev_non_goals = _extract_markdown_section(prev_text, "Non-Goals")
        prev_next_raw = _extract_markdown_section(prev_text, "5. Next Step") or _extract_markdown_section(prev_text, "Next Step")
        if prev_next_raw:
            prev_next = re.sub(r"^\s*-\s*", "", prev_next_raw.splitlines()[0]).strip()

    extra_sections: list[str] = []
    if note:
        extra_sections.append(f"\n## Locked Session Notes\n- {note}\n")
    elif prev_locked:
        extra_sections.append(f"\n## Locked Session Notes\n{prev_locked}\n")
        preserved_any = True
    if prev_dead_ends:
        extra_sections.append(f"\n## Dead Ends / Already Tried\n{prev_dead_ends}\n")
        preserved_any = True
    if prev_non_goals:
        extra_sections.append(f"\n## Non-Goals\n{prev_non_goals}\n")
        preserved_any = True
    note_section = "".join(extra_sections)

    if next_arg:
        next_step = next_arg
    elif prev_next and "Review STATE.md and continue" not in prev_next:
        next_step = prev_next
        preserved_any = True
    else:
        next_step = "Review STATE.md and continue the next unchecked item or brief."

    branch_line = f"- **Branch:** `{current_branch}`\n" if current_branch else ""
    ho_tag = _format_handoff_tag(_bump_state_loop(state_path), "A->G", "HO")
    summary = (
        f"# Session Handoff: {proj_name}\n\n"
        f"- **Updated:** {now_iso}\n"
        f"- **Handoff Tag:** `{ho_tag}`\n"
        f"{branch_line}"
        f"- **Source of Truth:** `.bridge/exchange/STATE.md` (single ledger, no duplicate tracking)\n"
        f"- **Circuit Breaker:** {strike_line}\n"
        f"{note_section}\n"
        "## 1. Current State (from `STATE.md`)\n"
        f"{state_text}\n\n"
        "## 2. Active Roadmap Phase\n"
        f"{active_phase}\n\n"
        "## 3. Active Contract\n"
        f"{active_contract_md}\n\n"
        "## 4. Git Snapshot\n"
        f"```text\n{git_status}\n---\n{git_log}\n```\n\n"
        "## 5. Next Step\n"
        f"- {next_step}\n\n"
        "## 6. Prompt Siap Tempel untuk Chat Baru\n"
        f"> {ho_tag} Resume from `.bridge/exchange/HANDOFF_LATEST.md` (and re-read target files before editing). "
        f"Next focus: {next_step}\n"
    )
    summary = _truncate_text(summary, max_chars)

    redactions = 0
    if not args.no_redact:
        summary, redactions = redact_secrets(summary)

    exchange_dir.mkdir(parents=True, exist_ok=True)
    handoff_path.write_text(summary, encoding="utf-8")
    _record_metrics(target, secrets_redacted=redactions)

    if preserved_any:
        print("Preserved existing session notes from HANDOFF_LATEST.md (use --fresh to clear).")
    print(
        f"Wrote {handoff_path} ({len(summary)} chars, ~{_estimate_tokens(summary)} tokens), "
        f"redacted {redactions} potential secret(s). | Handoff tag: {ho_tag}"
    )
    if getattr(args, "print", False):
        print("\n" + summary)
        return 0
    copied, info = copy_to_clipboard(summary, use_osc52=args.osc52)
    if copied:
        print(f"Copied handoff checkpoint to clipboard via {info}. Open a new chat and paste.")
    return 0


def _extract_markdown_block(text: str, expected_markers: tuple[str, ...]) -> str:
    """Extract an outer fenced markdown block if present, handling nested ``` fences."""
    lines = text.splitlines()

    # 1. Check for 4+ backtick outer fences (````markdown ... ````)
    open_4_re = re.compile(r"^\s*(`{4,})(?:markdown|md)?\s*$", re.IGNORECASE)
    for idx, line in enumerate(lines):
        m = open_4_re.match(line)
        if not m:
            continue
        fence = m.group(1)
        for end_idx in range(idx + 1, len(lines)):
            if lines[end_idx].strip() == fence:
                candidate = "\n".join(lines[idx + 1 : end_idx]).strip()
                if any(marker in candidate.lower() for marker in expected_markers):
                    return candidate

    # 2. Check for 3-backtick outer fence (tagged ```markdown/md first, then plain ```)
    for open_3_re in (
        re.compile(r"^\s*```(?:markdown|md)\s*$", re.IGNORECASE),
        re.compile(r"^\s*```\s*$"),
    ):
        for idx, line in enumerate(lines):
            if not open_3_re.match(line):
                continue
            inner_depth = 0
            for end_idx in range(idx + 1, len(lines)):
                stripped = lines[end_idx].strip()
                if stripped.startswith("```"):
                    lang = stripped[3:].strip()
                    if lang:
                        inner_depth += 1
                    elif inner_depth > 0:
                        inner_depth -= 1
                    else:
                        candidate = "\n".join(lines[idx + 1 : end_idx]).strip()
                        if any(marker in candidate.lower() for marker in expected_markers):
                            return candidate
                        break

    return text


def _snapshot_contract_targets(target: Path, contract_text: str, source_label: str) -> int:
    """Save pre-edit snapshots of existing target files + STATE.md before executing a brief/fix."""
    snap_dir = _internal_dir(target) / "snapshots" / "latest"
    if snap_dir.exists():
        shutil.rmtree(snap_dir, ignore_errors=True)
    snap_dir.mkdir(parents=True, exist_ok=True)

    candidates = sorted(_parse_target_files(contract_text))
    backed_up: list[str] = []
    for rel in [*candidates, ".bridge/exchange/STATE.md"]:
        norm = rel.replace("\\", "/").removeprefix("./")
        if is_excluded_path(norm):
            continue
        src = (target / norm).resolve()
        try:
            src.relative_to(target.resolve())
        except ValueError:
            continue
        if src.is_file() and norm not in backed_up:
            dst = snap_dir / "files" / norm
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            backed_up.append(norm)

    _save_json(
        snap_dir / "manifest.json",
        {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source": source_label,
            "files": backed_up,
        },
    )
    return len(backed_up)


def _pull_to_bridge(
    args: argparse.Namespace,
    filename: str,
    expected_markers: tuple[str, ...],
    label: str,
) -> int:
    """Pull content from --file, Folder Mode disk edit, or clipboard into .bridge/exchange/<filename>."""
    target = Path(args.target).resolve()
    exchange_dir = _exchange_dir(target)
    dst_path = exchange_dir / filename
    metric_key = "briefs_pulled" if filename == "EXECUTION_BRIEF.md" else "fixes_pulled"
    _check_branch_mismatch(target)

    if getattr(args, "disk", False):
        if not dst_path.is_file():
            print(f"Error: {dst_path} does not exist.", file=sys.stderr)
            return 1
        disk_content = _read_text_smart(dst_path)
        if not disk_content.strip():
            print(f"Error: {dst_path} is empty.", file=sys.stderr)
            return 1
        if not args.force and not any(m in disk_content.lower() for m in expected_markers):
            print(
                f"Error: {dst_path} does not look like a valid {label}. Pass --force to accept anyway.",
                file=sys.stderr,
            )
            return 1
        _record_contract_hash(target, filename, disk_content)
        _record_metrics(target, **{metric_key: 1})
        snaps = _snapshot_contract_targets(target, disk_content, filename)
        pull_kind = "BRIEF" if filename == "EXECUTION_BRIEF.md" else "FIX"
        pull_tag = _format_handoff_tag(_bump_state_loop(exchange_dir / "STATE.md"), "G->A", pull_kind)
        print(
            f"Accepted {dst_path} on disk (Folder Mode, {len(disk_content)} chars, "
            f"~{_estimate_tokens(disk_content)} tokens; saved {snaps} snapshot file(s)). | Handoff tag: {pull_tag}"
        )
        return 0

    if args.file:
        src_path = Path(args.file)
        if not src_path.exists():
            print(f"Error: input file not found: {src_path}", file=sys.stderr)
            return 1
        content = _read_text_smart(src_path)
        source_desc = str(src_path)
    else:
        disk_updated, disk_content = _detect_external_disk_contract(target, filename, expected_markers)
        ok, content_or_err = read_from_clipboard()
        if not ok:
            if disk_updated:
                _record_contract_hash(target, filename, disk_content)
                _record_metrics(target, **{metric_key: 1})
                snaps = _snapshot_contract_targets(target, disk_content, filename)
                pull_kind = "BRIEF" if filename == "EXECUTION_BRIEF.md" else "FIX"
                pull_tag = _format_handoff_tag(_bump_state_loop(exchange_dir / "STATE.md"), "G->A", pull_kind)
                print(
                    f"Detected updated {dst_path} written directly on disk (Folder Mode, "
                    f"{len(disk_content)} chars, ~{_estimate_tokens(disk_content)} tokens; "
                    f"saved {snaps} snapshot file(s)). | Handoff tag: {pull_tag}"
                )
                return 0
            print(
                f"Error: could not read from clipboard ({content_or_err}). "
                "Use --file PATH or --disk as a fallback.",
                file=sys.stderr,
            )
            return 1

        clip_raw = content_or_err
        clip_extracted = _extract_markdown_block(clip_raw, expected_markers) if not args.raw else clip_raw
        clip_valid = bool(clip_extracted.strip()) and any(
            marker in clip_extracted.lower() for marker in expected_markers
        )

        if disk_updated and (not clip_valid or _sha256_text(clip_extracted) == _sha256_text(disk_content)):
            _record_contract_hash(target, filename, disk_content)
            _record_metrics(target, **{metric_key: 1})
            snaps = _snapshot_contract_targets(target, disk_content, filename)
            pull_kind = "BRIEF" if filename == "EXECUTION_BRIEF.md" else "FIX"
            pull_tag = _format_handoff_tag(_bump_state_loop(exchange_dir / "STATE.md"), "G->A", pull_kind)
            print(
                f"Detected updated {dst_path} written directly on disk (Folder Mode, "
                f"{len(disk_content)} chars, ~{_estimate_tokens(disk_content)} tokens; "
                f"saved {snaps} snapshot file(s)). | Handoff tag: {pull_tag}"
            )
            return 0

        content = content_or_err
        source_desc = "clipboard"

    if not content.strip():
        print(
            f"Error: {source_desc} content is empty; refusing to overwrite .bridge/exchange/{filename}.",
            file=sys.stderr,
        )
        return 1

    if not args.raw:
        content = _extract_markdown_block(content, expected_markers)

    lowered = content.lower()
    if not args.force and not any(marker in lowered for marker in expected_markers):
        print(
            f"Error: {source_desc} does not look like a valid {label} "
            f"(missing expected headings like '{expected_markers[1]}'). Pass --force to write anyway.",
            file=sys.stderr,
        )
        return 1

    exchange_dir.mkdir(parents=True, exist_ok=True)
    normalized = content.rstrip("\r\n") + "\n"
    dst_path.write_text(normalized, encoding="utf-8")
    _record_contract_hash(target, filename, normalized)
    _record_metrics(target, **{metric_key: 1})
    snaps = _snapshot_contract_targets(target, normalized, filename)
    pull_kind = "BRIEF" if filename == "EXECUTION_BRIEF.md" else "FIX"
    pull_tag = _format_handoff_tag(_bump_state_loop(exchange_dir / "STATE.md"), "G->A", pull_kind)
    print(
        f"Wrote {dst_path} from {source_desc} "
        f"({len(normalized)} chars, ~{_estimate_tokens(normalized)} tokens; "
        f"saved {snaps} snapshot file(s)). | Handoff tag: {pull_tag}"
    )
    return 0


def cmd_pull_brief(args: argparse.Namespace) -> int:
    """Pull execution brief into .bridge/exchange/EXECUTION_BRIEF.md."""
    return _pull_to_bridge(args, "EXECUTION_BRIEF.md", BRIEF_MARKERS, "EXECUTION_BRIEF")


def cmd_pull_fix(args: argparse.Namespace) -> int:
    """Pull fix blueprint into .bridge/exchange/FIX_BLUEPRINT.md."""
    return _pull_to_bridge(args, "FIX_BLUEPRINT.md", FIX_MARKERS, "FIX_BLUEPRINT")


def cmd_verify(args: argparse.Namespace) -> int:
    """Run verification command with mechanical 2-Strike Circuit Breaker and drift check."""
    target = Path(args.target).resolve()
    exchange_dir = _exchange_dir(target)
    internal_dir = _internal_dir(target)
    strikes_path = internal_dir / "strikes.json"

    if getattr(args, "reset", False):
        _save_json(strikes_path, {"cmd": "", "count": 0, "last_exit": 0})
        print("Reset 2-Strike counter (0/2).")
        return 0

    mismatched, cur_branch, state_branch = _check_branch_mismatch(target)
    if mismatched and getattr(args, "strict_branch", False):
        print(
            f"Error: --strict-branch aborted verify (active '{cur_branch}' != STATE.md '{state_branch}').",
            file=sys.stderr,
        )
        return 3

    contract_path, contract_kind = _resolve_active_contract(target, getattr(args, "source", "auto"))
    planned_targets: set[str] = set()
    cmd = args.cmd
    if contract_path is not None:
        contract_text = _read_text_smart(contract_path)
        planned_targets = _parse_target_files(contract_text)
        if not cmd:
            cmd = _parse_verification_command(contract_text)

    if not cmd:
        print(
            "Error: no verification command found in .bridge/exchange/FIX_BLUEPRINT.md or "
            ".bridge/exchange/EXECUTION_BRIEF.md. "
            "Pass --cmd \"<command>\" or pull a valid brief/blueprint first.",
            file=sys.stderr,
        )
        return 1

    timeout_sec = max(1, getattr(args, "timeout", DEFAULT_CMD_TIMEOUT))
    internal_dir.mkdir(parents=True, exist_ok=True)
    log_path = internal_dir / "last_run.log"

    timed_out = False
    extra_env, run_cmd = _split_leading_env_vars(cmd)
    verify_env = os.environ.copy()
    verify_env.update(extra_env)
    verify_env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    try:
        proc = subprocess.run(  # agy-audit: ignore (intentional shell execution for contract Verification Command)
            run_cmd,
            shell=True,
            cwd=target,
            env=verify_env,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=timeout_sec,
            check=False,
        )
        exit_code = proc.returncode
        combined_parts = [p.rstrip() for p in (proc.stdout, proc.stderr) if p and p.strip()]
        combined = "\n".join(combined_parts)
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = 124
        combined_parts = [
            p.rstrip()
            for p in (_decode_stream(exc.stdout), _decode_stream(exc.stderr))
            if p and p.strip()
        ]
        combined = "\n".join(combined_parts)
        if not combined:
            combined = f"(command timed out after {timeout_sec}s)"

    log_path.write_text((combined + "\n") if combined else "", encoding="utf-8")

    if exit_code == 0 and not timed_out:
        _save_json(
            strikes_path,
            {
                "cmd": cmd,
                "count": 0,
                "last_exit": 0,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        _record_metrics(target, verifications_passed=1)
        source_label = f" ({contract_kind})" if contract_path else ""
        print(f"[PASS]{source_label} `{cmd}` passed. Strike counter reset (0/2).")
        print(
            "Next: Update .bridge/exchange/STATE.md, then run `pack-state --review` on multi-file/security "
            "slices and end with a compact Next-Prompt handoff block (skip boilerplate boxes on tiny tweaks)."
        )

        if planned_targets and _is_git_repo(target):
            ok_st, status_out = _run_git(target, ["status", "--porcelain"])
            if ok_st and status_out:
                drift: list[str] = []
                for line in status_out.splitlines():
                    if len(line) < 4:
                        continue
                    rel_part = line[3:].strip().strip('"')
                    if " -> " in rel_part:
                        rel_part = rel_part.split(" -> ", 1)[1].strip('"')
                    rel_norm = rel_part.replace("\\", "/").removeprefix("./").rstrip("/")
                    top_dir = rel_norm.split("/", 1)[0]
                    if (
                        rel_norm in {".gitignore", ".geminiignore", ".antigravityignore"}
                        or top_dir in IGNORED_DIRS
                    ):
                        continue
                    if rel_norm not in planned_targets:
                        drift.append(rel_norm)
                if drift:
                    print(
                        f"[WARN] Modified file(s) outside ## Target Files: {', '.join(drift[:6])}"
                    )
        if planned_targets:
            seed_paths = [
                (target / p)
                for p in sorted(planned_targets)
                if (target / p).is_file()
            ]
            if seed_paths:
                _, rev_deps = resolve_neighborhood(target, seed_paths, max_neighbors=8)
                outside_callers: list[str] = []
                for dep in rev_deps:
                    try:
                        rel_dep = dep.resolve().relative_to(target.resolve()).as_posix()
                    except ValueError:
                        continue
                    if rel_dep not in planned_targets:
                        outside_callers.append(rel_dep)
                if outside_callers:
                    print(
                        f"[WARN] 1-hop caller(s) import modified target(s): {', '.join(outside_callers[:5])} "
                        "(check for regressions)."
                    )
        state_path = exchange_dir / "STATE.md"
        if state_path.is_file():
            # Only fill Branch if unset; never overwrite a mismatched branch silently.
            _set_state_branch_if_unset(state_path, _current_git_branch(target))
            state_lines = len(_read_text_smart(state_path).splitlines())
            if state_lines > 45:
                print(
                    f"[WARN] .bridge/exchange/STATE.md has {state_lines} lines (> 45); "
                    "trim old entries to keep context tight."
                )
        quick_sec = audit_project(target, only_rules={"SEC-001", "SEC-002"}, max_findings=5)
        if quick_sec.counts()["CRITICAL"] > 0:
            first_hit = quick_sec.findings[0]
            print(
                f"[WARN] Security check found {quick_sec.counts()['CRITICAL']} CRITICAL secret issue(s) "
                f"(e.g., {first_hit.rule_id} in {first_hit.path}). Run `agy-looper audit`."
            )
        return 0

    prev = _load_json(strikes_path, {"cmd": "", "count": 0, "last_exit": 0})
    prev_count = int(prev.get("count", 0)) if prev.get("cmd") == cmd else 0
    new_count = prev_count + 1
    _save_json(
        strikes_path,
        {
            "cmd": cmd,
            "count": new_count,
            "last_exit": exit_code,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    _record_metrics(target, verifications_failed=1)

    log_tail = _tail_lines(combined, MAX_LOG_LINES) or "(no output)"
    status_tag = f"timed out after {timeout_sec}s" if timed_out else f"exit {exit_code}"
    quick_hint = _diagnose_common_error(log_tail)

    if new_count < 2:
        print(f"[FAIL] Strike {new_count}/2: `{cmd}` ({status_tag}). Log saved to {log_path}.")
        if quick_hint:
            print(f"Hint: {quick_hint}")
        if log_tail:
            print(_tail_lines(log_tail, 15))
        print("Retry once; a second consecutive failure will trigger the 2-Strike Circuit Breaker.")
        return exit_code or 1

    cmd_label = f"{cmd} ({status_tag})"
    out_path, packet, redactions, copied, info = _run_pack_error_internal(
        target=target,
        cmd_label=cmd_label,
        log_tail=log_tail,
        max_chars=args.max_chars,
        no_redact=args.no_redact,
        use_osc52=args.osc52,
    )
    _record_metrics(target, breakers_triggered=1)
    err_tag = _format_handoff_tag(_read_state_loop(exchange_dir / "STATE.md"), "A->G", "ERR")
    print(f"[STOP] 2-STRIKE CIRCUIT BREAKER TRIGGERED ({new_count}/2 consecutive failures on `{cmd}`).")
    if quick_hint:
        print(f"- Quick Hint: {quick_hint}")
    print(
        f"- Wrote {out_path} ({len(packet)} chars, ~{_estimate_tokens(packet)} tokens), "
        f"redacted {redactions} secret(s). | Handoff tag: {err_tag}"
    )
    if copied:
        print(f"- Copied ERROR_PACKET.md to clipboard via {info}.")
    else:
        print(f"- Warning: clipboard copy unavailable ({info}). Paste from {out_path}.")
    print(
        "- STOP editing files now. Paste (Ctrl+V) into Gemini Web, copy FIX_BLUEPRINT.md, "
        "then run `pull-fix`."
    )
    return 2


def cmd_rollback(args: argparse.Namespace) -> int:
    """Restore existing target files + STATE.md from the latest pre-brief/pre-fix snapshot."""
    target = Path(args.target).resolve()
    snap_dir = _internal_dir(target) / "snapshots" / "latest"
    manifest_path = snap_dir / "manifest.json"
    if not manifest_path.is_file():
        print("Error: no pre-brief snapshot found in .bridge/internal/snapshots/latest/.", file=sys.stderr)
        return 1

    manifest = _load_json(manifest_path, {"files": [], "source": "", "created_at": ""})
    files: list[str] = list(manifest.get("files", []))
    if getattr(args, "list", False):
        print(
            f"Latest snapshot ({manifest.get('source', 'unknown')} @ {manifest.get('created_at', '')}):"
        )
        for rel in files:
            print(f"- {rel}")
        return 0

    restored: list[str] = []
    for rel in files:
        src = snap_dir / "files" / rel
        if not src.is_file():
            continue
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        restored.append(rel)

    _save_json(_internal_dir(target) / "strikes.json", {"cmd": "", "count": 0, "last_exit": 0})
    print(f"Restored {len(restored)} file(s) from pre-edit snapshot and reset strike counter (0/2):")
    for rel in restored:
        print(f"- {rel}")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    """Show local workflow ROI metrics from .bridge/internal/metrics.json (no network)."""
    target = Path(args.target).resolve()
    internal_dir = _internal_dir(target)
    metrics = _load_json(internal_dir / "metrics.json", DEFAULT_METRICS)
    strikes = _load_json(internal_dir / "strikes.json", {"cmd": "", "count": 0})
    est_turns_saved = (
        int(metrics.get("breakers_triggered", 0)) * 6
        + int(metrics.get("briefs_pulled", 0)) * 3
    )

    if getattr(args, "json", False):
        payload = {
            **metrics,
            "active_strike_count": int(strikes.get("count", 0)),
            "estimated_turns_saved": est_turns_saved,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    print(f"gemini-agy-looper stats ({target.name}):")
    print(f"- Context packs created:      {metrics['context_packs']}")
    print(f"- Briefs pulled:              {metrics['briefs_pulled']}")
    print(f"- Fixes pulled:               {metrics['fixes_pulled']}")
    print(
        f"- Verifications passed/fail:  "
        f"{metrics['verifications_passed']} / {metrics['verifications_failed']}"
    )
    print(f"- 2-Strike breakers fired:    {metrics['breakers_triggered']}")
    print(f"- Secrets redacted:           {metrics['secrets_redacted']}")
    print(f"- Active strike counter:      {int(strikes.get('count', 0))}/2")
    print(f"- Est. wasted turns avoided:  ~{est_turns_saved} turns")
    return 0


def cmd_skill(args: argparse.Namespace) -> int:
    """Copy or print the bundled Gemini Web agy-architect SKILL.md instructions."""
    skill_path = ASSETS_ROOT / "gemini" / "SKILL.md"
    if not skill_path.is_file():
        print(f"Error: bundled Gemini skill not found: {skill_path}", file=sys.stderr)
        return 1
    content = _read_text_smart(skill_path)

    if getattr(args, "print", False):
        print(content)
        return 0

    copied, info = copy_to_clipboard(content, use_osc52=getattr(args, "osc52", False))
    if copied:
        print(
            f"Copied Gemini Architect SKILL.md ({len(content)} chars) to clipboard via {info}. "
            "Paste into gemini.google.com -> Customize -> Skills (or Custom Gem)."
        )
    else:
        print(f"Warning: clipboard copy unavailable ({info}). Skill contents follow:\n")
        print(content)
    return 0


def cmd_checklist(args: argparse.Namespace) -> int:
    """Create, inspect, or toggle progressive SDLC checklists in .bridge/exchange/ROADMAP.md."""
    if getattr(args, "list_profiles", False):
        print("Available SDLC roadmap profiles:")
        for key, desc in ROADMAP_PROFILES.items():
            print(f"- {key}: {desc}")
        return 0

    target = Path(args.target).resolve()
    exchange_dir = _exchange_dir(target)
    roadmap_path = exchange_dir / "ROADMAP.md"

    check_id = getattr(args, "check", None)
    uncheck_id = getattr(args, "uncheck", None)
    if check_id or uncheck_id:
        if not roadmap_path.is_file():
            print(
                "Error: .bridge/exchange/ROADMAP.md not found. Run `agy-looper checklist --profile <name>` first.",
                file=sys.stderr,
            )
            return 1
        text = _read_text_smart(roadmap_path)
        item_id = check_id or uncheck_id
        done = bool(check_id)
        updated, matched = toggle_roadmap_item(text, item_id, done=done)
        if not matched:
            print(f"Error: checklist item '{item_id}' not found in ROADMAP.md.", file=sys.stderr)
            return 1
        roadmap_path.write_text(updated, encoding="utf-8")
        print(f"Marked [{item_id}] as {'done' if done else 'pending'}.")
        print(format_roadmap_status(updated))
        return 0

    if getattr(args, "status", False):
        if not roadmap_path.is_file():
            print("No .bridge/exchange/ROADMAP.md yet. Create one with `agy-looper checklist --profile web-fullstack`.")
            return 1
        print(format_roadmap_status(_read_text_smart(roadmap_path)))
        return 0

    if getattr(args, "active", False):
        if not roadmap_path.is_file():
            print("No .bridge/exchange/ROADMAP.md yet. Create one with `agy-looper checklist --profile web-fullstack`.")
            return 1
        print(format_active_phase(_read_text_smart(roadmap_path)))
        return 0

    profile = getattr(args, "profile", None) or "auto"
    if profile == "auto":
        profile = detect_project_profile(target)
    if roadmap_path.is_file() and not getattr(args, "force", False):
        text = _read_text_smart(roadmap_path)
        print(f"Existing roadmap kept at {roadmap_path} (pass --force to overwrite).")
        print(format_roadmap_status(text))
        print("\n" + format_active_phase(text))
        return 0

    try:
        rendered = render_roadmap(profile)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    exchange_dir.mkdir(parents=True, exist_ok=True)
    roadmap_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {roadmap_path} (profile: {profile})")
    if _maybe_create_design_tokens(target, profile, force=False):
        print(f"Created UI design tokens template: {exchange_dir / 'DESIGN_TOKENS.md'}")
    print(format_roadmap_status(rendered))
    print("\n" + format_active_phase(rendered))
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """Run read-only environment & .bridge/ health diagnostics."""
    target = Path(args.target).resolve()
    py_ok = sys.version_info >= (3, 10)
    print(f"[{'OK' if py_ok else 'WARN'}] Python: {sys.version.split()[0]} (requires >= 3.10)")

    global_bin = shutil.which("agy-looper")
    print(f"[{'OK' if global_bin else 'INFO'}] Global `agy-looper`: {global_bin or 'not on PATH (use .bridge/run.py)'}")

    clip_tool = detect_clipboard_tool()
    print(f"[{'OK' if clip_tool else 'INFO'}] Clipboard tool: {clip_tool or 'none (use --osc52 or --file)'}")

    if _is_git_repo(target):
        print(f"[OK] Git repository: {target}")
    else:
        print(
            f"[WARN] Git repository: not initialized in {target}. "
            "Run `git init` before major builds (rollback keeps 1 snapshot only)."
        )

    bridge_dir = _bridge_dir(target)
    exchange_dir = _exchange_dir(target)
    missing_exchange = [name for name in BRIDGE_TEMPLATE_FILES if not (exchange_dir / name).is_file()]
    missing_runner = not (bridge_dir / "run.py").is_file()
    if not missing_exchange and not missing_runner:
        print("[OK] .bridge/exchange/ contract + local runner (.bridge/run.py): ready")
    else:
        missing_parts = [*[f"exchange/{n}" for n in missing_exchange]]
        if missing_runner:
            missing_parts.append("run.py")
        print(f"[WARN] .bridge/ missing: {', '.join(missing_parts)} (run `init`)")

    legacy_bridge = _find_legacy_bridge_entries(target)
    if legacy_bridge:
        print(
            f"[WARN] Legacy flat .bridge/ files detected ({', '.join(legacy_bridge[:5])}). "
            "Run `init` to migrate into .bridge/exchange/ and .bridge/internal/."
        )

    detected_agents: list[str] = []
    for agent_name, pairs in AGENT_FILE_MAP.items():
        if all((target / dst_rel).is_file() for _, dst_rel in pairs):
            detected_agents.append(agent_name)
    print(
        f"[{'OK' if detected_agents else 'WARN'}] IDE agent profiles: "
        f"{', '.join(detected_agents) if detected_agents else 'none installed (run `init`)'}"
    )

    gitignore_path = target / ".gitignore"
    missing_ignores: list[str] = []
    if gitignore_path.exists():
        lines = {line.strip() for line in gitignore_path.read_text(encoding="utf-8", errors="replace").splitlines()}
        missing_ignores = [e for e in BRIDGE_GITIGNORE_ENTRIES if e not in lines]
    else:
        missing_ignores = list(BRIDGE_GITIGNORE_ENTRIES)
    if not missing_ignores:
        print("[OK] .gitignore bridge exclusions: complete")
    else:
        print(f"[WARN] .gitignore missing: {', '.join(missing_ignores)}")

    geminiignore_path = target / ".geminiignore"
    if geminiignore_path.exists():
        g_lines = {
            line.strip()
            for line in geminiignore_path.read_text(encoding="utf-8", errors="replace").splitlines()
        }
        missing_g = [e for e in (".env", ".env.*", "*.pem", "*.key", "*.csv", "*.db", ".bridge/internal/") if e not in g_lines]
        if not missing_g:
            print("[OK] .geminiignore secret/data exclusions: complete")
        else:
            print(f"[WARN] .geminiignore missing core rules: {', '.join(missing_g)} (run `init`)")
    else:
        print("[WARN] .geminiignore not found (run `init` to exclude .env/keys/data for Gemini tools)")

    agyignore_path = target / ".antigravityignore"
    if agyignore_path.exists():
        a_lines = {
            line.strip()
            for line in agyignore_path.read_text(encoding="utf-8", errors="replace").splitlines()
        }
        missing_a = [e for e in ANTIGRAVITYIGNORE_ENTRIES if e not in a_lines]
        if not missing_a:
            print("[OK] .antigravityignore internal/packet exclusions: complete")
        else:
            print(f"[WARN] .antigravityignore missing: {', '.join(missing_a)} (run `init`)")
    else:
        print("[WARN] .antigravityignore not found (run `init` to prevent re-scanning snapshots/packets)")

    sensitive_files = _find_sensitive_files(target)
    if sensitive_files:
        print(
            f"[INFO] Sensitive file(s) detected ({', '.join(sensitive_files)}): "
            "for hard OS-level isolation in Gemini Task, attach ONLY the `.bridge/exchange/` subfolder "
            "(not project root or `.bridge/`), or use Clipboard Mode."
        )

    data_files = _find_data_files(target)
    if data_files:
        print(
            f"[INFO] Local data file(s) detected ({', '.join(data_files)}): "
            "excluded from pack-* packets and listed in .geminiignore."
        )

    legacy_dir = target / ".agents" / "workflows"
    legacy_found = [
        name
        for name in ("bridge-context.md", "bridge-exec.md", "bridge-fix.md")
        if (legacy_dir / name).is_file()
    ]
    if legacy_found:
        print(
            f"[WARN] Deprecated .agents/workflows/ found ({', '.join(legacy_found)}). "
            "Run `init` to migrate to .agents/skills/."
        )

    state_file = exchange_dir / "STATE.md"
    active_profile = _read_state_profile(state_file)
    non_coding_doc = active_profile in NON_CODING_PROFILES
    if state_file.is_file():
        state_lines = len(_read_text_smart(state_file).splitlines())
        if state_lines > 45:
            print(f"[WARN] .bridge/exchange/STATE.md is {state_lines} lines (> 45); trim to keep cache lean.")
    if active_profile:
        mode_tag = "non-coding lean mode" if non_coding_doc else "coding mode"
        print(f"[OK] Project profile: {active_profile} ({mode_tag})")

    roadmap_file = exchange_dir / "ROADMAP.md"
    if roadmap_file.is_file():
        print(f"[OK] {format_roadmap_status(_read_text_smart(roadmap_file)).splitlines()[0]}")

    if non_coding_doc:
        print("[OK] Coding security audit skipped for non-coding profile (secret boundary remains enforced).")
    else:
        audit_res = audit_project(target, max_findings=20)
        ac = audit_res.counts()
        sev_tag = "WARN" if (ac["CRITICAL"] > 0 or ac["HIGH"] > 0) else "OK"
        print(
            f"[{sev_tag}] Security audit: CRITICAL={ac['CRITICAL']} HIGH={ac['HIGH']} MEDIUM={ac['MEDIUM']} "
            "(run `agy-looper audit` for details)"
        )

    headless_clis = [name for name in ("agy", "claude", "codex") if shutil.which(name)]
    if headless_clis:
        print(
            f"[INFO] Headless CLIs on PATH (for `watch --exec`): {', '.join(headless_clis)}"
        )
    else:
        print(
            "[INFO] Headless CLIs on PATH: none detected "
            "(use notify-only `agy-looper watch` or manual mode; no CLI needed for either)."
        )

    inv = scan_installed_tools(target)
    tc = inv.counts()
    tools_file = exchange_dir / "AVAILABLE_TOOLS.md"
    tools_state = "manifest ready" if tools_file.is_file() else "run `upgrade` or `pack-context --refresh-tools`"
    print(
        f"[INFO] Installed tools: {tc['plugins']} plugins ({tc['plugins_enabled']} enabled, "
        f"{tc['plugins_disabled']} disabled), {tc['skills']} standalone skills, "
        f"{tc['mcps']} MCP servers, {tc['workspace']} local ({tools_state})."
    )

    return 0


def _detect_brownfield(target: Path) -> tuple[bool, str]:
    """Detect whether target already contains an existing/released codebase."""
    if _is_git_repo(target):
        ok, head = _run_git(target, ["rev-parse", "--verify", "HEAD"])
        if ok and head.strip():
            return True, "existing Git commit history"
    code_count = 0
    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and d != ".agents"]
        for fname in files:
            if Path(fname).suffix.lower() in _CODE_FILE_EXTS:
                code_count += 1
                if code_count >= 3:
                    return True, f"{code_count}+ existing source files"
    return False, ""


def _set_state_mode(state_path: Path, mode: str) -> None:
    """Persist Mode: manual|watch in STATE.md without clobbering other lines."""
    if mode not in ("manual", "watch") or not state_path.is_file():
        return
    text = _read_text_smart(state_path)
    if _STATE_MODE_RE.search(text):
        updated = _STATE_MODE_RE.sub(f"Mode: {mode}", text, count=1)
    elif _STATE_LOOP_RE.search(text):
        updated = _STATE_LOOP_RE.sub(lambda m: f"{m.group(0).rstrip()}\nMode: {mode}", text, count=1)
    else:
        lines = text.splitlines()
        if lines and lines[0].startswith("#"):
            lines.insert(1, f"Mode: {mode}")
        else:
            lines.insert(0, f"Mode: {mode}")
        updated = "\n".join(lines) + "\n"
    state_path.write_text(updated, encoding="utf-8")


def _detect_sensitive_contract(text: str) -> list[str]:
    """Return deduplicated sensitive keywords found in a brief/blueprint."""
    found: list[str] = []
    seen: set[str] = set()
    for m in _WATCH_SENSITIVE_RE.finditer(text):
        tok = m.group(0).lower()
        if tok not in seen:
            seen.add(tok)
            found.append(tok)
    return found[:5]


def _build_watch_exec_argv(
    exec_mode: str,
    exec_cmd: str | None,
    prompt: str,
    *,
    model: str | None,
    effort: str | None,
    timeout_sec: int,
) -> tuple[list[str] | str, bool]:
    """Build safe argv (or user-provided shell cmd) for watch auto-execution."""
    if exec_cmd:
        return f'{exec_cmd} "{prompt}"', True
    if exec_mode == "agy":
        argv = [
            shutil.which("agy") or "agy",
            "-p",
            prompt,
            "--mode",
            "accept-edits",
            "--sandbox",
            "--print-timeout",
            f"{max(30, int(timeout_sec))}s",
        ]
        if model:
            argv.extend(["--model", model])
        if effort:
            argv.extend(["--effort", effort])
        return argv, False
    if exec_mode == "claude":
        return [shutil.which("claude") or "claude", "-p", prompt], False
    if exec_mode == "codex":
        return [shutil.which("codex") or "codex", "exec", prompt], False
    return [], False


def cmd_watch(args: argparse.Namespace) -> int:
    """Safely watch .bridge/exchange/ for new briefs/fixes (notify-only or opt-in official CLI)."""
    target = Path(args.target).resolve()
    exchange_dir = _exchange_dir(target)
    internal_dir = _internal_dir(target)
    if not exchange_dir.is_dir():
        print("Error: .bridge/exchange/ not found. Run `agy-looper init` first.", file=sys.stderr)
        return 1

    exec_mode = getattr(args, "exec", "none") or "none"
    exec_cmd = getattr(args, "exec_cmd", None)
    model = getattr(args, "model", None)
    effort = getattr(args, "effort", None)
    timeout_sec = max(30, int(getattr(args, "timeout", 180)))
    max_runs = max(1, int(getattr(args, "max_runs", 3)))
    interval_sec = max(0.05, float(getattr(args, "interval", 2.0)))
    debounce_sec = max(0.0, float(getattr(args, "debounce", 3.0)))
    allow_sensitive = bool(getattr(args, "allow_sensitive", False))
    once = bool(getattr(args, "once", False))
    no_bell = bool(getattr(args, "no_bell", False))

    if exec_mode != "none" and not exec_cmd and shutil.which(exec_mode) is None:
        install_hints = {
            "agy": "Install Google Antigravity CLI (`agy`) and ensure it is on PATH.",
            "claude": "Install official Claude Code CLI (`claude`) and ensure it is on PATH.",
            "codex": "Install official Codex CLI (`codex`) and ensure it is on PATH.",
        }
        print(
            f"Error: `{exec_mode}` CLI was not found on PATH, so `watch --exec {exec_mode}` cannot start.",
            file=sys.stderr,
        )
        print("Two safe options:", file=sys.stderr)
        print("  1. Use notify-only mode (NO CLI needed): `agy-looper watch` (auto-pull, snapshot, bell & clipboard copy).", file=sys.stderr)
        print(f"  2. {install_hints.get(exec_mode, f'Install `{exec_mode}` CLI and verify it is on PATH.')}", file=sys.stderr)
        return 1

    state_path = exchange_dir / "STATE.md"
    watch_state_path = internal_dir / "watch.json"
    _set_state_mode(state_path, "watch")

    watch_meta = {
        "mode": "watch",
        "exec": exec_cmd or exec_mode,
        "runs_in_window": 0,
        "max_runs": max_runs,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_json(watch_state_path, watch_meta)

    executor_label = (
        f"custom ({exec_cmd})"
        if exec_cmd
        else (f"{exec_mode} CLI (sandbox)" if exec_mode != "none" else "notify + auto-pull + clipboard")
    )
    print(f"[WATCH] Watching {exchange_dir} | executor={executor_label} | max_runs={max_runs} | debounce={debounce_sec}s")
    print("[WATCH] Press Ctrl+C anytime to stop. You can switch to manual mode at any pause.")

    pending_hashes: dict[str, tuple[str, float]] = {}
    window_runs = 0

    def _ask_pause_choice(prompt_text: str) -> str:
        if once or not sys.stdin or not sys.stdin.isatty():
            print(f"[PAUSE] {prompt_text} (non-interactive session; stopping cleanly).")
            return "q"
        try:
            ans = input(f"[PAUSE] {prompt_text} ").strip().lower()
            return ans[:1] if ans else "q"
        except (EOFError, KeyboardInterrupt):
            return "q"

    def _switch_to_manual() -> None:
        _set_state_mode(state_path, "manual")
        watch_meta["mode"] = "manual"
        watch_meta["updated_at"] = datetime.now(timezone.utc).isoformat()
        _save_json(watch_state_path, watch_meta)
        print("[MODE] Switched STATE.md to `Mode: manual`. Continue safely with copy/paste.")

    try:
        while True:
            sync_data = _load_json(internal_dir / "sync.json", {})
            now = time.monotonic()
            triggered = False

            for filename, markers, label, pull_kind, exec_phrase in (
                ("EXECUTION_BRIEF.md", BRIEF_MARKERS, "EXECUTION_BRIEF", "BRIEF", "Execute brief"),
                ("FIX_BLUEPRINT.md", FIX_MARKERS, "FIX_BLUEPRINT", "FIX", "Apply fix"),
            ):
                fpath = exchange_dir / filename
                if not fpath.is_file():
                    pending_hashes.pop(filename, None)
                    continue
                raw_text = _read_text_smart(fpath).strip()
                if not raw_text:
                    continue
                cur_hash = _sha256_text(raw_text)
                if sync_data.get(filename) == cur_hash:
                    pending_hashes.pop(filename, None)
                    continue

                prev_pending = pending_hashes.get(filename)
                if prev_pending is None or prev_pending[0] != cur_hash:
                    pending_hashes[filename] = (cur_hash, now)
                    if debounce_sec > 0:
                        continue
                elif (now - prev_pending[1]) < debounce_sec:
                    continue

                pending_hashes.pop(filename, None)
                triggered = True
                if not no_bell:
                    print("\a", end="", flush=True)

                sensitive_hits = _detect_sensitive_contract(raw_text)
                if (exec_mode != "none" or exec_cmd) and sensitive_hits and not allow_sensitive:
                    print(
                        f"\n[GUARD] {filename} touches sensitive area(s): {', '.join(sensitive_hits)}. "
                        "Auto-execution paused for safety."
                    )
                    choice = _ask_pause_choice("[y] Run this once | [m] Switch to manual | [s] Skip & stay watch | [q] Quit:")
                    if choice == "m":
                        _switch_to_manual()
                        return 0
                    if choice == "s":
                        _record_contract_hash(target, filename, raw_text)
                        continue
                    if choice != "y":
                        return 0

                pull_ns = argparse.Namespace(
                    target=str(target),
                    file=None,
                    disk=True,
                    raw=False,
                    force=False,
                )
                rc_pull = _pull_to_bridge(pull_ns, filename, markers, label)
                if rc_pull != 0:
                    print(f"[WARN] Could not pull {filename} (exit {rc_pull}). Waiting for next update.")
                    continue

                cur_loop = _read_state_loop(state_path)
                tag = _format_handoff_tag(cur_loop, "G->A", pull_kind)
                prompt_msg = f"{tag} {exec_phrase}"

                if exec_mode == "none" and not exec_cmd:
                    copied, info = copy_to_clipboard(prompt_msg, use_osc52=bool(getattr(args, "osc52", False)))
                    print(f"[READY] {filename} pulled & snapshotted -> `{prompt_msg}`")
                    if copied:
                        print(f"- Copied trigger prompt to clipboard via {info}. Paste into AGY & press Enter.")
                else:
                    exec_prompt = prompt_msg
                    if exec_mode == "agy" and not exec_cmd:
                        exec_prompt = (
                            f"{prompt_msg} (headless edit-only mode: read .bridge/exchange/{filename}, "
                            ".bridge/exchange/STATE.md, and only the listed ## Target Files; use ONLY built-in "
                            "`read_file`, `edit_file`, and `write_file` tools to apply edits and update STATE.md; "
                            "do NOT run shell/terminal commands and do NOT call MCP tools like `mcp_*` because "
                            "headless mode cannot prompt for `command` or `mcp` permissions; watch runs "
                            "`agy-looper verify` immediately after you exit)."
                        )
                    argv, use_shell = _build_watch_exec_argv(
                        exec_mode, exec_cmd, exec_prompt,
                        model=model, effort=effort, timeout_sec=timeout_sec,
                    )
                    print(f"[EXEC] Running {executor_label} for `{prompt_msg}` (timeout={timeout_sec}s)...")
                    try:
                        proc = subprocess.run(  # agy-audit: ignore - user explicitly opted into watch --exec / --exec-cmd
                            argv,
                            cwd=target,
                            shell=use_shell,
                            capture_output=(exec_mode == "agy" and not exec_cmd),
                            text=(exec_mode == "agy" and not exec_cmd),
                            encoding="utf-8",
                            errors="replace",
                            timeout=timeout_sec + 30,
                            check=False,
                        )
                        rc_exec = proc.returncode
                        combined_out = ""
                        if exec_mode == "agy" and not exec_cmd:
                            out_txt = (proc.stdout or "").strip()
                            err_txt = (proc.stderr or "").strip()
                            if out_txt:
                                print(out_txt)
                            if err_txt:
                                print(err_txt, file=sys.stderr)
                            combined_out = f"{out_txt}\n{err_txt}".strip()
                    except subprocess.TimeoutExpired:
                        print(f"[STOP] Executor timed out after {timeout_sec + 30}s.")
                        return 124
                    except FileNotFoundError as exc:
                        print(f"[STOP] Executor CLI not found: {exc}. Switching safely to manual hint.")
                        return 1

                    perm_match = (
                        re.search(r'required the "([^"]+)" permission', combined_out, re.IGNORECASE)
                        or re.search(r"no output produced.*permission", combined_out, re.IGNORECASE)
                        if (exec_mode == "agy" and not exec_cmd)
                        else None
                    )
                    if perm_match:
                        perm_kind = perm_match.group(1) if perm_match.lastindex else "tool"
                        copied, info = copy_to_clipboard(prompt_msg, use_osc52=bool(getattr(args, "osc52", False)))
                        print(
                            f"\n[GUARD] Headless `agy -p` stopped because a tool required the `{perm_kind}` permission "
                            "(headless mode cannot click Approve for security)."
                        )
                        print(f"- Skipped host `verify` so untouched files are not falsely reported as PASS.")
                        print(f"- Copied `{prompt_msg}` to clipboard" + (f" via {info}." if copied else "."))
                        print("- Open the interactive AGY chat, press Ctrl+V + Enter (or run notify-only `agy-looper watch`).")
                        return 1

                    if rc_exec == 2:
                        print("[STOP] 2-Strike Circuit Breaker triggered (exit 2). Pausing watch so Gemini can diagnose ERROR_PACKET.md.")
                        return 2
                    if rc_exec != 0:
                        print(f"[WARN] Executor exited with code {rc_exec}. Pausing watch for review.")
                        return rc_exec

                    if exec_mode == "agy" and not exec_cmd:
                        print("[VERIFY] Running `agy-looper verify` on host...")
                        verify_ns = argparse.Namespace(
                            target=str(target),
                            cmd=None,
                            source="brief" if filename == "EXECUTION_BRIEF.md" else "fix",
                            timeout=DEFAULT_CMD_TIMEOUT,
                            max_chars=DEFAULT_MAX_ERROR_CHARS,
                            no_redact=False,
                            osc52=bool(getattr(args, "osc52", False)),
                            reset=False,
                            strict_branch=False,
                        )
                        rc_verify = cmd_verify(verify_ns)
                        if rc_verify == 2:
                            print("[STOP] 2-Strike Circuit Breaker triggered by host verify (exit 2). Pausing watch.")
                            return 2
                        if rc_verify != 0:
                            print(f"[WARN] Host verify failed (exit {rc_verify}). Pausing watch so you can review or fix.")
                            return rc_verify

                window_runs += 1
                watch_meta["runs_in_window"] = window_runs
                watch_meta["updated_at"] = datetime.now(timezone.utc).isoformat()
                _save_json(watch_state_path, watch_meta)

                if once:
                    return 0
                if window_runs >= max_runs:
                    choice = _ask_pause_choice(
                        f"Completed {window_runs}/{max_runs} watch runs. "
                        f"[w] Stay in watch mode (+{max_runs} runs) | [m] Switch to manual mode | [q] Quit:"
                    )
                    if choice == "w":
                        window_runs = 0
                        watch_meta["runs_in_window"] = 0
                        _save_json(watch_state_path, watch_meta)
                        print(f"[WATCH] Continuing in watch mode (+{max_runs} runs).")
                    elif choice == "m":
                        _switch_to_manual()
                        return 0
                    else:
                        return 0
                break

            if once and not triggered and not pending_hashes:
                print("[WATCH] No new brief or fix blueprint detected.")
                return 0
            time.sleep(interval_sec)
    except KeyboardInterrupt:
        print("\n[WATCH] Stopped cleanly (Ctrl+C). Run `agy-looper watch` anytime to resume or stay manual.")
        return 0


def _current_git_branch(target: Path) -> str | None:
    """Return active Git branch name, or None if not Git / detached HEAD / no commits."""
    if not _is_git_repo(target):
        return None
    ok, out = _run_git(target, ["rev-parse", "--abbrev-ref", "HEAD"])
    branch = out.strip()
    if not ok or not branch or branch == "HEAD":
        return None
    return branch


def _read_state_branch(state_path: Path) -> str | None:
    """Extract Branch: metadata from STATE.md if set."""
    if not state_path.is_file():
        return None
    text = _read_text_smart(state_path)
    m = _STATE_BRANCH_RE.search(text)
    if not m:
        return None
    val = m.group(1).strip().strip("`")
    if not val or val.lower() in {"(unset)", "unset", "none", "n/a"} or val.startswith("<"):
        return None
    return val


def _read_state_profile(state_path: Path) -> str:
    """Return Profile: <name> from STATE.md if set, else ''."""
    if not state_path.is_file():
        return ""
    m = _STATE_PROFILE_RE.search(_read_text_smart(state_path))
    return m.group(1).lower() if m else ""


def _set_state_profile(state_path: Path, profile: str) -> None:
    """Write or update canonical Profile: <name> line in STATE.md."""
    if not profile or not state_path.is_file():
        return
    text = _read_text_smart(state_path)
    line_val = f"Profile: {profile}"
    if _STATE_PROFILE_RE.search(text):
        updated = _STATE_PROFILE_RE.sub(line_val, text, count=1)
    elif _STATE_MODE_RE.search(text):
        updated = _STATE_MODE_RE.sub(lambda m: f"{m.group(0).rstrip()}\n{line_val}", text, count=1)
    elif _STATE_LOOP_RE.search(text):
        updated = _STATE_LOOP_RE.sub(lambda m: f"{m.group(0).rstrip()}\n{line_val}", text, count=1)
    else:
        lines = text.splitlines()
        if lines and lines[0].startswith("#"):
            lines.insert(1, line_val)
        else:
            lines.insert(0, line_val)
        updated = "\n".join(lines).rstrip("\r\n") + "\n"
    state_path.write_text(updated, encoding="utf-8")


def _is_non_coding_profile(target: Path) -> bool:
    """Return True when target's STATE.md declares a non-coding profile."""
    return _read_state_profile(_exchange_dir(target) / "STATE.md") in NON_CODING_PROFILES


def _maybe_create_style_lock(target: Path, profile: str, *, force: bool = False) -> bool:
    """Create compact STYLE_LOCK.md (<= 40 lines) only for non-coding profiles."""
    if profile not in NON_CODING_PROFILES:
        return False
    src = ASSETS_ROOT / "bridge" / "STYLE_LOCK.md"
    if not src.is_file():
        return False
    dst = _exchange_dir(target) / "STYLE_LOCK.md"
    if dst.exists() and not force:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    text = _read_text_smart(src)
    rc = ROLE_CONTRACTS.get(profile)
    if rc:
        role_block = (
            f"\n## Role Split (`{profile}`)\n"
            f"- Gemini Owns: {rc['gemini']}\n"
            f"- AGY Owns: {rc['agy']}\n"
            f"- Mandatory Gate: {rc['gate']}\n"
        )
        text = text.rstrip() + "\n" + role_block
    dst.write_text(text, encoding="utf-8")
    return True


def _is_style_lock_populated(text: str) -> bool:
    """Return True when STYLE_LOCK.md has at least one non-placeholder rule or hex color."""
    if _REAL_HEX_RE.search(text):
        return True
    in_role_split = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            in_role_split = s.lower().startswith("## role split")
            continue
        if in_role_split or not s.startswith("- ") or ":" not in s:
            continue
        label, raw_val = s.split(":", 1)
        if "palette" in label.lower():
            continue
        val = raw_val.strip().strip("`")
        if val and "<" not in val and val != "#":
            return True
    return False


def _format_human_size(num_bytes: int) -> str:
    """Format byte size cleanly for non-Git review deltas."""
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes} B"


def _collect_non_git_delta(target: Path, internal_dir: Path, max_items: int = 12) -> list[str]:
    """Track non-secret files across non-Git review snapshots and return created/modified deltas."""
    snap_path = internal_dir / "review_snapshot.json"
    prev_raw = _load_json(snap_path, {})
    prev_files = prev_raw.get("files", {}) if isinstance(prev_raw, dict) else {}
    cur_files: dict[str, dict[str, float]] = {}
    deltas: list[tuple[float, str]] = []
    recents: list[tuple[float, str]] = []

    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and d != ".agents"]
        for fname in files:
            full = Path(root) / fname
            try:
                rel = full.relative_to(target).as_posix()
            except ValueError:
                continue
            if is_sensitive_path(rel):
                continue
            try:
                st = full.stat()
            except OSError:  # agy-audit: ignore - skip vanishing temp files during snapshot scan
                continue
            cur_files[rel] = {"size": int(st.st_size), "mtime": round(st.st_mtime, 2)}
            size_str = _format_human_size(int(st.st_size))
            recents.append((st.st_mtime, f"- `{rel}` ({size_str})"))
            old = prev_files.get(rel)
            if old is None:
                if prev_files:
                    deltas.append((st.st_mtime, f"- `{rel}` ({size_str}) [new]"))
            elif int(old.get("size", -1)) != int(st.st_size) or abs(float(old.get("mtime", 0)) - round(st.st_mtime, 2)) > 0.5:
                deltas.append((st.st_mtime, f"- `{rel}` ({size_str}) [modified]"))

    _save_json(snap_path, {"files": cur_files})
    chosen = deltas if deltas else recents
    chosen.sort(key=lambda item: item[0], reverse=True)
    return [line for _, line in chosen[:max_items]]


def _read_state_loop(state_path: Path) -> int:
    """Return max integer loop sequence across STATE.md `Loop: #N` variants (0 if unset/missing)."""
    if not state_path.is_file():
        return 0
    matches = [int(m.group(1)) for m in _STATE_LOOP_RE.finditer(_read_text_smart(state_path))]
    return max(matches) if matches else 0


def _bump_state_loop(state_path: Path) -> int:
    """Deduplicate all Loop: variants into ONE canonical `Loop: #NN` line and increment from max."""
    if not state_path.is_file():
        return 1
    text = _read_text_smart(state_path)
    matches = [int(m.group(1)) for m in _STATE_LOOP_RE.finditer(text)]
    next_num = (max(matches) if matches else 0) + 1
    loop_line = f"Loop: #{next_num:02d}"
    # Strip every duplicate or markdown-formatted Loop: line before inserting ONE canonical line
    cleaned_lines = [ln for ln in text.splitlines() if not _STATE_LOOP_RE.match(ln)]
    insert_at = 0
    for idx, ln in enumerate(cleaned_lines[:6]):
        if ln.lstrip().startswith("#") or ln.lower().startswith("branch:"):
            insert_at = idx + 1
    cleaned_lines.insert(insert_at, loop_line)
    state_path.write_text("\n".join(cleaned_lines).rstrip("\r\n") + "\n", encoding="utf-8")
    return next_num


def _format_handoff_tag(seq: int, direction: str, kind: str) -> str:
    """Format sequential directional handoff tag, e.g. `[#04 A->G | REV]`."""
    return f"[#{seq:02d} {direction} | {kind}]"


def _set_state_branch_if_unset(state_path: Path, branch: str | None) -> bool:
    """Fill `Branch:` in STATE.md only when missing or placeholder (never overwrites a real branch)."""
    if not branch or not state_path.is_file():
        return False
    if _read_state_branch(state_path) is not None:
        return False
    text = _read_text_smart(state_path)
    if _STATE_BRANCH_RE.search(text):
        updated = _STATE_BRANCH_RE.sub(f"Branch: {branch}", text, count=1)
    else:
        lines = text.splitlines()
        if lines and lines[0].lstrip().startswith("#"):
            lines.insert(1, f"Branch: {branch}")
        else:
            lines.insert(0, f"Branch: {branch}")
        updated = "\n".join(lines).rstrip("\r\n") + "\n"
    state_path.write_text(updated, encoding="utf-8")
    return True


def _check_branch_mismatch(target: Path) -> tuple[bool, str, str]:
    """Warn if current Git branch differs from STATE.md `Branch:` metadata."""
    cur_branch = _current_git_branch(target)
    state_branch = _read_state_branch(_exchange_dir(target) / "STATE.md")
    if cur_branch and state_branch and cur_branch != state_branch:
        print(
            f"[WARN] Branch mismatch: current Git branch is '{cur_branch}', "
            f"but STATE.md tracks '{state_branch}'. Run 'agy-looper handoff' before switching tasks "
            "or update STATE.md Branch."
        )
        return True, cur_branch, state_branch
    return False, cur_branch or "", state_branch or ""


def _maybe_create_design_tokens(target: Path, profile: str, *, force: bool = False) -> bool:
    """Create compact DESIGN_TOKENS.md (<= 40 lines) only for UI profiles."""
    if profile not in UI_PROFILES:
        return False
    src = ASSETS_ROOT / "bridge" / "DESIGN_TOKENS.md"
    if not src.is_file():
        return False
    dst = _exchange_dir(target) / "DESIGN_TOKENS.md"
    if dst.exists() and not force:
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def _is_design_tokens_populated(text: str) -> bool:
    """Return True if DESIGN_TOKENS.md contains real colors, fonts, spec pointer, dial, or design read."""
    if _REAL_HEX_RE.search(text):
        return True
    for line in text.splitlines():
        low = line.lower().strip()
        if "heading font:" in low and "<font>" not in low:
            return True
        if "design spec source:" in low:
            raw_val = line.split(":", 1)[1].split("(")[0].strip().strip("`")
            if raw_val and "<" not in raw_val and raw_val.lower() not in {"none", "tbd", "n/a", "-"}:
                return True
        if "dial:" in low and re.search(r"energy\s*[1-3]\b.*rhythm\s*[1-3]\b.*motion\s*[1-3]\b", low):
            return True
        if "design read:" in low:
            raw_val = line.split(":", 1)[1].strip()
            if raw_val and "<page kind>" not in raw_val.lower() and "<audience>" not in raw_val.lower():
                return True
    return False


def _detect_installed_agents(target: Path) -> list[str]:
    """Detect installed IDE agent adapters matching AGENT_FILE_MAP layout."""
    found: list[str] = []
    has_agy_rule = (target / ".agents" / "rules" / "bridge-cache-guard.md").is_file()
    has_agy_skill = (target / ".agents" / "skills" / "agy-bridge" / "SKILL.md").is_file()
    if has_agy_rule:
        found.append("agy")
    elif has_agy_skill:
        found.append("codex")
    if (
        (target / ".claude" / "commands" / "bridge-exec.md").is_file()
        or (target / ".claude" / "rules" / "bridge-cache-guard.md").is_file()
    ):
        found.append("claude")
    if (target / ".cursor" / "rules" / "agy-bridge.mdc").is_file():
        found.append("cursor")
    return found or ["agy"]


def _build_precommit_block(strict: bool = False) -> str:
    """Build a single-run, Windows/POSIX-safe pre-commit hook block."""
    flag = " --strict" if strict else ""
    py_probe = 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'
    return "\n".join(
        [
            HOOK_START,
            "_agy_run_audit() {",
            '  if [ -f ".bridge/run.py" ]; then',
            f'    if command -v python >/dev/null 2>&1 && python -c "{py_probe}" >/dev/null 2>&1; then',
            f"      python .bridge/run.py audit --staged{flag}",
            f'    elif command -v python3 >/dev/null 2>&1 && python3 -c "{py_probe}" >/dev/null 2>&1; then',
            f"      python3 .bridge/run.py audit --staged{flag}",
            f'    elif command -v py >/dev/null 2>&1 && py -3 -c "{py_probe}" >/dev/null 2>&1; then',
            f"      py -3 .bridge/run.py audit --staged{flag}",
            "    elif command -v agy-looper >/dev/null 2>&1; then",
            f"      agy-looper audit --staged{flag}",
            "    else",
            '      echo "[agy-looper] Warning: Python 3.10+ or agy-looper not found; skipping staged audit." >&2',
            "      return 0",
            "    fi",
            "  elif command -v agy-looper >/dev/null 2>&1; then",
            f"    agy-looper audit --staged{flag}",
            "  else",
            "    return 0",
            "  fi",
            "}",
            "_agy_run_audit",
            "_agy_rc=$?",
            'if [ "$_agy_rc" -ne 0 ]; then',
            '  exit "$_agy_rc"',
            "fi",
            HOOK_END,
        ]
    )


def _strip_hook_block(text: str) -> str:
    """Remove the agy-looper marker block from pre-commit text, preserving user content."""
    pattern = re.compile(
        rf"\r?\n?{re.escape(HOOK_START)}[\s\S]*?{re.escape(HOOK_END)}\r?\n?",
    )
    cleaned = pattern.sub("\n", text)
    return cleaned.strip("\r\n") + ("\n" if cleaned.strip() else "")


def cmd_hook(args: argparse.Namespace) -> int:
    """Install, uninstall, or inspect the non-destructive Git pre-commit security hook."""
    target = Path(args.target).resolve()
    action = args.action
    if not (target / ".git").exists():
        print(f"Error: {target} is not a Git repository (run `git init` first).", file=sys.stderr)
        return 1

    hook_path = target / ".git" / "hooks" / "pre-commit"

    if action == "status":
        if not hook_path.is_file():
            print("Hook status: not installed (.git/hooks/pre-commit missing).")
            return 0
        content = hook_path.read_text(encoding="utf-8", errors="replace")
        if HOOK_START in content and HOOK_END in content:
            strict_mode = "--strict" in content[content.find(HOOK_START) : content.find(HOOK_END)]
            mode_label = "strict (blocks MEDIUM/HIGH/CRITICAL)" if strict_mode else "default (blocks HIGH/CRITICAL)"
            print(f"Hook status: installed ({mode_label}) at {hook_path}")
        else:
            print(f"Hook status: not installed (existing custom pre-commit hook present at {hook_path}).")
        return 0

    if action == "uninstall":
        if not hook_path.is_file():
            print("No pre-commit hook found; nothing to uninstall.")
            return 0
        content = hook_path.read_text(encoding="utf-8", errors="replace")
        if HOOK_START not in content or HOOK_END not in content:
            print("No agy-looper block found in pre-commit hook; left existing hook untouched.")
            return 0
        remaining = _strip_hook_block(content)
        stripped_meaningful = "\n".join(
            ln for ln in remaining.splitlines() if ln.strip() and not ln.strip().startswith("#!")
        )
        if not stripped_meaningful:
            hook_path.unlink()
            print(f"Removed agy-looper pre-commit hook ({hook_path}).")
        else:
            hook_path.write_text(remaining, encoding="utf-8", newline="\n")
            print(f"Removed agy-looper block from {hook_path} (preserved existing hook content).")
        return 0

    # install
    strict = bool(getattr(args, "strict", False))
    block = _build_precommit_block(strict=strict)
    hook_path.parent.mkdir(parents=True, exist_ok=True)
    if hook_path.is_file():
        existing = hook_path.read_text(encoding="utf-8", errors="replace")
        if HOOK_START in existing and HOOK_END in existing:
            pattern = re.compile(rf"{re.escape(HOOK_START)}[\s\S]*?{re.escape(HOOK_END)}")
            updated = pattern.sub(block, existing, count=1)
            action_label = "Updated existing"
        else:
            sep = "\n\n" if existing.strip() else ""
            updated = existing.rstrip("\r\n") + sep + block + "\n"
            action_label = "Appended to existing"
    else:
        updated = "#!/bin/sh\n\n" + block + "\n"
        action_label = "Installed"

    hook_path.write_text(updated, encoding="utf-8", newline="\n")
    if os.name != "nt":
        try:
            mode = hook_path.stat().st_mode
            hook_path.chmod(mode | 0o111)
        except OSError:  # agy-audit: ignore - chmod is best-effort on non-POSIX filesystems
            pass
    print(f"{action_label} agy-looper pre-commit hook at {hook_path} (strict={strict}).")
    return 0


def cmd_upgrade(args: argparse.Namespace) -> int:
    """Non-destructively upgrade agent skills/rules, .bridge/run.py, and ignore files."""
    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 1

    raw_agent = (getattr(args, "agent", "auto") or "auto").strip().lower()
    if raw_agent == "auto":
        agents = _detect_installed_agents(target)
    else:
        try:
            agents = _resolve_agents(raw_agent)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    dry_run = bool(getattr(args, "dry_run", False))
    updated_files: list[str] = []
    copied_dsts: set[Path] = set()

    for agent_name in agents:
        for src_rel, dst_rel in AGENT_FILE_MAP[agent_name]:
            src = ASSETS_ROOT / src_rel
            dst = target / dst_rel
            if not src.exists() or dst in copied_dsts:
                continue
            copied_dsts.add(dst)
            if not dry_run:
                dst.parent.mkdir(parents=True, exist_ok=True)
                if src.resolve() != dst.resolve():
                    shutil.copy2(src, dst)
            updated_files.append(dst_rel)

    bridge_dir = _bridge_dir(target)
    exchange_dir = _exchange_dir(target)
    internal_dir = _internal_dir(target)
    if not dry_run:
        bridge_dir.mkdir(parents=True, exist_ok=True)
        exchange_dir.mkdir(parents=True, exist_ok=True)
        internal_dir.mkdir(parents=True, exist_ok=True)
        _migrate_legacy_bridge_layout(target)
        _write_local_runner(bridge_dir)
    updated_files.append(".bridge/run.py")

    if not dry_run:
        for entry in BRIDGE_GITIGNORE_ENTRIES:
            _ensure_ignore_entry(target, entry, ".gitignore")
        active_gemini = (
            GEMINIIGNORE_SECRET_AND_DB_ENTRIES if _is_non_coding_profile(target) else GEMINIIGNORE_ENTRIES
        )
        for entry in active_gemini:
            _ensure_ignore_entry(target, entry, ".geminiignore")
        for entry in ANTIGRAVITYIGNORE_ENTRIES:
            _ensure_ignore_entry(target, entry, ".antigravityignore")
        if "agy" in agents:
            legacy_dir = target / ".agents" / "workflows"
            for legacy_name in ("bridge-context.md", "bridge-exec.md", "bridge-fix.md"):
                legacy_file = legacy_dir / legacy_name
                if legacy_file.is_file():
                    backup_file = legacy_dir / f"{legacy_name}.bak"
                    if not backup_file.exists():
                        legacy_file.rename(backup_file)
                    else:
                        legacy_file.unlink()
        if not bool(getattr(args, "no_tools", False)):
            inv = scan_installed_tools(target)
            (exchange_dir / "AVAILABLE_TOOLS.md").write_text(
                render_available_tools_md(inv), encoding="utf-8"
            )
            updated_files.append(".bridge/exchange/AVAILABLE_TOOLS.md")

    preserved = [name for name in STATEFUL_EXCHANGE_FILES if (exchange_dir / name).exists()]
    if (internal_dir / "metrics.json").exists():
        preserved.append(".bridge/internal/metrics.json")

    mode_prefix = "[DRY-RUN] Would upgrade" if dry_run else "Upgraded"
    print(f"{mode_prefix} gemini-agy-looper in {target}")
    print(f"- Agents: {', '.join(agents)} ({len(updated_files)} infra file(s) refreshed)")
    if preserved:
        print(f"- Preserved stateful files untouched: {', '.join(preserved)}")
    else:
        print("- Preserved stateful files untouched: (none present yet)")
    return 0


def _evaluate_release_readiness(target: Path, result) -> dict[str, object]:
    """Compute a plain-language GREEN/YELLOW/RED Go-Live Readiness Scorecard."""
    counts = result.counts()
    is_git = _is_git_repo(target)
    hook_path = target / ".git" / "hooks" / "pre-commit"
    hook_installed = (
        hook_path.is_file()
        and HOOK_START in hook_path.read_text(encoding="utf-8", errors="replace")
    )

    unchecked_critical_phases: list[str] = []
    roadmap_path = _exchange_dir(target) / "ROADMAP.md"
    if roadmap_path.is_file():
        rm_text = _read_text_smart(roadmap_path)
        current_phase = ""
        phase_unchecked: dict[str, int] = {}
        for line in rm_text.splitlines():
            hm = re.match(r"^##\s+Phase\s+([35])\b.*", line.strip(), re.IGNORECASE)
            if hm:
                current_phase = f"Phase {hm.group(1)}"
                phase_unchecked.setdefault(current_phase, 0)
                continue
            if line.strip().startswith("## "):
                current_phase = ""
                continue
            if current_phase and re.match(r"^\s*-\s+\[\s\]\s+", line):
                phase_unchecked[current_phase] += 1
        for ph, n_open in phase_unchecked.items():
            if n_open > 0:
                unchecked_critical_phases.append(f"{ph} ({n_open} unchecked)")

    checks: list[dict[str, str]] = []
    checks.append({
        "name": "Security & Hygiene (SEC-001..SEC-011)",
        "status": "FAIL" if (counts["CRITICAL"] > 0 or counts["HIGH"] > 0) else ("WARN" if counts["MEDIUM"] > 0 else "PASS"),
        "detail": f"CRITICAL={counts['CRITICAL']} HIGH={counts['HIGH']} MEDIUM={counts['MEDIUM']}",
    })
    checks.append({
        "name": "Git Repository",
        "status": "PASS" if is_git else "WARN",
        "detail": "initialized" if is_git else "not initialized (run `git init`)",
    })
    checks.append({
        "name": "Pre-Commit Guard Hook",
        "status": "PASS" if hook_installed else "WARN",
        "detail": "installed" if hook_installed else "missing (run `agy-looper hook install`)",
    })
    if roadmap_path.is_file():
        checks.append({
            "name": "Roadmap Security & QA Phases",
            "status": "WARN" if unchecked_critical_phases else "PASS",
            "detail": ", ".join(unchecked_critical_phases) if unchecked_critical_phases else "Phase 3 & Phase 5 complete",
        })

    if counts["CRITICAL"] > 0 or counts["HIGH"] > 0:
        status = "RED"
        verdict = "FIX BEFORE DEPLOY"
    elif any(c["status"] == "WARN" for c in checks):
        status = "YELLOW"
        verdict = "REVIEW BEFORE DEPLOY"
    else:
        status = "GREEN"
        verdict = "READY TO DEPLOY"

    return {"release_status": status, "verdict": verdict, "checks": checks}


def cmd_audit(args: argparse.Namespace) -> int:
    """Run deterministic stdlib security & hygiene audit (SEC-001..SEC-011)."""
    target = Path(args.target).resolve()
    staged_only = bool(getattr(args, "staged", False))
    release_mode = bool(getattr(args, "release", False))
    result = audit_project(
        target,
        max_findings=max(1, int(args.max_findings)),
        staged_only=staged_only,
    )
    strict = bool(getattr(args, "strict", False)) or release_mode
    readiness = _evaluate_release_readiness(target, result) if release_mode else None

    if getattr(args, "write", False):
        exchange_dir = _exchange_dir(target)
        exchange_dir.mkdir(parents=True, exist_ok=True)
        packet_path = exchange_dir / "AUDIT_PACKET.md"
        aud_tag = ""
        counts = result.counts()
        if counts["CRITICAL"] > 0 or counts["HIGH"] > 0:
            aud_tag = _format_handoff_tag(_bump_state_loop(exchange_dir / "STATE.md"), "A->G", "AUD")
        tag_line = f"**Handoff Tag:** `{aud_tag}`\n\n" if aud_tag else ""
        packet_text = (
            "# AUDIT_PACKET\n\n"
            f"{tag_line}"
            f"{format_audit_summary_md(result, max_lines=max(20, result.total_found + 4))}\n"
        )
        safe_packet, _ = redact_secrets(packet_text)
        packet_path.write_text(safe_packet, encoding="utf-8")
        stream = sys.stderr if getattr(args, "json", False) else sys.stdout
        suffix = f" | Handoff tag: {aud_tag}" if aud_tag else ""
        print(f"Wrote redacted audit summary to {packet_path}{suffix}", file=stream)

    if getattr(args, "json", False):
        payload = format_audit_json(result)
        if readiness is not None:
            payload["release"] = readiness
        print(json.dumps(payload, indent=2))
    else:
        print(format_audit_text(result))
        if readiness is not None:
            print(f"\nGo-Live Readiness: [{readiness['release_status']}] {readiness['verdict']}")
            for chk in readiness["checks"]:
                print(f"- [{chk['status']}] {chk['name']}: {chk['detail']}")

    return result.exit_code(strict=strict)


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="agy-looper",
        description="Zero-dependency CLI bridging Gemini Skills and IDE coding agents (.bridge/).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_init = subparsers.add_parser("init", help="Install agent skills/rules and .bridge/ templates.")
    p_init.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_init.add_argument(
        "--agent",
        default="agy",
        help="Agent profile(s): agy, claude, cursor, codex, all, or comma-separated (default: agy).",
    )
    p_init.add_argument(
        "--profile",
        choices=("auto", *ROADMAP_PROFILES.keys()),
        help="Optional SDLC roadmap profile (or 'auto' to detect) for .bridge/exchange/ROADMAP.md.",
    )
    p_init.add_argument(
        "--no-roadmap",
        action="store_true",
        help="Skip creating ROADMAP.md (ideal when adopting looper mid-project or on an already-released app).",
    )
    p_init.add_argument(
        "--no-tools",
        action="store_true",
        help="Skip generating .bridge/exchange/AVAILABLE_TOOLS.md (installed plugins/skills/MCP names).",
    )
    p_init.add_argument("--force", action="store_true", help="Overwrite existing .bridge/ files.")
    p_init.set_defaults(func=cmd_init)

    p_upg = subparsers.add_parser(
        "upgrade",
        help="Non-destructively refresh agent skills/rules, .bridge/run.py, and ignore files.",
    )
    p_upg.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_upg.add_argument(
        "--agent",
        default="auto",
        help="Agent profile(s): auto, agy, claude, cursor, codex, all, or comma-separated (default: auto).",
    )
    p_upg.add_argument(
        "--no-tools",
        action="store_true",
        help="Skip refreshing .bridge/exchange/AVAILABLE_TOOLS.md.",
    )
    p_upg.add_argument("--dry-run", action="store_true", help="Preview files to update without writing.")
    p_upg.set_defaults(func=cmd_upgrade)

    p_ctx = subparsers.add_parser("pack-context", help="Copy compact, redacted repo context to clipboard.")
    p_ctx.add_argument("--files", nargs="+", help="Specific files to include in the context packet.")
    p_ctx.add_argument(
        "--changed",
        action="store_true",
        help="Focus strictly on modified/untracked files from git status (omits default README/package padding).",
    )
    p_ctx.add_argument(
        "--around",
        nargs="+",
        metavar="FILE",
        help="Pack target file(s) plus 1-hop neighborhood skeletons (imports & reverse callers).",
    )
    p_ctx.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_CONTEXT_CHARS,
        help=f"Strict maximum character count (default: {DEFAULT_MAX_CONTEXT_CHARS}).",
    )
    p_ctx.add_argument(
        "--skeleton",
        action="store_true",
        help="Compress source files into AST/regex signatures (classes, functions, routes).",
    )
    p_ctx.add_argument(
        "--refresh-tools",
        action="store_true",
        help="Re-scan installed plugins/skills/MCP names and overwrite .bridge/exchange/AVAILABLE_TOOLS.md.",
    )
    p_ctx.add_argument(
        "--no-tools",
        action="store_true",
        help="Skip injecting relevant installed AGY tools into PROJECT_CONTEXT.md.",
    )
    p_ctx.add_argument("--out", help="Optional path to also write the context packet.")
    p_ctx.add_argument("--no-redact", action="store_true", help="Disable automatic secret redaction.")
    p_ctx.add_argument("--osc52", action="store_true", help="Force OSC 52 terminal clipboard escape sequence.")
    p_ctx.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_ctx.set_defaults(func=cmd_pack_context)

    p_err = subparsers.add_parser("pack-error", help="Create .bridge/exchange/ERROR_PACKET.md and copy to clipboard.")
    p_err.add_argument("--log", help="Path to log file containing failed output.")
    p_err.add_argument("--cmd", help="Command to run and capture stdout/stderr from.")
    p_err.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_CMD_TIMEOUT,
        help=f"Timeout in seconds when executing --cmd (default: {DEFAULT_CMD_TIMEOUT}).",
    )
    p_err.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_ERROR_CHARS,
        help=f"Strict maximum character count (default: {DEFAULT_MAX_ERROR_CHARS}).",
    )
    p_err.add_argument("--no-redact", action="store_true", help="Disable automatic secret redaction.")
    p_err.add_argument("--osc52", action="store_true", help="Force OSC 52 terminal clipboard escape sequence.")
    p_err.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_err.set_defaults(func=cmd_pack_error)

    p_state = subparsers.add_parser("pack-state", help="Copy .bridge/exchange/STATE.md + git status -s to clipboard.")
    p_state.add_argument(
        "--review",
        action="store_true",
        help="Include diff stat and changed-file skeletons for Gemini Web review/revision.",
    )
    p_state.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_ERROR_CHARS,
        help=f"Strict max chars when --review is used (default: {DEFAULT_MAX_ERROR_CHARS}).",
    )
    p_state.add_argument("--no-redact", action="store_true", help="Disable automatic secret redaction.")
    p_state.add_argument("--osc52", action="store_true", help="Force OSC 52 terminal clipboard escape sequence.")
    p_state.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_state.set_defaults(func=cmd_pack_state)

    p_ho = subparsers.add_parser(
        "handoff",
        help="Write or resume compact, redacted .bridge/exchange/HANDOFF_LATEST.md before starting a new chat.",
    )
    p_ho.add_argument("--resume", action="store_true", help="Load existing HANDOFF_LATEST.md to continue in a new chat.")
    p_ho.add_argument("--note", help="Optional locked decision/constraint note to persist for the new chat.")
    p_ho.add_argument("--next", help="Optional immediate next-step instruction for the new chat.")
    p_ho.add_argument("--fresh", action="store_true", help="Clear carried-over Locked Session Notes, Dead Ends, and Non-Goals.")
    p_ho.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_CONTEXT_CHARS,
        help=f"Strict max chars for HANDOFF_LATEST.md (default: {DEFAULT_MAX_CONTEXT_CHARS}).",
    )
    p_ho.add_argument("--print", action="store_true", help="Print handoff markdown to stdout.")
    p_ho.add_argument("--no-redact", action="store_true", help="Disable automatic secret redaction.")
    p_ho.add_argument("--osc52", action="store_true", help="Force OSC 52 terminal clipboard escape sequence.")
    p_ho.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_ho.set_defaults(func=cmd_handoff)

    p_brief = subparsers.add_parser("pull-brief", help="Sync clipboard, --file, or Folder Mode disk edit to .bridge/exchange/EXECUTION_BRIEF.md.")
    p_brief.add_argument("--file", help="Fallback input file path when clipboard is unavailable.")
    p_brief.add_argument("--disk", action="store_true", help="Accept .bridge/exchange/EXECUTION_BRIEF.md already written on disk (Folder Mode).")
    p_brief.add_argument("--raw", action="store_true", help="Skip outer markdown fence unwrapping.")
    p_brief.add_argument("--force", action="store_true", help="Skip heading validation and write anyway.")
    p_brief.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_brief.set_defaults(func=cmd_pull_brief)

    p_fix = subparsers.add_parser("pull-fix", help="Sync clipboard, --file, or Folder Mode disk edit to .bridge/exchange/FIX_BLUEPRINT.md.")
    p_fix.add_argument("--file", help="Fallback input file path when clipboard is unavailable.")
    p_fix.add_argument("--disk", action="store_true", help="Accept .bridge/exchange/FIX_BLUEPRINT.md already written on disk (Folder Mode).")
    p_fix.add_argument("--raw", action="store_true", help="Skip outer markdown fence unwrapping.")
    p_fix.add_argument("--force", action="store_true", help="Skip heading validation and write anyway.")
    p_fix.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_fix.set_defaults(func=cmd_pull_fix)

    p_ver = subparsers.add_parser(
        "verify",
        help="Run Verification Command with mechanical 2-Strike Circuit Breaker and drift check.",
    )
    p_ver.add_argument("--cmd", help="Override command instead of reading from brief/blueprint.")
    p_ver.add_argument(
        "--source",
        choices=("auto", "brief", "fix"),
        default="auto",
        help="Contract file to read Verification Command from (default: auto).",
    )
    p_ver.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_CMD_TIMEOUT,
        help=f"Timeout in seconds (default: {DEFAULT_CMD_TIMEOUT}).",
    )
    p_ver.add_argument(
        "--max-chars",
        type=int,
        default=DEFAULT_MAX_ERROR_CHARS,
        help=f"Max chars for auto-generated ERROR_PACKET.md (default: {DEFAULT_MAX_ERROR_CHARS}).",
    )
    p_ver.add_argument("--no-redact", action="store_true", help="Disable secret redaction on Strike 2.")
    p_ver.add_argument("--osc52", action="store_true", help="Force OSC 52 on Strike 2.")
    p_ver.add_argument("--reset", action="store_true", help="Reset the consecutive strike counter.")
    p_ver.add_argument(
        "--strict-branch",
        action="store_true",
        help="Abort with exit code 3 if current Git branch differs from STATE.md Branch.",
    )
    p_ver.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_ver.set_defaults(func=cmd_verify)

    p_stats = subparsers.add_parser("stats", help="Show local bridge metrics and estimated turns saved.")
    p_stats.add_argument("--json", action="store_true", help="Output metrics as JSON.")
    p_stats.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_stats.set_defaults(func=cmd_stats)

    p_rb = subparsers.add_parser(
        "rollback",
        help="Restore existing target files and STATE.md from the latest pre-brief/pre-fix snapshot.",
    )
    p_rb.add_argument("--list", action="store_true", help="List files captured in the latest snapshot.")
    p_rb.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_rb.set_defaults(func=cmd_rollback)

    p_cl = subparsers.add_parser(
        "checklist",
        help="Create, view, or toggle SDLC roadmap checklists (.bridge/exchange/ROADMAP.md).",
    )
    p_cl.add_argument(
        "--profile",
        choices=("auto", *ROADMAP_PROFILES.keys()),
        help="Roadmap profile (or 'auto' to detect from project files).",
    )
    p_cl.add_argument("--list-profiles", action="store_true", help="List available project profiles.")
    p_cl.add_argument("--status", action="store_true", help="Show phase-by-phase progress summary.")
    p_cl.add_argument("--active", action="store_true", help="Show only the current active phase.")
    p_cl.add_argument("--check", metavar="ID", help="Mark a checklist item done (e.g., P0.1).")
    p_cl.add_argument("--uncheck", metavar="ID", help="Mark a checklist item pending (e.g., P0.1).")
    p_cl.add_argument("--force", action="store_true", help="Overwrite existing ROADMAP.md.")
    p_cl.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_cl.set_defaults(func=cmd_checklist)

    p_skill = subparsers.add_parser(
        "skill", help="Copy or print Gemini Web agy-architect SKILL.md for easy import."
    )
    p_skill.add_argument("--print", action="store_true", help="Print SKILL.md to stdout instead of copying.")
    p_skill.add_argument("--osc52", action="store_true", help="Force OSC 52 clipboard sequence.")
    p_skill.set_defaults(func=cmd_skill)

    p_doc = subparsers.add_parser("doctor", help="Check Python, clipboard, git, and .bridge/ readiness.")
    p_doc.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_doc.set_defaults(func=cmd_doctor)

    p_aud = subparsers.add_parser(
        "audit",
        help="Run zero-dependency static security & hygiene checks (SEC-001..SEC-011).",
    )
    p_aud.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_aud.add_argument("--json", action="store_true", help="Output redacted findings as JSON.")
    p_aud.add_argument(
        "--staged",
        action="store_true",
        help="Scan only Git staged files (ACMR) for fast pre-commit enforcement.",
    )
    p_aud.add_argument(
        "--release",
        action="store_true",
        help="Print GREEN/YELLOW/RED Go-Live Readiness Scorecard (implies --strict).",
    )
    p_aud.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 on MEDIUM findings too (default: CRITICAL/HIGH only).",
    )
    p_aud.add_argument(
        "--write",
        action="store_true",
        help="Write redacted summary to .bridge/exchange/AUDIT_PACKET.md.",
    )
    p_aud.add_argument(
        "--max-findings",
        type=int,
        default=50,
        help="Maximum findings to display (default: 50).",
    )
    p_aud.set_defaults(func=cmd_audit)

    p_hook = subparsers.add_parser(
        "hook",
        help="Install, uninstall, or check the non-destructive Git pre-commit audit hook.",
    )
    p_hook.add_argument("action", choices=("install", "uninstall", "status"), help="Hook action.")
    p_hook.add_argument("--strict", action="store_true", help="Block MEDIUM findings too when installing.")
    p_hook.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_hook.set_defaults(func=cmd_hook)

    p_watch = subparsers.add_parser(
        "watch",
        help="Watch .bridge/exchange/ for new briefs/fixes (notify + auto-pull, or opt-in official CLI).",
    )
    p_watch.add_argument("--target", default=".", help="Target repository directory (default: .)")
    p_watch.add_argument(
        "--exec",
        choices=("none", "agy", "claude", "codex"),
        default="none",
        help="Optional sanctioned CLI executor (default: none = notify + auto-pull + clipboard).",
    )
    p_watch.add_argument("--exec-cmd", help="Optional custom CLI executor command.")
    p_watch.add_argument("--model", help="Optional model name passed to `agy --model` (e.g. fast executor).")
    p_watch.add_argument("--effort", help="Optional reasoning effort passed to `agy --effort`.")
    p_watch.add_argument("--timeout", type=int, default=180, help="Executor timeout in seconds (default: 180).")
    p_watch.add_argument(
        "--max-runs",
        type=int,
        default=3,
        help="Pause after N consecutive runs and ask to stay watch or switch manual (default: 3).",
    )
    p_watch.add_argument("--interval", type=float, default=2.0, help="Poll interval in seconds (default: 2.0).")
    p_watch.add_argument("--debounce", type=float, default=3.0, help="Stability wait in seconds before firing (default: 3.0).")
    p_watch.add_argument(
        "--allow-sensitive",
        action="store_true",
        help="Do not pause on auth/RLS/payment/migration/dependency keywords (not recommended).",
    )
    p_watch.add_argument("--once", action="store_true", help="Process at most one change and exit.")
    p_watch.add_argument("--no-bell", action="store_true", help="Disable terminal bell notification.")
    p_watch.add_argument("--osc52", action="store_true", help="Force OSC 52 clipboard escape sequence.")
    p_watch.set_defaults(func=cmd_watch)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
