"""SQLite database initialization, schema migration, and multi-company KB seeding."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import DATA_DIR, SCHEMA_PATH, settings


def utc_now() -> str:
    """Return ISO-8601 UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys and Row factory enabled."""
    target = db_path or settings.db_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that commits on success and rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Apply relational schema and seed initial isolated company workspaces if empty."""
    ddl = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_session(db_path) as conn:
        conn.executescript(ddl)
        count = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
        if count == 0:
            _seed_initial_workspaces(conn)


def _seed_initial_workspaces(conn: sqlite3.Connection) -> None:
    """Seed two isolated company workspaces (MedTech + B2B SaaS) for immediate operational use."""
    now = utc_now()
    companies = [
        (
            "comp_mednova",
            "MedNova Diagnostics",
            "MedTech / Point-of-Care Diagnostics",
            1,
            "https://mednova-diagnostics.example.com",
            json.dumps(["DACH (Germany, Switzerland, Austria)", "Nordics", "UK"]),
            json.dumps([
                "Expand hospital & clinical lab distributor network in DACH",
                "Increase qualified clinical lab MQLs by 35% in Q1-Q2",
                "Maintain 100% MDR/IVDR regulatory compliance across all marketing claims",
            ]),
            json.dumps({
                "tone": "Clinical, evidence-based, authoritative, precise",
                "avoid": ["unverified cure claims", "superlatives without peer-reviewed citations", "casual slang"],
            }),
            now,
        ),
        (
            "comp_cloudledger",
            "CloudLedger Ops",
            "B2B FinOps SaaS",
            0,
            "https://cloudledger.example.com",
            json.dumps(["United States", "United Kingdom", "Canada"]),
            json.dumps([
                "Grow mid-market CFO & VP Engineering pipeline",
                "Improve AI search (GEO) citation share for cloud cost governance queries",
            ]),
            json.dumps({
                "tone": "Clear, analytical, ROI-focused, executive-ready",
                "avoid": ["vague hype", "unsubstantiated savings percentages"],
            }),
            now,
        ),
    ]
    conn.executemany(
        """
        INSERT INTO companies (id, name, industry, is_medtech, website, primary_markets, objectives, brand_voice, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        companies,
    )

    kb_docs = [
        (
            "kb_med_01",
            "comp_mednova",
            "product",
            "CardioScreen Rapid Analyzer",
            "Point-of-care immunoassay analyzer for troponin-I and BNP triage in emergency departments. CE-IVD marked under EU IVDR. Turnaround time: 12 minutes per cartridge (internal validation study MN-2025-04, n=420).",
            json.dumps({"sku": "CS-400", "regulatory_class": "IVDR Class C"}),
            now,
        ),
        (
            "kb_med_02",
            "comp_mednova",
            "pricing",
            "MedNova Pricing & Distributor Margin Policy",
            "Analyzer list price: EUR 18,500; test cartridges: EUR 24/unit in boxes of 50. Authorized regional distributors receive 22%-28% tier margin based on annual volume commitments. Public discounts >10% require CMO + Finance approval.",
            json.dumps({"currency": "EUR"}),
            now,
        ),
        (
            "kb_med_03",
            "comp_mednova",
            "competitor",
            "DACH Diagnostic Competitors",
            "Primary competitors in DACH POC cardiac diagnostics: Roche cobas h 232 (incumbent hospital contracts), Abbott i-STAT (broad menu, higher cartridge cost), Siemens Atellica VTLi (high-sensitivity troponin focus).",
            json.dumps({"region": "DACH"}),
            now,
        ),
        (
            "kb_med_04",
            "comp_mednova",
            "distributor",
            "Authorized & Target Distributors",
            "Active partner in Switzerland (Helvetia MedTech AG). Target expansion gaps in Bavaria, Baden-Wuerttemberg, and Austria (hospital procurement & laboratory supply groups).",
            json.dumps({"status": "active_and_target"}),
            now,
        ),
        (
            "kb_med_05",
            "comp_mednova",
            "compliance",
            "EU IVDR & Clinical Claim Governance",
            "All clinical sensitivity, specificity, or turnaround claims must cite a documented study ID and intended-use statement. Off-label use, diagnostic superiority claims without head-to-head RCTs, and unapproved patient testimonials are strictly prohibited.",
            json.dumps({"mandatory_review": True}),
            now,
        ),
        (
            "kb_cl_01",
            "comp_cloudledger",
            "product",
            "CloudLedger FinOps Platform",
            "Automated Kubernetes & multi-cloud unit-cost attribution platform for AWS, GCP, and Azure. Integrates via read-only IAM roles and billing exports.",
            json.dumps({"deployment": "SaaS"}),
            now,
        ),
        (
            "kb_cl_02",
            "comp_cloudledger",
            "pricing",
            "CloudLedger Pricing Tiers",
            "Growth tier: $1,200/month up to $100k tracked cloud spend. Enterprise tier: custom annual contract with SSO, RBAC, and dedicated FinOps advisor.",
            json.dumps({"currency": "USD"}),
            now,
        ),
        (
            "kb_cl_03",
            "comp_cloudledger",
            "competitor",
            "FinOps Competitive Landscape",
            "Key competitors: Kubecost (open-source + enterprise Kubernetes focus), Apptio Cloudability (legacy enterprise), Vantage (developer-friendly multi-cloud).",
            json.dumps({"segment": "Mid-Market"}),
            now,
        ),
    ]
    conn.executemany(
        """
        INSERT INTO knowledge_documents (id, company_id, category, title, content, metadata_json, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        kb_docs,
    )
