from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from app.models.api import ChartPayload, ChatMessage, FileInfo, KPIItem, PreviewData, SchemaSummary


@dataclass
class ArtifactRecord:
    artifact_id: str
    name: str
    format: str
    path: Path
    created_at: datetime


@dataclass
class SessionRecord:
    session_id: str
    file_info: FileInfo
    temp_dir: Path
    original_file_path: Path
    current_df: pd.DataFrame
    schema_summary: SchemaSummary
    preview_rows: PreviewData
    kpis: list[KPIItem]
    charts: list[ChartPayload]
    artifacts: list[ArtifactRecord] = field(default_factory=list)
    chat_history: list[ChatMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
