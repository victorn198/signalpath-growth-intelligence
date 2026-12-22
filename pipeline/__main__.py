from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import duckdb

from .export import export_marts
from .publish import publish_files, writer_lock
from .snapshot import (
    MARTS,
    REFERENCE,
    dashboard_for,
    manifest_for,
    mart_path,
    read_json,
    register,
    require,
    sha256,
    validate_snapshot,
    write_json,
)

ROOT = Path(__file__).resolve().parents[1]


def inspect(path: Path) -> None:
    with duckdb.connect() as con:
        print(
            json.dumps(
                con.execute(
                    "describe select * from read_parquet(?)", [str(path)]
                ).fetchall(),
                indent=2,
                default=str,
            )
        )


def _journey(con):
    q = con.execute("""
        select event_name as stage, count(distinct user_id) as users,
        round(100.0*count(distinct user_id)/(select count(distinct user_id) from events),1) as reach_pct
        from events where event_name in ('session_start','view_item','add_to_cart','begin_checkout','purchase')
        group by event_name order by case event_name when 'session_start' then 1 when 'view_item' then 2
            when 'add_to_cart' then 3 when 'begin_checkout' then 4 else 5 end
    """)
    keys = [col[0] for col in q.description]
    return [dict(zip(keys, row, strict=True)) for row in q.fetchall()]


def _metadata(con, json_dir, parquet_dir, *, source, built_at, funnel, provenance):
    register(con, parquet_dir)
    write_json(
        json_dir / "dashboard.json",
        dashboard_for(con, source=source, built_at=built_at, funnel=funnel),
    )
    write_json(
        json_dir / "mart-manifest.json", manifest_for(con, parquet_dir, provenance)
    )


def refresh_reference():
    """Regenerate descriptions for the immutable checked-in export, never infer intermediate event audiences."""
    out = ROOT / "public/data"
    ref = read_json(REFERENCE)
    with writer_lock(out / ".signalpath.lock"), TemporaryDirectory(dir=out) as temp:
        stage = Path(temp)
        for name, anchor in ref["provenance"].items():
            src = mart_path(out, name)
            require(
                sha256(src) == anchor["sha256"],
                "Archived journey evidence only applies to the pinned BigQuery export",
            )
            # Validate the exact original bytes with staged new JSON; do not edit the marts.
            copyfile(src, mart_path(stage, name))
        with duckdb.connect() as con:
            _metadata(
                con,
                stage,
                stage,
                source=ref["source"],
                built_at=ref["builtAt"],
                funnel=ref["funnelDetail"],
                provenance=ref["provenance"],
            )
        validate_snapshot(stage)
        publish_files(
            [
                (stage / name, out / name)
                for name in ("dashboard.json", "mart-manifest.json")
            ]
        )
    print("Reference metadata regenerated from the two pinned BigQuery export marts.")


def build(events: Path, products: Path) -> None:
    for role, path in (("events", events), ("products", products)):
        if not path.is_file():
            raise SystemExit(
                f"Missing cleaned {role} Parquet: {path}. Supply --events / --products; use 'validate' to check the shipped export without raw data."
            )
    out, dbdir = ROOT / "public/data", ROOT / "data"
    out.mkdir(parents=True, exist_ok=True)
    dbdir.mkdir(parents=True, exist_ok=True)
    with (
        writer_lock(out / ".signalpath.lock"),
        TemporaryDirectory(dir=out) as tmp,
        TemporaryDirectory(dir=dbdir) as dbtmp,
    ):
        stage, db = Path(tmp), Path(dbtmp) / "signalpath.duckdb"
        existing = dbdir / db.name
        if existing.exists():
            # Extend the same private dbt database; don't discard unrelated local models.
            with duckdb.connect(str(existing), read_only=True):
                require(
                    not Path(str(existing) + ".wal").exists(),
                    "Checkpoint and close the private database before rebuilding",
                )
                copyfile(existing, db)
        with duckdb.connect(str(db)) as con:
            for name, source in (("events", events), ("products", products)):
                # DuckDB stores these private local views for the optional dbt workflow.
                escaped = source.resolve().as_posix().replace("'", "''")
                con.execute(
                    f"create or replace view {name} as select * from read_parquet('{escaped}')"
                )
            funnel = _journey(con)
            export_marts(con, stage)
            con.execute("checkpoint")
        with duckdb.connect() as con:
            _metadata(
                con,
                stage,
                stage,
                source="GA4 cleaned event and product facts",
                built_at=datetime.now(UTC).date().isoformat(),
                funnel=funnel,
                provenance={
                    name: {
                        "source": "Local cleaned GA4 event and product facts",
                        "load": "Python/DuckDB rebuild",
                    }
                    for name in MARTS
                },
            )
        represented = validate_snapshot(stage)
        publish_files(
            [
                (db, dbdir / db.name),
                *((mart_path(stage, n), mart_path(out, n)) for n in MARTS),
                (stage / "dashboard.json", out / "dashboard.json"),
                (stage / "mart-manifest.json", out / "mart-manifest.json"),
            ]
        )
    print(
        f"Published and validated the snapshot representing {represented:,} source events."
    )


def validate():
    represented = validate_snapshot(ROOT / "public/data")
    print(
        f"SignalPath validation passed: two marts, six pages, {represented:,} represented source events"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Build, inspect and verify a static GA4 mart snapshot"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inspect").add_argument("path", type=Path)
    build_parser = sub.add_parser("build")
    build_parser.add_argument(
        "--events",
        type=Path,
        default=Path(
            os.getenv(
                "GA4_EVENTS_PARQUET", ROOT / "data/raw/fact_events_cleaned.parquet"
            )
        ),
    )
    build_parser.add_argument(
        "--products",
        type=Path,
        default=Path(
            os.getenv(
                "GA4_PRODUCTS_PARQUET", ROOT / "data/raw/fact_product_cleaned.parquet"
            )
        ),
    )
    sub.add_parser("validate")
    sub.add_parser(
        "refresh-reference",
        help="regenerate the JSON for the pinned official export; no raw lookup or network",
    )
    args = parser.parse_args()
    if args.command == "inspect":
        inspect(args.path)
    elif args.command == "build":
        build(args.events, args.products)
    elif args.command == "refresh-reference":
        refresh_reference()
    else:
        validate()


if __name__ == "__main__":
    main()
