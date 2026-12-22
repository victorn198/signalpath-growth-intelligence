select
  cast(event_date as date) as event_date,
  count(*) as events,
  count(distinct user_id) as active_users,
  count(distinct (user_id, session_id)) filter (where user_id is not null and session_id is not null) as sessions,
  count(distinct case when is_purchase then transaction_id end) as purchases
from {{ source('raw', 'events') }}
group by 1
