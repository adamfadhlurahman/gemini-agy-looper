"""Zero-dependency static security & hygiene scanner (Python 3.10+ stdlib only)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import os
from pathlib import Path
import re
import subprocess

from .redactor import find_secret_matches, redact_secrets
from .roadmap import NON_CODING_PROFILES

SEVERITY_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "INFO": 3}

MAX_SCAN_FILE_BYTES = 512 * 1024  # 512 KB cap so scans stay < 1s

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
    "coverage",
    ".turbo",
    ".vercel",
}

LOCKFILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "poetry.lock",
    "uv.lock",
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
}

INLINE_IGNORE_MARKERS = ("agy-audit: ignore", "public-intentionally")

_CLIENT_PREFIX_RE = r"(?:NEXT_PUBLIC|VITE|PUBLIC|REACT_APP|EXPO_PUBLIC)"
_SECRET_NAME_TAIL_RE = r"(?:SECRET|SERVICE_ROLE|PRIVATE_KEY|API_SECRET|JWT_SECRET|DB_PASSWORD|DATABASE_URL)"
_SEC001_ENV_RE = re.compile(
    rf"(?i)^[ \t]*(?:export\s+)?({_CLIENT_PREFIX_RE}_[A-Z0-9_]*{_SECRET_NAME_TAIL_RE}[A-Z0-9_]*)\s*[:=]\s*([^\r\n#]*)"
)
_SEC001_CODE_RE = re.compile(
    rf"\b(?:process\.env\.|import\.meta\.env\.|env\.)?({_CLIENT_PREFIX_RE}_[A-Z0-9_]*{_SECRET_NAME_TAIL_RE}[A-Z0-9_]*)\b"
)
_SB_SECRET_RE = re.compile(r"\bsb_secret_[A-Za-z0-9\-_]{8,}\b")

_ENV_EXAMPLE_NAMES = {".env.example", ".env.sample", ".env.template", ".env.dist"}

_CODE_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".php", ".rb"}
_CONFIG_EXTS = {".py", ".ts", ".js", ".tsx", ".jsx", ".json", ".toml", ".yaml", ".yml"}
_SEC001_EXTS = _CONFIG_EXTS | {".vue", ".svelte"}
_SEC009_CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
_SEC010_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
_SEC011_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".html", ".dart", ".swift", ".kt"}

_IGNORED_RUNTIME_ENV_KEYS = {
    "NODE_ENV", "PATH", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
    "TEMP", "TMP", "PWD", "SHELL", "TERM", "LANG", "LC_ALL", "TZ", "CI",
    "PORT", "HOST", "VERCEL", "VERCEL_ENV", "VERCEL_URL", "NEXT_RUNTIME",
    "DEV", "PROD", "MODE", "SSR", "BASE_URL", "PUBLIC_URL", "COMSPEC",
    "SYSTEMROOT", "PATHEXT", "WINDIR", "USERNAME", "USER", "LOGNAME",
    "HOSTNAME", "COLORTERM", "NO_COLOR", "FORCE_COLOR",
    "SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY", "TMUX", "DISPLAY", "WAYLAND_DISPLAY",
    "PYTHONDONTWRITEBYTECODE", "PYTHONUTF8", "PYTHONUNBUFFERED",
}

_ENV_KEY_DEF_RE = re.compile(r"^[ \t]*(?:export\s+)?([A-Z][A-Z0-9_]{2,})\s*=")
_ENV_REF_JS_RE = re.compile(r"\b(?:process\.env|import\.meta\.env)\.([A-Z][A-Z0-9_]{2,})\b")
_ENV_REF_PY_RE = re.compile(r"""\bos\.(?:getenv|environ\.get|environ)\s*[\(\[]\s*['"]([A-Z][A-Z0-9_]{2,})['"]""")

_JS_EMPTY_CATCH_LINE_RE = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}")
_JS_EMPTY_DOT_CATCH_RE = re.compile(r"\.catch\s*\(\s*(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>\s*\{\s*\}\s*\)")
_PY_EXCEPT_INLINE_PASS_RE = re.compile(r"^\s*except\b[^:#\r\n]*:\s*pass\s*$")
_PY_EXCEPT_HEADER_RE = re.compile(r"^\s*except\b[^:#\r\n]*:\s*$")

_LOCALHOST_URL_RE = re.compile(r"""['"`]https?://(?:localhost|127\.0\.0\.1)(?::\d+)?(?:/[^'"`\s]*)?['"`]""")
_DEV_CONFIG_RE = re.compile(
    r"(?:^|/)(?:vite|next|nuxt|playwright|vitest|jest|cypress|webpack|rollup|astro|svelte|tailwind|postcss)\.config\."
)

_SQL_CREATE_TABLE_RE = re.compile(
    r"(?i)\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_.\"`]+)"
)
_SQL_ENABLE_RLS_RE = re.compile(
    r"(?i)\bALTER\s+TABLE\s+(?:IF\s+EXISTS\s+)?(?:ONLY\s+)?([A-Za-z0-9_.\"`]+)\s+ENABLE\s+ROW\s+LEVEL\s+SECURITY"
)
_SQL_PERMISSIVE_POLICY_RE = re.compile(
    r"(?i)\b(?:USING|WITH\s+CHECK)\s*\(\s*true\s*\)"
)
_SQL_SECURITY_DEFINER_RE = re.compile(r"(?i)\bSECURITY\s+DEFINER\b")
_SQL_CREATE_POLICY_RE = re.compile(r"(?i)\bCREATE\s+POLICY\b")

_SEC004_SERVICE_JWT_RE = re.compile(
    r"(?i)\b[A-Z0-9_]*(?:SERVICE_ROLE|SECRET|ADMIN_KEY|PRIVATE_TOKEN)[A-Z0-9_]*\s*[:=]\s*['\"]?(eyJ[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,})"
)

_SEC005_LINE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bdangerouslySetInnerHTML\b"), "dangerouslySetInnerHTML may enable XSS; sanitize HTML first."),
    (re.compile(r"\.innerHTML\s*=(?!\s*(?:['\"]\s*['\"]|''|\"\"))"), "Direct .innerHTML assignment may enable XSS; use textContent or sanitize."),
    (re.compile(r"(?<![A-Za-z0-9_.$])eval\s*\("), "eval() executes arbitrary code; replace with safe parsing."),
    (re.compile(r"\bnew\s+Function\s*\("), "new Function() executes dynamic code; avoid untrusted input."),
    (re.compile(r"\bpickle\.loads?\s*\("), "pickle.load(s) allows arbitrary code execution on untrusted data."),
    (
        re.compile(r"""(?i)\bf['"][^'"]*\b(?:SELECT|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)\b[^'"]*\{[^'"]+"""),
        "Interpolated SQL string detected; use parameterized queries.",
    ),
    (
        re.compile(r"""(?i)`[^`]*\b(?:SELECT|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)\b[^`]*\$\{[^`]+"""),
        "Template-interpolated SQL query detected; use parameterized queries.",
    ),
)
_SEC005_SHELL_TRUE_RE = re.compile(
    r"\bsubprocess\.(?:run|Popen|call|check_output|check_call)\s*\((?:(?!\n\s*def |\n\s*class ).){0,400}?\bshell\s*=\s*True\b",
    re.DOTALL,
)

