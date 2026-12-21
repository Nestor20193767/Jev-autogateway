import json
import re
import time
from collections.abc import AsyncGenerator
from typing import Any

from app.config import Settings
from app.db.connection import SCHEMA_DESCRIPTION, execute_readonly_sql
from app.models.schemas import ChatMessage, ToolTrace
from app.targets.foundry_models import get_foundry_client

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|MERGE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


def validate_readonly_sql(sql: str) -> str:
    cleaned = sql.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", cleaned).strip()
    if ";" in cleaned.rstrip(";"):
        raise ValueError("Solo se permite una única sentencia SELECT.")
    cleaned = cleaned.rstrip(";").strip()
    if not cleaned.upper().startswith("SELECT"):
        raise ValueError("Por seguridad, el Agente SQL solo ejecuta consultas SELECT.")
    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        raise ValueError("Consulta bloqueada: contiene palabras clave de escritura o DDL.")
    return cleaned


async def run_sql_agent(
    message: str,
    history: list[ChatMessage],
    settings: Settings,
) -> AsyncGenerator[tuple[str, Any], None]:
    """
    Agent 1 (SQL): Generates a safe SELECT query, runs it against Azure SQL Serverless
    (or SQLite fallback), emits tool traces, and streams the business explanation.
    """
    dialect = "T-SQL (Azure SQL Server)" if settings.azure_sql_connection_string else "SQLite"
    sql_prompt = (
        f"Eres un experto en {dialect}. Genera SOLO una consulta SQL SELECT válida (sin markdown ni explicación) "
        f"para responder la pregunta del usuario usando este esquema:\n{SCHEMA_DESCRIPTION}\n"
        f"Reglas: solo SELECT, sin modificar datos, usa alias claros en español."
    )

    t0 = time.perf_counter()
    if settings.azure_foundry_endpoint and settings.azure_foundry_api_key:
        client = get_foundry_client(settings)
        sql_resp = await client.chat.completions.create(
            model=settings.foundry_model_balanced,
            temperature=0.0,
            max_tokens=300,
            messages=[
                {"role": "system", "content": sql_prompt},
                {"role": "user", "content": message},
            ],
        )
        raw_sql = sql_resp.choices[0].message.content or ""
    else:
        raw_sql = (
            "SELECT p.nombre, SUM(d.cantidad) AS unidades, SUM(d.subtotal) AS ingresos "
            "FROM DetallePedidos d JOIN Productos p ON p.id = d.producto_id "
            "GROUP BY p.nombre ORDER BY ingresos DESC"
        )

    try:
        safe_sql = validate_readonly_sql(raw_sql)
    except ValueError as err:
        yield ("tool_result", ToolTrace(
            tool_name="run_readonly_sql_query",
            tool_input={"sql": raw_sql},
            tool_output={"error": str(err)},
            latency_ms=int((time.perf_counter() - t0) * 1000),
            status="blocked",
        ).model_dump())
        yield ("token", f"No pude ejecutar la consulta por seguridad: {err}")
        return

    yield ("tool_start", {"tool_name": "run_readonly_sql_query", "tool_input": {"sql": safe_sql, "engine": dialect}})

    t_db = time.perf_counter()
    try:
        engine_used, cols, rows = await execute_readonly_sql(safe_sql, settings)
        db_ms = int((time.perf_counter() - t_db) * 1000)
        trace = ToolTrace(
            tool_name="run_readonly_sql_query",
            tool_input={"sql": safe_sql, "engine": engine_used},
            tool_output={"columns": cols, "row_count": len(rows), "rows": rows[:15]},
            latency_ms=db_ms,
            status="ok",
        )
        yield ("tool_result", trace.model_dump())
    except Exception as exc:
        db_ms = int((time.perf_counter() - t_db) * 1000)
        yield ("tool_result", ToolTrace(
            tool_name="run_readonly_sql_query",
            tool_input={"sql": safe_sql},
            tool_output={"error": str(exc)},
            latency_ms=db_ms,
            status="error",
        ).model_dump())
        yield ("token", f"Ocurrió un error al consultar la base de datos: `{exc}`")
        return

    if not settings.azure_foundry_endpoint or not settings.azure_foundry_api_key:
        yield ("token", f"Resultados obtenidos desde **{engine_used}** ({len(rows)} filas):\n```json\n{json.dumps(rows, ensure_ascii=False, indent=2)}\n```")
        return

    client = get_foundry_client(settings)
    summary_stream = await client.chat.completions.create(
        model=settings.foundry_model_balanced,
        temperature=0.3,
        max_tokens=900,
        stream=True,
        messages=[
            {
                "role": "system",
                "content": (
                    "Eres el Agente SQL de JEVGestor. Presenta los resultados reales de la base de datos "
                    "en español de forma clara (usa tabla Markdown si hay varios registros) sin inventar datos."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Pregunta: {message}\n"
                    f"SQL ejecutado ({engine_used}): {safe_sql}\n"
                    f"Datos ({len(rows)} filas): {json.dumps(rows, ensure_ascii=False)}"
                ),
            },
        ],
    )
    async for chunk in summary_stream:
        if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
            yield ("token", chunk.choices[0].delta.content)
