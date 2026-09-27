"""SARIF 2.1.0 export for GitHub Code Scanning and SonarQube-class importers.

Converts an EvaluationReport's findings into a standards-shaped SARIF log:
one `runs` entry, one `tool.driver` (arbiter), rules de-duplicated by rule_id,
results carrying file/line/level. Deterministic ordering (sorted rules,
findings in report order) so diffs stay reviewable.

SARIF spec: OASIS SARIF v2.1.0 — schema URI below is the canonical reference.
"""

from __future__ import annotations

from .analyzers import Finding
from .engine import EvaluationReport

SARIF_VERSION = "2.1.0"
SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"

_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}


def report_to_sarif(report: EvaluationReport, tool_version: str = "0.1.0") -> dict:
    """Convert an EvaluationReport to a SARIF 2.1.0 document."""
    rules: dict[str, dict] = {}
    results = []
    for f in report.findings:
        rules.setdefault(
            f.rule_id,
            {
                "id": f.rule_id,
                "name": f.rule_id,
                "shortDescription": {"text": f.message},
            },
        )
        results.append(_result(f))
    return {
        "$schema": SARIF_SCHEMA,
        "version": SARIF_VERSION,
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "arbiter",
                        "version": tool_version,
                        "informationUri": "https://github.com/hummbl-io/arbiter-dev",
                        "rules": [rules[k] for k in sorted(rules)],
                    }
                },
                "results": results,
            }
        ],
    }


def _result(f: Finding) -> dict:
    return {
        "ruleId": f.rule_id,
        "level": _LEVEL.get(f.severity, "warning"),
        "message": {"text": f"[{f.severity}] {f.message}"},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": f.file_path.replace("\\", "/")},
                    "region": {"startLine": max(1, f.line)},
                }
            }
        ],
        "partialFingerprints": {
            "arbiter/tool": f.tool,
        },
    }
