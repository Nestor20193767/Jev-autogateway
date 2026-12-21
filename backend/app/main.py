import json
import time
import uuid
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.gateway.jev_client import evaluate_with_jev
from app.gateway.router import decide_route
from app.models.schemas import ChatRequest, TargetId
from app.targets.agent_external import run_external_agent
from app.targets.agent_sql import run_sql_agent
from app.targets.faq_bot import answer_faq
from app.targets.foundry_models import stream_foundry_model

settings = get_settings()

app = FastAPI(title="JEVGestor AI Gateway", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "jev_configured": bool(settings.typesafe_api_key),
        "foundry_configured": bool(settings.azure_foundry_endpoint and settings.azure_foundry_api_key),
        "azure_sql_configured": bool(settings.azure_sql_connection_string),
    }


@app.get("/api/config")
async def public_config() -> dict:
    return {
        "jev_model": settings.jev_model,
        "jev_mock_mode": settings.jev_mock_mode or not bool(settings.typesafe_api_key),
        "models": {
            "fast": settings.foundry_model_fast,
            "balanced": settings.foundry_model_balanced,
            "reasoning": settings.foundry_model_reasoning,
        },
        "sql_engine": "Azure SQL Serverless" if settings.azure_sql_connection_string else "SQLite Local",
    }


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    async def event_generator() -> AsyncGenerator[str, None]:
        turn_id = str(uuid.uuid4())[:8]
        t_total = time.perf_counter()

        yield _sse("jev_evaluating", {"turn_id": turn_id, "message": req.message})

        history_snippet = "\n".join(f"{m.role}: {m.content[:140]}" for m in req.history[-4:])
        jev_eval = await evaluate_with_jev(
            req.message, history_snippet, settings, force_mock=req.force_mock_jev
        )
        decision = decide_route(jev_eval, settings)

        yield _sse("jev_decided", {"turn_id": turn_id, "decision": decision.model_dump()})

        t_target = time.perf_counter()
        try:
            if decision.target == TargetId.BLOCKED:
                yield _sse(
                    "token_delta",
                    {
                        "turn_id": turn_id,
                        "delta": (
                            "⚠️ **Solicitud bloqueada por el Guardrail de Jev.** "
                            "Se detectó un patrón potencialmente inseguro o inyección de instrucciones."
                        ),
                    },
                )
            elif decision.target == TargetId.FAQ_BOT:
                answer, faq_id = answer_faq(req.message)
                yield _sse(
                    "agent_tool_result",
                    {
                        "turn_id": turn_id,
                        "trace": {
                            "tool_name": "faq_matcher",
                            "tool_input": {"query": req.message},
                            "tool_output": {"matched_faq_id": faq_id, "llm_tokens": 0},
                            "latency_ms": 2,
                            "status": "ok",
                        },
                    },
                )
                yield _sse("token_delta", {"turn_id": turn_id, "delta": answer})
            elif decision.target in (
                TargetId.MODEL_FAST,
                TargetId.MODEL_BALANCED,
                TargetId.MODEL_REASONING,
            ):
                async for delta in stream_foundry_model(
                    decision.target, req.message, req.history, settings
                ):
                    yield _sse("token_delta", {"turn_id": turn_id, "delta": delta})
            elif decision.target == TargetId.AGENT_SQL:
                async for kind, payload in run_sql_agent(req.message, req.history, settings):
                    if kind == "tool_start":
                        yield _sse("agent_tool_start", {"turn_id": turn_id, **payload})
                    elif kind == "tool_result":
                        yield _sse("agent_tool_result", {"turn_id": turn_id, "trace": payload})
                    elif kind == "token":
                        yield _sse("token_delta", {"turn_id": turn_id, "delta": payload})
            elif decision.target == TargetId.AGENT_EXTERNAL:
                async for kind, payload in run_external_agent(req.message, req.history, settings):
                    if kind == "tool_start":
                        yield _sse("agent_tool_start", {"turn_id": turn_id, **payload})
                    elif kind == "tool_result":
                        yield _sse("agent_tool_result", {"turn_id": turn_id, "trace": payload})
                    elif kind == "token":
                        yield _sse("token_delta", {"turn_id": turn_id, "delta": payload})
        except Exception as exc:
            yield _sse("token_delta", {"turn_id": turn_id, "delta": f"\n\n❌ Error ejecutando el destino: `{exc}`"})

        target_ms = int((time.perf_counter() - t_target) * 1000)
        total_ms = int((time.perf_counter() - t_total) * 1000)
        yield _sse(
            "done",
            {
                "turn_id": turn_id,
                "target_latency_ms": target_ms,
                "total_latency_ms": total_ms,
                "estimated_cost_usd": decision.estimated_cost_usd,
                "cost_saved_usd": decision.cost_saved_usd,
            },
        )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
