# Dashboard quality review

## Decision contract

| Page | Primary question | Main evidence | Intended decision |
| --- | --- | --- | --- |
| Executive Growth | Is scoped growth healthy? | Users, sessions, purchasers, revenue and prior-period movement | Decide where to investigate before scaling acquisition |
| Journey Evidence | Which event audiences are closest to purchase? | Independent event reach and purchaser behavior | Prioritize instrumentation and journey hypotheses |
| Acquisition Quality | Which channels bring purchasers, not only reach? | Channel conversion, purchaser count and revenue | Compare channel quality before reallocating budget |
| Product Performance | Which products contribute value and concentration? | Item revenue, purchasers and product mix | Prioritize merchandising investigation |
| Repeat Behavior | How many observed users were active on another day within the selected scope? | Distinct active days per user, daily returning users and device mix | Investigate repeat engagement without claiming repeat purchases or acquisition cohorts |
| Data Trust | What can the source support? | Grain, coverage, reconciliation and limitations | Prevent unsupported use of the dashboard |

## Visual and analytical rules

- KPI cards summarize the selected period; charts explain time and segment structure.
- Grouped bars show current and comparable prior periods side by side; the tooltip reports both values and their change.
- Green and red encode favorable and unfavorable movement according to metric semantics.
- The five-lens lab provides efficiency, change drivers, stability, concentration and scenario views without generative AI.
- Journey stages are independent event audiences. They are not a certified sequential funnel.
- Revenue uses the item mart as its authority; user-segment counts are non-additive across overlapping segments.

## Reproduce the acceptance checks

From a clean checkout, install the Python dependencies and run `npm ci`. The published marts are sufficient; do not download from BigQuery, rebuild the marts, or deploy the dashboard to test it.

| Check | Command | What it establishes |
| --- | --- | --- |
| Snapshot and metric contracts | `python -m pipeline validate`, `python scripts/validate-framework.py`, `python -m pytest -q` | Data shape, quality gates and expected results for the JavaScript dashboard SQL executed in native DuckDB. |
| UI components | `npm test` | Formatting, interactions and analytical views in the test DOM, not a browser rendering. |
| Real user journey | `npx playwright install chromium`, then `npm run test:e2e` | Builds the production site, serves it on loopback, drives Chromium, checks on-screen totals, keyboard/size cases, empty or failure states as covered by the scenarios. No Edge installation or deployment. |
| Portfolio previews | `npm run build`, then `npm run capture` | Renders the six English pages and the Portuguese executive view on desktop and mobile. Screenshots are evidence of appearance, not independent validation of numbers. |
| Decision latency | `npm run build`, then `node scripts/benchmark-browser.mjs` | Times first KPI, first 7-day filter, and return to the cached 30-day scope on the verified snapshot. Local single-user measurements are not production SLAs. |

For a preinstalled Chromium executable set `PLAYWRIGHT_CHROMIUM_EXECUTABLE` to its path; otherwise Playwright uses its installed browser. The browser benchmark first runs an unreported warm-up, then seven fresh browser contexts with off-origin traffic blocked. It reports median, minimum and maximum, checks actual sessions and item revenue at each step, and stops on an error or unexpected result. The browser process is already running; executable launch and public network latency are not measured.

**Reconciliation targets.** The 30-day window ending 2021-01-31 has 116,075 distinct user-session pairs and USD 56,324 in item revenue; its seven-day counterpart has 26,355 and USD 5,542. Filtering that week to the direct channel and mobile devices yields 2,346 and USD 387. These numbers come from independent queries at their respective mart grains, not from archived KPI metadata. None measures causal growth or real-world conversion lift.

The [CI workflow](../.github/workflows/quality.yml) is the automated gate. For a new commit report the checks actually run, not old screenshots or a previous run's result.


## Engineering decisions recorded with this revision

[ICM](../CONTEXT.md) routes changes to the published marts or the browser. [PStack 8dc8b6a](https://github.com/backnotprop/pstack/tree/8dc8b6a4d148e04599f0f09ea5043e7a8f87a343/skills) guided the review: six worktrees covered integration, business measures, data builds, user experience, release dependencies and independent QA. The delivery gate is a draft PR, not a deployment.

- **Metric contract:** 158,941 of 168,235 legacy counter units occur on rows without a purchase flag. Count distinct flagged user/session pairs for purchasing sessions. Compare with [the SQL receipts](audit-evidence.json), not an image or a counter name.
- **Adversarial checks:** a clean checkout must audit the public inputs even when a neighboring fixture contains a similarly named but unrelated file. Ten abandoned filter requests must not run ten queued reads before the user's final selection.
- **Architecture:** separate SQL construction from the browser runtime. Native DuckDB tests exercise the same SQL as the React app. Retain the static site rather than introducing a server without a demonstrated benefit.
- **Reproduction:** use the built-app browser workflow for availability, controls and captures. Measure different window sizes or cache states separately. Do not call local timings public-site latency.

These are the applicable `swarm`, `interrogate`, `architect`, `tdd`, `benchmark-checklist` and `autopilot-stack` gates. The processes are not a claim that every optional playbook was executed.
