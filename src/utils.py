"""Shared constants, formatting helpers, and SQL safety utilities."""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
DATABASE_DIR = PROJECT_ROOT / "database"
DATABASE_PATH = DATABASE_DIR / "analytics.db"
SQL_DIR = PROJECT_ROOT / "sql"
RESULTS_DIR = PROJECT_ROOT / "results"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"

RAW_EXCEL_FILENAME = "online_retail_II.xlsx"
SAMPLE_CSV_FILENAME = "online_retail_sample.csv"
CLEANED_CSV_FILENAME = "online_retail_cleaned.csv"
UCI_DATASET_URL = (
    "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
)

REQUIRED_COLUMNS = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]

# Maps normalized (lowercased, alphanumeric-only) header variants to canonical column names.
COLUMN_ALIASES: dict[str, str] = {
    "invoice": "Invoice",
    "invoiceno": "Invoice",
    "invoicenumber": "Invoice",
    "orderid": "Invoice",
    "transactionid": "Invoice",
    "stockcode": "StockCode",
    "productid": "StockCode",
    "productcode": "StockCode",
    "sku": "StockCode",
    "itemid": "StockCode",
    "description": "Description",
    "productname": "Description",
    "itemdescription": "Description",
    "itemname": "Description",
    "quantity": "Quantity",
    "qty": "Quantity",
    "units": "Quantity",
    "invoicedate": "InvoiceDate",
    "orderdate": "InvoiceDate",
    "date": "InvoiceDate",
    "transactiondate": "InvoiceDate",
    "price": "Price",
    "unitprice": "Price",
    "itemprice": "Price",
    "customerid": "Customer ID",
    "custid": "Customer ID",
    "clientid": "Customer ID",
    "country": "Country",
    "nation": "Country",
    "region": "Country",
}

# Non-merchandise stock codes present in Online Retail II (postage, fees, samples, manual adjustments).
NON_MERCHANDISE_CODES = {
    "POST",
    "DOT",
    "M",
    "C2",
    "D",
    "S",
    "BANK CHARGES",
    "ADJUST",
    "ADJUST2",
    "AMAZONFEE",
    "CRUK",
    "PADS",
    "TEST001",
    "TEST002",
}

# Maps dataset Country strings to standard country names recognized by Plotly's choropleth.
COUNTRY_PLOTLY_MAP: dict[str, str] = {
    "EIRE": "Ireland",
    "USA": "United States",
    "RSA": "South Africa",
    "Korea": "South Korea",
    "Czech Republic": "Czechia",
    "Channel Islands": "United Kingdom",
}

_FORBIDDEN_SQL_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|"
    r"ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|GRANT|REVOKE)\b",
    flags=re.IGNORECASE,
)


def normalize_header_key(header: object) -> str:
    """Return an alphanumeric lowercase key for flexible column matching."""
    return re.sub(r"[^a-z0-9]", "", str(header).strip().lower())


def format_currency(value: float | int | None, symbol: str = "£", decimals: int = 2) -> str:
    """Format numeric currency values with thousands separators."""
    if value is None:
        return f"{symbol}0"
    if decimals == 0:
        return f"{symbol}{value:,.0f}"
    return f"{symbol}{value:,.{decimals}f}"


def format_number(value: float | int | None) -> str:
    """Format integer or numeric counts cleanly."""
    if value is None:
        return "0"
    return f"{value:,.0f}"


def validate_readonly_sql(sql: str) -> tuple[bool, str]:
    """Validate that a user-submitted SQL query is a single read-only SELECT/WITH statement."""
    if not sql or not sql.strip():
        return False, "Query cannot be empty."

    # Strip single-line and block SQL comments before inspecting statements.
    stripped = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    stripped = re.sub(r"--[^\n]*", " ", stripped)
    stripped = stripped.strip()

    if not stripped:
        return False, "Query contains only comments."

    # Allow a single trailing semicolon, but reject multiple statements.
    if stripped.endswith(";"):
        stripped = stripped[:-1].strip()

    if ";" in stripped:
        return False, "Multiple SQL statements are not permitted in the read-only explorer."

    first_token = stripped.split(None, 1)[0].upper()
    if first_token not in {"SELECT", "WITH", "EXPLAIN"}:
        return (
            False,
            "Only read-only SELECT or WITH (CTE) queries are permitted in the SQL Explorer.",
        )

    match = _FORBIDDEN_SQL_KEYWORDS.search(stripped)
    if match:
        return (
            False,
            f"Keyword '{match.group(1).upper()}' is blocked in read-only mode.",
        )

    return True, "OK"
