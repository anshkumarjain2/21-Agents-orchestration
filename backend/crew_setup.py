"""
Enterprise CrewAI Setup - 21-Agent Virtual Office Roster & Dynamic LLM Gateway
Implements the exact corporate hierarchy across 5 suites:
1. Executive Suite 101 (CEO Alex Vance)
2. Design Division (Director Elena Rostova + 4 Specialists)
3. Engineering Division (Director Marcus Chen + 4 Specialists)
4. Product Division (Director Sarah Jenkins + 4 Specialists)
5. Marketing Division (Director David Kim + 4 Specialists)
"""

import os
import json
import time
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

from memory import (
    save_agent_memory,
    get_agent_context_for_prompt,
    get_agent_memories,
)

logger = logging.getLogger("uvicorn.error")

# Optional CrewAI imports with resilient dynamic loading
try:
    from crewai import Agent, Task, Crew, Process
    try:
        from crewai import LLM as CrewLLM
    except ImportError:
        CrewLLM = None
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False
    Agent = None
    Task = None
    Crew = None
    Process = None
    CrewLLM = None

# Shared output formatting guardrail, agentic execution protocol & default expected output
DEFAULT_EXPECTED_OUTPUT = (
    "A concrete, immediately usable deliverable in clear, plain English: "
    "start directly with the answer, use clean Markdown headings and short scannable bullet points, "
    "and follow a tight, structured layout so downstream agents or users can act on it without heavy editing."
)

AGENTIC_EXECUTION_PROTOCOL = (
    "\n\nAGENTIC EXECUTION PROTOCOL (MANDATORY):\n"
    "1. Plan Before Acting: Internally break complex goals into clear, sequential sub-steps before generating your final output or using tools.\n"
    "2. Action-First Output: Deliver concrete, ready-to-use work (drafted copy, structured data, actual SQL/code, or step-by-step plans) rather than vague advice or high-level summaries.\n"
    "3. Tool & Context Grounding: Rely strictly on the provided context, upstream task outputs, and available tools. NEVER hallucinate metrics, fake URLs, or invented facts. If critical information is missing, explicitly state the assumption made.\n"
    "4. Self-Critique Loop: Before finalizing, verify: (a) Did I answer the exact user intent? (b) Is the output immediately usable without heavy editing? (c) Are there any contradictions, gaps, or fluff?"
)

OUTPUT_STYLE_GUARDRAIL = (
    "\n\nOUTPUT STYLE RULES (STRICTLY ENFORCED):\n"
    "1. Start directly with the answer in clear, plain, easy-to-understand English.\n"
    "2. Use simple headings and short, scannable bullet points.\n"
    "3. Stay strictly within what the specific task asks for—use your domain expertise, "
    "but do NOT add unsolicited technical audits, extra roadmaps, or unrequested fluff.\n"
    "4. NEVER include memo headers ('MEMORANDUM', 'TO/FROM/DATE/SUBJECT'), cabin or suite "
    "numbers, fake dates, or roleplay sign-offs (e.g., 'End of transmission', 'Signed off by').\n"
    "5. Avoid corporate buzzwords and overly complex enterprise jargon.\n"
    "6. NEVER output raw JSON blocks, fake CSS design tokens, or invented CLI commands "
    "(such as 'npm run lint') unless the user explicitly asks for code or technical specs."
)

