"""Multi-employee Marketing Analysis & Development workflow reporting to CEO Sireen."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.agents.employees import EMPLOYEE_TO_AGENT_BRAIN, seed_permanent_employees
from app.agents.schemas import AgentInput
from app.db.database import utc_now
from app.db.repository import Repository
from app.db.zeus_loader import get_zeus_market_portfolio


async def run_marketing_analysis_and_development(
    repo: Repository,
    company_id: str,
    focus_scope: str = "20-Market Portfolio, Weak-Market Recovery & IVF Distributor Development",
) -> dict[str, Any]:
    """Dispatch Intelligence, Growth, BD, Content & Compliance employees to analyze, develop, and report to CEO."""
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")
    seed_permanent_employees(repo)
    kb_docs = repo.list_kb_docs(company_id)
    portfolio = get_zeus_market_portfolio()

    weak_markets = [p for p in portfolio if "Tier 3" in p["tier"] or "Tier 4" in p["tier"]]
    strong_markets = [p for p in portfolio if "Tier 1" in p["tier"] or "Tier 2" in p["tier"]]
    weak_summary = "; ".join(f"{p['country']} (${p['revenue_usd']:,.0f}: {p['strategy']})" for p in weak_markets)

    employee_tasks = [
        (
            "emp_daniel",
            "Global 20-Market & Weak-Market Analysis",
            f"Analyze ZEUS Bioscience's {len(portfolio)} markets ({len(strong_markets)} Tier 1-2, {len(weak_markets)} Tier 3-4 weak/prospective): {weak_summary}.",
        ),
        (
            "emp_victoria",
            "Competitive Positioning & Differentiation",
            "Benchmark ZEUS Piezo Pulse Stimulator, Mismatch Blocker, BioPSafe & Smart CryoTools against incumbent IVF lab suppliers in Europe, MENA & Asia.",
        ),
        (
            "emp_emma",
            "IVF Clinic & Distributor Pipeline Development",
            "Prioritize high-fit IVF clinics and cold-chain MedTech distributors across Algeria, Nigeria, UK, Philippines, Kazakhstan & Slovakia.",
        ),
        (
            "emp_adrian",
            "Weak-Market Recovery & Distributor Playbook",
            "Design commercial recovery terms, distributor qualification scorecards, and congress/demo bundles for underperforming Tier 3-4 markets.",
        ),
        (
            "emp_olivia",
            "Localized B2B Marketing & Demand Assets",
            "Develop localized sales collateral, webinar/congress follow-up sequences, and distributor enablement kits for target IVF markets.",
        ),
        (
            "emp_charlotte",
            "MedTech Regulatory & EU MDR Governance Check",
            "Verify EU MDR 2017/745, UKCA, ANPP (Algeria), NAFDAC (Nigeria), and FDA Philippines registration gates before commercial rollout.",
        ),
    ]

    employee_reports: list[dict[str, Any]] = []
    transcript: list[dict[str, Any]] = []
    decisions: list[str] = []
    action_items: list[dict[str, Any]] = []

    for eid, task_title, obj in employee_tasks:
        emp = repo.get_employee(eid)
        if not emp:
            continue
        repo.update_employee_status(eid, "Working")
        runner = BaseAgent(EMPLOYEE_TO_AGENT_BRAIN.get(eid, "cmo"))
        prior = [{"from_employee": r["employee"], "role": r["role"], "summary": r["finding"]} for r in employee_reports[-2:]]
        out, metrics = await runner.run(
            AgentInput(
                mission_id="marketing_analysis_dev",
                company_id=company_id,
                objective=f"{obj} | Scope: {focus_scope}",
                task_title=task_title,
                company_profile=company,
                knowledge_docs=kb_docs,
                upstream_messages=prior,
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
        finding = out.key_findings[0] if out.key_findings else out.summary
        rec = out.recommendations[0] if out.recommendations else out.summary
        employee_reports.append({
            "employee_id": eid,
            "employee": emp["name"],
            "role": emp["role"],
            "workstream": task_title,
            "finding": finding,
            "recommendation": rec,
            "confidence": out.confidence,
        })
        transcript.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "statement": f"{finding} — Recommendation: {rec}",
            "confidence": out.confidence,
            "timestamp": utc_now(),
        })
        decisions.append(f"[{emp['name']}] {rec}")
        action_items.append({"owner": emp["name"], "employee_id": eid, "action": rec})
        repo.update_employee_status(eid, "Available")

    ceo_summary = (
        f"Marketing Analysis & Development Report to CEO Sireen: {len(employee_reports)} specialists analyzed "
        f"{len(portfolio)} global markets ({len(weak_markets)} Tier 3-4 weak/prospective markets), "
        f"developed distributor & clinic recovery playbooks, and queued the rollout plan in Approval Center."
    )

    approval = repo.create_approval_request(
        company_id=company_id,
        agent_id="emp_alex",
        action_type="strategy_rollout",
        title=f"[Team Report to CEO] Global Marketing Analysis & Weak-Market Recovery Plan ({len(weak_markets)} Priority Markets)",
        summary=ceo_summary,
        payload={
            "focus_scope": focus_scope,
            "weak_markets": [p["country"] for p in weak_markets],
            "employee_count": len(employee_reports),
        },
        requires_scientific_review=bool(company.get("is_medtech")),
    )

    meeting = repo.create_meeting(
        company_id=company_id,
        title="Executive Marketing Analysis & Development Report to CEO",
        meeting_type="Executive Marketing Report",
        agenda=focus_scope,
        participants=[r["employee_id"] for r in employee_reports] + ["emp_alex"],
        transcript=transcript,
        executive_summary=ceo_summary,
        decisions=decisions,
        action_items=action_items,
    )
    repo.log_audit(
        "Sireen",
        "head_manager",
        "marketing_analysis_and_development",
        "company",
        company_id,
        company_id=company_id,
        details={"approval_id": approval["id"], "meeting_id": meeting["id"], "employees": len(employee_reports)},
    )

    return {
        "focus_scope": focus_scope,
        "markets_analyzed": len(portfolio),
        "weak_markets_count": len(weak_markets),
        "weak_markets": weak_markets,
        "employee_reports": employee_reports,
        "action_items": action_items,
        "approval_request": approval,
        "meeting_id": meeting["id"],
        "ceo_summary": ceo_summary,
    }
