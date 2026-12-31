"""SQLite database creation, chunked ingestion, and safe read-only SQL execution."""

from __future__ import annotations

import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.data_cleaning import CleaningReport
from src.utils import DATABASE_PATH, validate_readonly_sql

SCHEMA_DDL = """
PRAGMA foreign_keys = OFF;

DROP VIEW IF EXISTS valid_sales;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS cleaning_audit;

CREATE TABLE products (
    stock_code TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    median_price REAL NOT NULL,
    is_service_item INTEGER NOT NULL
);

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    first_purchase_date TEXT NOT NULL
);

CREATE TABLE transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice TEXT NOT NULL,
    stock_code TEXT NOT NULL,
    description TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    invoice_date TEXT NOT NULL,
    invoice_year INTEGER NOT NULL,
    invoice_month TEXT NOT NULL,
    price REAL NOT NULL,
    revenue REAL NOT NULL,
    customer_id TEXT,
    country TEXT NOT NULL,
    is_cancelled INTEGER NOT NULL,
    is_service_item INTEGER NOT NULL,
    is_valid_sale INTEGER NOT NULL,
    FOREIGN KEY (stock_code) REFERENCES products(stock_code),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE cleaning_audit (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    source_name TEXT NOT NULL,
    processed_at TEXT NOT NULL,
    raw_rows INTEGER NOT NULL,
    duplicates_removed INTEGER NOT NULL,
    invalid_dates_removed INTEGER NOT NULL,
    invalid_numeric_removed INTEGER NOT NULL,
    missing_description_filled INTEGER NOT NULL,
    missing_customer_id_count INTEGER NOT NULL,
    cancelled_rows INTEGER NOT NULL,
    negative_or_zero_qty_rows INTEGER NOT NULL,
    invalid_price_rows INTEGER NOT NULL,
    service_item_rows INTEGER NOT NULL,
    valid_sale_rows INTEGER NOT NULL,
    cleaned_total_rows INTEGER NOT NULL,
    gross_valid_revenue REAL NOT NULL,
    cancelled_revenue REAL NOT NULL,
    net_revenue REAL NOT NULL,
    date_min TEXT NOT NULL,
    date_max TEXT NOT NULL
);

CREATE VIEW valid_sales AS
SELECT
    transaction_id,
    invoice,
    stock_code,
    description,
    quantity,
    invoice_date,
    invoice_year,
    invoice_month,
    price,
    revenue,
    customer_id,
    country,
    is_service_item
FROM transactions
WHERE is_valid_sale = 1;
"""

INDEX_DDL = """
CREATE INDEX idx_tx_valid ON transactions(is_valid_sale);
CREATE INDEX idx_tx_date ON transactions(invoice_date);
CREATE INDEX idx_tx_month ON transactions(invoice_month);
CREATE INDEX idx_tx_year ON transactions(invoice_year);
CREATE INDEX idx_tx_country ON transactions(country);
CREATE INDEX idx_tx_customer ON transactions(customer_id);
CREATE INDEX idx_tx_stock ON transactions(stock_code);
CREATE INDEX idx_tx_invoice ON transactions(invoice);
CREATE INDEX idx_tx_cancelled ON transactions(is_cancelled);
"""


