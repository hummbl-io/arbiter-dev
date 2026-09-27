"""Regex-based multi-language pattern analyzers.

Tree-sitter is the upstream-recommended parsing path but requires a compiled
grammar dependency — this repo is stdlib-only, so these analyzers are
deliberately line-oriented heuristics. They trade precision for zero
dependencies: patterns are conservative (biased to flag suspicious structure,
not to prove it), and each rule_id names the heuristic so downstream tooling
can filter false positives.
"""

from __future__ import annotations

import re
from pathlib import Path

from .base import Analyzer, Finding

_MAX_FILE_BYTES = 1_048_576
_SKIP_DIRS = {
    "__pycache__",
    ".venv",
    "venv",
    ".git",
    "node_modules",
    ".tox",
    "build",
    "dist",
    "assets",
    "target",
    "vendor",
}


def _iter_files(repo_path: Path, suffixes: tuple[str, ...], exclude_paths: list[str] | None) -> list[Path]:
    skip = _SKIP_DIRS | set(exclude_paths or [])
    out = []
    for suffix in suffixes:
        for f in repo_path.rglob(f"*{suffix}"):
            if not any(p in skip for p in f.parts):
                out.append(f)
    return out


def _read(path: Path) -> str | None:
    try:
        if path.stat().st_size > _MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None


def _rel(path: Path, repo_path: Path) -> str:
    return str(path.relative_to(repo_path)) if path.is_relative_to(repo_path) else str(path)


class TsCatchSwallowAnalyzer(Analyzer):
    """TypeScript/TSX: catch blocks with empty or comment-only bodies.

    Heuristic: matches `catch (...) { ... }` bodies; a body that strips to
    nothing after removing comments and `return null|undefined` is a silent
    swallow. Multi-line bodies are scanned line-wise until the closing brace
    depth returns to zero.
    """

    _CATCH_RE = re.compile(r"\bcatch\s*(\([^)]*\))?\s*{")

    @property
    def name(self) -> str:
        return "ts_catch_swallow"

    def analyze_repo(self, repo_path: Path, exclude_paths: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        for f in _iter_files(repo_path, (".ts", ".tsx"), exclude_paths):
            src = _read(f)
            if src is None:
                continue
            rel = _rel(f, repo_path)
            for m in self._CATCH_RE.finditer(src):
                body = self._catch_body(src, m.end())
                if body is not None and self._is_silent(body):
                    findings.append(
                        Finding(
                            file_path=rel,
                            line=src.count("\n", 0, m.start()) + 1,
                            severity="MEDIUM",
                            rule_id="TS-SWALLOW-CATCH",
                            message="catch block silently swallows error (regex heuristic)",
                            tool=self.name,
                        )
                    )
        return findings

    def _catch_body(self, src: str, start: int) -> str | None:
        """Extract the brace-balanced body starting after `catch {`."""
        depth, i = 1, start
        while i < len(src) and depth:
            if src[i] == "{":
                depth += 1
            elif src[i] == "}":
                depth -= 1
            i += 1
        return src[start : i - 1] if depth == 0 else None

    def _is_silent(self, body: str) -> bool:
        stripped = re.sub(r"//[^\n]*|/\*.*?\*/", "", body, flags=re.S)
        stripped = re.sub(r"\breturn\s+(null|undefined)\s*;?", "", stripped)
        return not stripped.strip()


class RustUnwrapAnalyzer(Analyzer):
    """Rust: `.unwrap()`/`.expect()` outside test code — panic-path flag.

    Heuristic: skips lines inside `#[cfg(test)]`/`#[test]` attributed items
    (tracked by a coarse test-region state), `//` comments, and `unwrap_or*`
    combinators which are the safe alternative.
    """

    _UNWRAP_RE = re.compile(r"\.(unwrap|expect)\s*\(")
    _TEST_ATTR = re.compile(r"#\[(cfg\(test\)|test)\]")

    @property
    def name(self) -> str:
        return "rust_unwrap"

    def analyze_repo(self, repo_path: Path, exclude_paths: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        for f in _iter_files(repo_path, (".rs",), exclude_paths):
            src = _read(f)
            if src is None:
                continue
            rel = _rel(f, repo_path)
            in_test = False
            brace_depth_at_test_start = 0
            depth = 0
            for lineno, line in enumerate(src.splitlines(), 1):
                code = line.split("//", 1)[0]
                if self._TEST_ATTR.search(code):
                    in_test = True
                    brace_depth_at_test_start = depth
                depth += code.count("{") - code.count("}")
                if in_test and depth <= brace_depth_at_test_start and "}" in code:
                    in_test = False
                if in_test:
                    continue
                for m in self._UNWRAP_RE.finditer(code):
                    findings.append(
                        Finding(
                            file_path=rel,
                            line=lineno,
                            severity="LOW",
                            rule_id="RS-UNWRAP-PANIC",
                            message=f".{m.group(1)}() outside test code panics on error (regex heuristic)",
                            tool=self.name,
                        )
                    )
        return findings


class GoErrDiscardAnalyzer(Analyzer):
    """Go: error-return values assigned to blank identifier `_`.

    Heuristic: flags `_ = f(...)` discards and `x, _ := f()` where the
    discarded slot follows Go's error-last convention. Cannot see signatures,
    so every blank discard of a call result is flagged LOW.
    """

    _DISCARD_RE = re.compile(r"(?:^|[,\s])_\s*(?::=|=)\s*[\w.]+\(")
    _TUPLE_RE = re.compile(r"[\w.]+\s*,\s*_\s*:=\s*[\w.]+\(")

    @property
    def name(self) -> str:
        return "go_err_discard"

    def analyze_repo(self, repo_path: Path, exclude_paths: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        for f in _iter_files(repo_path, (".go",), exclude_paths):
            src = _read(f)
            if src is None:
                continue
            rel = _rel(f, repo_path)
            for lineno, line in enumerate(src.splitlines(), 1):
                code = line.split("//", 1)[0]
                if self._DISCARD_RE.search(code) or self._TUPLE_RE.search(code):
                    findings.append(
                        Finding(
                            file_path=rel,
                            line=lineno,
                            severity="LOW",
                            rule_id="GO-ERR-DISCARD",
                            message="call result assigned to blank identifier; error may be ignored (regex heuristic)",
                            tool=self.name,
                        )
                    )
        return findings
