from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import get_settings
from app.core.session_store import SessionStore
from app.services.agent_graph import AgentRunner


def create_app() -> FastAPI:
    settings = get_settings()
    session_store = SessionStore(settings)
    agent_runner = AgentRunner(settings, session_store)

    app = FastAPI(title=settings.app_name)
    app.state.settings = settings
    app.state.session_store = session_store
    app.state.agent_runner = agent_runner
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=True,
    )
    app.include_router(router)
    return app


app = create_app()