class DatabaseManager:
    """Manages SQLite analytics database creation and read-only SQL querying."""

    def __init__(self, db_path: Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    def exists(self) -> bool:
        """Check whether the SQLite database exists and contains the transactions table."""
        if not self.db_path.exists() or self.db_path.stat().st_size == 0:
            return False
        try:
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='transactions'"
                ).fetchone()
                return row is not None
        except sqlite3.Error:
            return False

    def build_database(
        self,
        cleaned_df: pd.DataFrame,
        report: CleaningReport,
        source_name: str,
        chunk_size: int = 50_000,
    ) -> dict:
        """Create and populate normalized retail tables and analytical indexes."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()

        connection = sqlite3.connect(self.db_path)
        try:
            connection.execute("PRAGMA journal_mode = WAL;")
            connection.execute("PRAGMA synchronous = NORMAL;")
            connection.execute("PRAGMA temp_store = MEMORY;")
            connection.executescript(SCHEMA_DDL)

            if not cleaned_df.empty:
                # 1. Populate products dimension.
                prod_df = (
                    cleaned_df.groupby("StockCode", as_index=False)
                    .agg(
                        description=("Description", "first"),
                        median_price=("Price", "median"),
                        is_service_item=("is_service_item", "max"),
                    )
                )
                prod_records = list(
                    zip(
                        prod_df["StockCode"].tolist(),
                        prod_df["description"].tolist(),
                        prod_df["median_price"].round(4).tolist(),
                        prod_df["is_service_item"].astype(int).tolist(),
                    )
                )
                connection.executemany(
                    "INSERT INTO products (stock_code, description, median_price, is_service_item) "
                    "VALUES (?, ?, ?, ?)",
                    prod_records,
                )

                # 2. Populate customers dimension (identified customers only).
                cust_source = cleaned_df[cleaned_df["Customer ID"].notna()]
                if not cust_source.empty:
                    cust_df = (
                        cust_source.sort_values("InvoiceDate")
                        .groupby("Customer ID", as_index=False)
                        .agg(
                            country=("Country", "first"),
                            first_purchase_date=("InvoiceDate", "min"),
                        )
                    )
                    cust_records = list(
                        zip(
                            cust_df["Customer ID"].tolist(),
                            cust_df["country"].tolist(),
                            cust_df["first_purchase_date"]
                            .dt.strftime("%Y-%m-%d %H:%M:%S")
                            .tolist(),
                        )
                    )
                    connection.executemany(
                        "INSERT INTO customers (customer_id, country, first_purchase_date) "
                        "VALUES (?, ?, ?)",
                        cust_records,
                    )

                # 3. Populate transactions fact table in memory-bounded chunks.
                insert_sql = (
                    "INSERT INTO transactions ("
                    "invoice, stock_code, description, quantity, invoice_date, "
                    "invoice_year, invoice_month, price, revenue, customer_id, country, "
                    "is_cancelled, is_service_item, is_valid_sale"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
                )

                total_rows = len(cleaned_df)
                for start in range(0, total_rows, chunk_size):
                    chunk = cleaned_df.iloc[start : start + chunk_size]
                    records = list(
                        zip(
                            chunk["Invoice"].tolist(),
                            chunk["StockCode"].tolist(),
                            chunk["Description"].tolist(),
                            chunk["Quantity"].astype(int).tolist(),
                            chunk["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S").tolist(),
                            chunk["invoice_year"].astype(int).tolist(),
                            chunk["invoice_month"].tolist(),
                            chunk["Price"].astype(float).tolist(),
                            chunk["Revenue"].astype(float).tolist(),
                            chunk["Customer ID"].tolist(),
                            chunk["Country"].tolist(),
                            chunk["is_cancelled"].astype(int).tolist(),
                            chunk["is_service_item"].astype(int).tolist(),
                            chunk["is_valid_sale"].astype(int).tolist(),
                        )
                    )
                    connection.executemany(insert_sql, records)

            # 4. Persist audit summary.
            connection.execute(
                """
                INSERT INTO cleaning_audit (
                    id, source_name, processed_at, raw_rows, duplicates_removed,
                    invalid_dates_removed, invalid_numeric_removed,
                    missing_description_filled, missing_customer_id_count,
                    cancelled_rows, negative_or_zero_qty_rows, invalid_price_rows,
                    service_item_rows, valid_sale_rows, cleaned_total_rows,
                    gross_valid_revenue, cancelled_revenue, net_revenue,
                    date_min, date_max
                ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source_name,
                    datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                    report.raw_rows,
                    report.duplicates_removed,
                    report.invalid_dates_removed,
                    report.invalid_numeric_removed,
                    report.missing_description_filled,
                    report.missing_customer_id_count,
                    report.cancelled_rows,
                    report.negative_or_zero_qty_rows,
                    report.invalid_price_rows,
                    report.service_item_rows,
                    report.valid_sale_rows,
                    report.cleaned_total_rows,
                    report.gross_valid_revenue,
                    report.cancelled_revenue,
                    report.net_revenue,
                    report.date_min,
                    report.date_max,
                ),
            )

            # 5. Build analytical indexes after bulk load.
            connection.executescript(INDEX_DDL)
            connection.execute("PRAGMA foreign_keys = ON;")
            connection.commit()
        finally:
            connection.close()

        elapsed_s = round(time.perf_counter() - t0, 2)
        return {
            "db_path": str(self.db_path),
            "elapsed_seconds": elapsed_s,
            "transactions": report.cleaned_total_rows,
            "valid_sales": report.valid_sale_rows,
        }

    def execute_readonly_query(
        self,
        sql: str,
        params: tuple = (),
        max_rows: int = 10_000,
    ) -> tuple[pd.DataFrame, float]:
        """Execute a validated read-only SQL query and return (DataFrame, elapsed_ms)."""
        is_valid, reason = validate_readonly_sql(sql)
        if not is_valid:
            raise ValueError(reason)

        if not self.db_path.exists():
            raise FileNotFoundError(f"Analytics database not found at {self.db_path}")

        uri = f"{self.db_path.resolve().as_uri()}?mode=ro"
        t0 = time.perf_counter()
        connection = sqlite3.connect(uri, uri=True)
        try:
            cursor = connection.execute(sql.strip().rstrip(";"), params)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchmany(max_rows)
            df = pd.DataFrame(rows, columns=columns)
        finally:
            connection.close()

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return df, elapsed_ms

    def get_table_overview(self) -> pd.DataFrame:
        """Return row counts for core tables and views in the analytics database."""
        sql = """
        SELECT 'products' AS object_name, 'Table' AS object_type, COUNT(*) AS row_count FROM products
        UNION ALL
        SELECT 'customers', 'Table', COUNT(*) FROM customers
        UNION ALL
        SELECT 'transactions', 'Table', COUNT(*) FROM transactions
        UNION ALL
        SELECT 'valid_sales', 'View', COUNT(*) FROM valid_sales
        """
        df, _ = self.execute_readonly_query(sql)
        return df

    def get_audit_summary(self) -> dict | None:
        """Fetch stored cleaning audit metadata from the database."""
        if not self.exists():
            return None
        df, _ = self.execute_readonly_query("SELECT * FROM cleaning_audit WHERE id = 1")
        if df.empty:
            return None
        return df.iloc[0].to_dict()
