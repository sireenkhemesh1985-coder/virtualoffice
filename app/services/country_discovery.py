"""Country-level IVF distributor & clinic discovery orchestrated by MARKETING HQ AI employees."""

from __future__ import annotations

from typing import Any

import httpx

from app.agents.base import BaseAgent
from app.agents.employees import EMPLOYEE_TO_AGENT_BRAIN, seed_permanent_employees
from app.agents.schemas import AgentInput
from app.db.database import utc_now
from app.db.repository import Repository
from app.db.zeus_loader import get_zeus_market_portfolio

TARGET_CATEGORY_OPTIONS: list[str] = [
    "IVF Distributors",
    "IVF Clinics & Fertility Centers",
    "Hospital ART / Embryology Labs",
    "MedTech Importers & Regulatory Agents",
]

_REGULATORY_BY_COUNTRY: dict[str, str] = {
    "Algeria": "ANPP Registration + Ministry of Health Import Visa + EU CE MDR 2017/745",
    "Saudi Arabia": "SFDA MDMA (Medical Device Marketing Authorization) + Authorized Representative",
    "UAE": "MOHAP / EDE Medical Device Registration + Local Distributor License",
    "Turkey": "TITCK UTS Registration (EU MDR 2017/745 aligned)",
    "Germany": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + BfArM / EUDAMED)",
    "France": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + ANSM)",
    "Italy": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + Ministero della Salute)",
    "Spain": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + AEMPS)",
    "Poland": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + URPL)",
    "Netherlands": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + IGJ)",
    "Slovakia": "EU MDR 2017/745 & IVDR 2017/746 (CE Mark + SUKL)",
    "United Kingdom": "MHRA Device Registration (UKCA / CE Transition)",
    "Nigeria": "NAFDAC Medical Device Registration + Local Importer Permit",
    "Egypt": "EDA (Egyptian Drug Authority) Medical Device Registration",
    "Morocco": "DMP (Direction du Medicament et de la Pharmacie) Registration",
    "Brazil": "ANVISA Medical Device / IVD Registration + BGMP",
    "India": "CDSCO MD-14 / MD-15 Import License",
    "United States": "FDA 510(k) / PMA & CLIA Lab Compliance",
    "Philippines": "FDA Philippines CDRRHR Certificate of Medical Device Notification",
    "Kazakhstan": "NDDA (National Center for Expertise of Medicines & Medical Devices)",
}


def get_country_regulatory_note(country: str) -> str:
    """Return the MedTech/IVF regulatory pathway note for a target country."""
    return _REGULATORY_BY_COUNTRY.get(
        country.strip(),
        "National Ministry of Health / Medical Device Authority + CE MDR 2017/745 Free Sale Certificate",
    )


async def search_live_ivf_directory(
    country: str,
    target_types: list[str],
    custom_query: str = "",
) -> list[dict[str, Any]]:
    """Query OpenStreetMap Nominatim for real fertility/IVF clinics and medical facilities in a country."""
    queries: list[tuple[str, str]] = []
    if any("Clinic" in t or "Fertility" in t for t in target_types):
        queries.append((f"IVF fertility clinic {country}", "IVF Clinics & Fertility Centers"))
        queries.append((f"fertility center {country}", "IVF Clinics & Fertility Centers"))
    if any("Hospital" in t or "Embryology" in t for t in target_types):
        queries.append((f"gynecology maternity hospital {country}", "Hospital ART / Embryology Labs"))
    if any("Distributor" in t or "Importer" in t for t in target_types):
        queries.append((f"medical equipment supply {country}", "IVF Distributors"))
    if custom_query.strip():
        queries.insert(0, (f"{custom_query.strip()} {country}", target_types[0] if target_types else "Custom Target"))

    results: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    headers = {"User-Agent": "ZEUS-VirtualOffice-MarketingHQ/1.0 (https://virtualoffice.streamlit.app)"}

    try:
        async with httpx.AsyncClient(timeout=8.0, headers=headers) as client:
            for q_text, category in queries[:4]:
                resp = await client.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": q_text, "format": "json", "addressdetails": 1, "limit": 6},
                )
                if resp.status_code != 200:
                    continue
                for item in resp.json():
                    display = str(item.get("display_name", ""))
                    name = str(item.get("name") or display.split(",")[0]).strip()
                    if not name or name.lower() in seen_names:
                        continue
                    seen_names.add(name.lower())
                    addr = item.get("address") or {}
                    city = addr.get("city") or addr.get("town") or addr.get("state") or country
                    results.append({
                        "account_name": name,
                        "category": category,
                        "city_region": f"{city}, {country}" if city.lower() != country.lower() else country,
                        "source": "OpenStreetMap Live Directory",
                        "fit_score": 84 if "ivf" in display.lower() or "fertil" in display.lower() else 74,
                        "intent_score": 78,
                        "reference": f"OSM ({item.get('type', 'facility')}) | lat {item.get('lat', '')}, lon {item.get('lon', '')}",
                    })
    except Exception:
        # Network may be restricted or offline; caller supplements with AI research profiles.
        return results

    return results


