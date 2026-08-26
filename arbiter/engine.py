"""Core Static Analysis & Grading Engine for arbiter."""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple


@dataclass
class CodeMetric:
    file_path: str
    total_lines: int = 0
    code_lines: int = 0
    comment_lines: int = 0
    complexity: int = 0
    functions_count: int = 0
    classes_count: int = 0
    bare_excepts: int = 0
    untyped_functions: int = 0


@dataclass
class EvaluationReport:
    total_files: int = 0
    total_loc: int = 0
    avg_complexity: float = 0.0
    bare_except_count: int = 0
    type_coverage: float = 0.0
    score: int = 100
    letter_grade: str = "A"
    findings: List[str] = field(default_factory=list)


class CodeAnalyzer(ast.NodeVisitor):
    """AST visitor measuring cyclomatic complexity and safety invariants."""

    def __init__(self) -> None:
        self.complexity = 1
        self.functions_count = 0
        self.classes_count = 0
        self.bare_excepts = 0
        self.untyped_functions = 0

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Any:
        self.functions_count += 1
        if not node.returns or any(arg.annotation is None for arg in node.args.args):
            self.untyped_functions += 1
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Any:
        self.functions_count += 1
        if not node.returns or any(arg.annotation is None for arg in node.args.args):
            self.untyped_functions += 1
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> Any:
        self.classes_count += 1
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> Any:
        self.complexity += 1
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> Any:
        self.complexity += 1
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> Any:
        self.complexity += 1
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> Any:
        self.complexity += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> Any:
        self.complexity += 1
        if node.type is None:
            self.bare_excepts += 1
        self.generic_visit(node)


def analyze_file(file_path: str) -> CodeMetric:
    """Analyze a single Python source file."""
    metric = CodeMetric(file_path=file_path)
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    lines = content.splitlines()
    metric.total_lines = len(lines)
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            metric.comment_lines += 1
        else:
            metric.code_lines += 1

    try:
        tree = ast.parse(content, filename=file_path)
        visitor = CodeAnalyzer()
        visitor.visit(tree)
        metric.complexity = visitor.complexity
        metric.functions_count = visitor.functions_count
        metric.classes_count = visitor.classes_count
        metric.bare_excepts = visitor.bare_excepts
        metric.untyped_functions = visitor.untyped_functions
    except SyntaxError:
        metric.bare_excepts += 1  # Parse failure penalty

    return metric


def grade_directory(directory: str) -> EvaluationReport:
    """Scan directory recursively and produce an A-F letter grade."""
    report = EvaluationReport()
    all_metrics: List[CodeMetric] = []

    for root, _, files in os.walk(directory):
        if any(ignored in root for ignored in [".git", "__pycache__", ".venv", "venv", "node_modules", "dist", "build"]):
            continue
        for file in files:
            if file.endswith(".py"):
                p = os.path.join(root, file)
                all_metrics.append(analyze_file(p))

    report.total_files = len(all_metrics)
    if report.total_files == 0:
        report.score = 100
        report.letter_grade = "A"
        report.findings.append("No Python files found.")
        return report

    report.total_loc = sum(m.code_lines for m in all_metrics)
    total_complexity = sum(m.complexity for m in all_metrics)
    report.avg_complexity = round(total_complexity / report.total_files, 2)
    report.bare_except_count = sum(m.bare_excepts for m in all_metrics)

    total_funcs = sum(m.functions_count for m in all_metrics)
    untyped_funcs = sum(m.untyped_functions for m in all_metrics)
    typed_funcs = total_funcs - untyped_funcs
    report.type_coverage = round((typed_funcs / total_funcs * 100.0), 1) if total_funcs > 0 else 100.0

    # Calculate score
    score = 100
    if report.avg_complexity > 15:
        score -= min(30, int((report.avg_complexity - 15) * 2))
        report.findings.append(f"High cyclomatic complexity: avg {report.avg_complexity} per file (threshold: 15)")
    if report.bare_except_count > 0:
        score -= min(25, report.bare_except_count * 5)
        report.findings.append(f"Found {report.bare_except_count} bare/swallowed exception handlers (anti-pattern)")
    if report.type_coverage < 80.0:
        score -= min(20, int((80.0 - report.type_coverage) * 0.5))
        report.findings.append(f"Low type annotation coverage: {report.type_coverage}% (target >= 80%)")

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
