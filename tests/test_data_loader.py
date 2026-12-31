"""Unit tests for Excel (.xlsx) and CSV data loading and schema validation."""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from src.data_loader import (
    DatasetValidationError,
    load_dataset,
    map_and_validate_columns,
    profile_raw_dataframe,
)


def _create_sample_xlsx(path: Path) -> None:
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Year 2009-2010"
    ws1.append(["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"])
    ws1.append(["489434", "85048", "15CM CHRISTMAS GLASS BALL", 12, "2009-12-01 07:45:00", 6.95, 13085.0, "United Kingdom"])

    ws2 = wb.create_sheet("Year 2010-2011")
    ws2.append(["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"])
    ws2.append(["536365", "85123A", "WHITE HANGING HEART", 6, "2010-12-01 08:26:00", 2.55, 17850.0, "United Kingdom"])
    wb.save(path)


def test_load_multisheet_excel(tmp_path: Path) -> None:
    xlsx_path = tmp_path / "retail.xlsx"
    _create_sample_xlsx(xlsx_path)

    df, meta = load_dataset(xlsx_path)
    assert len(df) == 2
    assert meta["format"] == "Excel (.xlsx)"
    assert meta["sheets"] == ["Year 2009-2010", "Year 2010-2011"]
    assert list(df.columns) == [
        "Invoice",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "Price",
        "Customer ID",
        "Country",
    ]


def test_load_csv_with_aliases_and_latin1() -> None:
    csv_text = (
        "InvoiceNo,Stock_Code,ProductName,Qty,OrderDate,UnitPrice,CustomerID,Country\n"
        "536365,85123A,CAFÉ MUG,2,2010-12-01 08:26:00,3.50,17850,United Kingdom\n"
    )
    buf = io.BytesIO(csv_text.encode("latin1"))
    df, meta = load_dataset(buf, filename="custom_sales.csv")

    assert len(df) == 1
    assert meta["format"] == "CSV (.csv)"
    assert df.loc[0, "Description"] == "CAFÉ MUG"
    assert str(df.loc[0, "Customer ID"]) == "17850"


def test_missing_required_columns_raises() -> None:
    _, missing = map_and_validate_columns(["Invoice", "StockCode", "Quantity"])
    assert "Price" in missing
    assert "Country" in missing

    bad_csv = io.BytesIO(b"Invoice,StockCode,Quantity\n100,ABC,5\n")
    with pytest.raises(DatasetValidationError, match="Missing required column"):
        load_dataset(bad_csv, filename="bad.csv")


def test_unsupported_extension_raises() -> None:
    buf = io.BytesIO(b"hello")
    with pytest.raises(DatasetValidationError, match="Unsupported file type"):
        load_dataset(buf, filename="notes.txt")


def test_empty_csv_returns_empty_dataframe() -> None:
    csv_text = "Invoice,StockCode,Description,Quantity,InvoiceDate,Price,Customer ID,Country\n"
    buf = io.BytesIO(csv_text.encode("utf-8"))
    df, _ = load_dataset(buf, filename="empty.csv")
    assert df.empty
    profile = profile_raw_dataframe(df)
    assert profile["row_count"] == 0
