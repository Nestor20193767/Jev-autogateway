# JEVGestor — AI Gateway Automático con Jev (System One) y Azure

Gateway inteligente que evalúa cada mensaje con **TypeSafe Jev (System One)** (`Choice`, `Score`, `Noul`) y enruta dinámicamente entre **6 destinos**:
1. **Chatbot FAQ Básico** (determinista, \$0 en tokens).
2. **Modelo 1 – Rápido** (`gpt-4.1-nano` en Azure AI Foundry).
3. **Modelo 2 – Balanceado** (`gpt-4.1-mini` en Azure AI Foundry).
4. **Modelo 3 – Razonamiento** (`o4-mini` en Azure AI Foundry).
5. **Agente 1 – Agente SQL** (consultas `SELECT` seguras sobre **Azure SQL Database Free Offer Serverless** o SQLite local).
6. **Agente 2 – Agente Externo & Cálculos** (APIs gratuitas en vivo: clima Open-Meteo, divisas Frankfurter, Wikipedia + calculadora AST).

## Desarrollo Local

### Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### Frontend (React + Vite + React Flow)
```powershell
cd frontend
npm install
npm run dev
```

Abre `http://localhost:5173`.
