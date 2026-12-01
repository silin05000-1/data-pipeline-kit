"""Cleaning and deduplication logic for price lists."""

from __future__ import annotations

import re
from collections.abc import Iterable

import pandas as pd

from .errors import ValidationError

_COLUMN_RE = re.compile(r"[^0-9a-zA-Zа-яА-ЯёЁ]+")


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names to stable snake_case identifiers."""
    result = df.copy()
    renamed: dict[str, str] = {}
    used: set[str] = set()

    for col in result.columns:
        name = _COLUMN_RE.sub("_", str(col).strip()).strip("_").lower()
        name = name or "column"
        candidate = name
        index = 2
        while candidate in used:
            candidate = f"{name}_{index}"
            index += 1
        used.add(candidate)
        renamed[col] = candidate

    return result.rename(columns=renamed)


def strip_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim surrounding whitespace in text/object columns."""
    result = df.copy()
    text_columns = result.select_dtypes(include=["object", "string"]).columns
    for col in text_columns:
        result[col] = result[col].map(lambda value: value.strip() if isinstance(value, str) else value)
    return result


def drop_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows where all values are empty/NA after string trimming."""
    result = strip_text_columns(df)
    empty = result.isna() | result.apply(lambda col: col.map(lambda v: isinstance(v, str) and v == ""))
    mask = ~empty.all(axis=1)
    return result.loc[mask].copy()


def coerce_numeric_columns(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    """Convert selected columns to numeric values; invalid values become NA."""
    result = df.copy()
    for col in columns:
        if col not in result.columns:
            continue
        series = result[col]
        if series.dtype == object or pd.api.types.is_string_dtype(series):
            series = (
                series.astype("string")
                .str.replace("\u00a0", "", regex=False)
                .str.replace(" ", "", regex=False)
                .str.replace(",", ".", regex=False)
            )
        result[col] = pd.to_numeric(series, errors="coerce")
    return result


def fill_missing_values(df: pd.DataFrame, defaults: dict[str, object] | None = None) -> pd.DataFrame:
    """Fill missing values with provided defaults."""
    if not defaults:
        return df.copy()
    result = df.copy()
    existing = {col: value for col, value in defaults.items() if col in result.columns}
    if existing:
        result = result.fillna(value=existing)
    return result


def deduplicate_rows(
    df: pd.DataFrame,
    subset: Iterable[str] | None = None,
    *,
    keep: str = "last",
) -> pd.DataFrame:
    """Remove duplicate rows. Defaults to keeping the last occurrence."""
    result = df.copy()
    if subset is None:
        return result.drop_duplicates(keep=keep).reset_index(drop=True)

    subset_cols = [col for col in subset if col in result.columns]
    if not subset_cols:
        raise ValidationError(
            f"None of the deduplication columns exist in data: {list(subset)}"
        )
    return result.drop_duplicates(subset=subset_cols, keep=keep).reset_index(drop=True)


def validate_required_columns(df: pd.DataFrame, required_columns: Iterable[str]) -> None:
    """Ensure required columns are present and contain no missing values."""
    required = list(required_columns)
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValidationError(f"Missing required columns: {', '.join(missing)}")

    for col in required:
        series = df[col]
        empty = series.isna() | series.map(lambda v: isinstance(v, str) and v.strip() == "")
        if empty.any():
            count = int(empty.sum())
            raise ValidationError(f"Column '{col}' contains {count} empty required value(s)")


def clean_price_list(
    df: pd.DataFrame,
    *,
    required_columns: Iterable[str] | None = None,
    numeric_columns: Iterable[str] | None = ("price", "quantity"),
    defaults: dict[str, object] | None = None,
    dedupe_subset: Iterable[str] | None = ("sku",),
    keep: str = "last",
) -> pd.DataFrame:
    """Apply the standard cleaning flow for a price list DataFrame."""
    result = normalize_column_names(df)
    result = drop_empty_rows(result)
    result = strip_text_columns(result)
    result = coerce_numeric_columns(result, numeric_columns or [])
    result = fill_missing_values(result, defaults)

    if required_columns:
        validate_required_columns(result, required_columns)

    if dedupe_subset is not None:
        result = deduplicate_rows(result, dedupe_subset, keep=keep)

    return result.reset_index(drop=True)
