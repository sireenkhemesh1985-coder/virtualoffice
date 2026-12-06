"""Multi-employee Marketing Analysis & Development workflow reporting to CEO Sireen."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.agents.employees import EMPLOYEE_TO_AGENT_BRAIN, seed_permanent_employees
from app.agents.schemas import AgentInput
from app.db.database import utc_now
from app.db.repository import Repository
from app.db.zeus_loader import get_zeus_market_portfolio
from app.services.country_discovery import get_country_regulatory_note

_WEAK_MARKET_PLAYBOOK_TEMPLATES: dict[str, dict[str, str]] = {
    "Algeria": {
        "target_buyers": "32 licensed private IVF clinics (~14,000 annual cycles) + cold-chain MedTech importers in Algiers, Oran & Constantine.",
        "how_to_reach": "1) Prepare French/English technical & CE MDR tender dossier; 2) Qualify 2 ANPP-licensed MedTech distributors; 3) Run targeted French-language LinkedIn & YouTube Piezo AOA + Mismatch Blocker demos; 4) Offer starter 3-clinic pilot bundle.",
        "milestone_90d": "Sign 1 exclusive/semi-exclusive ANPP importer and onboard first 3 IVF clinics.",
    },
    "Nigeria": {
        "target_buyers": "High-volume private fertility centers in Lagos & Abuja + NAFDAC-registered hospital suppliers.",
        "how_to_reach": "1) Appoint a NAFDAC-compliant local regulatory partner; 2) Focus on Mismatch Blocker (zero-error witnessing) & Smart CryoTools; 3) Host live virtual embryologist training with Nigerian ART directors.",
        "milestone_90d": "Complete NAFDAC dossier submission & qualify 2 distributor finalists.",
    },
    "United Kingdom": {
        "target_buyers": "HFEA-licensed private fertility groups & NHS tertiary ART labs.",
        "how_to_reach": "1) Align UKCA/CE transition technical file; 2) Lead with peer-reviewed ESHRE AOA clinical evidence & BioPSafe traceability; 3) Book B2B demos at British Fertility Society / ESHRE events + LinkedIn ABM.",
        "milestone_90d": "Secure 5 clinical evaluations & 1 UK sub-distributor agreement.",
    },
    "Philippines": {
        "target_buyers": "Private IVF centers in Metro Manila & Cebu + FDA CDRRHR licensed importers.",
        "how_to_reach": "1) Partner with an existing OB/GYN & IVF consumables importer holding CDRRHR licensing; 2) Bundle Piezo Pulse Stimulator with 1-Year Lyophilized Powder; 3) Run targeted Meta/LinkedIn clinician outreach.",
        "milestone_90d": "Initiate CDRRHR device notification & schedule 4 clinic demos.",
    },
    "Kazakhstan": {
        "target_buyers": "Public & private ART centers in Almaty & Astana + EAEU/NDDA distributors.",
        "how_to_reach": "1) Localize product briefs in Russian/English; 2) Target public IVF quota clinics with BioPSafe & Mismatch Blocker tenders; 3) Leverage regional CIS embryology workshops.",
        "milestone_90d": "Qualify 1 NDDA distributor & submit 2 hospital tender bids.",
    },
    "Slovakia": {
        "target_buyers": "Cross-border private IVF clinics in Bratislava & Kosice (EU MDR market).",
        "how_to_reach": "1) Fast-track via existing EU MDR 2017/745 CE documentation (no new registration barrier); 2) Offer direct-to-clinic trial kits for Mismatch Blocker & Smart CryoTools; 3) Pair with Czech/Central Europe distributor.",
        "milestone_90d": "Convert 2 clinics from trial kit to recurring consumable orders.",
    },
    "Azerbaijan": {
        "target_buyers": "Private IVF & genetics clinics in Baku with strong Turkish clinical ties.",
        "how_to_reach": "1) Leverage Turkish embryologist KOL webinars & Ankara reference visits; 2) Bundle hardware + consumables with rapid Istanbul/Ankara technical support.",
        "milestone_90d": "Re-activate 3 dormant clinics and close 2 Piezo/Cryo orders.",
    },
    "Syria": {
        "target_buyers": "Licensed medical & humanitarian reproductive health centers via compliant regional channels.",
        "how_to_reach": "1) Maintain strict compliance & humanitarian/sanctions screening; 2) Support existing clinical users with remote technical protocol training & consumables continuity.",
        "milestone_90d": "100% compliance-verified fulfillment for active clinical accounts.",
    },
}


def _build_weak_market_playbooks(weak_markets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    playbooks: list[dict[str, Any]] = []
    for m in weak_markets:
        country = m["country"]
        tpl = _WEAK_MARKET_PLAYBOOK_TEMPLATES.get(
            country,
            {
                "target_buyers": f"Licensed IVF clinics & MedTech distributors in {country}.",
                "how_to_reach": f"Qualify local regulatory importer ({get_country_regulatory_note(country)}), launch localized B2B outreach, and offer pilot demo kits.",
                "milestone_90d": f"Onboard 1 qualified distributor & 2 pilot IVF clinics in {country}.",
            },
        )
        playbooks.append({
            "country": country,
            "tier": m["tier"],
            "current_revenue": f"${m['revenue_usd']:,.2f}",
            "regulatory_gate": get_country_regulatory_note(country),
            "target_buyers": tpl["target_buyers"],
            "how_to_reach": tpl["how_to_reach"],
            "milestone_90d": tpl["milestone_90d"],
        })
    return playbooks


def _build_market_upgrade_actions() -> list[dict[str, str]]:
    return [
        {
            "pillar": "1. Hardware-to-Consumable Expansion (Tier 1 & 2)",
            "what_to_do": "Cross-sell BioPSafe, Smart CryoTools & 1-Year Lyophilized Powder to every existing Piezo Pulse Stimulator clinic in Turkey, Jordan-Iraq, Qatar, KSA, Kuwait & UAE.",
        },
        {
            "pillar": "2. Distributor SLA & Quarterly Business Reviews",
            "what_to_do": "Enforce minimum annual unit & consumable quotas (modeled on Qatar ITL Agreement ZEUS-AGR-ITL-2026) and remediation milestones for underperforming distributors (e.g., KSA AMS 2027 plan).",
        },
        {
            "pillar": "3. Scientific Proof & KOL Webinar Engine",
            "what_to_do": "Publish ESHRE/MEFS peer-reviewed AOA & witnessing workflow case studies; run monthly live embryologist demos in English, Turkish, French & Arabic.",
        },
        {
            "pillar": "4. Digital Funnel (YouTube + IG + FB + LinkedIn)",
            "what_to_do": "Convert high-intent video demos (Mismatch Blocker, Piezo Pulse) into clinic demo requests & distributor applications via first-comment CTAs and MDR-approved lead forms.",
        },
    ]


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
        "weak_market_playbooks": _build_weak_market_playbooks(weak_markets),
        "market_upgrade_actions": _build_market_upgrade_actions(),
        "employee_reports": employee_reports,
        "action_items": action_items,
        "approval_request": approval,
        "meeting_id": meeting["id"],
        "ceo_summary": ceo_summary,
    }
