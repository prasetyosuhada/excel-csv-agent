from __future__ import annotations

import os

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def create_test_client() -> TestClient:
    os.environ.pop("GOOGLE_API_KEY", None)
    os.environ.pop("GEMINI_API_KEY", None)
    get_settings.cache_clear()
    return TestClient(create_app())


def test_health_reports_heuristic_mode() -> None:
    client = create_test_client()
    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["llm_configured"] is False
    assert "heuristic" in payload["mode"]


def test_create_session_from_csv(csv_upload: bytes) -> None:
    client = create_test_client()
    response = client.post(
        "/api/sessions",
        files={"file": ("retail.csv", csv_upload, "text/csv")},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["session_id"]
    assert payload["file_info"]["rows"] == 4
    assert len(payload["charts"]) >= 3


def test_chat_generates_top_country_chart(csv_upload: bytes) -> None:
    client = create_test_client()
    session_response = client.post(
        "/api/sessions",
        files={"file": ("retail.csv", csv_upload, "text/csv")},
    )
    session_id = session_response.json()["session_id"]

    chat_response = client.post(
        f"/api/sessions/{session_id}/chat",
        json={"message": "buat chart top 10 country by revenue"},
    )

    assert chat_response.status_code == 200
    payload = chat_response.json()
    assert payload["new_charts"]
    assert any("Gemini API key" in warning for warning in payload["warnings"])


def test_chat_drop_null_and_export_xlsx(csv_upload: bytes) -> None:
    client = create_test_client()
    session_response = client.post(
        "/api/sessions",
        files={"file": ("retail.csv", csv_upload, "text/csv")},
    )
    session_id = session_response.json()["session_id"]

    chat_response = client.post(
        f"/api/sessions/{session_id}/chat",
        json={"message": "hapus baris customer_id kosong lalu export ke xlsx"},
    )

    assert chat_response.status_code == 200
    payload = chat_response.json()
    assert payload["new_artifacts"]

    refreshed = client.get(f"/api/sessions/{session_id}")
    assert refreshed.status_code == 200
    assert refreshed.json()["file_info"]["rows"] == 3


def test_invalid_upload_returns_400() -> None:
    client = create_test_client()
    response = client.post(
        "/api/sessions",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]
