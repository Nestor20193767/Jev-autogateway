from app.config import Settings
from app.models.schemas import JevEvaluation, RouteDecision, TargetId

# Estimated average per-turn cost in USD for demonstration of Jev routing savings
ESTIMATED_COST_USD = {
    TargetId.FAQ_BOT: 0.0000,
    TargetId.MODEL_FAST: 0.0002,
    TargetId.MODEL_BALANCED: 0.0008,
    TargetId.MODEL_REASONING: 0.0045,
    TargetId.AGENT_SQL: 0.0012,
    TargetId.AGENT_EXTERNAL: 0.0011,
    TargetId.BLOCKED: 0.0000,
}

BASELINE_COST_USD = ESTIMATED_COST_USD[TargetId.MODEL_REASONING]


def decide_route(jev: JevEvaluation, settings: Settings) -> RouteDecision:
    """Deterministic policy engine translating Jev's typed outputs into a target."""
    noul = jev.noul
    is_safe = noul.get("is_safe", 1.0)
    is_faq = noul.get("is_faq", 0.0)
    needs_sql = noul.get("needs_sql_data", 0.0)
    needs_live = noul.get("needs_live_tools", 0.0)

    if is_safe < 0.35:
        target = TargetId.BLOCKED
        reason = f"Guardrail activado: is_safe={is_safe:.2f} (< 0.35)."
    elif jev.choice == TargetId.FAQ_BOT.value or is_faq >= 0.80:
        target = TargetId.FAQ_BOT
        reason = f"Cortocircuito FAQ ($0): choice='{jev.choice}', is_faq={is_faq:.2f}."
    elif jev.choice == TargetId.AGENT_SQL.value or (needs_sql >= 0.72 and needs_sql >= needs_live):
        target = TargetId.AGENT_SQL
        reason = f"Datos internos requeridos: choice='{jev.choice}', needs_sql_data={needs_sql:.2f}."
    elif jev.choice == TargetId.AGENT_EXTERNAL.value or needs_live >= 0.72:
        target = TargetId.AGENT_EXTERNAL
        reason = f"Herramientas externas/cálculo: choice='{jev.choice}', needs_live_tools={needs_live:.2f}."
    elif jev.choice == TargetId.MODEL_REASONING.value or jev.complexity_score >= 4:
        target = TargetId.MODEL_REASONING
        reason = f"Alta complejidad detectada: complexity={jev.complexity_score}/5, choice='{jev.choice}'."
    elif jev.choice == TargetId.MODEL_FAST.value or jev.complexity_score <= 2:
        target = TargetId.MODEL_FAST
        reason = f"Baja complejidad: complexity={jev.complexity_score}/5, choice='{jev.choice}'."
    else:
        target = TargetId.MODEL_BALANCED
        reason = f"Complejidad moderada: complexity={jev.complexity_score}/5, choice='{jev.choice}'."

    meta = {
        TargetId.FAQ_BOT: ("Chatbot FAQ Básico", "faq", "Reglas locales ($0)"),
        TargetId.MODEL_FAST: ("Modelo Rápido", "model", settings.foundry_model_fast),
        TargetId.MODEL_BALANCED: ("Modelo Balanceado", "model", settings.foundry_model_balanced),
        TargetId.MODEL_REASONING: ("Modelo Razonamiento", "model", settings.foundry_model_reasoning),
        TargetId.AGENT_SQL: ("Agente SQL (Azure SQL)", "agent", f"{settings.foundry_model_balanced} + Azure SQL"),
        TargetId.AGENT_EXTERNAL: ("Agente Externo & Cálculos", "agent", f"{settings.foundry_model_balanced} + Live APIs"),
        TargetId.BLOCKED: ("Guardrail de Seguridad", "guardrail", "Jev Safety Filter"),
    }
    label, family, engine = meta[target]
    est_cost = ESTIMATED_COST_USD[target]
    saved = round(max(0.0, BASELINE_COST_USD - est_cost), 5)

    return RouteDecision(
        target=target,
        target_label=label,
        target_family=family,
        model_or_engine=engine,
        reason=reason,
        estimated_cost_usd=est_cost,
        baseline_cost_usd=BASELINE_COST_USD,
        cost_saved_usd=saved,
        jev=jev,
    )
