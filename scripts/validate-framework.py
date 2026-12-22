"""Check documentation and manifest structure; this does not execute dashboard SQL."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def main() -> None:
    catalog = (ROOT / "docs/METRIC_CATALOG.md").read_text(encoding="utf-8")
    framework = (ROOT / "docs/ANALYTICS_QUALITY_FRAMEWORK.md").read_text(encoding="utf-8")
    manifest = json.loads((ROOT / "public/data/mart-manifest.json").read_text(encoding="utf-8"))
    required = ["grain", "comparison", "source", "period"]
    missing = [term for term in required if term not in catalog.lower() and term not in framework.lower()]
    require(not missing, f"missing framework concepts: {missing}")
    require("fabricated" in framework.lower() or "synthetic" in framework.lower(),
            "framework must distinguish synthetic baselines")
    require("P1" in framework and "publish" in framework.lower(), "framework lacks release policy")
    require(set(manifest.get("marts", {})) == {"growth_sessions", "growth_products"},
            "manifest must declare both required marts")
    for name, spec in manifest["marts"].items():
        require(spec.get("file") and spec.get("rows") is not None, f"incomplete manifest entry: {name}")
    print("Documentation and manifest checks passed. SQL and browser behavior require their test suites.")


if __name__ == "__main__":
    main()
