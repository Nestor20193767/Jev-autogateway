from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class TargetId(str, Enum):
    FAQ_BOT = "faq_bot"
    MODEL_FAST = "model_fast"
    MODEL_BALANCED = "model_balanced"
    MODEL_REASONING = "model_reasoning"
    AGENT_SQL = "agent_sql"
    AGENT_EXTERNAL = "agent_external"
    BLOCKED = "blocked"


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list)
    force_mock_jev: bool = False


class JevEvaluation(BaseModel):
    mode: str = "live"  # "live" | "simulator" | "fallback"
    model: str = "jev-latest"
    latency_ms: int
    choice: str
    choice_probabilities: dict[str, float] = Field(default_factory=dict)
    noul: dict[str, float] = Field(default_factory=dict)
    complexity_score: int = 2
    raw_note: str | None = None


class RouteDecision(BaseModel):
    target: TargetId
    target_label: str
    target_family: str  # "faq" | "model" | "agent" | "guardrail"
    model_or_engine: str
    reason: str
    estimated_cost_usd: float
    baseline_cost_usd: float
    cost_saved_usd: float
    jev: JevEvaluation


class ToolTrace(BaseModel):
    tool_name: str
    tool_input: dict[str, Any]
    tool_output: Any
    latency_ms: int
    status: str = "ok"
