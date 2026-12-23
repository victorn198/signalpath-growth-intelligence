import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def test_public_audit_works_in_a_clean_clone_without_discovering_neighbor_files(tmp_path):
    # Old checkouts had machine-local paths in the audit. A broken *fixture*
    # alongside this isolated clone must never be treated as one of its sources.
    project = tmp_path / "sample"
    (project / "docs").mkdir(parents=True)
    for name in ("scripts/audit-data.py",):
        dest = project / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    shutil.copytree(ROOT / "public/data", project / "public/data")
    neighbor = tmp_path / "agent-revenue-lab"
    neighbor.mkdir()
    (neighbor / "fact_events_cleaned.parquet").write_bytes(b"not a real source")
    def run():
        return subprocess.run([sys.executable, "scripts/audit-data.py"], cwd=project,
                              capture_output=True, text=True)
    result = run()
    assert result.returncode == 0, result.stderr
    path = project / "docs/audit-evidence.json"
    first = path.read_bytes()
    report = json.loads(first)
    assert report["raw_sources"]["status"] == "not_provided"
    assert report["queries"]["all_metrics"]["result"][0]["product_revenue"] == 362110
    assert str(tmp_path).encode() not in first
    assert b"agent-revenue-lab" not in first
    assert run().returncode == 0
    assert path.read_bytes() == first


def test_wrong_explicit_facts_fail_instead_of_a_successful_recalculation(tmp_path):
    import duckdb
    project = tmp_path / "sample"
    for d in ["scripts", "docs", "public"]:
        (project / d).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "scripts/audit-data.py", project / "scripts/audit-data.py")
    shutil.copytree(ROOT / "public/data", project / "public/data")
    with duckdb.connect() as con:
        con.execute("copy (select date '2021-01-31' event_date, 'x' user_id, 1 session_id, 't' transaction_id, true is_purchase) to ? (format parquet)", [str(tmp_path/'e.parquet')])
        con.execute("copy (select date '2021-01-31' event_date, 1.23 item_revenue, true is_purchase) to ? (format parquet)", [str(tmp_path/'p.parquet')])
    cmd = [sys.executable, 'scripts/audit-data.py', '--events', str(tmp_path/'e.parquet'), '--products', str(tmp_path/'p.parquet')]
    result = subprocess.run(cmd, cwd=project, capture_output=True, text=True)
    assert result.returncode != 0, "Mismatched raw facts cannot certify a 4,295,584-event snapshot"
    receipt=json.loads((project/'docs/audit-evidence.json').read_text())
    assert receipt['assessment']=='failed'
    assert receipt['raw_sources']['differences']
