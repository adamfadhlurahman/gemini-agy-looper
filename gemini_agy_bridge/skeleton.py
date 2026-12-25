"""Zero-dependency AST and regex code-skeleton extractor (Python 3.10+ stdlib)."""

from __future__ import annotations

import ast
import os
from pathlib import Path
import re

from .redactor import is_excluded_path

_JS_TS_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
_GO_RUST_SUFFIXES = {".go", ".rs"}

_JS_TS_SIG_RE = re.compile(
    r"^\s*(?:"
    r"import\s+.+|"
    r"export\s+(?:default\s+)?(?:async\s+)?(?:function|class|interface|type|enum|const)\b[^;{]*|"
    r"(?:async\s+)?function\s+[A-Za-z_$][A-Za-z0-9_$]*\s*\([^)]*\)[^{]*|"
    r"class\s+[A-Za-z_$][A-Za-z0-9_$]*[^{]*|"
    r"const\s+[A-Za-z_$][A-Za-z0-9_$]*\s*=\s*(?:async\s*)?\([^)]*\)\s*=>|"
    r"(?:app|router)\.(?:get|post|put|patch|delete|use)\s*\([^)]+"
    r")"
)
_GO_SIG_RE = re.compile(r"^\s*(?:package\s+\w+|func\b[^{]+|type\s+\w+\s+(?:struct|interface)\b)")
_RS_SIG_RE = re.compile(
    r"^\s*(?:(?:pub\s+)?(?:async\s+)?fn\b[^{]+|(?:pub\s+)?(?:struct|enum|trait|mod)\s+\w+|impl\b[^{]+)"
)
_PRISMA_SIG_RE = re.compile(r"^\s*(?:datasource|generator|model|enum|type)\s+\w+")
_SQL_SIG_RE = re.compile(
    r"(?i)^\s*(?:CREATE\s+(?:OR\s+REPLACE\s+)?(?:TABLE|VIEW|INDEX|TYPE|FUNCTION)|ALTER\s+TABLE)\b"
)
_VUE_SVELTE_SIG_RE = re.compile(
    r"^\s*(?:<script\b|<template\b|import\s+.+|export\s+(?:let|const|function|default)\b|"
    r"(?:const|let)\s+\w+\s*=\s*(?:defineProps|defineEmits|ref|reactive|computed)\b|(?:async\s+)?function\s+\w+)"
)
_OOP_SIG_RE = re.compile(
    r"^\s*(?:(?:public|private|protected|internal|static|final|abstract|async)\s+)*(?:class|interface|enum|trait|def|function|fn)\s+\w+"
)


def _format_py_arg(arg: ast.arg) -> str:
    if arg.annotation is None:
        return arg.arg
    return f"{arg.arg}: {ast.unparse(arg.annotation)}"


def _format_py_signature(node: ast.FunctionDef | ast.AsyncFunctionDef, indent: str = "") -> str:
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    params = [_format_py_arg(a) for a in node.args.posonlyargs]
    if node.args.posonlyargs:
        params.append("/")
    params.extend(_format_py_arg(a) for a in node.args.args)
    if node.args.vararg:
        params.append(f"*{_format_py_arg(node.args.vararg)}")
    elif node.args.kwonlyargs:
        params.append("*")
    params.extend(_format_py_arg(a) for a in node.args.kwonlyargs)
    if node.args.kwarg:
        params.append(f"**{_format_py_arg(node.args.kwarg)}")
    ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    doc = ast.get_docstring(node, clean=True)
    doc_line = f"  # {doc.splitlines()[0].strip()[:80]}" if doc else ""
    return f"{indent}{prefix} {node.name}({', '.join(params)}){ret}:{doc_line}"


def _extract_python_skeleton(text: str) -> str | None:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None

    out: list[str] = []
    imports: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    if imports:
        unique_imports = list(dict.fromkeys(imports))
        shown = ", ".join(unique_imports[:10])
        suffix = f" (+{len(unique_imports) - 10} more)" if len(unique_imports) > 10 else ""
        out.append(f"# imports: {shown}{suffix}")

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(_format_py_signature(node))
        elif isinstance(node, ast.ClassDef):
            bases = f"({', '.join(ast.unparse(b) for b in node.bases)})" if node.bases else ""
            doc = ast.get_docstring(node, clean=True)
            doc_line = f"  # {doc.splitlines()[0].strip()[:80]}" if doc else ""
            out.append(f"class {node.name}{bases}:{doc_line}")
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append(_format_py_signature(item, indent="    "))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.isupper():
                    out.append(f"{target.id} = ...")

    return "\n".join(out) if out else None


