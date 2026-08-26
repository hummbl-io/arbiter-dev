"""arbiter: Code Quality & Architecture Grader for AI Software."""

from .engine import grade_directory, EvaluationReport
from .analyzers import Analyzer, Finding, ExceptSwallowAnalyzer, FileSizeAnalyzer

__version__ = "0.1.0"
__all__ = ["grade_directory", "EvaluationReport", "Analyzer", "Finding", "ExceptSwallowAnalyzer", "FileSizeAnalyzer"]
