import json

import pandas as pd

from data_pipeline_kit.cli import main
from data_pipeline_kit.pipeline import merge_price_lists, run_pipeline


def test_merge_price_lists_normalizes_and_concats():
    df1 = pd.DataFrame({"SKU": ["A1"], "Price": [100]})
    df2 = pd.DataFrame({"sku": ["B2"], "price": [200], "stock": [3]})
    merged = merge_price_lists([df1, df2])
    assert list(merged["sku"]) == ["A1", "B2"]
    assert "stock" in merged.columns
    assert merged.loc[merged["sku"] == "A1", "price"].iloc[0] == 100


def test_run_pipeline_writes_xlsx(tmp_path):
    input1 = tmp_path / "vendor_a.xlsx"
    input2 = tmp_path / "vendor_b.xlsx"
    output = tmp_path / "merged.xlsx"

    pd.DataFrame(
        {
            "SKU": ["A1", "A1", "B2"],
            "Name": ["Apple", "Apple", "Banana"],
            "Price": ["100", "120", "70"],
            "Quantity": [10, 10, 5],
        }
    ).to_excel(input1, index=False)
    pd.DataFrame(
        {
            "sku": ["B2", "C3"],
            "name": ["Banana Promo", "Cherry"],
            "price": [65, 200],
            "quantity": [8, 1],
        }
    ).to_excel(input2, index=False)

    summary = run_pipeline(
        [input1, input2],
        output,
        required_columns=["sku", "name", "price"],
        numeric_columns=["price", "quantity"],
        dedupe_subset=["sku"],
        keep="last",
    )

    assert output.exists()
    assert summary["input_files"] == 2
    assert summary["rows_in"] == 5
    assert summary["rows_out"] == 3

    result = pd.read_excel(output)
    assert sorted(result["sku"].tolist()) == ["A1", "B2", "C3"]
    assert result.loc[result["sku"] == "B2", "price"].iloc[0] == 65.0


def test_cli_json_output(tmp_path, capsys):
    input_file = tmp_path / "prices.xlsx"
    output_file = tmp_path / "out.xlsx"
    pd.DataFrame(
        {
            "SKU": ["A1", "A1"],
            "Name": ["Apple", "Apple"],
            "Price": [100, 110],
        }
    ).to_excel(input_file, index=False)

    exit_code = main(
        [
            "--input",
            str(input_file),
            "--output",
            str(output_file),
            "--dedupe-by",
            "sku",
            "--required",
            "sku,name,price",
            "--numeric",
            "price",
            "--json",
        ]
    )

    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert exit_code == 0
    assert payload["rows_out"] == 1
    assert output_file.exists()
