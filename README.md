# arbiter

<div align="center">
  <img src="assets/arbiter-architecture.svg" alt="arbiter Architecture" width="800" />
</div>

<div align="center">

[![CI](https://github.com/hummbl-dev/arbiter/actions/workflows/ci.yml/badge.svg)](https://github.com/hummbl-dev/arbiter/actions/workflows/ci.yml)
[![License: MIT OR Apache-2.0](https://img.shields.io/badge/License-MIT%20OR%20Apache--2.0-blue.svg)](LICENSE-APACHE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20(Pure%20Stdlib)-brightgreen.svg)](pyproject.toml)

**Autonomous Code Quality & Architecture Grader for AI-Generated Software.**

*Grades repos **A through F** based on AST cyclomatic complexity, bare exception swallowing, type safety coverage, and architectural modularity.*

</div>

---

## Features

- ⚡ **Zero Dependencies**: Pure Python standard library (`ast`, `tokenize`, `dataclasses`).
- 🎯 **AI-Specific Anti-Pattern Detection**: Catches silent exception swallowing (`except:`), hallucinated dependencies, and unbounded branch complexity.
- 📊 **Deterministic Scoring**: Generates reproducible 0-100 scores and letter grades (`A`, `B`, `C`, `D`, `F`).
- 🤖 **CI/CD & JSON-Ready**: Produces machine-readable outputs for automated agent gating.

---

## Quickstart

```bash
pip install arbiter
arbiter .
```

### CLI Output

```text
=========================================================
  ARBITER CODE EVALUATION REPORT
=========================================================
  Target Path:        .
  Overall Grade:      [A] (100/100)
  Files Scanned:      8
  Lines of Code:      304 LOC
  Avg Complexity:     6.12
  Total Findings:     0
=========================================================

All code quality and safety invariants passed cleanly!
```

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ARBITER PIPELINE                         │
│                                                             │
│   Source Code ──► AST Parser ──► Anti-Pattern Detectors     │
│                                       │                     │
│                                       ▼                     │
│   Report / Gating ◄── Grade (A-F) ◄── Invariant Scorer      │
└─────────────────────────────────────────────────────────────┘
```

---

<div align="center">
  <sub>Part of the <a href="https://github.com/hummbl-dev">HUMMBL Developer Ecosystem</a> &bull; Dual-licensed under <a href="LICENSE-APACHE">Apache 2.0</a> and <a href="LICENSE-MIT">MIT</a>.</sub>
</div>

## License

Dual-licensed MIT OR Apache-2.0 — see [LICENSE](LICENSE), [LICENSE-MIT](LICENSE-MIT), and [LICENSE-APACHE](LICENSE-APACHE).