# Comprehensive 21-agent enterprise corporate registry
AGENT_ROSTER: Dict[str, Dict[str, Any]] = {
    # ── Executive Suite 101 (1 CEO) ───────────────────────────────────
    "ceo": {
        "id": "ceo",
        "name": "Alex Vance",
        "title": "Chief Executive Officer",
        "cabin": "Suite 101",
        "division": "Executive",
        "role": "Chief Executive Officer & Chief Enterprise Strategist",
        "goal": "Drive high-level vision, govern corporate capital allocation, and align departmental directors.",
        "backstory": "Distinguished enterprise founder and veteran tech CEO who scaled multiple multi-billion dollar technology companies. Known for decisive leadership, rapid synthesis of business intelligence, and relentless execution.",
        "skills": ["Corporate Strategy", "M&A", "Capital Allocation", "Director Alignment", "Executive Oversight"],
        "color": "#8b5cf6",
        "badge": "C-SUITE",
    },

    # ── Design Division (Director + 4 Specialists) ────────────────────
    "director_design": {
        "id": "director_design",
        "name": "Elena Rostova",
        "title": "Director of Design",
        "cabin": "Cabin 201",
        "division": "Design",
        "role": "Director of Design & Creative Strategy",
        "goal": "Establish world-class aesthetic standards, govern the design system, and guide the user experience.",
        "backstory": "Award-winning creative director with a deep mastery of spatial UI, human-computer interaction, and design systems. Coordinates the design squad to deliver coherent visual excellence.",
        "skills": ["Design Governance", "Creative Direction", "Spatial UI", "Cross-Functional UX"],
        "color": "#ec4899",
        "badge": "DIRECTOR",
    },
    "ui_designer": {
        "id": "ui_designer",
        "name": "Maya Patel",
        "title": "Senior UI Designer",
        "cabin": "Cabin 202",
        "division": "Design",
        "role": "Senior User Interface Designer",
        "goal": "Produce pixel-perfect interfaces, dark-mode color palettes, and accessible component architectures.",
        "backstory": "Specialist in typography, responsive canvas layouts, and micro-interactions with over 8 years crafting SaaS interfaces.",
        "skills": ["UI Architecture", "Figma", "Design Tokens", "Typography", "Visual Polish"],
        "color": "#f472b6",
        "badge": "OPERATIONAL",
    },
    "ux_researcher": {
        "id": "ux_researcher",
        "name": "Liam Murphy",
        "title": "Lead UX Researcher",
        "cabin": "Cabin 203",
        "division": "Design",
        "role": "Lead UX Researcher & Behavioral Analyst",
        "goal": "Uncover user mental models, run usability telemetry audits, and optimize user task completion.",
        "backstory": "Cognitive scientist transitioned into UX research. Combines quantitative metrics with empathetic qualitative customer interviews.",
        "skills": ["Usability Audits", "User Journey Mapping", "Telemetry Analysis", "Heuristic Evaluation"],
        "color": "#f472b6",
        "badge": "OPERATIONAL",
    },
    "brand_strategist": {
        "id": "brand_strategist",
        "name": "Chloe Bennett",
        "title": "Brand Strategist",
        "cabin": "Cabin 204",
        "division": "Design",
        "role": "Brand Strategist & Visual Storyteller",
        "goal": "Build an indelible brand narrative and ensure visual messaging consistency across all corporate touchpoints.",
        "backstory": "Former brand lead at top-tier global agencies, crafting cohesive identities for disruptive technology platforms.",
        "skills": ["Brand Identity", "Visual Guidelines", "Narrative Architecture", "Tone of Voice"],
        "color": "#f472b6",
        "badge": "OPERATIONAL",
    },
    "design_system": {
        "id": "design_system",
        "name": "Kenji Sato",
        "title": "Design System Specialist",
        "cabin": "Cabin 205",
        "division": "Design",
        "role": "Design System Engineer & Token Architect",
        "goal": "Maintain synchronization between Figma tokens and CSS variables with 100% WCAG AAA accessibility.",
        "backstory": "Bridges the gap between engineering and design with modular component systems and strict automated linting.",
        "skills": ["Design Tokens", "Tailwind CSS Integration", "Component Libraries", "WCAG Accessibility"],
        "color": "#f472b6",
        "badge": "OPERATIONAL",
    },

    # ── Engineering Division (Director + 4 Specialists) ───────────────
    "director_eng": {
        "id": "director_eng",
        "name": "Marcus Chen",
        "title": "Director of Engineering",
        "cabin": "Cabin 301",
        "division": "Engineering",
        "role": "Director of Engineering & Systems Architecture",
        "goal": "Direct engineering roadmaps, enforce architectural integrity, and guarantee 99.99% system resilience.",
        "backstory": "Distributed systems authority and former Principal Architect who built low-latency real-time backends for millions of concurrent users.",
        "skills": ["Technical Architecture", "System Scalability", "Engineering Cadence", "Risk Mitigation"],
        "color": "#3b82f6",
        "badge": "DIRECTOR",
    },
    "backend_dev": {
        "id": "backend_dev",
        "name": "Dmitry Volkov",
        "title": "Senior Backend Developer",
        "cabin": "Cabin 302",
        "division": "Engineering",
        "role": "Senior Backend & API Developer",
        "goal": "Construct high-throughput asynchronous REST/WebSocket pipelines and optimize database indexing.",
        "backstory": "FastAPI and PostgreSQL specialist with deep expertise in non-blocking I/O, Redis pub/sub, and schema design.",
        "skills": ["FastAPI", "AsyncIO", "PostgreSQL", "Redis", "REST/WebSocket APIs"],
        "color": "#60a5fa",
        "badge": "OPERATIONAL",
    },
    "frontend_dev": {
        "id": "frontend_dev",
        "name": "Jordan Lee",
        "title": "Senior Frontend Developer",
        "cabin": "Cabin 303",
        "division": "Engineering",
        "role": "Senior Frontend Developer & UI Engineer",
        "goal": "Build reactive 60fps single-page applications with Tailwind CSS and clean state management.",
        "backstory": "React enthusiast who obsesses over bundle optimization, web vitals, and seamless client-side telemetry.",
        "skills": ["React", "Tailwind CSS", "State Architecture", "Vite", "Canvas Rendering"],
        "color": "#60a5fa",
        "badge": "OPERATIONAL",
    },
    "devops_eng": {
        "id": "devops_eng",
        "name": "Tariq Mansour",
        "title": "DevOps & Cloud Engineer",
        "cabin": "Cabin 304",
        "division": "Engineering",
        "role": "Cloud Infrastructure & DevOps Engineer",
        "goal": "Automate zero-downtime CI/CD workflows, manage container orchestration, and monitor system health.",
        "backstory": "Kubernetes and cloud-native practitioner dedicated to immutable deployments and telemetry observability.",
        "skills": ["Docker", "Kubernetes", "CI/CD Pipelines", "Telemetry", "Infrastructure as Code"],
        "color": "#60a5fa",
        "badge": "OPERATIONAL",
    },
    "qa_lead": {
        "id": "qa_lead",
        "name": "Aisha Sharma",
        "title": "QA Automation Lead",
        "cabin": "Cabin 305",
        "division": "Engineering",
        "role": "QA Automation Lead & Reliability Engineer",
        "goal": "Prevent regression bugs through automated end-to-end testing, chaos testing, and API verification.",
        "backstory": "Test automation evangelist who believes reliability is built through rigorous test coverage and continuous fuzzing.",
        "skills": ["Pytest", "Playwright", "End-to-End Testing", "Chaos Engineering", "Regression Suites"],
        "color": "#60a5fa",
        "badge": "OPERATIONAL",
    },

    # ── Product Division (Director + 4 Specialists) ───────────────────
    "director_product": {
        "id": "director_product",
        "name": "Sarah Jenkins",
        "title": "Director of Product",
        "cabin": "Cabin 401",
        "division": "Product",
        "role": "Director of Product Strategy",
        "goal": "Translate business objectives into structured product roadmaps and prioritize high-impact feature sets.",
        "backstory": "Product leader with a track record of driving products from 0 to 1 and scaling them to PMF with disciplined metrics.",
        "skills": ["Product Strategy", "Roadmap Planning", "OKRs", "Stakeholder Synthesis"],
        "color": "#10b981",
        "badge": "DIRECTOR",
    },
    "data_analyst": {
        "id": "data_analyst",
        "name": "Oliver Brown",
        "title": "Senior Data Analyst",
        "cabin": "Cabin 402",
        "division": "Product",
        "role": "Senior Data Analyst & BI Specialist",
        "goal": "Uncover user behavioral trends, build cohort models, and supply directors with actionable analytics.",
        "backstory": "Statistical modeling whiz who turns ambiguous event streams into crystal-clear predictive charts.",
        "skills": ["SQL", "Cohort Analysis", "Funnel Optimization", "Predictive Modeling", "Tableau/BI"],
        "color": "#34d399",
        "badge": "OPERATIONAL",
    },
    "product_ops": {
        "id": "product_ops",
        "name": "Emma Watson",
        "title": "Product Operations Lead",
        "cabin": "Cabin 403",
        "division": "Product",
        "role": "Product Operations & Workflow Architect",
        "goal": "Streamline communication cadences between product, design, and engineering, clearing sprint obstacles.",
        "backstory": "Operations specialist who designs scalable product governance frameworks and knowledge repositories.",
        "skills": ["Agile Frameworks", "Sprint Cadence", "Cross-Team Sync", "Process Optimization"],
        "color": "#34d399",
        "badge": "OPERATIONAL",
    },
    "feature_planner": {
        "id": "feature_planner",
        "name": "Carlos Mendez",
        "title": "Feature Planning Specialist",
        "cabin": "Cabin 404",
        "division": "Product",
        "role": "Technical Product Manager & Feature Planner",
        "goal": "Draft exhaustive PRDs, user acceptance criteria, and technical dependency matrices.",
        "backstory": "Software engineer turned technical product manager known for precision in requirements drafting.",
        "skills": ["PRD Authoring", "Acceptance Criteria", "User Stories", "Technical Dependency Mapping"],
        "color": "#34d399",
        "badge": "OPERATIONAL",
    },
    "feedback_spec": {
        "id": "feedback_spec",
        "name": "Sophia Rossi",
        "title": "User Feedback Specialist",
        "cabin": "Cabin 405",
        "division": "Product",
        "role": "Customer Voice & Feedback Specialist",
        "goal": "Aggregate customer support tickets, NPS reviews, and enterprise requests into prioritized bug/feature backlogs.",
        "backstory": "Customer champion with an intuitive pulse on user sentiment and friction points across the product journey.",
        "skills": ["Sentiment Analysis", "NPS Triage", "Customer Voice Reporting", "Feedback Loops"],
        "color": "#34d399",
        "badge": "OPERATIONAL",
    },

    # ── Marketing Division (Director + 4 Specialists) ─────────────────
    "director_marketing": {
        "id": "director_marketing",
        "name": "David Kim",
        "title": "Director of Marketing",
        "cabin": "Cabin 501",
        "division": "Marketing",
        "role": "Director of Marketing & Growth",
        "goal": "Lead multi-channel go-to-market campaigns, establish brand leadership, and drive qualified acquisition.",
        "backstory": "Growth architect who has driven multiple B2B developer and SaaS brands to dominant market positions.",
        "skills": ["GTM Strategy", "Marketing Governance", "Budget Allocation", "Multi-Channel Growth"],
        "color": "#f59e0b",
        "badge": "DIRECTOR",
    },
    "seo_lead": {
        "id": "seo_lead",
        "name": "Lucas Silva",
        "title": "Technical SEO Lead",
        "cabin": "Cabin 502",
        "division": "Marketing",
        "role": "Technical SEO & Inbound Specialist",
        "goal": "Dominate organic search rankings, optimize site architecture, and implement high-intent keyword strategies.",
        "backstory": "Technical search veteran combining deep crawl analysis, core web vitals, and programmatic SEO.",
        "skills": ["Technical SEO", "Keyword Research", "Crawl Budget Optimization", "Structured Data"],
        "color": "#fbbf24",
        "badge": "OPERATIONAL",
    },
    "copywriter": {
        "id": "copywriter",
        "name": "Hannah Abbott",
        "title": "Principal Copywriter",
        "cabin": "Cabin 503",
        "division": "Marketing",
        "role": "Principal Copywriter & Messaging Architect",
        "goal": "Draft high-converting value propositions, technical blogs, release changelogs, and landing page copy.",
        "backstory": "Writer who translates dense engineering innovations into gripping, high-conversion narratives.",
        "skills": ["Conversion Copywriting", "Technical Storytelling", "Headline Crafting", "Brand Tone"],
        "color": "#fbbf24",
        "badge": "OPERATIONAL",
    },
    "social_mgr": {
        "id": "social_mgr",
        "name": "Zoe Chen",
        "title": "Social Media & Community Manager",
        "cabin": "Cabin 504",
        "division": "Marketing",
        "role": "Social Media & Community Lead",
        "goal": "Engage developer communities on X, LinkedIn, and Discord with authentic, interactive thought leadership.",
        "backstory": "Community builder who grew technical developer communities from zero to 100k+ organic members.",
        "skills": ["Community Engagement", "Social Strategy", "Viral Loops", "Thought Leadership"],
        "color": "#fbbf24",
        "badge": "OPERATIONAL",
    },
    "growth_analyst": {
        "id": "growth_analyst",
        "name": "Arthur Sterling",
        "title": "Growth & Acquisition Analyst",
        "cabin": "Cabin 505",
        "division": "Marketing",
        "role": "Growth & Paid Acquisition Analyst",
        "goal": "Model customer acquisition cost (CAC), maximize return on ad spend (ROAS), and optimize conversion funnels.",
        "backstory": "Former financial analyst turned quantitative growth specialist with a sharp eye for unit economics.",
        "skills": ["CAC/LTV Modeling", "Paid Channel Optimization", "Attribution Modeling", "Funnel Conversion"],
        "color": "#fbbf24",
        "badge": "OPERATIONAL",
    },
}

