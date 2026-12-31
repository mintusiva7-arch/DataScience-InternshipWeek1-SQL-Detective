"""Retail transaction data cleaning, deduplication, validation, and feature engineering."""

from __future__ import annotations

import gc
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from src.utils import NON_MERCHANDISE_CODES, PROCESSED_DATA_DIR, REQUIRED_COLUMNS

CLEANED_COLUMNS = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Revenue",
    "Customer ID",
    "Country",
    "is_cancelled",
    "is_service_item",
    "is_valid_sale",
    "invoice_year",
    "invoice_month",
]


@dataclass
class CleaningReport:
    """Structured audit summary produced during data cleaning."""

    raw_rows: int = 0
    duplicates_removed: int = 0
    invalid_dates_removed: int = 0
    invalid_numeric_removed: int = 0
    missing_description_filled: int = 0
    missing_customer_id_count: int = 0
    cancelled_rows: int = 0
    negative_or_zero_qty_rows: int = 0
    invalid_price_rows: int = 0
    service_item_rows: int = 0
    valid_sale_rows: int = 0
    cleaned_total_rows: int = 0
    gross_valid_revenue: float = 0.0
    cancelled_revenue: float = 0.0
    net_revenue: float = 0.0
    date_min: str = ""
    date_max: str = ""

    def to_dict(self) -> dict:
        """Convert report to a serializable dictionary."""
        return asdict(self)


def _normalize_customer_id(series: pd.Series) -> pd.Series:
    """Convert Customer ID values (including floats like 13085.0) into clean strings or None."""
    str_vals = series.astype(str).str.strip()
    invalid_mask = (
        series.isna()
        | str_vals.isin(["", "nan", "NaN", "None", "none", "NULL", "null", "<NA>"])
    )
    cleaned = str_vals.str.replace(r"\.0$", "", regex=True)
    return cleaned.where(~invalid_mask, other=None)