def _extract_line_signatures(text: str, pattern: re.Pattern[str], max_imports: int = 6) -> str | None:
    lines = text.splitlines()
    imports_kept = 0
    out: list[str] = []
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith(("//", "/*", "*")):
            continue
        if stripped.startswith("import "):
            if imports_kept < max_imports:
                out.append(stripped[:120])
                imports_kept += 1
            continue
        if pattern.match(raw):
            cleaned = stripped.rstrip("{").strip()
            out.append(cleaned[:140])
    return "\n".join(out) if out else None


def extract_skeleton(path: Path, text: str) -> tuple[str, bool]:
    """Return (condensed_text, was_condensed) using stdlib AST/regex signatures.

    Short files (<= 30 lines) are kept intact so nothing useful is stripped.
    """
    lines = text.splitlines()
    if len(lines) <= 30:
        return text, False

    suffix = path.suffix.lower()
    extracted: str | None = None
    if suffix == ".py":
        extracted = _extract_python_skeleton(text)
    elif suffix in _JS_TS_SUFFIXES:
        extracted = _extract_line_signatures(text, _JS_TS_SIG_RE)
    elif suffix == ".go":
        extracted = _extract_line_signatures(text, _GO_SIG_RE)
    elif suffix == ".rs":
        extracted = _extract_line_signatures(text, _RS_SIG_RE)
    elif suffix == ".prisma":
        extracted = _extract_line_signatures(text, _PRISMA_SIG_RE, max_imports=0)
    elif suffix == ".sql":
        extracted = _extract_line_signatures(text, _SQL_SIG_RE, max_imports=0)
    elif suffix in {".vue", ".svelte"}:
        extracted = _extract_line_signatures(text, _VUE_SVELTE_SIG_RE)
    elif suffix in {".java", ".rb", ".php"}:
        extracted = _extract_line_signatures(text, _OOP_SIG_RE)

    if not extracted or len(extracted) >= len(text):
        return text, False
    return extracted, True


_NEIGHBOR_IGNORED_DIRS = {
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
}
_NEIGHBOR_CODE_SUFFIXES = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".vue",
    ".svelte",
    ".go",
    ".rs",
    ".dart",
    ".php",
}
_NEIGHBOR_MAX_BYTES = 256 * 1024

_JS_IMPORT_RE = re.compile(
    r"""(?:\bimport\s+(?:[\s\S]{0,160}?\s+from\s+)?|\bexport\s+[\s\S]{0,80}?\s+from\s+|\brequire\s*\(\s*|\bimport\s*\(\s*)['"]([^'"]+)['"]"""
)
_PHP_IMPORT_RE = re.compile(r"""(?m)^\s*(?:require|include)(?:_once)?\s*\(?\s*['"]([^'"]+)['"]""")
_DART_IMPORT_RE = re.compile(r"""(?m)^\s*(?:import|export|part)\s+['"]([^'"]+)['"]""")
_RS_MOD_RE = re.compile(r"""(?m)^\s*(?:pub\s+)?mod\s+([A-Za-z_][A-Za-z0-9_]*)\s*;""")

