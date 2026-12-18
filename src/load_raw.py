"""Load the seven CSV files into the `raw` schema, exactly as published.

Usage: python src/load_raw.py
Every column is loaded as text. Types and missing values are handled in the
dbt staging models, so each cleaning step is visible and tested in SQL.
All seven tables load in one transaction: a failure leaves the old data in place.
"""
import csv
import os
import sys
from pathlib import Path

from psycopg import sql

from db import ROOT, connect

TABLES = {
    "courses": "courses",
    "assessments": "assessments",
    "studentInfo": "student_info",
    "studentRegistration": "student_registration",
    "studentAssessment": "student_assessment",
    "vle": "vle",
    "studentVle": "student_vle",
}


def ensure_database() -> None:
    name = os.getenv("PGDATABASE", "student_retention")
    with connect("postgres", autocommit=True) as conn:
        if not conn.execute("select 1 from pg_database where datname = %s", (name,)).fetchone():
            conn.execute(sql.SQL("create database {}").format(sql.Identifier(name)))
            print(f"Created database {name}")


def load_table(cur, path: Path, table: str) -> int:
    with path.open(encoding="utf-8", newline="") as f:
        columns = next(csv.reader(f))
        target = sql.Identifier("raw", table)
        # cascade also drops the dbt staging views; `dbt build` recreates them.
        cur.execute(sql.SQL("drop table if exists {} cascade").format(target))
        cols = sql.SQL(", ").join(sql.SQL("{} text").format(sql.Identifier(c)) for c in columns)
        cur.execute(sql.SQL("create table {} ({})").format(target, cols))
        f.seek(0)
        with cur.copy(sql.SQL("copy {} from stdin with (format csv, header true)").format(target)) as copy:
            while chunk := f.read(1 << 20):
                copy.write(chunk)
        return cur.rowcount


def main(folder: Path) -> None:
    missing = [name for name in TABLES if not (folder / f"{name}.csv").exists()]
    if missing:
        raise SystemExit(f"Missing files in {folder}: {missing}. Run src/download_data.py first.")
    ensure_database()
    with connect() as conn, conn.cursor() as cur:
        cur.execute("create schema if not exists raw")
        for file, table in TABLES.items():
            print(f"raw.{table}: {load_table(cur, folder / f'{file}.csv', table):,} rows")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "raw" / "oulad")
