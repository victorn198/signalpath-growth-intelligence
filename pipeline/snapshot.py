"""Snapshot contract: filenames and analytical grain belong to this code, never to a manifest path."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import duckdb

PAGE_IDS = ("executive", "funnel", "acquisition", "products", "retention", "trust")
LAYOUT = Path(__file__).with_name("presentation.json")
REFERENCE = Path(__file__).with_name("reference-export.json")


@dataclass(frozen=True)
class Mart:
    columns: tuple[str, ...]
    grain: str
    keys: tuple[str, ...]
    measures: tuple[str, ...]
    budget: int
    pages: tuple[str, ...]


SESSIONS = ("event_date", "user_id", "session_id", "channel", "device", "country")
PRODUCTS = ("event_date", "product_type", "item_name", "channel", "device", "country")
MARTS = {
    "growth_sessions": Mart(
        SESSIONS + ("events", "purchased", "purchases", "revenue"),
        "session-day-channel-device-country",
        SESSIONS,
        ("events", "purchases", "revenue"),
        8_000_000,
        PAGE_IDS,
    ),
    "growth_products": Mart(
        PRODUCTS + ("revenue", "units", "orders"),
        "day-product-channel-device-country",
        PRODUCTS,
        ("revenue", "units", "orders"),
        500_000,
        PAGE_IDS,
    ),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def require(ok, message):
    if not ok:
        raise ValueError(message)


def mart_path(directory, name):
    return directory / f"mart_{name}.parquet"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def register(con, directory):
    for name in MARTS:
        path = mart_path(directory, name)
        require(path.is_file(), f"Missing published mart: {path.name}")
        con.from_parquet(str(path)).create_view(name)


def manifest_for(con, directory, provenance):
    specs = {}
    for name, mart in MARTS.items():
        path = mart_path(directory, name)
        specs[name] = {
            "file": path.name,
            "pages": list(mart.pages),
            "grain": mart.grain,
            "columns": list(mart.columns),
            "rows": con.execute(f"select count(*) from {name}").fetchone()[0],
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "source": provenance[name]["source"],
            "snapshot": provenance[name]["load"],
            "load": "browser queries on all six pages",
        }
    return {"version": 1, "marts": specs}


def facts(con):
    start, end, events = con.execute(
        "select min(event_date),max(event_date),sum(events) from growth_sessions"
    ).fetchone()
    require(
        start is not None and events > 0,
        "The sessions mart has no modeled event coverage",
    )
    return f"{start} — {end}", int(events)


def dashboard_for(con, *, source, built_at, funnel):
    period, events = facts(con)

    def options(key, limit=False):
        sql = (
            f"select {key} from growth_sessions group by 1 order by sum(events) desc, 1 limit 20"
            if limit
            else f"select distinct {key} from growth_sessions order by 1"
        )
        return [row[0] for row in con.execute(sql).fetchall()]

    pages = read_json(LAYOUT)
    for page in pages:
        page["detail"] = funnel if page["id"] == "funnel" else []
    return {
        "meta": {
            "source": source,
            "period": period,
            "builtAt": built_at,
            "rows": events,
            "limitations": {
                "en": "Historical, obfuscated GA4 sample; source event volume is represented by the sessions mart, not its row count. Intermediate event audiences are independent, full-history references, not ordered or filtered journeys.",
                "pt": "Amostra histórica e ofuscada do GA4. Eventos da fonte são a soma do volume no mart de sessões, não sua contagem de linhas. As audiências intermediárias são referências independentes do período completo, não jornadas ordenadas ou filtradas.",
            },
        },
        "filters": {
            "channels": options("channel"),
            "devices": options("device"),
            "countries": options("country", True),
        },
        "pages": pages,
    }


def validate_snapshot(directory: Path):
    manifest = read_json(directory / "mart-manifest.json")
    data = read_json(directory / "dashboard.json")
    require(
        manifest.get("version") == 1 and set(manifest.get("marts", {})) == set(MARTS),
        "Expected both registered marts",
    )
    with duckdb.connect() as con:
        register(con, directory)
        for name, mart in MARTS.items():
            spec = manifest["marts"][name]
            file = mart_path(directory, name)
            fields = [r[0] for r in con.execute(f"describe {name}").fetchall()]
            require(
                spec.get("file") == file.name
                and spec.get("grain") == mart.grain
                and spec.get("pages") == list(mart.pages),
                f"Wrong identity/grain/page contract for {name}",
            )
            require(
                fields == list(mart.columns) == spec.get("columns"),
                f"Wrong columns for {name}",
            )
            require(
                file.stat().st_size == spec.get("bytes")
                and file.stat().st_size <= mart.budget,
                f"Wrong size for {name}",
            )
            require(sha256(file) == spec.get("sha256"), f"Wrong SHA-256 for {name}")
            keys = ",".join(mart.keys)
            # The official export legitimately has null product_type (unknown), not null item identities.
            nonnull = " OR ".join(
                f"{k} is null" for k in mart.keys if k != "product_type"
            )
            bad = " OR ".join(
                f"{v} is null OR not isfinite({v}) OR {v}<0" for v in mart.measures
            )
            count, unique, invalid = con.execute(
                f"select count(*),count(distinct ({keys})),count(*) filter(where {nonnull} OR {bad}) from {name}"
            ).fetchone()
            require(
                type(spec.get("rows")) is int and count == spec["rows"],
                f"Wrong row count for {name}",
            )
            require(
                count == unique and invalid == 0,
                f"Duplicate grain, missing key or invalid measure in {name}",
            )
        invalid = con.execute(
            "select count(*) from growth_sessions where purchased is null or cast(purchased as integer) not in (0,1) or events<=0"
        ).fetchone()[0]
        require(not invalid, "Invalid session activity")
        period, events = facts(con)
        require(
            data["meta"].get("period") == period and data["meta"].get("rows") == events,
            "Dashboard period or represented event count differs from sessions",
        )
        outside = con.execute(
            "select count(*) from growth_products where event_date not between (select min(event_date) from growth_sessions) and (select max(event_date) from growth_sessions)"
        ).fetchone()[0]
        require(not outside, "Product dates are outside event coverage")
        require(
            [p["id"] for p in data["pages"]] == list(PAGE_IDS),
            "Expected the six distinct pages",
        )
        for page in data["pages"]:
            require(
                page["metrics"]
                and all(
                    "value" not in m and "previous" not in m for m in page["metrics"]
                ),
                "Use live mart KPIs, not stale fallback values",
            )
            require(
                "trend" not in page
                and "breakdown" not in page
                and (page["id"] == "funnel" or not page["detail"]),
                "Only independent full-history event evidence belongs in metadata",
            )
        ref = read_json(REFERENCE)
        if data["meta"].get("source") == ref["source"]:
            for name, identity in ref["provenance"].items():
                require(
                    manifest["marts"][name].get("sha256") == identity["sha256"],
                    "Reference export checksum does not match its preserved source",
                )
            expected = dashboard_for(
                con,
                source=ref["source"],
                built_at=ref["builtAt"],
                funnel=ref["funnelDetail"],
            )
            require(
                data == expected,
                "Archived dashboard metadata is not reproducible from the reference export",
            )
    return events
