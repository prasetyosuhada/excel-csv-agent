from __future__ import annotations

from typing import Any

import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

from app.models.api import ColumnSummary, KPIItem, PreviewData, SchemaSummary


def sanitize_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return str(value)
    return value


def detect_datetime_columns(df: pd.DataFrame, threshold: float = 0.8) -> dict[str, pd.Series]:
    detected: dict[str, pd.Series] = {}

    for column in df.columns:
        series = df[column]
        if is_datetime64_any_dtype(series):
            detected[column] = pd.to_datetime(series, errors="coerce")
            continue

        if is_numeric_dtype(series):
            continue

        non_null = series.dropna()
        if non_null.empty:
            continue

        parsed = pd.to_datetime(non_null, errors="coerce", format="mixed")
        if parsed.notna().mean() >= threshold:
            detected[column] = pd.to_datetime(series, errors="coerce", format="mixed")

    return detected


def build_schema_summary(df: pd.DataFrame) -> SchemaSummary:
    datetime_columns = detect_datetime_columns(df)
    numeric_columns = [column for column in df.columns if is_numeric_dtype(df[column])]
    categorical_columns = [
        column
        for column in df.columns
        if column not in numeric_columns and column not in datetime_columns
    ]

    columns: list[ColumnSummary] = []
    for column in df.columns:
        series = df[column]
        null_count = int(series.isna().sum())
        null_ratio = float(null_count / len(series)) if len(series) else 0.0

        sample_values = [sanitize_value(value) for value in series.dropna().head(5).tolist()]
        summary: dict[str, Any] = {}
        if column in numeric_columns:
            summary = {
                "min": sanitize_value(series.min()),
                "max": sanitize_value(series.max()),
                "mean": sanitize_value(series.mean()),
            }
            kind = "numeric"
        elif column in datetime_columns:
            parsed = datetime_columns[column]
            summary = {
                "min": sanitize_value(parsed.min()),
                "max": sanitize_value(parsed.max()),
            }
            kind = "datetime"
        else:
            top_values = (
                series.dropna().astype(str).value_counts().head(5).to_dict()
                if not series.dropna().empty
                else {}
            )
            summary = {"unique_count": int(series.nunique(dropna=True)), "top_values": top_values}
            kind = "categorical"

        columns.append(
            ColumnSummary(
                name=str(column),
                dtype=str(series.dtype),
                kind=kind,
                null_count=null_count,
                null_ratio=round(null_ratio, 4),
                sample_values=sample_values,
                summary=summary,
            )
        )

    return SchemaSummary(
        columns=columns,
        numeric_columns=numeric_columns,
        categorical_columns=categorical_columns,
        datetime_columns=list(datetime_columns.keys()),
    )


def dataframe_to_preview(df: pd.DataFrame, limit: int = 20) -> PreviewData:
    rows = []
    for _, row in df.head(limit).iterrows():
        rows.append({column: sanitize_value(value) for column, value in row.items()})
    return PreviewData(columns=[str(column) for column in df.columns], rows=rows)


def build_kpis(df: pd.DataFrame, schema: SchemaSummary) -> list[KPIItem]:
    row_count = int(len(df))
    column_count = int(len(df.columns))
    total_cells = row_count * max(column_count, 1)
    missing_cells = int(df.isna().sum().sum()) if row_count and column_count else 0
    missing_ratio = (missing_cells / total_cells * 100) if total_cells else 0.0

    return [
        KPIItem(key="rows", label="Rows", raw_value=row_count, value=f"{row_count:,}"),
        KPIItem(key="columns", label="Columns", raw_value=column_count, value=f"{column_count:,}"),
        KPIItem(
            key="missing_percent",
            label="Missing Cells",
            raw_value=round(missing_ratio, 2),
            value=f"{missing_ratio:.2f}%",
        ),
        KPIItem(
            key="numeric_columns",
            label="Numeric Columns",
            raw_value=len(schema.numeric_columns),
            value=str(len(schema.numeric_columns)),
        ),
        KPIItem(
            key="categorical_columns",
            label="Categorical Columns",
            raw_value=len(schema.categorical_columns),
            value=str(len(schema.categorical_columns)),
        ),
        KPIItem(
            key="datetime_columns",
            label="Datetime Columns",
            raw_value=len(schema.datetime_columns),
            value=str(len(schema.datetime_columns)),
        ),
    ]
