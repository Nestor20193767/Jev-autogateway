import ast
import json
import operator
import time
from collections.abc import AsyncGenerator
from typing import Any

import httpx

from app.config import Settings
from app.models.schemas import ChatMessage, ToolTrace
from app.targets.foundry_models import get_foundry_client

SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def safe_calculate(expression: str) -> dict[str, Any]:
    """Evaluates arithmetic/financial expressions safely via AST (no eval)."""
    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPS:
            return SAFE_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPS:
            return SAFE_OPS[type(node.op)](_eval(node.operand))
        raise ValueError("Operación no permitida en la calculadora.")

    tree = ast.parse(expression, mode="eval")
    result = _eval(tree.body)
    return {"expression": expression, "result": round(result, 4)}


async def tool_get_exchange_rate(from_currency: str, to_currency: str, amount: float = 1.0) -> dict[str, Any]:
    f_cur = from_currency.upper().strip()
    t_cur = to_currency.upper().strip()
    async with httpx.AsyncClient(timeout=8.0) as client:
        r = await client.get(
            "https://api.frankfurter.app/latest",
            params={"amount": amount, "from": f_cur, "to": t_cur},
        )
        r.raise_for_status()
        data = r.json()
    return {
        "from": f_cur,
        "to": t_cur,
        "amount": amount,
        "converted": data.get("rates", {}).get(t_cur),
        "date": data.get("date"),
        "source": "Frankfurter (ECB)",
    }


async def tool_get_weather(city: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=8.0) as client:
        geo = await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "es", "format": "json"},
        )
        geo.raise_for_status()
        results = geo.json().get("results") or []
        if not results:
            return {"error": f"No se encontró la ciudad '{city}'."}
        place = results[0]
        w = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,wind_speed_10m,relative_humidity_2m",
            },
        )
        w.raise_for_status()
        curr = w.json().get("current", {})
    return {
        "city": f"{place.get('name')}, {place.get('country', '')}",
        "temperature_c": curr.get("temperature_2m"),
        "humidity_pct": curr.get("relative_humidity_2m"),
        "wind_kmh": curr.get("wind_speed_10m"),
        "source": "Open-Meteo",
    }


async def tool_search_wikipedia(query: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "JEVGestor/1.0"}) as client:
        r = await client.get(
            "https://es.wikipedia.org/w/api.php",
            params={"action": "opensearch", "search": query, "limit": 3, "format": "json"},
        )
        r.raise_for_status()
        data = r.json()
    titles = data[1] if len(data) > 1 else []
    links = data[3] if len(data) > 3 else []
    return {"query": query, "results": [{"title": t, "url": u} for t, u in zip(titles, links)]}


EXTERNAL_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_exchange_rate",
            "description": "Obtiene el tipo de cambio en tiempo real y convierte un monto entre divisas (ej. EUR a USD, USD a MXN).",
            "parameters": {
                "type": "object",
                "properties": {
                    "from_currency": {"type": "string", "description": "Código ISO de 3 letras origen (ej. EUR, USD)"},
                    "to_currency": {"type": "string", "description": "Código ISO de 3 letras destino (ej. USD, MXN)"},
                    "amount": {"type": "number", "description": "Monto a convertir", "default": 1.0},
                },
                "required": ["from_currency", "to_currency"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Obtiene el clima actual (temperatura, humedad y viento) de una ciudad en tiempo real.",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "Nombre de la ciudad"}},
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_wikipedia",
            "description": "Busca artículos enciclopédicos en Wikipedia en español.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "financial_calculator",
            "description": "Evalúa expresiones matemáticas o financieras exactas (ej. '10000 * (1 + 0.08)**5').",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string"}},
                "required": ["expression"],
            },
        },
    },
]


async def _dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "get_exchange_rate":
        return await tool_get_exchange_rate(
            args["from_currency"], args["to_currency"], float(args.get("amount", 1.0))
        )
    if name == "get_weather":
        return await tool_get_weather(args["city"])
    if name == "search_wikipedia":
        return await tool_search_wikipedia(args["query"])
    if name == "financial_calculator":
        return safe_calculate(args["expression"])
    return {"error": f"Herramienta desconocida: {name}"}


async def run_external_agent(
    message: str,
    history: list[ChatMessage],
    settings: Settings,
) -> AsyncGenerator[tuple[str, Any], None]:
    """Agent 2 (External Tools & Calculations): Live APIs + safe AST calculator via Tool Calling."""
    if not settings.azure_foundry_endpoint or not settings.azure_foundry_api_key:
        yield ("token", "[Modo Demo sin Azure Foundry] El Agente Externo requiere credenciales de Foundry para Tool Calling.")
        return

    client = get_foundry_client(settings)
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "Eres el Agente de Investigación y Herramientas Externas de JEVGestor. "
                "Usa tus herramientas en vivo (clima, divisas, Wikipedia, calculadora financiera) "
                "para responder con datos reales y precisos en español."
            ),
        },
        {"role": "user", "content": message},
    ]

    first = await client.chat.completions.create(
        model=settings.foundry_model_balanced,
        temperature=0.2,
        messages=messages,
        tools=EXTERNAL_TOOLS_SCHEMA,
        tool_choice="auto",
    )
    assistant_msg = first.choices[0].message

    if not assistant_msg.tool_calls:
        yield ("token", assistant_msg.content or "Sin respuesta.")
        return

    messages.append(assistant_msg.model_dump())
    for tc in assistant_msg.tool_calls:
        fn_name = tc.function.name
        fn_args = json.loads(tc.function.arguments or "{}")
        yield ("tool_start", {"tool_name": fn_name, "tool_input": fn_args})
        t0 = time.perf_counter()
        try:
            result = await _dispatch_tool(fn_name, fn_args)
            status = "ok"
        except Exception as exc:
            result = {"error": str(exc)}
            status = "error"
        ms = int((time.perf_counter() - t0) * 1000)
        yield ("tool_result", ToolTrace(
            tool_name=fn_name,
            tool_input=fn_args,
            tool_output=result,
            latency_ms=ms,
            status=status,
        ).model_dump())
        messages.append({
            "role": "tool",
            "tool_call_id": tc.id,
            "content": json.dumps(result, ensure_ascii=False),
        })

    final_stream = await client.chat.completions.create(
        model=settings.foundry_model_balanced,
        temperature=0.3,
        stream=True,
        messages=messages,
    )
    async for chunk in final_stream:
        if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
            yield ("token", chunk.choices[0].delta.content)
