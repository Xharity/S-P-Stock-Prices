"""Build the S&P 500 Stock Prices database in DuckDB.

Stages the raw daily prices, loads the model tables with SQL, creates the analysis views
and runs the data quality checks. The build stops if a blocking check fails.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "S&P 500 Stock Prices 2014-2017.csv"
DB = ROOT / "data" / "sp500.duckdb"
SQL = ROOT / "sql"

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("build")


def main() -> int:
    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    con.execute((SQL / "01_create_schema.sql").read_text())
    con.execute("INSERT INTO stg_prices SELECT * FROM read_csv_auto(?, header = true)", [str(RAW)])
    log.info("staged %s price rows", con.execute("SELECT COUNT(*) FROM stg_prices").fetchone()[0])
    for name in ("02_load_from_staging.sql", "03_analysis_views.sql"):
        con.execute((SQL / name).read_text())
    failed = 0
    for level, check, issues in con.execute((SQL / "04_data_quality_checks.sql").read_text()).fetchall():
        log.info("%-8s %-48s %s", level, check, issues)
        if level == "Blocking" and issues:
            failed += 1
    con.close()
    if failed:
        log.error("%s blocking check(s) failed", failed)
        return 1
    log.info("database written to %s", DB.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
