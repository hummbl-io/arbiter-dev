"""Except-Swallow Analyzer — AST-based detection of swallowed exceptions."""

from __future__ import annotations

import ast
from pathlib import Path

from .base import Analyzer, Finding

_MAX_FILE_BYTES = 1_048_576


class ExceptSwallowAnalyzer(Analyzer):
    """Detects broad exception catches that silently swallow errors."""

    @property
    def name(self) -> str:
        return "except_swallow"

    def analyze_repo(self, repo_path: Path, exclude_paths: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        skip_dirs = {"__pycache__", ".venv", "venv", ".git", "node_modules", ".tox", "build", "dist", "assets"}
        if exclude_paths:
            skip_dirs.update(exclude_paths)

        for py_file in repo_path.rglob("*.py"):
            if any(p in skip_dirs for p in py_file.parts):
                continue
            findings.extend(self._analyze_file(py_file, repo_path))

        return findings

    def _analyze_file(self, py_file: Path, repo_path: Path) -> list[Finding]:
        try:
            if py_file.stat().st_size > _MAX_FILE_BYTES:
                return []
            source = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source)
        except (SyntaxError, ValueError, OSError):
            return []

        rel_path = str(py_file.relative_to(repo_path)) if py_file.is_relative_to(repo_path) else str(py_file)
        findings: list[Finding] = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            if not self._is_broad_catch(node):
                continue
            if self._is_silent_body(node):
                severity = "HIGH" if isinstance(node.type, ast.Name) and node.type.id == "BaseException" else "MEDIUM"
                findings.append(
                    Finding(
                        file_path=rel_path,
                        line=node.lineno,
                        severity=severity,
                        rule_id="SWALLOW-EXCEPT",
                        message="Broad exception catch silently swallowing error (anti-pattern)",
                        tool="except_swallow",
                    )
                )

        return findings

    def _is_broad_catch(self, node: ast.ExceptHandler) -> bool:
        if node.type is None:
            return True
        if isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException"):
            return True
        if isinstance(node.type, ast.Tuple):
            for elt in node.type.elts:
                if isinstance(elt, ast.Name) and elt.id in ("Exception", "BaseException"):
                    return True
        return False

    def _is_silent_body(self, node: ast.ExceptHandler) -> bool:
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            body = body[1:]
        if not body:
            return True
        if len(body) == 1:
            stmt = body[0]
            if isinstance(stmt, (ast.Pass, ast.Continue)):
                return True
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is ...:
                return True
        return False
