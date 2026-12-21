import { useMemo } from "react";
import {
  Background,
  Controls,
  Handle,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import type { TargetId, TurnRecord } from "../types/gateway";

interface FlowNodeData {
  label: string;
  subtitle: string;
  badge?: string;
  color: string;
  active: boolean;
  pulsing?: boolean;
  [key: string]: unknown;
}

function GatewayNode({ data }: NodeProps) {
  const d = data as FlowNodeData;
  return (
    <div
      className={`rounded-xl border px-3.5 py-2.5 min-w-[170px] transition-all duration-300 shadow-lg ${
        d.active
          ? "bg-slate-900 text-white scale-[1.03]"
          : "bg-slate-900/60 border-slate-800 text-slate-400 opacity-60"
      } ${d.pulsing ? "animate-pulse" : ""}`}
      style={{
        borderColor: d.active ? d.color : undefined,
        boxShadow: d.active ? `0 0 22px -4px ${d.color}` : undefined,
      }}
    >
      <Handle type="target" position={Position.Left} className="!bg-slate-500 !w-2 !h-2" />
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold tracking-wide">{d.label}</span>
        {d.badge && (
          <span
            className="text-[10px] font-semibold px-1.5 py-0.5 rounded-full"
            style={{
              backgroundColor: d.active ? `${d.color}33` : "#1e293b",
              color: d.active ? d.color : "#94a3b8",
            }}
          >
            {d.badge}
          </span>
        )}
      </div>
      <div className="text-[11px] text-slate-400 mt-0.5 truncate max-w-[190px]">{d.subtitle}</div>
      <Handle type="source" position={Position.Right} className="!bg-slate-500 !w-2 !h-2" />
    </div>
  );
}

const nodeTypes = { gateway: GatewayNode };

const TARGET_COLORS: Record<TargetId, string> = {
  faq_bot: "#10b981",
  model_fast: "#38bdf8",
  model_balanced: "#6366f1",
  model_reasoning: "#a855f7",
  agent_sql: "#f59e0b",
  agent_external: "#ec4899",
  blocked: "#ef4444",
};

interface Props {
  turn: TurnRecord | null;
}

export function FlowCanvas({ turn }: Props) {
  const activeTarget = turn?.decision?.target;
  const isEvaluating = turn?.phase === "evaluating";
  const isRunningTool = turn?.phase === "running_tool";

  const nodes: Node[] = useMemo(() => {
    const hasTurn = Boolean(turn);
    return [
      {
        id: "user",
        type: "gateway",
        position: { x: 10, y: 210 },
        data: {
          label: "Mensaje Usuario",
          subtitle: turn ? turn.userMessage.slice(0, 28) + (turn.userMessage.length > 28 ? "..." : "") : "Esperando mensaje...",
          badge: "INPUT",
          color: "#94a3b8",
          active: hasTurn,
        },
      },
      {
        id: "jev",
        type: "gateway",
        position: { x: 240, y: 210 },
        data: {
          label: "Jev (System One)",
          subtitle: turn?.decision
            ? `${turn.decision.jev.latency_ms} ms · ${turn.decision.jev.mode.toUpperCase()}`
            : isEvaluating
            ? "Evaluando Choice/Score/Noul..."
            : "Router Tipado",
          badge: "GATEWAY",
          color: "#22d3ee",
          active: hasTurn,
          pulsing: isEvaluating,
        },
      },
      {
        id: "faq_bot",
        type: "gateway",
        position: { x: 510, y: 10 },
        data: {
          label: "Chatbot FAQ Básico",
          subtitle: "Reglas predefinidas · $0",
          badge: "FAQ",
          color: TARGET_COLORS.faq_bot,
          active: activeTarget === "faq_bot",
        },
      },
      {
        id: "model_fast",
        type: "gateway",
        position: { x: 510, y: 95 },
        data: {
          label: "Modelo 1 · Rápido",
          subtitle: "Foundry · gpt-4.1-nano",
          badge: "MODELO",
          color: TARGET_COLORS.model_fast,
          active: activeTarget === "model_fast",
        },
      },
      {
        id: "model_balanced",
        type: "gateway",
        position: { x: 510, y: 180 },
        data: {
          label: "Modelo 2 · Balanceado",
          subtitle: "Foundry · gpt-4.1-mini",
          badge: "MODELO",
          color: TARGET_COLORS.model_balanced,
          active: activeTarget === "model_balanced",
        },
      },
      {
        id: "model_reasoning",
        type: "gateway",
        position: { x: 510, y: 265 },
        data: {
          label: "Modelo 3 · Razonamiento",
          subtitle: "Foundry · o4-mini",
          badge: "MODELO",
          color: TARGET_COLORS.model_reasoning,
          active: activeTarget === "model_reasoning",
        },
      },
      {
        id: "agent_sql",
        type: "gateway",
        position: { x: 510, y: 350 },
        data: {
          label: "Agente 1 · SQL",
          subtitle: "Azure SQL Serverless",
          badge: "AGENTE",
          color: TARGET_COLORS.agent_sql,
          active: activeTarget === "agent_sql",
          pulsing: activeTarget === "agent_sql" && isRunningTool,
        },
      },
      {
        id: "agent_external",
        type: "gateway",
        position: { x: 510, y: 435 },
        data: {
          label: "Agente 2 · Externo",
          subtitle: "Clima, Divisas, Wiki, Calc",
          badge: "AGENTE",
          color: TARGET_COLORS.agent_external,
          active: activeTarget === "agent_external",
          pulsing: activeTarget === "agent_external" && isRunningTool,
        },
      },
    ];
  }, [turn, activeTarget, isEvaluating, isRunningTool]);

  const edges: Edge[] = useMemo(() => {
    const targets: TargetId[] = [
      "faq_bot",
      "model_fast",
      "model_balanced",
      "model_reasoning",
      "agent_sql",
      "agent_external",
    ];

    const list: Edge[] = [
      {
        id: "e-user-jev",
        source: "user",
        target: "jev",
        animated: Boolean(turn),
        style: { stroke: turn ? "#22d3ee" : "#334155", strokeWidth: turn ? 2.5 : 1.5 },
      },
    ];

    for (const t of targets) {
      const isWinner = activeTarget === t;
      const prob = turn?.decision?.jev.choice_probabilities?.[t];
      list.push({
        id: `e-jev-${t}`,
        source: "jev",
        target: t,
        animated: isWinner,
        label: prob !== undefined ? `${Math.round(prob * 100)}%` : undefined,
        labelStyle: {
          fill: isWinner ? "#ffffff" : "#64748b",
          fontSize: 10,
          fontWeight: isWinner ? 700 : 400,
        },
        labelBgStyle: { fill: "#0f172a", fillOpacity: 0.85 },
        style: {
          stroke: isWinner ? TARGET_COLORS[t] : "#1e293b",
          strokeWidth: isWinner ? 3 : 1.25,
        },
      });
    }
    return list;
  }, [turn, activeTarget]);

  return (
    <div className="h-full w-full bg-slate-950/80 rounded-xl border border-slate-800 overflow-hidden">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.16 }}
        nodesDraggable={false}
        nodesConnectable={false}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#1e293b" gap={20} />
        <Controls className="!bg-slate-900 !border-slate-700 !fill-slate-200" showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
