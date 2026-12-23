from pathlib import Path
import json,subprocess,sys
import duckdb
import pytest
from quality import verify as v

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize(('mutant','error'),[
    ('nonpurchase_items','purchased-item grain'),
    ('duplicate','session-day grain'),
    ('counter','purchasingSessions'),
    ('lookahead','return trend')
])
def test_independent_oracle_rejects_past_faults(tmp_path,mutant,error):
    with duckdb.connect() as con:
        v.fixture_raw(con);v.build_fixture(con,tmp_path,mutant)
        with pytest.raises(v.Mismatch, match=error):
            v.raw_grains(con)
            v.independent_windows(con,True,mutant)

def test_strict_mode_cannot_pass_without_full_source():
    p=subprocess.run([sys.executable,'quality/verify.py','--require-source'],cwd=ROOT,capture_output=True,text=True)
    assert p.returncode!=0 and 'BLOCKED' in p.stderr

def test_optional_source_gate_validates_provenance_and_fixture_values(tmp_path,monkeypatch):
    with duckdb.connect() as con:
        v.fixture_raw(con);v.build_fixture(con,tmp_path)
        path=tmp_path/'source.parquet'; con.execute('copy (select * exclude(channel) from raw) to ? (format parquet)',[str(path)])
        raw_receipt={'dataset':v.CONTRACT['google_control']['dataset'],'projection_sha256':v.digest(ROOT/'quality/official-export.sql'),'parquet_sha256':v.digest(path),'export_job_id':'synthetic-test-only'}
        receipt=tmp_path/'source.json';receipt.write_text(json.dumps(raw_receipt))
        # This check simulates a full-window export; it is not independent real-source certification.
        monkeypatch.setitem(v.CONTRACT,'dates',['2021-01-01','2021-01-31'])
        assert v.strict_source(con,path,receipt)['scopes']==7
        receipt.write_text(json.dumps({**raw_receipt,'parquet_sha256':'not-the-reviewed-hash'}))
        with pytest.raises(v.Mismatch,match='source.parquet'):v.strict_source(con,path,receipt)
