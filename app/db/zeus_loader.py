"""Loader for real ZEUS Bioscience & Gen-Sa dataset from Global-dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from app.config import DATA_DIR
from app.db.database import db_session, utc_now

ZEUS_DIR = DATA_DIR / "zeus_bioscience"
SALES_CSV = ZEUS_DIR / "Zeus_Sales_Export_2026-11-03.csv"
AUDIT_JSON = ZEUS_DIR / "social_media_audit_state.json"


def get_zeus_sales_analytics() -> dict[str, Any]:
    """Compute real aggregated sales metrics directly from Zeus_Sales_Export_2026-11-03.csv."""
    if not SALES_CSV.exists():
        return {"available": False, "reason": "Zeus_Sales_Export_2026-11-03.csv not found"}

    df = pd.read_csv(SALES_CSV)
    by_country = (
        df.groupby("Country")["Amount (USD)"]
        .sum()
        .sort_values(ascending=False)
        .head(8)
        .round(2)
        .to_dict()
    )
    by_product = (
        df.groupby("Product")["Amount (USD)"]
        .sum()
        .sort_values(ascending=False)
        .head(6)
        .round(2)
        .to_dict()
    )
    return {
        "available": True,
        "source_file": str(SALES_CSV.name),
        "line_items": int(len(df)),
        "unique_invoices": int(df["Invoice"].nunique()),
        "unique_accounts": int(df["Company"].nunique()),
        "total_revenue_usd": round(float(df["Amount (USD)"].sum()), 2),
        "by_country_usd": by_country,
        "by_product_usd": by_product,
    }


def ensure_zeus_workspace(db_path: Path | None = None) -> bool:
    """Idempotently seed the isolated ZEUS Bioscience workspace with real repository data."""
    if not ZEUS_DIR.exists():
        return False

    now = utc_now()
    sales = get_zeus_sales_analytics()

    with db_session(db_path) as conn:
        exists = conn.execute("SELECT id FROM companies WHERE id = 'comp_zeus'").fetchone()
        if exists:
            conn.execute(
                "UPDATE companies SET website = ? WHERE id = 'comp_zeus'",
                ("https://zeusbioscience.com/",),
            )
            extra_kb = [
                (
                    "kb_zeus_07",
                    "comp_zeus",
                    "compliance",
                    "Official Website Documentation, Certificates & Multilingual Manuals (zeusbioscience.com)",
                    "Official website: https://zeusbioscience.com/. Support & documentation portal organized by product line (Pulse Stimulator, Mismatch Blocker, BioPSafe, Smart Cryo-Tools, Time-Lapse). Available assets: CE attestations, EMC & LVD conformity certificates, ISO 13485:2016, ISO 14001, ISO 45001 certificates; User Manuals & operating guidelines in English (EN), French (FR), and Turkish (TR) — directly accelerating Francophone market entry (Algeria, Morocco, Tunisia, Belgium, France); QC Test Reports including Bacterial Endotoxin (LAL), sterility reports, Standard Mouse Embryo Assay (MEA) reports, MSDS for Electroliquid & Electrodish; and peer-reviewed scientific publications on piezo-electric Artificial Oocyte Activation (AOA).",
                    json.dumps({"website": "https://zeusbioscience.com/", "languages": ["EN", "FR", "TR"], "iso": ["ISO 13485:2016", "ISO 14001", "ISO 45001"]}),
                ),
                (
                    "kb_zeus_08",
                    "comp_zeus",
                    "product",
                    "Full 5-Product Ecosystem & Video Library (zeusbioscience.com)",
                    "ZEUS Bioscience offers a 5-pillar IVF lab ecosystem beyond ZPS 26: (1) ZEUS Pulse Stimulator (ZPS 26) + 1-Year Lyophilized Electroliquid + Electrodish for AOA/TFF/severe male factor/ROSI; (2) ZEUS Black-Box BioPSafe — embryo biopsy & PCR-tube traceability down to individual embryo/biopsy level with real-time stereo-microscope tracking, dual trackball control, and automatic report printing; (3) ZEUS Mismatch Blocker — digital witnessing system preventing gamete/sample mix-ups; (4) ZEUS Smart Cryo-Tools — digital cryopreservation with up to 4x storage efficiency, cryo-resistant barcodes, and in-tank traceability; (5) Time-Lapse Systems for embryo development monitoring. Official YouTube & website demo videos exist for BioPSafe Overview, Pulse Stimulator Walkthrough (incl. lyophilized Electroliquid prep), and Smart Cryo-Tools Demo — ideal as ungated/gated sales enablement assets in distributor & clinic outreach.",
                    json.dumps({"website": "https://zeusbioscience.com/", "product_lines": ["ZPS 26", "BioPSafe", "Mismatch Blocker", "Smart Cryo-Tools", "Time-Lapse"]}),
                ),
            ]
            for did, cid, cat, title, content, meta in extra_kb:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO knowledge_documents (id, company_id, category, title, content, metadata_json, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (did, cid, cat, title, content, meta, now),
                )
            return True

        conn.execute(
            """
            INSERT INTO companies (id, name, industry, is_medtech, website, primary_markets, objectives, brand_voice, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "comp_zeus",
                "ZEUS Bioscience",
                "MedTech / ART & IVF Laboratory Innovations",
                1,
                "https://zeusbioscience.com/",
                json.dumps([
                    "Turkey", "Jordan-Iraq (JO/IQ)", "South Korea", "Qatar (QA)",
                    "Saudi Arabia (KSA)", "Kuwait", "Bulgaria", "Ukraine", "Oman",
                    "Belgium", "Albania", "Syria", "Nigeria", "Slovakia", "Azerbaijan",
                    "United Kingdom", "Philippines", "UAE", "Kazakhstan", "Algeria (DZ)",
                ]),
                json.dumps([
                    "Expand Piezo Pulse (ZPS 26) & 1-Year Lyophilized Powder across MENA/Algeria tenders",
                    "Remediate KSA distributor churn (AMS 2027 addendum) and protect Qatar 50% penetration",
                    "Execute LinkedIn 'PROTOCOL' B2B lead loop and YouTube Masterclass funnel under EU MDR Class IIa rules",
                ]),
                json.dumps({
                    "tone": "Scientific, clinical-embryology precise, CE/MDR compliant, executive B2B",
                    "avoid": ["unverified clinical superiority claims", "off-label AOA claims", "mixing Jordan JFDA and Iraq KIMADIA regulatory entities"],
                }),
                now,
            ),
        )

        kb_docs = [
            (
                "kb_zeus_01",
                "comp_zeus",
                "product",
                "ZEUS Product Portfolio (ZPS 26 & Consumables)",
                "Core devices & consumables: ZEUS Pulse Stimulator (ZPS 26) for Assisted Oocyte Activation (AOA) / Total Fertilization Failure (TFF), Electro Dish (1x2), 1-Year Shelf-Life Lyophilized Electroliquid Powder (upgraded from 2-month liquid media), ZEUS Mismatch Blocker (electronic witnessing), BioPSafe (embryo biopsy traceability), and Smart CryoTools. EU MDR 2017/745 Class IIa CE certified.",
                json.dumps({"classification": "EU MDR 2017/745 Class IIa", "source": "README.md & MedTech_Evidence_Checklist_Dossier_4Markets.md"}),
            ),
            (
                "kb_zeus_02",
                "comp_zeus",
                "pricing",
                "ZEUS Contractual Transfer Pricing & Freight Break-Even",
                "Contractual hardware unit price: $6,500–$9,000 USD; consumable activation kits: $80–$120 USD (DDP/FOB). Freight break-even order quantity (BE_qty) keeps logistics under 8% of shipment value. Customs duty ranges from 0% (EU) up to 15% (Levant) with 2–35 day clearance lead times.",
                json.dumps({"currency": "USD", "source": "MedTech_Evidence_Checklist_Dossier_4Markets.md"}),
            ),
            (
                "kb_zeus_03",
                "comp_zeus",
                "distributor",
                "4-Market Audited Distributor Footprint",
                "1) Jordan-Iraq (JO/IQ): SIRIUS PHARM COMPANY — 18 Piezo Pulse units, $165,254.19 across 113 audited invoices (sovereign separation required between Jordan JFDA and Iraq KIMADIA). 2) Qatar (QA): INTERNATIONAL TECHNICAL LEGACY (ITL) — 4 units across 8 national IVF centers (50.0% penetration), $72,867.07 across 28 invoices (Agreement ZEUS-AGR-ITL-2026). 3) Saudi Arabia (SA): ASSISTED MEDICAL SOLUTION EST (AMS) — 3 units, $29,500.00 across 10 invoices, 2026 churn anomaly with 2027 remediation addendum. 4) Algeria (DZ): Prospective market — 32 licensed IVF clinics, ~14,000 annual cycles, zero historical ERP sales.",
                json.dumps({"dossier_ref": "ZEUS-DOSSIER-EVID-2026-4MKT"}),
            ),
            (
                "kb_zeus_04",
                "comp_zeus",
                "historical_data",
                "Audited ERP Sales Summary (2020–2026-11-03)",
                f"From {sales.get('source_file')}: {sales.get('line_items')} line items across {sales.get('unique_invoices')} unique invoices and {sales.get('unique_accounts')} accounts totaling ${sales.get('total_revenue_usd'):,.2f} USD. Top markets: Turkey ($513,644.58), Jordan-Iraq ($175,840.02), South Korea ($53,250.00), Qatar ($42,700.00), Saudi Arabia ($29,200.00). Top products: ZPS 26 ($541,212.24) and Electro Dish 1x2 ($311,552.86).",
                json.dumps(sales),
            ),
            (
                "kb_zeus_05",
                "comp_zeus",
                "compliance",
                "EU MDR Class IIa & MEA Quality Governance",
                "Mandatory Mouse Embryo Assay (MEA) QC: 1-cell mouse embryos cultured to blastocyst stage at 96 hours (>=80% passing threshold). Strictly enforce sovereign separation between Jordan (JFDA) and Iraq (KIMADIA). All clinical TFF/AOA claims require documented dossier evidence and Regulatory/Embryology consensus.",
                json.dumps({"mandatory_review": True, "mea_threshold": ">=80% at 96h"}),
            ),
            (
                "kb_zeus_06",
                "comp_zeus",
                "target_market",
                "Full 20-Market Tiered Portfolio & Weak-Market Recovery Strategy",
                "Tier 1 Strongholds: Turkey ($513,644.58, 673 invoices), Jordan-Iraq ($175,840.02). Tier 2 Mid-Market: South Korea ($53,250), Qatar ($42,700), Saudi Arabia ($29,200), Kuwait ($22,750), Bulgaria ($19,330), Ukraine ($16,680), Oman ($14,804), Belgium ($14,041), Albania ($13,240). Tier 3 Weak/Under-penetrated Markets requiring recovery strategy: Syria ($9,620), Nigeria ($5,000), Slovakia ($2,200), Azerbaijan ($1,769 across 20 consumable-heavy invoices — upsell ZPS 26 hardware), United Kingdom ($1,440 — post-Brexit UKCA evaluation), Philippines ($847), UAE ($110 — high-potential GCC gap), Kazakhstan ($80). Tier 4 Prospective: Algeria (32 IVF clinics, ~14,000 cycles).",
                json.dumps({"total_markets": 20, "source": "Zeus_Sales_Export_2026-11-03.csv + MedTech_Evidence_Checklist_Dossier_4Markets.md"}),
            ),
            (
                "kb_zeus_07",
                "comp_zeus",
                "compliance",
                "Official Website Documentation, Certificates & Multilingual Manuals (zeusbioscience.com)",
                "Official website: https://zeusbioscience.com/. Support & documentation portal organized by product line (Pulse Stimulator, Mismatch Blocker, BioPSafe, Smart Cryo-Tools, Time-Lapse). Available assets: CE attestations, EMC & LVD conformity certificates, ISO 13485:2016, ISO 14001, ISO 45001 certificates; User Manuals & operating guidelines in English (EN), French (FR), and Turkish (TR) — directly accelerating Francophone market entry (Algeria, Morocco, Tunisia, Belgium, France); QC Test Reports including Bacterial Endotoxin (LAL), sterility reports, Standard Mouse Embryo Assay (MEA) reports, MSDS for Electroliquid & Electrodish; and peer-reviewed scientific publications on piezo-electric Artificial Oocyte Activation (AOA).",
                json.dumps({"website": "https://zeusbioscience.com/", "languages": ["EN", "FR", "TR"], "iso": ["ISO 13485:2016", "ISO 14001", "ISO 45001"]}),
            ),
            (
                "kb_zeus_08",
                "comp_zeus",
                "product",
                "Full 5-Product Ecosystem & Video Library (zeusbioscience.com)",
                "ZEUS Bioscience offers a 5-pillar IVF lab ecosystem beyond ZPS 26: (1) ZEUS Pulse Stimulator (ZPS 26) + 1-Year Lyophilized Electroliquid + Electrodish for AOA/TFF/severe male factor/ROSI; (2) ZEUS Black-Box BioPSafe — embryo biopsy & PCR-tube traceability down to individual embryo/biopsy level with real-time stereo-microscope tracking, dual trackball control, and automatic report printing; (3) ZEUS Mismatch Blocker — digital witnessing system preventing gamete/sample mix-ups; (4) ZEUS Smart Cryo-Tools — digital cryopreservation with up to 4x storage efficiency, cryo-resistant barcodes, and in-tank traceability; (5) Time-Lapse Systems for embryo development monitoring. Official YouTube & website demo videos exist for BioPSafe Overview, Pulse Stimulator Walkthrough (incl. lyophilized Electroliquid prep), and Smart Cryo-Tools Demo — ideal as ungated/gated sales enablement assets in distributor & clinic outreach.",
                json.dumps({"website": "https://zeusbioscience.com/", "product_lines": ["ZPS 26", "BioPSafe", "Mismatch Blocker", "Smart Cryo-Tools", "Time-Lapse"]}),
            ),
        ]

        for did, cid, cat, title, content, meta in kb_docs:
            conn.execute(
                """
                INSERT INTO knowledge_documents (id, company_id, category, title, content, metadata_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (did, cid, cat, title, content, meta, now),
            )

        # Real distributors & prospective markets in CRM Leads
        zeus_leads = [
            ("lead_zeus_01", "comp_zeus", "SIRIUS PHARM COMPANY", "Regional Regulatory & Commercial Lead", "Exclusive Distributor (JO/IQ)", "Jordan-Iraq", "customer", 95, 85, "erp:Zeus_Sales_Export_2026-11-03.csv", "18 Piezo Pulse units; $165,254.19 audited revenue; JFDA & KIMADIA sovereign separation."),
            ("lead_zeus_02", "comp_zeus", "INTERNATIONAL TECHNICAL LEGACY (ITL)", "Qatar Medical Division", "Exclusive Distributor (QA)", "Qatar", "customer", 92, 80, "dossier:ZEUS-AGR-ITL-2026", "4 units across 8 national IVF centers (50% penetration); $72,867.07 audited revenue."),
            ("lead_zeus_03", "comp_zeus", "ASSISTED MEDICAL SOLUTION EST (AMS)", "KSA Channel Partner", "Authorized Distributor (SA)", "Saudi Arabia", "opportunity", 84, 55, "dossier:ZEUS-DOSSIER-EVID-2026-4MKT", "3 units; $29,500.00 audited revenue; 2026 churn remediation & 2027 addendum in progress."),
            ("lead_zeus_04", "comp_zeus", "Algeria National IVF Tender Consortium", "Embryology & Procurement Leads", "Target Tender Distributor", "Algeria (DZ)", "mql", 88, 60, "dossier:ZEUS-DOSSIER-EVID-2026-4MKT", "Prospective market: 32 licensed IVF clinics, ~14,000 annual cycles, zero historical ERP sales."),
        ]
        conn.executemany(
            """
            INSERT INTO leads (id, company_id, account_name, contact_name, contact_role, region, stage, fit_score, intent_score, source, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [(*row, now) for row in zeus_leads],
        )

        # Real pending tasks from social_media_audit_state.json staged in Content Calendar
        if AUDIT_JSON.exists():
            audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
            pending_items = [c for c in audit.get("checklist", []) if not c.get("done")][:4]
            for idx, item in enumerate(pending_items, start=1):
                conn.execute(
                    """
                    INSERT INTO content_calendar (id, company_id, platform, title, body, scheduled_date, status, compliance_status, created_by_agent, created_at)
                    VALUES (?, 'comp_zeus', ?, ?, ?, ?, 'pending_approval', 'medtech_review_required', 'social_media', ?)
                    """,
                    (
                        f"cal_zeus_0{idx}",
                        item.get("platform", "LinkedIn").lower(),
                        item.get("text", "Social Action"),
                        f"Sourced from social_media_audit_state.json ({item.get('id')}). Requires EU MDR Class IIa & executive sign-off before publishing.",
                        f"2026-12-{10 + idx:02d}",
                        now,
                    ),
                )
    return True


MARKET_COORDS_AND_STRATEGIES: dict[str, dict[str, Any]] = {
    "Turkey": {"lat": 39.0, "lon": 35.2, "tier": "Tier 1 (Stronghold)", "strategy": "Defend 29-account base; cross-sell Mismatch Blocker & BioPSafe.", "owner": "Sireen & Adrian"},
    "Jordan-Iraq": {"lat": 32.0, "lon": 38.5, "tier": "Tier 1 (Stronghold)", "strategy": "Shared Sirius Pharm exclusivity ($175,840.02 JO/IQ); maintain high volume while enforcing JFDA / KIMADIA sovereign separation.", "owner": "Adrian & Charlotte"},
    "Iraq": {"lat": 33.3, "lon": 44.4, "tier": "Tier 1 (Stronghold)", "strategy": "High-performing market via shared Jordan/Iraq distributor Sirius Pharm ($175,840.02 JO/IQ combined); enforce KIMADIA regulatory separation.", "owner": "Adrian & Charlotte"},
    "South Korea": {"lat": 36.5, "lon": 127.8, "tier": "Tier 2 (Mid-Market)", "strategy": "Expand 1-Year Lyophilized Powder recurring pull-through.", "owner": "Adrian & James"},
    "Qatar": {"lat": 25.3, "lon": 51.2, "tier": "Tier 2 (Mid-Market)", "strategy": "Maintain ITL 50% center penetration (4/8 clinics) via annual kit quotas.", "owner": "Adrian"},
    "Saudi Arabia": {"lat": 24.0, "lon": 45.0, "tier": "Tier 2 (Remediation)", "strategy": "Execute AMS 2027 contract remediation addendum & SFDA MDNR compliance.", "owner": "Adrian & Charlotte"},
    "Kuwait": {"lat": 29.3, "lon": 47.5, "tier": "Tier 2 (Mid-Market)", "strategy": "Convert single-account base into multi-clinic distributor agreement.", "owner": "Emma & Adrian"},
    "Bulgaria": {"lat": 42.7, "lon": 25.5, "tier": "Tier 2 (Mid-Market)", "strategy": "Leverage EU MDR Class IIa 0% tariff for Balkan IVF clinic expansion.", "owner": "Daniel & Adrian"},
    "Ukraine": {"lat": 49.0, "lon": 32.0, "tier": "Tier 2 (Mid-Market)", "strategy": "Maintain prepaid/FOB terms and consumable continuity for 2 accounts.", "owner": "Adrian & James"},
    "Oman": {"lat": 21.5, "lon": 56.0, "tier": "Tier 2 (Mid-Market)", "strategy": "Bundle ZPS 26 + 1-Year Lyophilized Powder for GCC hospital tenders.", "owner": "Adrian"},
    "Belgium": {"lat": 50.8, "lon": 4.5, "tier": "Tier 2 (Mid-Market)", "strategy": "Use EU reference site for Benelux clinical embryology workshops.", "owner": "Sophia & Olivia"},
    "Albania": {"lat": 41.1, "lon": 20.1, "tier": "Tier 2 (Mid-Market)", "strategy": "Sustained consumable replenishment across 8-invoice clinic relationship.", "owner": "James & Emma"},
    "UAE": {"lat": 24.4, "lon": 54.4, "tier": "Tier 2 (Mid-Market)", "strategy": "CEO confirmed 3 devices + consumables (ERP shows $110 direct Fakih IVF/Mikrogen); reconcile intermediary ERP attribution & drive recurring kit pull-through.", "owner": "James, Adrian & Ethan"},
    "Syria": {"lat": 35.0, "lon": 38.5, "tier": "Tier 3 (Weak Market)", "strategy": "Strict prepayment + BE_qty freight threshold (>8% cap) via regional hub.", "owner": "Adrian & Charlotte"},
    "Nigeria": {"lat": 9.1, "lon": 8.7, "tier": "Tier 3 (Weak Market)", "strategy": "Appoint vetted West Africa sub-distributor with cold-chain/BE_qty minimums.", "owner": "Adrian & Emma"},
    "Slovakia": {"lat": 48.7, "lon": 19.7, "tier": "Tier 3 (Weak Market)", "strategy": "Activate EU MDR Class IIa direct outreach to Bratislava/Kosice IVF clinics.", "owner": "Noah & Mia"},
    "Azerbaijan": {"lat": 40.1, "lon": 47.5, "tier": "Tier 3 (Weak Market)", "strategy": "20 consumable invoices with stalled CapEx -> pitch ZPS 26 hardware upsell bundle.", "owner": "Adrian & Emma"},
    "United Kingdom": {"lat": 54.0, "lon": -2.0, "tier": "Tier 3 (Weak Market)", "strategy": "Complete UKCA/MHRA regulatory check then run LinkedIn KOL & embryology outreach.", "owner": "Charlotte & Ethan"},
    "Philippines": {"lat": 12.8, "lon": 121.8, "tier": "Tier 3 (Weak Market)", "strategy": "Digital-first YouTube/LinkedIn clinical onboarding + SEA distributor RFP.", "owner": "Isabella & Adrian"},
    "Kazakhstan": {"lat": 48.0, "lon": 67.0, "tier": "Tier 3 (Weak Market)", "strategy": "CIS regional distributor qualification bundled with Azerbaijan outreach.", "owner": "Daniel & Adrian"},
    "Algeria": {"lat": 28.0, "lon": 2.6, "tier": "Tier 4 (Prospective)", "strategy": "Target 32 licensed IVF clinics (~14,000 cycles) with French/English tender dossier.", "owner": "Daniel, Adrian & Charlotte"},
}


def get_zeus_market_portfolio() -> list[dict[str, Any]]:
    """Return all 20 ZEUS Bioscience markets with real ERP revenue, coordinates, tier, and strategy."""
    stats: dict[str, dict[str, Any]] = {}
    if SALES_CSV.exists():
        df = pd.read_csv(SALES_CSV)
        grouped = df.groupby("Country").agg(
            revenue_usd=("Amount (USD)", "sum"),
            invoices=("Invoice", "nunique"),
            accounts=("Company", "nunique"),
        )
        for country, row in grouped.iterrows():
            stats[str(country)] = {
                "revenue_usd": round(float(row["revenue_usd"]), 2),
                "invoices": int(row["invoices"]),
                "accounts": int(row["accounts"]),
            }

    portfolio = []
    for country, meta in MARKET_COORDS_AND_STRATEGIES.items():
        s = stats.get(country, {"revenue_usd": 0.0, "invoices": 0, "accounts": 0})
        portfolio.append({
            "country": country,
            "lat": meta["lat"],
            "lon": meta["lon"],
            "tier": meta["tier"],
            "revenue_usd": s["revenue_usd"],
            "invoices": s["invoices"],
            "accounts": s["accounts"],
            "strategy": meta["strategy"],
            "owner": meta["owner"],
        })
    return sorted(portfolio, key=lambda x: x["revenue_usd"], reverse=True)
