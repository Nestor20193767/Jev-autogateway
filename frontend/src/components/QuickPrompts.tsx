interface Props {
  onSelect: (prompt: string) => void;
  disabled: boolean;
}

const PROMPTS = [
  { label: "FAQ ($0)", text: "¿Cuál es el horario de soporte técnico?", color: "border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/10" },
  { label: "M1 Rápido", text: "Traduce al inglés: Bienvenido al gateway automático JEVGestor.", color: "border-sky-500/40 text-sky-300 hover:bg-sky-500/10" },
  { label: "M2 Balanceado", text: "Redacta un correo breve y profesional proponiendo una reunión técnica el jueves.", color: "border-indigo-500/40 text-indigo-300 hover:bg-indigo-500/10" },
  { label: "M3 Razonamiento", text: "Diseña una arquitectura distribuida tolerante a particiones y explica los trade-offs del teorema CAP.", color: "border-purple-500/40 text-purple-300 hover:bg-purple-500/10" },
  { label: "Agente SQL", text: "¿Cuáles son los productos con mayores ingresos en nuestra base de datos y qué clientes compraron más?", color: "border-amber-500/40 text-amber-300 hover:bg-amber-500/10" },
  { label: "Agente Externo", text: "¿Cuál es el clima actual en Madrid y cuánto son 1500 EUR en USD hoy?", color: "border-pink-500/40 text-pink-300 hover:bg-pink-500/10" },
];

export function QuickPrompts({ onSelect, disabled }: Props) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {PROMPTS.map((p) => (
        <button
          key={p.label}
          type="button"
          disabled={disabled}
          onClick={() => onSelect(p.text)}
          className={`text-[11px] px-2.5 py-1 rounded-full border transition cursor-pointer disabled:opacity-40 ${p.color}`}
        >
          {p.label}
        </button>
      ))}
    </div>
  );
}
