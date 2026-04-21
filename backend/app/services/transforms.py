from __future__ import annotations

from typing import Any

import pandas as pd

from app.models.api import PreviewData
from app.services.profiling import dataframe_to_preview

ALLOWED_AGGREGATIONS = {"sum", "mean", "min", "max", "count", "nunique"}
ALLOWED_COMPARISONS = {"eq", "ne", "gt", "gte", "lt", "lte", "contains", "isin", "is_null", "not_null"}
ALLOWED_MATH_OPERATIONS = {"add", "subtract", "multiply", "divide"}


def _ensure_columns(df: pd.DataFrame, columns: list[str]) -> None:
    missing = [column for column in columns if column not in df.columns]
    if missing:
        raise ValueError(f"Unknown columns: {', '.join(missing)}")


def _coerce_like(series: pd.Series, value: Any) -> Any:
    if pd.api.types.is_numeric_dtype(series):
        try:
            return float(value)
        except (TypeError, ValueError):
            return value
    return value


def _apply_filter(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    column = params.get("column")
    operator = params.get("operator", "eq")
    value = params.get("value")
    values = params.get("values", [])

    if column not in df.columns:
        raise ValueError(f"Unknown column '{column}'.")
    if operator not in ALLOWED_COMPARISONS:
        raise ValueError(f"Unsupported filter operator '{operator}'.")

    series = df[column]
    if operator == "is_null":
        return df[series.isna()]
    if operator == "not_null":
        return df[series.notna()]
    if operator == "contains":
        return df[series.astype(str).str.contains(str(value), case=False, na=False)]
    if operator == "isin":
        return df[series.isin(values)]

    compared = _coerce_like(series, value)
    if operator == "eq":
        return df[series == compared]
    if operator == "ne":
        return df[series != compared]
    if operator == "gt":
        return df[series > compared]
    if operator == "gte":
        return df[series >= compared]
    if operator == "lt":
        return df[series < compared]
    return df[series <= compared]


def _apply_fill_nulls(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    columns = params.get("columns") or list(df.columns)
    strategy = params.get("strategy", "value")
    value = params.get("value")
    _ensure_columns(df, columns)

    result = df.copy()
    for column in columns:
        if strategy == "zero":
            result[column] = result[column].fillna(0)
        elif strategy == "mean":
            result[column] = result[column].fillna(result[column].mean())
        elif strategy == "median":
            result[column] = result[column].fillna(result[column].median())
        elif strategy == "mode":
            mode = result[column].mode(dropna=True)
            fill_value = mode.iloc[0] if not mode.empty else value
            result[column] = result[column].fillna(fill_value)
        else:
            result[column] = result[column].fillna(value)
    return result


def _apply_groupby_aggregate(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    group_by = params.get("group_by", [])
    metrics = params.get("metrics", [])
    limit = params.get("limit")
    sort_by = params.get("sort_by")
    ascending = bool(params.get("ascending", False))

    if not group_by:
        raise ValueError("group_by_aggregate requires at least one group_by column.")
    _ensure_columns(df, group_by)

    aggregations: dict[str, Any] = {}
    rename_map: dict[str, str] = {}
    for metric in metrics:
        column = metric.get("column")
        agg = metric.get("agg", "sum")
        alias = metric.get("as") or f"{column}_{agg}"
        if agg not in ALLOWED_AGGREGATIONS:
            raise ValueError(f"Unsupported aggregation '{agg}'.")
        if column not in df.columns:
            raise ValueError(f"Unknown metric column '{column}'.")
        aggregations[column] = agg
        rename_map[column] = alias

    grouped = df.groupby(group_by, dropna=False).agg(aggregations).reset_index()
    grouped = grouped.rename(columns=rename_map)

    if sort_by and sort_by in grouped.columns:
        grouped = grouped.sort_values(by=sort_by, ascending=ascending)
    if limit:
        grouped = grouped.head(int(limit))
    return grouped


def _apply_derive_column(df: pd.DataFrame, params: dict[str, Any]) -> pd.DataFrame:
    new_column = params.get("new_column")
    operation = params.get("operation", "multiply")
    left = params.get("left")
    right = params.get("right")

    if not new_column:
        raise ValueError("derive_column requires 'new_column'.")
    if operation not in ALLOWED_MATH_OPERATIONS:
        raise ValueError(f"Unsupported derive operation '{operation}'.")

    result = df.copy()

    def resolve_operand(operand: Any) -> Any:
        if isinstance(operand, str) and operand in result.columns:
            return result[operand]
        return operand

    left_value = resolve_operand(left)
    right_value = resolve_operand(right)

    if operation == "add":
        result[new_column] = left_value + right_value
    elif operation == "subtract":
        result[new_column] = left_value - right_value
    elif operation == "multiply":
        result[new_column] = left_value * right_value
    else:
        result[new_column] = left_value / right_value
    return result


def apply_transform(df: pd.DataFrame, operation: str, params: dict[str, Any]) -> tuple[pd.DataFrame, str, PreviewData]:
    if operation == "filter_rows":
        transformed = _apply_filter(df, params)
        summary = f"Filtered rows on {params.get('column')} with operator {params.get('operator', 'eq')}."
    elif operation == "select_columns":
        columns = params.get("columns", [])
        _ensure_columns(df, columns)
        transformed = df[columns].copy()
        summary = f"Selected {len(columns)} columns."
    elif operation == "drop_columns":
        columns = params.get("columns", [])
        _ensure_columns(df, columns)
        transformed = df.drop(columns=columns)
        summary = f"Dropped {len(columns)} columns."
    elif operation == "rename_columns":
        mapping = params.get("mapping", {})
        _ensure_columns(df, list(mapping.keys()))
        transformed = df.rename(columns=mapping)
        summary = f"Renamed {len(mapping)} columns."
    elif operation == "fill_nulls":
        transformed = _apply_fill_nulls(df, params)
        summary = "Filled missing values."
    elif operation == "drop_nulls":
        columns = params.get("columns")
        if columns:
            _ensure_columns(df, columns)
            transformed = df.dropna(subset=columns)
            summary = f"Dropped rows with null values in {', '.join(columns)}."
        else:
            transformed = df.dropna()
            summary = "Dropped rows containing null values."
    elif operation == "parse_datetime":
        columns = params.get("columns", [])
        _ensure_columns(df, columns)
        transformed = df.copy()
        for column in columns:
            transformed[column] = pd.to_datetime(
                transformed[column],
                errors="coerce",
                format="mixed",
                dayfirst=bool(params.get("dayfirst", False)),
            )
        summary = f"Parsed {len(columns)} datetime columns."
    elif operation == "sort_rows":
        by = params.get("by", [])
        _ensure_columns(df, by)
        ascending = params.get("ascending", True)
        transformed = df.sort_values(by=by, ascending=ascending)
        summary = f"Sorted rows by {', '.join(by)}."
    elif operation == "groupby_aggregate":
        transformed = _apply_groupby_aggregate(df, params)
        summary = f"Aggregated dataset by {', '.join(params.get('group_by', []))}."
    elif operation == "derive_column":
        transformed = _apply_derive_column(df, params)
        summary = f"Created derived column {params.get('new_column')}."
    else:
        raise ValueError(f"Unsupported transform operation '{operation}'.")

    return transformed, summary, dataframe_to_preview(transformed)