def clean_retail_data(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningReport, pd.DataFrame]:
    """Clean raw retail transactions while preserving cancellation and anomaly diagnostics.

    Returns:
        cleaned_df: Deduplicated, type-safe transactions with Revenue & quality flags.
        report: CleaningReport summarizing every transformation step.
        duplicate_sample: Up to 500 exact duplicate rows detected in raw data.
    """
    if df is None or df.empty:
        empty_clean = pd.DataFrame(columns=CLEANED_COLUMNS)
        empty_dups = pd.DataFrame(columns=REQUIRED_COLUMNS)
        return empty_clean, CleaningReport(), empty_dups

    report = CleaningReport(raw_rows=len(df))

    # Work on a shallow copy with canonical columns only.
    work = df[[col for col in REQUIRED_COLUMNS if col in df.columns]].copy()

    # 1. Detect exact duplicates before mutating strings/types.
    dup_mask = work.duplicated(keep="first")
    report.duplicates_removed = int(dup_mask.sum())
    duplicate_sample = work.loc[dup_mask].head(500).copy()
    if report.duplicates_removed > 0:
        work = work.loc[~dup_mask].copy()

    # 2. Parse InvoiceDate cleanly.
    work["InvoiceDate"] = pd.to_datetime(work["InvoiceDate"], errors="coerce")
    bad_dates = work["InvoiceDate"].isna()
    report.invalid_dates_removed = int(bad_dates.sum())
    if report.invalid_dates_removed > 0:
        work = work.loc[~bad_dates].copy()

    # 3. Coerce numeric Quantity and Price.
    work["Quantity"] = pd.to_numeric(work["Quantity"], errors="coerce")
    work["Price"] = pd.to_numeric(work["Price"], errors="coerce")
    bad_numeric = work["Quantity"].isna() | work["Price"].isna()
    report.invalid_numeric_removed = int(bad_numeric.sum())
    if report.invalid_numeric_removed > 0:
        work = work.loc[~bad_numeric].copy()

    if work.empty:
        empty_clean = pd.DataFrame(columns=CLEANED_COLUMNS)
        return empty_clean, report, duplicate_sample

    work["Quantity"] = work["Quantity"].round().astype("int64")
    work["Price"] = work["Price"].astype("float64").round(4)

    # 4. Standardize text identifiers.
    work["Invoice"] = work["Invoice"].fillna("UNKNOWN").astype(str).str.strip()
    work["StockCode"] = (
        work["StockCode"].fillna("UNKNOWN").astype(str).str.strip().str.upper()
    )
    work["Country"] = (
        work["Country"]
        .fillna("Unspecified")
        .astype(str)
        .str.strip()
        .replace({"": "Unspecified", "nan": "Unspecified", "None": "Unspecified"})
    )

    # 5. Clean Description: backfill missing descriptions from known StockCode descriptions.
    desc = work["Description"].astype(str).str.strip()
    missing_desc_mask = (
        work["Description"].isna() | desc.isin(["", "nan", "NaN", "None", "<NA>"])
    )
    report.missing_description_filled = int(missing_desc_mask.sum())

    if report.missing_description_filled > 0:
        valid_desc = work.loc[~missing_desc_mask, ["StockCode"]].assign(
            _desc=desc.loc[~missing_desc_mask]
        )
        stock_desc_map = (
            valid_desc.groupby("StockCode")["_desc"].first().to_dict()
            if not valid_desc.empty
            else {}
        )
        filled_desc = work.loc[missing_desc_mask, "StockCode"].map(stock_desc_map)
        desc = desc.where(~missing_desc_mask, filled_desc.fillna("Unknown Description"))

    work["Description"] = desc

    # 6. Normalize Customer ID (nullable string).
    work["Customer ID"] = _normalize_customer_id(work["Customer ID"])
    report.missing_customer_id_count = int(work["Customer ID"].isna().sum())

    # 7. Flag cancellations, non-merchandise service items, and invalid quantities/prices.
    work["is_cancelled"] = work["Invoice"].str.upper().str.startswith("C")
    work["is_service_item"] = work["StockCode"].isin(NON_MERCHANDISE_CODES)
    non_pos_qty = work["Quantity"] <= 0
    invalid_price = work["Price"] <= 0

    work["is_valid_sale"] = (~work["is_cancelled"]) & (~non_pos_qty) & (~invalid_price)

    # 8. Feature engineering: Revenue and time dimensions.
    work["Revenue"] = (work["Quantity"] * work["Price"]).round(2)
    work["invoice_year"] = work["InvoiceDate"].dt.year.astype("int32")
    work["invoice_month"] = work["InvoiceDate"].dt.strftime("%Y-%m")

    # Populate report metrics.
    report.cancelled_rows = int(work["is_cancelled"].sum())
    report.negative_or_zero_qty_rows = int(non_pos_qty.sum())
    report.invalid_price_rows = int(invalid_price.sum())
    report.service_item_rows = int(work["is_service_item"].sum())
    report.valid_sale_rows = int(work["is_valid_sale"].sum())
    report.cleaned_total_rows = len(work)

    valid_rev = work.loc[work["is_valid_sale"], "Revenue"].sum()
    cancelled_rev = work.loc[work["is_cancelled"], "Revenue"].sum()
    report.gross_valid_revenue = round(float(valid_rev), 2)
    report.cancelled_revenue = round(float(cancelled_rev), 2)
    report.net_revenue = round(float(work["Revenue"].sum()), 2)

    report.date_min = work["InvoiceDate"].min().strftime("%Y-%m-%d %H:%M:%S")
    report.date_max = work["InvoiceDate"].max().strftime("%Y-%m-%d %H:%M:%S")

    work = work[CLEANED_COLUMNS].reset_index(drop=True)
    gc.collect()
    return work, report, duplicate_sample


def export_cleaned_dataset(
    cleaned_df: pd.DataFrame,
    output_dir: Path = PROCESSED_DATA_DIR,
    filename: str = "online_retail_cleaned.csv",
    valid_only: bool = True,
) -> Path:
    """Persist cleaned dataset to disk in CSV format without altering raw files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    target_path = output_dir / filename
    export_df = cleaned_df[cleaned_df["is_valid_sale"]].copy() if valid_only else cleaned_df
    export_df.to_csv(target_path, index=False)
    return target_path
