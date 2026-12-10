"""FastAPI REST endpoints with RBAC enforcement and persistent governance."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.agents.employees import (
    chat_with_employee,
    discuss_approval_request,
    execute_employee_assignment,
    run_office_collaboration,
    run_virtual_meeting,
    seed_permanent_employees,
)
from app.agents.registry import AGENT_DEFINITIONS
from app.config import RBAC_ROLES, settings
from app.db.repository import Repository, new_id
from app.db.zeus_loader import get_zeus_market_portfolio, get_zeus_sales_analytics
from app.integrations.adapters import get_all_integration_statuses
from app.orchestrator.engine import OrchestratorEngine

router = APIRouter(prefix="/api")
repo = Repository()


# --- RBAC Dependency ---
def require_permission(permission: str):
    def _checker(
        x_user_role: str = Header(default="admin"),
        x_user_id: str = Header(default="director@enterprise.local"),
    ) -> tuple[str, str]:
        role = x_user_role.lower()
        allowed = RBAC_ROLES.get(role, set())
        if permission not in allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{role}' lacks required permission '{permission}'.",
            )
        return x_user_id, role

    return _checker


# --- Request Models ---
class CompanyCreate(BaseModel):
    name: str
    industry: str
    is_medtech: bool = False
    website: str = ""
    primary_markets: list[str] = Field(default_factory=list)
    objectives: list[str] = Field(default_factory=list)
    brand_voice: dict[str, Any] = Field(default_factory=dict)


class KBDocCreate(BaseModel):
    category: str
    title: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class MissionCreate(BaseModel):
    company_id: str
    title: str
    objective: str
    selected_agents: list[str] | None = None


class ApprovalDecision(BaseModel):
    decision: str  # approved | rejected
    review_notes: str = ""


class ApprovalDiscussRequest(BaseModel):
    message: str


class LeadCreate(BaseModel):
    company_id: str
    account_name: str
    contact_name: str = ""
    contact_role: str = ""
    region: str = ""
    stage: str = "lead"
    fit_score: int = 70
    intent_score: int = 30
    source: str = "manual"
    notes: str = ""


class EmployeeCreate(BaseModel):
    name: str
    role: str
    department: str
    personality: str = "Professional, analytical specialist."
    system_instructions: str = ""
    model_name: str = "gemini-2.5-flash"
    room_id: str = "ops"


class EmployeeUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    model_name: str | None = None
    personality: str | None = None
    system_instructions: str | None = None
    is_active: bool | None = None


class EmployeeChatRequest(BaseModel):
    company_id: str
    message: str


class EmployeeAssignRequest(BaseModel):
    company_id: str
    title: str
    instruction: str
    revision_notes: str = ""


class AssignmentActionRequest(BaseModel):
    action: str  # pause | cancel | revise
    revision_notes: str = ""


class MeetingCreateRequest(BaseModel):
    company_id: str
    title: str
    meeting_type: str
    agenda: str
    participant_ids: list[str]


# --- System & Overview ---
@router.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "execution_mode": settings.execution_mode,
        "llm_provider": settings.llm_provider,
        "agents_registered": len(AGENT_DEFINITIONS),
    }


@router.get("/dashboard/global")
def get_global_dashboard(actor=Depends(require_permission("missions:read"))) -> dict[str, Any]:
    companies = repo.list_companies()
    all_missions = repo.list_missions(limit=50)
    all_approvals = repo.list_approvals(status="pending")
    all_conflicts = repo.list_conflicts()
    usage = repo.get_usage_summary()
    integrations = get_all_integration_statuses()

    company_summaries = []
    total_leads = 0
    total_campaigns = 0
    for c in companies:
        cid = c["id"]
        c_missions = [m for m in all_missions if m["company_id"] == cid]
        c_approvals = [a for a in all_approvals if a["company_id"] == cid]
        c_leads = repo.list_leads(cid)
        c_campaigns = repo.list_campaigns(cid)
        total_leads += len(c_leads)
        total_campaigns += len(c_campaigns)
        company_summaries.append({
            "id": cid,
            "name": c["name"],
            "industry": c["industry"],
            "is_medtech": bool(c["is_medtech"]),
            "missions": len(c_missions),
            "pending_approvals": len(c_approvals),
            "leads": len(c_leads),
            "campaigns": len(c_campaigns),
        })

    return {
        "execution_mode": settings.execution_mode,
        "metrics": {
            "total_workspaces": len(companies),
            "total_missions": len(all_missions),
            "pending_approvals": len(all_approvals),
            "pipeline_leads": total_leads,
            "active_or_staged_campaigns": total_campaigns,
            "connected_integrations": sum(1 for i in integrations if i["status"] == "connected"),
            "total_integrations": len(integrations),
            "total_api_cost_usd": usage["total_cost_usd"],
            "total_tokens": usage["prompt_tokens"] + usage["completion_tokens"],
        },
        "companies": company_summaries,
        "recent_missions": all_missions[:8],
        "pending_approvals": all_approvals[:8],
        "recent_conflicts": all_conflicts[:6],
        "zeus_sales": get_zeus_sales_analytics(),
        "market_portfolio": get_zeus_market_portfolio(),
    }


@router.get("/zeus/sales-analytics")
def zeus_sales_analytics(actor=Depends(require_permission("missions:read"))) -> dict[str, Any]:
    return get_zeus_sales_analytics()


@router.get("/dashboard/{company_id}")
def get_dashboard(company_id: str, actor=Depends(require_permission("missions:read"))) -> dict[str, Any]:
    company = repo.get_company(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    missions = repo.list_missions(company_id=company_id)
    approvals = repo.list_approvals(company_id=company_id, status="pending")
    campaigns = repo.list_campaigns(company_id=company_id)
    leads = repo.list_leads(company_id=company_id)
    conflicts = repo.list_conflicts()
    usage = repo.get_usage_summary()
    integrations = get_all_integration_statuses()
    return {
        "company": company,
        "execution_mode": settings.execution_mode,
        "metrics": {
            "total_missions": len(missions),
            "pending_approvals": len(approvals),
            "active_or_staged_campaigns": len(campaigns),
            "pipeline_leads": len(leads),
            "connected_integrations": sum(1 for i in integrations if i["status"] == "connected"),
            "total_integrations": len(integrations),
            "total_api_cost_usd": usage["total_cost_usd"],
            "total_tokens": usage["prompt_tokens"] + usage["completion_tokens"],
        },
        "recent_missions": missions[:5],
        "pending_approvals": approvals[:5],
        "recent_conflicts": conflicts[:5],
        "market_portfolio": get_zeus_market_portfolio() if company_id == "comp_zeus" else [],
    }


# --- Companies & Knowledge Base ---
@router.get("/companies")
def list_companies(actor=Depends(require_permission("kb:read"))) -> list[dict[str, Any]]:
    return repo.list_companies()


@router.post("/companies")
def create_company(body: CompanyCreate, actor=Depends(require_permission("kb:write"))) -> dict[str, Any]:
    user_id, role = actor
    comp = repo.create_company(**body.model_dump())
    repo.log_audit(user_id, role, "company_created", "company", comp["id"], company_id=comp["id"])
    return comp


@router.get("/companies/{company_id}/kb")
def list_kb(company_id: str, category: str | None = None, actor=Depends(require_permission("kb:read"))) -> list[dict[str, Any]]:
    return repo.list_kb_docs(company_id, category=category)


@router.post("/companies/{company_id}/kb")
def create_kb_doc(company_id: str, body: KBDocCreate, actor=Depends(require_permission("kb:write"))) -> dict[str, Any]:
    user_id, role = actor
    doc = repo.upsert_kb_doc(company_id=company_id, **body.model_dump())
    repo.log_audit(user_id, role, "kb_doc_upserted", "knowledge_document", doc["id"], company_id=company_id)
    return doc


# --- Agents & Skills ---
@router.get("/virtual-office")
def get_virtual_office(company_id: str | None = None, actor=Depends(require_permission("missions:read"))) -> dict[str, Any]:
    target_cid = None if (not company_id or company_id == "global") else company_id
    missions = repo.list_missions(company_id=target_cid, limit=1)
    latest_mission = missions[0] if missions else None
    mission_tasks = repo.list_tasks(mission_id=latest_mission["id"]) if latest_mission else []
    mission_messages = repo.list_agent_messages(latest_mission["id"]) if latest_mission else []
    pending_approvals = repo.list_approvals(company_id=target_cid, status="pending")

    task_by_agent = {t["agent_id"]: t for t in mission_tasks}
    approvals_by_agent: dict[str, int] = {}
    for a in pending_approvals:
        approvals_by_agent[a["agent_id"]] = approvals_by_agent.get(a["agent_id"], 0) + 1

    departments = [
        ("Executive & Governance", ["cmo", "compliance_qa"]),
        ("Research & Intelligence", ["market_intel", "competitor_intel", "seo_geo", "performance_analytics"]),
        ("Strategy & Creative Studio", ["biz_dev", "content_strategy", "creative_director"]),
        ("Pipeline & Channel Ops", ["lead_gen", "social_media", "crm_sales"]),
    ]

    pods = []
    for dept_name, agent_ids in departments:
        members = []
        for aid in agent_ids:
            defn = AGENT_DEFINITIONS[aid]
            t = task_by_agent.get(aid)
            members.append({
                "id": aid,
                "name": defn.name,
                "title": defn.title,
                "wave": defn.wave,
                "status": t["status"] if t else "standby",
                "last_task": t["output_json"].get("summary") if (t and isinstance(t.get("output_json"), dict)) else "Awaiting mission assignment",
                "confidence": t.get("confidence") if t else None,
                "pending_approvals": approvals_by_agent.get(aid, 0),
                "tools": defn.tools,
            })
        pods.append({"department": dept_name, "members": members})

    return {
        "latest_mission": latest_mission,
        "departments": pods,
        "messages": mission_messages,
        "total_active_tasks": len(mission_tasks),
    }


@router.get("/agents")
def list_agents(actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    result = []
    for aid, defn in AGENT_DEFINITIONS.items():
        skill_path = Path(defn.skill_md_path)
        skill_md = skill_path.read_text(encoding="utf-8") if skill_path.exists() else ""
        history = repo.list_tasks(agent_id=aid)
        result.append({**defn.model_dump(), "skill_md": skill_md, "recent_task_count": len(history)})
    return result


# --- Missions & Orchestration ---
@router.get("/missions")
def list_missions(company_id: str | None = None, actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    return repo.list_missions(company_id=company_id)


@router.post("/missions")
async def run_mission(body: MissionCreate, actor=Depends(require_permission("missions:create"))) -> dict[str, Any]:
    user_id, role = actor
    engine = OrchestratorEngine(repo=repo)
    try:
        mission = await engine.execute_mission(
            company_id=body.company_id,
            title=body.title,
            objective=body.objective,
            created_by=user_id,
            actor_role=role,
            selected_agents=body.selected_agents,
        )
        return mission
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/missions/{mission_id}")
def get_mission_detail(mission_id: str, actor=Depends(require_permission("missions:read"))) -> dict[str, Any]:
    mission = repo.get_mission(mission_id)
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    return {
        "mission": mission,
        "tasks": repo.list_tasks(mission_id=mission_id),
        "messages": repo.list_agent_messages(mission_id=mission_id),
        "conflicts": repo.list_conflicts(mission_id=mission_id),
    }


# --- Approval Center ---
@router.get("/approvals")
def list_approvals(
    company_id: str | None = None, status: str | None = None, actor=Depends(require_permission("approvals:read"))
) -> list[dict[str, Any]]:
    return repo.list_approvals(company_id=company_id, status=status)


@router.post("/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: str, body: ApprovalDecision, actor=Depends(require_permission("approvals:decide"))
) -> dict[str, Any]:
    user_id, role = actor
    try:
        updated = repo.decide_approval(
            approval_id=approval_id,
            decision=body.decision,
            reviewed_by=user_id,
            review_notes=body.review_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail="Approval request not found")

    repo.log_audit(
        actor=user_id,
        actor_role=role,
        action=f"approval_{body.decision}",
        resource_type="approval_request",
        resource_id=approval_id,
        company_id=updated.get("company_id"),
        details={"action_type": updated.get("action_type"), "notes": body.review_notes},
    )
    return updated


@router.get("/approvals/{approval_id}/comments")
def list_approval_comments(approval_id: str, actor=Depends(require_permission("approvals:read"))) -> list[dict[str, Any]]:
    return repo.list_approval_comments(approval_id)


@router.post("/approvals/{approval_id}/discuss")
async def discuss_approval(
    approval_id: str, body: ApprovalDiscussRequest, actor=Depends(require_permission("approvals:read"))
) -> dict[str, Any]:
    try:
        return await discuss_approval_request(repo, approval_id, body.message)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --- Campaigns, Calendar & CRM Leads ---
@router.get("/companies/{company_id}/campaigns")
def list_campaigns(company_id: str, actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    return repo.list_campaigns(company_id)


@router.get("/companies/{company_id}/calendar")
def list_calendar(company_id: str, actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    return repo.list_calendar_items(company_id)


@router.get("/companies/{company_id}/leads")
def list_leads(company_id: str, actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    return repo.list_leads(company_id)


@router.post("/leads")
def create_lead(body: LeadCreate, actor=Depends(require_permission("crm:write"))) -> dict[str, Any]:
    user_id, role = actor
    lead = repo.create_lead(**body.model_dump())
    repo.log_audit(user_id, role, "lead_created", "lead", lead["id"], company_id=body.company_id)
    return lead


# --- Integrations, Usage & Audit Logs ---
@router.get("/integrations")
def list_integrations(actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    return get_all_integration_statuses()


@router.get("/usage")
def get_usage(actor=Depends(require_permission("audit:read"))) -> dict[str, Any]:
    return repo.get_usage_summary()


@router.get("/audit-logs")
def get_audit_logs(company_id: str | None = None, actor=Depends(require_permission("audit:read"))) -> list[dict[str, Any]]:
    return repo.list_audit_logs(company_id=company_id)


# --- MARKETING HQ: 15 AI Employees, Direct Chat, Assignments & Virtual Meetings ---
@router.get("/employees")
def list_employees(include_inactive: bool = False, actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    seed_permanent_employees(repo)
    return repo.list_employees(include_inactive=include_inactive)


@router.post("/employees")
def hire_employee(body: EmployeeCreate, actor=Depends(require_permission("kb:write"))) -> dict[str, Any]:
    user_id, role = actor
    emp = repo.upsert_employee({
        "id": new_id("emp"),
        "name": body.name,
        "role": body.role,
        "department": body.department,
        "personality": body.personality,
        "system_instructions": body.system_instructions or f"Execute {body.role} responsibilities.",
        "model_name": body.model_name,
        "room_id": body.room_id,
        "desk_x": 420,
        "desk_y": 320,
        "status": "Available",
    })
    repo.log_audit(user_id, role, "employee_hired", "employee", emp["id"], details={"name": body.name, "role": body.role})
    return emp


@router.patch("/employees/{employee_id}")
def update_employee(employee_id: str, body: EmployeeUpdate, actor=Depends(require_permission("kb:write"))) -> dict[str, Any]:
    emp = repo.get_employee(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    updated = repo.upsert_employee({
        **emp,
        "name": body.name if body.name is not None else emp["name"],
        "role": body.role if body.role is not None else emp["role"],
        "model_name": body.model_name if body.model_name is not None else emp["model_name"],
        "personality": body.personality if body.personality is not None else emp["personality"],
        "system_instructions": body.system_instructions if body.system_instructions is not None else emp["system_instructions"],
        "is_active": body.is_active if body.is_active is not None else bool(emp["is_active"]),
        "tools": emp.get("tools_json", []),
        "permissions": emp.get("permissions_json", []),
        "skills": emp.get("skills_json", []),
        "kpis": emp.get("kpis_json", []),
    })
    return updated


@router.get("/employees/{employee_id}/detail")
def get_employee_detail(
    employee_id: str, company_id: str | None = None, actor=Depends(require_permission("missions:read"))
) -> dict[str, Any]:
    emp = repo.get_employee(employee_id)
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    cid = None if (not company_id or company_id == "global") else company_id
    assignments = repo.list_assignments(company_id=cid, employee_id=employee_id)
    chats = repo.list_employee_messages(cid, employee_id) if cid else []
    return {"employee": emp, "assignments": assignments, "chats": chats}


@router.post("/employees/{employee_id}/chat")
async def post_employee_chat(
    employee_id: str, body: EmployeeChatRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    try:
        return await chat_with_employee(repo, body.company_id, employee_id, body.message)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/employees/{employee_id}/assign")
async def post_employee_assign(
    employee_id: str, body: EmployeeAssignRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    try:
        return await execute_employee_assignment(
            repo, body.company_id, employee_id, body.title, body.instruction, body.revision_notes
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/assignments/{assignment_id}/action")
async def assignment_action(
    assignment_id: str, body: AssignmentActionRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    all_asg = repo.list_assignments()
    target = next((a for a in all_asg if a["id"] == assignment_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Assignment not found")

    if body.action == "pause":
        repo.update_employee_status(target["employee_id"], "Paused")
        return repo.update_assignment(assignment_id, "Paused", "Paused by CEO")  # type: ignore[return-value]
    if body.action == "cancel":
        repo.update_employee_status(target["employee_id"], "Available")
        return repo.update_assignment(assignment_id, "Cancelled", "Cancelled by CEO")  # type: ignore[return-value]
    if body.action == "revise":
        return await execute_employee_assignment(
            repo,
            target["company_id"],
            target["employee_id"],
            f"Revision: {target['title']}",
            target["instruction"],
            revision_notes=body.revision_notes or "Please refine and strengthen citations.",
        )
    raise HTTPException(status_code=400, detail="Unknown action")


@router.get("/meetings")
def list_meetings(company_id: str, actor=Depends(require_permission("missions:read"))) -> list[dict[str, Any]]:
    return repo.list_meetings(company_id)


@router.post("/meetings")
async def create_meeting(body: MeetingCreateRequest, actor=Depends(require_permission("missions:create"))) -> dict[str, Any]:
    try:
        return await run_virtual_meeting(
            repo, body.company_id, body.title, body.meeting_type, body.agenda, body.participant_ids
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class OfficeHuddleRequest(BaseModel):
    company_id: str
    topic: str = "Cross-Department Growth, Weak-Market Recovery & Social Strategy Huddle"


@router.post("/office/collaborate")
async def post_office_collaborate(
    body: OfficeHuddleRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    try:
        return await run_office_collaboration(repo, body.company_id, body.topic)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class CountryDiscoverRequest(BaseModel):
    company_id: str
    country: str
    target_types: list[str] = ["IVF Distributors", "IVF Clinics & Fertility Centers"]
    custom_query: str = ""
    allow_live_web: bool = True


@router.post("/markets/discover")
async def post_markets_discover(
    body: CountryDiscoverRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.country_discovery import run_country_ivf_discovery

    try:
        return await run_country_ivf_discovery(
            repo,
            body.company_id,
            body.country,
            body.target_types,
            body.custom_query,
            allow_live_web=body.allow_live_web,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class SocialAuditRequest(BaseModel):
    company_id: str
    custom_focus: str = ""
    allow_live_web: bool = True


@router.post("/social/audit")
async def post_social_audit(
    body: SocialAuditRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.social_audit import run_social_media_audit

    try:
        return await run_social_media_audit(
            repo, body.company_id, body.custom_focus, allow_live_web=body.allow_live_web
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/social/daily-checks")
def list_daily_social_checks(
    company_id: str, actor=Depends(require_permission("missions:read"))
) -> list[dict[str, Any]]:
    from app.services.social_audit import get_daily_social_checks

    return get_daily_social_checks(repo, company_id)


class MarketingAnalysisRequest(BaseModel):
    company_id: str
    focus_scope: str = "20-Market Portfolio, Weak-Market Recovery & IVF Distributor Development"


@router.post("/markets/analysis-report")
async def post_marketing_analysis_report(
    body: MarketingAnalysisRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.marketing_analysis import run_marketing_analysis_and_development

    try:
        return await run_marketing_analysis_and_development(repo, body.company_id, body.focus_scope)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# --- ZEUS Social Media Intelligence & Creative Studio Endpoints ---


class ProductKBUpdateRequest(BaseModel):
    product_id: str
    new_specification: str = ""
    new_regulatory_doc: str = ""
    approved_photo_path: str = ""
    editor: str = "Sireen"


class StudioQCRequest(BaseModel):
    content_text: str
    product_id: str
    has_ai_illustration: bool = False
    aspect_ratio: str = "16:9"


class StudioStrategyRequest(BaseModel):
    target_country: str = "Algeria"
    custom_weights: dict[str, float] | None = None


class StudioCarouselRequest(BaseModel):
    company_id: str = "comp_zeus"
    product_id: str = "zeus_piezo_pulse"
    platform: str = "LinkedIn"
    objective: str = "Audience Growth"
    target_country: str = "Algeria"
    language: str = "EN"
    asset_group_id: str | None = None
    revision_note: str = "Initial draft"


class StudioBrochureRequest(BaseModel):
    company_id: str = "comp_zeus"
    product_id: str = "zeus_piezo_pulse"
    doc_format: str = "Product Brochure (A4)"
    target_country: str = "Algeria"
    language: str = "EN"


class StudioVideoRequest(BaseModel):
    company_id: str = "comp_zeus"
    product_id: str = "zeus_piezo_pulse"
    aspect_ratio: str = "9:16"
    objective: str = "Audience Growth"
    target_country: str = "Algeria"
    language: str = "EN"
    custom_hook: str = ""
    render_mp4: bool = True


class ConversionEventRequest(BaseModel):
    company_id: str = "comp_zeus"
    event_type: str = "demo_request"
    account_name: str
    contact_name: str = ""
    contact_role: str = "IVF Laboratory Director"
    country: str = "Algeria"
    product_id: str = "zeus_piezo_pulse"
    utm_source: str = "linkedin"
    utm_campaign: str = "zps26_launch"
    estimated_deal_usd: float = 0.0
    notes: str = ""


@router.get("/studio/products-kb")
def get_studio_products_kb(actor=Depends(require_permission("kb:read"))) -> dict[str, Any]:
    from app.services.zeus_product_kb import ZEUS_BRAND_KIT, load_six_products_kb

    return {"brand_kit": ZEUS_BRAND_KIT, "products": load_six_products_kb()}


@router.post("/studio/products-kb/update")
def post_studio_products_kb_update(
    body: ProductKBUpdateRequest, actor=Depends(require_permission("kb:write"))
) -> dict[str, Any]:
    from app.services.zeus_product_kb import update_product_kb_entry

    try:
        return update_product_kb_entry(
            product_id=body.product_id,
            new_specification=body.new_specification,
            new_regulatory_doc=body.new_regulatory_doc,
            approved_photo_path=body.approved_photo_path,
            editor=body.editor,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/studio/qc")
def post_studio_qc(
    body: StudioQCRequest, actor=Depends(require_permission("missions:read"))
) -> dict[str, Any]:
    from app.services.zeus_product_kb import run_scientific_brand_qc

    return run_scientific_brand_qc(
        content_text=body.content_text,
        product_id=body.product_id,
        has_ai_illustration=body.has_ai_illustration,
        aspect_ratio=body.aspect_ratio,
    )


@router.get("/studio/social-intelligence")
async def get_studio_social_intelligence(
    actor=Depends(require_permission("missions:read")),
) -> dict[str, Any]:
    from app.services.strategy_and_conversion import fetch_social_intelligence_report

    return await fetch_social_intelligence_report()


@router.post("/studio/strategy")
def post_studio_strategy(
    body: StudioStrategyRequest, actor=Depends(require_permission("missions:read"))
) -> dict[str, Any]:
    from app.services.strategy_and_conversion import generate_dual_objective_strategy

    return generate_dual_objective_strategy(
        target_country=body.target_country,
        custom_weights=body.custom_weights,
    )


@router.post("/studio/carousel")
def post_studio_carousel(
    body: StudioCarouselRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.creative_video_studio import generate_carousel_pack

    return generate_carousel_pack(
        repo=repo,
        company_id=body.company_id,
        product_id=body.product_id,
        platform=body.platform,
        objective=body.objective,
        target_country=body.target_country,
        language=body.language,
        asset_group_id=body.asset_group_id,
        revision_note=body.revision_note,
    )


@router.post("/studio/brochure")
def post_studio_brochure(
    body: StudioBrochureRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.creative_video_studio import generate_product_brochure

    return generate_product_brochure(
        repo=repo,
        company_id=body.company_id,
        product_id=body.product_id,
        doc_format=body.doc_format,
        target_country=body.target_country,
        language=body.language,
    )


@router.post("/studio/video")
async def post_studio_video(
    body: StudioVideoRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.creative_video_studio import produce_zeus_video_package

    return await produce_zeus_video_package(
        repo=repo,
        company_id=body.company_id,
        product_id=body.product_id,
        aspect_ratio=body.aspect_ratio,
        objective=body.objective,
        target_country=body.target_country,
        language=body.language,
        custom_hook=body.custom_hook,
        render_mp4=body.render_mp4,
    )


@router.get("/studio/versions")
def get_studio_versions(
    asset_group_id: str | None = None, actor=Depends(require_permission("missions:read"))
) -> list[dict[str, Any]]:
    from app.services.creative_video_studio import list_studio_versions

    return list_studio_versions(asset_group_id=asset_group_id)


@router.post("/studio/conversions")
def post_studio_conversion(
    body: ConversionEventRequest, actor=Depends(require_permission("missions:create"))
) -> dict[str, Any]:
    from app.services.strategy_and_conversion import record_sales_conversion_event

    return record_sales_conversion_event(
        repo=repo,
        company_id=body.company_id,
        event_type=body.event_type,
        account_name=body.account_name,
        contact_name=body.contact_name,
        contact_role=body.contact_role,
        country=body.country,
        product_id=body.product_id,
        utm_source=body.utm_source,
        utm_campaign=body.utm_campaign,
        estimated_deal_usd=body.estimated_deal_usd,
        notes=body.notes,
    )


@router.get("/studio/conversions")
def get_studio_conversions(
    company_id: str = "comp_zeus", actor=Depends(require_permission("missions:read"))
) -> dict[str, Any]:
    from app.services.strategy_and_conversion import get_conversion_analytics

    return get_conversion_analytics(repo=repo, company_id=company_id)


