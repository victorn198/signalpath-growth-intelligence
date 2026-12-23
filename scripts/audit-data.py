"""Read-only mart audit; writes only docs/audit-evidence.json.

Run from the repository: .venv/Scripts/python.exe scripts/audit-data.py
Optional authoritative cleaned facts: --events relative/path --products relative/path.
No source or mart is rebuilt. SQL receipts contain no individual user identifiers.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--events', type=Path)
    parser.add_argument('--products', type=Path)
    args = parser.parse_args()
    con = duckdb.connect(':memory:')
    con.execute('SET threads=1')  # deterministic aggregate receipts for the committed report
    receipts = {}

    def query(name, sql):
        cursor = con.execute(sql)
        columns = [column[0] for column in cursor.description]
        result = [dict(zip(columns, row)) for row in cursor.fetchall()]
        receipts[name] = {'sql': sql, 'result': result}
        return result

    def view(name, path):
        con.read_parquet(str(path)).create_view(name)

    def relative(path):
        return Path(path).relative_to(ROOT).as_posix()

    # Fingerprint the public inputs and this audit. Other worktrees and
    # optional fact paths are never discovered, listed, or included in receipts.
    source_files = [ROOT / name for name in (
        'public/data/mart_growth_sessions.parquet', 'public/data/mart_growth_products.parquet',
        'public/data/dashboard.json', 'public/data/mart-manifest.json', 'scripts/audit-data.py')]
    fingerprints = {relative(path): {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'bytes': path.stat().st_size} for path in source_files}
    view('sessions', source_files[0])
    view('products', source_files[1])
    query('schemas', "SELECT table_name,column_name,data_type FROM information_schema.columns WHERE table_name IN ('sessions','products') ORDER BY table_name,ordinal_position")
    query('bounds', 'SELECT \'sessions\' mart,min(event_date) first_date,max(event_date) last_date,count(DISTINCT event_date) active_days,count(*) row_count FROM sessions UNION ALL SELECT \'products\',min(event_date),max(event_date),count(DISTINCT event_date),count(*) FROM products')
    con.execute('CREATE VIEW bounds AS SELECT min(event_date) lo,max(event_date) hi FROM sessions')
    summary = {}
    for window, condition in [('all', 'true'), ('last30', 'event_date BETWEEN hi-29 AND hi'), ('previous30', 'event_date BETWEEN hi-59 AND hi-30')]:
        summary[window] = query(window + '_metrics', f'''SELECT '{window}' window_name,
          count(*) mart_rows,count(DISTINCT user_id) users,
          count(DISTINCT (user_id,session_id)) FILTER(WHERE user_id IS NOT NULL AND session_id IS NOT NULL) sessions,
          count(DISTINCT concat(user_id,'|',session_id)) concat_sessions,
          count(DISTINCT user_id) FILTER(WHERE purchased=1) purchasers,
          count(DISTINCT (user_id,session_id)) FILTER (WHERE purchased=1 AND user_id IS NOT NULL AND session_id IS NOT NULL) purchasing_sessions,
          sum(purchases) diagnostic_purchase_counter,sum(revenue) session_revenue,sum(events) events,
          count(DISTINCT event_date) active_days,
          (SELECT sum(revenue) FROM products,bounds WHERE {condition}) product_revenue,
          (SELECT sum(orders) FROM products,bounds WHERE {condition}) product_order_memberships,
          (SELECT sum(units) FROM products,bounds WHERE {condition}) product_units
          FROM sessions,bounds WHERE {condition}''')[0]
        query(window + '_segment_overlap', f'''WITH scoped AS (SELECT * FROM sessions,bounds WHERE {condition}),
          memberships AS (
          SELECT 'channel' dimension,user_id,count(DISTINCT channel) memberships FROM scoped GROUP BY user_id
          UNION ALL SELECT 'device',user_id,count(DISTINCT device) FROM scoped GROUP BY user_id
          UNION ALL SELECT 'country',user_id,count(DISTINCT country) FROM scoped GROUP BY user_id)
          SELECT dimension,count(*) users,sum(memberships) summed_segment_users,
          count(*) FILTER(WHERE memberships>1) multi_segment_users,
          sum(memberships)-count(*) excess_memberships FROM memberships GROUP BY dimension ORDER BY dimension''')
    query('session_declared_grain_duplicates', '''SELECT count(*) duplicate_groups,coalesce(sum(n-1),0) extra_rows FROM
      (SELECT count(*) n FROM sessions GROUP BY event_date,user_id,session_id,channel,device,country HAVING count(*)>1)''')
    query('product_declared_grain_duplicates', '''SELECT count(*) duplicate_groups,coalesce(sum(n-1),0) extra_rows FROM
      (SELECT count(*) n FROM products GROUP BY event_date,product_type,item_name,channel,device,country HAVING count(*)>1)''')
    query('split_session_revenue', '''WITH grouped AS (SELECT user_id,session_id,count(*) n,
      count(DISTINCT event_date) dates,count(DISTINCT (channel,device,country)) dimensions,
      min(revenue) min_revenue,max(revenue) max_revenue,sum(revenue) total_revenue,
      sum(purchases) purchases FROM sessions GROUP BY user_id,session_id)
      SELECT count(*) session_keys,count(*) FILTER(WHERE n>1) split_keys,
      sum(n-1) extra_rows,count(*) FILTER(WHERE dates>1) multi_day_keys,
      count(*) FILTER(WHERE dimensions>1) multi_dimension_keys,
      count(*) FILTER(WHERE n>1 AND max_revenue<>0) revenue_bearing_split_keys,
      count(*) FILTER(WHERE min_revenue<>max_revenue) nonconstant_revenue_keys,
      sum(total_revenue) stored_revenue,sum(max_revenue) revenue_once_per_key,
      sum(total_revenue-max_revenue) repeated_revenue_excess FROM grouped''')
    query('identity_nulls', '''SELECT count(*) FILTER(WHERE user_id IS NULL) null_users,
      count(*) FILTER(WHERE session_id IS NULL) null_sessions,
      count(*) FILTER(WHERE event_date IS NULL) null_dates,
      count(*) FILTER(WHERE purchased NOT IN (0,1)) invalid_purchase_flags FROM sessions''')
    query('revenue_without_purchase_flags', '''SELECT count(*) row_count,sum(revenue) revenue FROM sessions WHERE revenue<>0 AND purchased=0''')
    query('lagging_scope_anchors', '''WITH anchors AS (
      SELECT 'sessions' mart,channel,device,country,max(event_date) last_date,count(*) row_count FROM sessions GROUP BY ALL
      UNION ALL SELECT 'products',channel,device,country,max(event_date),count(*) FROM products GROUP BY ALL)
      SELECT mart,count(*) scopes,count(*) FILTER(WHERE last_date<hi) lagging_scopes,
      min(last_date) earliest_scope_anchor,max(hi-last_date) max_lag_days FROM anchors,bounds GROUP BY mart''')
    query('anchor_examples', '''WITH anchors AS (SELECT channel,device,country,max(event_date) last_date FROM products GROUP BY ALL)
      SELECT channel,device,country,last_date,hi global_anchor,
      (SELECT max(s.event_date) FROM sessions s WHERE s.channel=a.channel AND s.device=a.device AND s.country=a.country) session_scope_anchor,
      (SELECT sum(p.revenue) FROM products p WHERE p.channel=a.channel AND p.device=a.device AND p.country=a.country AND p.event_date BETWEEN hi-29 AND hi) global_last30_revenue,
      (SELECT sum(p.revenue) FROM products p WHERE p.channel=a.channel AND p.device=a.device AND p.country=a.country AND p.event_date BETWEEN last_date-29 AND last_date) local_last30_revenue
      FROM anchors a,bounds WHERE last_date<hi ORDER BY last_date,channel,device,country LIMIT 5''')
    query('empty_scope', '''SELECT count(*) row_count,count(DISTINCT user_id) users,sum(revenue) revenue,
      min(event_date) local_start,max(event_date) local_end FROM sessions WHERE channel='__audit_absent_scope__' ''')
    query('session_scopes_without_products', '''SELECT count(*) scopes FROM
      (SELECT DISTINCT channel,device,country FROM sessions EXCEPT SELECT DISTINCT channel,device,country FROM products)''')
    query('global_windows', 'SELECT lo,hi,hi-29 last30_start,hi-59 previous30_start,hi-30 previous30_end FROM bounds')
    query('unfiltered_product_anchor_difference', '''SELECT
      (SELECT max(event_date) FROM products) product_anchor,hi global_anchor,
      (SELECT sum(revenue) FROM products WHERE event_date BETWEEN
        (SELECT max(event_date)-29 FROM products) AND (SELECT max(event_date) FROM products)) product_local_last30_revenue,
      (SELECT sum(revenue) FROM products WHERE event_date BETWEEN hi-29 AND hi) product_global_last30_revenue
      FROM bounds''')

    query('purchase_counter_diagnostic', """
      SELECT sum(purchases) counter_sum,
             sum(purchases) FILTER (WHERE purchased=0) counter_on_unflagged_rows,
             count(*) FILTER (WHERE purchased=1 AND purchases=0) flagged_rows_with_zero_counter
      FROM sessions""")
    raw = {'status': 'not_provided', 'facts': {}}
    if (args.events is None) != (args.products is None):
        parser.error('Provide both --events and --products, or neither for a public-mart-only audit.')
    for kind in ('events', 'products'):
        path = getattr(args, kind)
        if path is not None and not path.is_file():
            parser.error(f'The provided {kind} input is not a file.')
        raw['facts'][kind] = {'available': path is not None}
        if path is not None:
            view('raw_' + kind, path)
            with path.open('rb') as source:
                raw['facts'][kind]['sha256'] = hashlib.file_digest(source, 'sha256').hexdigest()

    if all(fact['available'] for fact in raw['facts'].values()):
        raw['status'] = 'provided_not_authenticated'
        for window, condition in [('all', 'true'), ('last30', 'event_date::DATE BETWEEN hi-29 AND hi')]:
            query('raw_' + window, f'''SELECT count(*) events,count(DISTINCT user_id) users,
              count(DISTINCT (user_id,session_id)) FILTER(WHERE user_id IS NOT NULL AND session_id IS NOT NULL) sessions,
              count(DISTINCT user_id) FILTER(WHERE is_purchase) purchasers,
              count(DISTINCT transaction_id) FILTER(WHERE is_purchase) distinct_orders,
              (SELECT sum(item_revenue) FROM raw_products,bounds WHERE is_purchase AND {condition}) revenue
              FROM raw_events,bounds WHERE {condition}''')
        raw['differences'] = []
        for window in ('all','last30'):
            recomputed = receipts['raw_'+window]['result'][0]
            mapping = {'events':'events','users':'users','sessions':'sessions','purchasers':'purchasers','revenue':'product_revenue'}
            for field, public_field in mapping.items():
                actual = recomputed[field] or 0
                published = summary[window][public_field] or 0
                if actual != published:
                    raw['differences'].append({'window':window,'field':field,'source':actual,'published':published})
        raw['status'] = 'mismatch' if raw['differences'] else 'matched_provided_cleaned_facts'
    manifest = json.loads((ROOT / 'public/data/mart-manifest.json').read_text(encoding='utf-8'))
    manifest_checks = []
    for mart, table in [('growth_sessions', 'sessions'), ('growth_products', 'products')]:
        spec = manifest['marts'][mart]
        count = con.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
        size = (ROOT / 'public/data' / spec['file']).stat().st_size
        manifest_checks.append({'mart': mart, 'actual_rows': count, 'declared_rows': spec['rows'],
                                'rows_match': count == spec['rows'], 'bytes_match': size == spec['bytes']})
    split = receipts['split_session_revenue']['result'][0]
    integrity = {
        'manifest_rows_and_bytes': all(check['rows_match'] and check['bytes_match'] for check in manifest_checks),
        'session_grain_unique': receipts['session_declared_grain_duplicates']['result'][0]['extra_rows'] == 0,
        'product_grain_unique': receipts['product_declared_grain_duplicates']['result'][0]['extra_rows'] == 0,
        'required_identities_present': not any(receipts['identity_nulls']['result'][0].values()),
    }
    if 'differences' in raw:
        integrity['provided_facts_match_marts'] = not raw['differences']
    evidence = {'duckdb_version': duckdb.__version__,
                'assessment': 'passed' if all(integrity.values()) else 'failed',
                'scope': 'Independent arithmetic on the supplied Parquet marts; no attribution or causal inference.',
                'inputs': fingerprints, 'raw_sources': raw, 'integrity': integrity,
                'manifest_checks': manifest_checks, 'queries': receipts,
                'limits': ['Agreement between public exports is not independent verification of the raw source.',
                           'The purchase counter is not an order count; distinct transaction IDs are absent from the marts.',
                           'Session revenue is diagnostic; item revenue is the authoritative sales measure.',
                           'Returning users are observed inside the selected window and segment.']}
    output = ROOT / 'docs/audit-evidence.json'
    output.write_text(json.dumps(evidence, indent=2, default=str, ensure_ascii=True) + '\n', encoding='utf-8')
    print(json.dumps({'output': relative(output), 'raw_status': raw['status'], 'summary': summary,
                      'split_session_revenue': split}, indent=2, default=str))
    con.close()
    if not all(integrity.values()):
        raise SystemExit('Audit found a mismatch; inspect the failed checks.')


if __name__ == '__main__':
    main()
