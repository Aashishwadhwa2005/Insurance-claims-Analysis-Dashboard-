"""
verify_sql.py
Loads Claims.csv into an in-memory SQLite database and executes:
  - sql/01_schema_and_load.sql
  - sql/02_data_cleaning_validation.sql
  - sql/03_analytical_queries.sql
Prints formatted results to confirm zero SQL errors and exact metrics.
"""

import csv
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "Claims.csv"
SQL_DIR = BASE_DIR / "sql"


def print_table(title: str, cursor: sqlite3.Cursor) -> None:
    rows = cursor.fetchall()
    if not cursor.description:
        return
    headers = [d[0] for d in cursor.description]
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) if rows else len(str(h)) for i, h in enumerate(headers)]
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    print(f"\n=== {title} ===")
    print(sep)
    print("| " + " | ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers)) + " |")
    print(sep)
    for row in rows:
        print("| " + " | ".join(str(val).ljust(widths[i]) for i, val in enumerate(row)) + " |")
    print(sep)


def split_statements(sql_text: str) -> list[str]:
    cleaned_lines = [line for line in sql_text.splitlines() if not line.strip().startswith("--")]
    cleaned = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in cleaned.split(";") if stmt.strip()]


def main() -> None:
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()

    # 1. Schema
    schema_sql = (SQL_DIR / "01_schema_and_load.sql").read_text(encoding="utf-8")
    cur.executescript(schema_sql)

    # Load Claims.csv into stg_claims
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        next(reader)  # skip header
        cur.executemany(
            "INSERT INTO stg_claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            list(reader),
        )
    conn.commit()
    print(f"Loaded {cur.execute('SELECT COUNT(*) FROM stg_claims').fetchone()[0]} rows into stg_claims.")

    # 2. Cleaning & Validation
    val_sql = (SQL_DIR / "02_data_cleaning_validation.sql").read_text(encoding="utf-8")
    for idx, stmt in enumerate(split_statements(val_sql), start=1):
        cur.execute(stmt)
        if stmt.upper().startswith("SELECT"):
            print_table(f"Validation Audit Suite (stmt {idx})", cur)
    conn.commit()

    clean_count = cur.execute("SELECT COUNT(*) FROM vw_claims_clean").fetchone()[0]
    print(f"\nvw_claims_clean row count: {clean_count}")

    # 3. Analytical Queries
    ana_sql = (SQL_DIR / "03_analytical_queries.sql").read_text(encoding="utf-8")
    labels = [
        "Q1: Executive KPI Summary",
        "Q2: Policy-wise Rejection Patterns",
        "Q3: Regional (State-wise) Performance",
        "Q4: Monthly Claim Trends (MoM)",
        "Q5: Policy x State Hotspots (Top 10)",
        "Q6: Pending Claims Backlog",
        "Q7: High-Value Outlier Audit (Top 15)",
    ]
    stmts = split_statements(ana_sql)
    for label, stmt in zip(labels, stmts):
        cur.execute(stmt)
        print_table(label, cur)

    conn.close()
    print("\nALL SQL SCRIPTS EXECUTED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
