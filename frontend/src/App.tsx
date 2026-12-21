import { useState } from "react";
import { BookOpen, Sparkles, TrendingDown } from "lucide-react";
import { ChatPanel } from "./components/ChatPanel";
import { DecisionInspector } from "./components/DecisionInspector";
import { FlowCanvas } from "./components/FlowCanvas";
import { GuideSidebar } from "./components/GuideSidebar";
import { useGatewayStream } from "./hooks/useGatewayStream";

export default function App() {
  const { turns, selectedTurn, selectedTurnId, setSelectedTurnId, isStreaming, sendMessage } =
    useGatewayStream();
  const [forceMockJev, setForceMockJev] = useState(false);
  const [guideOpen, setGuideOpen] = useState(false);

  const totalCost = turns.reduce((acc, t) => acc + (t.decision?.estimated_cost_usd ?? 0), 0);
  const totalSaved = turns.reduce((acc, t) => acc + (t.decision?.cost_saved_usd ?? 0), 0);

  return (
    <div className="h-screen w-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden">
      {/* Top Bar */}
      <header className="h-14 shrink-0 border-b border-slate-800 px-5 flex items-center justify-between bg-slate-950/90">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-cyan-400" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight">JEVGestor · System One AI Gateway</h1>
            <p className="text-[11px] text-slate-400">
              TypeSafe Jev + Azure AI Foundry (3 Modelos) + Agente SQL + Agente Externo + FAQ ($0)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setGuideOpen(true)}
            className="flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 hover:bg-cyan-500/20 px-3 py-1.5 text-xs font-medium text-cyan-300 transition cursor-pointer"
          >
            <BookOpen className="w-3.5 h-3.5" />
            Guía de Consultas
          </button>
          <label className="hidden md:flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={forceMockJev}
              onChange={(e) => setForceMockJev(e.target.checked)}
              className="accent-cyan-400"
            />
            Simulador Jev local
          </label>
          <div className="hidden sm:flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300">
            <TrendingDown className="w-3.5 h-3.5" />
            <span>
              Ahorro sesión: <strong>${totalSaved.toFixed(4)}</strong> (gasto: ${totalCost.toFixed(4)})
            </span>
          </div>
        </div>
      </header>

      {/* Split Screen Main Area */}
      <main className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-12 gap-3 p-3">
        {/* Left: Live Decision Flow + Telemetry (7 cols) */}
        <section className="lg:col-span-7 flex flex-col gap-3 min-h-0">
          <div className="flex-1 min-h-[260px]">
            <FlowCanvas turn={selectedTurn} />
          </div>
          <DecisionInspector turn={selectedTurn} />
        </section>

        {/* Right: Chat Panel (5 cols) */}
        <section className="lg:col-span-5 min-h-0">
          <ChatPanel
            turns={turns}
            selectedTurnId={selectedTurnId}
            onSelectTurn={setSelectedTurnId}
            onSend={(msg) => sendMessage(msg, forceMockJev)}
            isStreaming={isStreaming}
          />
        </section>
      </main>

      <GuideSidebar
        open={guideOpen}
        onClose={() => setGuideOpen(false)}
        onTryPrompt={(msg) => sendMessage(msg, forceMockJev)}
      />
    </div>
  );
}