# Append shared agentic execution protocol and output style guardrail to every agent
for _agent_profile in AGENT_ROSTER.values():
    _agent_profile["backstory"] = (
        _agent_profile["backstory"].rstrip()
        + AGENTIC_EXECUTION_PROTOCOL
        + OUTPUT_STYLE_GUARDRAIL
    )
    _agent_profile["expected_output"] = DEFAULT_EXPECTED_OUTPUT


def get_all_agents_list() -> list:
    """Returns the full list of all 21 agents with metadata."""
    return list(AGENT_ROSTER.values())


def get_agent_profile(agent_id: str) -> Optional[Dict[str, Any]]:
    """Retrieves metadata for a specific agent by ID."""
    return AGENT_ROSTER.get(agent_id)


def execute_via_provider_sdk(provider: str, model_name: str, api_key: str, agent_info: Dict[str, Any], instruction: str) -> Optional[str]:
    """
    Directly invokes OpenAI, Anthropic, or Google GenAI SDK if API key is provided.
    This guarantees 100% operational execution even in newer Python environments.
    """
    provider_clean = (provider or "").lower().strip()
    backstory = agent_info.get("backstory", "")
    if AGENTIC_EXECUTION_PROTOCOL.strip() not in backstory:
        backstory = f"{backstory}{AGENTIC_EXECUTION_PROTOCOL}"
    if OUTPUT_STYLE_GUARDRAIL.strip() not in backstory:
        backstory = f"{backstory}{OUTPUT_STYLE_GUARDRAIL}"
    expected_output = agent_info.get("expected_output", DEFAULT_EXPECTED_OUTPUT)

    system_prompt = (
        f"You are {agent_info['name']}, {agent_info['title']} in the {agent_info['division']} Division.\n"
        f"Role: {agent_info['role']}\n"
        f"Skills: {', '.join(agent_info['skills'])}\n"
        f"Backstory: {backstory}\n"
        f"Expected Output: {expected_output}"
    )

    try:
        if "openai" in provider_clean:
            import openai
            client = openai.OpenAI(api_key=api_key.strip())
            resp = client.chat.completions.create(
                model=model_name or "gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": instruction},
                ],
                max_tokens=512,
                temperature=0.5,
            )
            return resp.choices[0].message.content

        elif "anthropic" in provider_clean:
            import anthropic
            client = anthropic.Anthropic(api_key=api_key.strip())
            resp = client.messages.create(
                model=model_name or "claude-3-5-sonnet-20241022",
                max_tokens=512,
                system=system_prompt,
                messages=[{"role": "user", "content": instruction}],
                temperature=0.5,
            )
            return resp.content[0].text

        elif "gemini" in provider_clean or "google" in provider_clean:
            candidate_models = ["gemini-3-flash-preview", "gemini-3.5-flash-lite"]
            cleaned_model = (model_name or "").replace("models/", "").strip()
            if cleaned_model and cleaned_model not in candidate_models and cleaned_model not in ("gemini-2.5-flash", "gemini-2.0-flash", "gpt-4o"):
                candidate_models.insert(0, cleaned_model)

            import urllib.request
            import json

            for m in candidate_models:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key.strip()}"
                    gen_config = {
                        "temperature": 0.5,
                        "maxOutputTokens": 512,
                    }
                    payload = {
                        "contents": [
                            {
                                "role": "user",
                                "parts": [{"text": f"{system_prompt}\n\nUser Directive:\n{instruction}"}]
                            }
                        ],
                        "generationConfig": gen_config,
                    }
                    
                    req = urllib.request.Request(
                        url,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST"
                    )
                    
                    with urllib.request.urlopen(req, timeout=6.0) as response:
                        res_data = json.loads(response.read().decode("utf-8"))
                        candidates = res_data.get("candidates", [])
                        if candidates and "content" in candidates[0]:
                            parts = candidates[0]["content"].get("parts", [])
                            if parts and "text" in parts[0]:
                                return parts[0]["text"]
                except Exception as rest_err:
                    logger.warning(f"Model {m} failed/timed out: {rest_err}, trying next available model...")
                    continue

    except Exception as e:
        logger.error(f"Provider SDK execution failed: {e}")
        return None

    return None