_SEC006_DEBUG_RE = re.compile(r"""(?m)^[ \t]*(?:app\.config\[['"]DEBUG['"]\]|DEBUG)\s*=\s*True\b""")
_SEC006_FLASK_RUN_DEBUG_RE = re.compile(r"\b\.run\([^)]*\bdebug\s*=\s*True\b")
_SEC006_CORS_WILDCARD_RE = re.compile(
    r"""(?i)(?:allow_origins\s*=\s*\[\s*['"]\*['"]\s*\]|origin\s*:\s*['"]\*['"]|Access-Control-Allow-Origin['"]?\s*[:=]\s*['"]\*['"])"""
)
_SEC006_CORS_CREDS_RE = re.compile(
    r"""(?i)(?:allow_credentials\s*=\s*True|credentials\s*:\s*true|Access-Control-Allow-Credentials['"]?\s*[:=]\s*['"]?true)"""
)

_DEP_MANIFEST_NAMES = {"package.json", "pyproject.toml"}
_DEP_ADDED_PKG_RE = re.compile(r"""^\+\s*["']?([A-Za-z0-9@._/\-]+)["']?\s*(?:[:=><~^!]|$)""")
_DEP_SKIP_KEYS = {
    "dependencies",
    "devdependencies",
    "peerdependencies",
    "optionaldependencies",
    "scripts",
    "name",
    "version",
    "description",
    "main",
    "type",
    "private",
    "license",
    "engines",
    "requires-python",
    "authors",
    "keywords",
}

_SELF_SCAN_SKIP = {
    "gemini_agy_bridge/redactor.py",
    "gemini_agy_bridge/security.py",
}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    path: str
    line: int
    message: str
    snippet: str = ""


@dataclass
class AuditResult:
    target: str
    findings: list[Finding]
    total_found: int
    truncated: bool
    files_scanned: int
    supabase_detected: bool
    note: str = ""

    def counts(self) -> dict[str, int]:
        out = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "INFO": 0}
        for item in self.findings:
            out[item.severity] = out.get(item.severity, 0) + 1
        return out

    def exit_code(self, strict: bool = False) -> int:
        c = self.counts()
        if c["CRITICAL"] > 0 or c["HIGH"] > 0:
            return 1
        if strict and c["MEDIUM"] > 0:
            return 1
        return 0


def _is_env_file(name: str) -> bool:
    low = name.lower()
    return low == ".env" or low.startswith(".env.")


def _is_env_example(name: str) -> bool:
    return name.lower() in _ENV_EXAMPLE_NAMES


def _is_test_or_doc_path(rel_posix: str) -> bool:
    low = rel_posix.lower()
    parts = low.split("/")
    name = parts[-1]
    if any(p in {"tests", "test", "__tests__", "fixtures", "docs"} for p in parts[:-1]):
        return True
    if name.startswith("test_") or name.endswith(("_test.py", ".test.js", ".test.ts", ".test.tsx", ".spec.js", ".spec.ts", ".spec.tsx")):
        return True
    if ".example" in name or name.endswith(".md"):
        return True
    return False


def _has_inline_ignore(line_text: str) -> bool:
    low = line_text.lower()
    return any(marker in low for marker in INLINE_IGNORE_MARKERS)


def _is_comment_line(line_text: str, ext: str) -> bool:
    stripped = line_text.lstrip()
    if not stripped:
        return True
    if ext in {".py", ".rb", ".sh", ".toml", ".yaml", ".yml"} or _is_env_file(ext):
        return stripped.startswith("#")
    if ext == ".sql":
        return stripped.startswith("--")
    if ext in {".js", ".ts", ".tsx", ".jsx", ".php"}:
        return stripped.startswith(("//", "/*", "*"))
    return False


def _normalize_sql_table(raw: str) -> str:
    cleaned = raw.strip().strip('"`').lower()
    if "." in cleaned:
        cleaned = cleaned.split(".")[-1].strip('"`')
    return cleaned


def _safe_snippet(text: str) -> str:
    redacted, _ = redact_secrets(text.strip())
    if len(redacted) > 96:
        return redacted[:93] + "..."
    return redacted


