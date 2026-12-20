"""Zero-dependency AST and regex code-skeleton extractor (Python 3.10+ stdlib)."""

from __future__ import annotations

import ast
from pathlib import Path
import re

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
