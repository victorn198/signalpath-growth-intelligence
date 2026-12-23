"""Independent receipts for the public examples, plus docs-to-UI provenance."""
import json
import subprocess
import sys
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
def test_reference_examples_match_public_parquets():
    con = duckdb.connect()
    for view, part in [('s','sessions'),('p','products')]:
        path=(ROOT/'public/data'/f'mart_growth_{part}.parquet').as_posix()
        con.execute(f"create view {view} as select * from read_parquet('{path}') where event_date between date '2021-01-02' and date '2021-01-31'")
    assert con.execute("""select count(distinct user_id),count(distinct (user_id, session_id)) filter(where user_id is not null and session_id is not null),count(distinct user_id) filter(where purchased),count(distinct (user_id,session_id)) filter(where purchased and user_id is not null and session_id is not null),sum(events),count(*),count(distinct event_date),sum(revenue),sum(purchases) filter(where not purchased) from s""").fetchone()==(92825,116075,1057,1103,1188051,116307,30,56375,49402)
    assert con.execute("select count(*) from (select user_id from s where user_id is not null group by user_id having count(distinct event_date)>1)").fetchone()==(8046,)
    assert con.execute("select sum(revenue),sum(units),sum(orders),sum(revenue) filter(where product_type='Apparel') from p").fetchone()==(56324,3368,2663,29458)
    assert round(100*8046/92825,2)==8.67 and round(56324/1103,2)==51.06
    archive=json.loads((ROOT/'pipeline/reference-export.json').read_text())['funnelDetail']
    gap=abs(archive[0]['users']-archive[1]['users'])
    assert gap==205864 and round(100*gap/archive[0]['users'],2)==77.07

def test_both_guides_match_bilingual_dashboard_source():
    subprocess.run([sys.executable,'scripts/render-methodology.py','--check'],check=True,cwd=ROOT)
    rows=json.loads((ROOT/'docs/metric-rules.json').read_text())['rules']
    assert len({r['id'] for r in rows})==len(rows)
    for r in rows:
        for prop in ['name','grain','formula','boundary','example']:
            assert len(r[prop])==2 and all(r[prop])
        assert r['sources']
    metric_ids={m['id'] for p in json.loads((ROOT/'public/data/dashboard.json').read_text())['pages'] for m in p['metrics']}
    assert metric_ids<={r['id'] for r in rows}
