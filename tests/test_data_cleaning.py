"""Unit tests for retail transaction data cleaning and audit metrics."""

from __future__ import annotations

import pandas as pd

from src.data_cleaning import clean_retail_data


def test_cleaning_pipeline_handles_duplicates_cancellations_and_missing() -> None:
    raw_df = pd.DataFrame(
        [
            # Valid sale
            {
                "Invoice": "536365",
                "StockCode": "85123a",
                "Description": "WHITE HEART",
                "Quantity": 4,
                "InvoiceDate": "2010-12-01 08:26:00",
                "Price": 2.50,
                "Customer ID": 17850.0,
                "Country": "United Kingdom",
            },
            # Exact duplicate of above
            {
                "Invoice": "536365",
                "StockCode": "85123a",
                "Description": "WHITE HEART",
                "Quantity": 4,
                "InvoiceDate": "2010-12-01 08:26:00",
                "Price": 2.50,
                "Customer ID": 17850.0,
                "Country": "United Kingdom",
            },
            # Missing description (should backfill from 85123A) & guest customer
            {
                "Invoice": "536366",
                "StockCode": "85123A",
                "Description": None,
                "Quantity": 2,
                "InvoiceDate": "2010-12-01 09:00:00",
                "Price": 2.50,
                "Customer ID": None,
                "Country": "United Kingdom",
            },
            # Cancelled invoice
            {
                "Invoice": "C536379",
                "StockCode": "D",
                "Description": "Discount",
                "Quantity": -1,
                "InvoiceDate": "2010-12-01 09:41:00",
                "Price": 27.50,
                "Customer ID": 14527.0,
                "Country": "United Kingdom",
            },
            # Zero price adjustment
            {
                "Invoice": "536368",
                "StockCode": "99999",
                "Description": None,
                "Quantity": -5,
                "InvoiceDate": "2010-12-01 10:00:00",
                "Price": 0.0,
                "Customer ID": None,
                "Country": "EIRE",
            },
            # Invalid date row (should be dropped)
            {
                "Invoice": "536369",
                "StockCode": "11111",
                "Description": "BAD DATE",
                "Quantity": 1,
                "InvoiceDate": "not-a-date",
                "Price": 5.0,
                "Customer ID": 12345.0,
                "Country": "France",
            },
        ]
    )

    cleaned, report, dup_sample = clean_retail_data(raw_df)

    assert report.raw_rows == 6
    assert report.duplicates_removed == 1
    assert len(dup_sample) == 1
    assert report.invalid_dates_removed == 1
    assert report.cleaned_total_rows == 4
    assert report.valid_sale_rows == 2
    assert report.cancelled_rows == 1
    assert report.invalid_price_rows == 1
    assert report.missing_customer_id_count == 2
    assert report.missing_description_filled == 2

    # Revenue checks: (4*2.50) + (2*2.50) = 15.00 gross valid; -27.50 cancelled; -12.50 net
    assert report.gross_valid_revenue == 15.00
    assert report.cancelled_revenue == -27.50
    assert report.net_revenue == -12.50

    # Backfilled description & Customer ID formatting
    row_536366 = cleaned[cleaned["Invoice"] == "536366"].iloc[0]
    assert row_536366["Description"] == "WHITE HEART"
    assert row_536366["Customer ID"] is None

    row_536365 = cleaned[cleaned["Invoice"] == "536365"].iloc[0]
    assert row_536365["Customer ID"] == "17850"
    assert row_536365["Revenue"] == 10.00


def test_cleaning_empty_dataframe() -> None:
    empty = pd.DataFrame()
    cleaned, report, dup_sample = clean_retail_data(empty)
    assert cleaned.empty
    assert dup_sample.empty
    assert report.raw_rows == 0
    assert report.gross_valid_revenue == 0.0
