"""CLI pipeline to ingest, clean, export, and index Online Retail II data into SQLite."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.data_cleaning import clean_retail_data, export_cleaned_dataset
from src.data_loader import load_dataset, resolve_default_dataset_path
from src.database_manager import DatabaseManager
from src.utils import DATABASE_PATH, PROCESSED_DATA_DIR


def run_pipeline(
    input_path: Path | None = None,
    db_path: Path = DATABASE_PATH,
    export_csv: bool = True,
) -> dict:
    """Execute end-to-end load -> clean -> export -> SQLite build pipeline."""
    if input_path is None:
        resolved_path, mode = resolve_default_dataset_path()
        if resolved_path is None:
            raise FileNotFoundError(
                "No raw or sample dataset found in data/raw/ or data/sample/."
            )
        input_path = resolved_path
    else:
        mode = "custom"

    print(f"Loading dataset ({mode}): {input_path}")
    raw_df, meta = load_dataset(input_path)
    print(f"Loaded {meta['raw_rows']:,} raw rows from {meta['format']} ({meta['sheets']}).")

    print("Cleaning transactions...")
    cleaned_df, report, _ = clean_retail_data(raw_df)
    print(
        f"Cleaned {report.cleaned_total_rows:,} rows "
        f"(duplicates removed: {report.duplicates_removed:,}, "
        f"valid sales: {report.valid_sale_rows:,}, "
        f"cancelled: {report.cancelled_rows:,})."
    )

    if export_csv:
        out_path = export_cleaned_dataset(cleaned_df, output_dir=PROCESSED_DATA_DIR, valid_only=True)
        print(f"Exported cleaned valid sales CSV to {out_path}")

    print(f"Building SQLite analytics database at {db_path}...")
    db = DatabaseManager(db_path)
    build_stats = db.build_database(cleaned_df, report, source_name=input_path.name)
    print(
        f"Database built in {build_stats['elapsed_seconds']}s: "
        f"{build_stats['transactions']:,} transactions indexed."
    )
    return {"metadata": meta, "report": report, "build_stats": build_stats}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SQL Detective retail analytics database.")
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Optional path to .xlsx or .csv file (defaults to data/raw/online_retail_II.xlsx or sample).",
    )
    parser.add_argument(
        "--no-csv",
        action="store_true",
        help="Skip exporting processed CSV to data/processed/.",
    )
    args = parser.parse_args()
    run_pipeline(input_path=args.input, export_csv=not args.no_csv)


if __name__ == "__main__":
    main()
