# Metric catalog

[Stakeholder guide with worked examples](METRIC_RULES.md).


| Metric | Grain | Definition |
|---|---|---|
| Observed users | User / window | Distinct `user_id` with at least one event; not GA4's engagement-based Active users definition |
| Sessions | User-session / window | Distinct `(user_id, session_id)` tuple; no concatenation and no null keys |
| User conversion | User / window | Distinct purchasers divided by observed users |
| Purchasing sessions | User-session / window | Count distinct non-null `(user_id, session_id)` pairs with at least one `purchased=true` row in the selected scope. One person can have multiple purchasing sessions. Neither unique orders nor transaction count. |
| Tracked revenue | Purchased item | Sum of revenue from the item mart, never the legacy session-revenue column |
| Multi-day users | User | Users active on more than one calendar date divided by users |

Finite periods end at the global maximum event date, regardless of page or filters, and compare with the immediately preceding equal-length window only when fully covered by the source bounds. Full history has no comparison. The last 30 days are January 2-31, 2021; the prior window is December 3, 2020-January 1, 2021.

Shares of users/purchasers by segment use summed memberships across all groups: people can belong to multiple groups. Rate gaps use percentage points; percentage growth is unavailable when its prior base is zero. Product order occurrences cannot be added to infer basket size.

Journey stage references are archived independent event-user counts, not ordered conversion steps. Multi-day return is within-window behavior, not an acquisition-cohort retention rate. See [Data audit](DATA_AUDIT.md) for evidence and source-certification limits.

### Return dates, attribution and source limits

The multi-day headline counts each user once if they visit on at least two distinct dates **inside the selected window and filters**. The daily trend counts a user on a date only once and only if they already appeared on an earlier date in that same scope. Day one must be zero. The daily total counts return *user-days*, not distinct returning people; a visit before the selected window does not qualify someone on day one.

Revenue per purchasing session divides tracked item revenue by flagged user-session pairs in the same window and filters; it is not average order value, causal attribution or profit. The source counter named `purchases` is excluded from all business ratios: 158,941 of its 168,235 full-history increments are on rows marked `purchased=false`, while 21 flagged rows have zero increments. Data Trust shows the inconsistent counter separately. The exact number of transactions cannot be recovered without identifiable purchase records. Product-level `orders` is a separate product-order membership field. Product and user/channel breakdowns are descriptive, not proof of advertising effectiveness.