def _read_text_if_safe(path: Path) -> str | None:
    try:
        st = path.stat()
        if st.st_size > MAX_SCAN_FILE_BYTES:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in raw[:2048]:
        return None
    return raw.decode("utf-8", errors="replace")


def _run_git(target: Path, args: list[str]) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=target,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, ""
    return proc.returncode == 0, proc.stdout.strip()


def _iter_project_files(target: Path) -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = []
    for root, dirs, names in os.walk(target):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        root_path = Path(root)
        for name in sorted(names):
            low_name = name.lower()
            if low_name in LOCKFILES:
                continue
            full = root_path / name
            try:
                rel = full.relative_to(target).as_posix()
            except ValueError:
                continue
            files.append((full, rel))
    return files


def _detect_supabase(target: Path, files: list[tuple[Path, str]], sql_texts: dict[str, str]) -> bool:
    if (target / "supabase").is_dir():
        return True
    for _, rel in files:
        low = rel.lower()
        if low.startswith("supabase/") or "supabase" in low:
            return True
    for text in sql_texts.values():
        low = text.lower()
        if "auth.uid(" in low or "auth.users" in low or "enable row level security" in low:
            return True
    for path, rel in files:
        if path.name.lower() in {"package.json", "pyproject.toml", "requirements.txt"} or _is_env_file(path.name):
            content = _read_text_if_safe(path) or ""
            low = content.lower()
            if "@supabase/" in low or "supabase_url" in low or "supabase-py" in low or "sb_secret_" in low:
                return True
    return False


def _scan_sec001(path: Path, rel: str, text: str, findings: list[Finding]) -> None:
    name = path.name
    ext = path.suffix.lower()
    is_env = _is_env_file(name)
    is_example = _is_env_example(name)
    if not is_env and ext not in _SEC001_EXTS:
        return
    if not is_env and _is_test_or_doc_path(rel):
        return
    if rel in _SELF_SCAN_SKIP:
        return

    lines = text.splitlines()
    for idx, line in enumerate(lines, start=1):
        if _has_inline_ignore(line):
            continue
        if is_env and line.lstrip().startswith("#"):
            continue
        if not is_env and _is_comment_line(line, ext):
            continue

        if is_env:
            m = _SEC001_ENV_RE.match(line)
            if m:
                var_name = m.group(1)
                val = m.group(2).strip().strip("'\"")
                if is_example and (not val or val.startswith(("<", "your_", "xxx", "changeme"))):
                    continue
                findings.append(
                    Finding(
                        "SEC-001",
                        "CRITICAL",
                        rel,
                        idx,
                        f"Client-exposed env var `{var_name}` looks like a secret; move to server-only env.",
                        _safe_snippet(f"{var_name}=[REDACTED]"),
                    )
                )
                continue
        else:
            m_code = _SEC001_CODE_RE.search(line)
            if m_code:
                var_name = m_code.group(1)
                findings.append(
                    Finding(
                        "SEC-001",
                        "CRITICAL",
                        rel,
                        idx,
                        f"Client-exposed env var `{var_name}` referenced in code; move secret server-side.",
                        _safe_snippet(line),
                    )
                )
                continue

        if _SB_SECRET_RE.search(line):
            findings.append(
                Finding(
                    "SEC-001",
                    "CRITICAL",
                    rel,
                    idx,
                    "Supabase secret key (`sb_secret_...`) detected; keep strictly server-side and rotate if exposed.",
                    _safe_snippet(line),
                )
            )


def _get_staged_files(target: Path) -> list[str] | None:
    """Return list of staged relative POSIX paths (ACMR), or None if not a git repo."""
    if not (target / ".git").exists():
        return None
    ok, out = _run_git(target, ["diff", "--cached", "--name-only", "--diff-filter=ACMR"])
    if not ok:
        return None
    return [line.strip().replace("\\", "/") for line in out.splitlines() if line.strip()]


def _scan_sec002(
    target: Path,
    findings: list[Finding],
    *,
    staged_paths: list[str] | None = None,
) -> None:
    if not (target / ".git").exists():
        return
    if staged_paths is not None:
        candidates = staged_paths
    else:
        ok, out = _run_git(target, ["ls-files"])
        if not ok or not out:
            return
        candidates = out.splitlines()
    for line in candidates:
        rel = line.strip().replace("\\", "/")
        name = rel.rsplit("/", 1)[-1]
        if _is_env_file(name) and not _is_env_example(name):
            label = "is staged for commit" if staged_paths is not None else "is tracked by Git"
            findings.append(
                Finding(
                    "SEC-002",
                    "CRITICAL",
                    rel,
                    0,
                    f"Sensitive env file `{rel}` {label}; run `git rm --cached {rel}` and rotate secrets.",
                    "",
                )
            )


