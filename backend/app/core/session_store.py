from __future__ import annotations

import shutil
import threading
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.config import Settings
from app.models.api import ArtifactPayload, ChatMessage, FileInfo, SessionSnapshot
from app.models.session import ArtifactRecord, SessionRecord
from app.services.charts import build_initial_charts
from app.services.files import read_dataframe, sanitize_filename
from app.services.profiling import build_kpis, build_schema_summary, dataframe_to_preview


class SessionStore:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._settings.temp_root.mkdir(parents=True, exist_ok=True)
        self._sessions: dict[str, SessionRecord] = {}
        self._lock = threading.Lock()

    def create_session(self, file: UploadFile) -> SessionRecord:
        session_id = uuid.uuid4().hex
        session_dir = self._settings.temp_root / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        try:
            safe_name = sanitize_filename(file.filename or "dataset")
            original_path = session_dir / safe_name
            content = file.file.read()
            original_path.write_bytes(content)

            df = read_dataframe(original_path, safe_name)
            schema = build_schema_summary(df)
            preview = dataframe_to_preview(df)
            kpis = build_kpis(df, schema)
            charts = build_initial_charts(df, schema)
            file_info = FileInfo(
                filename=safe_name,
                file_type=Path(safe_name).suffix.lower().lstrip("."),
                size_bytes=len(content),
                rows=int(len(df)),
                columns=int(len(df.columns)),
                uploaded_at=datetime.utcnow(),
            )

            session = SessionRecord(
                session_id=session_id,
                file_info=file_info,
                temp_dir=session_dir,
                original_file_path=original_path,
                current_df=df,
                schema_summary=schema,
                preview_rows=preview,
                kpis=kpis,
                charts=charts,
            )
        except Exception:
            shutil.rmtree(session_dir, ignore_errors=True)
            raise

        with self._lock:
            self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> SessionRecord:
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found. Please upload the file again.",
            )
        return session

    def delete_session(self, session_id: str) -> None:
        session = self.get_session(session_id)
        with self._lock:
            self._sessions.pop(session_id, None)
        shutil.rmtree(session.temp_dir, ignore_errors=True)

    def artifact_payload(self, session_id: str, artifact: ArtifactRecord) -> ArtifactPayload:
        return ArtifactPayload(
            id=artifact.artifact_id,
            name=artifact.name,
            format=artifact.format,
            created_at=artifact.created_at,
            download_url=f"/api/sessions/{session_id}/artifacts/{artifact.artifact_id}",
        )

    def append_chat(self, session: SessionRecord, role: str, content: str) -> None:
        session.chat_history.append(ChatMessage(role=role, content=content, created_at=datetime.utcnow()))
        session.updated_at = datetime.utcnow()

    def update_dataframe(self, session: SessionRecord, df) -> None:
        session.current_df = df
        session.schema_summary = build_schema_summary(df)
        session.preview_rows = dataframe_to_preview(df)
        session.kpis = build_kpis(df, session.schema_summary)
        session.charts = build_initial_charts(df, session.schema_summary)
        session.file_info.rows = int(len(df))
        session.file_info.columns = int(len(df.columns))
        session.updated_at = datetime.utcnow()

    def add_chart(self, session: SessionRecord, chart) -> None:
        session.charts.append(chart)
        session.updated_at = datetime.utcnow()

    def add_artifact(self, session: SessionRecord, artifact: ArtifactRecord) -> None:
        session.artifacts.append(artifact)
        session.updated_at = datetime.utcnow()

    def get_artifact_path(self, session_id: str, artifact_id: str) -> Path:
        session = self.get_session(session_id)
        for artifact in session.artifacts:
            if artifact.artifact_id == artifact_id:
                return artifact.path
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found.")

    def snapshot(self, session: SessionRecord) -> SessionSnapshot:
        return SessionSnapshot(
            session_id=session.session_id,
            file_info=session.file_info,
            schema_summary=session.schema_summary,
            preview_rows=session.preview_rows,
            kpis=session.kpis,
            charts=session.charts,
            artifacts=[self.artifact_payload(session.session_id, artifact) for artifact in session.artifacts],
            chat_history=session.chat_history,
        )
