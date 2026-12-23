# SignalPath Growth Intelligence

[Read the calculation, scope, exceptions and worked example for every KPI](docs/METRIC_RULES.md).

[What is independently verified (and what is not)](docs/SOURCE_PROOF.md).


[Live demo](https://signalpath-growth-intelligence.pages.dev/) · [Português](README.pt-BR.md) · [Analysis readout](docs/ANALYSIS_READOUT.md)

Which product category should a growth team investigate next? In the final 30 days of the public Google Merchandise Store sample, apparel generated **$29,458 of $56,324 in item revenue (52.3%)**. Open Product Performance and compare that mix across channels or devices. This is a historical portfolio case, not evidence of a campaign's impact.

![Executive dashboard in English](docs/images/en/executive-growth.png)

## What the numbers mean

The Google Analytics 4 sample covers **November 1, 2020 through January 31, 2021**. The published session mart represents 4,295,584 events in 360,974 rows. Across the full history there are 270,154 observed users, 360,129 distinct user/session pairs, 4,848 sessions with a purchase flag and $362,110 in item revenue.

- **A purchasing session is not an order.** The export's legacy counter totals 168,235, including 158,941 on rows without a purchase flag. The dashboard counts distinct user/session pairs with the flag instead. Neither transaction IDs nor a certified order count are available here.
- **Revenue comes from purchased items.** The session-based figure is $55 higher across the full history. It is a diagnostic, not an additional source of sales.
- **Different audiences do not form a sequential funnel.** Event-stage reach is a full-source reference. It cannot identify where an individual abandoned checkout. A user may belong to more than one channel.
- **Return behavior is scoped to the selected window and filters.** An observed return needs another active date; it does not establish acquisition cohorts or retention beyond this historical sample.

The [metric catalog](docs/METRIC_CATALOG.md), [source audit](docs/DATA_AUDIT.md) and [SQL receipts](docs/audit-evidence.json) explain the rules and limitations.

## Try the checked-in snapshot

You don't need a Google account, private database, source download or deployment.

```sh
npm ci
npm run dev
```

Select a 7-day or 30-day window for a previous-period comparison. Select full history to see the complete observation period without inventing a prior. The six workspaces cover executive metrics, journey evidence, acquisition, products, repeat behavior and data trust. Switch languages in the header.

## How it works

React and ECharts render the dashboard. DuckDB-WASM queries two checked-in Parquet files in the browser. The session-day mart answers audience questions; the product-day mart supports revenue by product and shared dimensions. The separate [dbt daily model](models/mart_growth_daily.sql) is a reference model, not an extra service the dashboard requires.

To validate or rebuild, see the [mart contract](docs/agent-context/marts/CONTEXT.md). Rebuilding requires explicit source inputs; the public snapshot is enough to run and test the application. The [experience contract](docs/agent-context/experience/CONTEXT.md) covers browser tests. Start at the [project map](CONTEXT.md) for work across both.

[Dashboard guide](docs/DASHBOARD_GUIDE.md) · [Data reconciliation](docs/POST_EXPORT_RECONCILIATION.md) · [Demo guide](docs/DEMO_GUIDE.md) · [Contact Victor](mailto:victorn198@outlook.com)
