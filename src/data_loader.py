"""Memory-efficient Excel (.xlsx) and CSV data loading and schema validation."""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path
from typing import BinaryIO, Callable, Iterable

import openpyxl
import pandas as pd

from src.utils import (
    COLUMN_ALIASES,
    RAW_DATA_DIR,
    RAW_EXCEL_FILENAME,
    REQUIRED_COLUMNS,
    SAMPLE_CSV_FILENAME,
    SAMPLE_DATA_DIR,
    UCI_DATASET_URL,
    normalize_header_key,
)


class DatasetValidationError(ValueError):
    """Raised when an uploaded or local dataset fails validation checks."""


def resolve_default_dataset_path() -> tuple[Path | None, str]:
    """Return the best available local dataset path and mode ('full' or 'sample')."""
    raw_xlsx = RAW_DATA_DIR / RAW_EXCEL_FILENAME
    if raw_xlsx.exists() and raw_xlsx.stat().st_size > 0:
        return raw_xlsx, "full"

    sample_csv = SAMPLE_DATA_DIR / SAMPLE_CSV_FILENAME
    if sample_csv.exists() and sample_csv.stat().st_size > 0:
        return sample_csv, "sample"

    return None, "missing"


def map_and_validate_columns(columns: Iterable[object]) -> tuple[dict[str, str], list[str]]:
    """Map raw column headers to canonical schema and report missing required fields."""
    raw_cols = [str(col).strip() if col is not None else "" for col in columns]
    rename_map: dict[str, str] = {}
    mapped_targets: set[str] = set()

    for raw_col in raw_cols:
        if not raw_col:
            continue
        key = normalize_header_key(raw_col)
        canonical = COLUMN_ALIASES.get(key)
        if canonical and canonical not in mapped_targets:
            rename_map[raw_col] = canonical
            mapped_targets.add(canonical)

    missing = [col for col in REQUIRED_COLUMNS if col not in mapped_targets]
    return rename_map, missing


def _ensure_required_columns(columns: Iterable[object], context: str) -> dict[str, str]:
    """Validate columns and raise a clear DatasetValidationError if any are missing."""
    raw_list = [str(c) for c in columns if c is not None]
    rename_map, missing = map_and_validate_columns(raw_list)
    if missing:
        raise DatasetValidationError(
            f"Missing required column(s) in {context}: {', '.join(missing)}. "
            f"Required columns: {', '.join(REQUIRED_COLUMNS)}. "
            f"Detected columns: {', '.join(raw_list) if raw_list else 'none'}."
        )
    return rename_map


def _rewind_if_stream(source: Path | str | BinaryIO) -> None:
    """Reset stream pointer when reading file-like objects."""
    if hasattr(source, "seek"):
        source.seek(0)


def load_excel_streaming(
    source: Path | str | BinaryIO,
    batch_size: int = 50_000,
    max_rows: int | None = None,
    progress_callback: Callable[[str, int], None] | None = None,
) -> tuple[pd.DataFrame, list[str]]:
    """Stream-read all sheets from an .xlsx file in memory-bounded batches."""
    _rewind_if_stream(source)
    try:
        workbook = openpyxl.load_workbook(source, read_only=True, data_only=True)
    except Exception as exc:
        raise DatasetValidationError(
            f"Unable to open Excel file. Please ensure it is a valid .xlsx workbook. ({exc})"
        ) from exc

    sheet_names = list(workbook.sheetnames)
    if not sheet_names:
        workbook.close()
        raise DatasetValidationError("The Excel workbook contains no worksheets.")

    frames: list[pd.DataFrame] = []
    total_loaded = 0

    try:
        for sheet_name in sheet_names:
            worksheet = workbook[sheet_name]
            row_iter = worksheet.iter_rows(values_only=True)

            header_row = next(row_iter, None)
            if header_row is None:
                continue

            raw_headers = [
                str(col).strip() if col is not None else f"Unnamed_{idx}"
                for idx, col in enumerate(header_row)
            ]
            rename_map = _ensure_required_columns(raw_headers, f"sheet '{sheet_name}'")

            # Keep only indices of mapped columns to avoid storing unneeded columns in RAM.
            selected_indices = [
                idx for idx, col in enumerate(raw_headers) if col in rename_map
            ]
            target_columns = [rename_map[raw_headers[idx]] for idx in selected_indices]

            batch: list[tuple[object, ...]] = []
            for row in row_iter:
                if row is None or not any(cell is not None for cell in row):
                    continue
                extracted = tuple(
                    row[idx] if idx < len(row) else None for idx in selected_indices
                )
                batch.append(extracted)
                total_loaded += 1

                if len(batch) >= batch_size:
                    frames.append(pd.DataFrame(batch, columns=target_columns))
                    batch.clear()
                    if progress_callback:
                        progress_callback(sheet_name, total_loaded)

                if max_rows is not None and total_loaded >= max_rows:
                    break

            if batch:
                frames.append(pd.DataFrame(batch, columns=target_columns))
                batch.clear()
                if progress_callback:
                    progress_callback(sheet_name, total_loaded)

            if max_rows is not None and total_loaded >= max_rows:
                break
    finally:
        workbook.close()

    if not frames:
        empty_df = pd.DataFrame(columns=REQUIRED_COLUMNS)
        return empty_df, sheet_names

    combined = pd.concat(frames, ignore_index=True)
    # Reorder columns canonically.
    combined = combined[[col for col in REQUIRED_COLUMNS if col in combined.columns]]
    return combined, sheet_names


