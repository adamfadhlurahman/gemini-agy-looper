"""Zero-dependency regex secret, OS-path, and PII redaction for bridge packets."""

from __future__ import annotations

from pathlib import PurePosixPath
import re

_SENSITIVE_FILENAMES = {
    ".env",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
}

_SENSITIVE_EXTENSIONS = (
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
)

_DATA_EXTENSIONS = (
    ".csv",
    ".tsv",
    ".xlsx",
    ".xls",
    ".pdf",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".parquet",
    ".duckdb",
    ".dump",
    ".bak",
    ".sql.gz",
)

_SAFE_WIN_USER_DIRS = {"public", "default", "default user", "all users", "<user>", "redacted"}
_SAFE_POSIX_USER_DIRS = {"shared", "linuxbrew", "<user>", "redacted"}
_SAFE_EMAIL_DOMAINS = (
    "@example.com",
    "@example.org",
    "@example.net",
    "@test.local",
    "@localhost",
    "@users.noreply.github.com",
)


def is_sensitive_path(path_str: str) -> bool:
    """Return True if path matches .env, private keys, or credential files."""
    normalized = path_str.replace("\\", "/").strip()
    if not normalized:
        return False
    name = PurePosixPath(normalized).name.lower()
    if name in _SENSITIVE_FILENAMES or name.startswith(".env."):
        return True
    if name.endswith(_SENSITIVE_EXTENSIONS):
        return True
    if "credentials" in normalized.lower():
        return True
    if name.startswith(("id_rsa.", "id_ed25519.")):
        return True
    return False


def is_data_path(path_str: str) -> bool:
    """Return True if path matches local data/document/database file extensions."""
    normalized = path_str.replace("\\", "/").strip()
    if not normalized:
        return False
    name = PurePosixPath(normalized).name.lower()
    return name.endswith(_DATA_EXTENSIONS)


def is_excluded_path(path_str: str) -> bool:
    """Return True if path should be excluded from packets (secrets or local data files)."""
    return is_sensitive_path(path_str) or is_data_path(path_str)


_PLACEHOLDER_VALUES = {
    "...",
    "xxx",
    "changeme",
    "your_api_key",
    "your-api-key",
    "redacted",
    "[redacted]",
    "none",
    "null",
    "true",
    "false",
}

_DIRECT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
        "[REDACTED:PRIVATE_KEY]",
    ),
    (re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b"), "[REDACTED:GOOGLE_API_KEY]"),
    (
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
        "[REDACTED:GITHUB_TOKEN]",
    ),
    (
        re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9\-_]{20,}\b"),
        "[REDACTED:API_KEY]",
    ),
    (re.compile(r"\bsb_secret_[A-Za-z0-9\-_]{16,}\b"), "[REDACTED:SUPABASE_SECRET]"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "[REDACTED:AWS_KEY]"),
)

_AUTH_HEADER_RE = re.compile(
    r"(?i)(\bAuthorization\s*[:=]\s*(?:Bearer|Basic)\s+)([^\s\"'`]+)"
)
_BEARER_RE = re.compile(r"\b(Bearer\s+)[A-Za-z0-9\-._~+/]{16,}=*")
_URI_CRED_RE = re.compile(r"([a-zA-Z][a-zA-Z0-9+.-]*://[^:\s/@]+:)([^@\s/]+)(@)")
_ENV_ASSIGN_RE = re.compile(
    r"(?im)^([ \t]*(?:export\s+)?[A-Z0-9_]*(?:API_KEY|SERVER_KEY|ACCESS_KEY|SIGNING_KEY|ENCRYPTION_KEY|SECRET|TOKEN|PASSWORD|PASSWD|PRIVATE_KEY|CLIENT_SECRET|AUTH_KEY)[A-Z0-9_]*\s*[:=]\s*)(['\"]?)([^\s'\"#]+)\2"
)

# OS local home directory paths containing usernames
_WIN_PATH_BS_RE = re.compile(r"([A-Za-z]:\\Users\\)([^\\/\s\"':<>|*?\r\n]+)", re.IGNORECASE)
_WIN_PATH_FS_RE = re.compile(r"([A-Za-z]:/Users/)([^\\/\s\"':<>|*?\r\n]+)", re.IGNORECASE)
_POSIX_PATH_RE = re.compile(r"(?<![A-Za-z0-9])(/(?:Users|home)/)([^\\/\s\"':<>|*?\r\n]+)")

