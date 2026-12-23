---
name: verify-numbers
description: Reproduce SignalPath source-level evidence, reject known regressions and separate historical source certification from derived checks.
---
# Verify SignalPath numbers

1. **Prerequisites:** use the lockfile's Node 24 environment, install Python requirements; confirm `node -p "require('typescript').version"` and `python -c "import duckdb, pyarrow"`. Work from repo root. See [input map](../../../docs/SOURCE_PROOF.md).
2. **Reproduce release evidence:** `python quality/verify.py --output /tmp/signalpath-proof.json`, then compare that file with `quality/evidence/verification.json`; CI runs that same command. No credentials, outbound calls or writes to a public application.
3. **Exercise failure paths:** `python -m pytest -q tests/test_source_proof.py tests/test_public_audit.py`. The synthetic failure modes must be rejected: non-purchase item revenue, double counting a mart row, transaction counters as sessions, and future-date leakage. A lone success from the schema or public-mart validator is not a source certificate.
4. **Exercise the viewer:** `npm run test:e2e -- tests/e2e/methodology.spec.ts`. The live test changes filters on actual built screens and independently checks human-calculated source-fixture values, cent precision and undefined rates. It injects fixture files only into the disposable browser context.
5. **If supplied independent source facts:** follow the strict procedure in the input map. Missing official extract, unreviewed provenance or metric discrepancies block a full-source assertion. Never use a mart renamed as raw evidence.
6. **Cleanup/handoff:** the verifier uses temporary fixture Parquets, and Chromium/temporary directories are managed by the test. Preserve only aggregate receipts. Re-run this skill when changing source fields, filter windows, chart semantics, sample or currencies. Never update frozen expected values solely to make CI pass.
