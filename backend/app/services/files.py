from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def sanitize_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", filename.strip())
    return cleaned or "dataset"


def ensure_supported_file(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{suffix}'. Supported types: {supported}.")
    return suffix


def read_dataframe(file_path: Path, filename: str) -> pd.DataFrame:
    suffix = ensure_supported_file(filename)

    if suffix == ".csv":
        try:
            df = pd.read_csv(file_path)
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding="latin-1")
    elif suffix == ".xlsx":
        df = pd.read_excel(file_path, engine="openpyxl")
    else:
        df = pd.read_excel(file_path, engine="xlrd")

    df.columns = [str(column) for column in df.columns]
    return df
