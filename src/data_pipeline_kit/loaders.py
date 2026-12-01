"""Load price list files into pandas DataFrames."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from .errors import InputError

SUPPORTED_SUFFIXES = {".xlsx", ".xlsm", ".csv"}


def resolve_input_paths(inputs: Iterable[str | Path]) -> list[Path]:
    """Expand files/directories into a sorted list of supported price list files."""
    resolved: list[Path] = []
    for raw in inputs:
        path = Path(raw).expanduser()
        if any(ch in str(raw) for ch in "*?[]"):
            matches = sorted(Path().glob(str(raw)))
            if not matches:
                raise InputError(f"No files matched pattern: {raw}")
            for match in matches:
                _append_if_supported(match, resolved)
            continue
        if not path.exists():
            raise InputError(f"Input path does not exist: {path}")
        if path.is_dir():
            children = sorted(p for p in path.iterdir() if p.is_file())
            supported = [p for p in children if p.suffix.lower() in SUPPORTED_SUFFIXES]
            if not supported:
                raise InputError(f"No supported price list files found in directory: {path}")
            resolved.extend(supported)
            continue
        _append_if_supported(path, resolved)

    unique: list[Path] = []
    seen: set[Path] = set()
    for path in resolved:
        normalized = path.resolve()
        if normalized not in seen:
            seen.add(normalized)
            unique.append(path)
    if not unique:
        raise InputError("No input files provided.")
    return unique


def _append_if_supported(path: Path, resolved: list[Path]) -> None:
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise InputError(
            f"Unsupported file format '{path.suffix}': {path}. Supported: {', '.join(sorted(SUPPORTED_SUFFIXES))}"
        )
    resolved.append(path)


def load_price_list(path: str | Path, *, source_column: str | None = "source_file") -> pd.DataFrame:
    """Load a single XLSX/CSV price list into a DataFrame."""
    file_path = Path(path)
    if not file_path.exists():
        raise InputError(f"Input file does not exist: {file_path}")

    suffix = file_path.suffix.lower()
    try:
        if suffix == ".csv":
            df = pd.read_csv(file_path)
        elif suffix in {".xlsx", ".xlsm"}:
            df = pd.read_excel(file_path, engine="openpyxl")
        else:
            raise InputError(
                f"Unsupported file format '{suffix}': {file_path}. Supported: {', '.join(sorted(SUPPORTED_SUFFIXES))}"
            )
    except InputError:
        raise
    except Exception as exc:  # pragma: no cover - pandas/openpyxl error details vary
        raise InputError(f"Failed to read {file_path}: {exc}") from exc

    if not isinstance(df, pd.DataFrame):
        raise InputError(f"Expected tabular data in {file_path}")

    df = df.copy()
    if source_column:
        df[source_column] = file_path.name
    return df


def load_price_lists(inputs: Iterable[str | Path], *, source_column: str | None = "source_file") -> list[pd.DataFrame]:
    """Load multiple price list files."""
    paths = resolve_input_paths(inputs)
    return [load_price_list(path, source_column=source_column) for path in paths]
