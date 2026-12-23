# Experience: keep browser SQL, comparisons and displayed labels aligned

**Inputs.** Use the [metric catalog](../../METRIC_CATALOG.md), [published mart manifest](../../../public/data/mart-manifest.json) and the view's period, channel, device and country filters. Consult the [quality framework](../../ANALYTICS_QUALITY_FRAMEWORK.md) when an authoritative measure is unavailable.

**Process.** Trace a KPI from [React state and render](../../../src/App.tsx) to [mart queries](../../../src/martQueries.ts), then compare the result with the contract at the same grain and dates. Check both current and previous windows under identical dimension filters. Review [bilingual strings](../../../src/i18n.ts) and [shared components](../../../src/components.tsx) if presentation changes. Do not substitute a fixed metadata total for a filtered query.

**Outputs.** A change to filtering belongs with a query regression; a user-visible meaning change belongs in the [dashboard guide](../../DASHBOARD_GUIDE.md) and its [Portuguese counterpart](../../DASHBOARD_GUIDE.pt-BR.md). Capture images only for validated states, not as proof of arithmetic.

**Check.** With Python and npm dependencies installed, run `python -m pytest -q tests/test_query_contracts.py` (executes the browser's actual SQL), `npm test` and `npm run build`. For navigation or layout also use `npm run test:e2e` against the built site in [Chromium](../../../playwright.config.ts); use the [browser checks](../../DASHBOARD_QUALITY_REVIEW.md) for setup and expected values. Record the affected page/filter and observed result in the PR; report skipped checks as skipped.

**Runtime/publication.** For production testing, use the [static release guide](../../STATIC_RELEASE.md). The exact public data, local worker, module and signed Parquet reader are checked by the [release guard](../../../scripts/check-static-release.mjs). A build does not publish.

For stakeholder-visible rule changes, update `docs/metric-rules.json`, consumed by the dashboard, and regenerate both guides with `python scripts/render-methodology.py`. The data contract, guide parity, and real browser journey must pass.
