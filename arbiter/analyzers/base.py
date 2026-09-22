"""Base analyzer interface and shared data models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Finding:
    """A single quality finding from any analyzer."""

    file_path: str
    line: int
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    rule_id: str
    message: str
    tool: str  # which analyzer produced this


DEFAULT_EXCLUDE_PATHS = [
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".git",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "vendor",
    "third_party",
    "generated",
    "assets",
]


class Analyzer(ABC):
    """Abstract base for code quality analyzers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique analyzer name."""

    @abstractmethod
    def analyze_repo(self, repo_path: Path, exclude_paths: list[str] | None = None) -> list[Finding]:
        """Analyze an entire repository. Returns list of findings."""

    def is_available(self) -> bool:
        """Check if the underlying tool is installed."""
        return True