_RESOLVE_EXTS = (".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".dart", ".php", ".rs", ".go")


def _try_resolve_candidate(base: Path, root_resolved: Path) -> Path | None:
    """Resolve a module path candidate to an existing non-excluded file inside root."""
    candidates: list[Path] = []
    if base.suffix:
        candidates.append(base)
    else:
        for ext in _RESOLVE_EXTS:
            candidates.append(base.with_suffix(ext))
        for idx_name in ("__init__.py", "index.ts", "index.tsx", "index.js", "index.jsx", "mod.rs"):
            candidates.append(base / idx_name)
    for cand in candidates:
        try:
            res = cand.resolve()
            rel = res.relative_to(root_resolved).as_posix()
        except (OSError, ValueError):
            continue
        if res.is_file() and not is_excluded_path(rel):
            return res
    return None


def _extract_local_imports(path: Path, text: str, root_resolved: Path) -> list[Path]:
    """Extract 1-hop forward local imports from a code file."""
    suffix = path.suffix.lower()
    parent = path.resolve().parent
    found: list[Path] = []
    seen: set[Path] = set()

    def _add(p: Path | None) -> None:
        if p is not None and p not in seen and p != path.resolve():
            seen.add(p)
            found.append(p)

    if suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    rel_mod = Path(*alias.name.split("."))
                    _add(_try_resolve_candidate(root_resolved / rel_mod, root_resolved))
                    _add(_try_resolve_candidate(parent / rel_mod, root_resolved))
            elif isinstance(node, ast.ImportFrom):
                base_dir = parent
                if node.level > 0:
                    for _ in range(node.level - 1):
                        base_dir = base_dir.parent
                    if node.module:
                        rel_mod = Path(*node.module.split("."))
                        _add(_try_resolve_candidate(base_dir / rel_mod, root_resolved))
                        for alias in node.names:
                            if alias.name != "*":
                                _add(_try_resolve_candidate(base_dir / rel_mod / alias.name, root_resolved))
                    else:
                        for alias in node.names:
                            if alias.name != "*":
                                _add(_try_resolve_candidate(base_dir / alias.name, root_resolved))
                elif node.module:
                    rel_mod = Path(*node.module.split("."))
                    _add(_try_resolve_candidate(root_resolved / rel_mod, root_resolved))
                    _add(_try_resolve_candidate(parent / rel_mod, root_resolved))
        return found

    if suffix in _JS_TS_SUFFIXES or suffix in {".vue", ".svelte"}:
        for m in _JS_IMPORT_RE.finditer(text):
            spec = m.group(1).strip()
            if spec.startswith(("./", "../")):
                _add(_try_resolve_candidate(parent / spec, root_resolved))
            elif spec.startswith("@/"):
                sub = spec[2:]
                _add(_try_resolve_candidate(root_resolved / "src" / sub, root_resolved))
                _add(_try_resolve_candidate(root_resolved / sub, root_resolved))
        return found

    if suffix == ".dart":
        for m in _DART_IMPORT_RE.finditer(text):
            spec = m.group(1).strip()
            if not spec.startswith(("dart:", "package:")):
                _add(_try_resolve_candidate(parent / spec, root_resolved))
        return found

    if suffix == ".php":
        for m in _PHP_IMPORT_RE.finditer(text):
            spec = m.group(1).strip()
            _add(_try_resolve_candidate(parent / spec, root_resolved))
        return found

    if suffix == ".rs":
        for m in _RS_MOD_RE.finditer(text):
            mod_name = m.group(1)
            _add(_try_resolve_candidate(parent / mod_name, root_resolved))
        return found

    return found


def resolve_neighborhood(
    root: Path,
    target_files: list[Path],
    max_neighbors: int = 12,
) -> tuple[list[Path], list[Path]]:
    """Resolve 1-hop (forward_imports, reverse_callers) for target_files within root.

    Accurate for Python (AST) and JS/TS/JSX/TSX/Vue/Svelte (relative + @/ alias);
    best-effort relative resolution for Dart, PHP, and Rust. Hard-excludes secrets/data.
    """
    root_resolved = root.resolve()
    target_resolved: set[Path] = set()
    target_stems: set[str] = set()
    for tf in target_files:
        try:
            res = tf.resolve()
            rel = res.relative_to(root_resolved).as_posix()
        except (OSError, ValueError):
            continue
        if res.is_file() and not is_excluded_path(rel):
            target_resolved.add(res)
            stem = res.stem
            if stem and stem not in {"index", "__init__", "mod"}:
                target_stems.add(stem)
            elif res.parent.name:
                target_stems.add(res.parent.name)

    if not target_resolved:
        return [], []

    forward: list[Path] = []
    forward_seen: set[Path] = set()
    for tf in sorted(target_resolved):
        try:
            if tf.stat().st_size > _NEIGHBOR_MAX_BYTES:
                continue
            text = tf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for imp in _extract_local_imports(tf, text, root_resolved):
            if imp not in target_resolved and imp not in forward_seen:
                forward_seen.add(imp)
                forward.append(imp)
                if len(forward) >= max_neighbors:
                    break
        if len(forward) >= max_neighbors:
            break

    reverse: list[Path] = []
    reverse_seen: set[Path] = set()
    rem = max(0, max_neighbors - len(forward))
    if rem > 0 and target_stems:
        stem_alt = "|".join(re.escape(s) for s in sorted(target_stems))
        quick_hint_re = re.compile(rf"\b(?:{stem_alt})\b")
        for walk_root, dirs, names in os.walk(root_resolved):
            dirs[:] = sorted(d for d in dirs if d not in _NEIGHBOR_IGNORED_DIRS)
            wp = Path(walk_root)
            for name in sorted(names):
                cand = wp / name
                if cand.suffix.lower() not in _NEIGHBOR_CODE_SUFFIXES:
                    continue
                try:
                    res = cand.resolve()
                    if res in target_resolved or res in forward_seen or res in reverse_seen:
                        continue
                    rel = res.relative_to(root_resolved).as_posix()
                    if is_excluded_path(rel) or res.stat().st_size > _NEIGHBOR_MAX_BYTES:
                        continue
                    text = res.read_text(encoding="utf-8", errors="replace")
                except (OSError, ValueError):
                    continue
                if not quick_hint_re.search(text):
                    continue
                imports = _extract_local_imports(res, text, root_resolved)
                if any(imp in target_resolved for imp in imports):
                    reverse_seen.add(res)
                    reverse.append(res)
                    if len(reverse) >= rem:
                        return forward, reverse

    return forward, reverse