def _scan_sec003(sql_texts: dict[str, str], supabase_detected: bool, findings: list[Finding]) -> None:
    if not sql_texts:
        return
    rls_enabled_tables: set[str] = set()
    for text in sql_texts.values():
        for m in _SQL_ENABLE_RLS_RE.finditer(text):
            rls_enabled_tables.add(_normalize_sql_table(m.group(1)))

    for rel, text in sql_texts.items():
        lines = text.splitlines()
        is_migration = "migration" in rel.lower() or "supabase/" in rel.lower()

        # (a) CREATE TABLE without ENABLE ROW LEVEL SECURITY
        for m in _SQL_CREATE_TABLE_RE.finditer(text):
            table = _normalize_sql_table(m.group(1))
            if table in rls_enabled_tables:
                continue
            line_no = text.count("\n", 0, m.start()) + 1
            raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
            if _has_inline_ignore(raw_line):
                continue
            if supabase_detected:
                findings.append(
                    Finding(
                        "SEC-003",
                        "CRITICAL",
                        rel,
                        line_no,
                        f"Table `{table}` created without `ENABLE ROW LEVEL SECURITY` (Supabase/RLS project).",
                        _safe_snippet(raw_line),
                    )
                )
            elif is_migration:
                findings.append(
                    Finding(
                        "SEC-003",
                        "MEDIUM",
                        rel,
                        line_no,
                        f"Migration table `{table}` has no RLS enabled (verify auth/ownership checks in API layer).",
                        _safe_snippet(raw_line),
                    )
                )

        # (b) Permissive CREATE POLICY USING (true) / WITH CHECK (true)
        if _SQL_CREATE_POLICY_RE.search(text):
            for idx, line in enumerate(lines, start=1):
                if _is_comment_line(line, ".sql") or _has_inline_ignore(line):
                    continue
                if _SQL_PERMISSIVE_POLICY_RE.search(line):
                    # Check previous line too in case ignore comment sits above the clause
                    prev_line = lines[idx - 2] if idx >= 2 else ""
                    if _has_inline_ignore(prev_line):
                        continue
                    findings.append(
                        Finding(
                            "SEC-003",
                            "CRITICAL",
                            rel,
                            idx,
                            "Permissive RLS policy (`USING (true)` / `WITH CHECK (true)`); scope to `auth.uid()` or mark `-- public-intentionally`.",
                            _safe_snippet(line),
                        )
                    )

        # (c) SECURITY DEFINER without auth.uid()
        if _SQL_SECURITY_DEFINER_RE.search(text) and "auth.uid(" not in text.lower():
            for m in _SQL_SECURITY_DEFINER_RE.finditer(text):
                line_no = text.count("\n", 0, m.start()) + 1
                raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
                if _has_inline_ignore(raw_line):
                    continue
                findings.append(
                    Finding(
                        "SEC-003",
                        "HIGH" if supabase_detected else "MEDIUM",
                        rel,
                        line_no,
                        "`SECURITY DEFINER` SQL function without `auth.uid()` guard; verify caller authorization.",
                        _safe_snippet(raw_line),
                    )
                )


def _scan_sec004(path: Path, rel: str, text: str, findings: list[Finding]) -> None:
    if rel in _SELF_SCAN_SKIP or _is_env_file(path.name) or _is_test_or_doc_path(rel):
        return
    ext = path.suffix.lower()
    if ext not in (_CODE_EXTS | {".json", ".toml", ".yaml", ".yml", ".ini", ".cfg"}):
        return
    lines = text.splitlines()
    for label, line_no, redacted_line in find_secret_matches(text):
        raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        if _has_inline_ignore(raw_line):
            continue
        findings.append(
            Finding(
                "SEC-004",
                "HIGH",
                rel,
                line_no,
                f"Potential hardcoded secret ({label}); move to environment variable.",
                redacted_line,
            )
        )
    for m in _SEC004_SERVICE_JWT_RE.finditer(text):
        line_no = text.count("\n", 0, m.start()) + 1
        raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        if _has_inline_ignore(raw_line):
            continue
        findings.append(
            Finding(
                "SEC-004",
                "HIGH",
                rel,
                line_no,
                "Potential hardcoded privileged JWT token; move to server environment variable.",
                _safe_snippet(raw_line),
            )
        )


def _scan_sec005(path: Path, rel: str, text: str, findings: list[Finding]) -> None:
    ext = path.suffix.lower()
    if ext not in _CODE_EXTS or rel in _SELF_SCAN_SKIP or _is_test_or_doc_path(rel):
        return
    lines = text.splitlines()
    for idx, line in enumerate(lines, start=1):
        if _is_comment_line(line, ext) or _has_inline_ignore(line):
            continue
        for pattern, message in _SEC005_LINE_PATTERNS:
            if pattern.search(line):
                findings.append(
                    Finding("SEC-005", "HIGH", rel, idx, message, _safe_snippet(line))
                )
    if ext == ".py":
        for m in _SEC005_SHELL_TRUE_RE.finditer(text):
            line_no = text.count("\n", 0, m.start()) + 1
            # Check both call start line and the line containing shell=True for inline ignore
            shell_pos = m.group(0).find("shell")
            shell_line_no = text.count("\n", 0, m.start() + max(0, shell_pos)) + 1
            start_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
            shell_line = lines[shell_line_no - 1] if 0 < shell_line_no <= len(lines) else ""
            if _has_inline_ignore(start_line) or _has_inline_ignore(shell_line):
                continue
            findings.append(
                Finding(
                    "SEC-005",
                    "HIGH",
                    rel,
                    shell_line_no,
                    "subprocess call uses `shell=True`; prefer list args (`shell=False`) or justify with `# agy-audit: ignore`.",
                    _safe_snippet(shell_line),
                )
            )


def _scan_sec006(path: Path, rel: str, text: str, findings: list[Finding]) -> None:
    ext = path.suffix.lower()
    if ext not in _CONFIG_EXTS or rel in _SELF_SCAN_SKIP or _is_test_or_doc_path(rel):
        return
    lines = text.splitlines()
    for idx, line in enumerate(lines, start=1):
        if _is_comment_line(line, ext) or _has_inline_ignore(line):
            continue
        if _SEC006_DEBUG_RE.search(line) or _SEC006_FLASK_RUN_DEBUG_RE.search(line):
            findings.append(
                Finding(
                    "SEC-006",
                    "HIGH",
                    rel,
                    idx,
                    "Hardcoded debug mode enabled; drive DEBUG from a production-safe env var.",
                    _safe_snippet(line),
                )
            )

    if _SEC006_CORS_WILDCARD_RE.search(text) and _SEC006_CORS_CREDS_RE.search(text):
        m = _SEC006_CORS_WILDCARD_RE.search(text)
        line_no = text.count("\n", 0, m.start()) + 1 if m else 1
        raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        if not _has_inline_ignore(raw_line):
            findings.append(
                Finding(
                    "SEC-006",
                    "HIGH",
                    rel,
                    line_no,
                    "Wildcard CORS (`*`) combined with credentials enabled; restrict origins to explicit domains.",
                    _safe_snippet(raw_line),
                )
            )


