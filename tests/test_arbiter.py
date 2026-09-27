"""Tests for Arbiter analyzers and grading engine."""

from pathlib import Path

from arbiter.analyzers import ExceptSwallowAnalyzer, FileSizeAnalyzer
from arbiter.engine import grade_directory


def test_except_swallow_analyzer(tmp_path: Path):
    bad_file = tmp_path / "swallow.py"
    bad_file.write_text("""def foo():
    try:
        x = 1
    except Exception:
        pass
""")
    analyzer = ExceptSwallowAnalyzer()
    findings = analyzer.analyze_repo(tmp_path)
    assert len(findings) == 1
    assert findings[0].rule_id == "SWALLOW-EXCEPT"


def test_grade_directory_clean(tmp_path: Path):
    clean_file = tmp_path / "clean.py"
    clean_file.write_text("""def add(a: int, b: int) -> int:
    return a + b
""")
    report = grade_directory(tmp_path)
    assert report.letter_grade == "A"
    assert report.score == 100
    assert len(report.findings) == 0
