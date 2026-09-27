"""arbiter: Code Quality & Architecture Grader for AI Software."""

from .analyzers import (
    Analyzer,
    ExceptSwallowAnalyzer,
    FileSizeAnalyzer,
    Finding,
    GoErrDiscardAnalyzer,
    RustUnwrapAnalyzer,
    TsCatchSwallowAnalyzer,
)
from .engine import EvaluationReport, grade_directory
from .hooks import install_hook
from .sarif import report_to_sarif

__version__ = "0.1.0"
__all__ = [
    "grade_directory",
    "EvaluationReport",
    "Analyzer",
    "Finding",
    "ExceptSwallowAnalyzer",
    "FileSizeAnalyzer",
    "TsCatchSwallowAnalyzer",
    "RustUnwrapAnalyzer",
    "GoErrDiscardAnalyzer",
    "report_to_sarif",
    "install_hook",
]
