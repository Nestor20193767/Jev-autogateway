export type TargetId =
  | "faq_bot"
  | "model_fast"
  | "model_balanced"
  | "model_reasoning"
  | "agent_sql"
  | "agent_external"
  | "blocked";

export interface JevEvaluation {
  mode: string;
  model: string;
  latency_ms: number;
  choice: string;
  choice_probabilities: Record<string, number>;
  noul: Record<string, number>;
  complexity_score: number;
  raw_note?: string | null;
}

export interface RouteDecision {
  target: TargetId;
  target_label: string;
  target_family: "faq" | "model" | "agent" | "guardrail";
  model_or_engine: string;
  reason: string;
  estimated_cost_usd: number;
  baseline_cost_usd: number;
  cost_saved_usd: number;
  jev: JevEvaluation;
}

export interface ToolTrace {
  tool_name: string;
  tool_input: Record<string, unknown>;
  tool_output: unknown;
  latency_ms: number;
  status: string;
}

export interface TurnRecord {
  id: string;
  userMessage: string;
  assistantMessage: string;
  phase: "evaluating" | "routing" | "running_tool" | "streaming" | "done" | "error";
  decision?: RouteDecision;
  activeToolName?: string;
  toolTraces: ToolTrace[];
  targetLatencyMs?: number;
  totalLatencyMs?: number;
}
