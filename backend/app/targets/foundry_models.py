from collections.abc import AsyncGenerator

from openai import AsyncAzureOpenAI

from app.config import Settings
from app.models.schemas import ChatMessage, TargetId


SYSTEM_PROMPTS = {
    TargetId.MODEL_FAST: (
        "Eres el Modelo Rápido de JEVGestor. Responde de forma concisa, directa y clara en español."
    ),
    TargetId.MODEL_BALANCED: (
        "Eres el Modelo Balanceado de JEVGestor. Da respuestas bien estructuradas, claras y útiles en español."
    ),
    TargetId.MODEL_REASONING: (
        "Eres el Modelo de Razonamiento Profundo de JEVGestor. Analiza el problema con rigor técnico, "
        "estructura tu respuesta en pasos claros y explica los trade-offs en español."
    ),
}


def get_foundry_client(settings: Settings) -> AsyncAzureOpenAI:
    return AsyncAzureOpenAI(
        azure_endpoint=settings.azure_foundry_endpoint,
        api_key=settings.azure_foundry_api_key,
        api_version=settings.azure_foundry_api_version,
    )


def get_deployment_for_target(target: TargetId, settings: Settings) -> str:
    if target == TargetId.MODEL_FAST:
        return settings.foundry_model_fast
    if target == TargetId.MODEL_REASONING:
        return settings.foundry_model_reasoning
    return settings.foundry_model_balanced


async def stream_foundry_model(
    target: TargetId,
    message: str,
    history: list[ChatMessage],
    settings: Settings,
) -> AsyncGenerator[str, None]:
    if not settings.azure_foundry_endpoint or not settings.azure_foundry_api_key:
        yield (
            f"[Modo Demo sin Azure Foundry configurado] Respuesta simulada del destino **{target.value}** "
            f"para: _{message}_."
        )
        return

    client = get_foundry_client(settings)
    deployment = get_deployment_for_target(target, settings)
    is_reasoning = deployment.startswith("o1") or deployment.startswith("o3") or deployment.startswith("o4")

    messages: list[dict[str, str]] = [
        {"role": "developer" if is_reasoning else "system", "content": SYSTEM_PROMPTS[target]}
    ]
    for h in history[-6:]:
        messages.append({"role": h.role, "content": h.content})
    messages.append({"role": "user", "content": message})

    kwargs: dict = {
        "model": deployment,
        "messages": messages,
        "stream": True,
    }
    if is_reasoning:
        kwargs["max_completion_tokens"] = 1800
    else:
        kwargs["temperature"] = 0.4 if target == TargetId.MODEL_FAST else 0.7
        kwargs["max_tokens"] = 900 if target == TargetId.MODEL_FAST else 1400

    stream = await client.chat.completions.create(**kwargs)
    async for chunk in stream:
        if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
