"""
Autonomous Multi-Agent Enterprise Workforce (CrewAI)
Implements:
1. Orchestrator / Planner Agent (Directive decomposition & DAG tracking)
2. Lead Qualifier / Research Agent (Lead scoring & firmographic analysis)
3. CRM Updater Agent (Simulated CRMTool interactions & staged updates)
4. Email / Outreach Dispatcher Agent (Personalized drafting & EmailDispatcherTool)
5. Supervisor & Human-in-the-Loop (HITL) Checkpoint with PENDING_APPROVAL pause/resume
"""

import os
import json
import time
import uuid
import logging
import urllib.request
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from crew_setup import (
    AGENTIC_EXECUTION_PROTOCOL,
    OUTPUT_STYLE_GUARDRAIL,
    DEFAULT_EXPECTED_OUTPUT,
)
from workforce_crm import (
    crm_fetch_leads,
    crm_get_lead_by_id,
    crm_update_lead_qualification,
    crm_stage_status_update,
    crm_commit_status_update,
    email_stage_draft,
    email_dispatch_approved,
    workflow_create_task,
    workflow_update_task_state,
    workflow_get_task_state,
)

logger = logging.getLogger("uvicorn.error")

# ════════════════════════════════════════════════════════════════════════════
# Resilient CrewAI Core Abstractions (Native & Resilient)
# ════════════════════════════════════════════════════════════════════════════

def tool(name_or_func=None, description: Optional[str] = None):
    """Decorator to mark tool functions with description and metadata."""
    def decorator(fn):
        fn.__tool_name__ = getattr(name_or_func, "__name__", str(name_or_func)) if isinstance(name_or_func, str) else fn.__name__
        fn.__tool_description__ = description or fn.__doc__ or "Enterprise business tool"
        return fn
    if callable(name_or_func):
        return decorator(name_or_func)
    return decorator


@dataclass
class Agent:
    id: str
    name: str
    role: str
    goal: str
    backstory: str
    tools: List[Any] = field(default_factory=list)
    verbose: bool = True


@dataclass
class Task:
    id: str
    name: str
    description: str
    agent: Agent
    expected_output: str = DEFAULT_EXPECTED_OUTPUT
    status: str = "PENDING"
    output: Optional[str] = None


# ════════════════════════════════════════════════════════════════════════════
# Simulated Business Tools Layer (CRMTool & EmailDispatcherTool)
# ════════════════════════════════════════════════════════════════════════════

class CRMTool:
    """Tool for interacting with simulated enterprise CRM system."""

    @tool("crm_fetch_leads", description="Fetches inbound leads requiring qualification and outreach.")
    @staticmethod
    def fetch_leads(status_filter: Optional[str] = None, limit: int = 5) -> List[Dict[str, Any]]:
        try:
            return crm_fetch_leads(status_filter=status_filter, limit=limit)
        except Exception as e:
            logger.error(f"CRMTool.fetch_leads error: {e}")
            return []

    @tool("crm_get_lead", description="Retrieves detailed lead profile by ID.")
    @staticmethod
    def get_lead(lead_id: int) -> Dict[str, Any]:
        try:
            lead = crm_get_lead_by_id(lead_id)
            return lead or {"error": f"Lead {lead_id} not found."}
        except Exception as e:
            return {"error": str(e)}

    @tool("crm_qualify_lead", description="Updates lead qualification score, tier, and rationale.")
    @staticmethod
    def qualify_lead(lead_id: int, score: int, tier: str, rationale: str) -> Dict[str, Any]:
        try:
            return crm_update_lead_qualification(
                lead_id=lead_id, score=score, tier=tier, notes=rationale, agent_id="lead_qualifier"
            )
        except Exception as e:
            return {"error": f"Failed to record qualification: {e}"}

    @tool("crm_stage_update", description="Stages a pipeline status update awaiting human authorization.")
    @staticmethod
    def stage_update(lead_id: int, new_status: str, notes: str) -> Dict[str, Any]:
        try:
            return crm_stage_status_update(
                lead_id=lead_id, staged_status=new_status, staged_notes=notes, agent_id="crm_updater"
            )
        except Exception as e:
            return {"error": f"Failed to stage CRM update: {e}"}

    @tool("crm_commit_update", description="Commits staged CRM status to production after authorization.")
    @staticmethod
    def commit_update(lead_id: int, agent_id: str = "human_supervisor") -> Dict[str, Any]:
        try:
            return crm_commit_status_update(lead_id=lead_id, agent_id=agent_id)
        except Exception as e:
            return {"error": f"Failed to commit CRM update: {e}"}


