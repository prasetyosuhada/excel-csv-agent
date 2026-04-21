from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse, JSONResponse

from app.models.api import ChatRequest, ChatResponse, HealthResponse, SessionSnapshot

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    agent_runner = request.app.state.agent_runner
    missing = [] if settings.llm_configured else ["GOOGLE_API_KEY or GEMINI_API_KEY"]
    return HealthResponse(
        status="ok",
        llm_configured=settings.llm_configured,
        model=settings.model_name,
        mode=agent_runner.mode,
        missing_env_vars=missing,
    )


@router.post("/sessions", response_model=SessionSnapshot, status_code=status.HTTP_201_CREATED)
async def create_session(request: Request, file: UploadFile = File(...)) -> SessionSnapshot:
    if not file.filename:
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": "No file uploaded."})
    try:
        session = request.app.state.session_store.create_session(file)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    finally:
        await file.close()
    return request.app.state.session_store.snapshot(session)


@router.get("/sessions/{session_id}", response_model=SessionSnapshot)
def get_session(request: Request, session_id: str) -> SessionSnapshot:
    session = request.app.state.session_store.get_session(session_id)
    return request.app.state.session_store.snapshot(session)


@router.post("/sessions/{session_id}/chat", response_model=ChatResponse)
def chat(request: Request, session_id: str, payload: ChatRequest) -> ChatResponse:
    session = request.app.state.session_store.get_session(session_id)
    return request.app.state.agent_runner.run(session, payload.message)


@router.get("/sessions/{session_id}/artifacts/{artifact_id}")
def get_artifact(request: Request, session_id: str, artifact_id: str) -> FileResponse:
    path = request.app.state.session_store.get_artifact_path(session_id, artifact_id)
    return FileResponse(path, filename=path.name)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(request: Request, session_id: str) -> Response:
    request.app.state.session_store.delete_session(session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
