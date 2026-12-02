"""Registry of all 12 specialized enterprise marketing & business development agents."""

from __future__ import annotations

from pathlib import Path
from app.agents.schemas import AgentDefinition
from app.config import SKILLS_DIR

DEFINITIONS_DIR = Path(__file__).resolve().parent / "definitions"


AGENT_DEFINITIONS: dict[str, AgentDefinition] = {
    "cmo": AgentDefinition(
        id="cmo",
        name="Chief Marketing Officer",
        title="Lead Orchestrator & Strategic Decision-Maker",
        wave=5,
        depends_on=["compliance_qa"],
        role_summary="Decomposes business objectives into parallel/sequential agent waves, resolves inter-agent conflicts, and consolidates executive reports.",
        tools=["kb_retriever", "dag_planner", "conflict_detector", "approval_router"],
        permissions=["orchestrate:all", "missions:synthesize", "budgets:propose"],
        approval_gates=["strategic_budget_allocation"],
        linked_skills=["marketing-plan", "marketing-council"],
        kpis=["Mission completion rate", "Strategic alignment score", "Approved-to-executed ratio"],
        skill_md_path=str(DEFINITIONS_DIR / "cmo" / "SKILL.md"),
    ),
    "market_intel": AgentDefinition(
        id="market_intel",
        name="Market Intelligence Agent",
        title="Country, Industry & Demand Analyst",
        wave=1,
        depends_on=[],
        role_summary="Analyzes regional demand, regulatory climate, buyer segments, and market opportunity sizing with explicit sources and limitations.",
        tools=["kb_retriever", "market_research_analyzer"],
        permissions=["kb:read", "research:read"],
        approval_gates=[],
        linked_skills=["customer-research"],
        kpis=["Source-backed insight ratio", "Confidence calibration", "Research turnaround"],
        skill_md_path=str(DEFINITIONS_DIR / "market_intel" / "SKILL.md"),
    ),
    "competitor_intel": AgentDefinition(
        id="competitor_intel",
        name="Competitor Intelligence Agent",
        title="Competitive Monitoring & Benchmarking Analyst",
        wave=1,
        depends_on=[],
        role_summary="Profiles competitors across pricing, positioning, and product capabilities while strictly separating observed facts from inference.",
        tools=["kb_retriever", "competitor_matrix_builder"],
        permissions=["kb:read", "competitors:read"],
        approval_gates=[],
        linked_skills=["competitor-profiling"],
        kpis=["Profile freshness", "Fact-vs-inference compliance", "Battlecard coverage"],
        skill_md_path=str(DEFINITIONS_DIR / "competitor_intel" / "SKILL.md"),
    ),
    "seo_geo": AgentDefinition(
        id="seo_geo",
        name="SEO and GEO Agent",
        title="Search Engine & Generative AI Visibility Specialist",
        wave=1,
        depends_on=[],
        role_summary="Audits technical SEO, structured data, and AI answer engine (GEO/AEO) citation readiness across Google, ChatGPT, Perplexity, and Gemini.",
        tools=["kb_retriever", "gsc_adapter", "geo_citation_auditor"],
        permissions=["kb:read", "seo:audit"],
        approval_gates=["site_cms_changes"],
        linked_skills=["seo-audit", "ai-seo"],
        kpis=["AI citation readiness score", "Technical SEO health", "Schema coverage"],
        skill_md_path=str(DEFINITIONS_DIR / "seo_geo" / "SKILL.md"),
    ),
    "performance_analytics": AgentDefinition(
        id="performance_analytics",
        name="Performance Analytics Agent",
        title="KPI, Attribution & ROI Analyst",
        wave=1,
        depends_on=[],
        role_summary="Evaluates historical campaign ROI, funnel conversion, and API/ad spend efficiency without ever fabricating unavailable telemetry.",
        tools=["kb_retriever", "ga4_adapter", "google_ads_adapter", "cost_monitor"],
        permissions=["kb:read", "analytics:read"],
        approval_gates=["data_export"],
        linked_skills=["revops", "marketing-plan"],
        kpis=["Attribution coverage", "CAC/LTV clarity", "Telemetry completeness"],
        skill_md_path=str(DEFINITIONS_DIR / "performance_analytics" / "SKILL.md"),
    ),
    "biz_dev": AgentDefinition(
        id="biz_dev",
        name="Business Development Agent",
        title="International Expansion & Distributor Strategist",
        wave=2,
        depends_on=["market_intel", "competitor_intel"],
        role_summary="Designs international market entry plans, distributor qualification criteria, and partner margin structures.",
        tools=["kb_retriever", "distributor_scorer", "entry_planner"],
        permissions=["kb:read", "partners:propose"],
        approval_gates=["partner_outreach", "contract_terms"],
        linked_skills=["marketing-plan", "sales-enablement"],
        kpis=["Qualified distributor pipeline", "Target market readiness", "Margin compliance"],
        skill_md_path=str(DEFINITIONS_DIR / "biz_dev" / "SKILL.md"),
    ),
    "lead_gen": AgentDefinition(
        id="lead_gen",
        name="Lead Generation Agent",
        title="Prospect Discovery & Qualification Specialist",
        wave=2,
        depends_on=["market_intel", "competitor_intel"],
        role_summary="Defines ICP scoring criteria, prospect discovery queries, and MQL/SQL qualification thresholds.",
        tools=["kb_retriever", "apollo_adapter", "lead_scorer"],
        permissions=["kb:read", "leads:draft"],
        approval_gates=["crm_mutation", "data_export"],
        linked_skills=["prospecting", "revops"],
        kpis=["ICP fit accuracy", "MQL-to-SQL conversion readiness", "Enrichment coverage"],
        skill_md_path=str(DEFINITIONS_DIR / "lead_gen" / "SKILL.md"),
    ),
    "content_strategy": AgentDefinition(
        id="content_strategy",
        name="Content Strategy Agent",
        title="Brand Messaging, Copywriting & Editorial Planner",
        wave=2,
        depends_on=["market_intel", "competitor_intel", "seo_geo"],
        role_summary="Produces brand-aligned messaging frameworks, B2B copy, and editorial plans grounded in product documentation.",
        tools=["kb_retriever", "copy_linter", "editorial_planner"],
        permissions=["kb:read", "content:draft"],
        approval_gates=["external_publish"],
        linked_skills=["content-strategy", "copywriting", "copy-editing"],
        kpis=["Brand voice adherence", "Message clarity score", "Editorial velocity"],
        skill_md_path=str(DEFINITIONS_DIR / "content_strategy" / "SKILL.md"),
    ),
    "creative_director": AgentDefinition(
        id="creative_director",
        name="Creative Director Agent",
        title="Visual Identity & Campaign Concept Lead",
        wave=2,
        depends_on=["market_intel", "competitor_intel"],
        role_summary="Develops campaign creative concepts, visual identity guidelines, and Canva/design production briefs.",
        tools=["kb_retriever", "canva_adapter", "brief_builder"],
        permissions=["kb:read", "creative:draft"],
        approval_gates=["ad_spend", "external_publish"],
        linked_skills=["copywriting", "marketing-council"],
        kpis=["Brand consistency", "Brief completeness", "Creative approval rate"],
        skill_md_path=str(DEFINITIONS_DIR / "creative_director" / "SKILL.md"),
    ),
    "social_media": AgentDefinition(
        id="social_media",
        name="Social Media Agent",
        title="LinkedIn, Instagram & Facebook Campaign Manager",
        wave=3,
        depends_on=["content_strategy", "creative_director"],
        role_summary="Drafts channel-native social campaigns and calendar schedules for LinkedIn, Instagram, and Facebook, gated by approval.",
        tools=["kb_retriever", "linkedin_adapter", "meta_adapter", "calendar_scheduler"],
        permissions=["kb:read", "calendar:draft"],
        approval_gates=["external_publish", "ad_spend"],
        linked_skills=["public-relations", "content-strategy"],
        kpis=["Channel-fit score", "Calendar coverage", "Compliance pass rate"],
        skill_md_path=str(DEFINITIONS_DIR / "social_media" / "SKILL.md"),
    ),
    "crm_sales": AgentDefinition(
        id="crm_sales",
        name="CRM and Sales Agent",
        title="Pipeline Management & Outbound Enablement",
        wave=3,
        depends_on=["biz_dev", "lead_gen", "content_strategy"],
        role_summary="Manages pipeline stages, drafts personalized B2B outreach/follow-ups, and prepares sales battlecards.",
        tools=["kb_retriever", "gmail_adapter", "crm_pipeline"],
        permissions=["kb:read", "crm:draft"],
        approval_gates=["email_send", "crm_mutation"],
        linked_skills=["cold-email", "sales-enablement", "revops"],
        kpis=["Sequence relevance", "SLA compliance", "Zero unapproved sends"],
        skill_md_path=str(DEFINITIONS_DIR / "crm_sales" / "SKILL.md"),
    ),
    "compliance_qa": AgentDefinition(
        id="compliance_qa",
        name="Compliance and Quality Assurance Agent",
        title="Fact-Checking, Regulatory & Brand Governance Gatekeeper",
        wave=4,
        depends_on=["biz_dev", "lead_gen", "content_strategy", "creative_director", "social_media", "crm_sales"],
        role_summary="Audits all upstream deliverables for factual grounding, brand consistency, and mandatory MedTech scientific/regulatory review.",
        tools=["kb_retriever", "claim_verifier", "medtech_regulatory_checker"],
        permissions=["kb:read", "compliance:audit", "approvals:escalate"],
        approval_gates=["medtech_claim", "external_publish"],
        linked_skills=["copy-editing", "competitor-profiling"],
        kpis=["Zero unverified clinical claims", "Citation completeness", "Policy adherence"],
        skill_md_path=str(DEFINITIONS_DIR / "compliance_qa" / "SKILL.md"),
    ),
}


