"""Arbiter Grading & Evaluation Engine."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

from .analyzers import (
    Analyzer,
    ExceptSwallowAnalyzer,
    FileSizeAnalyzer,
    Finding,
    GoErrDiscardAnalyzer,
    RustUnwrapAnalyzer,
    TsCatchSwallowAnalyzer,
)


@dataclass
class EvaluationReport:
    target_path: str
    total_files: int = 0
    total_loc: int = 0
    avg_complexity: float = 0.0
    findings: list[Finding] = field(default_factory=list)
    score: int = 100
    letter_grade: str = "A"


def _collect_metrics(root: Path) -> tuple[int, int, int]:
    """Walk *.py files under root; return (file_count, total_loc, total_complexity)."""
    skip_dirs = {"__pycache__", ".venv", "venv", ".git", "node_modules", ".tox", "build", "dist", "assets"}
    file_count = 0
    total_loc = 0
    total_complexity = 0
    for py_file in root.rglob("*.py"):
        if any(part in skip_dirs for part in py_file.parts):
            continue
        file_count += 1
        try:
            source = py_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, (ast.If, ast.For, ast.While, ast.AsyncFor, ast.ExceptHandler)):
                    total_complexity += 1
            for line in source.splitlines():
                if line.strip() and not line.strip().startswith("#"):
                    total_loc += 1
        except (SyntaxError, OSError, UnicodeDecodeError):
            pass
    return file_count, total_loc, total_complexity


_SEVERITY_DEDUCTIONS = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 10, "LOW": 5}


def _compute_score(findings: list[Finding], avg_complexity: float) -> int:
    score = 100
    for f in findings:
        score -= _SEVERITY_DEDUCTIONS.get(f.severity, 0)
    if avg_complexity > 15:
        score -= min(25, int((avg_complexity - 15) * 2))
    return max(0, min(100, score))


def _letter_grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def grade_directory(directory: str | Path) -> EvaluationReport:
    """Run full suite of static analyzers and produce letter grade."""
    p = Path(directory)
    report = EvaluationReport(target_path=str(p))

    analyzers: list[Analyzer] = [
        ExceptSwallowAnalyzer(),
        FileSizeAnalyzer(),
        TsCatchSwallowAnalyzer(),
        RustUnwrapAnalyzer(),
        GoErrDiscardAnalyzer(),
    ]

    all_findings: list[Finding] = []
    for a in analyzers:
        all_findings.extend(a.analyze_repo(p))

    file_count, total_loc, total_complexity = _collect_metrics(p)

    report.total_files = file_count
    report.total_loc = total_loc
    report.avg_complexity = round(total_complexity / file_count, 2) if file_count > 0 else 1.0
    report.findings = all_findings

    report.score = _compute_score(all_findings, report.avg_complexity)
    report.letter_grade = _letter_grade(report.score)

    return report
