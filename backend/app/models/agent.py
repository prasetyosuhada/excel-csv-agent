from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


ToolName = Literal[
    "profile_dataset",
    "preview_dataset",
    "transform_dataset",
    "generate_chart",
    "export_dataset",
]


class AgentAction(BaseModel):
    tool: ToolName
    description: str = ""
    input: dict[str, Any] = Field(default_factory=dict)


class AgentPlan(BaseModel):
    thought: str = ""
    answer_focus: str = ""
    actions: list[AgentAction] = Field(default_factory=list)