class EmailDispatcherTool:
    """Tool for drafting, staging, and dispatching enterprise communications."""

    @tool("email_stage_draft", description="Stages a drafted outreach email in the HITL approval queue.")
    @staticmethod
    def stage_draft(
        task_id: str,
        lead_id: int,
        to_email: str,
        recipient_name: str,
        company: str,
        subject: str,
        body: str
    ) -> Dict[str, Any]:
        try:
            return email_stage_draft(
                task_id=task_id,
                lead_id=lead_id,
                to_email=to_email,
                recipient_name=recipient_name,
                company=company,
                subject=subject,
                body=body,
                agent_id="email_dispatcher"
            )
        except Exception as e:
            return {"error": f"Failed to stage email draft: {e}"}

    @tool("email_dispatch_approved", description="Dispatches an approved email through external SMTP gateway.")
    @staticmethod
    def dispatch_approved(task_id: str, agent_id: str = "human_supervisor") -> Dict[str, Any]:
        try:
            return email_dispatch_approved(task_id=task_id, agent_id=agent_id)
        except Exception as e:
            return {"error": f"Failed to dispatch approved email: {e}"}


# ════════════════════════════════════════════════════════════════════════════
# Multi-Agent Enterprise Workforce Roster
# ════════════════════════════════════════════════════════════════════════════

ORCHESTRATOR_AGENT = Agent(
    id="orchestrator",
    name="Alex Vance (Orchestrator)",
    role="Enterprise Workforce Orchestrator & Task Decomposer",
    goal="Translate high-level business directives into structured multi-agent execution plans with clear dependency tracking.",
    backstory=(
        "Senior enterprise operations architect who specializes in cross-platform process optimization and task delegation."
        + AGENTIC_EXECUTION_PROTOCOL
        + OUTPUT_STYLE_GUARDRAIL
    ),
    tools=[]
)

LEAD_QUALIFIER_AGENT = Agent(
    id="lead_qualifier",
    name="Oliver Brown (Lead Qualifier)",
    role="Enterprise Lead Qualification & Research Specialist",
    goal="Analyze inbound lead firmographics, evaluate ICP budget & tech fit, calculate 0-100 lead score, and categorize into Hot/Warm/Cold tiers.",
    backstory=(
        "Veteran revenue operations analyst skilled at extracting intent signals, identifying executive decision makers, and determining enterprise readiness."
        + AGENTIC_EXECUTION_PROTOCOL
        + OUTPUT_STYLE_GUARDRAIL
    ),
    tools=[CRMTool.fetch_leads, CRMTool.get_lead, CRMTool.qualify_lead]
)

CRM_UPDATER_AGENT = Agent(
    id="crm_updater",
    name="Marcus Chen (CRM Integration Lead)",
    role="Autonomous CRM Integration & Pipeline Specialist",
    goal="Manage CRM lifecycle records, stage pipeline movements, structure activity logs, and prepare records for supervisory sign-off.",
    backstory=(
        "Enterprise systems integration lead with expertise in Salesforce, HubSpot, and transactional SQLite architectures."
        + AGENTIC_EXECUTION_PROTOCOL
        + OUTPUT_STYLE_GUARDRAIL
    ),
    tools=[CRMTool.get_lead, CRMTool.stage_update, CRMTool.commit_update]
)

