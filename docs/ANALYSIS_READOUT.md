# SignalPath analysis readout

Snapshot: 2021-01-02 to 2021-01-31, compared with 2020-12-03 to 2021-01-01. Values below use the checked-in export; they describe historical behavior, not a forecast.

## Executive answer

Fewer people visited, and an even smaller share actually purchased. Users fell from 99,543 to 92,825 (-6.8%), sessions from 125,893 to 116,075 (-7.8%), and purchasers from 1,828 to 1,057 (-42.2%). The selected-scope purchaser rate is 1.14% (1,057 / 92,825), versus 1.84% in the prior window. This is a descriptive change in the public sample, not a causal diagnosis.

## What to investigate first

Referral has the largest observed purchaser audience (498 of 36,814 observed users, 1.35%). Organic ranks second by purchaser count (309 of 37,712, 0.82%); direct has 250 of 25,274 (0.99%), and paid 36 of 5,119 (0.70%). Channel user counts are memberships and are not exclusive attribution, so they should not be added as unique people.

The largest current product category by item revenue is Apparel at USD 29,458, 52.3% of USD 56,324 in tracked item revenue in the window. Accessories, Bags, and New follow at USD 3,713, USD 3,119, and USD 2,829. This supports prioritizing Apparel journeys and checking whether the category is driving both demand and conversion, rather than assuming it causes the result.

Using the dashboard’s minimum of 100 users and five purchasers, the highest observed country rates are Austria (6/248), Greece (7/341), Colombia (9/464), United Arab Emirates (6/313), and the Netherlands (20/1,052). Finland (4/141) and Chile (3/153) fall below the purchaser threshold. These are small samples, not reliable market rankings.

Daily purchasers peak at 94 on 2021-01-20, while daily users peak at 5,486 on 2021-01-06. Reach and purchases do not peak on the same day, which supports separating traffic quality from reach in the dashboard.

The current window contains 1,103 distinct purchasing sessions, down from 1,953. It does **not** contain 51,387 confirmed purchases: 49,402 increments of that legacy counter occur without a purchase flag. Use the observed 1,057 buyers and USD 56,324 in tracked item revenue; unique order counts are unavailable.

Of 92,825 observed users, 8,046 visited on at least two dates within January 2–31 (8.67%). January 2 has zero within-window returners by definition; the 241 users seen that day who later return are not returners *on January 2*.

## Recommended action sequence

1. Inspect referral landing paths and purchase behavior, using the same date window and a minimum sample threshold.
2. Compare organic and referral journeys by device and country before changing budget.
3. Investigate the Apparel product path and instrumentation around the high-purchaser days.
4. Treat paid as a quality diagnostic until its conversion is understood; do not infer ROI because the public sample does not provide spend.

## Limits

The source is an obfuscated public ecommerce sample. Downloads, events, and purchases are not revenue statements for a real company. The session mart does not certify unique orders across all products, and the event-level source is not retained locally. The funnel page therefore reports independent event reach and filtered purchaser behavior, not sequential abandonment. These conclusions are observational and do not establish causality.
