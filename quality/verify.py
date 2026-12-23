"""Independent verification: official control -> displayed SQL, optional Google event projection -> shipped marts."""
from __future__ import annotations
import argparse, hashlib, json, subprocess
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
import duckdb
import pyarrow as pa

ROOT=Path(__file__).resolve().parents[1]
CONTRACT=json.loads((ROOT/'quality/contract.json').read_text())
def digest(path):
    with path.open('rb') as handle: return hashlib.file_digest(handle,'sha256').hexdigest()
class Mismatch(ValueError): pass

def check(label,actual,expected):
    if actual!=expected: raise Mismatch(f'{label}: got {actual}, expected {expected}')
def rows(con,sql):
    return con.execute(sql).fetchall()
def register(con,marts):
    for name in ['sessions','products']:
        con.read_parquet(str(marts/f'mart_growth_{name}.parquet')).create_view(name,replace=True)
def pin(path,expected):
    actual=digest(path);check(path.name,actual,expected);return actual
def queries(scopes):
    return json.loads(subprocess.check_output(['node','quality/ui-queries.mjs'],cwd=ROOT,input=json.dumps(scopes),text=True))
def app(sql):
    return sql.replace("read_parquet('growth.parquet')","sessions").replace("read_parquet('products.parquet')","products")
def scope(period='',device='',country='',channel=''):
    return dict(period=period or 'all',channel=channel,device=device,country=country)
def vals(con,sql):
    cur=con.execute(sql);return dict(zip([col[0] for col in cur.description],cur.fetchone(),strict=True))

def google_control(con):
    result=vals(con,app(queries([scope()])[0]['current']))
    ctrl=CONTRACT['google_control']
    for metric,key in [('rows','events'),('users','users'),('days','days')]:
        check('Google reference / '+key,result[metric],ctrl[key])
    return {k:int(result[m]) for m,k in [('rows','events'),('users','users'),('days','days')]}

def fixture_raw(con):
    schema=pa.schema([('day',pa.date32()),('uid',pa.string()),('sid',pa.int64()),('device',pa.string()),('country',pa.string()),('channel',pa.string()),('event_name',pa.string()),('txn',pa.string()),('items',pa.list_(pa.struct([('name',pa.string()),('category',pa.string()),('qty',pa.int64()),('usd',pa.decimal128(18,2))])))])
    records=[]
    for day,user,sid,device,country,channel,event,txn,items in json.loads((ROOT/'quality/fixture/events.json').read_text()):
        records.append(dict(day=date.fromisoformat(day),uid=user,sid=sid,device=device,country=country,channel=channel,event_name=event,txn=txn,items=[dict(name=n,category=c,qty=q,usd=Decimal(str(v))) for n,c,q,v in items]))
    con.register('raw',pa.Table.from_pylist(records,schema=schema))

def build_fixture(con,path,mode=''):
    # Adapter to the real production exporter; not used by the independent source oracle.
    from pipeline.export import export_marts
    fields="day event_date,uid user_id,sid session_id,channel marketing_channel,device,country,event_name,txn transaction_id"
    con.execute(f"create view events as select {fields}, event_name='purchase' is_purchase from raw")
    flag="true" if mode=='nonpurchase_items' else "event_name='purchase'"
    con.execute(f"""create view products as select {fields},{flag} is_purchase,
        i.name item_name,i.category product_type,i.qty quantity,i.usd item_revenue
        from raw cross join unnest(items) u(i)""")
    export_marts(con,path)
    con.execute('drop view products')
    register(con,path)
    if mode=='duplicate':
        con.execute('create temp table copied_sessions as select * from sessions')
        con.execute("insert into copied_sessions select * from sessions where events>0 limit 1")
        con.execute('create or replace view sessions as select * from copied_sessions')

def raw_grains(con):
    # Compare each identity/segment, not net totals which can hide cancelling errors.
    # Channel and item taxonomy are not present in the official projection; do not certify them.
    base="""select day,coalesce(device,'Unknown') device,coalesce(country,'Unknown') country,uid,sid,
        count(*) n,coalesce(bool_or(event_name='purchase'),false) p from raw group by all"""
    public="""select event_date,device,country,user_id,session_id,sum(events) n,
        coalesce(bool_or(cast(purchased as boolean)),false) p from sessions group by all"""
    item="""select day,coalesce(device,'Unknown') device,coalesce(country,'Unknown') country,
        coalesce(i.name,'Unknown') item, cast(coalesce(sum(i.usd),0) as decimal(30,2)) usd,coalesce(sum(i.qty),0) units
        from raw cross join unnest(items) u(i) where event_name='purchase' group by all"""
    item_mart="""select event_date,device,country,item_name,cast(coalesce(sum(revenue),0) as decimal(30,2)),coalesce(sum(units),0) from products group by all"""
    for label,a,b in [('source session-day grain',base,public),('source purchased-item grain / USD / units',item,item_mart)]:
        n=rows(con,f'with a as ({a}),b as ({b}) select (select count(*) from (from a except all from b))+(select count(*) from (from b except all from a))')[0][0]
        check(label+' mismatching groups',n,0)

