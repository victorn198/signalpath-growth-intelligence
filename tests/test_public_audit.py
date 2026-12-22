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
    for name in ("scripts/audit-data.py", "pipeline/__main__.py", "sql/extract_ga4.sql",
                 "src/queryMart.ts", "docs/METRIC_CATALOG.md"):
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
