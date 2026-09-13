"""Captive workflow regression checks; run with python test_ci_workflow.py."""

import re
import unittest
from pathlib import Path

WORKFLOW_DIR = Path(__file__).resolve().parent / ".github" / "workflows"


class WorkflowRegressionTests(unittest.TestCase):
    def test_repaired_workflow_contract(self):
        for filename in ["ci.yml"]:
            with self.subTest(workflow=filename):
                source = (WORKFLOW_DIR / filename).read_text(encoding="utf-8")
                references = re.findall(
                    r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", source, re.MULTILINE
                )
                self.assertTrue(references)
                for reference in references:
                    self.assertRegex(reference, r"^[^@]+@[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