def independent_windows(con,source_with_channel=False,mutant=''):
    minimum,maximum=rows(con,'select min(day),max(day) from raw')[0]
    scopes=[scope(),scope('30'),scope('7'),scope('7',device='mobile'),scope('7',country='BR'),scope('7',device='desktop',country='US'),scope('7',country='__no_such_country__')]
    if source_with_channel: scopes.append(scope('7',channel='paid'))
    checks=0
    for filt,query in zip(scopes,queries(scopes),strict=True):
        lo=minimum if filt['period']=='all' else max(minimum,maximum-timedelta(days=int(filt['period'])-1))
        dates=vals(con,app(query['bounds']))
        check('UI dates',(dates['current_start'],dates['current_end']),(str(lo),str(maximum)))
        clauses=['day between ? and ?']; params=[lo,maximum]
        for dim in ['device','country','channel']:
            if filt[dim]: clauses.append('coalesce('+dim+",'Unknown')=?"); params.append(filt[dim])
        con.execute('create or replace temp table scoped as select * from raw where '+' and '.join(clauses),params)
        # Distinct tuples as grouped sets, never SUM(daily distincts).
        facts=vals(con,"""with u as (select uid,count(distinct day) as active_dates,bool_or(event_name='purchase') buyer from scoped where uid is not null group by uid),
          s as (select uid,sid,bool_or(event_name='purchase') bought from scoped where uid is not null and sid is not null group by uid,sid)
          select (select count(*) from scoped) as "rows",(select count(*) from s) sessions,
          (select count(*) from s where bought) purchasingSessions,(select count(*) from u) users,
          (select count(*) from u where buyer) purchasers,(select count(*) from u where active_dates>1) returningUsers,
          (select count(distinct day) from scoped) AS days""")
        sql=query['current']
        if mutant=='counter': sql=sql.replace("count(distinct (user_id,session_id)) filter(where purchased and user_id is not null and session_id is not null)::double purchasingSessions","coalesce(sum(purchases),0)::double purchasingSessions")
        actual=vals(con,app(sql))
        for key,want in facts.items(): check(f'{filt} / {key}',actual[key],want);checks+=1
        item=vals(con,"""select cast(coalesce(sum(i.usd),0) as decimal(30,2)) productRevenue, coalesce(sum(i.qty),0) productUnits from scoped cross join unnest(items) it(i) where event_name='purchase'""")
        actual_item=vals(con,app(query['productCurrent']))
        for key,want in item.items():check(f'{filt} / {key}',Decimal(str(actual_item[key])),Decimal(str(want)));checks+=1
        # Using LAG on distinct person-dates proves first-day non-lookahead; no sharing app logic.
        trend=dict(rows(con,"""with ud as (select distinct day,uid from scoped where uid is not null), lagged as (select day,lag(day) over(partition by uid order by day) as prev_date from ud)
              select day,count(*) from lagged where prev_date is not null group by day"""))
        expected=[(str(lo+timedelta(days=i)),trend.get(lo+timedelta(days=i),0)) for i in range(1+(maximum-lo).days)]
        sql=query['trend'] if mutant!='lookahead' else query['trend'].replace('event_date>first_day','event_date>=first_day')
        check(f'{filt} / return trend',rows(con,app(sql)),expected);checks+=1
    return {'scopes':len(scopes),'comparisons':checks}

def strict_source(con,path,manifest):
    m=json.loads(manifest.read_text())
    check('source table',m['dataset'],CONTRACT['google_control']['dataset'])
    check('reviewed projection hash',m['projection_sha256'],digest(ROOT/'quality/official-export.sql'))
    pin(path,m['parquet_sha256'])
    if not m.get('export_job_id'):raise Mismatch('Missing export_job_id in independently obtained source receipt')
    con.read_parquet(str(path)).create_view('raw',replace=True)
    check('full official inclusive dates',[str(d) for d in rows(con,'select min(day),max(day) from raw')[0]],CONTRACT['dates'])
    raw_grains(con)
    return {'status':'matched_supplied_event_projection','input_sha256':m['parquet_sha256'],'job':m['export_job_id'],**independent_windows(con)}

def main():
    import sys
    sys.path.insert(0,str(ROOT))
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-source',action='store_true');parser.add_argument('--raw-parquet',type=Path);parser.add_argument('--source-receipt',type=Path);parser.add_argument('--output',type=Path)
    a=parser.parse_args()
    if bool(a.raw_parquet)!=bool(a.source_receipt):parser.error('Supply both --raw-parquet and --source-receipt')
    if a.require_source and not a.raw_parquet:parser.error('full-source verification BLOCKED: no reviewed event-level export and receipt')
    anchor=CONTRACT['google_control']
    pin(ROOT/'quality/evidence/google-ga4-reference.png',anchor['image_sha256'])
    marts=ROOT/'public/data'
    pins={k:pin(marts/f'mart_growth_{k}.parquet',CONTRACT['marts'][k+'_sha256']) for k in ('sessions','products')}
    with duckdb.connect() as con:
        register(con,marts)
        report={'contract_version':CONTRACT['version'],'official_reference':google_control(con),'google_image_sha256':anchor['image_sha256'],'marts_sha256':pins,'full_raw_source':{'status':'not_supplied_not_verified'}}
        if a.raw_parquet:report['full_raw_source']=strict_source(con,a.raw_parquet,a.source_receipt)
    with TemporaryDirectory() as temp,duckdb.connect() as con:
        fixture_raw(con);build_fixture(con,Path(temp));raw_grains(con)
        report['synthetic_fixture']={'status':'passed_not_real_source','fixture_sha256':digest(ROOT/'quality/fixture/events.json'),**independent_windows(con,True)}
    report['not_certified']=CONTRACT['not_certifiable_from_marts']
    result=json.dumps(report,indent=2,sort_keys=True)+'\n'
    if a.output:a.output.write_text(result)
    print(result,end='')

if __name__=='__main__':main()
