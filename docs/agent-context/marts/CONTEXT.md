# Marts: preserve the grain of the public GA4 export

**Inputs.** For investigation, use the checked-in [public data](../../../public/data/) and [data model](../../DATA_MODEL.md). Rebuilding is a different task: the [Python CLI](../../../pipeline/__main__.py) needs cleaned events and products Parquet inputs. The [BigQuery extraction SQL](../../../sql/extract_ga4.sql) and [dbt project](../../../dbt_project.yml) document other modeling work; neither needs credentials for local snapshot validation.

**Process.** Inspect input grain before changing joins. Session rows include day and may repeat a user/session over multiple days. Use the products mart for revenue; do not force the session revenue to agree by changing the denominator. For an intentional rebuild, supply the two source paths to `python -m pipeline build --events PATH --products PATH`; the command rewrites the published snapshot.

**Outputs.** Review the two Parquet files, [manifest](../../../public/data/mart-manifest.json) and [dashboard metadata](../../../public/data/dashboard.json) together. The [audit program](../../../scripts/audit-data.py) produces the audit evidence; reconcile any changed grain or coverage in the [post-export notes](../../POST_EXPORT_RECONCILIATION.md).

**Check.** From the root, run `python -m pipeline validate`, `python scripts/validate-framework.py` and `python -m pytest -q tests/test_pipeline.py tests/test_framework.py`. A schema, budget or required-period failure blocks handoff to the [browser contract](../experience/CONTEXT.md). Only refresh audit products when actually auditing a new snapshot.
