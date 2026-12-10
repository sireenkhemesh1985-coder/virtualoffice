"""Social Media Intelligence (Metricool + Public Channels), Weighted Strategy Engine, and Sales Conversion CRM Attribution."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import urlencode

import httpx

from app.config import DATA_DIR
from app.db.database import utc_now
from app.db.repository import Repository
from app.db.zeus_loader import get_zeus_sales_analytics
from app.services.social_audit import ZEUS_SOCIAL_CHANNELS
from app.services.zeus_product_kb import load_six_products_kb

CONVERSION_LEDGER_PATH = DATA_DIR / "zeus_bioscience" / "conversion_attribution.json"

DEFAULT_SCORING_WEIGHTS: dict[str, float] = {
    "audience_fit": 0.25,
    "commercial_intent": 0.30,
    "scientific_evidence": 0.20,
    "regulatory_safety": 0.15,
    "production_feasibility": 0.10,
}


async def fetch_social_intelligence_report() -> dict[str, Any]:
    """Pull authorized Metricool analytics when configured; otherwise report verified public baseline + explicit API gaps."""
    mc_token = os.getenv("METRICOOL_API_TOKEN", "").strip()
    mc_user = os.getenv("METRICOOL_USER_ID", "").strip()
    mc_blog = os.getenv("METRICOOL_BLOG_ID", "").strip()

    metricool_live: dict[str, Any] = {
        "connected": False,
        "status": "disconnected",
        "data": None,
        "note": "Configure METRICOOL_API_TOKEN, METRICOOL_USER_ID, and METRICOOL_BLOG_ID (or Metricool MCP) to unlock private post impressions, watch time, audience demographics, and optimal posting-hour heatmaps.",
    }

    if mc_token and mc_user and mc_blog:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    "https://app.metricool.com/api/admin/simpleProfiles",
                    params={"userId": mc_user, "blogId": mc_blog},
                    headers={"X-Mc-Auth": mc_token},
                )
                if resp.status_code == 200:
                    metricool_live = {
                        "connected": True,
                        "status": "connected",
                        "data": resp.json(),
                        "note": "Live Metricool profile & analytics feed active.",
                    }
                else:
                    metricool_live["status"] = f"http_{resp.status_code}"
                    metricool_live["note"] = f"Metricool endpoint returned HTTP {resp.status_code}; verify token/blogId."
        except Exception as exc:
            metricool_live["status"] = "error"
            metricool_live["note"] = f"Metricool connection failed ({type(exc).__name__})."

    return {
        "generated_at": utc_now(),
        "metricool": metricool_live,
        "verified_public_channels": ZEUS_SOCIAL_CHANNELS,
        "industry_trends_and_benchmarks": [
            {
                "topic": "Electronic Witnessing & PGT-A Biopsy Chain-of-Custody",
                "relevance": "High (Embryologists & Clinic Directors)",
                "evidence": "YouTube public data shows ZEUS Mismatch Blocker (442 views) & Piezo Pulse (543 views) outperform general corporate clips (43 views) by >10x.",
            },
            {
                "topic": "Cold-Chain Shelf-Life & Lyophilized IVF Media Logistics",
                "relevance": "High (International MedTech Distributors — MENA, Africa, CIS, APAC)",
                "evidence": "Solves 60-day liquid reagent customs expiry bottleneck with 1-year lyophilized stability.",
            },
            {
                "topic": "B2B Best Posting Windows (Industry Benchmark — Pending Metricool Live Heatmap)",
                "relevance": "Medium-High",
                "evidence": "Tuesday–Thursday 09:30–11:30 & 14:00–16:00 local clinic/procurement hours (labeled Benchmark Estimate until Metricool OAuth sync).",
            },
        ],
        "missing_data_and_api_limitations": [
            "Audience demographics (job titles, age, city breakdown): MISSING — requires LinkedIn Pages OAuth / Meta Graph Insights / Metricool MCP.",
            "Average video watch time & 3-second retention curves: MISSING — requires YouTube Analytics OAuth.",
            "Private competitor reach & conversion rates: UNAVAILABLE by law/API policy — only public post cadence & messaging themes analyzed.",
        ],
    }


def _compute_weighted_score(raw_scores: dict[str, int], weights: dict[str, float]) -> float:
    total_w = sum(max(0.0, float(v)) for v in weights.values()) or 1.0
    weighted = sum(float(raw_scores.get(k, 75)) * (max(0.0, float(weights.get(k, 0.0))) / total_w) for k in DEFAULT_SCORING_WEIGHTS)
    return round(weighted, 1)


def generate_dual_objective_strategy(
    target_country: str = "Algeria",
    custom_weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Generate Daily, Weekly & Monthly marketing strategies across Audience Growth and Sales Conversion before content creation."""
    weights = dict(DEFAULT_SCORING_WEIGHTS)
    if custom_weights:
        for k in DEFAULT_SCORING_WEIGHTS:
            if k in custom_weights:
                weights[k] = float(custom_weights[k])

    products = {p["product_id"]: p for p in load_six_products_kb()}
    country = target_country.strip() or "Algeria"

    blueprint_specs = [
        {
            "horizon": "Daily",
            "campaign_objective": "Audience Growth",
            "target_audience": "Senior Embryologists & ART Laboratory Directors",
            "target_country": country,
            "product": products["zeus_mismatch_blocker"]["name"],
            "product_id": "zeus_mismatch_blocker",
            "recommended_platform": "Instagram Reels + LinkedIn Native Video",
            "recommended_format": "9:16 Short-Form Lab-Safety Education Video (38s)",
            "rationale": "Scientific human-factors awareness on peak-hour manual double-witnessing interruptions attracts qualified embryologists without violating Turkish MoH/TİTCK Madde 15.",
            "hook": "8:30 AM. 6 oocyte pickups on the bench. Who is double-witnessing dish #4?",
            "key_message": "ISO 13485 digital chain-of-custody eliminates manual colleague call-out interruptions and logs every step.",
            "call_to_action": "Access the ART Lab Traceability Checklist via the verified HCP portal link in the first comment.",
            "expected_kpi_predicted": "PREDICTED (Not Actual): +1.5%–2.5% DM sends-per-reach & 15–30 qualified HCP profile visits",
            "raw_scores": {"audience_fit": 94, "commercial_intent": 76, "scientific_evidence": 90, "regulatory_safety": 96, "production_feasibility": 88},
            "evidence_and_confidence": "Grounded in kb_zeus_08 & YouTube Mismatch Blocker benchmark (442 views) | Confidence: 0.86",
        },
        {
            "horizon": "Daily",
            "campaign_objective": "Sales Conversion",
            "target_audience": "IVF Clinic Owners & PGT-A Biopsy Quality Managers",
            "target_country": country,
            "product": products["zeus_biopsafe"]["name"],
            "product_id": "zeus_biopsafe",
            "recommended_platform": "LinkedIn PDF Carousel + HCP Portal",
            "recommended_format": "6-Slide Technical PDF Carousel (4:5 / 1:1)",
            "rationale": "PGT-A labs face acute risk during embryo-to-PCR-tube transfer; BioPSafe's stereo-microscope tracking & automatic audit report directly drives technical demo inquiries.",
            "hook": "Standard witnessing stops at the culture dish. How do you verify 12 biopsied embryos across 12 PCR tubes?",
            "key_message": "Individual embryo-level chain-of-custody with dual trackball control and instant audit-ready biopsy reports.",
            "call_to_action": "Request a 15-minute HCP technical walkthrough via our UTM-tracked portal (First Comment).",
            "expected_kpi_predicted": "PREDICTED (Not Actual): 2–5 HCP brochure downloads & 1–2 qualified clinic demo requests",
            "raw_scores": {"audience_fit": 91, "commercial_intent": 93, "scientific_evidence": 88, "regulatory_safety": 94, "production_feasibility": 92},
            "evidence_and_confidence": "Grounded in kb_zeus_08 (BioPSafe specs) | Confidence: 0.85",
        },
        {
            "horizon": "Weekly",
            "campaign_objective": "Sales Conversion",
            "target_audience": "International MedTech Importers & IVF Consumables Distributors",
            "target_country": country,
            "product": products["zeus_piezo_pulse"]["name"],
            "product_id": "zeus_piezo_pulse",
            "recommended_platform": "LinkedIn Video + YouTube Walkthrough (EN/FR/AR Dubbed)",
            "recommended_format": "16:9 Benchtop Walkthrough + Downloadable Product Brochure PDF",
            "rationale": "1-Year Lyophilized Electroliquid removes 60-day cold-chain customs expiry risk — the #1 commercial lever for signing regional distributors.",
            "hook": "When a liquid ART reagent expires in 60 days, a 3-week customs hold destroys half your margin.",
            "key_message": "ZPS 26 + 1-Year Lyophilized Electroliquid with MEA >= 80% QC and EN/FR/TR manuals ready for regulatory filing.",
            "call_to_action": "Apply for the Regional Distributor & Regulatory Dossier Pack (UTM link in First Comment).",
            "expected_kpi_predicted": "PREDICTED (Not Actual): 1–3 qualified regional distributor inquiries per campaign cycle",
            "raw_scores": {"audience_fit": 92, "commercial_intent": 96, "scientific_evidence": 94, "regulatory_safety": 92, "production_feasibility": 84},
            "evidence_and_confidence": "Grounded in kb_zeus_07/08 & ZPS 26 ERP sales ($165k JO/IQ, $72k QA) | Confidence: 0.91",
        },
        {
            "horizon": "Weekly",
            "campaign_objective": "Audience Growth",
            "target_audience": "Cryo-Bank Managers & Reproductive Medicine Specialists",
            "target_country": country,
            "product": products["zeus_smart_cryotools"]["name"],
            "product_id": "zeus_smart_cryotools",
            "recommended_platform": "Instagram Saveable Carousel + YouTube Short",
            "recommended_format": "5-Slide Scientific Infographic Carousel",
            "rationale": "Cryo-tank capacity bottlenecks are universal in growing IVF clinics; educational storage-efficiency benchmarks earn high saves.",
            "hook": "Running out of liquid nitrogen tank space without room for another dewar?",
            "key_message": "Digital cryo-barcoding and structured goblet architecture optimize tank capacity up to 4x with full traceability.",
            "call_to_action": "Save this Cryo-Bank Audit Checklist & view technical manuals on zeusbioscience.com (HCP Portal).",
            "expected_kpi_predicted": "PREDICTED (Not Actual): >3% save-to-reach rate & qualified cryo-lab follower growth",
            "raw_scores": {"audience_fit": 88, "commercial_intent": 82, "scientific_evidence": 86, "regulatory_safety": 95, "production_feasibility": 90},
            "evidence_and_confidence": "Grounded in kb_zeus_08 (Smart Cryo-Tools) | Confidence: 0.83",
        },
        {
            "horizon": "Monthly",
            "campaign_objective": "Audience Growth",
            "target_audience": "Global IVF KOLs, Congress Attendees (ESHRE / MEFS / ÜTCD) & Hospital Directors",
            "target_country": country,
            "product": "ZEUS Full ISO 13485 IVF Laboratory Ecosystem",
            "product_id": "zeus_piezo_pulse",
            "recommended_platform": "YouTube 16:9 Hero + LinkedIn Executive Advocacy + Exhibition Poster",
            "recommended_format": "60s Ankara R&D Cleanroom Documentary + Closed HCP Live Webinar",
            "rationale": "100% TİTCK-safe corporate R&D & ISO 13485 engineering authority funnels attendees into a registration-gated HCP webinar where technical workflows can be demonstrated legally.",
            "hook": "In reproductive biotechnology, precision is measured in microseconds and micrometers.",
            "key_message": "Inside ZEUS Bioscience's ISO 13485:2016 R&D center — engineering safety and traceability across 20+ countries.",
            "call_to_action": "Register for our monthly Closed HCP Embryology Quality Webinar (UTM-tracked registration).",
            "expected_kpi_predicted": "PREDICTED (Not Actual): 20–50 verified HCP webinar registrants & 3–6 SQL pipeline opportunities",
            "raw_scores": {"audience_fit": 95, "commercial_intent": 89, "scientific_evidence": 92, "regulatory_safety": 99, "production_feasibility": 80},
            "evidence_and_confidence": "Grounded in kb_zeus_07 (ISO 13485:2016 / CE) & TİTCK Madde 15 compliance | Confidence: 0.90",
        },
    ]

    recommendations: list[dict[str, Any]] = []
    for item in blueprint_specs:
        score = _compute_weighted_score(item["raw_scores"], weights)
        rec = dict(item)
        rec["opportunity_score"] = score
        recommendations.append(rec)

    recommendations.sort(key=lambda r: r["opportunity_score"], reverse=True)
    return {
        "generated_at": utc_now(),
        "target_country": country,
        "scoring_weights_applied": weights,
        "note_predicted_vs_actual": "All Expected KPIs below are PREDICTED targets based on workspace priors, never reported as actual historical results.",
        "recommendations": recommendations,
    }