# Basic PII patterns with conservative false-positive guards
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_ID_PHONE_RE = re.compile(
    r"(?<!\w)(?:(?:\+62|62)[\s\-]?8[1-9][0-9]{1,3}[\s\-]?[0-9]{3,4}[\s\-]?[0-9]{2,5}"
    r"|08[1-9][0-9]{1,3}[\s\-]?[0-9]{3,4}[\s\-]?[0-9]{2,5})(?!\w)"
)
_INTL_PHONE_RE = re.compile(
    r"(?<!\w)\+[1-9][0-9]{0,2}[\s\-](?:\([0-9]{2,4}\)[\s\-]?|[0-9]{2,4}[\s\-])[0-9]{3,4}[\s\-][0-9]{3,4}(?!\w)"
)
_GROUPED_CARD_RE = re.compile(r"(?<![A-Za-z0-9_\-.])\d{4}[\s\-]\d{4}[\s\-]\d{4}[\s\-]\d{4}(?![A-Za-z0-9_\-.])")
_LONG_ID_RE = re.compile(r"(?<![A-Za-z0-9_\-.])(\d{13,19})(?![A-Za-z0-9_\-.])")


def redact_secrets(text: str) -> tuple[str, int]:
    """Redact API keys, tokens, private keys, secret assignments, OS user paths, and basic PII.

    Returns (redacted_text, number_of_redactions).
    """
    if not text:
        return text, 0

    count = 0
    out = text

    for pattern, replacement in _DIRECT_PATTERNS:
        out, n = pattern.subn(replacement, out)
        count += n

    out, n = _AUTH_HEADER_RE.subn(r"\1[REDACTED]", out)
    count += n

    out, n = _BEARER_RE.subn(r"\1[REDACTED]", out)
    count += n

    def _replace_uri(match: re.Match[str]) -> str:
        nonlocal count
        password = match.group(2)
        if password.lower() in _PLACEHOLDER_VALUES or password.startswith("<"):
            return match.group(0)
        count += 1
        return f"{match.group(1)}[REDACTED]{match.group(3)}"

    out = _URI_CRED_RE.sub(_replace_uri, out)

    def _replace_env(match: re.Match[str]) -> str:
        nonlocal count
        val = match.group(3)
        if (
            val.lower() in _PLACEHOLDER_VALUES
            or val.startswith("<")
            or val.startswith("${")
            or val.startswith("$")
            or "[REDACTED" in val
        ):
            return match.group(0)
        count += 1
        return f"{match.group(1)}{match.group(2)}[REDACTED]{match.group(2)}"

    out = _ENV_ASSIGN_RE.sub(_replace_env, out)

    def _mask_user_path(safe_names: set[str]):
        def _repl(match: re.Match[str]) -> str:
            nonlocal count
            username = match.group(2)
            if username.lower() in safe_names or username.startswith("<"):
                return match.group(0)
            count += 1
            return f"{match.group(1)}<USER>"

        return _repl

    out = _WIN_PATH_BS_RE.sub(_mask_user_path(_SAFE_WIN_USER_DIRS), out)
    out = _WIN_PATH_FS_RE.sub(_mask_user_path(_SAFE_WIN_USER_DIRS), out)
    out = _POSIX_PATH_RE.sub(_mask_user_path(_SAFE_POSIX_USER_DIRS), out)

    def _replace_email(match: re.Match[str]) -> str:
        nonlocal count
        addr = match.group(0)
        lowered = addr.lower()
        if lowered.endswith(_SAFE_EMAIL_DOMAINS):
            return addr
        count += 1
        return "[REDACTED:EMAIL]"

    out = _EMAIL_RE.sub(_replace_email, out)

    out, n = _ID_PHONE_RE.subn("[REDACTED:PHONE]", out)
    count += n
    out, n = _INTL_PHONE_RE.subn("[REDACTED:PHONE]", out)
    count += n
    out, n = _GROUPED_CARD_RE.subn("[REDACTED:ID]", out)
    count += n

    def _replace_long_id(match: re.Match[str]) -> str:
        nonlocal count
        digits = match.group(1)
        # Avoid redacting typical 13-digit Unix millisecond timestamps (2017-2036)
        if len(digits) == 13:
            ts = int(digits)
            if 1_500_000_000_000 <= ts <= 2_100_000_000_000:
                return digits
        count += 1
        return "[REDACTED:ID]"

    out = _LONG_ID_RE.sub(_replace_long_id, out)
    return out, count


