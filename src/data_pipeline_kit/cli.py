"""Command-line interface for Data Pipeline Kit."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__
from .errors import PipelineError
from .pipeline import run_pipeline


def _split_csv(value: str | None) -> list[str] | None:
    if value is None:
        return None
    items = [item.strip() for item in value.split(",")]
    cleaned = [item for item in items if item]
    return cleaned or None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="data-pipeline-kit",
        description="Clean, deduplicate, and merge XLSX/CSV price lists into a single file.",
    )
    parser.add_argument(
        "--input",
        "-i",
        nargs="+",
        required=True,
        help="Input files, directories, or glob patterns.",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output file path (.xlsx or .csv).",
    )
    parser.add_argument(
        "--dedupe-by",
        default="sku",
        help="Comma-separated columns used for deduplication. Use 'none' to disable. Default: sku",
    )
    parser.add_argument(
        "--required",
        default="sku,name,price",
        help="Comma-separated required columns. Use 'none' to disable. Default: sku,name,price",
    )
    parser.add_argument(
        "--numeric",
        default="price,quantity",
        help="Comma-separated numeric columns to coerce. Use 'none' to disable. Default: price,quantity",
    )
    parser.add_argument(
        "--keep",
        choices=["first", "last"],
        default="last",
        help="Which duplicate to keep. Default: last",
    )
    parser.add_argument(
        "--no-source-column",
        action="store_true",
        help="Do not add the source_file column.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print summary as JSON.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    dedupe_by = None if args.dedupe_by.strip().lower() == "none" else _split_csv(args.dedupe_by)
    required = None if args.required.strip().lower() == "none" else _split_csv(args.required)
    numeric = None if args.numeric.strip().lower() == "none" else _split_csv(args.numeric)

    try:
        summary = run_pipeline(
            args.input,
            args.output,
            required_columns=required,
            numeric_columns=numeric,
            dedupe_subset=dedupe_by,
            keep=args.keep,
            source_column=None if args.no_source_column else "source_file",
        )
    except PipelineError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            f"Processed {summary['input_files']} file(s): "
            f"{summary['rows_in']} rows in -> {summary['rows_out']} rows out. "
            f"Output: {summary['output']}"
        )
    return 0
