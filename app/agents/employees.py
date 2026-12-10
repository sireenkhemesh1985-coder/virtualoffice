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
    "emp_layla": "social_media",
    "emp_noah": "seo_geo",
    "emp_ethan": "performance_analytics",
    "emp_james": "performance_analytics",
    "emp_charlotte": "compliance_qa",
    "emp_cengizhan": "compliance_qa",
}

PERMANENT_EMPLOYEES: list[dict[str, Any]] = [
    {
        "id": "emp_alex",
        "name": "Sireen",
        "role": "Head Manager & Chief Marketing Officer",
        "department": "Executive Management",
        "personality": "Strategic, decisive, ROI-focused head manager leading all 5 departments.",
        "system_instructions": "Top-level Head Manager: set strategic direction, coordinate all 5 departments, lead executive huddles, resolve conflicts, and hold final approval authority.",
        "room_id": "exec",
        "desk_x": 455,
        "desk_y": 145,
        "avatar_color": "#1d4ed8",
        "tools": ["kb_retriever", "dag_planner", "conflict_detector", "approval_router"],
        "permissions": ["orchestrate:all", "missions:synthesize", "budgets:propose"],
        "skills": [
            "marketing-plan", "marketing-council", "multi-agent-orchestration",
            "executive-reporting", "start-here", "positioning-angles", "ab-testing",
            "agents", "realtime", "speech-engine",
        ],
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
        "skills": ["customer-research", "international-market-entry", "audience-research", "keyword-research"],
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
        "skills": ["competitor-profiling", "competitor-intelligence", "competitive-intel", "reverse-engineer-marketing"],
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
        "skills": ["international-market-entry", "distributor-qualification", "sales-enablement", "find-local-clients", "pitch-the-fix", "speed-to-lead"],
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
        "skills": ["prospecting", "revops", "lead-magnet", "email-sequences", "find-local-clients", "speed-to-lead"],
        "kpis": ["ICP fit accuracy", "MQL-to-SQL readiness"],
    },
    {
        "id": "emp_sophia",
        "name": "Sercan",
        "role": "Creative Director & Visual Designer",
        "department": "Creative & Communications",
        "personality": "Refined, brand-protective design leader with enterprise MedTech sensibility.",
        "system_instructions": "Define brand positioning, campaign concepts, visual assets, and presentation/social layouts via Canva & Figma while enforcing ZEUS Bioscience visual identity standards.",
        "room_id": "creative",
        "desk_x": 585,
        "desk_y": 295,
        "avatar_color": "#7c3aed",
        "tools": ["kb_retriever", "canva_adapter", "figma_adapter", "brief_builder"],
        "permissions": ["kb:read", "creative:draft", "design:draft"],
        "skills": [
            "design-and-templates", "canva", "figma-designer", "marketing-council",
            "creative", "creative-strategist", "product-photography", "brand-asset",
            "marketing-design", "brandkit", "brand-voice", "positioning-angles",
            "landing-page-design", "landing-page", "first-screen-check",
            "sound-effects", "music", "voice-isolator", "dubbing",
        ],
        "kpis": ["Brand consistency", "Creative & visual turnaround"],
    },
    {
        "id": "emp_olivia",
        "name": "Zeynep",
        "role": "Content Strategist & Copywriter",
        "department": "Creative & Communications",
        "personality": "Thoughtful, crisp, audience-centric editorial architect and zero-fluff B2B writer.",
        "system_instructions": "Create content strategies, editorial calendars, marketing copy, emails, newsletters, and landing pages grounded in ZEUS product documentation without unsupported claims.",
        "room_id": "creative",
        "desk_x": 665,
        "desk_y": 335,
        "avatar_color": "#6d28d9",
        "tools": ["kb_retriever", "editorial_planner", "copy_linter", "gmail_adapter"],
        "permissions": ["kb:read", "content:draft", "copy:draft"],
        "skills": [
            "content-strategy", "content-calendar", "copywriting", "copy-editing",
            "cold-email", "content-atomizer", "long-form-article", "newsletter",
            "brand-voice", "direct-response-copy", "email-sequences",
            "text-to-speech", "dubbing", "speech-to-text",
        ],
        "kpis": ["Editorial velocity", "Topic-to-ICP alignment", "Brand voice adherence"],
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
        "skills": [
            "social-strategy", "social", "linkedin-company-pages", "linkedin-post-writer",
            "instagram-growth", "facebook-strategy", "social-content",
            "content-atomizer", "dubbing", "text-to-speech", "music",
        ],
        "kpis": ["Channel-fit score", "Calendar coverage"],
    },
    {
        "id": "emp_layla",
        "name": "Layla",
        "role": "Social Media Growth & Video Expert",
        "department": "Digital Marketing",
        "personality": "Sharp, data-driven social growth architect and IVF MedTech video strategist who turns complex devices into 3-second-hook Reels, Shorts, and LinkedIn thought-leadership.",
        "system_instructions": "Auto-detect ZEUS Bioscience social media accounts from zeusbioscience.com, diagnose growth bottlenecks across YouTube, Instagram, Facebook, and LinkedIn, and create EU MDR-compliant video scripts and post plans for every ZEUS device (ZPS 26, BioPSafe, Mismatch Blocker, Smart Cryo-Tools, Time-Lapse).",
        "room_id": "digital",
        "desk_x": 565,
        "desk_y": 555,
        "avatar_color": "#ec4899",
        "tools": ["kb_retriever", "social_account_detector", "youtube_audit", "video_script_generator", "calendar_scheduler"],
        "permissions": ["kb:read", "calendar:draft"],
        "skills": [
            "social-strategy", "instagram-growth", "facebook-strategy",
            "linkedin-company-pages", "linkedin-post-writer", "content-calendar",
            "scientific-marketing-compliance", "social-content", "creative", "video",
            "remotion-best-practices", "remotion-create", "remotion-captions",
            "remotion-interactivity", "remotion-markup", "remotion-render",
            "text-to-speech", "dubbing", "sound-effects", "music",
            "voice-changer", "voice-isolator", "speech-to-text",
        ],
        "kpis": ["Follower & watch-time growth", "Device video/post output", "Zero MDR claim violations"],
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
        "skills": ["seo-audit", "ai-seo", "ai-search", "seo-content", "site-audit", "keyword-research", "local-seo-plan", "programmatic-seo", "service-area-pages", "google-business-profile", "first-screen-check", "schema", "retrieving-developer-knowledge"],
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
        "skills": ["marketing-plan", "analytics-and-reporting", "paid-ads", "meta-ads", "google-ads-tracking", "ads-incrementality-check", "ad-creative", "ab-testing"],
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
        "skills": ["analytics-and-reporting", "executive-reporting", "performance-review", "ads-incrementality-check", "reviews"],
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
        "skills": ["scientific-marketing-compliance", "human-approval-management", "copy-editing", "reviews"],
        "kpis": ["Zero unverified claims", "Policy adherence"],
    },
    {
        "id": "emp_cengizhan",
        "name": "Cengizhan",
        "role": "Engineering Manager",
        "department": "Operations & Quality",
        "personality": "Pragmatic, precision-focused MedTech engineering leader who bridges R&D hardware/software specs with field clinic needs.",
        "system_instructions": "Lead R&D engineering, technical specifications, device reliability, EU MDR Class IIa technical documentation, and clinic installation/support planning for ZPS 26, BioPSafe, Mismatch Blocker, Smart Cryo-Tools, and Time-Lapse Systems.",
        "room_id": "ops",
        "desk_x": 430,
        "desk_y": 535,
        "avatar_color": "#0284c7",
        "tools": ["kb_retriever", "technical_dossier_builder", "mdr_spec_checker", "installation_planner"],
        "permissions": ["kb:read", "compliance:audit"],
        "skills": ["scientific-marketing-compliance", "executive-reporting", "employee-task-delegation"],
        "kpis": ["Technical spec accuracy", "Device installation readiness", "R&D-to-Marketing alignment"],
    },
]


