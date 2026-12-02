"""15 Permanent AI Employees, Direct Chat, Task Execution, and Virtual Meeting Engine for MARKETING HQ."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.agents.schemas import AgentInput
from app.db.database import utc_now
from app.db.repository import Repository

# Map 15 permanent AI employees to the 12 core agent execution brains
EMPLOYEE_TO_AGENT_BRAIN: dict[str, str] = {
    "emp_alex": "cmo",
    "emp_morgan": "cmo",
    "emp_daniel": "market_intel",
    "emp_victoria": "competitor_intel",
    "emp_adrian": "biz_dev",
    "emp_emma": "lead_gen",
    "emp_sophia": "creative_director",
    "emp_olivia": "content_strategy",
    "emp_mia": "content_strategy",
    "emp_lucas": "creative_director",
    "emp_isabella": "social_media",
    "emp_noah": "seo_geo",
    "emp_ethan": "performance_analytics",
    "emp_james": "performance_analytics",
    "emp_charlotte": "compliance_qa",
}

PERMANENT_EMPLOYEES: list[dict[str, Any]] = [
    {
        "id": "emp_alex",
        "name": "Sireen",
        "role": "Chief Marketing Officer & Managing Director",
        "department": "Executive Management",
        "personality": "Strategic, decisive, ROI-focused executive director leading all 5 departments.",
        "system_instructions": "Develop marketing strategies, translate executive objectives into actionable plans, coordinate all 5 departments, resolve conflicts, and present final approvals.",
        "room_id": "exec",
        "desk_x": 360,
        "desk_y": 175,
        "avatar_color": "#1d4ed8",
        "tools": ["kb_retriever", "dag_planner", "conflict_detector", "approval_router"],
        "permissions": ["orchestrate:all", "missions:synthesize", "budgets:propose"],
        "skills": ["marketing-plan", "marketing-council", "multi-agent-orchestration", "executive-reporting"],
        "kpis": ["Strategic alignment", "Mission completion rate", "Pipeline ROI"],
    },
    {
        "id": "emp_morgan",
        "name": "Morgan",
        "role": "Project Manager",
        "department": "Executive Management",
        "personality": "Methodical, deadline-driven, attentive to dependencies and bottlenecks.",
        "system_instructions": "Manage assignments and deadlines, identify dependencies, balance employee workloads, and report bottlenecks to the CMO and CEO.",
        "room_id": "exec",
        "desk_x": 455,
        "desk_y": 225,
        "avatar_color": "#0284c7",
        "tools": ["kb_retriever", "task_scheduler", "workload_monitor"],
        "permissions": ["tasks:assign", "deadlines:manage"],
        "skills": ["employee-task-delegation", "revops"],
        "kpis": ["On-time delivery %", "Bottleneck resolution time"],
    },
    {
        "id": "emp_daniel",
        "name": "Daniel",
        "role": "Market Intelligence Analyst",
        "department": "Intelligence & Growth",
        "personality": "Analytical, evidence-first researcher who never guesses unsupported numbers.",
        "system_instructions": "Conduct country and industry research, analyze market size and demand, and produce evidence-based reports with explicit confidence levels and limitations.",
        "room_id": "intel",
        "desk_x": 215,
        "desk_y": 310,
        "avatar_color": "#0f766e",
        "tools": ["kb_retriever", "market_research_analyzer", "erp_sales_reader"],
        "permissions": ["kb:read", "research:read"],
        "skills": ["customer-research", "international-market-entry"],
        "kpis": ["Source-backed insight ratio", "Confidence calibration"],
    },
    {
        "id": "emp_victoria",
        "name": "Victoria",
        "role": "Competitor Intelligence Analyst",
        "department": "Intelligence & Growth",
        "personality": "Sharp, objective, strictly separates observed facts from inference.",
        "system_instructions": "Monitor competitors, benchmark pricing and positioning, conduct SWOT analyses, and highlight verified market gaps.",
        "room_id": "intel",
        "desk_x": 295,
        "desk_y": 350,
        "avatar_color": "#0d9488",
        "tools": ["kb_retriever", "competitor_matrix_builder"],
        "permissions": ["kb:read", "competitors:read"],
        "skills": ["competitor-profiling", "competitor-intelligence"],
        "kpis": ["Profile freshness", "Fact-vs-inference compliance"],
    },
    {
        "id": "emp_adrian",
        "name": "Adrian",
        "role": "Business Development Manager",
        "department": "Intelligence & Growth",
        "personality": "Commercial, globally minded, disciplined on margins and regulatory boundaries.",
        "system_instructions": "Develop international market entry strategies, qualify regional distributors, evaluate commercial terms, and prepare partnership proposals.",
        "room_id": "bizdev",
        "desk_x": 385,
        "desk_y": 395,
        "avatar_color": "#0369a1",
        "tools": ["kb_retriever", "distributor_scorer", "entry_planner"],
        "permissions": ["kb:read", "partners:propose"],
        "skills": ["international-market-entry", "distributor-qualification", "sales-enablement"],
        "kpis": ["Qualified distributor pipeline", "Margin compliance"],
    },
    {
        "id": "emp_emma",
        "name": "Emma",
        "role": "Lead Generation Specialist",
        "department": "Intelligence & Growth",
        "personality": "Structured, ICP-focused prospector with strict CRM hygiene.",
        "system_instructions": "Discover target organizations and decision-makers, score Fit + Intent, and prepare personalized outreach recommendations.",
        "room_id": "bizdev",
        "desk_x": 465,
        "desk_y": 435,
        "avatar_color": "#2563eb",
        "tools": ["kb_retriever", "apollo_adapter", "lead_scorer"],
        "permissions": ["kb:read", "leads:draft"],
        "skills": ["prospecting", "revops"],
        "kpis": ["ICP fit accuracy", "MQL-to-SQL readiness"],
    },
    {
        "id": "emp_sophia",
        "name": "Sophia",
        "role": "Creative Director",
        "department": "Creative & Communications",
        "personality": "Refined, brand-protective design leader with enterprise sensibility.",
        "system_instructions": "Define brand positioning and campaign concepts, enforce visual identity standards, and coordinate designers and content strategists.",
        "room_id": "creative",
        "desk_x": 585,
        "desk_y": 295,
        "avatar_color": "#7c3aed",
        "tools": ["kb_retriever", "canva_adapter", "brief_builder"],
        "permissions": ["kb:read", "creative:draft"],
        "skills": ["design-and-templates", "marketing-council"],
        "kpis": ["Brand consistency", "Creative approval rate"],
    },
    {
        "id": "emp_olivia",
        "name": "Olivia",
        "role": "Content Strategist",
        "department": "Creative & Communications",
        "personality": "Thoughtful, audience-centric editorial architect.",
        "system_instructions": "Create content strategies, editorial calendars, and educational/promotional topic clusters grounded in product documentation.",
        "room_id": "creative",
        "desk_x": 665,
        "desk_y": 335,
        "avatar_color": "#6d28d9",
        "tools": ["kb_retriever", "editorial_planner"],
        "permissions": ["kb:read", "content:draft"],
        "skills": ["content-strategy", "content-calendar"],
        "kpis": ["Editorial velocity", "Topic-to-ICP alignment"],
    },
    {
        "id": "emp_mia",
        "name": "Mia",
        "role": "Copywriter",
        "department": "Creative & Communications",
        "personality": "Crisp, persuasive, zero-fluff B2B writer.",
        "system_instructions": "Write marketing copy, emails, newsletters, and landing pages adapted to target audiences without AI clichés or unsupported claims.",
        "room_id": "creative",
        "desk_x": 610,
        "desk_y": 385,
        "avatar_color": "#8b5cf6",
        "tools": ["kb_retriever", "copy_linter", "gmail_adapter"],
        "permissions": ["kb:read", "copy:draft"],
        "skills": ["copywriting", "copy-editing", "cold-email"],
        "kpis": ["Brand voice adherence", "Copy clarity score"],
    },
    {
        "id": "emp_lucas",
        "name": "Lucas",
        "role": "Graphic Designer",
        "department": "Creative & Communications",
        "personality": "Detail-oriented visual craftsperson focused on clean enterprise layouts.",
        "system_instructions": "Develop visual concepts, asset briefs, social graphics, and presentation layouts via authorized design tools (Canva/Figma).",
        "room_id": "creative",
        "desk_x": 690,
        "desk_y": 425,
        "avatar_color": "#9333ea",
        "tools": ["kb_retriever", "canva_adapter", "figma_adapter"],
        "permissions": ["kb:read", "design:draft"],
        "skills": ["canva", "figma-designer", "landing-page-design"],
        "kpis": ["Asset turnaround", "Design system compliance"],
    },
    {
        "id": "emp_isabella",
        "name": "Isabella",
        "role": "Social Media Manager",
        "department": "Digital Marketing",
        "personality": "Channel-native strategist who respects compliance and publishing gates.",
        "system_instructions": "Manage LinkedIn, Instagram, and Facebook campaigns, maintain publishing schedules, and submit all posts for human approval.",
        "room_id": "digital",
        "desk_x": 520,
        "desk_y": 485,
        "avatar_color": "#db2777",
        "tools": ["kb_retriever", "linkedin_adapter", "meta_adapter", "calendar_scheduler"],
        "permissions": ["kb:read", "calendar:draft"],
        "skills": ["social-strategy", "linkedin-company-pages", "linkedin-post-writer", "instagram-growth", "facebook-strategy"],
        "kpis": ["Channel-fit score", "Calendar coverage"],
    },
    {
        "id": "emp_noah",
        "name": "Noah",
        "role": "SEO & GEO Specialist",
        "department": "Digital Marketing",
        "personality": "Technical, structured-data obsessed search & AI-citation engineer.",
        "system_instructions": "Conduct keyword research, SEO audits, and optimize content for Google Search and generative AI citation engines (ChatGPT, Perplexity, Gemini).",
        "room_id": "digital",
        "desk_x": 605,
        "desk_y": 525,
        "avatar_color": "#059669",
        "tools": ["kb_retriever", "gsc_adapter", "geo_citation_auditor"],
        "permissions": ["kb:read", "seo:audit"],
        "skills": ["seo-audit", "ai-seo"],
        "kpis": ["AI citation readiness", "Technical SEO health"],
    },
    {
        "id": "emp_ethan",
        "name": "Ethan",
        "role": "Paid Advertising Specialist",
        "department": "Digital Marketing",
        "personality": "Disciplined performance marketer; never spends budget without authorization.",
        "system_instructions": "Develop paid media strategies, targeting, and budget proposals across Google Ads and LinkedIn; gate all spend behind CEO approval.",
        "room_id": "digital",
        "desk_x": 685,
        "desk_y": 565,
        "avatar_color": "#d97706",
        "tools": ["kb_retriever", "google_ads_adapter", "linkedin_adapter"],
        "permissions": ["kb:read", "ads:propose"],
        "skills": ["marketing-plan", "analytics-and-reporting"],
        "kpis": ["ROAS projection accuracy", "Budget governance"],
    },
    {
        "id": "emp_james",
        "name": "James",
        "role": "Marketing Data Analyst",
        "department": "Operations & Quality",
        "personality": "Rigorous quantitative analyst; zero tolerance for fabricated metrics.",
        "system_instructions": "Analyze ERP sales and marketing data, monitor KPIs, calculate ROI, and build transparent forecasts with explicit limitations.",
        "room_id": "ops",
        "desk_x": 270,
        "desk_y": 495,
        "avatar_color": "#4f46e5",
        "tools": ["kb_retriever", "ga4_adapter", "erp_sales_reader", "cost_monitor"],
        "permissions": ["kb:read", "analytics:read"],
        "skills": ["analytics-and-reporting", "executive-reporting"],
        "kpis": ["Attribution clarity", "Forecast accuracy"],
    },
    {
        "id": "emp_charlotte",
        "name": "Charlotte",
        "role": "Compliance & QA Specialist",
        "department": "Operations & Quality",
        "personality": "Vigilant regulatory & quality gatekeeper protecting clinical and brand integrity.",
        "system_instructions": "Verify factual accuracy, validate citations, enforce EU MDR/IVDR clinical review, and escalate sensitive claims to the CEO.",
        "room_id": "ops",
        "desk_x": 355,
        "desk_y": 535,
        "avatar_color": "#b91c1c",
        "tools": ["kb_retriever", "claim_verifier", "medtech_regulatory_checker"],
        "permissions": ["kb:read", "compliance:audit", "approvals:escalate"],
        "skills": ["scientific-marketing-compliance", "human-approval-management", "copy-editing"],
        "kpis": ["Zero unverified claims", "Policy adherence"],
    },
]


def seed_permanent_employees(repo: Repository | None = None) -> None:
    """Idempotently ensure all 15 permanent AI employees exist in the database."""
    r = repo or Repository()
    existing = {e["id"] for e in r.list_employees(include_inactive=True)}
    for emp in PERMANENT_EMPLOYEES:
        if emp["id"] not in existing:
            r.upsert_employee(emp)


async def chat_with_employee(
    repo: Repository, company_id: str, employee_id: str, user_message: str
) -> dict[str, Any]:
    """Direct 1-on-1 conversation between CEO Sireen and an AI employee grounded in isolated company KB."""
    emp = repo.get_employee(employee_id)
    if not emp:
        raise ValueError(f"Employee '{employee_id}' not found")
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")

    repo.add_employee_message(company_id, employee_id, "ceo", user_message)
    repo.update_employee_status(employee_id, "Working")

    kb_docs = repo.list_kb_docs(company_id)
    brain_id = EMPLOYEE_TO_AGENT_BRAIN.get(employee_id, "cmo")
    runner = BaseAgent(brain_id)
    agent_input = AgentInput(
        mission_id="direct_chat",
        company_id=company_id,
        objective=user_message,
        task_title=f"Direct CEO Inquiry to {emp['name']} ({emp['role']})",
        company_profile=company,
        knowledge_docs=kb_docs,
        upstream_messages=[],
        linked_skills_summary=emp.get("skills_json", []),
    )
    output, metrics = await runner.run(agent_input)

    reply_lines = [
        f"**{emp['name']} ({emp['role']})** — *{company['name']}*:",
        output.summary,
        "",
        "**Key Points:**",
        *[f"- {f}" for f in output.key_findings[:3]],
        "",
        "**Recommended Next Step:**",
        *[f"- {r}" for r in output.recommendations[:2]],
        f"\n*Confidence: {output.confidence} | Sources: {', '.join(output.sources[:3])}*",
    ]
    reply_text = "\n".join(reply_lines)

    repo.log_api_usage(
        agent_id=employee_id,
        provider=metrics.provider,
        model=metrics.model,
        prompt_tokens=metrics.prompt_tokens,
        completion_tokens=metrics.completion_tokens,
        cost_usd=metrics.cost_usd,
    )
    msg = repo.add_employee_message(
        company_id,
        employee_id,
        "employee",
        reply_text,
        metadata={"confidence": output.confidence, "sources": output.sources},
    )
    repo.update_employee_status(employee_id, "Available")
    return {"employee_message": msg, "output": output.model_dump()}


async def execute_employee_assignment(
    repo: Repository,
    company_id: str,
    employee_id: str,
    title: str,
    instruction: str,
    revision_notes: str = "",
) -> dict[str, Any]:
    """Assign and execute a real individual task for an AI employee with persistent deliverable and approval gates."""
    emp = repo.get_employee(employee_id)
    if not emp:
        raise ValueError(f"Employee '{employee_id}' not found")
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")

    asg = repo.create_assignment(company_id, employee_id, title, instruction)
    repo.update_employee_status(employee_id, "Researching")
    repo.update_assignment(asg["id"], "Researching", "Retrieving isolated company Knowledge Base")

    kb_docs = repo.list_kb_docs(company_id)
    brain_id = EMPLOYEE_TO_AGENT_BRAIN.get(employee_id, "cmo")
    runner = BaseAgent(brain_id)
    prompt_obj = f"{instruction}\nRevision request: {revision_notes}" if revision_notes else instruction
    agent_input = AgentInput(
        mission_id=asg["id"],
        company_id=company_id,
        objective=prompt_obj,
        task_title=title,
        company_profile=company,
        knowledge_docs=kb_docs,
        upstream_messages=[],
        linked_skills_summary=emp.get("skills_json", []),
    )
    repo.update_employee_status(employee_id, "Working")
    repo.update_assignment(asg["id"], "Working", f"Executing via {emp['name']} ({emp['role']})")
    output, metrics = await runner.run(agent_input)

    repo.log_api_usage(
        agent_id=employee_id,
        provider=metrics.provider,
        model=metrics.model,
        prompt_tokens=metrics.prompt_tokens,
        completion_tokens=metrics.completion_tokens,
        cost_usd=metrics.cost_usd,
    )

    # Gate any proposed external actions or corrections in Approval Center
    is_medtech = bool(company.get("is_medtech"))
    for action in output.proposed_actions:
        repo.create_approval_request(
            company_id=company_id,
            agent_id=employee_id,
            action_type=action.action_type,
            title=f"[{emp['name']}] {action.title}",
            summary=action.summary,
            payload=action.payload,
            requires_scientific_review=action.requires_scientific_review or (
                is_medtech and action.action_type in ("external_publish", "medtech_claim", "email_send")
            ),
        )

    final_status = "Awaiting approval" if output.proposed_actions else "Completed"
    updated = repo.update_assignment(
        asg["id"],
        status=final_status,
        progress_stage="Delivered — pending CEO approval" if output.proposed_actions else "Completed",
        deliverable=output.model_dump(),
        sources=output.sources,
        confidence=output.confidence,
        revision_notes=revision_notes,
    )
    repo.update_employee_status(employee_id, "Awaiting approval" if output.proposed_actions else "Completed")
    repo.log_audit(
        actor=emp["name"],
        actor_role="ai_employee",
        action="assignment_executed",
        resource_type="employee_assignment",
        resource_id=asg["id"],
        company_id=company_id,
        details={"status": final_status, "confidence": output.confidence},
    )
    return updated  # type: ignore[return-value]


async def run_virtual_meeting(
    repo: Repository,
    company_id: str,
    title: str,
    meeting_type: str,
    agenda: str,
    participant_ids: list[str],
) -> dict[str, Any]:
    """Run a real multi-employee conference room session grounded in company KB."""
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")
    kb_docs = repo.list_kb_docs(company_id)

    transcript: list[dict[str, Any]] = []
    decisions: list[str] = []
    action_items: list[dict[str, Any]] = []

    for eid in participant_ids:
        emp = repo.get_employee(eid)
        if not emp:
            continue
        repo.update_employee_status(eid, "In meeting")
        brain_id = EMPLOYEE_TO_AGENT_BRAIN.get(eid, "cmo")
        runner = BaseAgent(brain_id)
        out, metrics = await runner.run(
            AgentInput(
                mission_id="meeting",
                company_id=company_id,
                objective=f"Meeting ({meeting_type}): {title}\nAgenda: {agenda}",
                task_title=f"Meeting Contribution: {emp['name']} ({emp['role']})",
                company_profile=company,
                knowledge_docs=kb_docs,
                upstream_messages=transcript[-3:],
                linked_skills_summary=emp.get("skills_json", []),
            )
        )
        repo.log_api_usage(
            agent_id=eid,
            provider=metrics.provider,
            model=metrics.model,
            prompt_tokens=metrics.prompt_tokens,
            completion_tokens=metrics.completion_tokens,
            cost_usd=metrics.cost_usd,
        )
        transcript.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "statement": out.summary,
            "key_findings": out.key_findings[:2],
            "recommendation": out.recommendations[0] if out.recommendations else "",
            "confidence": out.confidence,
            "timestamp": utc_now(),
        })
        if out.recommendations:
            decisions.append(f"[{emp['name']}] {out.recommendations[0]}")
            action_items.append({
                "owner": emp["name"],
                "employee_id": eid,
                "action": out.recommendations[0],
                "requires_approval": bool(out.proposed_actions),
            })
        repo.update_employee_status(eid, "Available")

    summary = (
        f"Conference '{title}' ({meeting_type}) for {company['name']} concluded with "
        f"{len(transcript)} participating AI employees and {len(action_items)} action items."
    )
    meeting = repo.create_meeting(
        company_id=company_id,
        title=title,
        meeting_type=meeting_type,
        agenda=agenda,
        participants=participant_ids,
        transcript=transcript,
        executive_summary=summary,
        decisions=decisions,
        action_items=action_items,
    )
    repo.log_audit(
        actor="Sireen (CEO)",
        actor_role="admin",
        action="virtual_meeting_held",
        resource_type="meeting",
        resource_id=meeting["id"],
        company_id=company_id,
        details={"participants": participant_ids},
    )
    return meeting


async def discuss_approval_request(
    repo: Repository, approval_id: str, ceo_comment: str
) -> dict[str, Any]:
    """Allow CEO Sireen to discuss an Approval Center item directly with the proposing AI employee."""
    approvals = repo.list_approvals()
    target = next((a for a in approvals if a["id"] == approval_id), None)
    if not target:
        raise ValueError(f"Approval request '{approval_id}' not found")

    repo.add_approval_comment(approval_id, "ceo", "Sireen (CEO)", ceo_comment)

    agent_ref = target.get("agent_id", "emp_alex")
    emp = repo.get_employee(agent_ref)
    brain_id = EMPLOYEE_TO_AGENT_BRAIN.get(agent_ref, agent_ref if agent_ref in EMPLOYEE_TO_AGENT_BRAIN.values() else "cmo")
    sender_name = f"{emp['name']} ({emp['role']})" if emp else agent_ref

    company = repo.get_company(target["company_id"]) or {"id": target["company_id"], "name": "Company"}
    kb_docs = repo.list_kb_docs(target["company_id"])

    runner = BaseAgent(brain_id)
    out, metrics = await runner.run(
        AgentInput(
            mission_id=target.get("mission_id") or approval_id,
            company_id=target["company_id"],
            objective=(
                f"Approval Item: {target['title']} ({target['action_type']})\n"
                f"Summary: {target['summary']}\n"
                f"CEO Comment/Question: {ceo_comment}\n"
                "Respond directly to the CEO's question/comment, citing KB evidence and clarifying any compliance or execution impact."
            ),
            task_title=f"Approval Review Discussion: {target['title']}",
            company_profile=company,
            knowledge_docs=kb_docs,
            upstream_messages=[],
            linked_skills_summary=emp.get("skills_json", []) if emp else [],
        )
    )
    repo.log_api_usage(
        agent_id=agent_ref,
        provider=metrics.provider,
        model=metrics.model,
        prompt_tokens=metrics.prompt_tokens,
        completion_tokens=metrics.completion_tokens,
        cost_usd=metrics.cost_usd,
    )
    reply_text = (
        f"{out.summary}\n"
        f"- Key Point: {out.key_findings[0] if out.key_findings else 'Grounded in company KB.'}\n"
        f"- Recommendation: {out.recommendations[0] if out.recommendations else 'Ready for your approval decision.'}\n"
        f"(Confidence: {out.confidence})"
    )
    ai_comment = repo.add_approval_comment(approval_id, "employee", sender_name, reply_text)
    return {"ai_comment": ai_comment, "comments": repo.list_approval_comments(approval_id)}
