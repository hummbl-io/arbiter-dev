"""CLI interface for arbiter code grader."""

from __future__ import annotations

import argparse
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
            "findings_count": len(report.findings),
            "findings": [
                {"file": f.file_path, "line": f.line, "severity": f.severity, "rule": f.rule_id, "message": f.message}
                for f in report.findings
            ],
        }, indent=2))
        return

    print(f"""
=========================================================
  ARBITER CODE EVALUATION REPORT
=========================================================
  Target Path:        {report.target_path}
  Overall Grade:      [{report.letter_grade}] ({report.score}/100)
  Files Scanned:      {report.total_files}
  Lines of Code:      {report.total_loc} LOC
  Avg Complexity:     {report.avg_complexity}
  Total Findings:     {len(report.findings)}
=========================================================
""")
    if report.findings:
        print("Findings & Anti-Patterns:")
        for f in report.findings:
            print(f"  * [{f.severity}] {f.file_path}:{f.line} ({f.rule_id}) - {f.message}")
    else:
        print("All code quality and safety invariants passed cleanly!")


if __name__ == "__main__":
    main()
