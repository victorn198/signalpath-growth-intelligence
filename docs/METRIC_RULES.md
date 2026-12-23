# SignalPath metric guide

Unless explicitly marked archived, measures use the current inclusive date range, channel, device, country and drill selections. The 7- and 30-day windows end at the global last session date even when a segment is empty. Prior is the immediately preceding complete window; full history has no prior.

Worked examples use unfiltered 2021-01-02 to 2021-01-31 unless marked full history. Sources: the obfuscated Google GA4 ecommerce sample, published as two aggregated Parquets; original event IDs and identifiable transaction records are not available here.

## Observed users

- **What counts:** One observed user ID in the selected session records.
- **Calculation and unit:** Count distinct user_id; people IDs, not sessions.
- **Limits and exceptions:** Null IDs excluded. Not the GA4 engaged/active-user metric or verified people across devices.
- **Worked example:** 92,825 observed IDs in 30 days.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Distinct sessions

- **What counts:** One user–session pair in the window, even across days.
- **Calculation and unit:** Count distinct (user_id, session_id). Unit: sessions.
- **Limits and exceptions:** Exclude either key when null; never count storage rows as visits.
- **Worked example:** 116,075 sessions from 116,307 session-mart rows.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Purchasers

- **What counts:** Distinct observed users with at least one purchased=true record.
- **Calculation and unit:** Count distinct flagged user_id; unit: buyer IDs.
- **Limits and exceptions:** Ignore null user IDs; multiple purchases by one user count once. No legacy purchase counter.
- **Worked example:** 1,057 buyers in 30 days.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Purchasing sessions

- **What counts:** One distinct qualifying user–session pair per window.
- **Calculation and unit:** Count distinct (user_id, session_id) where purchased=true.
- **Limits and exceptions:** Exclude null keys. Not transactions: no usable order IDs in the published marts.
- **Worked example:** 1,103 purchasing sessions in 30 days; 4,848 over the full 92 days.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## User conversion

- **What counts:** Both populations are distinct users in the same window and segment.
- **Calculation and unit:** 100 × purchasers / observed users (%).
- **Limits and exceptions:** No denominator: undefined (—). Zero buyers with observed users: 0%. Not sessions or checkout completion.
- **Worked example:** 1,057 / 92,825 = 1.14%.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Item revenue

- **What counts:** All product-mart records in the same dates and segment.
- **Calculation and unit:** Sum of product-mart revenue, in USD; not per order or profit.
- **Limits and exceptions:** No rows or non-null amounts: 0. Never add legacy session revenue to item revenue.
- **Worked example:** USD 56,324 in 30 days; Apparel accounts for 29,458 / 56,324 = 52.30%.
- **Check the source:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts)

## Units & product-order occurrences

- **What counts:** Product, category, date and acquisition dimensions; product table ranks 20 items by revenue.
- **Calculation and unit:** Sum units; separately sum orders per product/category. One basket may appear for several items.
- **Limits and exceptions:** No product rows: 0 units. Do not infer distinct orders, basket size or full-mart totals from the top 20.
- **Worked example:** Full 30-day product mart: 3,368 units and 2,663 product-order occurrences.
- **Check the source:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts)

## Source events

- **What counts:** Events represented by all session-day rows; not distinct customers, sessions or storage rows.
- **Calculation and unit:** Sum(events) from session mart; unit: source events.
- **Limits and exceptions:** No rows: 0. Quantity represents the archived source, not independent raw-event certification.
- **Worked example:** 1,188,051 events in 116,307 rows; history: 4,295,584 events in 360,974 rows.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Coverage days

- **What counts:** Dates with at least one scoped session-mart row.
- **Calculation and unit:** Count distinct event_date (days present), not window length.
- **Limits and exceptions:** An empty segment has zero covered days, even though its date window stays fixed.
- **Worked example:** 30 dates represented in the default window; 92 in all history.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Multi-day users and daily returns

- **What counts:** One distinct user active on two or more selected dates; segment detail requires both dates in that segment.
- **Calculation and unit:** Count users with count(distinct event_date) > 1. Daily series: distinct IDs with date later than their first scoped date.
- **Limits and exceptions:** Ignore null IDs and visits before the window. The first trend day is zero; summing the series counts returning user-days, not people.
- **Worked example:** 8,046 returning users; first day of this window = 0 returning user-days.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts)

## Multi-day rate and return gap

