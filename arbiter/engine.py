"""Arbiter Grading & Evaluation Engine."""

from __future__ import annotations

import ast
import os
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

    # Calculate LOC and complexity
    total_loc = 0
    total_complexity = 0
    file_count = 0

    skip_dirs = {"__pycache__", ".venv", "venv", ".git", "node_modules", ".tox", "build", "dist", "assets"}
    for py_file in p.rglob("*.py"):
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

    report.total_files = file_count
    report.total_loc = total_loc
    report.avg_complexity = round(total_complexity / file_count, 2) if file_count > 0 else 1.0
    report.findings = all_findings

    score = 100
    for f in all_findings:
        if f.severity == "CRITICAL":
            score -= 25
        elif f.severity == "HIGH":
            score -= 15
        elif f.severity == "MEDIUM":
            score -= 10
        elif f.severity == "LOW":
            score -= 5

    if report.avg_complexity > 15:
        score -= min(25, int((report.avg_complexity - 15) * 2))

    report.score = max(0, min(100, score))
    if report.score >= 90:
        report.letter_grade = "A"
    elif report.score >= 80:
        report.letter_grade = "B"
    elif report.score >= 70:
        report.letter_grade = "C"
    elif report.score >= 60:
        report.letter_grade = "D"
    else:
        report.letter_grade = "F"

    return report
