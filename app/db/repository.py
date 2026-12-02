"""Typed repository layer for persistent multi-company, mission, agent, approval, and audit records."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from app.db.database import db_session, utc_now


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


class Repository:
    """Central data access layer with strict company workspace isolation."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    # --- Audit Logs ---
    def log_audit(
        self,
        actor: str,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: str,
        company_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> str:
        audit_id = new_id("aud")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (id, company_id, actor, actor_role, action, resource_type, resource_id, details_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit_id,
                    company_id,
                    actor,
                    actor_role,
                    action,
                    resource_type,
                    resource_id,
                    json.dumps(details or {}),
                    utc_now(),
                ),
            )
        return audit_id

    def list_audit_logs(self, company_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if company_id:
                rows = conn.execute(
                    "SELECT * FROM audit_logs WHERE company_id = ? OR company_id IS NULL ORDER BY created_at DESC LIMIT ?",
                    (company_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
        return [self._parse_row(r, json_fields=("details_json",)) for r in rows]

    # --- Companies & Knowledge Base ---
    def list_companies(self) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute("SELECT * FROM companies ORDER BY created_at ASC").fetchall()
        return [
            self._parse_row(r, json_fields=("primary_markets", "objectives", "brand_voice"))
            for r in rows
        ]

    def get_company(self, company_id: str) -> dict[str, Any] | None:
        with db_session(self.db_path) as conn:
            row = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
        if not row:
            return None
        return self._parse_row(row, json_fields=("primary_markets", "objectives", "brand_voice"))

    def create_company(
        self,
        name: str,
        industry: str,
        is_medtech: bool = False,
        website: str = "",
        primary_markets: list[str] | None = None,
        objectives: list[str] | None = None,
        brand_voice: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        cid = new_id("comp")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO companies (id, name, industry, is_medtech, website, primary_markets, objectives, brand_voice, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    name,
                    industry,
                    1 if is_medtech else 0,
                    website,
                    json.dumps(primary_markets or []),
                    json.dumps(objectives or []),
                    json.dumps(brand_voice or {}),
                    now,
                ),
            )
        return self.get_company(cid)  # type: ignore[return-value]

    def list_kb_docs(self, company_id: str, category: str | None = None) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if category:
                rows = conn.execute(
                    "SELECT * FROM knowledge_documents WHERE company_id = ? AND category = ? ORDER BY updated_at DESC",
                    (company_id, category),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM knowledge_documents WHERE company_id = ? ORDER BY category, updated_at DESC",
                    (company_id,),
                ).fetchall()
        return [self._parse_row(r, json_fields=("metadata_json",)) for r in rows]

    def upsert_kb_doc(
        self,
        company_id: str,
        category: str,
        title: str,
        content: str,
        metadata: dict[str, Any] | None = None,
        doc_id: str | None = None,
    ) -> dict[str, Any]:
        did = doc_id or new_id("kb")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO knowledge_documents (id, company_id, category, title, content, metadata_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    category=excluded.category,
                    title=excluded.title,
                    content=excluded.content,
                    metadata_json=excluded.metadata_json,
                    updated_at=excluded.updated_at
                """,
                (did, company_id, category, title, content, json.dumps(metadata or {}), now),
            )
            row = conn.execute("SELECT * FROM knowledge_documents WHERE id = ?", (did,)).fetchone()
        return self._parse_row(row, json_fields=("metadata_json",))

    # --- Missions & Agent Tasks ---
    def create_mission(
        self, company_id: str, title: str, objective: str, execution_mode: str, created_by: str
    ) -> dict[str, Any]:
        mid = new_id("msn")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO missions (id, company_id, title, objective, status, execution_mode, created_by, created_at)
                VALUES (?, ?, ?, ?, 'queued', ?, ?, ?)
                """,
                (mid, company_id, title, objective, execution_mode, created_by, now),
            )
        return self.get_mission(mid)  # type: ignore[return-value]

    def update_mission(
        self,
        mission_id: str,
        status: str,
        executive_report: dict[str, Any] | None = None,
        completed: bool = False,
    ) -> None:
        with db_session(self.db_path) as conn:
            if executive_report is not None:
                conn.execute(
                    """
                    UPDATE missions SET status = ?, executive_report_json = ?, completed_at = ?
                    WHERE id = ?
                    """,
                    (status, json.dumps(executive_report), utc_now() if completed else None, mission_id),
                )
            else:
                conn.execute(
                    "UPDATE missions SET status = ?, completed_at = ? WHERE id = ?",
                    (status, utc_now() if completed else None, mission_id),
                )

    def get_mission(self, mission_id: str) -> dict[str, Any] | None:
        with db_session(self.db_path) as conn:
            row = conn.execute("SELECT * FROM missions WHERE id = ?", (mission_id,)).fetchone()
        if not row:
            return None
        return self._parse_row(row, json_fields=("executive_report_json",))

    def list_missions(self, company_id: str | None = None, limit: int = 30) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if company_id:
                rows = conn.execute(
                    "SELECT * FROM missions WHERE company_id = ? ORDER BY created_at DESC LIMIT ?",
                    (company_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM missions ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
        return [self._parse_row(r, json_fields=("executive_report_json",)) for r in rows]

    def create_task(
        self,
        mission_id: str,
        company_id: str,
        agent_id: str,
        wave: int,
        depends_on: list[str],
        title: str,
        input_payload: dict[str, Any],
    ) -> str:
        tid = new_id("tsk")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO agent_tasks (id, mission_id, company_id, agent_id, wave, depends_on_json, title, status, input_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (tid, mission_id, company_id, agent_id, wave, json.dumps(depends_on), title, json.dumps(input_payload)),
            )
        return tid

    def start_task(self, task_id: str) -> None:
        with db_session(self.db_path) as conn:
            conn.execute(
                "UPDATE agent_tasks SET status = 'running', started_at = ? WHERE id = ?",
                (utc_now(), task_id),
            )

    def complete_task(
        self,
        task_id: str,
        status: str,
        output: dict[str, Any],
        confidence: float,
        sources: list[str],
        limitations: str,
        token_usage: int,
        estimated_cost_usd: float,
    ) -> None:
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                UPDATE agent_tasks
                SET status = ?, output_json = ?, confidence = ?, sources_json = ?,
                    limitations = ?, token_usage = ?, estimated_cost_usd = ?, completed_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    json.dumps(output),
                    confidence,
                    json.dumps(sources),
                    limitations,
                    token_usage,
                    estimated_cost_usd,
                    utc_now(),
                    task_id,
                ),
            )

    def list_tasks(self, mission_id: str | None = None, agent_id: str | None = None) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if mission_id:
                rows = conn.execute(
                    "SELECT * FROM agent_tasks WHERE mission_id = ? ORDER BY wave ASC, agent_id ASC",
                    (mission_id,),
                ).fetchall()
            elif agent_id:
                rows = conn.execute(
                    "SELECT * FROM agent_tasks WHERE agent_id = ? ORDER BY completed_at DESC LIMIT 50",
                    (agent_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_tasks ORDER BY started_at DESC LIMIT 100"
                ).fetchall()
        return [
            self._parse_row(r, json_fields=("depends_on_json", "input_json", "output_json", "sources_json"))
            for r in rows
        ]

    # --- Inter-Agent Messages & Conflicts ---
    def add_agent_message(
        self, mission_id: str, from_agent: str, to_agent: str, message_type: str, payload: dict[str, Any]
    ) -> str:
        mid = new_id("msg")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO agent_messages (id, mission_id, from_agent, to_agent, message_type, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (mid, mission_id, from_agent, to_agent, message_type, json.dumps(payload), utc_now()),
            )
        return mid

    def list_agent_messages(self, mission_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM agent_messages WHERE mission_id = ? ORDER BY created_at ASC", (mission_id,)
            ).fetchall()
        return [self._parse_row(r, json_fields=("payload_json",)) for r in rows]

    def add_conflict(
        self,
        mission_id: str,
        agent_a: str,
        agent_b: str,
        topic: str,
        description: str,
        resolution: str,
        severity: str,
    ) -> str:
        cid = new_id("cnf")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO conflict_records (id, mission_id, agent_a, agent_b, topic, description, resolution, severity, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (cid, mission_id, agent_a, agent_b, topic, description, resolution, severity, utc_now()),
            )
        return cid

    def list_conflicts(self, mission_id: str | None = None) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            if mission_id:
                rows = conn.execute(
                    "SELECT * FROM conflict_records WHERE mission_id = ? ORDER BY created_at DESC",
                    (mission_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM conflict_records ORDER BY created_at DESC LIMIT 50").fetchall()
        return [dict(r) for r in rows]

    # --- Approval Requests ---
    def create_approval_request(
        self,
        company_id: str,
        agent_id: str,
        action_type: str,
        title: str,
        summary: str,
        payload: dict[str, Any],
        mission_id: str | None = None,
        requires_scientific_review: bool = False,
    ) -> dict[str, Any]:
        with db_session(self.db_path) as conn:
            existing = conn.execute(
                """
                SELECT * FROM approval_requests
                WHERE company_id = ? AND action_type = ? AND title = ? AND status = 'pending'
                LIMIT 1
                """,
                (company_id, action_type, title),
            ).fetchone()
            if existing:
                return self._parse_row(existing, json_fields=("payload_json",))

            aid = new_id("apr")
            conn.execute(
                """
                INSERT INTO approval_requests
                (id, mission_id, company_id, agent_id, action_type, title, summary, payload_json, requires_scientific_review, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    aid,
                    mission_id,
                    company_id,
                    agent_id,
                    action_type,
                    title,
                    summary,
                    json.dumps(payload),
                    1 if requires_scientific_review else 0,
                    utc_now(),
                ),
            )
            row = conn.execute("SELECT * FROM approval_requests WHERE id = ?", (aid,)).fetchone()
        return self._parse_row(row, json_fields=("payload_json",))

    def list_approvals(self, company_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM approval_requests WHERE 1=1"
        params: list[Any] = []
        if company_id:
            query += " AND company_id = ?"
            params.append(company_id)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY created_at DESC"
        with db_session(self.db_path) as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._parse_row(r, json_fields=("payload_json",)) for r in rows]

    def decide_approval(
        self, approval_id: str, decision: str, reviewed_by: str, review_notes: str = ""
    ) -> dict[str, Any] | None:
        if decision not in ("approved", "rejected"):
            raise ValueError("Decision must be 'approved' or 'rejected'")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                UPDATE approval_requests
                SET status = ?, reviewed_by = ?, review_notes = ?, reviewed_at = ?
                WHERE id = ?
                """,
                (decision, reviewed_by, review_notes, utc_now(), approval_id),
            )
            row = conn.execute("SELECT * FROM approval_requests WHERE id = ?", (approval_id,)).fetchone()
        if not row:
            return None
        return self._parse_row(row, json_fields=("payload_json",))

    # --- Campaigns, Content Calendar & Leads ---
    def create_campaign(
        self, company_id: str, name: str, channel: str, budget_usd: float, objective: str, mission_id: str | None = None
    ) -> dict[str, Any]:
        cid = new_id("cmp")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO campaigns (id, company_id, mission_id, name, channel, status, budget_usd, objective, created_at)
                VALUES (?, ?, ?, ?, ?, 'pending_approval', ?, ?, ?)
                """,
                (cid, company_id, mission_id, name, channel, budget_usd, objective, utc_now()),
            )
            row = conn.execute("SELECT * FROM campaigns WHERE id = ?", (cid,)).fetchone()
        return dict(row)

    def list_campaigns(self, company_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM campaigns WHERE company_id = ? ORDER BY created_at DESC", (company_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def create_calendar_item(
        self,
        company_id: str,
        platform: str,
        title: str,
        body: str,
        scheduled_date: str,
        created_by_agent: str,
        campaign_id: str | None = None,
        compliance_status: str = "pending",
    ) -> dict[str, Any]:
        cid = new_id("cal")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO content_calendar
                (id, company_id, campaign_id, platform, title, body, scheduled_date, status, compliance_status, created_by_agent, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_approval', ?, ?, ?)
                """,
                (cid, company_id, campaign_id, platform, title, body, scheduled_date, compliance_status, created_by_agent, utc_now()),
            )
            row = conn.execute("SELECT * FROM content_calendar WHERE id = ?", (cid,)).fetchone()
        return dict(row)

    def list_calendar_items(self, company_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM content_calendar WHERE company_id = ? ORDER BY scheduled_date ASC", (company_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    def create_lead(
        self,
        company_id: str,
        account_name: str,
        contact_name: str,
        contact_role: str,
        region: str,
        stage: str,
        fit_score: int,
        intent_score: int,
        source: str,
        notes: str = "",
    ) -> dict[str, Any]:
        lid = new_id("lead")
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO leads (id, company_id, account_name, contact_name, contact_role, region, stage, fit_score, intent_score, source, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (lid, company_id, account_name, contact_name, contact_role, region, stage, fit_score, intent_score, source, notes, utc_now()),
            )
            row = conn.execute("SELECT * FROM leads WHERE id = ?", (lid,)).fetchone()
        return dict(row)

    def list_leads(self, company_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM leads WHERE company_id = ? ORDER BY fit_score DESC, created_at DESC", (company_id,)
            ).fetchall()
        return [dict(r) for r in rows]

    # --- API Usage & Cost Monitoring ---
    def log_api_usage(
        self,
        agent_id: str,
        provider: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost_usd: float,
        mission_id: str | None = None,
    ) -> None:
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO api_usage_logs (id, mission_id, agent_id, provider, model, prompt_tokens, completion_tokens, cost_usd, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (new_id("use"), mission_id, agent_id, provider, model, prompt_tokens, completion_tokens, cost_usd, utc_now()),
            )

    def get_usage_summary(self) -> dict[str, Any]:
        with db_session(self.db_path) as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) as calls,
                       COALESCE(SUM(prompt_tokens), 0) as prompt_tokens,
                       COALESCE(SUM(completion_tokens), 0) as completion_tokens,
                       COALESCE(SUM(cost_usd), 0.0) as total_cost_usd
                FROM api_usage_logs
                """
            ).fetchone()
        return dict(row)

    @staticmethod
    def _parse_row(row: sqlite3.Row, json_fields: tuple[str, ...] = ()) -> dict[str, Any]:  # type: ignore[name-defined]
        d = dict(row)
        for field in json_fields:
            if field in d and isinstance(d[field], str) and d[field]:
                try:
                    d[field] = json.loads(d[field])
                except json.JSONDecodeError:
                    pass
        return d

    # --- MARKETING HQ: Employees, Direct Chats, Assignments & Meetings ---
    def list_employees(self, include_inactive: bool = False) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            q = "SELECT * FROM employees" if include_inactive else "SELECT * FROM employees WHERE is_active = 1"
            rows = conn.execute(q + " ORDER BY department, name").fetchall()
        return [
            self._parse_row(r, json_fields=("tools_json", "permissions_json", "skills_json", "kpis_json"))
            for r in rows
        ]

    def get_employee(self, employee_id: str) -> dict[str, Any] | None:
        with db_session(self.db_path) as conn:
            row = conn.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
        if not row:
            return None
        return self._parse_row(row, json_fields=("tools_json", "permissions_json", "skills_json", "kpis_json"))

    def upsert_employee(self, emp: dict[str, Any]) -> dict[str, Any]:
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO employees
                (id, name, role, department, personality, system_instructions, model_name, status, room_id, desk_x, desk_y, is_active, avatar_color, tools_json, permissions_json, skills_json, kpis_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    role=excluded.role,
                    department=excluded.department,
                    personality=excluded.personality,
                    system_instructions=excluded.system_instructions,
                    model_name=excluded.model_name,
                    status=excluded.status,
                    is_active=excluded.is_active
                """,
                (
                    emp["id"],
                    emp["name"],
                    emp["role"],
                    emp["department"],
                    emp["personality"],
                    emp["system_instructions"],
                    emp.get("model_name", "gemini-2.5-flash"),
                    emp.get("status", "Available"),
                    emp.get("room_id", "ops"),
                    int(emp.get("desk_x", 500)),
                    int(emp.get("desk_y", 300)),
                    1 if emp.get("is_active", True) else 0,
                    emp.get("avatar_color", "#1d4ed8"),
                    json.dumps(emp.get("tools", [])),
                    json.dumps(emp.get("permissions", [])),
                    json.dumps(emp.get("skills", [])),
                    json.dumps(emp.get("kpis", [])),
                    emp.get("created_at", utc_now()),
                ),
            )
        return self.get_employee(emp["id"])  # type: ignore[return-value]

    def update_employee_status(self, employee_id: str, status: str) -> None:
        with db_session(self.db_path) as conn:
            conn.execute("UPDATE employees SET status = ? WHERE id = ?", (status, employee_id))

    def add_employee_message(
        self, company_id: str, employee_id: str, sender: str, message: str, metadata: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        mid = new_id("chat")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO employee_conversations (id, company_id, employee_id, sender, message, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (mid, company_id, employee_id, sender, message, json.dumps(metadata or {}), now),
            )
            row = conn.execute("SELECT * FROM employee_conversations WHERE id = ?", (mid,)).fetchone()
        return self._parse_row(row, json_fields=("metadata_json",))

    def list_employee_messages(self, company_id: str, employee_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM employee_conversations WHERE company_id = ? AND employee_id = ? ORDER BY created_at ASC",
                (company_id, employee_id),
            ).fetchall()
        return [self._parse_row(r, json_fields=("metadata_json",)) for r in rows]

    def create_assignment(
        self, company_id: str, employee_id: str, title: str, instruction: str, created_by: str = "Sireen (CEO)"
    ) -> dict[str, Any]:
        aid = new_id("asg")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO employee_assignments
                (id, company_id, employee_id, title, instruction, status, progress_stage, created_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'Assigned', 'Initializing', ?, ?, ?)
                """,
                (aid, company_id, employee_id, title, instruction, created_by, now, now),
            )
            row = conn.execute("SELECT * FROM employee_assignments WHERE id = ?", (aid,)).fetchone()
        return self._parse_row(row, json_fields=("deliverable_json", "sources_json"))

    def update_assignment(
        self,
        assignment_id: str,
        status: str,
        progress_stage: str,
        deliverable: dict[str, Any] | None = None,
        sources: list[str] | None = None,
        confidence: float | None = None,
        revision_notes: str | None = None,
    ) -> dict[str, Any] | None:
        with db_session(self.db_path) as conn:
            existing = conn.execute("SELECT * FROM employee_assignments WHERE id = ?", (assignment_id,)).fetchone()
            if not existing:
                return None
            conn.execute(
                """
                UPDATE employee_assignments
                SET status = ?, progress_stage = ?,
                    deliverable_json = COALESCE(?, deliverable_json),
                    sources_json = COALESCE(?, sources_json),
                    confidence = COALESCE(?, confidence),
                    revision_notes = COALESCE(?, revision_notes),
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    progress_stage,
                    json.dumps(deliverable) if deliverable is not None else None,
                    json.dumps(sources) if sources is not None else None,
                    confidence,
                    revision_notes,
                    utc_now(),
                    assignment_id,
                ),
            )
            row = conn.execute("SELECT * FROM employee_assignments WHERE id = ?", (assignment_id,)).fetchone()
        return self._parse_row(row, json_fields=("deliverable_json", "sources_json"))

    def list_assignments(self, company_id: str | None = None, employee_id: str | None = None) -> list[dict[str, Any]]:
        q = "SELECT * FROM employee_assignments WHERE 1=1"
        params: list[Any] = []
        if company_id:
            q += " AND company_id = ?"
            params.append(company_id)
        if employee_id:
            q += " AND employee_id = ?"
            params.append(employee_id)
        q += " ORDER BY updated_at DESC"
        with db_session(self.db_path) as conn:
            rows = conn.execute(q, params).fetchall()
        return [self._parse_row(r, json_fields=("deliverable_json", "sources_json")) for r in rows]

    def create_meeting(
        self,
        company_id: str,
        title: str,
        meeting_type: str,
        agenda: str,
        participants: list[str],
        transcript: list[dict[str, Any]],
        executive_summary: str,
        decisions: list[str],
        action_items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        mid = new_id("mtg")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO meetings
                (id, company_id, title, meeting_type, agenda, participants_json, transcript_json, executive_summary, decisions_json, action_items_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    company_id,
                    title,
                    meeting_type,
                    agenda,
                    json.dumps(participants),
                    json.dumps(transcript),
                    executive_summary,
                    json.dumps(decisions),
                    json.dumps(action_items),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM meetings WHERE id = ?", (mid,)).fetchone()
        return self._parse_row(
            row, json_fields=("participants_json", "transcript_json", "decisions_json", "action_items_json")
        )

    def list_meetings(self, company_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM meetings WHERE company_id = ? ORDER BY created_at DESC", (company_id,)
            ).fetchall()
        return [
            self._parse_row(
                r, json_fields=("participants_json", "transcript_json", "decisions_json", "action_items_json")
            )
            for r in rows
        ]

    # --- Approval Center Discussion Comments ---
    def add_approval_comment(
        self, approval_id: str, sender: str, sender_name: str, message: str
    ) -> dict[str, Any]:
        cid = new_id("acm")
        now = utc_now()
        with db_session(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO approval_comments (id, approval_id, sender, sender_name, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cid, approval_id, sender, sender_name, message, now),
            )
            row = conn.execute("SELECT * FROM approval_comments WHERE id = ?", (cid,)).fetchone()
        return dict(row)

    def list_approval_comments(self, approval_id: str) -> list[dict[str, Any]]:
        with db_session(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM approval_comments WHERE approval_id = ? ORDER BY created_at ASC",
                (approval_id,),
            ).fetchall()
        return [dict(r) for r in rows]
