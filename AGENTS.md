# SignalPath: choose a work area

SignalPath is a historical GA4 growth-analysis case; a static React dashboard queries compact marts using DuckDB-WASM.

- Change a mart, validate a snapshot or investigate a revenue mismatch: [mart contract](docs/agent-context/marts/CONTEXT.md).
- Change browser SQL, dashboard behavior, translations or evidence: [experience contract](docs/agent-context/experience/CONTEXT.md).
- Trace a cross-layer issue or locate the canonical evidence: [project map](CONTEXT.md).
- Set up the project: [English README](README.md) · [Português](README.pt-BR.md).

| Invariant | Enforcement |
|---|---|
| Independent source controls cannot be replaced by a fresh mart total | `python quality/verify.py` against pinned Google control and frozen marts |
| Prior purchase-counter, false-item, duplicate-grain and future-return faults must fail | `python -m pytest tests/test_source_proof.py`, production Chromium source-fixture journey |
| Missing event facts cannot pass as a full-source certificate | [Verification skill](.agents/skills/verify-numbers/SKILL.md), mandatory `--require-source` before any such claim |
