from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.services.artifacts import export_dataframe
from app.services.charts import build_initial_charts
from app.services.files import read_dataframe
from app.services.profiling import build_schema_summary
from app.services.transforms import apply_transform


def test_schema_summary_detects_datetime_columns(sample_df: pd.DataFrame) -> None:
    schema = build_schema_summary(sample_df)

    assert "order_date" in schema.datetime_columns
    assert "quantity" in schema.numeric_columns
    assert "country" in schema.categorical_columns


def test_initial_charts_cover_missing_numeric_category_and_time(sample_df: pd.DataFrame) -> None:
    schema = build_schema_summary(sample_df)
    charts = build_initial_charts(sample_df, schema)

    titles = [chart.title for chart in charts]
    assert "Missing Values by Column" in titles
    assert any(title.startswith("Distribution of") for title in titles)
    assert any(title.startswith("Top ") for title in titles)
    assert any(title.startswith("Trend Over Time") for title in titles)


def test_transform_drop_nulls_and_groupby_aggregate(sample_df: pd.DataFrame) -> None:
    cleaned, summary, _preview = apply_transform(
        sample_df,
        "drop_nulls",
        {"columns": ["customer_id"]},
    )
    assert "Dropped rows" in summary
    assert cleaned["customer_id"].isna().sum() == 0

    with_revenue, _summary, _preview = apply_transform(
        cleaned,
        "derive_column",
        {
            "new_column": "revenue",
            "operation": "multiply",
            "left": "quantity",
            "right": "unit_price",
        },
    )
    grouped, grouped_summary, _preview = apply_transform(
        with_revenue,
        "groupby_aggregate",
        {
            "group_by": ["country"],
            "metrics": [{"column": "revenue", "agg": "sum", "as": "total_revenue"}],
            "sort_by": "total_revenue",
            "ascending": False,
            "limit": 10,
        },
    )

    assert "Aggregated dataset" in grouped_summary
    assert grouped.iloc[0]["country"] in {"Malaysia", "Indonesia"}
    assert "total_revenue" in grouped.columns


def test_export_dataframe_supports_csv_and_xlsx(sample_df: pd.DataFrame, tmp_path: Path) -> None:
    csv_artifact = export_dataframe(sample_df, tmp_path, "csv", "cleaned_data")
    xlsx_artifact = export_dataframe(sample_df, tmp_path, "xlsx", "cleaned_data")

    assert csv_artifact.path.exists()
    assert xlsx_artifact.path.exists()
    assert csv_artifact.path.suffix == ".csv"
    assert xlsx_artifact.path.suffix == ".xlsx"


def test_read_dataframe_uses_xlrd_for_xls(monkeypatch, tmp_path: Path) -> None:
    file_path = tmp_path / "legacy.xls"
    file_path.write_bytes(b"placeholder")

    called: dict[str, str] = {}

    def fake_read_excel(path, engine=None):  # type: ignore[no-untyped-def]
        called["engine"] = engine
        return pd.DataFrame({"a": [1, 2]})

    monkeypatch.setattr("pandas.read_excel", fake_read_excel)

    df = read_dataframe(file_path, "legacy.xls")
    assert called["engine"] == "xlrd"
    assert list(df.columns) == ["a"]