def _scan_sec007(target: Path, findings: list[Finding]) -> None:
    if not (target / ".git").exists():
        findings.append(
            Finding(
                "SEC-007",
                "MEDIUM",
                ".",
                0,
                "Project is not a Git repository; run `git init` before major builds (rollback keeps 1 snapshot only).",
                "",
            )
        )
    has_env = (target / ".env").is_file() or (target / ".env.local").is_file()
    has_example = any((target / name).is_file() for name in _ENV_EXAMPLE_NAMES)
    if has_env and not has_example:
        findings.append(
            Finding(
                "SEC-007",
                "MEDIUM",
                ".env",
                0,
                "Local `.env` found without `.env.example`; commit a secret-free template for reproducible setup.",
                "",
            )
        )


def _is_test_or_doc_rel(rel: str) -> bool:
    low = rel.replace("\\", "/").lower()
    parts = low.split("/")
    name = parts[-1]
    if any(p in {"tests", "test", "__tests__", "docs", "doc", "examples", "fixtures", "mocks"} for p in parts[:-1]):
        return True
    if any(name.endswith(s) for s in (".test.js", ".test.ts", ".test.tsx", ".test.jsx", ".spec.js", ".spec.ts", ".spec.tsx", ".spec.jsx", ".md")):
        return True
    if name.startswith("test_") and name.endswith(".py"):
        return True
    return False


def _scan_sec009(
    target: Path,
    scanned_texts: list[tuple[Path, str, str]],
    findings: list[Finding],
) -> None:
    """Detect env-var drift between .env / code references and .env.example (key names only)."""
    example_keys: set[str] = set()
    has_example = False
    for name in _ENV_EXAMPLE_NAMES:
        p = target / name
        if p.is_file():
            has_example = True
            txt = _read_text_if_safe(p) or ""
            for line in txt.splitlines():
                m = _ENV_KEY_DEF_RE.match(line)
                if m:
                    example_keys.add(m.group(1))

    local_keys: set[str] = set()
    for name in (".env", ".env.local"):
        p = target / name
        if p.is_file():
            txt = _read_text_if_safe(p) or ""
            for line in txt.splitlines():
                m = _ENV_KEY_DEF_RE.match(line)
                if m and m.group(1) not in _IGNORED_RUNTIME_ENV_KEYS:
                    local_keys.add(m.group(1))

    code_refs: dict[str, str] = {}
    for full, rel, text in scanned_texts:
        if full.suffix.lower() not in _SEC009_CODE_EXTS or _is_test_or_doc_rel(rel):
            continue
        if rel.endswith("gemini_agy_bridge/security.py"):
            continue
        for line in text.splitlines():
            if _has_inline_ignore(line):
                continue
            for regex in (_ENV_REF_JS_RE, _ENV_REF_PY_RE):
                for m in regex.finditer(line):
                    key = m.group(1)
                    if key not in _IGNORED_RUNTIME_ENV_KEYS and key not in code_refs:
                        code_refs[key] = rel

    missing_from_example: list[tuple[str, str]] = []
    for key in sorted(local_keys | set(code_refs.keys())):
        if key not in example_keys:
            src = code_refs.get(key, ".env")
            missing_from_example.append((key, src))

    if not missing_from_example:
        return

    if not has_example:
        code_missing = sorted(k for k in code_refs if k not in example_keys)
        if not code_missing:
            return
        sample = ", ".join(code_missing[:5])
        extra = f" (+{len(code_missing) - 5} more)" if len(code_missing) > 5 else ""
        findings.append(
            Finding(
                "SEC-009",
                "MEDIUM",
                ".env.example",
                0,
                f"Code references env var(s) without `.env.example`: {sample}{extra}. Add them before deploy.",
                "",
            )
        )
        return

    for key, src in missing_from_example[:8]:
        findings.append(
            Finding(
                "SEC-009",
                "MEDIUM",
                src,
                0,
                f"Env var `{key}` is used locally or in code but missing from `.env.example` (deploy drift risk).",
                "",
            )
        )