def build_utm_link(
    base_url: str,
    utm_source: str,
    utm_medium: str,
    utm_campaign: str,
    utm_content: str,
) -> str:
    clean_base = (base_url.strip() or "https://zeusbioscience.com/").rstrip("/") + "/"
    params = urlencode({
        "utm_source": utm_source.strip().lower().replace(" ", "_"),
        "utm_medium": utm_medium.strip().lower().replace(" ", "_"),
        "utm_campaign": utm_campaign.strip().lower().replace(" ", "_"),
        "utm_content": utm_content.strip().lower().replace(" ", "_"),
    })
    return f"{clean_base}?{params}"


def _load_conversion_ledger() -> list[dict[str, Any]]:
    if CONVERSION_LEDGER_PATH.exists():
        try:
            data = json.loads(CONVERSION_LEDGER_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def record_sales_conversion_event(
    repo: Repository,
    company_id: str,
    event_type: str,
    account_name: str,
    contact_name: str,
    contact_role: str,
    country: str,
    product_id: str,
    utm_source: str,
    utm_campaign: str,
    estimated_deal_usd: float = 0.0,
    notes: str = "",
) -> dict[str, Any]:
    """Record a social-to-sales conversion event and sync it directly into the existing CRM & Leads table."""
    intent_by_type = {
        "distributor_application": 94,
        "demo_request": 90,
        "product_inquiry": 85,
        "brochure_download": 76,
        "website_inquiry": 74,
    }
    intent = intent_by_type.get(event_type, 78)
    fit = 88 if any(k in contact_role.lower() for k in ("embryolog", "director", "distributor", "doctor", "ivf")) else 78
    stage = "sql" if event_type in ("distributor_application", "demo_request") else "mql"

    crm_lead = repo.create_lead(
        company_id=company_id,
        account_name=account_name.strip() or f"{country} IVF Prospect",
        contact_name=contact_name.strip() or "HCP / Procurement Contact",
        contact_role=contact_role.strip() or "IVF Laboratory Director",
        region=country.strip() or "International",
        stage=stage,
        fit_score=fit,
        intent_score=intent,
        source=f"UTM:{utm_source}/{utm_campaign} ({event_type})",
        notes=f"Product: {product_id} | Est. Value: ${estimated_deal_usd:,.2f} | {notes}".strip(),
    )

    events = _load_conversion_ledger()
    record = {
        "event_id": f"conv_{len(events) + 1:04d}",
        "company_id": company_id,
        "event_type": event_type,
        "account_name": crm_lead["account_name"],
        "contact_role": crm_lead["contact_role"],
        "country": crm_lead["region"],
        "product_id": product_id,
        "utm_source": utm_source,
        "utm_campaign": utm_campaign,
        "estimated_deal_usd": round(float(estimated_deal_usd), 2),
        "crm_lead_id": crm_lead["id"],
        "crm_stage": stage,
        "created_at": utc_now(),
    }
    events.append(record)
    CONVERSION_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONVERSION_LEDGER_PATH.write_text(json.dumps(events, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"conversion_event": record, "crm_lead": crm_lead}


def get_conversion_analytics(repo: Repository, company_id: str) -> dict[str, Any]:
    """Summarize actual recorded UTM conversions, CRM pipeline leads, and verified ZEUS ERP revenue."""
    events = [e for e in _load_conversion_ledger() if e.get("company_id") == company_id]
    leads = repo.list_leads(company_id)
    erp_sales = get_zeus_sales_analytics()

    by_type: dict[str, int] = {}
    by_source: dict[str, int] = {}
    attributed_pipeline_usd = 0.0
    for ev in events:
        et = str(ev.get("event_type", "inquiry"))
        src = str(ev.get("utm_source", "direct"))
        by_type[et] = by_type.get(et, 0) + 1
        by_source[src] = by_source.get(src, 0) + 1
        attributed_pipeline_usd += float(ev.get("estimated_deal_usd", 0.0))

    return {
        "data_integrity_label": "ACTUAL RECORDED CRM & ERP DATA (Zero Fabricated Social Conversions)",
        "total_crm_leads": len(leads),
        "qualified_sql_or_high_fit_leads": sum(1 for l in leads if int(l.get("fit_score", 0)) >= 82),
        "recorded_utm_conversions": len(events),
        "conversions_by_type": by_type,
        "conversions_by_utm_source": by_source,
        "attributed_pipeline_usd": round(attributed_pipeline_usd, 2),
        "verified_historical_erp_revenue_usd": erp_sales.get("total_revenue_usd", 0.0) if erp_sales.get("available") else 0.0,
        "recent_events": list(reversed(events[-15:])),
    }
