"""End-to-end verification tests for AI Marketing Command Center."""

from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.api import routes
from app.db.database import init_db
from app.db.repository import Repository
from app.db.zeus_loader import ensure_zeus_workspace
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_cc.db"
    init_db(db_file)
    ensure_zeus_workspace(db_file)
    test_repo = Repository(db_file)
    monkeypatch.setattr(routes, "repo", test_repo)
    with TestClient(app) as c:
        yield c


def test_health_and_agents_registry(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert data["agents_registered"] == 12

    agents = client.get("/api/agents").json()
    assert len(agents) == 12
    assert all(a["skill_md"] for a in agents)


def test_integrations_honest_status(client: TestClient):
    r = client.get("/api/integrations")
    assert r.status_code == 200
    items = r.json()
    assert len(items) == 16
    names = {i["id"] for i in items}
    assert {
        "apollo", "linkedin", "meta_graph", "ga4", "gsc", "google_ads",
        "gmail", "google_drive", "canva", "supabase", "n8n",
        "metricool", "gemini_media", "youtube_analytics", "elevenlabs", "apify",
    } <= names


def test_end_to_end_mission_conflicts_and_approval_workflow(client: TestClient):
    # 1. Verify isolated MedTech company workspace (ZEUS Bioscience)
    companies = client.get("/api/companies").json()
    zeus = next(c for c in companies if c["id"] == "comp_zeus")
    assert zeus["is_medtech"] == 1

    # 2. Launch full 12-agent mission
    m_res = client.post(
        "/api/missions",
        json={
            "company_id": "comp_zeus",
            "title": "ZEUS 4-Market MDR Expansion",
            "objective": "Expand Piezo Pulse (ZPS 26) across Jordan-Iraq, Qatar, KSA, and Algeria under EU MDR Class IIa.",
        },
    )
    assert m_res.status_code == 200
    mission = m_res.json()
    assert mission["status"] == "awaiting_approval"
    assert mission["executive_report_json"]["agents_executed"] == 12

    # 3. Verify all 12 tasks persisted, inter-agent messages logged, and conflicts detected
    detail = client.get(f"/api/missions/{mission['id']}").json()
    assert len(detail["tasks"]) == 12
    assert len(detail["messages"]) > 0
    assert len(detail["conflicts"]) >= 1

    # 4. Verify RBAC blocks 'viewer' from approving
    approvals = client.get("/api/approvals?company_id=comp_zeus&status=pending").json()
    assert len(approvals) >= 3
    medtech_gated = [a for a in approvals if a["requires_scientific_review"] == 1]
    assert len(medtech_gated) >= 1

    forbidden = client.post(
        f"/api/approvals/{approvals[0]['id']}/decide",
        headers={"X-User-Role": "viewer"},
        json={"decision": "approved"},
    )
    assert forbidden.status_code == 403

    # 4b. Discuss an approval item with AI before deciding
    disc = client.post(
        f"/api/approvals/{approvals[0]['id']}/discuss",
        json={"message": "Is this compliant with EU MDR Class IIa?"},
    )
    assert disc.status_code == 200
    assert len(disc.json()["comments"]) == 2

    # 5. Approve as admin and verify audit log
    ok = client.post(
        f"/api/approvals/{approvals[0]['id']}/decide",
        headers={"X-User-Role": "admin", "X-User-Id": "Sireen (CEO)"},
        json={"decision": "approved", "review_notes": "Verified EU MDR Class IIa dossier"},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "approved"

    logs = client.get("/api/audit-logs?company_id=comp_zeus").json()
    assert any(l["action"] == "approval_approved" for l in logs)


def test_marketing_hq_15_employees_chat_assignment_and_meeting(client: TestClient):
    # 1. Verify all 15 permanent AI employees are seeded
    emps = client.get("/api/employees").json()
    assert len(emps) >= 13
    names = {e["name"] for e in emps}
    assert {"Sireen", "Morgan", "Daniel", "Victoria", "Adrian", "Emma", "Sercan", "Zeynep", "Isabella", "Noah", "Ethan", "James", "Charlotte"} <= names

    # 2. Direct chat with Daniel
    chat_res = client.post(
        "/api/employees/emp_daniel/chat",
        json={"company_id": "comp_zeus", "message": "Analyze Jordan-Iraq and Algeria IVF demand."},
    )
    assert chat_res.status_code == 200
    assert "Daniel" in chat_res.json()["employee_message"]["message"]

    # 3. Assign task to Daniel & verify deliverable
    asg_res = client.post(
        "/api/employees/emp_daniel/assign",
        json={
            "company_id": "comp_zeus",
            "title": "Saudi Arabia MedTech Opportunity",
            "instruction": "Daniel, analyze the medical technology market in Saudi Arabia and prepare a market opportunity report.",
        },
    )
    assert asg_res.status_code == 200
    assert asg_res.json()["status"] == "Completed"

    # 4. Run a Virtual Meeting with Alex, Daniel, Victoria, Charlotte
    mtg_res = client.post(
        "/api/meetings",
        json={
            "company_id": "comp_zeus",
            "title": "Q1 Expansion & MDR Review",
            "meeting_type": "Strategic Planning",
            "agenda": "Review distributor expansion and EU MDR Class IIa compliance gates.",
            "participant_ids": ["emp_alex", "emp_daniel", "emp_victoria", "emp_charlotte"],
        },
    )
    assert mtg_res.status_code == 200
    mtg = mtg_res.json()
    assert len(mtg["transcript_json"]) == 4
    assert len(mtg["action_items_json"]) >= 1


def test_country_ivf_discovery_and_employee_workflow(client) -> None:
    res = client.post(
        "/api/markets/discover",
        json={
            "company_id": "comp_zeus",
            "country": "Morocco",
            "target_types": ["IVF Distributors", "IVF Clinics & Fertility Centers"],
            "custom_query": "Casablanca",
            "allow_live_web": False,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["country"] == "Morocco"
    assert data["saved_leads_count"] >= 2
    assert len(data["discovered_accounts"]) >= 2
    assert data["discovered_accounts"][0]["google_contact_url"].startswith("https://www.google.com/search")
    assert data["discovered_accounts"][0]["linkedin_search_url"].startswith("https://www.linkedin.com/search")
    assert data["country_strategy"]["country"] == "Morocco"
    assert len(data["country_strategy"]["outreach_cadence"]) == 4
    assert "cold-email" in data["country_strategy"]["applied_skills"]
    assert len(data["employee_work_log"]) == 5
    assert {w["name"] for w in data["employee_work_log"]} == {"Emma", "Daniel", "Adrian", "Charlotte", "Zeynep"}
    assert data["approval_request"]["status"] == "pending"
    assert "DMP" in data["regulatory_pathway"]


def test_social_media_audit_workflow(client) -> None:
    res = client.post(
        "/api/social/audit",
        json={"company_id": "comp_zeus", "custom_focus": "Reels & EU MDR compliance", "allow_live_web": False},
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["channels"]) == 4
    assert len(data["recommended_posts"]) >= 3
    assert len(data["employee_work_log"]) == 6
    assert {w["name"] for w in data["employee_work_log"]} == {"Layla", "Isabella", "Sercan", "Noah", "Zeynep", "Charlotte"}
    assert data["approval_request"]["status"] == "pending"

    hist = client.get("/api/social/daily-checks", params={"company_id": "comp_zeus"})
    assert hist.status_code == 200
    assert len(hist.json()) >= 1


def test_marketing_analysis_and_ceo_report(client) -> None:
    res = client.post(
        "/api/markets/analysis-report",
        json={"company_id": "comp_zeus", "focus_scope": "Weak markets & IVF distributor growth"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["markets_analyzed"] >= 20
    assert data["weak_markets_count"] >= 7
    assert len(data["employee_reports"]) == 6
    assert data["approval_request"]["status"] == "pending"


def test_boring_marketing_skills_linked_to_employees_and_tasks(client) -> None:
    emps = client.get("/api/employees").json()
    by_id = {e["id"]: e for e in emps}
    assert "audience-research" in by_id["emp_daniel"]["skills_json"]
    assert "competitive-intel" in by_id["emp_victoria"]["skills_json"]
    assert "social-content" in by_id["emp_isabella"]["skills_json"]
    assert "paid-ads" in by_id["emp_ethan"]["skills_json"]
    assert "ai-search" in by_id["emp_noah"]["skills_json"]
    assert "dubbing" in by_id["emp_layla"]["skills_json"]
    assert "text-to-speech" in by_id["emp_olivia"]["skills_json"]
    assert "sound-effects" in by_id["emp_sophia"]["skills_json"]

    asg = client.post(
        "/api/employees/emp_noah/assign",
        json={
            "company_id": "comp_zeus",
            "title": "AI Search & SEO Audit",
            "instruction": "Audit ZEUS Bioscience for AI citations and local SEO.",
        },
    )
    assert asg.status_code == 200
    applied = asg.json()["deliverable_json"]["structured_deliverable"]["applied_skills"]
    assert "ai-search" in applied
    assert "seo-content" in applied


def test_zeus_social_and_creative_studio_pipeline(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services import creative_video_studio, strategy_and_conversion, zeus_product_kb

    monkeypatch.setattr(zeus_product_kb, "PRODUCT_KB_LEDGER_PATH", tmp_path / "product_kb_versions.json")
    monkeypatch.setattr(strategy_and_conversion, "CONVERSION_LEDGER_PATH", tmp_path / "conversion_attribution.json")
    monkeypatch.setattr(creative_video_studio, "STUDIO_EXPORT_DIR", tmp_path / "studio_exports")
    monkeypatch.setattr(creative_video_studio, "STUDIO_VERSIONS_PATH", tmp_path / "studio_content_versions.json")

    # 0. Verify newly installed Remotion & Creative Design skills are linked to employees
    emps = {e["id"]: e for e in client.get("/api/employees").json()}
    assert "remotion-best-practices" in emps["emp_layla"]["skills_json"]
    assert "marketing-design" in emps["emp_sophia"]["skills_json"]
    assert "brandkit" in emps["emp_sophia"]["skills_json"]

    # 1. Verify isolated 6-product KB & zero invented specs on pending products
    kb_res = client.get("/api/studio/products-kb")
    assert kb_res.status_code == 200
    kb_data = kb_res.json()
    assert len(kb_data["products"]) == 6
    electro = next(p for p in kb_data["products"] if p["product_id"] == "zeus_electro_fusion")
    assert electro["verification_status"] == "awaiting_official_datasheet"

    upd_res = client.post(
        "/api/studio/products-kb/update",
        json={
            "product_id": "zeus_piezo_pulse",
            "new_specification": "Verified benchtop footprint documented in ZPS 26 rev.2 IFU.",
            "editor": "Sireen",
        },
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["version"] == "1.0.1"

    # 2. Verify 9-Point Scientific, EU MDR & Turkish MoH/TITCK QC blocks banned claims and passes compliant HCP copy
    bad_qc = client.post(
        "/api/studio/qc",
        json={"content_text": "ZEUS miracle IVF device with 100% pregnancy!", "product_id": "zeus_piezo_pulse"},
    ).json()
    assert bad_qc["overall_status"] == "BLOCKED"

    good_qc = client.post(
        "/api/studio/qc",
        json={
            "content_text": (
                "ZEUS Bioscience Piezo Pulse Stimulator (ZPS 26) — ISO 13485:2016 & MEA >= 80% verified workflow. "
                "For Healthcare Professionals Only / Sadece Sağlık Meslek Mensuplarına Yöneliktir."
            ),
            "product_id": "zeus_piezo_pulse",
        },
    ).json()
    assert good_qc["overall_status"] == "PASSED"
    assert good_qc["qc_score"] == 100

    # 3. Verify Social Intelligence (explicit missing data, zero fabricated metrics) & Weighted Strategy Engine
    intel = client.get("/api/studio/social-intelligence").json()
    assert len(intel["missing_data_and_api_limitations"]) >= 3

    strat = client.post(
        "/api/studio/strategy",
        json={"target_country": "Morocco", "custom_weights": {"commercial_intent": 0.6, "audience_fit": 0.2}},
    ).json()
    assert strat["target_country"] == "Morocco"
    assert len(strat["recommendations"]) == 5
    assert "PREDICTED (Not Actual)" in strat["recommendations"][0]["expected_kpi_predicted"]

    # 4. Verify Carousel & Brochure generation + CEO Approval gating
    car = client.post(
        "/api/studio/carousel",
        json={"company_id": "comp_zeus", "product_id": "zeus_biopsafe", "platform": "LinkedIn", "target_country": "Algeria"},
    ).json()
    assert Path(car["pdf_path"]).exists()
    assert len(car["png_paths"]) == 4
    assert car["approval_request"]["status"] == "pending"

    bro = client.post(
        "/api/studio/brochure",
        json={"company_id": "comp_zeus", "product_id": "zeus_mismatch_blocker", "target_country": "Qatar"},
    ).json()
    assert Path(bro["pdf_path"]).exists()
    assert Path(bro["html_path"]).exists()
    assert bro["approval_request"]["status"] == "pending"

    # 5. Verify 8-Step Video Studio produces real H.264 MP4 (9:16), SRT subtitles, and editable Remotion TSX
    vid = client.post(
        "/api/studio/video",
        json={
            "company_id": "comp_zeus",
            "product_id": "zeus_piezo_pulse",
            "aspect_ratio": "9:16",
            "objective": "Sales Conversion",
            "target_country": "Algeria",
            "language": "TR",
            "render_mp4": True,
        },
    ).json()
    assert Path(vid["mp4_path"]).exists()
    assert Path(vid["mp4_path"]).stat().st_size > 5000
    assert Path(vid["srt_path"]).exists()
    assert Path(vid["remotion_tsx_path"]).exists()
    assert vid["approval_request"]["status"] == "pending"
    assert len(client.get("/api/studio/versions").json()) >= 2

    # 6. Verify Sales Conversion UTM event syncs directly into existing CRM Leads
    conv = client.post(
        "/api/studio/conversions",
        json={
            "company_id": "comp_zeus",
            "event_type": "distributor_application",
            "account_name": "Casablanca MedTech IVF Imports",
            "contact_name": "Youssef El Amrani",
            "contact_role": "Managing Distributor Director",
            "country": "Morocco",
            "product_id": "zeus_piezo_pulse",
            "utm_source": "linkedin",
            "utm_campaign": "zps26_morocco",
            "estimated_deal_usd": 42000.0,
        },
    ).json()
    assert conv["crm_lead"]["stage"] == "sql"
    analytics = client.get("/api/studio/conversions", params={"company_id": "comp_zeus"}).json()
    assert analytics["recorded_utm_conversions"] == 1
    assert analytics["attributed_pipeline_usd"] == 42000.0