def seed_permanent_employees(repo: Repository | None = None) -> None:
    """Idempotently ensure all permanent AI employees and their linked skills are synced in the database."""
    r = repo or Repository()
    for emp in PERMANENT_EMPLOYEES:
        r.upsert_employee(emp)
    # Deactivate retired Creative Studio duplicate seats so only Sercan & Zeynep occupy Creative Studio
    from app.db.database import db_session

    with db_session(r.db_path) as conn:
        conn.execute("UPDATE employees SET is_active = 0 WHERE id IN ('emp_mia', 'emp_lucas')")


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

    from app.config import settings

    if settings.llm_provider != "none":
        runner = BaseAgent(brain_id)
        out, metrics = await runner.run(
            AgentInput(
                mission_id=target.get("mission_id") or approval_id,
                company_id=target["company_id"],
                objective=(
                    f"Approval Item: {target['title']} ({target['action_type']})\n"
                    f"Summary: {target['summary']}\n"
                    f"Payload: {target.get('payload_json')}\n"
                    f"CEO Comment/Question: {ceo_comment}\n"
                    "Answer the CEO's specific question directly and concisely using company KB evidence."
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
        reply_text = f"{out.summary}\n" + "\n".join(f"- {f}" for f in out.key_findings[:3])
    else:
        reply_text = _build_direct_approval_answer(target, ceo_comment, company, kb_docs)

    ai_comment = repo.add_approval_comment(approval_id, "employee", sender_name, reply_text)
    return {"ai_comment": ai_comment, "comments": repo.list_approval_comments(approval_id)}


def _build_direct_approval_answer(
    target: dict[str, Any], ceo_comment: str, company: dict[str, Any], kb_docs: list[dict[str, Any]]
) -> str:
    """Answer CEO Sireen's specific Approval Center question directly using company KB."""
    q = ceo_comment.lower()
    atype = target.get("action_type", "")
    cname = company.get("name", "ZEUS Bioscience")

    if atype == "ad_spend" or any(w in q for w in ("budget", "high", "reasonable", "alternative", "cost", "cheap", "bütçe")):
        return (
            f"Understood, Sireen. Here are 3 reasonable budget alternatives for {cname}:\n"
            "1) Lean Organic & Audit Fix ($0–$500/mo): Zero ad spend; fix YouTube 49-min chapters/descriptions, update LinkedIn tagline to 'CE-Certified Electrical AOA & IVF Lab Biosafety', and launch the 6–8 slide PDF Carousel + 'PROTOCOL' DM loop.\n"
            "2) Micro-Pilot ($900–$1,000/mo): Focused LinkedIn B2B Sponsored Content ($700) + YouTube retargeting ($250) strictly for weak-market recovery in UAE ($110 ERP) and UK ($1,440 ERP) + KSA.\n"
            "3) Standard Pilot ($2,500/mo): Multi-country GCC + Turkey/Algeria campaign.\n"
            "If you prefer Option 1 ($0–$500) or Option 2 ($1,000), reply with your preferred cap or Reject this $2,500 request and I will stage the lower tier."
        )

    if atype == "external_publish" or any(w in q for w in ("post", "written", "strategy", "kind", "content", "info", "içerik")):
        return (
            f"Here are the exact post details and strategy for {cname}:\n"
            "- Format: 6–8 slide LinkedIn Document Carousel (plus companion YouTube Short).\n"
            "- Topic & Draft Copy: 'Addressing Total Fertilization Failure (TFF) with Electrical Assisted Oocyte Activation (AOA) — how ZEUS Pulse Stimulator (ZPS 26) & 1-Year Shelf-Life Lyophilized Electroliquid Powder support clinical embryology workflows under EU MDR 2017/745 Class IIa.'\n"
            "- Strategy: Comment 'PROTOCOL' CTA to trigger B2B embryologist/distributor DM follow-up, plus executive Golden Hour engagement within 60 minutes.\n"
            "- Compliance Note: Replaces 'Piezo' with 'Electrical AOA' and avoids unverified superiority claims."
        )

    if atype == "medtech_claim" or any(w in q for w in ("required", "detail", "compliance", "mdr", "ivdr", "evidence", "rule")):
        return (
            f"Here is the exact EU MDR 2017/745 Class IIa checklist required for {cname} before external release:\n"
            "1) Intended-Use & Dossier Citation: Every clinical TFF/AOA claim must cite `ZEUS-DOSSIER-EVID-2026-4MKT` and the official CE Class IIa intended-use statement.\n"
            "2) Biological QC Standard: Mouse Embryo Assay (MEA) >= 80% blastocyst development at 96 hours must be documented for consumable claims.\n"
            "3) Prohibited Claims: No off-label AOA claims, no head-to-head superiority claims without RCTs, and no unapproved patient testimonials.\n"
            "4) Sovereign Separation: Keep Jordan (JFDA) and Iraq (KIMADIA) regulatory materials strictly separate under Sirius Pharm."
        )

    if atype == "crm_mutation" or any(w in q for w in ("lead", "crm", "icp", "score", "distributor")):
        return (
            f"Here is what this CRM update applies for {cname}:\n"
            "- Adds ICP-scored target profiles (Fit >= 70 + Intent >= 30) for weak-market recovery (UAE, Kazakhstan, Azerbaijan consumable-to-hardware upsell, UK) and Algeria (32 IVF clinics).\n"
            "- Protects existing exclusive distributors (Sirius Pharm JO/IQ, ITL Qatar, AMS KSA) from territory conflicts."
        )

    kb_titles = ", ".join(d["title"] for d in kb_docs[:3])
    return (
        f"Direct response regarding '{target['title']}':\n"
        f"- Grounded in {len(kb_docs)} {cname} KB document(s) ({kb_titles}).\n"
        f"- Action remains paused in PENDING state and will only execute after you click 'Approve & Apply'."
    )


async def run_office_collaboration(
    repo: Repository,
    company_id: str,
    topic: str = "Cross-Department Growth, Weak-Market Recovery & Social Strategy Huddle",
) -> dict[str, Any]:
    """Run a natural multi-employee office huddle where specialists discuss and build on each other's ideas."""
    huddle_ids = ["emp_daniel", "emp_victoria", "emp_adrian", "emp_isabella", "emp_charlotte", "emp_alex"]
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")
    kb_docs = repo.list_kb_docs(company_id)

    transcript: list[dict[str, Any]] = []
    decisions: list[str] = []
    action_items: list[dict[str, Any]] = []

    for eid in huddle_ids:
        emp = repo.get_employee(eid)
        if not emp:
            continue
        repo.update_employee_status(eid, "Collaborating")
        brain_id = EMPLOYEE_TO_AGENT_BRAIN.get(eid, "cmo")
        runner = BaseAgent(brain_id)
        prior_context = [
            {"from_employee": t["name"], "role": t["role"], "point": t["statement"]}
            for t in transcript[-2:]
        ]
        out, metrics = await runner.run(
            AgentInput(
                mission_id="office_huddle",
                company_id=company_id,
                objective=(
                    f"Office Huddle Topic: {topic}\n"
                    f"Respond naturally to your colleagues ({', '.join(t['name'] for t in transcript[-2:]) or 'team kickoff'}) "
                    "and propose concrete ideas from your domain."
                ),
                task_title=f"Office Huddle: {emp['name']} ({emp['role']})",
                company_profile=company,
                knowledge_docs=kb_docs,
                upstream_messages=prior_context,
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
        prev_ref = f"Building on {transcript[-1]['name']}'s input: " if transcript else ""
        rec = out.recommendations[0] if out.recommendations else out.summary
        statement = f"{prev_ref}{out.key_findings[0] if out.key_findings else out.summary} — Proposal: {rec}"
        transcript.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "statement": statement,
            "confidence": out.confidence,
            "timestamp": utc_now(),
        })
        if out.recommendations:
            decisions.append(f"[{emp['name']}] {out.recommendations[0]}")
            action_items.append({"owner": emp["name"], "employee_id": eid, "action": out.recommendations[0]})
        repo.update_employee_status(eid, "Available")

    summary = f"Office Strategy Huddle '{topic}' concluded by Head Manager Sireen with {len(transcript)} collaborating employees."
    meeting = repo.create_meeting(
        company_id=company_id,
        title=f"Office Huddle: {topic}",
        meeting_type="Office Collaboration",
        agenda=topic,
        participants=huddle_ids,
        transcript=transcript,
        executive_summary=summary,
        decisions=decisions,
        action_items=action_items,
    )
    return meeting
