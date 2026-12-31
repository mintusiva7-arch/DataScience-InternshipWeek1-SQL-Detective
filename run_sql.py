"""CLI runner to execute analytical SQL queries against database/analytics.db."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.database_manager import DatabaseManager
from src.utils import DATABASE_PATH, PROJECT_ROOT, RESULTS_DIR


def run_sql_file(sql_file: Path, limit: int = 50, save_output: bool = False) -> None:
    """Execute a SQL file in read-only mode and print formatted results."""
    resolved_sql = sql_file if sql_file.is_absolute() else (PROJECT_ROOT / sql_file)
    if not resolved_sql.exists():
        raise FileNotFoundError(f"SQL file not found: {resolved_sql}")

    db = DatabaseManager(DATABASE_PATH)
    if not db.exists():
        raise FileNotFoundError(
            "Analytics database not found. Run 'python setup_database.py' first."
        )

    sql_text = resolved_sql.read_text(encoding="utf-8")
    df, elapsed_ms = db.execute_readonly_query(sql_text, max_rows=limit)

    header = f"Query: {resolved_sql.name} | Rows: {len(df)} | Execution time: {elapsed_ms:.2f} ms"
    table_str = df.to_string(index=False) if not df.empty else "(0 rows returned)"
    output = f"{header}\n{'-' * 80}\n{table_str}\n"
    print(output)

    if save_output:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        out_file = RESULTS_DIR / f"{resolved_sql.stem}.txt"
        out_file.write_text(output, encoding="utf-8")
        print(f"Saved output to {out_file}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute a read-only SQL query file.")
    parser.add_argument("sql_path", type=Path, help="Path to the .sql file to execute.")
    parser.add_argument("--limit", type=int, default=50, help="Max rows to print (default: 50).")
    parser.add_argument("--save", action="store_true", help="Save output to results/<query>.txt.")
    args = parser.parse_args()
    run_sql_file(args.sql_path, limit=args.limit, save_output=args.save)


if __name__ == "__main__":
    main()