def _build_research_target_profiles(
    country: str,
    target_types: list[str],
    custom_query: str,
    existing_count: int,
) -> list[dict[str, Any]]:
    """Build structured B2B target archetypes labeled for verification when live hits are sparse."""
    profiles: list[dict[str, Any]] = []
    focus = f" ({custom_query.strip()})" if custom_query.strip() else ""
    templates = {
        "IVF Distributors": (
            f"{country} Regional ART & IVF Consumables Distributor Target{focus}",
            88,
            82,
            "Cold-chain capable MedTech distributor supplying private fertility centers",
        ),
        "IVF Clinics & Fertility Centers": (
            f"{country} Private IVF & ICSI Fertility Clinic Group{focus}",
            85,
            80,
            "High-volume private ART clinic performing ICSI, embryo culture & vitrification",
        ),
        "Hospital ART / Embryology Labs": (
            f"{country} University Hospital Assisted Reproduction Unit{focus}",
            79,
            72,
            "Public/academic tertiary hospital embryology lab tender buyer",
        ),
        "MedTech Importers & Regulatory Agents": (
            f"{country} Licensed MedTech Importer & Regulatory Holder{focus}",
            83,
            76,
            f"Local license holder for {get_country_regulatory_note(country)}",
        ),
    }
    for cat in target_types:
        if cat in templates:
            name, fit, intent, note = templates[cat]
            profiles.append({
                "account_name": name,
                "category": cat,
                "city_region": country,
                "source": "AI Employee Research Profile (Verify Contact)",
                "fit_score": fit,
                "intent_score": intent,
                "reference": note,
            })
    if not profiles and existing_count == 0:
        name, fit, intent, note = templates["IVF Distributors"]
        profiles.append({
            "account_name": name,
            "category": "IVF Distributors",
            "city_region": country,
            "source": "AI Employee Research Profile (Verify Contact)",
            "fit_score": fit,
            "intent_score": intent,
            "reference": note,
        })
    return profiles


