"""Structured Pydantic input/output schemas for all 12 specialized agents."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class AgentInput(BaseModel):
    mission_id: str
    company_id: str
    objective: str
    task_title: str
    company_profile: dict[str, Any]
    knowledge_docs: list[dict[str, Any]]
    upstream_messages: list[dict[str, Any]] = Field(default_factory=list)
    linked_skills_summary: list[str] = Field(default_factory=list)


class ProposedAction(BaseModel):
    action_type: Literal[
        "external_publish",
        "email_send",
        "ad_spend",
        "crm_mutation",
        "data_export",
        "medtech_claim",
    ]
    title: str
    summary: str
    payload: dict[str, Any] = Field(default_factory=dict)
    requires_scientific_review: bool = False


class AgentOutput(BaseModel):
    agent_id: str
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    structured_deliverable: dict[str, Any] = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    data_limitations: str
    proposed_actions: list[ProposedAction] = Field(default_factory=list)
    handoff_notes: dict[str, str] = Field(default_factory=dict)
    timestamp: str


class AgentDefinition(BaseModel):
    id: str
    name: str
    title: str
    wave: int
    depends_on: list[str] = Field(default_factory=list)
    role_summary: str
    tools: list[str]
    permissions: list[str]
    approval_gates: list[str]
    linked_skills: list[str]
    kpis: list[str]
    skill_md_path: str
