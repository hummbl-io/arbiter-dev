"""CLI interface for arbiter code grader."""

from __future__ import annotations

import argparse
import json
import sys

from .engine import grade_directory
from .hooks import HookInstallError, install_hook
from .sarif import report_to_sarif

_COMMANDS = {"grade", "hook"}


def main() -> None:
    parser = argparse.ArgumentParser(description="arbiter: Code Quality & Architecture Grader for AI Software")
    sub = parser.add_subparsers(dest="command")

    gr = sub.add_parser("grade", help="Grade a directory")
    gr.add_argument("path", nargs="?", default=".", help="Target directory (default: .)")
    gr.add_argument("--json", action="store_true", help="Output machine-readable JSON report")
    gr.add_argument("--sarif", metavar="FILE", help="Write findings as SARIF 2.1.0 to FILE")
    gr.add_argument("--fail-under", type=int, metavar="N", help="Exit nonzero if score is below N (0-100)")

    hk = sub.add_parser("hook", help="Manage git hooks")
    hk_sub = hk.add_subparsers(dest="hook_command", required=True)
    hk_i = hk_sub.add_parser("install", help="Install the pre-commit grading hook")
    hk_i.add_argument("--dir", default=".", help="Repo root (default: .)")
    hk_i.add_argument("--threshold", type=int, default=70, help="Minimum passing score (default: 70)")

    # Legacy `arbiter <path>` and flag-only invocations route to `grade`.
    argv = sys.argv[1:]
    if not any(a in _COMMANDS for a in argv):
        argv = ["grade", *argv]
    args = parser.parse_args(argv)

    if args.command == "hook":
        try:
            path = install_hook(args.dir, threshold=args.threshold)
        except HookInstallError as e:
            parser.exit(1, f"arbiter hook install failed: {e}\n")
        print(f"Installed pre-commit hook: {path} (threshold {args.threshold})")
        return

    report = grade_directory(args.path)

    if args.sarif:
        with open(args.sarif, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(report_to_sarif(report), fh, indent=2)
        print(f"SARIF written to {args.sarif}")

    if args.json:
        print(
            json.dumps(
                {
                    "grade": report.letter_grade,
                    "score": report.score,
                    "total_files": report.total_files,
                    "total_loc": report.total_loc,
                    "avg_complexity": report.avg_complexity,
                    "findings_count": len(report.findings),
                    "findings": [
                        {
                            "file": f.file_path,
                            "line": f.line,
                            "severity": f.severity,
                            "rule": f.rule_id,
                            "message": f.message,
                        }
                        for f in report.findings
                    ],
                },
                indent=2,
            )
        )
    else:
        print(f"""
=========================================================
  ARBITER CODE EVALUATION REPORT
=========================================================
  Target Path:        {report.target_path}
  Overall Grade:      [{report.letter_grade}] ({report.score}/100)
  Files Scanned:      {report.total_files}
  Lines of Code:      {report.total_loc}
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

    if args.fail_under is not None and report.score < args.fail_under:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
