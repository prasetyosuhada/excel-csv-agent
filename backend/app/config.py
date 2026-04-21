from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    app_name: str = "Excel CSV Agent API"
    model_name: str = "gemini-2.5-flash"
    frontend_origin: str = "http://localhost:5173"
    api_key: str | None = None
    temp_root: Path = Path.cwd() / ".agent_tmp"

    @property
    def llm_configured(self) -> bool:
        return bool(self.api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")
    temp_root = Path(os.getenv("AGENT_TEMP_ROOT", Path.cwd() / ".agent_tmp"))
    return Settings(
        api_key=api_key,
        frontend_origin=frontend_origin,
        model_name=model_name,
        temp_root=temp_root,
    )