def _scan_sec010(full: Path, rel: str, text: str, findings: list[Finding]) -> None:
    """Detect silently swallowed errors (empty catch / bare except: pass without explanation)."""
    ext = full.suffix.lower()
    if ext not in _SEC010_EXTS or _is_test_or_doc_rel(rel):
        return
    if rel.endswith("gemini_agy_bridge/security.py"):
        return

    lines = text.splitlines()
    for idx, raw_line in enumerate(lines):
        if _has_inline_ignore(raw_line):
            continue
        stripped = raw_line.strip()
        if stripped.startswith(("#", "//", "/*", "*")):
            continue
        if ext == ".py":
            if _PY_EXCEPT_INLINE_PASS_RE.match(raw_line):
                findings.append(
                    Finding(
                        "SEC-010",
                        "MEDIUM",
                        rel,
                        idx + 1,
                        "Silent failure (`except: pass`) hides runtime errors; log or handle explicitly (or add `# agy-audit: ignore` with reason).",
                        _safe_snippet(raw_line),
                    )
                )
            elif _PY_EXCEPT_HEADER_RE.match(raw_line):
                next_idx = idx + 1
                while next_idx < len(lines) and not lines[next_idx].strip():
                    next_idx += 1
                if next_idx < len(lines) and lines[next_idx].strip() == "pass":
                    findings.append(
                        Finding(
                            "SEC-010",
                            "MEDIUM",
                            rel,
                            idx + 1,
                            "Silent failure (`except` followed by bare `pass`) hides runtime errors; log or explain why.",
                            _safe_snippet(raw_line),
                        )
                    )
        else:
            if _JS_EMPTY_CATCH_LINE_RE.search(raw_line) or _JS_EMPTY_DOT_CATCH_RE.search(raw_line):
                findings.append(
                    Finding(
                        "SEC-010",
                        "MEDIUM",
                        rel,
                        idx + 1,
                        "Silent failure (empty `catch`) hides runtime errors; log or surface an error state (or comment why ignored).",
                        _safe_snippet(raw_line),
                    )
                )
            elif re.search(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*$", raw_line):
                next_idx = idx + 1
                while next_idx < len(lines) and not lines[next_idx].strip():
                    next_idx += 1
                if next_idx < len(lines) and lines[next_idx].strip() == "}":
                    findings.append(
                        Finding(
                            "SEC-010",
                            "MEDIUM",
                            rel,
                            idx + 1,
                            "Silent failure (empty `catch` block) hides runtime errors; log or surface an error state.",
                            _safe_snippet(raw_line),
                        )
                    )


def _scan_sec011(full: Path, rel: str, text: str, findings: list[Finding]) -> None:
    """Detect hardcoded localhost/127.0.0.1 URLs inside production source files."""
    ext = full.suffix.lower()
    if ext not in _SEC011_EXTS or _is_test_or_doc_rel(rel):
        return
    low_rel = rel.replace("\\", "/").lower()
    if _DEV_CONFIG_RE.search(low_rel) or low_rel.endswith("gemini_agy_bridge/security.py"):
        return
    if any(low_rel.endswith(s) for s in (".env", ".env.example", ".env.local", ".env.sample")):
        return
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        if _has_inline_ignore(raw_line):
            continue
        stripped = raw_line.strip()
        if stripped.startswith(("#", "//", "/*", "*", "<!--")):
            continue
        # Ignore safe env-var fallback lines like `process.env.API_URL || "http://localhost:3000"`
        if any(tok in raw_line for tok in ("process.env.", "import.meta.env.", "os.getenv", "os.environ")):
            continue
        if _LOCALHOST_URL_RE.search(raw_line):
            findings.append(
                Finding(
                    "SEC-011",
                    "MEDIUM",
                    rel,
                    idx,
                    "Hardcoded `localhost`/`127.0.0.1` URL may break in production; move to an env var (or add ignore comment if dev-only).",
                    _safe_snippet(raw_line),
                )
            )


def _scan_sec008(target: Path, findings: list[Finding]) -> None:
    if not (target / ".git").exists():
        return
    ok_head, _ = _run_git(target, ["rev-parse", "--verify", "HEAD"])
    diff_args = ["diff", "HEAD", "-U0"] if ok_head else ["diff", "--cached", "-U0"]
    ok, diff_out = _run_git(target, diff_args)
    if not ok or not diff_out:
        return

    current_file = ""
    added_pkgs: dict[str, list[str]] = {}
    for line in diff_out.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            continue
        if not current_file or not line.startswith("+") or line.startswith("+++"):
            continue
        name = current_file.rsplit("/", 1)[-1].lower()
        is_req = name.startswith("requirements") and name.endswith(".txt")
        if not (is_req or name in _DEP_MANIFEST_NAMES):
            continue
        body = line[1:].strip()
        if not body or body.startswith("#") or body.startswith("//"):
            continue
        m = _DEP_ADDED_PKG_RE.match(line)
        if not m:
            continue
        pkg = m.group(1)
        if pkg.lower() in _DEP_SKIP_KEYS or pkg.startswith(("http", "./", "../", "{", "}")):
            continue
        added_pkgs.setdefault(current_file, [])
        if pkg not in added_pkgs[current_file]:
            added_pkgs[current_file].append(pkg)

    for rel, pkgs in added_pkgs.items():
        if not pkgs:
            continue
        preview = ", ".join(pkgs[:6])
        if len(pkgs) > 6:
            preview += f" (+{len(pkgs) - 6} more)"
        findings.append(
            Finding(
                "SEC-008",
                "MEDIUM",
                rel,
                0,
                f"New dependency change detected ({preview}); verify official registry names (anti-slopsquatting).",
                "",
            )
        )


_CREATIVE_MEDIA_EXTS = {
    ".mp4", ".mov", ".mkv", ".webm", ".avi", ".wav", ".mp3", ".m4a", ".aac",
    ".psd", ".ai", ".fig", ".blend", ".prproj", ".aep", ".srt", ".ass",
}
_SHEET_EXTS = {".xlsx", ".xls", ".ods", ".csv", ".tsv"}
_DOCS_OFFICE_EXTS = {".docx", ".doc", ".pdf", ".pptx", ".ppt", ".odt", ".odp"}
_RESEARCH_EXTS = {".bib", ".ris", ".csl", ".sav", ".dta"}
_RESEARCH_DIR_NAMES = {"skripsi", "thesis", "referensi", "references", "kajian", "literature"}
_WRITING_DIR_NAMES = {"chapters", "manuscript", "naskah", "novel"}
_AUTOMATION_DIR_NAMES = {"workflows", "automations", "n8n"}
_AUDIO_NOTE_EXTS = {".m4a", ".mp3", ".wav", ".vtt"}


def _looks_like_n8n_workflow(path: Path) -> bool:
    if path.suffix.lower() != ".json":
        return False
    try:
        if path.stat().st_size > 256 * 1024:
            return False
        text = path.read_text(encoding="utf-8", errors="replace")[:4096]
    except OSError:
        return False
    return '"nodes"' in text and '"connections"' in text and '"typeVersion"' in text


def detect_project_profile_with_confidence(target: Path) -> tuple[str, bool]:
    """Detect closest coding or non-coding profile, plus confidence flag (False if empty/ambiguous)."""
    if (target / "pubspec.yaml").is_file() or (target / "app.json").is_file():
        return "mobile-app", True

    pkg_json = target / "package.json"
    pkg_text = _read_text_if_safe(pkg_json) if pkg_json.is_file() else ""
    pkg_low = (pkg_text or "").lower()
    if any(k in pkg_low for k in ('"expo"', '"react-native"')):
        return "mobile-app", True

    has_next = any((target / f).is_file() for f in ("next.config.js", "next.config.mjs", "next.config.ts"))
    has_web_framework = has_next or any(
        k in pkg_low for k in ('"next"', '"nuxt"', '"svelte"', '"@sveltejs/kit"', '"vite"', '"react"', '"vue"')
    )
    has_backend_marker = any(
        (target / f).is_file() for f in ("prisma/schema.prisma", "drizzle.config.ts", "drizzle.config.js")
    ) or (target / "supabase").is_dir() or (target / "api").is_dir() or (target / "app" / "api").is_dir()
    if has_web_framework and has_backend_marker:
        return "web-fullstack", True
    if has_web_framework:
        return ("web-fullstack" if any(k in pkg_low for k in ('"express"', '"fastify"', '"hono"', '"@supabase/', '"prisma"')) else "landing-static"), True

    pyproject = target / "pyproject.toml"
    py_low = (_read_text_if_safe(pyproject) or "").lower() if pyproject.is_file() else ""
    reqs_low = (_read_text_if_safe(target / "requirements.txt") or "").lower() if (target / "requirements.txt").is_file() else ""
    combined_py = py_low + "\n" + reqs_low
    if any(k in combined_py for k in ("fastapi", "flask", "django", "starlette", "litestar")):
        return "api-backend", True
    if any(k in combined_py for k in ("torch", "tensorflow", "scikit-learn", "pandas", "polars", "jupyter", "langchain")):
        return "data-ai", True
    if "[project.scripts]" in py_low or (target / "setup.py").is_file() or (target / "go.mod").is_file() and (target / "cmd").is_dir():
        return "cli-script", True
    if (target / "go.mod").is_file() or (target / "Cargo.toml").is_file():
        return ("api-backend" if any(k in (_read_text_if_safe(target / "Cargo.toml") or "").lower() for k in ("axum", "actix", "rocket")) else "cli-script"), True
    if (target / "index.html").is_file():
        return "landing-static", True

    # Strong non-coding directory/marker checks
    if (target / ".obsidian").is_dir():
        return "knowledge-notes", True
    if (target / "appsscript.json").is_file():
        return "automation-nocode", True

    has_capcut_marker = False
    has_automation_marker = False
    has_research_marker = False
    has_writing_marker = False
    has_obsidian_marker = False
    media_count = 0
    sheet_count = 0
    docs_count = 0
    md_count = 0
    audio_count = 0
    code_count = 0
    for root, dirs, files in os.walk(target):
        root_low = Path(root).name.lower()
        if root_low in _RESEARCH_DIR_NAMES:
            has_research_marker = True
        if root_low in _WRITING_DIR_NAMES and len(files) >= 2:
            has_writing_marker = True
        if root_low in _AUTOMATION_DIR_NAMES:
            has_automation_marker = True
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and d != ".agents"]
        for fname in files:
            low = fname.lower()
            if low in {"draft_content.json", "draft_meta_info.json"}:
                has_capcut_marker = True
                continue
            if low in {"glossary.md", "story_bible.md"}:
                has_writing_marker = True
            ext = Path(fname).suffix.lower()
            if ext in {".canvas", ".base"}:
                has_obsidian_marker = True
            elif ext in {".gs"} or (ext == ".json" and _looks_like_n8n_workflow(Path(root) / fname)):
                has_automation_marker = True
            elif ext in _RESEARCH_EXTS:
                has_research_marker = True
            elif ext == ".epub":
                has_writing_marker = True
            elif ext in _CREATIVE_MEDIA_EXTS:
                media_count += 1
                if ext in _AUDIO_NOTE_EXTS:
                    audio_count += 1
            elif ext in _SHEET_EXTS:
                sheet_count += 1
            elif ext in _DOCS_OFFICE_EXTS:
                docs_count += 1
            elif ext == ".md":
                md_count += 1
            elif ext in {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".rb", ".php"}:
                code_count += 1
        if (media_count + sheet_count + docs_count + md_count + code_count) >= 200:
            break

    if has_obsidian_marker:
        return "knowledge-notes", True
    if has_capcut_marker:
        return "creative-media", True
    if has_automation_marker and code_count == 0:
        return "automation-nocode", True
    if has_research_marker:
        return "research-academic", True
    if has_writing_marker:
        return "writing-publishing", True
    total_office = docs_count + sheet_count
    if media_count >= 2 and media_count >= total_office:
        return "creative-media", True
    if sheet_count >= 2 and sheet_count > docs_count and sheet_count > media_count:
        return "spreadsheet-ops", True
    if total_office >= 2:
        return "docs-office", True
    if md_count >= 2 and audio_count >= 1:
        return "knowledge-notes", True
    if code_count >= 1:
        return "cli-script", True
    return "cli-script", False