async def run_country_ivf_discovery(
    repo: Repository,
    company_id: str,
    country: str,
    target_types: list[str] | None = None,
    custom_query: str = "",
    allow_live_web: bool = True,
) -> dict[str, Any]:
    """Run a multi-employee country search for IVF distributors, clinics, and regulatory partners."""
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")
    seed_permanent_employees(repo)

    clean_country = country.strip() or "Algeria"
    categories = target_types or list(TARGET_CATEGORY_OPTIONS[:2])
    kb_docs = repo.list_kb_docs(company_id)
    reg_note = get_country_regulatory_note(clean_country)

    portfolio = get_zeus_market_portfolio()
    mkt_row = next((p for p in portfolio if p["country"].lower() == clean_country.lower()), None)
    mkt_context = (
        f"ZEUS ERP Status: {mkt_row['tier']}, Revenue ${mkt_row['revenue_usd']:,.2f}, Strategy: {mkt_row['strategy']}"
        if mkt_row
        else "ZEUS ERP Status: New Prospective Expansion Market (Tier 4)"
    )

    # Step 1: Live directory search + structured target profiles
    live_hits = await search_live_ivf_directory(clean_country, categories, custom_query) if allow_live_web else []
    research_profiles = _build_research_target_profiles(clean_country, categories, custom_query, len(live_hits))
    discovered = live_hits + research_profiles

    # Step 2: Save discovered prospects into CRM & Leads (deduplicated)
    existing_keys = {
        (l["account_name"].strip().lower(), l["region"].strip().lower())
        for l in repo.list_leads(company_id)
    }
    saved_leads: list[dict[str, Any]] = []
    for item in discovered[:8]:
        key = (item["account_name"].strip().lower(), item["city_region"].strip().lower())
        if key in existing_keys:
            item["saved_to_crm"] = "Already in CRM"
            continue
        lead = repo.create_lead(
            company_id=company_id,
            account_name=item["account_name"],
            contact_name="Medical Director / Procurement Lead",
            contact_role=item["category"],
            region=item["city_region"],
            stage="qualified" if item["fit_score"] >= 82 else "research",
            fit_score=int(item["fit_score"]),
            intent_score=int(item["intent_score"]),
            source=item["source"],
            notes=f"{item['reference']} | Regulatory: {reg_note}",
        )
        existing_keys.add(key)
        saved_leads.append(lead)
        item["saved_to_crm"] = "Added to CRM"

    # Step 3: Multi-employee execution pipeline (Emma -> Daniel -> Adrian -> Charlotte -> Olivia -> Sireen)
    employee_steps = [
        (
            "emp_emma",
            f"Country Lead Search: {clean_country}",
            f"Search and score {', '.join(categories)} in {clean_country} ({custom_query or 'all segments'}). "
            f"Found {len(live_hits)} live directory hit(s) and {len(research_profiles)} research profile(s); saved {len(saved_leads)} new lead(s) to CRM.",
        ),
        (
            "emp_daniel",
            f"Market Demand & Portfolio Sizing: {clean_country}",
            f"Analyze IVF/ART clinic density, private vs hospital procurement, and {mkt_context}.",
        ),
        (
            "emp_adrian",
            f"Distributor Qualification Criteria: {clean_country}",
            f"Define cold-chain capability, exclusivity tier, and margin structure for IVF distributors in {clean_country}.",
        ),
        (
            "emp_charlotte",
            f"Regulatory & MDR Gate Check: {clean_country}",
            f"Verify MedTech registration pathway for {clean_country}: {reg_note}. Ensure no unapproved clinical claims.",
        ),
        (
            "emp_olivia",
            f"Localized B2B Outreach Draft: {clean_country}",
            f"Draft an MDR-compliant B2B introduction for IVF distributors & fertility clinics in {clean_country}.",
        ),
    ]

    work_log: list[dict[str, Any]] = []
    transcript: list[dict[str, Any]] = []
    decisions: list[str] = []
    action_items: list[dict[str, Any]] = []

    for eid, step_title, step_obj in employee_steps:
        emp = repo.get_employee(eid)
        if not emp:
            continue
        repo.update_employee_status(eid, "Working")
        runner = BaseAgent(EMPLOYEE_TO_AGENT_BRAIN.get(eid, "cmo"))
        prior = [{"from_employee": w["name"], "role": w["role"], "summary": w["output_summary"]} for w in work_log[-2:]]
        out, metrics = await runner.run(
            AgentInput(
                mission_id=f"country_search_{clean_country.lower().replace(' ', '_')}",
                company_id=company_id,
                objective=step_obj,
                task_title=step_title,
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
        key_pt = out.key_findings[0] if out.key_findings else out.summary
        rec = out.recommendations[0] if out.recommendations else out.summary
        work_log.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "task": step_title,
            "output_summary": f"{key_pt} | Next: {rec}",
            "confidence": out.confidence,
        })
        transcript.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "statement": f"{key_pt} — Recommendation: {rec}",
            "confidence": out.confidence,
            "timestamp": utc_now(),
        })
        decisions.append(f"[{emp['name']}] {rec}")
        action_items.append({"owner": emp["name"], "employee_id": eid, "action": rec})
        repo.update_employee_status(eid, "Available")

    # Step 4: Queue CEO approval for outbound distributor/clinic outreach
    approval = repo.create_approval_request(
        company_id=company_id,
        agent_id="emp_olivia",
        action_type="email_send",
        title=f"[Olivia] B2B IVF Outreach Pack — {clean_country} ({len(saved_leads)} new CRM leads)",
        summary=(
            f"Prepared localized distributor & IVF clinic outreach for {clean_country} "
            f"(Regulatory: {reg_note}). Pending CEO Sireen approval before external send."
        ),
        payload={
            "country": clean_country,
            "categories": categories,
            "new_leads_count": len(saved_leads),
            "regulatory_pathway": reg_note,
        },
        requires_scientific_review=bool(company.get("is_medtech")),
    )

    # Step 5: Head Manager Sireen logs the coordinated team briefing
    exec_summary = (
        f"Head Manager Sireen coordinated 5 AI employees for {clean_country} "
        f"({', '.join(categories)}): {len(live_hits)} live directory hit(s), "
        f"{len(research_profiles)} research target(s), {len(saved_leads)} new CRM lead(s) added, "
        f"and 1 outreach pack queued in Approval Center."
    )
    meeting = repo.create_meeting(
        company_id=company_id,
        title=f"Country IVF Discovery: {clean_country}",
        meeting_type="Country Market Discovery",
        agenda=f"Discover {', '.join(categories)} in {clean_country} | {mkt_context}",
        participants=[w["employee_id"] for w in work_log] + ["emp_alex"],
        transcript=transcript,
        executive_summary=exec_summary,
        decisions=decisions,
        action_items=action_items,
    )
    repo.log_audit(
        "Sireen",
        "head_manager",
        "country_ivf_discovery",
        "market",
        clean_country,
        company_id=company_id,
        details={
            "categories": categories,
            "live_hits": len(live_hits),
            "saved_leads": len(saved_leads),
            "approval_id": approval["id"],
            "meeting_id": meeting["id"],
        },
    )

    return {
        "country": clean_country,
        "categories": categories,
        "regulatory_pathway": reg_note,
        "market_context": mkt_context,
        "live_hits_count": len(live_hits),
        "saved_leads_count": len(saved_leads),
        "discovered_accounts": discovered,
        "employee_work_log": work_log,
        "approval_request": approval,
        "meeting_id": meeting["id"],
        "executive_summary": exec_summary,
    }
