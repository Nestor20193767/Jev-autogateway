import { Activity, Cpu, Database, ShieldCheck, Wrench } from "lucide-react";
import type { TurnRecord } from "../types/gateway";

interface Props {
  turn: TurnRecord | null;
}

export function DecisionInspector({ turn }: Props) {
  if (!turn) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-sm text-slate-400 flex items-center gap-3">
        <Activity className="w-4 h-4 text-cyan-400 shrink-0" />
        <span>
          Envía un mensaje en el chat de la derecha para ver en vivo la decisión tipada de{" "}
          <strong className="text-slate-200">Jev (System One)</strong>, sus probabilidades y las herramientas usadas.
        </span>
      </div>
    );
  }

  const decision = turn.decision;
  const jev = decision?.jev;

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3 overflow-y-auto max-h-[270px]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2.5">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-cyan-400" />
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Telemetría de Decisión Jev
          </span>
          {jev && (
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
              {jev.mode === "live" ? "Jev Live" : jev.mode} · {jev.latency_ms} ms
            </span>
          )}
        </div>
        {decision && (
          <div className="text-xs text-emerald-400 font-medium">
            Costo turno: ${decision.estimated_cost_usd.toFixed(4)} · Ahorro: ${decision.cost_saved_usd.toFixed(4)}
          </div>
        )}
      </div>

      {!decision ? (
        <div className="text-xs text-cyan-300 animate-pulse">
          Consultando a Jev (/v1/systemone) en paralelo: Choice + Score + Noul...
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          {/* Choice probabilities */}
          <div className="space-y-1.5">
            <div className="text-[11px] font-semibold text-slate-400 uppercase">
              Choice: {decision.target_label}
            </div>
            <p className="text-[11px] text-slate-300">{decision.reason}</p>
            <div className="space-y-1 pt-1">
              {Object.entries(jev!.choice_probabilities)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 4)
                .map(([key, prob]) => (
                  <div key={key} className="flex items-center gap-2">
                    <span className="w-28 truncate text-slate-400">{key}</span>
                    <div className="flex-1 h-2 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-cyan-400 rounded-full transition-all"
                        style={{ width: `${Math.round(prob * 100)}%` }}
                      />
                    </div>
                    <span className="w-9 text-right text-slate-300">{Math.round(prob * 100)}%</span>
                  </div>
                ))}
            </div>
          </div>

          {/* Noul & Score */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold text-slate-400 uppercase flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" /> Señales Noul & Score
              </span>
              <span className="text-[11px] px-2 py-0.5 rounded bg-purple-500/20 text-purple-300">
                Complejidad: {jev!.complexity_score}/5
              </span>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {Object.entries(jev!.noul).map(([k, v]) => (
                <div key={k} className="rounded-lg bg-slate-950/70 border border-slate-800 px-2.5 py-1.5">
                  <div className="text-[10px] text-slate-400">{k}</div>
                  <div className="text-xs font-bold text-slate-100">{Math.round(v * 100)}%</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tool / SQL Traces */}
      {turn.activeToolName && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-300 flex items-center gap-2 animate-pulse">
          <Wrench className="w-3.5 h-3.5" />
          Ejecutando herramienta: <strong>{turn.activeToolName}</strong>...
        </div>
      )}

      {turn.toolTraces.length > 0 && (
        <div className="space-y-1.5 pt-1 border-t border-slate-800">
          <div className="text-[11px] font-semibold text-slate-400 uppercase flex items-center gap-1.5">
            <Database className="w-3.5 h-3.5 text-amber-400" /> Traza de Herramientas ({turn.toolTraces.length})
          </div>
          {turn.toolTraces.map((tr, idx) => (
            <div key={idx} className="rounded-lg bg-slate-950 border border-slate-800 p-2 text-[11px] font-mono">
              <div className="flex justify-between text-amber-300 mb-1">
                <span>{tr.tool_name}</span>
                <span>{tr.latency_ms} ms · {tr.status}</span>
              </div>
              <pre className="text-slate-300 whitespace-pre-wrap break-all text-[10px] max-h-24 overflow-y-auto">
                {JSON.stringify({ input: tr.tool_input, output: tr.tool_output }, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
