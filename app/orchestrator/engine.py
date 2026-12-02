"""DAG-based Multi-Agent Orchestration Engine with parallel waves, message bus, conflict detection, and approval gates."""

from __future__ import annotations

import asyncio
from typing import Any

from app.agents.base import BaseAgent
from app.agents.registry import AGENT_DEFINITIONS, ensure_agent_skill_files
from app.agents.schemas import AgentInput, AgentOutput
from app.config import settings
from app.db.database import utc_now
from app.db.repository import Repository


class OrchestratorEngine:
    """Central CMO-led orchestration engine for multi-agent marketing missions."""

    def __init__(self, repo: Repository | None = None) -> None:
        self.repo = repo or Repository()
        ensure_agent_skill_files()

    def plan_mission_waves(self, objective: str, selected_agents: list[str] | None = None) -> dict[int, list[str]]:
        """Decompose objective into dependency-ordered execution waves."""
        active_ids = set(selected_agents) if selected_agents else set(AGENT_DEFINITIONS.keys())
        # Always include compliance_qa and cmo for governance and executive synthesis
        active_ids.add("compliance_qa")
        active_ids.add("cmo")

        waves: dict[int, list[str]] = {}
        for aid in active_ids:
            if aid in AGENT_DEFINITIONS:
                defn = AGENT_DEFINITIONS[aid]
                waves.setdefault(defn.wave, []).append(aid)
        return dict(sorted(waves.items()))

    async def execute_mission(
        self,
        company_id: str,
        title: str,
        objective: str,
        created_by: str = "executive_user",
        actor_role: str = "admin",
        selected_agents: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run a full multi-agent mission end-to-end with persistent records and approval gates."""
        company = self.repo.get_company(company_id)
        if not company:
            raise ValueError(f"Company workspace '{company_id}' not found")

        kb_docs = self.repo.list_kb_docs(company_id)
        mission = self.repo.create_mission(
            company_id=company_id,
            title=title,
            objective=objective,
            execution_mode=settings.execution_mode,
            created_by=created_by,
        )
        mission_id = mission["id"]
        self.repo.log_audit(
            actor=created_by,
            actor_role=actor_role,
            action="mission_created",
            resource_type="mission",
            resource_id=mission_id,
            company_id=company_id,
            details={"title": title, "execution_mode": settings.execution_mode},
        )
        self.repo.update_mission(mission_id, status="running")

        waves = self.plan_mission_waves(objective, selected_agents)
        task_ids: dict[str, str] = {}
        for wave_num, agent_ids in waves.items():
            for aid in agent_ids:
                defn = AGENT_DEFINITIONS[aid]
                task_ids[aid] = self.repo.create_task(
                    mission_id=mission_id,
                    company_id=company_id,
                    agent_id=aid,
                    wave=wave_num,
                    depends_on=defn.depends_on,
                    title=f"{defn.name}: {title}",
                    input_payload={"objective": objective, "wave": wave_num},
                )

        outputs: dict[str, AgentOutput] = {}
        total_tokens = 0
        total_cost = 0.0

        try:
            for wave_num, agent_ids in waves.items():
                coros = [
                    self._run_single_agent(
                        mission_id=mission_id,
                        company=company,
                        kb_docs=kb_docs,
                        objective=objective,
                        agent_id=aid,
                        task_id=task_ids[aid],
                        prior_outputs=outputs,
                    )
                    for aid in agent_ids
                ]
                results = await asyncio.gather(*coros)
                for aid, out, tokens, cost in results:
                    outputs[aid] = out
                    total_tokens += tokens
                    total_cost += cost
                    self._route_handoffs_and_actions(mission_id, company, aid, out)

            conflicts = self._detect_conflicts(mission_id, company, outputs)
            pending_approvals = self.repo.list_approvals(company_id=company_id, status="pending")
            mission_approvals = [a for a in pending_approvals if a.get("mission_id") == mission_id]

            exec_report = self._build_executive_report(
                mission_id=mission_id,
                company=company,
                objective=objective,
                outputs=outputs,
                conflicts=conflicts,
                approvals=mission_approvals,
                total_tokens=total_tokens,
                total_cost=round(total_cost, 6),
            )
            final_status = "awaiting_approval" if mission_approvals else "completed"
            self.repo.update_mission(
                mission_id,
                status=final_status,
                executive_report=exec_report,
                completed=(final_status == "completed"),
            )
            self.repo.log_audit(
                actor="cmo",
                actor_role="agent",
                action="mission_synthesized",
                resource_type="mission",
                resource_id=mission_id,
                company_id=company_id,
                details={
                    "status": final_status,
                    "conflicts": len(conflicts),
                    "approvals_queued": len(mission_approvals),
                },
            )
        except Exception as exc:
            self.repo.update_mission(
                mission_id,
                status="failed",
                executive_report={"error": str(exc), "timestamp": utc_now()},
                completed=True,
            )
            raise

        return self.repo.get_mission(mission_id)  # type: ignore[return-value]

    async def _run_single_agent(
        self,
        mission_id: str,
        company: dict[str, Any],
        kb_docs: list[dict[str, Any]],
        objective: str,
        agent_id: str,
        task_id: str,
        prior_outputs: dict[str, AgentOutput],
    ) -> tuple[str, AgentOutput, int, float]:
        self.repo.start_task(task_id)
        defn = AGENT_DEFINITIONS[agent_id]

        # Collect relevant upstream messages for this agent
        upstream_msgs = []
        for dep_id, dep_out in prior_outputs.items():
            if dep_id in defn.depends_on or agent_id in ("compliance_qa", "cmo"):
                upstream_msgs.append(
                    {
                        "from_agent": dep_id,
                        "summary": dep_out.summary,
                        "recommendations": dep_out.recommendations,
                        "structured_deliverable": dep_out.structured_deliverable,
                        "handoff_note": dep_out.handoff_notes.get(agent_id, ""),
                    }
                )

        agent_input = AgentInput(
            mission_id=mission_id,
            company_id=company["id"],
            objective=objective,
            task_title=f"{defn.name} Analysis",
            company_profile=company,
            knowledge_docs=kb_docs,
            upstream_messages=upstream_msgs,
            linked_skills_summary=defn.linked_skills,
        )
        runner = BaseAgent(agent_id)
        output, metrics = await runner.run(agent_input)
        tokens = metrics.prompt_tokens + metrics.completion_tokens

        self.repo.log_api_usage(
            agent_id=agent_id,
            provider=metrics.provider,
            model=metrics.model,
            prompt_tokens=metrics.prompt_tokens,
            completion_tokens=metrics.completion_tokens,
            cost_usd=metrics.cost_usd,
            mission_id=mission_id,
        )
        self.repo.complete_task(
            task_id=task_id,
            status="completed",
            output=output.model_dump(),
            confidence=output.confidence,
            sources=output.sources,
            limitations=output.data_limitations,
            token_usage=tokens,
            estimated_cost_usd=metrics.cost_usd,
        )
        return agent_id, output, tokens, metrics.cost_usd

    def _route_handoffs_and_actions(
        self, mission_id: str, company: dict[str, Any], agent_id: str, output: AgentOutput
    ) -> None:
        company_id = company["id"]
        is_medtech = bool(company.get("is_medtech"))

        # Persist inter-agent handoff messages
        for target_agent, note in output.handoff_notes.items():
            self.repo.add_agent_message(
                mission_id=mission_id,
                from_agent=agent_id,
                to_agent=target_agent,
                message_type="handoff",
                payload={"note": note, "confidence": output.confidence},
            )

        # Stage draft deliverables in appropriate modules (never auto-publish)
        deliverable = output.structured_deliverable
        if agent_id == "social_media" and isinstance(deliverable.get("scheduled_posts"), list):
            for post in deliverable["scheduled_posts"]:
                self.repo.create_calendar_item(
                    company_id=company_id,
                    platform=post.get("platform", "linkedin"),
                    title=post.get("title", "Draft Social Post"),
                    body=post.get("body", ""),
                    scheduled_date=post.get("scheduled_date", "2026-12-15"),
                    created_by_agent=agent_id,
                    compliance_status="medtech_review_required" if is_medtech else "pending_approval",
                )

        if agent_id == "lead_gen" and isinstance(deliverable.get("suggested_leads"), list):
            for lead in deliverable["suggested_leads"]:
                self.repo.create_lead(
                    company_id=company_id,
                    account_name=lead.get("account_name", "Target Account"),
                    contact_name=lead.get("contact_name", "Pending Discovery"),
                    contact_role=lead.get("contact_role", "Decision Maker"),
                    region=lead.get("region", "Global"),
                    stage="lead",
                    fit_score=int(lead.get("fit_score", 70)),
                    intent_score=int(lead.get("intent_score", 30)),
                    source=f"agent:{agent_id}",
                    notes="Staged by Lead Generation Agent; requires enrichment/approval.",
                )

        # Route consequential external actions to Approval Center
        for action in output.proposed_actions:
            if action.action_type == "ad_spend":
                self.repo.create_campaign(
                    company_id=company_id,
                    mission_id=mission_id,
                    name=action.title,
                    channel=str(action.payload.get("channel", "linkedin")),
                    budget_usd=float(action.payload.get("budget_usd", 0.0)),
                    objective=action.summary,
                )
            self.repo.create_approval_request(
                mission_id=mission_id,
                company_id=company_id,
                agent_id=agent_id,
                action_type=action.action_type,
                title=action.title,
                summary=action.summary,
                payload=action.payload,
                requires_scientific_review=action.requires_scientific_review or (
                    is_medtech and action.action_type in ("external_publish", "medtech_claim", "email_send")
                ),
            )

    def _detect_conflicts(
        self, mission_id: str, company: dict[str, Any], outputs: dict[str, AgentOutput]
    ) -> list[dict[str, Any]]:
        """Detect real cross-agent recommendation conflicts and persist them."""
        detected: list[dict[str, Any]] = []

        # Conflict 1: Paid ad spend proposed while GA4 / Google Ads telemetry is disconnected
        creative = outputs.get("creative_director")
        analytics = outputs.get("performance_analytics")
        if creative and analytics:
            proposes_spend = any(a.action_type == "ad_spend" for a in creative.proposed_actions)
            if proposes_spend and analytics.structured_deliverable.get("telemetry_status") == "disconnected_no_fabrication":
                desc = (
                    "Creative Director proposed paid ad spend, but Performance Analytics reports "
                    "GA4/Google Ads telemetry is currently disconnected, preventing live ROI attribution."
                )
                res = "Hold ad spend in Approval Center until GA4 conversion tracking is connected or manual UTM tracking is confirmed."
                self.repo.add_conflict(
                    mission_id, "creative_director", "performance_analytics",
                    "Paid Spend vs. Attribution Readiness", desc, res, "high"
                )
                detected.append({"topic": "Paid Spend vs. Attribution Readiness", "severity": "high", "resolution": res})

        # Conflict 2: External publishing / email outreach in MedTech workspace before scientific review
        if company.get("is_medtech"):
            social = outputs.get("social_media")
            comp = outputs.get("compliance_qa")
            if social and comp and any(a.action_type == "external_publish" for a in social.proposed_actions):
                desc = (
                    "Social Media Agent staged external campaign posts in a MedTech workspace; "
                    "Compliance & QA requires documented IVDR/MDR scientific evidence sign-off prior to release."
                )
                res = "Enforce mandatory scientific_review flag on all external publishing approval requests."
                self.repo.add_conflict(
                    mission_id, "social_media", "compliance_qa",
                    "MedTech External Publishing Gate", desc, res, "high"
                )
                detected.append({"topic": "MedTech External Publishing Gate", "severity": "high", "resolution": res})

        return detected

    def _build_executive_report(
        self,
        mission_id: str,
        company: dict[str, Any],
        objective: str,
        outputs: dict[str, AgentOutput],
        conflicts: list[dict[str, Any]],
        approvals: list[dict[str, Any]],
        total_tokens: int,
        total_cost: float,
    ) -> dict[str, Any]:
        all_sources = sorted({s for o in outputs.values() for s in o.sources})
        avg_conf = round(sum(o.confidence for o in outputs.values()) / max(1, len(outputs)), 2)
        cmo_out = outputs.get("cmo")
        return {
            "mission_id": mission_id,
            "company_name": company["name"],
            "is_medtech": bool(company.get("is_medtech")),
            "objective": objective,
            "execution_mode": settings.execution_mode,
            "generated_at": utc_now(),
            "average_confidence": avg_conf,
            "agents_executed": len(outputs),
            "conflicts_detected": conflicts,
            "pending_approvals_count": len(approvals),
            "token_usage": total_tokens,
            "estimated_cost_usd": total_cost,
            "cmo_summary": cmo_out.summary if cmo_out else "",
            "recommendations": cmo_out.recommendations if cmo_out else [],
            "sources": all_sources,
            "limitations": cmo_out.data_limitations if cmo_out else "",
        }