def detect_project_profile(target: Path) -> str:
    """Heuristically detect the closest coding or non-coding roadmap profile for target."""
    profile, _ = detect_project_profile_with_confidence(target)
    return profile


def audit_project(
    target: Path,
    *,
    max_findings: int = 50,
    only_rules: set[str] | None = None,
    staged_only: bool = False,
) -> AuditResult:
    """Run deterministic stdlib security checks against target directory (or staged files only)."""
    resolved = target.resolve()
    staged_paths: list[str] | None = None
    if staged_only:
        staged_paths = _get_staged_files(resolved)
        if staged_paths is None:
            return AuditResult(
                target=str(resolved),
                findings=[],
                total_found=0,
                truncated=False,
                files_scanned=0,
                supabase_detected=False,
                note="Not a Git repository; skipped --staged audit.",
            )
        if not staged_paths:
            return AuditResult(
                target=str(resolved),
                findings=[],
                total_found=0,
                truncated=False,
                files_scanned=0,
                supabase_detected=False,
                note="No staged files to audit.",
            )
        files = []
        for rel in staged_paths:
            parts = rel.split("/")
            if any(p in IGNORED_DIRS for p in parts[:-1]) or parts[-1].lower() in LOCKFILES:
                continue
            full = resolved / rel
            if full.is_file():
                files.append((full, rel))
    else:
        files = _iter_project_files(resolved)

    sql_texts: dict[str, str] = {}
    scanned_texts: list[tuple[Path, str, str]] = []

    for full, rel in files:
        text = _read_text_if_safe(full)
        if text is None:
            continue
        if full.suffix.lower() == ".sql":
            sql_texts[rel] = text
        scanned_texts.append((full, rel, text))

    supabase_detected = _detect_supabase(resolved, files, sql_texts)
    findings: list[Finding] = []

    def _want(rule: str) -> bool:
        return only_rules is None or rule in only_rules

    if _want("SEC-002"):
        _scan_sec002(resolved, findings, staged_paths=staged_paths)
    if not staged_only and _want("SEC-007"):
        _scan_sec007(resolved, findings)
    if _want("SEC-008"):
        _scan_sec008(resolved, findings)
    if _want("SEC-003"):
        _scan_sec003(sql_texts, supabase_detected, findings)
    if not staged_only and _want("SEC-009"):
        _scan_sec009(resolved, scanned_texts, findings)

    for full, rel, text in scanned_texts:
        if _want("SEC-001"):
            _scan_sec001(full, rel, text, findings)
        if _want("SEC-004"):
            _scan_sec004(full, rel, text, findings)
        if _want("SEC-005"):
            _scan_sec005(full, rel, text, findings)
        if _want("SEC-006"):
            _scan_sec006(full, rel, text, findings)
        if _want("SEC-010"):
            _scan_sec010(full, rel, text, findings)
        if _want("SEC-011"):
            _scan_sec011(full, rel, text, findings)

    findings.sort(key=lambda f: (SEVERITY_RANK.get(f.severity, 9), f.rule_id, f.path, f.line))
    total = len(findings)
    limit = max(1, max_findings)
    truncated = total > limit
    return AuditResult(
        target=str(resolved),
        findings=findings[:limit],
        total_found=total,
        truncated=truncated,
        files_scanned=len(scanned_texts),
        supabase_detected=supabase_detected,
    )