def load_csv_chunked(
    source: Path | str | BinaryIO,
    chunksize: int = 100_000,
    max_rows: int | None = None,
) -> pd.DataFrame:
    """Load a CSV file with automatic encoding detection and chunked iteration."""
    encodings = ("utf-8", "utf-8-sig", "latin1", "cp1252")
    last_error: Exception | None = None

    for encoding in encodings:
        _rewind_if_stream(source)
        try:
            chunks: list[pd.DataFrame] = []
            rows_read = 0
            reader = pd.read_csv(
                source,
                chunksize=chunksize,
                encoding=encoding,
                low_memory=True,
                dtype={"Invoice": "string", "StockCode": "string", "Customer ID": "string"},
            )
            rename_map: dict[str, str] | None = None

            for chunk in reader:
                if rename_map is None:
                    rename_map = _ensure_required_columns(chunk.columns, "CSV file")

                selected_cols = [c for c in chunk.columns if c in rename_map]
                chunk = chunk[selected_cols].rename(columns=rename_map)

                if max_rows is not None and rows_read + len(chunk) > max_rows:
                    chunk = chunk.iloc[: max_rows - rows_read]

                chunks.append(chunk)
                rows_read += len(chunk)
                if max_rows is not None and rows_read >= max_rows:
                    break

            if not chunks:
                return pd.DataFrame(columns=REQUIRED_COLUMNS)

            df = pd.concat(chunks, ignore_index=True)
            return df[[col for col in REQUIRED_COLUMNS if col in df.columns]]
        except UnicodeDecodeError as exc:
            last_error = exc
            continue
        except DatasetValidationError:
            raise
        except pd.errors.EmptyDataError:
            return pd.DataFrame(columns=REQUIRED_COLUMNS)
        except Exception as exc:
            raise DatasetValidationError(
                f"Unable to parse CSV file. Please verify delimiter and formatting. ({exc})"
            ) from exc

    raise DatasetValidationError(
        f"Unable to decode CSV file using UTF-8 or Latin-1 encodings. ({last_error})"
    )


def load_dataset(
    source: Path | str | BinaryIO,
    filename: str | None = None,
    max_rows: int | None = None,
    progress_callback: Callable[[str, int], None] | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Load either an .xlsx or .csv dataset, validate required columns, and return metadata."""
    if filename is None:
        if isinstance(source, (Path, str)):
            filename = Path(source).name
        else:
            filename = getattr(source, "name", "uploaded_file.csv")

    ext = Path(filename).suffix.lower()
    if ext in {".xlsx", ".xlsm"}:
        df, sheets = load_excel_streaming(
            source, max_rows=max_rows, progress_callback=progress_callback
        )
        file_format = "Excel (.xlsx)"
    elif ext == ".csv":
        df = load_csv_chunked(source, max_rows=max_rows)
        sheets = ["CSV"]
        file_format = "CSV (.csv)"
    elif ext == ".xls":
        raise DatasetValidationError(
            "Legacy binary .xls files are not supported directly. "
            "Please save the workbook as .xlsx or .csv and upload again."
        )
    else:
        raise DatasetValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Please upload an .xlsx or .csv file."
        )

    metadata = {
        "filename": filename,
        "format": file_format,
        "sheets": sheets,
        "raw_rows": len(df),
        "columns": list(df.columns),
    }
    return df, metadata


def profile_raw_dataframe(df: pd.DataFrame) -> dict:
    """Compute summary diagnostics (dtypes, missing values, duplicates, memory) for raw data."""
    if df.empty:
        return {
            "row_count": 0,
            "column_count": len(df.columns),
            "memory_mb": 0.0,
            "duplicate_rows": 0,
            "missing_df": pd.DataFrame(columns=["Column", "Data Type", "Missing Count", "Missing (%)"]),
        }

    missing_counts = df.isna().sum()
    row_count = len(df)
    missing_df = pd.DataFrame(
        {
            "Column": df.columns,
            "Data Type": [str(df[col].dtype) for col in df.columns],
            "Missing Count": [int(missing_counts[col]) for col in df.columns],
            "Missing (%)": [round((missing_counts[col] / row_count) * 100, 2) for col in df.columns],
        }
    )

    memory_mb = float(df.memory_usage(deep=False).sum() / (1024 * 1024))
    duplicate_rows = int(df.duplicated().sum())

    return {
        "row_count": row_count,
        "column_count": len(df.columns),
        "memory_mb": round(memory_mb, 2),
        "duplicate_rows": duplicate_rows,
        "missing_df": missing_df,
    }


def download_uci_dataset(target_dir: Path = RAW_DATA_DIR) -> Path:
    """Download and extract the Online Retail II Excel workbook from UCI ML Repository."""
    target_dir.mkdir(parents=True, exist_ok=True)
    zip_path = target_dir / "online_retail_ii.zip"
    xlsx_path = target_dir / RAW_EXCEL_FILENAME

    req = urllib.request.Request(UCI_DATASET_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as response, open(zip_path, "wb") as out:
        while True:
            chunk = response.read(256 * 1024)
            if not chunk:
                break
            out.write(chunk)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)

    if zip_path.exists():
        zip_path.unlink()

    if not xlsx_path.exists():
        extracted_xlsx = list(target_dir.glob("*.xlsx"))
        if not extracted_xlsx:
            raise FileNotFoundError("Downloaded archive did not contain an .xlsx file.")
        extracted_xlsx[0].rename(xlsx_path)

    return xlsx_path
