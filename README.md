<div align="center">

# 🏢 AI Virtual Office — 21-Agent Enterprise Simulation

**An interactive 3D Multi-Agent Virtual Headquarters powered by CrewAI Orchestration, FastAPI, React, Three.js, Gemini/OpenAI/Anthropic, SQLite, Supabase, and Google Sheets.**

[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://mutli-model-agents.vercel.app)
[![CrewAI](https://img.shields.io/badge/CrewAI-21--Agent_Orchestration-FF5A50?style=for-the-badge&logo=crewai&logoColor=white)](https://www.crewai.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981?style=for-the-badge)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-38bdf8?style=for-the-badge)](CONTRIBUTING.md)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)

</div>

---

## 🛠️ Tech Stack & Tools Used

<div align="center">

<a href="https://www.crewai.com/"><img src="docs/assets/crewai-logo.png" alt="CrewAI" height="32" /></a>
&nbsp;&nbsp;
<a href="https://skillicons.dev"><img src="https://skillicons.dev/icons?i=react,vite,tailwind,threejs,python,fastapi,sqlite,supabase,docker,vercel,github,githubactions" alt="Tools Used" /></a>

</div>

| Layer | Technologies |
| :--- | :--- |
| **Frontend & 3D World** | ![React](https://img.shields.io/badge/React_18-20232A?style=flat-square&logo=react&logoColor=61DAFB) ![Vite](https://img.shields.io/badge/Vite_5-646CFF?style=flat-square&logo=vite&logoColor=white) ![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=flat-square&logo=tailwind-css&logoColor=white) ![Three.js](https://img.shields.io/badge/Three.js-000000?style=flat-square&logo=threedotjs&logoColor=white) |
| **Backend & Orchestration** | [![CrewAI](https://img.shields.io/badge/CrewAI-FF5A50?style=flat-square&logo=crewai&logoColor=white)](https://www.crewai.com/) ![Python](https://img.shields.io/badge/Python_3.11-3776AB?style=flat-square&logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white) ![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white) |
| **LLM Providers** | ![Google Gemini](https://img.shields.io/badge/Google_Gemini-8E75B2?style=flat-square&logo=googlegemini&logoColor=white) ![OpenAI](https://img.shields.io/badge/OpenAI-412991?style=flat-square&logo=openai&logoColor=white) ![Anthropic](https://img.shields.io/badge/Anthropic_Claude-191919?style=flat-square&logo=anthropic&logoColor=white) |
| **Data & Integrations** | ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white) ![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=flat-square&logo=supabase&logoColor=white) ![Google Sheets](https://img.shields.io/badge/Google_Sheets-34A853?style=flat-square&logo=googlesheets&logoColor=white) |
| **DevOps & Hosting** | ![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white) ![Vercel](https://img.shields.io/badge/Vercel-000000?style=flat-square&logo=vercel&logoColor=white) ![Render](https://img.shields.io/badge/Render-46E3B7?style=flat-square&logo=render&logoColor=black) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white) |

---

## 🤖 Why CrewAI Orchestration?

CrewAI is the core orchestration backbone (`backend/crew_setup.py` & `backend/workforce_crew.py`) that coordinates all **21 specialized AI agents** across 5 divisions without overlap or context bloat:

- **Role-Based Specialization:** Defines clear `Agent` roles, goals, backstories, and MCP tool bindings for Executive, Design, Engineering, Product, and Marketing teams.
- **Hierarchical CEO Delegation:** Routes real directives through CEO Alex Vance (`execute_ceo_delegation_sync`), who decomposes the goal and dispatches scoped, parallel `Task` briefs only to the relevant department.
- **Structured Inter-Agent Handoffs:** Passes tight, structured upstream `Task` outputs (`plan_task` → `qualify_task` → `crm_task` → `email_task`) in the 4-stage Workforce CRM pipeline so downstream agents build accurately on upstream results.
- **Unified Guardrails:** Injects `AGENTIC_EXECUTION_PROTOCOL` and `OUTPUT_STYLE_GUARDRAIL` into every agent so outputs stay concise, grounded in tools/context, and immediately usable.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    U["User / Browser"] --> FE["React + Three.js 3D Office\n(Vercel)"]
    FE -->|"REST API (/api/run-task, /api/workflow/*)"| BE["FastAPI Backend\n(Render / Docker)"]
    BE --> CEO["CEO Smart Router\n(1-on-1 Chat vs. Dept Delegation)"]
    BE --> WF["4-Stage HITL Workforce Crew\n(Plan -> Qualify -> Stage CRM -> Email)"]
    CEO --> Roster["21-Agent Roster\n(Gemini / OpenAI / Anthropic)"]
    CEO --> MCP["MCP Productivity Tools\n(DuckDuckGo, Calc, WCAG, RICE)"]
    BE --> Mem["SQLite Episodic Memory\n(office_memory.db)"]
    WF --> CRM["Dual CRM Engine\n(SQLite + Supabase Postgres)"]
    CRM -->|"Apps Script Webhook / CSV"| Sheets["Google Sheets / Excel"]
```

---

## ✨ Key Features

- **Interactive 3D Virtual Headquarters:** Built with Three.js & React—walk agents to desks, switch between division camera views (Executive, Design, Engineering, Product, Marketing), and watch live working states.
- **21 Specialized AI Agents:** Across 5 divisions, each equipped with `AGENTIC_EXECUTION_PROTOCOL` (plan before acting, action-first output, tool/context grounding, self-critique) and `OUTPUT_STYLE_GUARDRAIL` (concise, plain-English responses).
- **Smart CEO Routing:** Casual greetings with CEO Alex Vance stay a natural 1-on-1 chat, while real work directives automatically decompose and delegate to the relevant department specialists.
- **4-Stage Human-in-the-Loop (HITL) Workforce Hub:** Autonomous pipeline (`Orchestrator` → `Lead Qualifier` → `CRM Updater` → `Email Dispatcher`) that pauses at `PENDING_APPROVAL` for 1-click human sign-off before committing CRM changes or sending emails.
- **Persistent Episodic Memory:** Every task and deliverable is saved to SQLite (`office_memory.db`) so agents retain context across sessions.
- **Live Google Sheets / Excel Sync:** Real-time webhook integration via Google Apps Script plus one-click `.csv` export for Microsoft Excel.

---

## 📁 Project Structure

```text
ai_virtual_office/
├── api/
│   └── index.py                     # Vercel serverless entrypoint
├── backend/
│   ├── main.py                      # FastAPI server & REST API routes
│   ├── crew_setup.py                # 21-agent roster, guardrails & CEO delegation
│   ├── workforce_crew.py            # 4-stage HITL autonomous workflow engine
│   ├── workforce_crm.py             # SQLite + Supabase CRM & Google Sheets sync
│   ├── memory.py                    # SQLite episodic memory persistence
│   ├── mcp_tools.py                 # DuckDuckGo search, math, WCAG, RICE tools
│   ├── supabase_schema.sql          # PostgreSQL schema for Supabase
│   ├── google_sheets_apps_script.js # Google Sheets webhook script
│   ├── .env.example                 # Backend environment template
│   └── requirements.txt             # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  # 3D Three.js virtual office & agent chat
│   │   ├── WorkforceHub.jsx         # Autonomous CRM & HITL approval console
│   │   └── index.css                # Tailwind CSS styles
│   ├── .env.example                 # Frontend environment template
│   └── package.json                 # Node dependencies
├── .github/
│   ├── workflows/ci.yml             # Automated backend & frontend CI checks
│   ├── ISSUE_TEMPLATE/              # Bug report & feature request templates
│   └── PULL_REQUEST_TEMPLATE.md     # Standard PR checklist
├── Dockerfile                       # Production container image
├── docker-compose.yml               # Local multi-container setup
├── render.yaml                      # Render backend deployment blueprint
├── vercel.json                      # Vercel frontend & API routing
├── CONTRIBUTING.md                  # Contribution guide
├── CODE_OF_CONDUCT.md               # Community standards
├── SECURITY.md                      # Security & responsible disclosure
└── LICENSE                          # MIT License
```

---

## 🚀 Quick Start (Local Development)

### 1. Clone the Repository
```bash
git clone https://github.com/anshkumarjain2/21-Agents-orchestration.git
cd 21-Agents-orchestration
```

### 2. Start the Backend (FastAPI)
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Add your GEMINI_API_KEY (optional; simulation fallback works offline)
uvicorn main:app --reload --port 8000
```

### 3. Start the Frontend (React + Vite)
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open **http://localhost:5173** in your browser.

### Optional: Run with Docker Compose
```bash
cp backend/.env.example backend/.env
docker compose up --build
```

---

## ☁️ Deployment

- **Frontend (Vercel):** Configured via `vercel.json`. Set `VITE_API_URL` to your backend URL.
- **Backend (Render):** Configured via `render.yaml` (`rootDir: backend`, `uvicorn main:app --host 0.0.0.0 --port $PORT`).
- **Database (Supabase):** Run `backend/supabase_schema.sql` in the Supabase SQL Editor and set `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_ANON_KEY`.
- **Google Sheets / Excel:** Deploy `backend/google_sheets_apps_script.js` as a Google Apps Script Web App and set `GOOGLE_SHEETS_WEBHOOK_URL`.

---

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md) before opening a Pull Request.

## 📄 License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
