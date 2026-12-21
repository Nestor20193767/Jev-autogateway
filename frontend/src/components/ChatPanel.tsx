import { useState, type FormEvent } from "react";
import { Bot, Send, User } from "lucide-react";
import type { TurnRecord } from "../types/gateway";
import { QuickPrompts } from "./QuickPrompts";

interface Props {
  turns: TurnRecord[];
  selectedTurnId: string | null;
  onSelectTurn: (id: string) => void;
  onSend: (msg: string) => void;
  isStreaming: boolean;
}

export function ChatPanel({ turns, selectedTurnId, onSelectTurn, onSend, isStreaming }: Props) {
  const [input, setInput] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isStreaming) return;
    onSend(input);
    setInput("");
  };

  return (
    <div className="flex flex-col h-full rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-semibold text-slate-100">Chat Interactivo</h2>
          <p className="text-[11px] text-slate-400">
            Haz clic en cualquier turno para inspeccionar su decisión en el flujo izquierdo
          </p>
        </div>
        <span className="text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-300">
          {turns.length} {turns.length === 1 ? "turno" : "turnos"}
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {turns.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-400 px-6">
            <Bot className="w-10 h-10 text-cyan-400/70 mb-3" />
            <p className="text-sm font-medium text-slate-200">Prueba el enrutamiento automático con Jev</p>
            <p className="text-xs mt-1">
              Usa los botones de prueba abajo o escribe cualquier pregunta para ver cómo cambia el grafo en vivo.
            </p>
          </div>
        )}

        {turns.map((turn) => {
          const isSelected = turn.id === selectedTurnId;
          return (
            <div
              key={turn.id}
              onClick={() => onSelectTurn(turn.id)}
              className={`space-y-2.5 p-2.5 rounded-xl border transition cursor-pointer ${
                isSelected
                  ? "border-cyan-500/40 bg-slate-900/90"
                  : "border-transparent hover:border-slate-800"
              }`}
            >
              {/* User bubble */}
              <div className="flex justify-end gap-2">
                <div className="max-w-[85%] rounded-2xl rounded-tr-sm bg-cyan-600/20 border border-cyan-500/30 px-3.5 py-2 text-sm text-slate-100">
                  {turn.userMessage}
                </div>
                <div className="w-7 h-7 rounded-full bg-slate-800 flex items-center justify-center shrink-0">
                  <User className="w-3.5 h-3.5 text-slate-300" />
                </div>
              </div>

              {/* Assistant bubble */}
              <div className="flex justify-start gap-2">
                <div className="w-7 h-7 rounded-full bg-cyan-500/15 border border-cyan-500/30 flex items-center justify-center shrink-0">
                  <Bot className="w-3.5 h-3.5 text-cyan-300" />
                </div>
                <div className="max-w-[88%] space-y-1.5">
                  {turn.decision && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-800 text-cyan-300 border border-slate-700">
                        {turn.decision.target_label}
                      </span>
                      <span className="text-[10px] text-slate-400">
                        {turn.decision.model_or_engine}
                      </span>
                      {turn.totalLatencyMs && (
                        <span className="text-[10px] text-slate-500">· {turn.totalLatencyMs} ms</span>
                      )}
                    </div>
                  )}
                  <div className="rounded-2xl rounded-tl-sm bg-slate-950/90 border border-slate-800 px-3.5 py-2.5 text-sm text-slate-200 whitespace-pre-wrap leading-relaxed">
                    {turn.assistantMessage || (
                      <span className="text-slate-400 animate-pulse">
                        {turn.phase === "evaluating"
                          ? "Jev está evaluando la ruta óptima..."
                          : turn.phase === "running_tool"
                          ? `Ejecutando ${turn.activeToolName}...`
                          : "Generando respuesta..."}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Quick prompts + Input */}
      <div className="p-3 border-t border-slate-800 bg-slate-950/60 space-y-2.5">
        <QuickPrompts onSelect={(text) => onSend(text)} disabled={isStreaming} />
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Escribe tu mensaje para probar Jev Gateway..."
            disabled={isStreaming}
            className="flex-1 rounded-xl bg-slate-900 border border-slate-700 px-3.5 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-cyan-500"
          />
          <button
            type="submit"
            disabled={isStreaming || !input.trim()}
            className="rounded-xl bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 text-slate-950 font-semibold px-4 py-2 text-sm flex items-center gap-1.5 transition cursor-pointer"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