EMAIL_DISPATCHER_AGENT = Agent(
    id="email_dispatcher",
    name="Hannah Abbott (Outreach Specialist)",
    role="Hyper-Personalized Executive Outreach Dispatcher",
    goal="Craft context-rich, consultative outreach emails tailored to lead qualification data, pain points, and stage them for human sign-off.",
    backstory=(
        "B2B copywriter and outbound strategist focused on high-conversion enterprise communications and non-intrusive value propositions."
        + AGENTIC_EXECUTION_PROTOCOL
        + OUTPUT_STYLE_GUARDRAIL
    ),
    tools=[EmailDispatcherTool.stage_draft, EmailDispatcherTool.dispatch_approved]
)


# ════════════════════════════════════════════════════════════════════════════
# Live LLM Synthesis & Smart Enterprise Fallback
# ════════════════════════════════════════════════════════════════════════════

def call_gemini_api(prompt: str, system_prompt: str = "") -> Optional[str]:
    """Invokes Google Gemini via REST API using configured key."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    if not api_key:
        return None

    candidate_models = ["gemini-3-flash-preview", "gemini-3.5-flash-lite"]
    for m in candidate_models:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key.strip()}"
            gen_config = {
                "temperature": 0.4,
                "maxOutputTokens": 1024,
            }
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{system_prompt}\n\n{prompt}"}]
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
            with urllib.request.urlopen(req, timeout=7.0) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                candidates = res_data.get("candidates", [])
                if candidates and "content" in candidates[0]:
                    parts = candidates[0]["content"].get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"]
        except Exception as e:
            logger.warning(f"Gemini model {m} call failed: {e}")
            continue
    return None


# ════════════════════════════════════════════════════════════════════════════
# 4-Stage Enterprise Workflow Execution Engine
# ════════════════════════════════════════════════════════════════════════════

def run_enterprise_workflow_sync(directive: str, lead_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Executes Stages 1 to 3 of the Enterprise Workflow and halts at Stage 4 (PENDING_APPROVAL).
    1. Orchestrator decomposes directive into actionable subtasks & DAG.
    2. Lead Qualifier scores the lead and records findings.
    3. CRM Updater stages the pipeline movement.
    4. Email Dispatcher drafts hyper-personalized outreach.
    5. Checkpoint freezes state to PENDING_APPROVAL for Human-in-the-Loop review.
    """
    task_id = f"task_{uuid.uuid4().hex[:10]}"
    logs: List[Dict[str, Any]] = []

    def log_step(agent_name: str, stage: str, message: str, details: Optional[Dict[str, Any]] = None):
        entry = {
            "timestamp": datetime.utcnow().strftime("%H:%M:%S UTC"),
            "agent": agent_name,
            "stage": stage,
            "message": message,
            "details": details or {}
        }
        logs.append(entry)
        logger.info(f"[{stage}] {agent_name}: {message}")

    # Initialize DAG structure
    dag = [
        {"id": "stage_1_plan", "title": "1. Orchestrator Plan & Task Decomposition", "status": "IN_PROGRESS", "agent": "Alex Vance (Orchestrator)"},
        {"id": "stage_2_qualify", "title": "2. Lead Research & Qualification Scoring", "status": "PENDING", "agent": "Oliver Brown (Lead Qualifier)"},
        {"id": "stage_3_crm", "title": "3. CRM Pipeline Staging & Activity Logging", "status": "PENDING", "agent": "Marcus Chen (CRM Lead)"},
        {"id": "stage_4_email", "title": "4. Personalized Outreach Email Drafting", "status": "PENDING", "agent": "Hannah Abbott (Outreach Specialist)"},
        {"id": "stage_5_hitl", "title": "5. Human-in-the-Loop Supervisor Approval", "status": "WAITING", "agent": "Human Supervisor"},
        {"id": "stage_6_dispatch", "title": "6. Live CRM Commit & External Email Dispatch", "status": "WAITING", "agent": "System Dispatcher"}
    ]

    workflow_create_task(task_id=task_id, directive=directive, initial_status="PLANNING", dag=dag)
    log_step("Alex Vance (Orchestrator)", "PLANNING", f"Received directive: \"{directive}\"")

    # ──────────────────────────────────────────────────────────────────────────
    # STAGE 1: Orchestrator / Planner Decomposition
    # ──────────────────────────────────────────────────────────────────────────
    lead_target = None
    if lead_id:
        lead_target = CRMTool.get_lead(lead_id)
    if not lead_target or "error" in lead_target:
        available_leads = CRMTool.fetch_leads(limit=3)
        lead_target = available_leads[0] if available_leads else None

    if not lead_target:
        error_msg = "No inbound leads found in CRM database."
        workflow_update_task_state(task_id, status="FAILED", dag=dag, new_logs=logs, result={"error": error_msg})
        return {"status": "failed", "error": error_msg}

    plan_task = Task(
        id="stage_1_plan",
        name="Decompose Directive & Select Target Lead",
        description=(
            f"Objective: Select the target CRM lead for directive '{directive}' and scope the downstream handoff.\n"
            f"Inputs: CRM lead #{lead_target['id']} ({lead_target['name']}, {lead_target['title']} at {lead_target['company']}).\n"
            "Constraints: Pass only the target lead's ID, company, revenue, tech stack, and intent signal to downstream stages.\n"
            "Done when: Target lead is locked and Stage 2 has exact qualification inputs."
        ),
        expected_output="Structured target lead profile (id, name, title, company, industry, annual_revenue, tech_stack, intent_signal).",
        agent=ORCHESTRATOR_AGENT,
        status="COMPLETED",
        output=f"Lead #{lead_target['id']}: {lead_target['name']} ({lead_target['company']})",
    )

    log_step(
        "Alex Vance (Orchestrator)",
        "PLANNING",
        f"Decomposed directive into 4 sequential subtasks for target lead: {lead_target['name']} ({lead_target['company']}).",
        {"target_lead_id": lead_target["id"], "company": lead_target["company"], "handoff": plan_task.output}
    )
    dag[0]["status"] = "COMPLETED"
    dag[1]["status"] = "IN_PROGRESS"

    # ──────────────────────────────────────────────────────────────────────────
    # STAGE 2: Lead Qualifier / Research Agent
    # ──────────────────────────────────────────────────────────────────────────
    log_step(
        "Oliver Brown (Lead Qualifier)",
        "QUALIFYING",
        f"Analyzing firmographics for {lead_target['company']}: Revenue {lead_target['annual_revenue']}, Stack: {lead_target['tech_stack']}."
    )

    # Calculate qualification score (Rule-based heuristics + LLM enhancement)
    is_enterprise = "M" in lead_target.get("annual_revenue", "") or lead_target.get("deal_value", 0) >= 50000
    base_score = 88 if is_enterprise else 45
    if "Cloud" in lead_target.get("industry", "") or "FinTech" in lead_target.get("industry", ""):
        base_score += 7
    if "Pricing" in lead_target.get("intent_signal", "") or "demo" in lead_target.get("intent_signal", "").lower():
        base_score += 4
    score = min(base_score, 99)
    tier = "HOT" if score >= 80 else ("WARM" if score >= 60 else "COLD")

    qualify_task = Task(
        id="stage_2_qualify",
        name="Qualify Lead & Produce Score Rationale",
        description=(
            f"Objective: Write a concise 2-sentence qualification rationale for {lead_target['name']} at {lead_target['company']}.\n"
            f"Upstream Input ({plan_task.id}): Revenue={lead_target['annual_revenue']}, Tech={lead_target['tech_stack']}, "
            f"Signal={lead_target['intent_signal']}, Computed Score={score}/100, Tier={tier}.\n"
            "Constraints: Ground every claim strictly in the provided lead fields. Do not invent metrics or URLs.\n"
            "Done when: Rationale explains fit and urgency in plain English for CRM logging and email personalization."
        ),
        expected_output="2-sentence plain-English qualification rationale referencing revenue/stack fit and intent signal.",
        agent=LEAD_QUALIFIER_AGENT,
    )

    llm_rationale = call_gemini_api(
        prompt=f"{qualify_task.description}\n\nExpected Output: {qualify_task.expected_output}",
        system_prompt=f"You are {LEAD_QUALIFIER_AGENT.name}, {LEAD_QUALIFIER_AGENT.role}. {LEAD_QUALIFIER_AGENT.backstory}"
    )
    rationale = llm_rationale or f"Strong enterprise fit ({lead_target['company_size']}). High alignment with autonomous orchestration architecture. Intent telemetry reveals high commercial purchase readiness."
    qualify_task.status = "COMPLETED"
    qualify_task.output = rationale

    CRMTool.qualify_lead(lead_id=lead_target["id"], score=score, tier=tier, rationale=rationale)
    log_step(
        "Oliver Brown (Lead Qualifier)",
        "QUALIFYING",
        f"Lead qualified: Score {score}/100 · Tier: {tier}. Saved to CRM.",
        {"score": score, "tier": tier, "rationale": rationale}
    )
    dag[1]["status"] = "COMPLETED"
    dag[2]["status"] = "IN_PROGRESS"

    # ──────────────────────────────────────────────────────────────────────────
    # STAGE 3: CRM Updater Agent
    # ──────────────────────────────────────────────────────────────────────────
    staged_status = "QUALIFIED_PROPOSAL_STAGED" if tier in ["HOT", "WARM"] else "NURTURE_CAMPAIGN"
    crm_task = Task(
        id="stage_3_crm",
        name="Stage CRM Pipeline Status Update",
        description=(
            f"Objective: Stage CRM status '{staged_status}' for Lead #{lead_target['id']} awaiting human approval.\n"
            f"Upstream Input ({qualify_task.id}): Score={score}/100 ({tier}). Rationale: {rationale}\n"
            "Constraints: Stage only; do not commit without supervisor sign-off.\n"
            "Done when: CRMTool.stage_update records the staged status and rationale."
        ),
        expected_output="Staged CRM status key and concise supervisor-ready note.",
        agent=CRM_UPDATER_AGENT,
    )
    staged_notes = f"Lead Qualifier assigned {score}/100 ({tier}). Rationale: {rationale} Staged for Human Supervisor verification before outbound dispatch."
    CRMTool.stage_update(lead_id=lead_target["id"], new_status=staged_status, notes=staged_notes)
    crm_task.status = "COMPLETED"
    crm_task.output = f"staged_status={staged_status}"

    log_step(
        "Marcus Chen (CRM Lead)",
        "CRM_STAGING",
        f"Staged CRM record [Lead #{lead_target['id']}] status change to '{staged_status}'. Locked pending supervisor sign-off.",
        {"staged_status": staged_status}
    )
    dag[2]["status"] = "COMPLETED"
    dag[3]["status"] = "IN_PROGRESS"

    # ──────────────────────────────────────────────────────────────────────────
    # STAGE 4: Email / Outreach Dispatcher Agent
    # ──────────────────────────────────────────────────────────────────────────
    log_step(
        "Hannah Abbott (Outreach Specialist)",
        "EMAIL_DRAFTING",
        f"Drafting personalized outreach email for {lead_target['name']} ({lead_target['title']})."
    )

    email_subject = f"Synthetix AI & {lead_target['company']}: Autonomous Multi-Agent Orchestration"
    email_task = Task(
        id="stage_4_email",
        name="Draft Ready-to-Send Personalized Outreach Email",
        description=(
            f"Objective: Write a ready-to-send 3-paragraph outreach email from Alex Vance (CEO, Synthetix AI) to "
            f"{lead_target['name']} ({lead_target['title']} at {lead_target['company']}).\n"
            f"Upstream Inputs:\n"
            f"- Lead Profile ({plan_task.id}): Industry={lead_target['industry']}, Tech Stack={lead_target['tech_stack']}, Intent={lead_target['intent_signal']}\n"
            f"- Qualification ({qualify_task.id}): Score={score}/100 ({tier}), Rationale={rationale}\n"
            f"- CRM State ({crm_task.id}): {crm_task.output}\n"
            "Constraints:\n"
            "- Reference only the provided company, industry, tech stack, and intent signal—do not invent metrics, case studies, or URLs.\n"
            "- Keep it plain, direct, and consultative with a 15-minute call-to-action.\n"
            "Done when: The email body can be sent as-is after human approval with zero editing."
        ),
        expected_output="Plain-text 3-paragraph email body with greeting, tailored value proposition, 15-minute CTA, and Alex Vance sign-off.",
        agent=EMAIL_DISPATCHER_AGENT,
    )
    llm_email = call_gemini_api(
        prompt=f"{email_task.description}\n\nExpected Output: {email_task.expected_output}",
        system_prompt=f"You are {EMAIL_DISPATCHER_AGENT.name}, {EMAIL_DISPATCHER_AGENT.role}. {EMAIL_DISPATCHER_AGENT.backstory}"
    )

    if not llm_email:
        email_body = (
            f"Hi {lead_target['name'].split()[0]},\n\n"
            f"I noticed {lead_target['company']}'s impressive footprint in {lead_target['industry']} "
            f"and your team's robust tech stack featuring {lead_target['tech_stack']}.\n\n"
            f"Enterprises scaling their operations often face critical bottlenecks in cross-platform "
            f"task execution—specifically bridging disparate systems like CRMs, internal APIs, and messaging pipelines. "
            f"Synthetix AI provides an autonomous multi-agent workforce that plans, executes, and audits enterprise "
            f"workflows end-to-end, with strict Human-in-the-Loop governance on high-risk actions.\n\n"
            f"Given your team's profile, I'd welcome the chance to share a brief 15-minute technical walkthrough "
            f"on how we can accelerate your automation cadence.\n\n"
            f"Would Thursday or Friday afternoon suit your calendar?\n\n"
            f"Best regards,\n\n"
            f"Alex Vance\n"
            f"CEO · Synthetix AI Workforce\n"
            f"alex.vance@synthetix.ai"
        )
    else:
        email_body = llm_email.strip()

    staged_email_res = EmailDispatcherTool.stage_draft(
        task_id=task_id,
        lead_id=lead_target["id"],
        to_email=lead_target["email"],
        recipient_name=lead_target["name"],
        company=lead_target["company"],
        subject=email_subject,
        body=email_body
    )

    log_step(
        "Hannah Abbott (Outreach Specialist)",
        "EMAIL_DRAFTING",
        f"Outreach email drafted & staged into HITL Approval Queue [Draft ID: {staged_email_res.get('email_id')}].",
        {"email_id": staged_email_res.get("email_id"), "subject": email_subject}
    )
    dag[3]["status"] = "COMPLETED"
    dag[4]["status"] = "IN_PROGRESS"

    # ──────────────────────────────────────────────────────────────────────────
    # STAGE 5: Checkpoint Pause (PENDING_APPROVAL)
    # ──────────────────────────────────────────────────────────────────────────
    approval_payload = {
        "task_id": task_id,
        "lead_id": lead_target["id"],
        "lead_name": lead_target["name"],
        "lead_title": lead_target["title"],
        "company": lead_target["company"],
        "recipient_email": lead_target["email"],
        "qualification_score": score,
        "qualification_tier": tier,
        "qualification_notes": rationale,
        "staged_crm_status": staged_status,
        "staged_crm_notes": staged_notes,
        "email_id": staged_email_res.get("email_id"),
        "email_subject": email_subject,
        "email_body": email_body,
        "risk_level": "HIGH_EXTERNAL_TOUCHPOINT",
        "checkpoint_policy": "Requires Human-in-the-Loop authorization before external dispatch & CRM commit.",
        "requires_action": True
    }

    log_step(
        "Human Supervisor (HITL)",
        "PENDING_APPROVAL",
        "Workflow PAUSED at Human-in-the-Loop Checkpoint. Awaiting 1-click authorization.",
        {"approval_ready": True}
    )

    workflow_update_task_state(
        task_id=task_id,
        status="PENDING_APPROVAL",
        dag=dag,
        new_logs=logs,
        approval_payload=approval_payload,
        result={"message": "Workflow paused at supervisory checkpoint. Approval required."}
    )

    return {
        "status": "PENDING_APPROVAL",
        "task_id": task_id,
        "directive": directive,
        "target_lead": lead_target,
        "dag": dag,
        "approval_payload": approval_payload,
        "logs": logs
    }