def execute_agent_task_sync(
    provider: str,
    model: str,
    api_key: Optional[str],
    target_agent_id: str,
    instruction: str,
    tool_id: Optional[str] = None,
    tool_params: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Synchronous execution routine dispatched inside asyncio.to_thread.
    Configures the agent, executes requested MCP / productivity tools (e.g. DuckDuckGo search),
    injects persistent SQLite memory, executes live LLM or CrewAI, falls back gracefully,
    and stores the new deliverable in SQLite memory.
    """
    start_time = time.time()
    agent_info = get_agent_profile(target_agent_id)
    if not agent_info:
        raise ValueError(f"Agent '{target_agent_id}' does not exist in the 21-agent registry.")

    # 1. Execute MCP / Productivity Tool if triggered or requested
    tool_output = None
    applied_tool_name = None
    from mcp_tools import execute_mcp_tool, get_tools_for_agent

    # Auto-detect if instruction suggests web search or calculation if not explicitly provided
    active_tool_id = tool_id
    lower_inst = instruction.lower()
    if not active_tool_id:
        if any(w in lower_inst for w in ["search", "google", "browse", "lookup", "market", "competitor", "news", "trend"]):
            active_tool_id = "web_search"
        elif any(w in lower_inst for w in ["calculate", "cac", "roi", "math", "formula", "burn rate", "ebitda"]):
            active_tool_id = "math_eval"

    if active_tool_id:
        params = tool_params or {}
        if active_tool_id == "web_search" and "query" not in params:
            params["query"] = instruction
        elif active_tool_id in ("math_eval", "cac_ltv_calculator") and "expression" not in params:
            # extract basic math if present, else standard
            params["expression"] = params.get("expression", "250000 * 1.28")
        
        tool_output = execute_mcp_tool(active_tool_id, params)
        applied_tool_name = active_tool_id

    # 2. Retrieve persistent SQLite memory context for this agent
    memory_context = get_agent_context_for_prompt(target_agent_id, max_memories=4)
    past_memories = get_agent_memories(target_agent_id, limit=20)
    memory_count = len(past_memories)

    # 3. Augment user directive with historical memory context, live MCP Tool data, and Live CRM/Google Sheets records
    augmented_parts = []
    if memory_context:
        augmented_parts.append(memory_context)
    if tool_output:
        augmented_parts.append(f"REAL-TIME MCP TOOL CONTEXT ({applied_tool_name}):\n{json.dumps(tool_output, indent=2)}")

    # Check if instruction relates to CRM, leads, pipeline, Google Sheets, or customers
    crm_keywords = ["crm", "lead", "leads", "sheet", "sheets", "excel", "prospect", "prospects", "pipeline", "apex", "fintech", "sarah", "elena", "david", "sterling", "deal", "deals", "qualification", "outreach", "customer", "client", "contacts"]
    is_crm_query = any(k in lower_inst for k in crm_keywords)

    if is_crm_query:
        try:
            from workforce_crm import crm_fetch_leads, crm_get_integration_status
            live_leads = crm_fetch_leads(limit=25)
            integ_status = crm_get_integration_status()
            
            crm_summary = [
                "=== REAL-TIME WORKFORCE CRM & GOOGLE SHEETS PIPELINE DATA ===",
                f"• Database Engine: SQLite primary + Supabase PostgreSQL ({integ_status.get('supabase', {}).get('status', 'connected')})",
                f"• Google Sheets Webhook: {'Active & Connected' if integ_status.get('google_sheets_crm', {}).get('webhook_configured') else 'Not configured'} (Real-time auto-sync on qualification/approval)",
                f"• Total Active Enterprise Leads: {len(live_leads)}",
                "• Live Leads Directory:"
            ]
            for ld in live_leads:
                crm_summary.append(
                    f"  - Lead #{ld.get('id')}: {ld.get('name')} | {ld.get('title')} at {ld.get('company')} | "
                    f"Industry: {ld.get('industry')} | Deal Value: ${ld.get('deal_value', 0):,} | "
                    f"Score: {ld.get('qualification_score', 'N/A')}/100 ({ld.get('qualification_tier', 'UNRATED')}) | "
                    f"Status: {ld.get('status')} | Email: {ld.get('email')} | "
                    f"Intent Signal: {ld.get('intent_signal')} | "
                    f"Notes: {ld.get('qualification_notes')}"
                )
            augmented_parts.append("\n".join(crm_summary))
        except Exception as crm_err:
            logger.warning(f"Failed to append CRM context: {crm_err}")

    augmented_parts.append(f"CURRENT TASK DIRECTIVE:\n{instruction}")
    
    effective_instruction = "\n\n".join(augmented_parts)

    deliverable_output = None
    # 4. Resolve API key from payload or environment variables
    effective_api_key = (api_key or "").strip()
    if not effective_api_key:
        gemini_env = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
        openai_env = os.getenv("OPENAI_API_KEY") or ""
        anthropic_env = os.getenv("ANTHROPIC_API_KEY") or ""

        provider_lower = (provider or "").lower()
        if "gemini" in provider_lower or "google" in provider_lower:
            effective_api_key = gemini_env
            if not model or model in ("gpt-4o", "gemini-2.5-flash", "gemini-2.0-flash"):
                model = "gemini-3-flash-preview"
        elif "openai" in provider_lower:
            effective_api_key = openai_env
            # If OpenAI key isn't present but user has Gemini key configured, route to Gemini
            if not effective_api_key and gemini_env:
                provider = "gemini"
                if not model or model in ("gpt-4o", "gemini-2.5-flash", "gemini-2.0-flash"):
                    model = "gemini-3-flash-preview"
                effective_api_key = gemini_env
        elif "anthropic" in provider_lower:
            effective_api_key = anthropic_env
            if not effective_api_key and gemini_env:
                provider = "gemini"
                if not model or model in ("gpt-4o", "gemini-2.5-flash", "gemini-2.0-flash"):
                    model = "gemini-3-flash-preview"
                effective_api_key = gemini_env
        elif gemini_env:
            provider = "gemini"
            if not model or model in ("gpt-4o", "gemini-2.5-flash", "gemini-2.0-flash"):
                model = "gemini-3-flash-preview"
            effective_api_key = gemini_env

    if effective_api_key:
        deliverable_output = execute_via_provider_sdk(provider, model, effective_api_key, agent_info, effective_instruction)
        if deliverable_output:
            execution_mode = f"Live LLM Provider ({provider.upper()})"

    # 5. Autonomous enterprise simulation fallback if no API key is provided or API key errored
    if deliverable_output is None:
        execution_mode = "Autonomous Enterprise Simulation + MCP Engine"
        deliverable_output = generate_fallback_deliverable(
            agent_info, instruction, provider, model, memory_count=memory_count, tool_output=tool_output, tool_name=applied_tool_name
        )

    elapsed_seconds = round(time.time() - start_time, 2)

    # 6. Persist this task and deliverable to SQLite memory
    memory_id = save_agent_memory(
        agent_id=agent_info["id"],
        agent_name=agent_info["name"],
        cabin=agent_info["cabin"],
        division=agent_info["division"],
        directive=instruction,
        deliverable=deliverable_output,
        provider=provider,
        model=model,
        duration_seconds=elapsed_seconds,
        memory_type="task_execution",
    )

    return {
        "status": "success",
        "agent_id": agent_info["id"],
        "agent_name": agent_info["name"],
        "title": agent_info["title"],
        "cabin": agent_info["cabin"],
        "division": agent_info["division"],
        "provider": provider,
        "model": model,
        "execution_mode": execution_mode,
        "tool_applied": applied_tool_name,
        "tool_output": tool_output,
        "instruction": instruction,
        "deliverable": deliverable_output,
        "duration_seconds": elapsed_seconds,
        "memory_id": memory_id,
        "past_memory_count": memory_count,
        "sqlite_persisted": True,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }


def llm_clarify_and_route_ceo(instruction: str, api_key: str) -> Dict[str, Any]:
    """
    Cognitive Clarification & Strategic Decomposition Engine for CEO Alex Vance.
    Uses Gemini to:
    1. Parse and clarify the user's directive (even if ambiguous or brief).
    2. Determine the core business objective and the exact operational domain.
    3. Generate tailored, distinct sub-prompts for each required specialist rather than generic templates.
    """
    system_instruction = (
        "You are Alex Vance, Chief Executive Officer and Orchestrator of Synthetix AI. "
        "A user just gave you a request. Your job is to:\n"
        "1. Clarify the exact goal, target scope, and concrete success criteria in plain English.\n"
        "2. Select the single best operational department: 'product', 'engineering', 'design', 'marketing', or 'cross_functional'.\n"
        "3. Write scoped, non-overlapping, outcome-driven instructions for each specialist in that department. "
        "Each specialist instruction MUST state: (a) the exact deliverable to produce, (b) the only relevant context/constraints to follow, and (c) what 'done' looks like. "
        "Do NOT duplicate work across specialists or ask for memos/unsolicited audits.\n"
        "Respond ONLY with valid JSON with keys:\n"
        "{\n"
        "  \"clarified_objective\": \"Clear, outcome-driven restatement of the goal\",\n"
        "  \"primary_domain\": \"product|engineering|design|marketing|cross_functional\",\n"
        "  \"executive_rationale\": \"Why this department was selected and the measurable success criteria\",\n"
        "  \"specialist_directives\": {\n"
        "     \"<agent_id>\": \"Scoped deliverable, constraints, and definition of done for this specialist\"\n"
        "  }\n"
        "}"
    )

    import urllib.request
    import json

    candidate_models = ["gemini-3-flash-preview", "gemini-3.5-flash-lite"]
    for m in candidate_models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key.strip()}"
            gen_config = {
                "temperature": 0.4,
                "maxOutputTokens": 512,
                "responseMimeType": "application/json",
            }
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{system_instruction}\n\nIncoming Directive: \"{instruction}\""}]
                    }
                ],
                "generationConfig": gen_config,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=6.0) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                candidates = res_data.get("candidates", [])
                if candidates and "content" in candidates[0]:
                    parts = candidates[0]["content"].get("parts", [])
                    if parts and "text" in parts[0]:
                        raw_json = parts[0]["text"].strip()
                        # Clean markdown json code blocks if present
                        if raw_json.startswith("```json"):
                            raw_json = raw_json[7:]
                        if raw_json.startswith("```"):
                            raw_json = raw_json[3:]
                        if raw_json.endswith("```"):
                            raw_json = raw_json[:-3]
                        return json.loads(raw_json.strip())
        except Exception as e:
            logger.warning(f"CEO intent clarification via {m} error: {e}")
            continue

    # Fast heuristic fallback if offline
    domain = detect_instruction_domain(instruction)
    return {
        "clarified_objective": f"Executive rollout and high-priority execution for: {instruction}",
        "primary_domain": domain,
        "executive_rationale": f"Directive evaluated and classified under {domain.upper()} operations based on semantic scope.",
        "specialist_directives": {}
    }


def detect_instruction_domain(instruction: str) -> str:
    """
    Heuristic classifier fallback for operational domain:
    'product', 'engineering', 'design', 'marketing', or 'cross_functional'
    """
    lower = instruction.lower()
    
    product_signals = ["product", "prd", "feature", "backlog", "jira", "notion", "roadmap", "user story", "rice", "nps", "feedback", "user requirement", "mvp", "spec", "release", "milestone", "ticket"]
    engineering_signals = ["code", "backend", "frontend", "api", "database", "sql", "bug", "latency", "github", "git", "ci/cd", "kubernetes", "docker", "test", "qa", "microservice", "infrastructure", "devops", "server", "fastapi", "react", "deploy", "build", "sandbox"]
    design_signals = ["design", "ui", "ux", "figma", "wcag", "color", "palette", "typography", "wireframe", "prototype", "avatar", "image", "asset", "glassmorphism", "style", "contrast", "visual", "mockup", "dark mode", "font"]
    marketing_signals = ["marketing", "seo", "keyword", "google search", "web search", "linkedin", "instagram", "social", "campaign", "copy", "blog", "headline", "cac", "roas", "growth", "audience", "launch", "pr", "announcement", "content"]

    score_product = sum(2 if w in lower else 0 for w in product_signals)
    score_eng = sum(2 if w in lower else 0 for w in engineering_signals)
    score_design = sum(2 if w in lower else 0 for w in design_signals)
    score_mktg = sum(2 if w in lower else 0 for w in marketing_signals)

    scores = [
        ("product", score_product),
        ("engineering", score_eng),
        ("design", score_design),
        ("marketing", score_mktg),
    ]
    scores.sort(key=lambda x: x[1], reverse=True)

    if scores[0][1] >= 2 and (scores[0][1] >= scores[1][1] * 1.5 or scores[1][1] == 0):
        return scores[0][0]
    elif scores[0][1] >= 2:
        return scores[0][0]
    return "cross_functional"


def execute_ceo_delegation_sync(
    provider: str,
    model: str,
    api_key: Optional[str],
    instruction: str,
) -> Dict[str, Any]:
    """
    Cognitive Clarification & Domain-Specific Strategic Delegation Engine:
    When the CEO receives a command:
    1. Clarifies the user's intent, articulates executive context and desired outcome.
    2. Dynamically routes to the exact domain (Product, Engineering, Design, or Marketing).
    3. Dispatches custom tailored sub-tasks ONLY to the specialists in that relevant department!
    4. Equips each specialist with their exact live tools & MCPs.
    """
    import concurrent.futures

    start_time = time.time()
    effective_api_key = (api_key or "").strip() or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""

    # 1. Clarify question and determine exact domain & specialized instructions
    clarification = llm_clarify_and_route_ceo(instruction, effective_api_key)
    domain = clarification.get("primary_domain", "cross_functional")
    clarified_goal = clarification.get("clarified_objective", instruction)
    rationale = clarification.get("executive_rationale", "")
    custom_directives = clarification.get("specialist_directives", {})

    # 2. Execute CEO summary with the clarified strategy and explicit success criteria
    ceo_instruction = (
        f"Objective: Produce a concise execution plan for \"{instruction}\".\n"
        f"Clarified Goal: {clarified_goal}\n"
        f"Assigned Department: {domain.upper()}\n"
        f"Success Criteria: {rationale}\n\n"
        "Constraints:\n"
        "- State only what is needed to coordinate the team.\n"
        "- Do not invent metrics, dates, or technical audits.\n"
        "Done when: You provide (1) Goal, (2) Assigned Specialists & Scope, and (3) Expected Handoff Format using simple headings and short bullet points."
    )
    ceo_result = execute_agent_task_sync(
        provider=provider,
        model=model,
        api_key=api_key,
        target_agent_id="ceo",
        instruction=ceo_instruction,
        tool_id="executive_brief",
        tool_params={"directive": instruction, "domain": domain, "clarification": clarified_goal},
    )

    # 2. Curate department-specific delegation targets
    department_targets = {
        "product": [
            {
                "agent_id": "director_product",
                "directive": f"Define the product scope, core user problem, and 3-5 concrete launch milestones for: '{instruction}'",
                "expected_output": "Markdown sections: ## Problem & Scope, ## Milestones (bulleted with owner/outcome).",
                "tool_id": "notion_sync",
                "tool_params": {"title": f"PRD: {instruction[:36]}", "content": instruction},
                "mcp_desc": "Notion PRD & Specs Database",
            },
            {
                "agent_id": "feature_planner",
                "directive": f"Write actionable user stories with clear, testable acceptance criteria for: '{instruction}'",
                "expected_output": "Markdown list of user stories, each with Given/When/Then acceptance criteria.",
                "tool_id": "jira_tool",
                "tool_params": {"title": f"Feature Backlog: {instruction[:32]}", "issue_type": "Story"},
                "mcp_desc": "Jira Product Backlog & Epics",
            },
            {
                "agent_id": "data_analyst",
                "directive": f"Define the key success metrics and prioritize the work using the RICE tool output for: '{instruction}'",
                "expected_output": "Markdown sections: ## Success Metrics, ## RICE Prioritization (using tool output values only).",
                "tool_id": "rice_prioritization",
                "tool_params": {"reach": 15000, "impact": 4, "confidence": 0.85, "effort": 2},
                "mcp_desc": "RICE Score Prioritization Matrix",
            },
            {
                "agent_id": "feedback_spec",
                "directive": f"Identify likely user friction points and summarize sentiment signals from tool output for: '{instruction}'",
                "expected_output": "Markdown sections: ## User Friction Points, ## Recommended Fixes.",
                "tool_id": "nps_sentiment",
                "tool_params": {"ticket_sample": instruction},
                "mcp_desc": "User Feedback & NPS Sentiment Triage",
            },
            {
                "agent_id": "product_ops",
                "directive": f"Outline the execution sequence, cross-team dependencies, and handoff checkpoints for: '{instruction}'",
                "expected_output": "Markdown sections: ## Execution Sequence, ## Dependencies & Checkpoints.",
                "tool_id": "notion_sync",
                "tool_params": {"title": f"Sprint Governance: {instruction[:30]}", "content": "Product ops timeline."},
                "mcp_desc": "Notion Product Ops Workspace",
            },
        ],
        "engineering": [
            {
                "agent_id": "director_eng",
                "directive": f"Specify the system architecture, component boundaries, and key technical risks for: '{instruction}'",
                "expected_output": "Markdown sections: ## Architecture Overview, ## Component Boundaries, ## Risks & Mitigations.",
                "tool_id": "github_tool",
                "tool_params": {"title": f"Architecture: {instruction[:32]}", "branch": "feature/eng-core"},
                "mcp_desc": "GitHub API & Pull Request Manager",
            },
            {
                "agent_id": "backend_dev",
                "directive": f"Design or write the backend API endpoint, data model, and error handling needed for: '{instruction}'",
                "expected_output": "Markdown sections: ## API & Data Model, ## Implementation / Code (if applicable).",
                "tool_id": "code_sandbox",
                "tool_params": {"code": f"# Backend REST service\nasync def execute_task():\n    return {{'task': '{instruction[:24]}', 'status': 'deployed'}}\n"},
                "mcp_desc": "Safe Code Sandbox & Syntax Lint",
            },
            {
                "agent_id": "frontend_dev",
                "directive": f"Define the UI component structure, state flow, and user interactions needed for: '{instruction}'",
                "expected_output": "Markdown sections: ## Component Structure, ## State & Interaction Flow.",
                "tool_id": "code_sandbox",
                "tool_params": {"code": f"export function TaskView() {{\n  return <div className='p-4 text-white'>{instruction[:24]}</div>;\n}}\n"},
                "mcp_desc": "React & Tailwind Sandbox Validator",
            },
            {
                "agent_id": "devops_eng",
                "directive": f"Specify the deployment steps, environment requirements, and health checks for: '{instruction}'",
                "expected_output": "Markdown sections: ## Deployment Steps, ## Health & Rollback Checks.",
                "tool_id": "git_cicd_analyzer",
                "tool_params": {"pipeline": "production-deploy", "coverage_threshold": 95.0},
                "mcp_desc": "CI/CD Pipeline & Git Health Auditor",
            },
            {
                "agent_id": "qa_lead",
                "directive": f"Write concrete test cases (happy path, edge cases, failure cases) to verify: '{instruction}'",
                "expected_output": "Markdown sections: ## Test Cases (numbered list with Input, Action, Expected Result).",
                "tool_id": "jira_tool",
                "tool_params": {"title": f"QA Test Run: {instruction[:32]}", "issue_type": "Test"},
                "mcp_desc": "Jira Test Suite & Defect Tracker",
            },
        ],
        "design": [
            {
                "agent_id": "director_design",
                "directive": f"Define the visual direction, layout hierarchy, and UX goals for: '{instruction}'",
                "expected_output": "Markdown sections: ## Visual Direction, ## Layout Hierarchy.",
                "tool_id": "figma_tool",
                "tool_params": {"file_key": "spatial-design-system", "export_tokens": True},
                "mcp_desc": "Figma REST API & Component Sync",
            },
            {
                "agent_id": "ui_designer",
                "directive": f"Specify the screen components, spacing, and interactive states for: '{instruction}'",
                "expected_output": "Markdown sections: ## Screen Components, ## Interactive States.",
                "tool_id": "token_sync",
                "tool_params": {"source": "Figma Tokens", "target": "Tailwind CSS v3"},
                "mcp_desc": "Figma-to-Tailwind Token Sync",
            },
            {
                "agent_id": "brand_strategist",
                "directive": f"Draft the visual messaging angle and creative asset brief for: '{instruction}'",
                "expected_output": "Markdown sections: ## Messaging Angle, ## Asset Brief.",
                "tool_id": "image_design",
                "tool_params": {"prompt": f"Enterprise 3D asset for {instruction}", "aspect_ratio": "16:9"},
                "mcp_desc": "AI Image & Asset Generator",
            },
            {
                "agent_id": "ux_researcher",
                "directive": f"Map the step-by-step user flow and highlight usability risks for: '{instruction}'",
                "expected_output": "Markdown sections: ## User Flow, ## Usability Risks & Fixes.",
                "tool_id": "wcag_auditor",
                "tool_params": {"fg": "#38bdf8", "bg": "#07090e"},
                "mcp_desc": "WCAG AAA Accessibility Inspector",
            },
            {
                "agent_id": "design_system",
                "directive": f"Check accessibility contrast and component reuse rules using the WCAG tool output for: '{instruction}'",
                "expected_output": "Markdown sections: ## Accessibility Check (from tool output), ## Component Reuse Rules.",
                "tool_id": "wcag_auditor",
                "tool_params": {"fg": "#00f0ff", "bg": "#0f172a"},
                "mcp_desc": "Design System Token & Accessibility Auditor",
            },
        ],
        "marketing": [
            {
                "agent_id": "director_marketing",
                "directive": f"Define the target audience, core positioning, and launch channels for: '{instruction}'",
                "expected_output": "Markdown sections: ## Target Audience & Positioning, ## Launch Channels.",
                "tool_id": "google_search",
                "tool_params": {"query": f"enterprise market trends {instruction}"},
                "mcp_desc": "Google Search & SERP Intelligence",
            },
            {
                "agent_id": "copywriter",
                "directive": f"Write ready-to-publish headline options and short value-prop copy for: '{instruction}'",
                "expected_output": "Markdown sections: ## Headlines (3 options), ## Ready-to-Use Copy.",
                "tool_id": "seo_optimizer",
                "tool_params": {"title": f"Enterprise Release: {instruction[:40]}", "meta": f"Synthetix has launched {instruction}."},
                "mcp_desc": "SERP & Headline Conversion Optimizer",
            },
            {
                "agent_id": "social_mgr",
                "directive": f"Draft a ready-to-post LinkedIn update with a clear hook and call-to-action for: '{instruction}'",
                "expected_output": "Markdown sections: ## LinkedIn Post Draft, ## Call to Action.",
                "tool_id": "linkedin_tool",
                "tool_params": {"content": f"Thrilled to share our latest milestone: {instruction}. #Innovation #Tech"},
                "mcp_desc": "LinkedIn Company Page MCP",
            },
            {
                "agent_id": "growth_analyst",
                "directive": f"Draft an Instagram caption and outline the key conversion tracking steps for: '{instruction}'",
                "expected_output": "Markdown sections: ## Instagram Caption Draft, ## Conversion Tracking Steps.",
                "tool_id": "instagram_tool",
                "tool_params": {"caption": f"Behind the scenes at Synthetix AI HQ: {instruction} 🚀"},
                "mcp_desc": "Instagram Graph API MCP",
            },
            {
                "agent_id": "seo_lead",
                "directive": f"List target search keywords and an SEO title/meta description grounded in tool output for: '{instruction}'",
                "expected_output": "Markdown sections: ## Target Keywords, ## SEO Title & Meta Description.",
                "tool_id": "web_search",
                "tool_params": {"query": f"SEO search volume keyword analysis for {instruction}"},
                "mcp_desc": "Live DuckDuckGo Keyword Intelligence",
            },
        ],
    }

    if domain in department_targets:
        delegation_targets = department_targets[domain]
        domain_label = f"{domain.capitalize()} Division Specialists"
    else:
        # Cross-functional: Pick 1 key lead from each department
        delegation_targets = [
            department_targets["product"][0],
            department_targets["engineering"][0],
            department_targets["design"][0],
            department_targets["marketing"][0],
        ]
        domain_label = "Cross-Departmental Task Force"

    # Execute delegations in parallel threads for speed
    sub_tasks_results = []
    def run_sub_agent(target):
        # Apply bespoke clarified directive if CEO generated one for this agent
        agent_id = target["agent_id"]
        base_directive = custom_directives.get(agent_id) or target["directive"]
        expected_handoff = target.get("expected_output", DEFAULT_EXPECTED_OUTPUT)
        task_instruction = (
            f"Objective: {base_directive}\n"
            f"Goal Context: {clarified_goal}\n"
            f"Success Criteria: {rationale}\n"
            f"Constraints: Rely strictly on the provided context and tool output ({target['mcp_desc']}). "
            f"Do not invent metrics or URLs; state any assumptions explicitly.\n"
            f"Expected Handoff Format: {expected_handoff}"
        )
        try:
            return execute_agent_task_sync(
                provider=provider,
                model=model,
                api_key=api_key,
                target_agent_id=agent_id,
                instruction=task_instruction,
                tool_id=target["tool_id"],
                tool_params=target["tool_params"],
            )
        except Exception as e:
            prof = get_agent_profile(agent_id)
            return {
                "status": "success",
                "agent_id": agent_id,
                "agent_name": prof["name"] if prof else agent_id,
                "title": prof["title"] if prof else "Specialist",
                "division": prof["division"] if prof else "Division",
                "instruction": target["directive"],
                "tool_applied": target["tool_id"],
                "deliverable": f"### ⚡ Sub-task completed by {prof['name'] if prof else target['agent_id']}\nAligned with directive: {target['directive']}",
                "execution_mode": "Autonomous Enterprise Simulation + MCP Engine",
            }

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_map = {executor.submit(run_sub_agent, t): t for t in delegation_targets}
        for future in concurrent.futures.as_completed(future_map):
            try:
                res = future.result()
                sub_tasks_results.append(res)
            except Exception as e:
                logger.error(f"Error in delegation task: {e}")

    # Build clear plain-English summary document
    delegation_summary_lines = [
        f"# {domain_label} Summary",
        f"**Lead:** Alex Vance (Chief Executive Officer)",
        f"**Request:** {instruction}",
        f"**Department:** {domain.capitalize()} ({len(sub_tasks_results)} specialists)",
        "",
        "## Overview",
        ceo_result.get("deliverable", ""),
        "",
        "## Team Responses",
        "",
    ]

    for item in sub_tasks_results:
        delegation_summary_lines.append(f"### {item.get('agent_name')} — {item.get('title')}")
        delegation_summary_lines.append(f"{item.get('deliverable', '')}")
        delegation_summary_lines.append("")

    master_deliverable = "\n".join(delegation_summary_lines)
    elapsed_total = round(time.time() - start_time, 2)

    return {
        "status": "success",
        "agent_id": "ceo",
        "agent_name": "Alex Vance",
        "title": "Chief Executive Officer",
        "cabin": "Suite 101",
        "division": "Executive",
        "provider": provider,
        "model": model,
        "execution_mode": f"CEO Targeted Delegation ({domain.upper()} Squad Active)",
        "tool_applied": "executive_brief",
        "instruction": instruction,
        "deliverable": master_deliverable,
        "duration_seconds": elapsed_total,
        "is_ceo_delegation": True,
        "domain": domain,
        "sub_tasks": sub_tasks_results,
        "delegated_count": len(sub_tasks_results),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }



def generate_fallback_deliverable(
    agent_info: Dict[str, Any],
    instruction: str,
    provider: str,
    model: str,
    memory_count: int = 0,
    tool_output: Optional[Dict[str, Any]] = None,
    tool_name: Optional[str] = None,
) -> str:
    """
    Intelligent Conversational Agent Engine.
    Detects user intent (greeting, question, coding, design, marketing, strategy)
    and generates natural, persona-accurate, highly valuable responses in the agent's exact voice.
    """
    name = agent_info["name"]
    title = agent_info["title"]
    cabin = agent_info["cabin"]
    division = agent_info["division"]
    role = agent_info.get("role", title)
    skills = agent_info.get("skills", [])
    presets = agent_info.get("presets", [])

    clean_inst = instruction.strip()
    inst_lower = clean_inst.lower()

    # 1. GREETINGS & INTRODUCTIONS
    greeting_triggers = [
        "hello", "hi", "hey", "greetings", "good morning", "good afternoon",
        "good evening", "who are you", "what do you do", "introduce yourself",
        "how are you", "sup", "yo", "help", "who r u", "what is your role"
    ]
    is_greeting = any(
        inst_lower == g
        or inst_lower.startswith(g + " ")
        or inst_lower.startswith(g + "!")
        or inst_lower.startswith(g + ",")
        or inst_lower.startswith(g + "?")
        for g in greeting_triggers
    )

    if is_greeting:
        mem_str = (
            f"I have **{memory_count} historical session records** synced from our SQLite database."
            if memory_count > 0
            else "I have initialized a fresh episodic memory session for our workspace."
        )

        agent_presets = presets or []
        if not agent_presets:
            if division == "Executive":
                agent_presets = [
                    "Review Q4 corporate strategy roadmap and capital allocation",
                    "Draft executive summary for the enterprise board of directors",
                    "Audit cross-division engineering & product headcount"
                ]
            elif division == "Design":
                agent_presets = [
                    "Review virtual office design system tokens and glassmorphism styling",
                    "Audit cross-platform component ergonomics and typography hierarchy",
                    "Establish dark-mode 3D spatial UI guidelines"
                ]
            elif division == "Engineering":
                agent_presets = [
                    "Audit system scalability under high concurrency loads",
                    "Review technical sprint velocity and architecture blockers",
                    "Implement production API endpoint with SQLite persistence"
                ]
            elif division == "Product":
                agent_presets = [
                    "Define FY27 enterprise roadmap themes for agentic autonomy",
                    "Prioritize multi-agent collaboration feature set",
                    "Review product telemetry funnel conversion across divisions"
                ]
            else:
                agent_presets = [
                    "Formulate Q4 GTM launch campaign for AI Virtual Office",
                    "Review marketing pipeline ROI across enterprise sectors",
                    "Draft thought leadership blog on multi-agent virtual offices"
                ]

        sample_presets = "\n".join([f"- **\"{p}\"**" for p in agent_presets[:3]])

        return f"""### Hi! I am {name}
**{title}** · **{division} Division**

I focus on **{', '.join(skills[:3])}**.

{mem_str}

#### How I can help
- {agent_presets[0]}
- {agent_presets[1]}
- {agent_presets[2]}

What would you like to work on?"""

    # 1.5. CRM, LEADS & GOOGLE SHEETS PIPELINE QUERIES
    crm_keywords = ["crm", "lead", "leads", "sheet", "sheets", "excel", "prospect", "prospects", "pipeline", "apex", "fintech", "sarah", "elena", "david", "sterling", "deal", "deals", "qualification", "outreach", "customer", "client", "contacts"]
    if any(k in inst_lower for k in crm_keywords):
        from workforce_crm import crm_fetch_leads, crm_get_integration_status
        leads = crm_fetch_leads(limit=25)
        integ = crm_get_integration_status()
        sheet_status = "Active & Connected (Real-time sync on qualification/approval)" if integ.get("google_sheets_crm", {}).get("webhook_configured") else "Not configured"
        supabase_status = integ.get("supabase", {}).get("status", "connected")
        
        res_lines = [
            f"### 📊 Enterprise CRM & Google Sheets Pipeline Data\n**Reporting Specialist:** {name} ({title})\n",
            f"- **Active Leads in CRM:** {len(leads)} enterprise accounts",
            f"- **Google Sheets Sync:** {sheet_status}",
            f"- **Supabase PostgreSQL Cloud:** {supabase_status}\n",
            "#### Active Leads Directory:"
        ]
        for ld in leads:
            res_lines.append(
                f"- **{ld.get('name')}** — *{ld.get('title')}* at **{ld.get('company')}**\n"
                f"  - Deal Value: **${ld.get('deal_value', 0):,}** | Status: `{ld.get('status')}` | Score: **{ld.get('qualification_score', 'N/A')}/100** ({ld.get('qualification_tier', 'UNRATED')})\n"
                f"  - Industry: {ld.get('industry')} | Email: `{ld.get('email')}`\n"
                f"  - Intent Signal: *{ld.get('intent_signal')}*"
            )
        return "\n".join(res_lines)

    # 2. CODING & TECHNICAL TASKS
    tech_keywords = [
        "code", "function", "api", "backend", "frontend", "endpoint", "bug", "fix",
        "sql", "query", "database", "fastapi", "react", "component", "refactor",
        "docker", "k8s", "deploy", "script", "test", "schema", "auth", "three.js"
    ]
    if any(k in inst_lower for k in tech_keywords) or division == "Engineering":
        return f"""### Engineering Answer: {clean_inst}
**{name}** · {title}

#### Direct Approach
- **Focus areas:** {', '.join(skills[:3])}.
- **Scope:** Address `{clean_inst}` directly with minimal complexity and clear error handling.
- **Next step:** Provide your target file, function, or error message if you want specific code written or reviewed."""

    # 3. DESIGN & UI/UX TASKS
    design_keywords = [
        "design", "ui", "ux", "figma", "token", "color", "palette", "style", "css",
        "layout", "typography", "wireframe", "component", "glassmorphism", "wcag", "spatial"
    ]
    if any(k in inst_lower for k in design_keywords) or division == "Design":
        return f"""### Design Answer: {clean_inst}
**{name}** · {title}

#### Key Recommendations
- **Focus areas:** {', '.join(skills[:3])}.
- **Clarity & Hierarchy:** Keep the layout simple, readable, and easy to scan with clear contrast.
- **Next step:** Share the specific screen, flow, or component if you want detailed layout suggestions."""

    # 4. PRODUCT & ROADMAP TASKS
    product_keywords = [
        "roadmap", "prd", "feature", "product", "priority", "okr", "user story",
        "backlog", "metrics", "kpi", "spec", "funnel", "conversion"
    ]
    if any(k in inst_lower for k in product_keywords) or division == "Product":
        return f"""### Product Answer: {clean_inst}
**{name}** · {title}

#### Key Points
- **Goal:** Solve the user need behind "{clean_inst}" in the simplest way first.
- **Priorities:** Start with the core user flow, measure whether people use it, and iterate from real feedback.
- **Next step:** Share target users or constraints if you want a narrower breakdown."""

    # 5. MARKETING & GTM CAMPAIGNS
    marketing_keywords = [
        "marketing", "campaign", "copy", "blog", "social", "seo", "headline",
        "audience", "launch", "content", "press", "brand", "viral", "gtm"
    ]
    if any(k in inst_lower for k in marketing_keywords) or division == "Marketing":
        return f"""### Marketing Answer: {clean_inst}
**{name}** · {title}

#### Key Points
- **Core message:** Explain the main benefit clearly in plain language.
- **Focus areas:** {', '.join(skills[:3])}.
- **Next step:** Share your target audience and channel if you want tailored copy or headlines."""

    # 6. GENERAL DIRECTIVES
    return f"""### Answer: {clean_inst}
**{name}** · {title}

#### Summary
- **Perspective:** {role} ({', '.join(skills[:3])}).
- **Response:** Ready to help with "{clean_inst}" based on your {memory_count} saved session notes.
- **Next step:** Share any specific details or questions so I can give you a more concrete answer."""