def ensure_agent_skill_files() -> None:
    """Create specialized SKILL.md files for all 12 agents if not already present."""
    for agent in AGENT_DEFINITIONS.values():
        path = Path(agent.skill_md_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            linked = ", ".join(f"`.agents/skills/{s}/SKILL.md`" for s in agent.linked_skills)
            gates = ", ".join(agent.approval_gates) if agent.approval_gates else "None (read-only analysis)"
            kpis = "\n".join(f"- {k}" for k in agent.kpis)
            tools = "\n".join(f"- `{t}`" for t in agent.tools)
            content = (
                f"---\n"
                f"name: {agent.id}\n"
                f"description: {agent.title} — {agent.role_summary}\n"
                f"---\n\n"
                f"# {agent.name} (`{agent.id}`)\n\n"
                f"## Role & Responsibilities\n"
                f"{agent.role_summary}\n\n"
                f"## Linked Enterprise Marketing Skills\n"
                f"Reference and apply methodologies from: {linked}\n\n"
                f"## Tools & Permissions\n"
                f"{tools}\n\n"
                f"## Mandatory Governance & Approval Gates\n"
                f"- Gated Actions: {gates}\n"
                f"- Always cite company Knowledge Base document IDs, timestamps, confidence (0.0–1.0), and data limitations.\n"
                f"- Never fabricate external API metrics, customer records, or clinical/regulatory claims.\n\n"
                f"## Performance Indicators (KPIs)\n"
                f"{kpis}\n"
            )
            path.write_text(content, encoding="utf-8")


def load_linked_skill_excerpt(skill_name: str, max_chars: int = 1200) -> str:
    """Load an excerpt of an installed .agents/skills/<name>/SKILL.md file if present."""
    skill_file = SKILLS_DIR / skill_name / "SKILL.md"
    if not skill_file.exists():
        return ""
    text = skill_file.read_text(encoding="utf-8", errors="ignore")
    return text[:max_chars]