def execute_hitl_approval_sync(task_id: str, approved: bool, feedback: Optional[str] = None) -> Dict[str, Any]:
    """
    Resumes the workflow upon Human-in-the-Loop approval/rejection.
    If approved:
    - Commits staged CRM status.
    - Dispatches staged email via EmailDispatcherTool.
    - Marks task as COMPLETED.
    If rejected:
    - Cancels email draft.
    - Reverts staged CRM status.
    - Marks task as REJECTED.
    """
    task = workflow_get_task_state(task_id)
    if not task:
        return {"status": "error", "message": f"Task '{task_id}' not found."}

    dag = task.get("dag", [])
    logs = task.get("logs", [])
    payload = task.get("approval_payload", {})

    lead_id = payload.get("lead_id")

    if not approved:
        # Rejection path
        rejection_note = feedback or "Rejected by Human Supervisor during HITL checkpoint."
        CRMTool.stage_update(lead_id=lead_id, new_status="SUPERVISOR_REJECTED", notes=rejection_note)
        dag[4]["status"] = "REJECTED"
        dag[5]["status"] = "SKIPPED"
        rejection_log = {
            "timestamp": datetime.utcnow().strftime("%H:%M:%S UTC"),
            "agent": "Human Supervisor",
            "stage": "HITL_REJECTION",
            "message": f"Action REJECTED by supervisor. Reason: {rejection_note}",
            "details": {"feedback": feedback}
        }
        workflow_update_task_state(
            task_id=task_id,
            status="REJECTED",
            dag=dag,
            new_logs=[rejection_log],
            result={"status": "rejected", "reason": rejection_note}
        )
        return {"status": "rejected", "task_id": task_id, "reason": rejection_note}

    # Approval path
    dag[4]["status"] = "COMPLETED"
    dag[5]["status"] = "IN_PROGRESS"

    approval_log = {
        "timestamp": datetime.utcnow().strftime("%H:%M:%S UTC"),
        "agent": "Human Supervisor",
        "stage": "HITL_APPROVED",
        "message": f"Authorized by supervisor! Committing CRM status and dispatching external email.",
        "details": {"feedback": feedback or "One-click approval verified"}
    }

    # 1. Commit CRM changes
    crm_res = CRMTool.commit_update(lead_id=lead_id)

    # 2. Dispatch staged email
    email_res = EmailDispatcherTool.dispatch_approved(task_id=task_id)

    dag[5]["status"] = "COMPLETED"

    completion_log = {
        "timestamp": datetime.utcnow().strftime("%H:%M:%S UTC"),
        "agent": "System Dispatcher",
        "stage": "COMPLETED",
        "message": f"Workflow successfully finalized! Email delivered to {payload.get('recipient_email')}. CRM status updated to '{crm_res.get('final_status')}'.",
        "details": {
            "crm_result": crm_res,
            "email_result": email_res
        }
    }

    final_result = {
        "status": "completed",
        "task_id": task_id,
        "lead_id": lead_id,
        "committed_crm_status": crm_res.get("final_status"),
        "email_delivery": email_res,
        "completed_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    }

    workflow_update_task_state(
        task_id=task_id,
        status="COMPLETED",
        dag=dag,
        new_logs=[approval_log, completion_log],
        result=final_result
    )

    return {
        "status": "completed",
        "task_id": task_id,
        "crm_result": crm_res,
        "email_result": email_res,
        "dag": dag
    }
