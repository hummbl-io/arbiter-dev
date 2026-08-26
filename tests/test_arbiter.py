"""Tests for arbiter grading engine."""

import os
import tempfile
from arbiter import grade_directory, analyze_file


def test_clean_code_grade():
    with tempfile.TemporaryDirectory() as tmpdir:
        clean_file = os.path.join(tmpdir, "clean.py")
        with open(clean_file, "w") as f:
            f.write("""def add(a: int, b: int) -> int:
    return a + b
""")
        report = grade_directory(tmpdir)
        assert report.total_files == 1
        assert report.letter_grade == "A"
        assert report.score >= 90
        assert report.bare_except_count == 0


def test_anti_pattern_detection():
    with tempfile.TemporaryDirectory() as tmpdir:
        bad_file = os.path.join(tmpdir, "bad.py")
        with open(bad_file, "w") as f:
            f.write("""def risky():
    try:
        x = 1 / 0
    except:
        pass
""")
        report = grade_directory(tmpdir)
        assert report.bare_except_count == 1
        assert report.score < 100
