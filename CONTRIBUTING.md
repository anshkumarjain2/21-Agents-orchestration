# Contributing to AI Virtual Office

Thank you for your interest in contributing! Whether you are fixing a bug, adding a new agent capability, improving the 3D office UI, or updating documentation, your contributions are welcome.

## Getting Started

1. **Fork** the repository on GitHub.
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/<your-username>/21-Agents-orchestration.git
   cd 21-Agents-orchestration
   ```
3. **Create a feature branch** from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```

## Local Development Setup

### Backend (FastAPI + Python)
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate | macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000
```

### Frontend (React + Vite + Three.js)
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

## Contribution Guidelines

- **Agent Prompts & Guardrails:** All agents in `backend/crew_setup.py` and `backend/workforce_crew.py` must include `AGENTIC_EXECUTION_PROTOCOL` and `OUTPUT_STYLE_GUARDRAIL` to keep responses concise, accurate, and plain-English.
- **No Secrets:** Never commit `.env`, API keys, or local `.db` files. Use `.env.example` for documenting new environment variables.
- **Keep Changes Focused:** Keep pull requests scoped to a single feature or fix.
- **Verify Before Pushing:**
  - Backend syntax check: `python -m py_compile backend/*.py api/index.py`
  - Frontend build check: `cd frontend && npm run build`

## Submitting a Pull Request

1. Push your branch to your fork (`git push origin feat/your-feature-name`).
2. Open a Pull Request against `main` using the PR template.
3. Ensure all GitHub Actions CI checks pass.
