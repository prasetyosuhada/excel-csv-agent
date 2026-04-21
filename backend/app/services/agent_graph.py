from __future__ import annotations

import json
import re
from typing import Any, TypedDict

from app.config import Settings
from app.core.session_store import SessionStore
from app.models.agent import AgentAction, AgentPlan
from app.models.api import ChartPayload, ChatResponse
from app.models.session import SessionRecord
from app.services.artifacts import export_dataframe
from app.services.charts import generate_chart_from_spec
from app.services.profiling import build_schema_summary, dataframe_to_preview
from app.services.transforms import apply_transform

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except ImportError:  # pragma: no cover - runtime fallback
    ChatGoogleGenerativeAI = None

try:
    from langgraph.graph import END, StateGraph
except ImportError:  # pragma: no cover - runtime fallback
    END = "__end__"
    StateGraph = None


class AgentState(TypedDict, total=False):
    session: SessionRecord
    user_message: str
    plan: AgentPlan
    tool_results: list[dict[str, Any]]
    new_charts: list[ChartPayload]
    new_artifacts: list[Any]
    actions_taken: list[str]
    warnings: list[str]
    answer: str


class AgentRunner:
    def __init__(self, settings: Settings, session_store: SessionStore) -> None:
        self.settings = settings
        self.session_store = session_store
        self.llm = self._build_llm()
        self.graph = self._build_graph()

    @property
    def mode(self) -> str:
        if self.graph is not None and self.llm is not None:
            return "langgraph_gemini"
        if self.graph is not None:
            return "langgraph_heuristic"
        if self.llm is not None:
            return "sequential_gemini"
        return "sequential_heuristic"

    def _build_llm(self):
        if not self.settings.llm_configured or ChatGoogleGenerativeAI is None:
            return None
        return ChatGoogleGenerativeAI(
            model=self.settings.model_name,
            google_api_key=self.settings.api_key,
            temperature=0.1,
        )

    def _build_graph(self):
        if StateGraph is None:
            return None

        workflow = StateGraph(AgentState)
        workflow.add_node("planner", self._planner_node)
        workflow.add_node("executor", self._executor_node)
        workflow.add_node("responder", self._responder_node)
        workflow.set_entry_point("planner")
        workflow.add_edge("planner", "executor")
        workflow.add_edge("executor", "responder")
        workflow.add_edge("responder", END)
        return workflow.compile()

    def run(self, session: SessionRecord, user_message: str) -> ChatResponse:
        self.session_store.append_chat(session, "user", user_message)
        state: AgentState = {
            "session": session,
            "user_message": user_message,
            "warnings": [],
            "tool_results": [],
            "new_charts": [],
            "new_artifacts": [],
            "actions_taken": [],
        }

        if self.graph is not None:
            result = self.graph.invoke(state)
        else:
            result = self._responder_node(self._executor_node(self._planner_node(state)))

        answer = result.get("answer", "I analyzed your request.")
        self.session_store.append_chat(session, "assistant", answer)
        return ChatResponse(
            answer=answer,
            actions_taken=result.get("actions_taken", []),
            new_charts=result.get("new_charts", []),
            new_artifacts=[
                self.session_store.artifact_payload(session.session_id, artifact)
                for artifact in result.get("new_artifacts", [])
            ],
            warnings=result.get("warnings", []),
        )

    def _planner_node(self, state: AgentState) -> AgentState:
        session = state["session"]
        user_message = state["user_message"]
        warnings = list(state.get("warnings", []))

        if self.llm is None:
            if not self.settings.llm_configured:
                warnings.append(
                    "Gemini API key is not configured. The agent is running in heuristic mode."
                )
            plan = self._heuristic_plan(session, user_message)
            return {"plan": plan, "warnings": warnings}

        prompt = self._build_planner_prompt(session, user_message)
        try:
            response = self.llm.invoke(prompt)
            content = getattr(response, "content", response)
            plan = self._parse_plan_json(content)
        except Exception as exc:  # pragma: no cover - external service failure
            warnings.append(f"Gemini planning failed. Falling back to heuristic planning. ({exc})")
            plan = self._heuristic_plan(session, user_message)

        return {"plan": plan, "warnings": warnings}

    def _executor_node(self, state: AgentState) -> AgentState:
        session = state["session"]
        plan = state["plan"]
        warnings = list(state.get("warnings", []))
        tool_results: list[dict[str, Any]] = []
        new_charts: list[ChartPayload] = []
        new_artifacts: list[Any] = []
        actions_taken: list[str] = []

        working_df = session.current_df.copy()
        transformed_session = False

        for action in plan.actions:
            try:
                if action.tool == "profile_dataset":
                    summary = build_schema_summary(working_df)
                    tool_results.append(
                        {
                            "tool": action.tool,
                            "rows": int(len(working_df)),
                            "columns": len(working_df.columns),
                            "numeric_columns": summary.numeric_columns,
                            "categorical_columns": summary.categorical_columns,
                            "datetime_columns": summary.datetime_columns,
                        }
                    )
                    actions_taken.append(action.description or "Profiled the dataset.")
                elif action.tool == "preview_dataset":
                    limit = int(action.input.get("limit", 10))
                    preview = dataframe_to_preview(working_df, limit=limit)
                    tool_results.append(
                        {"tool": action.tool, "preview": preview.model_dump(), "limit": limit}
                    )
                    actions_taken.append(action.description or f"Previewed {limit} rows.")
                elif action.tool == "transform_dataset":
                    operation = action.input.get("operation")
                    params = action.input.get("params", {})
                    apply_to_session = bool(action.input.get("apply_to_session", False))
                    transformed, summary_text, preview = apply_transform(working_df, operation, params)
                    working_df = transformed
                    tool_results.append(
                        {
                            "tool": action.tool,
                            "operation": operation,
                            "summary": summary_text,
                            "preview": preview.model_dump(),
                            "shape": [int(len(transformed)), int(len(transformed.columns))],
                        }
                    )
                    actions_taken.append(action.description or summary_text)
                    if apply_to_session:
                        self.session_store.update_dataframe(session, transformed)
                        transformed_session = True
                elif action.tool == "generate_chart":
                    chart = generate_chart_from_spec(
                        working_df,
                        action.input,
                        source=action.input.get("source", "chat"),
                    )
                    self.session_store.add_chart(session, chart)
                    new_charts.append(chart)
                    tool_results.append({"tool": action.tool, "title": chart.title})
                    actions_taken.append(action.description or f"Generated chart '{chart.title}'.")
                elif action.tool == "export_dataset":
                    artifact = export_dataframe(
                        working_df,
                        session.temp_dir,
                        action.input.get("format", "csv"),
                        action.input.get("filename_hint"),
                    )
                    self.session_store.add_artifact(session, artifact)
                    new_artifacts.append(artifact)
                    tool_results.append(
                        {"tool": action.tool, "name": artifact.name, "format": artifact.format}
                    )
                    actions_taken.append(action.description or f"Exported {artifact.name}.")
            except Exception as exc:
                warnings.append(f"{action.tool} failed: {exc}")

        if transformed_session and not new_charts:
            tool_results.append(
                {
                    "tool": "session_refresh",
                    "summary": "The session dataset, KPIs, and default charts were refreshed.",
                }
            )

        return {
            "tool_results": tool_results,
            "new_charts": new_charts,
            "new_artifacts": new_artifacts,
            "actions_taken": actions_taken,
            "warnings": warnings,
            "session": session,
            "user_message": state["user_message"],
            "plan": plan,
        }

    def _responder_node(self, state: AgentState) -> AgentState:
        session = state["session"]
        user_message = state["user_message"]
        tool_results = state.get("tool_results", [])
        warnings = list(state.get("warnings", []))
        actions_taken = state.get("actions_taken", [])

        if self.llm is not None:
            prompt = self._build_response_prompt(user_message, session, tool_results, warnings)
            try:
                response = self.llm.invoke(prompt)
                answer = getattr(response, "content", response)
                if isinstance(answer, list):
                    answer = "\n".join(str(item) for item in answer)
                answer = str(answer).strip()
            except Exception as exc:  # pragma: no cover - external service failure
                warnings.append(f"Gemini response synthesis failed. ({exc})")
                answer = self._fallback_answer(session, user_message, tool_results, warnings)
        else:
            answer = self._fallback_answer(session, user_message, tool_results, warnings)

        return {
            "answer": answer,
            "new_charts": state.get("new_charts", []),
            "new_artifacts": state.get("new_artifacts", []),
            "actions_taken": actions_taken,
            "warnings": warnings,
        }

    def _build_planner_prompt(self, session: SessionRecord, user_message: str) -> str:
        schema = session.schema_summary.model_dump()
        prompt = f"""
You are planning tool usage for a local Excel/CSV analytics agent.
Return JSON only with this shape:
{{
  "thought": "short reasoning",
  "answer_focus": "short summary of what the assistant should explain",
  "actions": [
    {{
      "tool": "profile_dataset|preview_dataset|transform_dataset|generate_chart|export_dataset",
      "description": "short action label",
      "input": {{}}
    }}
  ]
}}

Rules:
- Never generate arbitrary Python code.
- Use only whitelisted transform operations: filter_rows, select_columns, drop_columns, rename_columns, fill_nulls, drop_nulls, parse_datetime, sort_rows, groupby_aggregate, derive_column.
- If the user asks for cleaning that should affect the session, set transform_dataset.input.apply_to_session=true.
- If the user asks for export, add export_dataset after the relevant transforms.
- If the user asks for a chart, include generate_chart with chart_type, x, y, aggregation, limit, title, description.
- If the question needs revenue and the dataset has quantity and unit_price columns, derive revenue with multiply.
- Keep actions minimal and practical.

Dataset schema summary:
{json.dumps(schema, default=str)}

User message:
{user_message}
"""
        return prompt.strip()

    def _build_response_prompt(
        self,
        user_message: str,
        session: SessionRecord,
        tool_results: list[dict[str, Any]],
        warnings: list[str],
    ) -> str:
        summary = {
            "file": session.file_info.model_dump(),
            "kpis": [item.model_dump() for item in session.kpis],
            "tool_results": tool_results,
            "warnings": warnings,
        }
        prompt = f"""
You are a helpful Indonesian-speaking data assistant.
Write a concise answer for the user based on the executed tool results.
Mention any important warnings naturally.
Do not claim you did work that is not present in the tool results.

User message:
{user_message}

Execution summary:
{json.dumps(summary, default=str)}
"""
        return prompt.strip()

    def _parse_plan_json(self, content: Any) -> AgentPlan:
        raw = content if isinstance(content, str) else json.dumps(content, default=str)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError("Model did not return JSON.")
        data = json.loads(match.group(0))
        plan = AgentPlan.model_validate(data)
        if not plan.actions:
            plan.actions = [AgentAction(tool="profile_dataset", description="Profile the dataset.")]
        return plan

    def _heuristic_plan(self, session: SessionRecord, user_message: str) -> AgentPlan:
        lower = user_message.lower()
        columns = list(session.current_df.columns)

        def find_column(*keywords: str) -> str | None:
            lowered = {column.lower(): column for column in columns}
            for column_lower, original in lowered.items():
                if all(keyword in column_lower for keyword in keywords):
                    return original
            return None

        actions: list[AgentAction] = []
        actions.append(AgentAction(tool="profile_dataset", description="Profiled the current dataset."))

        if "preview" in lower or "contoh data" in lower:
            actions.append(
                AgentAction(
                    tool="preview_dataset",
                    description="Previewed a sample of the dataset.",
                    input={"limit": 10},
                )
            )

        if any(token in lower for token in ["hapus", "drop", "remove"]) and any(
            token in lower for token in ["null", "kosong", "empty", "missing"]
        ):
            target = None
            for column in columns:
                if column.lower() in lower:
                    target = column
                    break
            params = {"columns": [target]} if target else {}
            actions.append(
                AgentAction(
                    tool="transform_dataset",
                    description="Removed rows with missing values.",
                    input={"operation": "drop_nulls", "params": params, "apply_to_session": True},
                )
            )

        if "rename" in lower or "ganti nama kolom" in lower:
            rename_match = re.search(r"rename\s+(\w+)\s+to\s+(\w+)", lower)
            if rename_match:
                source = find_column(rename_match.group(1))
                if source:
                    actions.append(
                        AgentAction(
                            tool="transform_dataset",
                            description=f"Renamed column {source}.",
                            input={
                                "operation": "rename_columns",
                                "params": {"mapping": {source: rename_match.group(2)}},
                                "apply_to_session": True,
                            },
                        )
                    )

        country_col = find_column("country")
        quantity_col = find_column("quantity")
        price_col = find_column("unit", "price") or find_column("price")

        if "top" in lower and country_col and quantity_col and price_col:
            actions.append(
                AgentAction(
                    tool="transform_dataset",
                    description="Derived a revenue column for analysis.",
                    input={
                        "operation": "derive_column",
                        "params": {
                            "new_column": "revenue",
                            "operation": "multiply",
                            "left": quantity_col,
                            "right": price_col,
                        },
                        "apply_to_session": False,
                    },
                )
            )
            actions.append(
                AgentAction(
                    tool="transform_dataset",
                    description="Aggregated revenue by country.",
                    input={
                        "operation": "groupby_aggregate",
                        "params": {
                            "group_by": [country_col],
                            "metrics": [{"column": "revenue", "agg": "sum", "as": "total_revenue"}],
                            "sort_by": "total_revenue",
                            "ascending": False,
                            "limit": 10,
                        },
                        "apply_to_session": False,
                    },
                )
            )
            if any(token in lower for token in ["chart", "grafik", "plot", "top 10"]):
                actions.append(
                    AgentAction(
                        tool="generate_chart",
                        description="Generated a bar chart for top countries by revenue.",
                        input={
                            "chart_type": "bar",
                            "x": country_col,
                            "y": "total_revenue",
                            "aggregation": "none",
                            "limit": 10,
                            "title": "Top 10 Countries by Revenue",
                            "description": "Revenue aggregated by country.",
                            "sort_desc": True,
                        },
                    )
                )

        if not actions:
            actions.append(AgentAction(tool="profile_dataset", description="Profiled the dataset."))

        if any(token in lower for token in ["chart", "grafik", "plot"]) and not any(
            action.tool == "generate_chart" for action in actions
        ):
            category_col = session.schema_summary.categorical_columns[:1]
            if category_col:
                actions.append(
                    AgentAction(
                        tool="generate_chart",
                        description="Generated a count chart.",
                        input={
                            "chart_type": "bar",
                            "x": category_col[0],
                            "aggregation": "count",
                            "limit": 10,
                            "title": f"Top {category_col[0]} Values",
                            "description": "Top categories by count.",
                            "sort_desc": True,
                        },
                    )
                )

        if "xlsx" in lower or "excel" in lower:
            actions.append(
                AgentAction(
                    tool="export_dataset",
                    description="Exported the current working dataset to Excel.",
                    input={"format": "xlsx", "filename_hint": "agent_export"},
                )
            )
        elif "csv" in lower and "export" in lower:
            actions.append(
                AgentAction(
                    tool="export_dataset",
                    description="Exported the current working dataset to CSV.",
                    input={"format": "csv", "filename_hint": "agent_export"},
                )
            )

        return AgentPlan(
            thought="Heuristic plan because LLM or its dependencies are unavailable.",
            answer_focus="Explain the dataset actions and key outcome to the user.",
            actions=actions,
        )

    def _fallback_answer(
        self,
        session: SessionRecord,
        user_message: str,
        tool_results: list[dict[str, Any]],
        warnings: list[str],
    ) -> str:
        lines = [
            f"Saya memproses permintaan: {user_message}",
            f"Dataset aktif berisi {len(session.current_df):,} baris dan {len(session.current_df.columns):,} kolom.",
        ]

        if tool_results:
            for result in tool_results:
                if result["tool"] == "profile_dataset":
                    lines.append(
                        "Kolom numerik: "
                        + ", ".join(result.get("numeric_columns", [])[:5] or ["tidak ada"])
                    )
                elif result["tool"] == "transform_dataset":
                    lines.append(result.get("summary", "Transform selesai."))
                elif result["tool"] == "generate_chart":
                    lines.append(f"Chart baru dibuat: {result.get('title')}.")
                elif result["tool"] == "export_dataset":
                    lines.append(f"File ekspor siap: {result.get('name')}.")
        if warnings:
            lines.append("Catatan: " + " ".join(warnings))

        return "\n".join(lines)
