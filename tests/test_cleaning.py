import pandas as pd
import pytest

from data_pipeline_kit.cleaning import (
    clean_price_list,
    coerce_numeric_columns,
    deduplicate_rows,
    drop_empty_rows,
    normalize_column_names,
    strip_text_columns,
    validate_required_columns,
)
from data_pipeline_kit.errors import ValidationError


def test_normalize_column_names():
    df = pd.DataFrame({" SKU ": [1], "Product Name": ["A"], "Цена, руб.": [10]})
    result = normalize_column_names(df)
    assert list(result.columns) == ["sku", "product_name", "цена_руб"]


def test_strip_text_columns():
    df = pd.DataFrame({"name": ["  Apple  ", "Banana "], "price": [1, 2]})
    result = strip_text_columns(df)
    assert result["name"].tolist() == ["Apple", "Banana"]


def test_drop_empty_rows():
    df = pd.DataFrame(
        {
            "sku": ["A1", None, "  ", "B2"],
            "name": ["Item 1", None, "", "Item 2"],
            "price": [10, None, None, 20],
        }
    )
    result = drop_empty_rows(df)
    assert result["sku"].tolist() == ["A1", "B2"]


def test_coerce_numeric_columns():
    df = pd.DataFrame({"price": ["1 200,50", "300", "bad"], "quantity": ["2", "5", None]})
    result = coerce_numeric_columns(df, ["price", "quantity"])
    assert result["price"].iloc[0] == pytest.approx(1200.5)
    assert result["price"].iloc[1] == pytest.approx(300.0)
    assert pd.isna(result["price"].iloc[2])
    assert result["quantity"].iloc[0] == 2.0


def test_deduplicate_rows_keeps_last():
    df = pd.DataFrame(
        {
            "sku": ["A1", "A1", "B2"],
            "price": [100, 120, 50],
            "source_file": ["old.xlsx", "new.xlsx", "old.xlsx"],
        }
    )
    result = deduplicate_rows(df, subset=["sku"], keep="last")
    assert len(result) == 2
    row = result[result["sku"] == "A1"].iloc[0]
    assert row["price"] == 120
    assert row["source_file"] == "new.xlsx"


def test_deduplicate_rows_missing_subset_raises():
    df = pd.DataFrame({"sku": ["A1"], "price": [100]})
    with pytest.raises(ValidationError):
        deduplicate_rows(df, subset=["missing_column"])


def test_validate_required_columns_missing_column():
    df = pd.DataFrame({"sku": ["A1"], "price": [100]})
    with pytest.raises(ValidationError, match="Missing required columns"):
        validate_required_columns(df, ["sku", "name", "price"])


def test_validate_required_columns_empty_value():
    df = pd.DataFrame({"sku": ["A1", ""], "name": ["Item", "Item2"], "price": [10, 20]})
    with pytest.raises(ValidationError, match="contains .* empty required value"):
        validate_required_columns(df, ["sku", "name", "price"])


def test_clean_price_list_end_to_end():
    df = pd.DataFrame(
        {
            " SKU ": [" A1 ", "A1", "B2", None],
            "Product Name": [" Apple ", "Apple New", "Banana", None],
            "Price": ["1 100,00", "1200", "50", None],
            "Quantity": ["10", "10", "5", None],
        }
    )
    result = clean_price_list(
        df.rename(columns={"Product Name": "name", "Price": "price", "Quantity": "quantity"}),
        required_columns=["sku", "name", "price"],
        numeric_columns=["price", "quantity"],
        dedupe_subset=["sku"],
        keep="last",
    )
    assert list(result["sku"]) == ["A1", "B2"]
    assert result.loc[result["sku"] == "A1", "price"].iloc[0] == pytest.approx(1200.0)
    assert result.loc[result["sku"] == "B2", "quantity"].iloc[0] == 5.0
