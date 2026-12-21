import { useCallback, useState } from "react";
import type { RouteDecision, ToolTrace, TurnRecord } from "../types/gateway";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export function useGatewayStream() {
  const [turns, setTurns] = useState<TurnRecord[]>([]);
  const [selectedTurnId, setSelectedTurnId] = useState<string | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);

  const sendMessage = useCallback(
    async (message: string, forceMockJev = false) => {
      const trimmed = message.trim();
      if (!trimmed || isStreaming) return;

      const tempId = `turn-${Date.now()}`;
      const newTurn: TurnRecord = {
        id: tempId,
        userMessage: trimmed,
        assistantMessage: "",
        phase: "evaluating",
        toolTraces: [],
      };

      setTurns((prev) => [...prev, newTurn]);
      setSelectedTurnId(tempId);
      setIsStreaming(true);

      const history = turns.flatMap((t) => [
        { role: "user", content: t.userMessage },
        ...(t.assistantMessage ? [{ role: "assistant", content: t.assistantMessage }] : []),
      ]);

      try {
        const resp = await fetch(`${API_BASE}/api/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: trimmed,
            history: history.slice(-6),
            force_mock_jev: forceMockJev,
          }),
        });

        if (!resp.ok || !resp.body) {
          throw new Error(`HTTP ${resp.status}`);
        }

        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          const chunks = buffer.split("\n\n");
          buffer = chunks.pop() || "";

          for (const rawEvent of chunks) {
            const lines = rawEvent.split("\n");
            let eventType = "message";
            let dataStr = "";
            for (const line of lines) {
              if (line.startsWith("event:")) eventType = line.slice(6).trim();
              if (line.startsWith("data:")) dataStr += line.slice(5).trim();
            }
            if (!dataStr) continue;
            const payload = JSON.parse(dataStr);

            setTurns((prev) =>
              prev.map((t) => {
                if (t.id !== tempId) return t;
                if (eventType === "jev_evaluating") {
                  return { ...t, phase: "evaluating" };
                }
                if (eventType === "jev_decided") {
                  return {
                    ...t,
                    phase: "routing",
                    decision: payload.decision as RouteDecision,
                  };
                }
                if (eventType === "agent_tool_start") {
                  return {
                    ...t,
                    phase: "running_tool",
                    activeToolName: payload.tool_name,
                  };
                }
                if (eventType === "agent_tool_result") {
                  return {
                    ...t,
                    phase: "streaming",
                    activeToolName: undefined,
                    toolTraces: [...t.toolTraces, payload.trace as ToolTrace],
                  };
                }
                if (eventType === "token_delta") {
                  return {
                    ...t,
                    phase: "streaming",
                    assistantMessage: t.assistantMessage + (payload.delta || ""),
                  };
                }
                if (eventType === "done") {
                  return {
                    ...t,
                    phase: "done",
                    targetLatencyMs: payload.target_latency_ms,
                    totalLatencyMs: payload.total_latency_ms,
                  };
                }
                return t;
              })
            );
          }
        }
      } catch (err) {
        setTurns((prev) =>
          prev.map((t) =>
            t.id === tempId
              ? {
                  ...t,
                  phase: "error",
                  assistantMessage: `Error conectando con el gateway: ${String(err)}`,
                }
              : t
          )
        );
      } finally {
        setIsStreaming(false);
      }
    },
    [isStreaming, turns]
  );

  const selectedTurn = turns.find((t) => t.id === selectedTurnId) || turns[turns.length - 1] || null;

  return {
    turns,
    selectedTurn,
    selectedTurnId: selectedTurn?.id ?? null,
    setSelectedTurnId,
    isStreaming,
    sendMessage,
  };
}
