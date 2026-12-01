"""High-level ETL pipeline for price lists."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from .cleaning import clean_price_list, normalize_column_names
from .errors import InputError
from .loaders import load_price_lists


def merge_price_lists(frames: Iterable[pd.DataFrame]) -> pd.DataFrame:
    """Merge price list DataFrames into a single DataFrame."""
    frames = [frame.copy() for frame in frames]
    if not frames:
        raise InputError("No data frames to merge.")

    normalized = [normalize_column_names(frame) for frame in frames]
    return pd.concat(normalized, ignore_index=True, sort=False)


def write_price_list(df: pd.DataFrame, output_path: str | Path) -> Path:
    """Write the processed price list to XLSX or CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        df.to_csv(path, index=False)
    elif suffix in {".xlsx", ".xlsm"}:
        df.to_excel(path, index=False, engine="openpyxl")
    else:
        raise InputError(
            f"Unsupported output format '{suffix}': {path}. Use .xlsx or .csv"
        )
    return path


def run_pipeline(
    inputs: Iterable[str | Path],
    output_path: str | Path,
    *,
    required_columns: Iterable[str] | None = ("sku", "name", "price"),
    numeric_columns: Iterable[str] | None = ("price", "quantity"),
    defaults: dict[str, object] | None = None,
    dedupe_subset: Iterable[str] | None = ("sku",),
    keep: str = "last",
    source_column: str | None = "source_file",
) -> dict[str, object]:
    """Run the full ETL flow: load, merge, clean, deduplicate, and write."""
    frames = load_price_lists(inputs, source_column=source_column)
    merged = merge_price_lists(frames)
    rows_in = len(merged)

    cleaned = clean_price_list(
        merged,
        required_columns=required_columns,
        numeric_columns=numeric_columns,
        defaults=defaults,
        dedupe_subset=dedupe_subset,
        keep=keep,
    )
    output = write_price_list(cleaned, output_path)

    return {
        "input_files": len(frames),
        "rows_in": rows_in,
        "rows_out": len(cleaned),
        "duplicates_removed": rows_in - len(cleaned),
        "output": str(output),
        "columns": list(cleaned.columns),
    }
