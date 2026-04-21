from __future__ import annotations

import re
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd

from app.models.session import ArtifactRecord


def _slugify(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_") or "dataset_export"


def export_dataframe(
    df: pd.DataFrame,
    session_dir: Path,
    export_format: str,
    filename_hint: str | None = None,
) -> ArtifactRecord:
    export_format = export_format.lower()
    if export_format not in {"csv", "xlsx"}:
        raise ValueError("Export format must be either 'csv' or 'xlsx'.")

    artifact_id = uuid.uuid4().hex[:12]
    safe_name = _slugify(filename_hint or "dataset_export")
    filename = f"{safe_name}_{artifact_id}.{export_format}"
    path = session_dir / filename

    if export_format == "csv":
        df.to_csv(path, index=False)
    else:
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Processed")

    return ArtifactRecord(
        artifact_id=artifact_id,
        name=filename,
        format=export_format,
        path=path,
        created_at=datetime.utcnow(),
    )
