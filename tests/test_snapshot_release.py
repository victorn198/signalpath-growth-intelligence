from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from pipeline import __main__ as pipeline

SOURCE = Path(__file__).resolve().parents[1]
FILES = (
    "dashboard.json",
    "mart_growth_sessions.parquet",
    "mart_growth_products.parquet",
    "mart-manifest.json",
)


def snapshot(tmp_path, monkeypatch):
    root = tmp_path / "project"
    out = root / "public" / "data"
    out.mkdir(parents=True)
    (root / "data").mkdir()
    for file in FILES:
        shutil.copy2(SOURCE / "public" / "data" / file, out / file)
    monkeypatch.setattr(pipeline, "ROOT", root)
    return out


@pytest.mark.parametrize(
    "fault",
    [
        "missing_sessions",
        "rows",
        "bytes",
        "columns",
        "dashboard_count",
        "duplicated_page",
    ],
)
def test_public_validator_rejects_drift(tmp_path, monkeypatch, fault):
    out = snapshot(tmp_path, monkeypatch)
    path = out / "mart-manifest.json"
    if fault in {"dashboard_count", "duplicated_page"}:
        path = out / "dashboard.json"
    doc = json.loads(path.read_text())
    if fault == "missing_sessions":
        del doc["marts"]["growth_sessions"]
        (out / "mart_growth_sessions.parquet").unlink()
    elif fault in {"rows", "bytes"}:
        doc["marts"]["growth_products"][fault] += 1
    elif fault == "columns":
        doc["marts"]["growth_sessions"]["columns"].append("imaginary")
    elif fault == "dashboard_count":
        doc["meta"]["rows"] += 1
    else:
        doc["pages"][-1] = doc["pages"][0]
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        pipeline.validate()


def raw_inputs(root, *, bad_products=False):
    events, products = root / "events.parquet", root / "products.parquet"
    with duckdb.connect() as con:
        con.execute(
            """
            copy (select cast(day as timestamp) event_date, u user_id, s session_id, 'organic' marketing_channel,
            'desktop' device,'BR' country,true is_purchase,t transaction_id, 'purchase' event_name
            from (values ('2021-01-01','a-b','c','t1'),('2021-01-02','a','b-c','t2')) t(day,u,s,t)) to ? (format parquet)
        """,
            [str(events)],
        )
        excl = "exclude (country)" if bad_products else ""
        con.execute(
            f"""copy (select * {excl}, 10 item_revenue,'shirt' product_type,'Shirt' item_name,
                     1 quantity from read_parquet($1)) to $2 (format parquet)""",
            [str(events), str(products)],
        )
    return events, products


def test_failed_clean_input_build_preserves_preceding_snapshot(tmp_path, monkeypatch):
    out = snapshot(tmp_path, monkeypatch)
    db = pipeline.ROOT / "data/signalpath.duckdb"
    with duckdb.connect(str(db)) as con:
        con.execute("create table prior as select 1 as n")
    before = {
        p.name: p.read_bytes() for p in [db, *(out / filename for filename in FILES)]
    }
    events, products = raw_inputs(tmp_path, bad_products=True)
    with pytest.raises((ValueError, duckdb.Error)):
        pipeline.build(events, products)
    assert before == {
        p.name: p.read_bytes() for p in [db, *(out / filename for filename in FILES)]
    }


def test_canonical_metadata_has_no_static_kpi_fallback():
    info = json.loads((SOURCE / "public/data/dashboard.json").read_text())
    assert all(
        "value" not in m and "previous" not in m
        for p in info["pages"]
        for m in p["metrics"]
    )
    assert all("trend" not in p and "breakdown" not in p for p in info["pages"])
    assert info["meta"]["rows"] == 4_295_584
    assert all(not p["detail"] for p in info["pages"] if p["id"] != "funnel")
    assert len(next(p for p in info["pages"] if p["id"] == "funnel")["detail"]) == 5


def test_optimized_python_still_rejects_bad_snapshot(tmp_path, monkeypatch):
    out = snapshot(tmp_path, monkeypatch)
    (out / "mart-manifest.json").write_text('{"version":1,"marts":{}}')
    code = "import sys; from pathlib import Path; from pipeline import __main__ as p; p.ROOT=Path(sys.argv[1]); p.validate()"
    result = subprocess.run(
        [sys.executable, "-O", "-c", code, str(pipeline.ROOT)],
        cwd=SOURCE,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0, result.stdout


def test_archived_evidence_is_pinned_not_filtered_or_fabricated(tmp_path, monkeypatch):
    out = snapshot(tmp_path, monkeypatch)
    before = {p.name: p.read_bytes() for p in out.glob("*")}
    pipeline.refresh_reference()
    assert before == {p.name: p.read_bytes() for p in out.glob("*")}
    doc = json.loads((out / "dashboard.json").read_text())
    page = next(p for p in doc["pages"] if p["id"] == "funnel")
    page["detail"][0]["users"] += 1
    (out / "dashboard.json").write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="not reproducible"):
        pipeline.validate()


def test_clean_rebuild_in_path_with_apostrophe_keeps_separate_session_keys(
    tmp_path, monkeypatch
):
    root = tmp_path / "Victor's checkout"
    root.mkdir()
    monkeypatch.setattr(pipeline, "ROOT", root)
    events, products = raw_inputs(root)
    pipeline.build(events, products)
    pipeline.validate()
    out = root / "public/data"
    with duckdb.connect() as con:
        assert con.execute(
            """
            select count(distinct (user_id,session_id)),sum(events),sum(revenue)
            from read_parquet(?)""",
            [str(out / "mart_growth_sessions.parquet")],
        ).fetchone() == (2, 2, 20)
    refs = {p.name: p.read_bytes() for p in out.iterdir()}
    with pytest.raises(ValueError, match="pinned BigQuery export"):
        pipeline.refresh_reference()
    assert refs == {p.name: p.read_bytes() for p in out.iterdir()}


def test_changed_parquet_bytes_rejected_when_row_count_and_size_match(
    tmp_path, monkeypatch
):
    out = snapshot(tmp_path, monkeypatch)
    path = out / "mart_growth_products.parquet"
    # The embedded compression payload is not trusted just because size/metadata still match.
    body = bytearray(path.read_bytes())
    body[100] ^= 1
    path.write_bytes(body)
    with pytest.raises(ValueError, match="SHA-256"):
        pipeline.validate()


def test_rebuild_preserves_other_private_dbt_tables_and_views(tmp_path, monkeypatch):
    out = snapshot(tmp_path, monkeypatch)
    db = pipeline.ROOT / "data/signalpath.duckdb"
    with duckdb.connect(str(db)) as conn:
        conn.execute("create table local_dbt_result as select 'existing' result")
    sources = raw_inputs(tmp_path)
    pipeline.build(*sources)
    pipeline.build(*sources)
    with duckdb.connect(str(db), read_only=True) as conn:
        assert conn.execute("select result from local_dbt_result").fetchone() == (
            "existing",
        )
        assert conn.execute("select count(*) from events").fetchone() == (2,)
    assert (out / "mart-manifest.json").is_file()
