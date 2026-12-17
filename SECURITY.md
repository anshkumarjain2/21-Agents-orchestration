# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **AI Virtual Office**, please do **not** open a public GitHub issue with exploit details.

Instead, please report it responsibly by contacting the repository maintainer (`anshkumarjain2@gmail.com`) with:
- A clear description of the vulnerability and affected files/endpoints.
- Steps to reproduce the issue.
- Any suggested remediation if known.

## Security Best Practices for Contributors

- **Never commit secrets:** Keep `.env` and `backend/.env` untracked. Only `.env.example` templates should be committed.
- **API Keys:** Use environment variables (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) rather than hardcoding credentials.
- **Human-in-the-Loop (HITL):** External actions (such as CRM commits and outbound email dispatch in `backend/workforce_crew.py`) must remain gated behind supervisory approval checkpoints.
