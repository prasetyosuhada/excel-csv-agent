from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import pandas as pd

from app.models.api import ChartPayload, SchemaSummary
from app.services.profiling import detect_datetime_columns, sanitize_value


def _chart_id() -> str:
    return uuid.uuid4().hex[:12]


def _payload(
    title: str,
    description: str,
    figure: dict[str, Any],
    source: str = "auto",
) -> ChartPayload:
    return ChartPayload(
        id=_chart_id(),
        title=title,
        description=description,
        figure=figure,
        source=source,
        created_at=datetime.utcnow(),
    )


def build_bar_chart(
    x: list[Any],
    y: list[Any],
    title: str,
    description: str,
    source: str = "auto",
    x_label: str = "",
    y_label: str = "",
) -> ChartPayload:
    return _payload(
        title=title,
        description=description,
        source=source,
        figure={
            "data": [{"type": "bar", "x": x, "y": y}],
            "layout": {"title": title, "xaxis": {"title": x_label}, "yaxis": {"title": y_label}},
        },
    )


def build_line_chart(
    x: list[Any],
    y: list[Any],
    title: str,
    description: str,
    source: str = "auto",
    x_label: str = "",
    y_label: str = "",
) -> ChartPayload:
    return _payload(
        title=title,
        description=description,
        source=source,
        figure={
            "data": [{"type": "scatter", "mode": "lines+markers", "x": x, "y": y}],
            "layout": {"title": title, "xaxis": {"title": x_label}, "yaxis": {"title": y_label}},
        },
    )


def build_histogram(
    values: list[Any],
    title: str,
    description: str,
    source: str = "auto",
    x_label: str = "",
) -> ChartPayload:
    return _payload(
        title=title,
        description=description,
        source=source,
        figure={
            "data": [{"type": "histogram", "x": values}],
            "layout": {"title": title, "xaxis": {"title": x_label}, "yaxis": {"title": "Count"}},
        },
    )


def build_initial_charts(df: pd.DataFrame, schema: SchemaSummary) -> list[ChartPayload]:
    charts: list[ChartPayload] = []

    missing_counts = [int(df[column].isna().sum()) for column in df.columns]
    charts.append(
        build_bar_chart(
            x=[str(column) for column in df.columns],
            y=missing_counts,
            title="Missing Values by Column",
            description="Quick view of null values in each column.",
            x_label="Column",
            y_label="Missing Count",
        )
    )

    if schema.numeric_columns:
        numeric_column = schema.numeric_columns[0]
        values = [sanitize_value(value) for value in df[numeric_column].dropna().tolist()]
        charts.append(
            build_histogram(
                values=values,
                title=f"Distribution of {numeric_column}",
                description=f"Histogram for {numeric_column}.",
                x_label=numeric_column,
            )
        )

    if schema.categorical_columns:
        categorical_column = schema.categorical_columns[0]
        top_values = df[categorical_column].dropna().astype(str).value_counts().head(10)
        charts.append(
            build_bar_chart(
                x=top_values.index.tolist(),
                y=[int(value) for value in top_values.values.tolist()],
                title=f"Top {categorical_column} Categories",
                description=f"Top 10 categories in {categorical_column}.",
                x_label=categorical_column,
                y_label="Count",
            )
        )

    if schema.datetime_columns:
        datetime_column = schema.datetime_columns[0]
        parsed = detect_datetime_columns(df).get(datetime_column)
        if parsed is not None:
            time_df = pd.DataFrame({"dt": parsed}).dropna()
            if not time_df.empty:
                trend = (
                    time_df.assign(period=time_df["dt"].dt.date)
                    .groupby("period")
                    .size()
                    .reset_index(name="count")
                )
                charts.append(
                    build_line_chart(
                        x=[str(value) for value in trend["period"].tolist()],
                        y=[int(value) for value in trend["count"].tolist()],
                        title=f"Trend Over Time: {datetime_column}",
                        description=f"Record count grouped by {datetime_column}.",
                        x_label=datetime_column,
                        y_label="Count",
                    )
                )

    return charts


def generate_chart_from_spec(
    df: pd.DataFrame,
    chart_input: dict[str, Any],
    source: str = "chat",
) -> ChartPayload:
    chart_type = chart_input.get("chart_type", "bar")
    title = chart_input.get("title") or "Generated Chart"
    description = chart_input.get("description") or "Chart generated from the chat request."
    limit = int(chart_input.get("limit", 10))
    x_column = chart_input.get("x")
    y_column = chart_input.get("y")
    aggregation = chart_input.get("aggregation", "count")
    sort_desc = bool(chart_input.get("sort_desc", True))

    if chart_type == "histogram":
        if not x_column or x_column not in df.columns:
            raise ValueError("Histogram requests need a valid numeric column in 'x'.")
        values = [sanitize_value(value) for value in df[x_column].dropna().tolist()]
        return build_histogram(values, title, description, source=source, x_label=x_column)

    if not x_column or x_column not in df.columns:
        raise ValueError("Chart requests need a valid 'x' column.")

    working = df.copy()
    if chart_type == "line":
        datetime_candidates = detect_datetime_columns(working)
        if x_column in datetime_candidates:
            working = working.assign(_chart_x=datetime_candidates[x_column].dt.date)
            x_key = "_chart_x"
        else:
            x_key = x_column
    else:
        x_key = x_column

    if y_column and y_column in working.columns and aggregation != "none":
        grouped = working.groupby(x_key, dropna=False)[y_column].agg(aggregation).reset_index()
        grouped.columns = [x_column, y_column]
        working = grouped
    elif aggregation == "count":
        working = (
            working.groupby(x_key, dropna=False)
            .size()
            .reset_index(name=y_column or "count")
            .rename(columns={x_key: x_column})
        )
        y_column = y_column or "count"
    elif y_column and y_column in working.columns:
        working = working[[x_key, y_column]].rename(columns={x_key: x_column})
    else:
        raise ValueError("Bar and line charts need either 'y' with aggregation or aggregation='count'.")

    working[x_column] = working[x_column].astype(str)
    working = working.sort_values(by=y_column, ascending=not sort_desc).head(limit)
    x_values = [sanitize_value(value) for value in working[x_column].tolist()]
    y_values = [sanitize_value(value) for value in working[y_column].tolist()]

    if chart_type == "line":
        return build_line_chart(
            x=x_values,
            y=y_values,
            title=title,
            description=description,
            source=source,
            x_label=x_column,
            y_label=y_column,
        )

    return build_bar_chart(
        x=x_values,
        y=y_values,
        title=title,
        description=description,
        source=source,
        x_label=x_column,
        y_label=y_column,
    )
