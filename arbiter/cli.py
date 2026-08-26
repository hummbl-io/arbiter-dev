"""CLI interface for arbiter code grader."""

from __future__ import annotations

import argparse
import sys
from .engine import grade_directory


def main() -> None:
    parser = argparse.ArgumentParser(description="arbiter: Code Quality & Architecture Grader for AI Software")
    parser.add_argument("path", nargs="?", default=".", help="Target directory to grade (default: .)")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON report")
    args = parser.parse_args()

    report = grade_directory(args.path)

    if args.json:
        import json
        print(json.dumps({
            "grade": report.letter_grade,
            "score": report.score,
            "total_files": report.total_files,
            "total_loc": report.total_loc,
            "avg_complexity": report.avg_complexity,
            "bare_excepts": report.bare_except_count,
            "type_coverage_pct": report.type_coverage,
            "findings": report.findings,
        }, indent=2))
        return

    # Formatted terminal output
    print(f"""
=========================================================
  ARBITER CODE EVALUATION REPORT
=========================================================
  Target Path:        {args.path}
  Overall Grade:      [{report.letter_grade}] ({report.score}/100)
  Files Scanned:      {report.total_files}
  Lines of Code:      {report.total_loc} LOC
  Avg Complexity:     {report.avg_complexity}
  Bare Exceptions:    {report.bare_except_count}
  Type Coverage:      {report.type_coverage}%
=========================================================
""")
    if report.findings:
        print("Findings & Recommendations:")
        for f in report.findings:
            print(f"  * {f}")
    else:
        print("All code quality & safety invariants passed cleanly!")


if __name__ == "__main__":
    main()
