"""Read-only, secret-free scanner for installed IDE plugins, skills, and MCP server names (stdlib only)."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

_PLUGIN_STATUS_CACHE: tuple[float, dict[str, str]] | None = None
_PLUGIN_STATUS_CACHE_TTL = 30.0

MAX_TOOLS_MD_LINES = 60
_FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---", re.DOTALL)
_FM_FIELD_RE = re.compile(r"^([A-Za-z0-9_-]+):\s*(.+?)\s*$")
_PLUGIN_LIST_LINE_RE = re.compile(r"^-\s+([A-Za-z0-9._\-]+)\s*\((enabled|disabled)(?:,\s*[^)]*)?\)")

_PROFILE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "web-fullstack": (
        "antislop", "pixel", "frontend", "react", "next", "chrome", "devtools", "ui",
        "api", "backend", "auth", "database", "postgres", "sql", "security", "test", "agy-fast", "rtk",
    ),
    "api-backend": (
        "api", "backend", "auth", "database", "postgres", "sql", "security", "sast", "secrets",
        "threat", "error", "test", "refactor", "review", "agy-fast", "rtk",
    ),
    "cli-script": (
        "debug", "test", "refactor", "review", "error", "git", "security", "agy-fast", "rtk",
    ),
    "mobile-app": (
        "antislop", "layoutmobile", "ui", "human", "frontend", "api", "auth", "security", "test", "agy-fast",
    ),
    "data-ai": (
        "data", "airflow", "dbt", "spark", "sql", "postgres", "colab", "openecon", "database", "pymupdf", "docsqueeze",
    ),
    "landing-static": (
        "antislop", "pixel", "ui", "copywriting", "human", "layoutmobile", "chrome", "devtools", "canva", "hyperframes",
    ),
    "creative-media": (
        "capcut", "canva", "remotion", "remocn", "hyperframes", "vod", "clipper", "youtube",
        "affiliate", "video", "image", "antislop", "humanizer", "voice",
    ),
    "docs-office": (
        "officecli", "docsqueeze", "pymupdf", "canva", "magang", "humanizer", "voice", "antislop-copywriting", "notion",
    ),
    "research-academic": (
        "zotero", "paper", "academic", "econ", "openecon", "research", "notebooklm", "nlm",
        "pymupdf", "docsqueeze", "kuliah", "officecli", "humanizer", "voice", "obsidian",
    ),
    "spreadsheet-ops": (
        "officecli", "docsqueeze", "data", "sql", "openecon", "meal", "notion", "pymupdf",
    ),
    "content-marketing": (
        "canva", "copywriting", "humanizer", "voice", "clipper", "antislop", "notion", "defuddle", "knap",
    ),
    "knowledge-notes": (
        "obsidian", "notion", "kuliah", "notebooklm", "nlm", "defuddle", "knap", "json-canvas",
        "docsqueeze", "pymupdf", "zotero", "humanizer", "voice",
    ),
    "automation-nocode": (
        "automation", "notion", "obsidian", "knap", "defuddle", "api", "security", "secrets", "airflow", "chrome",
    ),
    "writing-publishing": (
        "humanizer", "voice", "copywriting", "officecli", "obsidian", "docsqueeze", "notebooklm", "nlm", "knap",
    ),
    "education-course": (
        "kuliah", "notebooklm", "nlm", "officecli", "canva", "magang", "docsqueeze", "pymupdf", "zotero", "humanizer", "voice",
    ),
}


@dataclass(frozen=True)
class ToolEntry:
    name: str
    kind: str  # "plugin" | "skill" | "mcp" | "workspace_skill" | "cursor_rule"
    status: str  # "enabled" | "disabled" | "installed" | "local" | "mcp"
    summary: str = ""
    skill_count: int = 0


@dataclass
class ToolInventory:
    plugins: list[ToolEntry]
    standalone_skills: list[ToolEntry]
    mcp_servers: list[ToolEntry]
    workspace_skills: list[ToolEntry]

    def counts(self) -> dict[str, int]:
        enabled_plugins = sum(1 for p in self.plugins if p.status == "enabled")
        disabled_plugins = sum(1 for p in self.plugins if p.status == "disabled")
        return {
            "plugins": len(self.plugins),
            "plugins_enabled": enabled_plugins,
            "plugins_disabled": disabled_plugins,
            "skills": len(self.standalone_skills),
            "mcps": len(self.mcp_servers),
            "workspace": len(self.workspace_skills),
        }

    def is_empty(self) -> bool:
        return not (self.plugins or self.standalone_skills or self.mcp_servers or self.workspace_skills)


def _short_summary(raw: str, max_words: int = 6) -> str:
    clean = re.sub(r"\s+", " ", (raw or "").strip().strip('"').strip("'"))
    if not clean:
        return ""
    clean = re.sub(r"`([^`]+)`", r"\1", clean)
    clean = clean.replace("—", "-").replace("–", "-")
    first_clause = re.split(r"[.;:]\s+|\s+-\s+", clean, maxsplit=1)[0]
    words = first_clause.split()
    if len(words) > max_words:
        return " ".join(words[:max_words]) + "..."
    return " ".join(words)


def _parse_skill_frontmatter(skill_md: Path) -> tuple[str, str]:
    """Read ONLY YAML frontmatter name and short description (never reads full body)."""
    try:
        with skill_md.open("r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(2048)
    except OSError:
        return skill_md.parent.name, ""
    m = _FRONTMATTER_RE.match(head)
    if not m:
        return skill_md.parent.name, ""
    name = skill_md.parent.name
    desc = ""
    for line in m.group(1).splitlines():
        fm = _FM_FIELD_RE.match(line.strip())
        if not fm:
            continue
        key, val = fm.group(1).lower(), fm.group(2)
        if key == "name" and val:
            name = val.strip().strip('"').strip("'")
        elif key == "description" and val:
            desc = _short_summary(val, max_words=6)
    return name, desc


def _query_agy_plugin_statuses() -> dict[str, str]:
    """Return plugin -> 'enabled'|'disabled' from `agy plugin list` if available (30s cache)."""
    global _PLUGIN_STATUS_CACHE
    now = time.monotonic()
    if _PLUGIN_STATUS_CACHE is not None and (now - _PLUGIN_STATUS_CACHE[0]) < _PLUGIN_STATUS_CACHE_TTL:
        return dict(_PLUGIN_STATUS_CACHE[1])
    agy_bin = shutil.which("agy")
    if not agy_bin:
        _PLUGIN_STATUS_CACHE = (now, {})
        return {}
    try:
        proc = subprocess.run(
            [agy_bin, "plugin", "list"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=4,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        _PLUGIN_STATUS_CACHE = (now, {})
        return {}
    if proc.returncode != 0:
        _PLUGIN_STATUS_CACHE = (now, {})
        return {}
    statuses: dict[str, str] = {}
    for line in proc.stdout.splitlines():
        m = _PLUGIN_LIST_LINE_RE.match(line.strip())
        if m:
            statuses[m.group(1).strip()] = m.group(2).strip().lower()
    _PLUGIN_STATUS_CACHE = (now, statuses)
    return dict(statuses)


def _scan_skills_dir(skills_dir: Path, kind: str, status: str) -> list[ToolEntry]:
    if not skills_dir.is_dir():
        return []
    entries: list[ToolEntry] = []
    seen: set[str] = set()
    try:
        children = sorted(skills_dir.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return []
    for child in children:
        if not child.is_dir():
            continue
        skill_md = child / "SKILL.md"
        if not skill_md.is_file():
            continue
        name, desc = _parse_skill_frontmatter(skill_md)
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        entries.append(ToolEntry(name=name, kind=kind, status=status, summary=desc))
    return entries


def _scan_mcp_server_names(mcp_config_path: Path) -> list[ToolEntry]:
    """Read ONLY top-level key names inside `mcpServers` (never reads env, args, headers, or URLs)."""
    if not mcp_config_path.is_file():
        return []
    try:
        data = json.loads(mcp_config_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    servers = data.get("mcpServers")
    if not isinstance(servers, dict):
        return []
    out: list[ToolEntry] = []
    for raw_name in sorted(servers.keys(), key=lambda s: str(s).lower()):
        name = str(raw_name).strip()
        if name and re.fullmatch(r"[A-Za-z0-9._\-/]+", name):
            out.append(ToolEntry(name=name, kind="mcp", status="mcp"))
    return out


def _scan_plugins_dir(plugins_dir: Path, statuses: dict[str, str]) -> list[ToolEntry]:
    if not plugins_dir.is_dir():
        return []
    entries: list[ToolEntry] = []
    try:
        children = sorted(plugins_dir.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return []
    for child in children:
        if not child.is_dir():
            continue
        pjson = child / "plugin.json"
        name = child.name
        desc = ""
        if pjson.is_file():
            try:
                meta = json.loads(pjson.read_text(encoding="utf-8", errors="replace"))
                if isinstance(meta, dict):
                    if isinstance(meta.get("name"), str) and meta["name"].strip():
                        name = meta["name"].strip()
                    if isinstance(meta.get("description"), str):
                        desc = _short_summary(meta["description"], max_words=6)
            except (OSError, json.JSONDecodeError, ValueError):
                pass  # agy-audit: ignore - skip unreadable third-party plugin metadata gracefully
        skills_dir = child / "skills"
        skill_count = 0
        if skills_dir.is_dir():
            try:
                skill_count = sum(
                    1 for s in skills_dir.iterdir() if s.is_dir() and (s / "SKILL.md").is_file()
                )
            except OSError:
                skill_count = 0
        status = statuses.get(name) or statuses.get(child.name) or "installed"
        entries.append(
            ToolEntry(name=name, kind="plugin", status=status, summary=desc, skill_count=skill_count)
        )
    return entries


def _scan_cursor_rules(rules_dir: Path) -> list[ToolEntry]:
    if not rules_dir.is_dir():
        return []
    out: list[ToolEntry] = []
    try:
        for child in sorted(rules_dir.iterdir(), key=lambda p: p.name.lower()):
            if child.is_file() and child.suffix.lower() in {".mdc", ".md"}:
                out.append(ToolEntry(name=child.stem, kind="cursor_rule", status="local"))
    except OSError:
        return []
    return out


def scan_installed_tools(
    target: Path,
    *,
    home_dir: Path | None = None,
    check_agy_cli: bool = True,
) -> ToolInventory:
    """Scan installed plugins, skills, and MCP server names without reading secrets or OS usernames."""
    home = home_dir if home_dir is not None else Path.home()
    gemini_cfg = home / ".gemini" / "config"

    statuses = _query_agy_plugin_statuses() if (check_agy_cli and home_dir is None) else {}
    plugins = _scan_plugins_dir(gemini_cfg / "plugins", statuses)
    standalone = _scan_skills_dir(gemini_cfg / "skills", "skill", "installed")
    mcps = _scan_mcp_server_names(gemini_cfg / "mcp_config.json")

    ws_skills: list[ToolEntry] = []
    seen_ws: set[str] = set()
    for rel_dir in (".agents/skills", ".claude/skills"):
        for entry in _scan_skills_dir(target / rel_dir, "workspace_skill", "local"):
            if entry.name.lower() not in seen_ws:
                seen_ws.add(entry.name.lower())
                ws_skills.append(entry)
    for entry in _scan_skills_dir(home / ".claude" / "skills", "skill", "installed"):
        if all(s.name.lower() != entry.name.lower() for s in standalone):
            standalone.append(entry)
    for entry in _scan_cursor_rules(target / ".cursor" / "rules"):
        if entry.name.lower() not in seen_ws:
            seen_ws.add(entry.name.lower())
            ws_skills.append(entry)

    standalone.sort(key=lambda e: e.name.lower())
    ws_skills.sort(key=lambda e: e.name.lower())
    return ToolInventory(
        plugins=plugins,
        standalone_skills=standalone,
        mcp_servers=mcps,
        workspace_skills=ws_skills,
    )


def _format_chunked_names(items: list[str], *, per_line: int = 6, max_lines: int = 12) -> list[str]:
    if not items:
        return []
    lines: list[str] = []
    for i in range(0, len(items), per_line):
        if len(lines) >= max_lines:
            remaining = len(items) - i
            lines.append(f"- ... (+{remaining} more)")
            break
        lines.append("- " + ", ".join(items[i : i + per_line]))
    return lines


def render_available_tools_md(inventory: ToolInventory, *, max_lines: int = MAX_TOOLS_MD_LINES) -> str:
    """Render compact, secret-free `.bridge/exchange/AVAILABLE_TOOLS.md` (<= 60 lines)."""
    c = inventory.counts()
    lines: list[str] = [
        "# AVAILABLE_TOOLS (Names & Status Only - Zero Secrets)",
        "",
        (
            f"> Detected: {c['plugins']} plugins ({c['plugins_enabled']} enabled, "
            f"{c['plugins_disabled']} disabled), {c['skills']} standalone skills, "
            f"{c['mcps']} MCP servers, {c['workspace']} workspace skills."
        ),
        "> Gemini-First rule: pick AGY tools ONLY for local execution/QA/extraction. Generate images, copy, research, seeds, SQL drafts & scripts in Gemini first.",
        "",
    ]

    if inventory.is_empty():
        lines.append("- (no external plugins, standalone skills, or MCP servers detected yet)")
        return "\n".join(lines) + "\n"

    enabled_plugins = [p for p in inventory.plugins if p.status in ("enabled", "installed")]
    disabled_plugins = [p for p in inventory.plugins if p.status == "disabled"]

    if enabled_plugins:
        lines.append("## Active / Installed Plugins")
        for p in enabled_plugins[:16]:
            tag = f"{p.skill_count} skills" if p.skill_count else "plugin"
            status = "" if p.status == "enabled" else f", {p.status}"
            desc = f" - {p.summary}" if p.summary else ""
            lines.append(f"- `{p.name}` ({tag}{status}){desc}")
        if len(enabled_plugins) > 16:
            lines.append(f"- ... (+{len(enabled_plugins) - 16} more plugins)")
        lines.append("")

    if inventory.mcp_servers:
        lines.append("## MCP Servers (Names Only)")
        lines.append("- " + ", ".join(f"`{m.name}`" for m in inventory.mcp_servers[:20]))
        if len(inventory.mcp_servers) > 20:
            lines.append(f"- ... (+{len(inventory.mcp_servers) - 20} more MCP servers)")
        lines.append("")

    if inventory.workspace_skills:
        lines.append("## Workspace-Local Skills / Rules")
        lines.append("- " + ", ".join(f"`{w.name}`" for w in inventory.workspace_skills[:16]))
        lines.append("")

    if inventory.standalone_skills:
        lines.append("## Standalone Skills")
        skill_names = [f"`{s.name}`" for s in inventory.standalone_skills]
        budget = max(2, min(10, max_lines - len(lines) - (len(disabled_plugins[:10]) + 4 if disabled_plugins else 2)))
        lines.extend(_format_chunked_names(skill_names, per_line=6, max_lines=budget))
        lines.append("")

    if disabled_plugins:
        lines.append("## Dormant Plugins (Disabled - Enable or Read SKILL.md Only When Needed)")
        d_labels = [
            f"`{p.name}` ({p.skill_count}s)" if p.skill_count else f"`{p.name}`"
            for p in disabled_plugins
        ]
        lines.extend(_format_chunked_names(d_labels, per_line=6, max_lines=4))
        lines.append("")

    # Enforce strict <= max_lines cap
    if len(lines) > max_lines:
        lines = lines[: max_lines - 1] + ["- ... (trimmed for token budget)"]
    return "\n".join(lines).rstrip() + "\n"


def select_relevant_tools(inventory: ToolInventory, profile: str | None, *, limit: int = 12) -> list[str]:
    """Return top profile-relevant tool labels for compact pack-context injection."""
    if inventory.is_empty():
        return []
    keywords = _PROFILE_KEYWORDS.get((profile or "").strip().lower(), _PROFILE_KEYWORDS["cli-script"])
    scored: list[tuple[int, int, str]] = []

    all_entries = (
        inventory.mcp_servers
        + inventory.plugins
        + inventory.standalone_skills
        + inventory.workspace_skills
    )
    seen: set[str] = set()
    for entry in all_entries:
        key = entry.name.lower()
        if key in seen or key in {"gemini-agy-looper", "agy-workspace-sync", "auto-skill-router", "rtk", "agy-bridge"}:
            continue
        haystack = f"{entry.name} {entry.summary}".lower()
        score = sum(2 if kw in entry.name.lower() else 1 for kw in keywords if kw in haystack)
        if score <= 0:
            continue
        seen.add(key)
        status_note = " (disabled)" if entry.status == "disabled" else (" [MCP]" if entry.kind == "mcp" else "")
        scored.append((-score, 0 if entry.status != "disabled" else 1, f"`{entry.name}`{status_note}"))

    scored.sort()
    return [label for _, _, label in scored[:limit]]
