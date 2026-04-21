from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FileInfo(BaseModel):
    filename: str
    file_type: str
    size_bytes: int
    rows: int
    columns: int
    uploaded_at: datetime


class ColumnSummary(BaseModel):
    name: str
    dtype: str
    kind: str
    null_count: int
    null_ratio: float
    sample_values: list[Any] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)


class SchemaSummary(BaseModel):
    columns: list[ColumnSummary]
    numeric_columns: list[str] = Field(default_factory=list)
    categorical_columns: list[str] = Field(default_factory=list)
    datetime_columns: list[str] = Field(default_factory=list)


class PreviewData(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]


class KPIItem(BaseModel):
    key: str
    label: str
    raw_value: float | int
    value: str


class ChartPayload(BaseModel):
    id: str
    title: str
    description: str
    figure: dict[str, Any]
    source: str = "auto"
    created_at: datetime


class ArtifactPayload(BaseModel):
    id: str
    name: str
    format: str
    created_at: datetime
    download_url: str


class ChatMessage(BaseModel):
    role: str
    content: str
    created_at: datetime


class SessionSnapshot(BaseModel):
    session_id: str
    file_info: FileInfo
    schema_summary: SchemaSummary
    preview_rows: PreviewData
    kpis: list[KPIItem]
    charts: list[ChartPayload]
    artifacts: list[ArtifactPayload]
    chat_history: list[ChatMessage]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


class ChatResponse(BaseModel):
    answer: str
    actions_taken: list[str] = Field(default_factory=list)
    new_charts: list[ChartPayload] = Field(default_factory=list)
    new_artifacts: list[ArtifactPayload] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    model: str
    mode: str
    missing_env_vars: list[str] = Field(default_factory=list)
