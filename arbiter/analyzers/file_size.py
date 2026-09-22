"""File-Size Analyzer — LOC-based decomposition debt detection."""

from __future__ import annotations

from pathlib import Path

from .base import Analyzer, Finding

_HIGH_THRESHOLD = 2000
_MEDIUM_THRESHOLD = 1000
_LOW_THRESHOLD = 500
_MAX_FILE_BYTES = 10_485_760


class FileSizeAnalyzer(Analyzer):
    """Flags files exceeding LOC thresholds for decomposition debt."""

    @property
    def name(self) -> str:
        return "file_size"

    def analyze_repo(self, repo_path: Path, exclude_paths: list[str] | None = None) -> list[Finding]:
        skip_dirs = {"__pycache__", ".venv", "venv", ".git", "node_modules", ".tox", "build", "dist", "assets"}
        if exclude_paths:
            skip_dirs.update(exclude_paths)

        findings: list[Finding] = []

        for py_file in repo_path.rglob("*.py"):
            if any(p in skip_dirs for p in py_file.parts):
                continue

            loc = self._count_loc(py_file)
            if loc <= _LOW_THRESHOLD:
                continue

            severity = "HIGH" if loc > _HIGH_THRESHOLD else ("MEDIUM" if loc > _MEDIUM_THRESHOLD else "LOW")
            rel_path = str(py_file.relative_to(repo_path)) if py_file.is_relative_to(repo_path) else str(py_file)
            findings.append(
                Finding(
                    file_path=rel_path,
                    line=1,
                    severity=severity,
                    rule_id="DECOMPOSITION-DEBT",
                    message=f"Large file: {loc} effective LOC exceeding threshold",
                    tool="file_size",
                )
            )

        return findings

    def _count_loc(self, path: Path) -> int:
        try:
            if path.stat().st_size > _MAX_FILE_BYTES:
                return 0
            source = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return 0
        count = 0
        for line in source.splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                count += 1
        return count