- **What counts:** All observed users in the same date and segment scope.
- **Calculation and unit:** 100 × multi-day users / observed users. Single-day = users − multi-day; gap = 100% − rate. Reach per returner = users / multi-day.
- **Limits and exceptions:** Undefined ratio (—) at denominator zero. Within-window activity, not repeat buying, churn or cohort retention.
- **Worked example:** 8,046 / 92,825 = 8.67%; 84,779 users appeared on one day only.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [martQueries.ts](../src/martQueries.ts), [innovation.tsx](../src/innovation.tsx)

## Archived journey reach & gaps

- **What counts:** Independent audience per event in the full source (2020-11-01 to 2021-01-31), NOT the filtered population.
- **Calculation and unit:** Stage users and reach_pct are archived as supplied. Adjacent gap = absolute count difference; relative gap = 100 × gap / earlier count.
- **Limits and exceptions:** Exact original reach denominator is not archived. Do not substitute filtered users or infer ordered drop-off. Earlier count zero: relative gap undefined.
- **Worked example:** Session start 267,116 vs product view 61,252: gap 205,864 (77.07%). Archived reach: 99.1% vs 22.7%.
- **Check the source:** [reference-export.json](../pipeline/reference-export.json), [innovation.tsx](../src/innovation.tsx)

## Journey efficiency

- **What counts:** Same dates and dimensions across both marts. Ratios are descriptive.
- **Calculation and unit:** Sessions / users; purchasing sessions / buyers; item revenue / purchasing sessions (USD per session).
- **Limits and exceptions:** A zero denominator gives no average (—); not average order value or causal revenue attribution.
- **Worked example:** 116,075 / 92,825 = 1.25 sessions/user; 1,103 / 1,057 = 1.04 sessions/buyer; USD 56,324 / 1,103 = 51.06.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [innovation.tsx](../src/innovation.tsx)

## Data trust & reconciliation

- **What counts:** Diagnostics on the same dates: session-day rows vs product records.
- **Calculation and unit:** Discrepancy = sum(session revenue) − sum(item revenue), USD. Unflagged counter = sum(purchases) where purchased=false. Readiness: both events and days > 0.
- **Limits and exceptions:** Legacy session revenue can repeat across dates; inconsistent counter is not orders. A populated window qualifies descriptive use, not raw source certification.
- **Worked example:** USD 56,375 − USD 56,324 = USD 51. Unflagged counter: 49,402.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts)

## Period change, indexes & variability

- **What counts:** KPI cards compare equal complete adjacent periods; trends include every calendar date, zero-filled when there are no records.
- **Calculation and unit:** Relative change = 100 × (current − prior) / abs(prior). Index = 100 × day / day one. Daily change uses previous day. Mean = sum / calendar days; CV = population standard deviation / mean.
- **Limits and exceptions:** No comparison for history or zero baseline; stability is descriptive, not anomaly detection. First-to-last change needs at least two points and a nonzero first point.
- **Worked example:** 30-day users: (92,825 − 99,543) / 99,543 = −6.75%.
- **Check the source:** [mart_growth_sessions.parquet](../public/data/mart_growth_sessions.parquet), [components.tsx](../src/components.tsx), [innovation.tsx](../src/innovation.tsx)

## Segment rankings and concentration

- **What counts:** Group by displayed channel/device/country, or product category. A user can belong to multiple groups.
- **Calculation and unit:** Share = group / sum(all groups), top 3 = sum(top three) / total; share change in percentage points. Conversion/return ranking sorts rate descending; drivers rank top 4 by absolute current − prior.
- **Limits and exceptions:** Bars show up to 8; denominator includes all. Rate ranking: ≥100 users, plus ≥5 buyers for conversion; no eligible sample = no ranking. Not exclusive attribution.
- **Worked example:** Apparel: USD 29,458 / all USD 56,324 = 52.30%. A segment with 100 users and 4 buyers has a rate, but is not ranked for conversion.
- **Check the source:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [martQueries.ts](../src/martQueries.ts), [innovation.tsx](../src/innovation.tsx), [components.tsx](../src/components.tsx)

## What-if scenarios

- **What counts:** Slider uplift 1–30%, applied to the selected baseline; no new observations.
- **Calculation and unit:** Conversion/return: simulated count = min(users, base × (1+uplift)); increment = simulated − base. Journey revenue and sessions scale with relative buyer growth. Acquisition scales buyers/revenue linearly; products add leader revenue × uplift to total.
- **Limits and exceptions:** Holds mix and revenue per purchaser fixed. No causal or forecast claim; returning-user scenarios do not predict future retention.
- **Worked example:** Apparel +10%: USD 29,458 × 0.10 = USD 2,945.80 incremental; simulated total USD 59,269.80.
- **Check the source:** [mart_growth_products.parquet](../public/data/mart_growth_products.parquet), [innovation.tsx](../src/innovation.tsx)
