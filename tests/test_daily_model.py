from pathlib import Path

import duckdb


def test_daily_dbt_sessions_identify_people_and_ignore_missing_keys():
    model = (Path(__file__).resolve().parents[1] / 'models/mart_growth_daily.sql').read_text()
    query = model.replace("{{ source('raw', 'events') }}", "events")
    with duckdb.connect() as con:
        con.execute("""create table events as select date '2021-01-01' as event_date,
            user_id,session_id,false as is_purchase, null::varchar as transaction_id
            from (values ('a',10), ('a',10), ('b',10), ('a',null),(null,11)) e(user_id, session_id)""")
        assert con.execute(f"select events, active_users, sessions from ({query})").fetchone() == (5, 2, 2)
        con.execute("insert into events values ('2021-01-01','c',10,false,null)")
        assert con.execute(f"select sessions from ({query})").fetchone() == (3,)