def find_secret_matches(text: str) -> list[tuple[str, int, str]]:
    """Find potential hardcoded secrets without returning raw secret values.

    Reuses the same patterns as ``redact_secrets`` as the single source of truth.
    Returns list of (label, 1_based_line, redacted_snippet).
    """
    if not text:
        return []

    findings: list[tuple[str, int, str]] = []
    seen: set[tuple[str, int]] = set()
    lines = text.splitlines()

    def _add(label: str, line_no: int, raw_line: str) -> None:
        key = (label, line_no)
        if key in seen:
            return
        seen.add(key)
        safe_line, _ = redact_secrets(raw_line.strip())
        if len(safe_line) > 100:
            safe_line = safe_line[:97] + "..."
        findings.append((label, line_no, safe_line))

    for pattern, label in _DIRECT_PATTERNS:
        tag = label.strip("[]")
        for match in pattern.finditer(text):
            line_no = text.count("\n", 0, match.start()) + 1
            raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
            _add(tag, line_no, raw_line)

    for match in _AUTH_HEADER_RE.finditer(text):
        val = match.group(2)
        if val.lower() in _PLACEHOLDER_VALUES or val.startswith(("<", "$", "[REDACTED")):
            continue
        line_no = text.count("\n", 0, match.start()) + 1
        raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        _add("REDACTED:AUTH_HEADER", line_no, raw_line)

    for match in _ENV_ASSIGN_RE.finditer(text):
        quote = match.group(2)
        val = match.group(3)
        if (
            val.lower() in _PLACEHOLDER_VALUES
            or val.startswith(("<", "${", "$", "[REDACTED", "os.", "process.", "env.", "getenv"))
            or len(val) < 8
        ):
            continue
        # Skip obvious code expressions (list comprehensions, calls, indexing) when unquoted
        if not quote and (
            val.startswith(("[", "{", "(", "f\"", "f'"))
            or any(ch in val for ch in ("(", ")", "[", "]", "{", "}", ","))
        ):
            continue
        # Skip short punctuation-only quoted values
        if quote and not any(ch.isalnum() for ch in val):
            continue
        line_no = text.count("\n", 0, match.start()) + 1
        raw_line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
        _add("REDACTED:SECRET_ASSIGNMENT", line_no, raw_line)

    return findings


_DIFF_HEADER_RE = re.compile(r'^diff --git (?:"a/(.+?)"|a/(\S+)) (?:"b/(.+?)"|b/(\S+))$')


def filter_sensitive_diff(diff_text: str) -> tuple[str, int]:
    """Omit diff hunks touching sensitive or local data paths (.env, *.key, *.csv, *.db, etc.)."""
    if not diff_text or not diff_text.startswith("diff --git "):
        if "diff --git " not in diff_text:
            return diff_text, 0

    lines = diff_text.splitlines(keepends=True)
    kept_chunks: list[str] = []
    cur_lines: list[str] = []
    cur_sensitive = False
    cur_header = ""
    omitted_count = 0

    def _flush() -> None:
        nonlocal omitted_count
        if not cur_lines:
            return
        if cur_sensitive:
            omitted_count += 1
            kept_chunks.append(f"{cur_header.rstrip()}\n[OMITTED: sensitive file diff]\n")
        else:
            kept_chunks.append("".join(cur_lines))

    for line in lines:
        if line.startswith("diff --git "):
            _flush()
            cur_lines = [line]
            cur_header = line
            m = _DIFF_HEADER_RE.match(line.rstrip("\r\n"))
            if m:
                path_a = m.group(1) or m.group(2) or ""
                path_b = m.group(3) or m.group(4) or ""
                cur_sensitive = is_excluded_path(path_a) or is_excluded_path(path_b)
            else:
                cur_sensitive = False
        else:
            cur_lines.append(line)

    _flush()
    return "".join(kept_chunks).rstrip(), omitted_count