def format_audit_text(result: AuditResult) -> str:
    """Format full human-readable CLI output (always redacted)."""
    if result.note:
        return result.note
    counts = result.counts()
    header = (
        f"Security Audit ({result.files_scanned} files scanned"
        f"{', Supabase/RLS mode' if result.supabase_detected else ''}): "
        f"CRITICAL={counts['CRITICAL']} HIGH={counts['HIGH']} MEDIUM={counts['MEDIUM']}"
    )
    if not result.findings:
        return f"{header}\n[OK] No security or hygiene issues detected."

    lines = [header]
    for f in result.findings:
        loc = f"{f.path}:{f.line}" if f.line else f.path
        lines.append(f"[{f.severity}] {f.rule_id} {loc} - {f.message}")
        if f.snippet:
            lines.append(f"    {f.snippet}")
    if result.truncated:
        lines.append(f"... ({result.total_found - len(result.findings)} more finding(s) truncated)")
    return "\n".join(lines)


def format_audit_summary_md(result: AuditResult, max_lines: int = 20) -> str:
    """Format compact Markdown summary (<= max_lines) for REVIEW_PACKET.md."""
    counts = result.counts()
    header = (
        f"Status: CRITICAL={counts['CRITICAL']} | HIGH={counts['HIGH']} | MEDIUM={counts['MEDIUM']} "
        f"({result.files_scanned} files scanned)"
    )
    if not result.findings:
        return f"{header}\n- No automated findings."

    lines = [header]
    room = max(1, max_lines - 2)
    for f in result.findings[:room]:
        loc = f"{f.path}:{f.line}" if f.line else f.path
        lines.append(f"- **[{f.severity}] {f.rule_id}** `{loc}`: {f.message}")
    remaining = result.total_found - min(len(result.findings), room)
    if remaining > 0:
        lines.append(f"- ... +{remaining} more finding(s) (run `agy-looper audit`).")
    return "\n".join(lines)


def format_audit_json(result: AuditResult) -> dict:
    """Return JSON-serializable dict without exposing raw secrets."""
    return {
        "target": result.target,
        "files_scanned": result.files_scanned,
        "supabase_detected": result.supabase_detected,
        "note": result.note,
        "counts": result.counts(),
        "total_found": result.total_found,
        "truncated": result.truncated,
        "findings": [asdict(f) for f in result.findings],
    }
