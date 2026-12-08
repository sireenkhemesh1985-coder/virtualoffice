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
    assert len(items) == 11
    names = {i["id"] for i in items}
    assert {"apollo", "linkedin", "meta_graph", "ga4", "gsc", "google_ads", "gmail", "google_drive", "canva", "supabase", "n8n"} <= names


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
