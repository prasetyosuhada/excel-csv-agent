from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "order_id": [1001, 1002, 1003, 1004],
            "order_date": [
                "2024-01-01 08:00:00",
                "2024-01-01 09:15:00",
                "2024-01-02 10:00:00",
                "2024-01-03 11:20:00",
            ],
            "country": ["Indonesia", "Indonesia", "Singapore", "Malaysia"],
            "quantity": [2, 3, 1, 4],
            "unit_price": [10000, 15000, 20000, 12000],
            "customer_id": [101.0, None, 103.0, 104.0],
            "category": ["A", "A", "B", "C"],
        }
    )


@pytest.fixture
def csv_upload(sample_df: pd.DataFrame) -> bytes:
    buffer = io.StringIO()
    sample_df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")
