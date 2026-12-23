# SignalPath: separate exported evidence from the browser experience

| Symptom | First stop | Boundary |
| --- | --- | --- |
| Grain, row counts or coverage changed | [Marts](docs/agent-context/marts/CONTEXT.md) | Hand off only a checked export and matching manifest. |
| Filtered KPI, comparison period, drill-down or chart is wrong | [Experience](docs/agent-context/experience/CONTEXT.md) | If the error reproduces at source grain, return it to the mart contract. |

The [metric catalog](docs/METRIC_CATALOG.md) defines the business measures. The [post-export reconciliation](docs/POST_EXPORT_RECONCILIATION.md) explains the distinction between authoritative product revenue and diagnostic session revenue. Start there before calling a difference a bug.

**State.** The [manifest](public/data/mart-manifest.json) identifies the published Parquet inputs; [audit evidence](docs/audit-evidence.json) describes checks on a snapshot. An existing audit is not proof that a new query passes. For a change, record the period, dimensions, affected metric, test results and any untested browser behavior in the PR. No folder relocation or data refresh is implied by this map.


**Cross-layer review.** Use [the quality review](docs/DASHBOARD_QUALITY_REVIEW.md) for the built-browser checks and [the public audit](docs/audit-evidence.json) for the numbers. Do not launch the deploy command to test a change. The app uses [pure SQL builders](src/martQueries.ts); these same queries run in the native contract tests.
