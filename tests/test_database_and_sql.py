"""Integration tests for SQLite database creation, read-only SQL guard, and all 18 SQL files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.analytics import discover_sql_queries
from src.data_cleaning import clean_retail_data
from src.database_manager import DatabaseManager
from src.utils import validate_readonly_sql


def _sample_transactions() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Invoice": "500001",
                "StockCode": "SKU01",
                "Description": "CERAMIC MUG",
                "Quantity": 5,
                "InvoiceDate": "2010-12-01 10:00:00",
                "Price": 4.00,
                "Customer ID": "10001",
                "Country": "United Kingdom",
            },
            {
                "Invoice": "500002",
                "StockCode": "SKU02",
                "Description": "LANTERN SET",
                "Quantity": 2,
                "InvoiceDate": "2011-01-15 11:30:00",
                "Price": 15.00,
                "Customer ID": "10001",
                "Country": "United Kingdom",
            },
            {
                "Invoice": "500003",
                "StockCode": "SKU01",
                "Description": "CERAMIC MUG",
                "Quantity": 3,
                "InvoiceDate": "2011-02-10 14:00:00",
                "Price": 4.00,
                "Customer ID": "10002",
                "Country": "Germany",
            },
            {
                "Invoice": "C500004",
                "StockCode": "SKU03",
                "Description": "BROKEN ITEM",
                "Quantity": -2,
                "InvoiceDate": "2011-02-12 09:15:00",
                "Price": 10.00,
                "Customer ID": "10003",
                "Country": "France",
            },
        ]
    )


def test_readonly_sql_validator() -> None:
    ok, _ = validate_readonly_sql("SELECT COUNT(*) FROM valid_sales;")
    assert ok

    ok_cte, _ = validate_readonly_sql("WITH x AS (SELECT 1 AS a) SELECT * FROM x")
    assert ok_cte

    for bad_sql in [
        "",
        "DROP TABLE transactions;",
        "DELETE FROM transactions",
        "INSERT INTO products VALUES ('A', 'B', 1.0, 0)",
        "SELECT * FROM valid_sales; DROP TABLE customers;",
        "PRAGMA table_info(transactions)",
    ]:
        valid, _ = validate_readonly_sql(bad_sql)
        assert not valid


def test_database_build_and_all_sql_queries(tmp_path: Path) -> None:
    cleaned, report, _ = clean_retail_data(_sample_transactions())
    db_path = tmp_path / "test_analytics.db"
    db = DatabaseManager(db_path)
    stats = db.build_database(cleaned, report, source_name="unit_test.csv")

    assert db.exists()
    assert stats["transactions"] == 4
    assert stats["valid_sales"] == 3

    overview = db.get_table_overview()
    assert set(overview["object_name"]) == {"products", "customers", "transactions", "valid_sales"}

    queries = discover_sql_queries()
    assert len(queries) >= 18

    for q in queries:
        result_df, elapsed_ms = db.execute_readonly_query(q.sql_text)
        assert elapsed_ms >= 0
        assert isinstance(result_df, pd.DataFrame)
        assert not result_df.empty, f"Query {q.id} unexpectedly returned 0 rows"

    with pytest.raises(ValueError):
        db.execute_readonly_query("DROP TABLE transactions")
