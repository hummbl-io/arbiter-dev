"""Tests for multi-language analyzers, SARIF export, and hook install."""

import json
import subprocess
import sys
from pathlib import Path

from arbiter import (
    GoErrDiscardAnalyzer,
    RustUnwrapAnalyzer,
    TsCatchSwallowAnalyzer,
    grade_directory,
    install_hook,
    report_to_sarif,
)


def test_ts_catch_swallow(tmp_path: Path):
    (tmp_path / "app.ts").write_text(
        "try { risky(); } catch (e) { }\n"
        "try { ok(); } catch (e) { console.error(e); }\n"
        "try { a(); } catch {\n  // intentionally ignored\n}\n"
    )
    findings = TsCatchSwallowAnalyzer().analyze_repo(tmp_path)
    lines = {f.line for f in findings}
    assert len(findings) == 2
    assert findings[0].rule_id == "TS-SWALLOW-CATCH"
    assert 2 not in lines  # logged catch is not flagged


def test_ts_return_null_is_silent(tmp_path: Path):
    (tmp_path / "n.ts").write_text("try { x(); } catch (e) { return null; }\n")
    findings = TsCatchSwallowAnalyzer().analyze_repo(tmp_path)
    assert len(findings) == 1


def test_rust_unwrap_outside_test(tmp_path: Path):
    (tmp_path / "lib.rs").write_text(
        "fn f() { let x = maybe.unwrap(); }\n"
        "fn g() { let y = maybe.unwrap_or(0); }\n"
        "#[cfg(test)]\nmod tests {\n    fn t() { let z = maybe.unwrap(); }\n}\n"
        'fn h() { let w = maybe.expect("boom"); }\n'
    )
    findings = RustUnwrapAnalyzer().analyze_repo(tmp_path)
    lines = {f.line for f in findings}
    assert lines == {1, 7}  # unwrap + expect flagged; unwrap_or and test-module skipped
    assert all(f.rule_id == "RS-UNWRAP-PANIC" for f in findings)


def test_go_err_discard(tmp_path: Path):
    (tmp_path / "main.go").write_text(
        "package main\n"
        'func f() { _ = os.Remove("x") }\n'
        "func g() { r, _ := compute() }\n"
        "func h() { v, err := compute(); if err != nil { panic(err) }; _ = v }\n"
    )
    findings = GoErrDiscardAnalyzer().analyze_repo(tmp_path)
    lines = {f.line for f in findings}
    assert 2 in lines and 3 in lines
    assert all(f.rule_id == "GO-ERR-DISCARD" for f in findings)


def test_sarif_shape(tmp_path: Path):
    (tmp_path / "bad.ts").write_text("try { x(); } catch {}\n")
    (tmp_path / "swallow.py").write_text("try:\n    pass\nexcept Exception:\n    pass\n")
    report = grade_directory(tmp_path)
    sarif = report_to_sarif(report)
    assert sarif["version"] == "2.1.0"
    run = sarif["runs"][0]
    assert run["tool"]["driver"]["name"] == "arbiter"
    rule_ids = {r["id"] for r in run["tool"]["driver"]["rules"]}
    assert "TS-SWALLOW-CATCH" in rule_ids and "SWALLOW-EXCEPT" in rule_ids
    for res in run["results"]:
        loc = res["locations"][0]["physicalLocation"]
        assert loc["region"]["startLine"] >= 1
        assert res["level"] in ("error", "warning", "note")
        assert "\\" not in loc["artifactLocation"]["uri"]


def test_hook_install_and_backup(tmp_path: Path):
    (tmp_path / ".git" / "hooks").mkdir(parents=True)
    hook = install_hook(tmp_path, threshold=80)
    body = hook.read_text()
    assert "--fail-under 80" in body
    # pre-existing hook is backed up and chained
    hook.write_text("#!/bin/sh\necho legacy\n")
    hook2 = install_hook(tmp_path, threshold=50)
    body2 = hook2.read_text()
    assert "pre-commit.arbiter-backup" in body2
    assert (tmp_path / ".git" / "hooks" / "pre-commit.arbiter-backup").exists()


def test_hook_install_not_a_repo(tmp_path: Path):
    import pytest

    with pytest.raises(Exception):
        install_hook(tmp_path)


def test_cli_fail_under(tmp_path: Path):
    (tmp_path / "bad.ts").write_text("try { x(); } catch {}\n")
    r = subprocess.run(
        [sys.executable, "-m", "arbiter.cli", "grade", str(tmp_path), "--fail-under", "101"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[1],
    )
    assert r.returncode == 1
    r2 = subprocess.run(
        [sys.executable, "-m", "arbiter.cli", "grade", str(tmp_path), "--sarif", str(tmp_path / "out.sarif")],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[1],
    )
    assert r2.returncode == 0
    sarif = json.loads((tmp_path / "out.sarif").read_text())
    assert sarif["runs"][0]["results"]
