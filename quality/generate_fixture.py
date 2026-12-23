"""Create disposable synthetic Parquets for browser regression tests, never a deployment."""
from pathlib import Path
import sys
import duckdb
from quality.verify import fixture_raw, build_fixture

if __name__=='__main__':
    dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True)
    if any(dest.iterdir()): raise SystemExit('Fixture output must be empty')
    with duckdb.connect() as con:
        fixture_raw(con);build_fixture(con,dest)
