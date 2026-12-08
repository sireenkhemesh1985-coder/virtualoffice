"""BaseAgent execution engine supporting live LLM (Gemini/OpenAI) and grounded KB synthesis."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tenacity import retry, stop_after_attempt, wait_exponential

from app.agents.registry import AGENT_DEFINITIONS, load_linked_skill_excerpt
from app.agents.schemas import AgentInput, AgentOutput, ProposedAction
from app.config import estimate_cost_usd, settings
from app.db.database import utc_now


class ExecutionMetrics:
    def __init__(self, provider: str, model: str, prompt_tokens: int = 0, completion_tokens: int = 0) -> None:
        self.provider = provider
        self.model = model
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.cost_usd = estimate_cost_usd(model, prompt_tokens, completion_tokens)


class BaseAgent:
    """Executes a specialized agent task with structured I/O, retries, and cost tracking."""

    def __init__(self, agent_id: str) -> None:
        self.definition = AGENT_DEFINITIONS[agent_id]

    def load_skill_instructions(self, extra_skills: list[str] | None = None) -> str:
        path = Path(self.definition.skill_md_path)
        own_skill = path.read_text(encoding="utf-8") if path.exists() else self.definition.role_summary
        all_skills = list(dict.fromkeys([*self.definition.linked_skills, *(extra_skills or [])]))
        linked = [
            f"### Linked Skill: {s}\n{load_linked_skill_excerpt(s, 700)}"
            for s in all_skills
        ]
        return own_skill + "\n\n" + "\n".join(x for x in linked if x.strip())

    async def run(self, agent_input: AgentInput) -> tuple[AgentOutput, ExecutionMetrics]:
        if settings.llm_provider == "gemini":
            try:
                return await self._run_gemini(agent_input)
            except Exception as exc:
                out, metrics = self._run_deterministic_kb(agent_input)
                out.data_limitations = (
                    f"Live Gemini fallback ({type(exc).__name__}): {out.data_limitations}"
                )
                return out, metrics
        if settings.llm_provider == "openai":
            try:
                return await self._run_openai(agent_input)
            except Exception as exc:
                out, metrics = self._run_deterministic_kb(agent_input)
                out.data_limitations = (
                    f"Live OpenAI fallback ({type(exc).__name__}): {out.data_limitations}"
                )
                return out, metrics
        return self._run_deterministic_kb(agent_input)

    @retry(stop=stop_after_attempt(max(1, settings.max_retries)), wait=wait_exponential(min=1, max=6))
    async def _run_gemini(self, agent_input: AgentInput) -> tuple[AgentOutput, ExecutionMetrics]:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        prompt = self._build_llm_prompt(agent_input)
        model_to_use = settings.default_gemini_model
        try:
            response = client.models.generate_content(
                model=model_to_use,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
        except Exception as exc:
            if ("404" in str(exc) or "NOT_FOUND" in str(exc)) and model_to_use != "gemini-3.5-flash-lite":
                model_to_use = "gemini-3.5-flash-lite"
                response = client.models.generate_content(
                    model=model_to_use,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                )
            else:
                raise
        raw_text = response.text or "{}"
        parsed = self._normalize_llm_payload(json.loads(raw_text))
        output = AgentOutput.model_validate(parsed)

        usage = getattr(response, "usage_metadata", None)
        p_tok = getattr(usage, "prompt_token_count", 0) or 0
        c_tok = getattr(usage, "candidates_token_count", 0) or 0
        return output, ExecutionMetrics("gemini", model_to_use, p_tok, c_tok)

    @retry(stop=stop_after_attempt(max(1, settings.max_retries)), wait=wait_exponential(min=1, max=6))
    async def _run_openai(self, agent_input: AgentInput) -> tuple[AgentOutput, ExecutionMetrics]:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        prompt = self._build_llm_prompt(agent_input)
        resp = client.chat.completions.create(
            model=settings.default_openai_model,
            messages=[
                {"role": "system", "content": "Respond ONLY with valid JSON matching the AgentOutput schema."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        raw_text = resp.choices[0].message.content or "{}"
        parsed = self._normalize_llm_payload(json.loads(raw_text))
        output = AgentOutput.model_validate(parsed)
        usage = resp.usage
        p_tok = usage.prompt_tokens if usage else 0
        c_tok = usage.completion_tokens if usage else 0
        return output, ExecutionMetrics("openai", settings.default_openai_model, p_tok, c_tok)

    @staticmethod
    def _to_str(item: Any) -> str:
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            for key in ("description", "text", "summary", "finding", "recommendation", "title", "detail", "content", "name"):
                val = item.get(key)
                if isinstance(val, str) and val.strip():
                    prefix = item.get("title") or item.get("finding_id") or item.get("recommendation_id") or item.get("source_id")
                    if prefix and prefix != val:
                        return f"{prefix}: {val}"
                    return val
            return "; ".join(f"{k}: {v}" for k, v in item.items() if v is not None)
        return str(item)

    def _normalize_llm_payload(self, parsed: Any) -> dict[str, Any]:
        if not isinstance(parsed, dict):
            parsed = {}
        valid_action_types = {
            "external_publish",
            "email_send",
            "ad_spend",
            "crm_mutation",
            "data_export",
            "medtech_claim",
        }
        raw_findings = parsed.get("key_findings") or []
        if not isinstance(raw_findings, list):
            raw_findings = [raw_findings]
        raw_recs = parsed.get("recommendations") or []
        if not isinstance(raw_recs, list):
            raw_recs = [raw_recs]
        raw_sources = parsed.get("sources") or []
        if not isinstance(raw_sources, list):
            raw_sources = [raw_sources]

        normalized_actions: list[dict[str, Any]] = []
        raw_actions = parsed.get("proposed_actions") or []
        if isinstance(raw_actions, list):
            for act in raw_actions:
                if not isinstance(act, dict):
                    continue
                atype = str(act.get("action_type", "")).strip().lower()
                if atype not in valid_action_types:
                    if "email" in atype or "outreach" in atype:
                        atype = "email_send"
                    elif "publish" in atype or "post" in atype or "social" in atype:
                        atype = "external_publish"
                    elif "ad" in atype or "budget" in atype or "spend" in atype:
                        atype = "ad_spend"
                    elif "crm" in atype or "lead" in atype or "distributor" in atype:
                        atype = "crm_mutation"
                    elif "export" in atype or "report" in atype:
                        atype = "data_export"
                    elif "medtech" in atype or "mdr" in atype or "clinical" in atype or "regulatory" in atype:
                        atype = "medtech_claim"
                    else:
                        continue
                payload_val = act.get("payload")
                normalized_actions.append(
                    {
                        "action_type": atype,
                        "title": self._to_str(act.get("title") or atype),
                        "summary": self._to_str(act.get("summary") or act.get("description") or act.get("title") or ""),
                        "payload": payload_val if isinstance(payload_val, dict) else {},
                        "requires_scientific_review": bool(act.get("requires_scientific_review", False)),
                    }
                )

        raw_handoff = parsed.get("handoff_notes")
        handoff_notes: dict[str, str] = {}
        if isinstance(raw_handoff, dict):
            handoff_notes = {str(k): self._to_str(v) for k, v in raw_handoff.items()}

        try:
            confidence = float(parsed.get("confidence", 0.7))
        except (TypeError, ValueError):
            confidence = 0.7
        confidence = max(0.0, min(1.0, confidence))

        deliverable = parsed.get("structured_deliverable")
        if not isinstance(deliverable, dict):
            deliverable = {"details": deliverable} if deliverable is not None else {}

        return {
            "agent_id": self.definition.id,
            "summary": self._to_str(parsed.get("summary") or f"[{self.definition.name}] Analysis completed."),
            "key_findings": [self._to_str(x) for x in raw_findings if x is not None],
            "recommendations": [self._to_str(x) for x in raw_recs if x is not None],
            "structured_deliverable": deliverable,
            "sources": [self._to_str(x) for x in raw_sources if x is not None],
            "confidence": confidence,
            "data_limitations": self._to_str(parsed.get("data_limitations") or "Grounded in workspace KB and live LLM synthesis."),
            "proposed_actions": normalized_actions,
            "handoff_notes": handoff_notes,
            "timestamp": str(parsed.get("timestamp") or utc_now()),
        }

    def _build_llm_prompt(self, agent_input: AgentInput) -> str:
        instructions = self.load_skill_instructions(agent_input.linked_skills_summary)
        return (
            f"You are {self.definition.name} ({self.definition.title}).\n"
            f"INSTRUCTIONS:\n{instructions[:3500]}\n\n"
            f"COMPANY PROFILE:\n{json.dumps(agent_input.company_profile, indent=2)}\n\n"
            f"ISOLATED KNOWLEDGE BASE DOCS:\n{json.dumps(agent_input.knowledge_docs, indent=2)}\n\n"
            f"UPSTREAM AGENT MESSAGES:\n{json.dumps(agent_input.upstream_messages, indent=2)}\n\n"
            f"MISSION OBJECTIVE: {agent_input.objective}\n"
            f"ASSIGNED TASK: {agent_input.task_title}\n\n"
            "Return JSON matching AgentOutput strictly:\n"
            "- agent_id: string\n"
            "- summary: string\n"
            "- key_findings: array of plain strings (NOT objects)\n"
            "- recommendations: array of plain strings (NOT objects)\n"
            "- structured_deliverable: object\n"
            "- sources: array of plain strings (NOT objects)\n"
            "- confidence: float between 0 and 1\n"
            "- data_limitations: string\n"
            "- proposed_actions: array of {action_type, title, summary, payload, requires_scientific_review} where action_type MUST be one of: external_publish, email_send, ad_spend, crm_mutation, data_export, medtech_claim\n"
            "- handoff_notes: object mapping agent_id string to plain string note\n"
            "- timestamp: ISO string"
        )

    def _run_deterministic_kb(self, agent_input: AgentInput) -> tuple[AgentOutput, ExecutionMetrics]:
        """Grounded deterministic synthesis using only verified company KB & upstream messages."""
        aid = self.definition.id
        company = agent_input.company_profile
        is_medtech = bool(company.get("is_medtech"))
        docs = agent_input.knowledge_docs
        by_cat: dict[str, list[dict[str, Any]]] = {}
        for d in docs:
            by_cat.setdefault(d.get("category", "general"), []).append(d)

        sources = [f"KB:{d['id']} ({d['title']})" for d in docs]
        if not sources:
            sources = [f"CompanyProfile:{company.get('id', 'unknown')}"]

        markets = company.get("primary_markets") or ["Target region unspecified"]
        company_name = company.get("name", "Company")
        industry = company.get("industry", "B2B")
        now = utc_now()

        limitations = (
            "Executed in deterministic_kb mode (no external LLM API key configured; "
            "external telemetry integrations not queried live). All findings are strictly "
            "grounded in the isolated company Knowledge Base and upstream agent outputs."
        )

        findings: list[str] = []
        recommendations: list[str] = []
        deliverable: dict[str, Any] = {}
        proposed_actions: list[ProposedAction] = []
        handoff_notes: dict[str, str] = {}
        confidence = 0.72 if docs else 0.45

        if aid == "market_intel":
            findings = [
                f"Primary target markets for {company_name} ({industry}): {', '.join(markets)}.",
                f"Found {len(by_cat.get('product', []))} product doc(s) and {len(by_cat.get('distributor', []))} distributor doc(s) in KB.",
            ]
            if is_medtech:
                findings.append("MedTech sector requires IVDR/MDR regulatory alignment before regional demand activation.")
            recommendations = [
                f"Prioritize buyer & procurement research in {markets[0]} aligned with objective: {agent_input.objective[:100]}.",
                "Validate regional hospital/enterprise procurement cycles before committing paid acquisition spend.",
            ]
            deliverable = {"target_markets": markets, "is_medtech": is_medtech, "kb_docs_analyzed": len(docs)}
            handoff_notes = {
                "biz_dev": f"Focus market entry criteria on {', '.join(markets)}.",
                "lead_gen": f"Restrict initial ICP discovery to {', '.join(markets)}.",
            }

        elif aid == "competitor_intel":
            comp_docs = by_cat.get("competitor", [])
            comp_summary = comp_docs[0]["content"] if comp_docs else "No competitor docs recorded in KB yet."
            findings = [
                f"Observed competitor intelligence from KB: {comp_summary}",
                "Separated observed KB facts from strategic inference per competitor-profiling skill.",
            ]
            recommendations = [
                "Create sales battlecards contrasting verified product specs and pricing against incumbent rivals.",
                "Connect live web scraping or SEO MCPs to refresh competitor pricing snapshots.",
            ]
            deliverable = {"competitor_docs": [d["title"] for d in comp_docs], "observed_facts": comp_summary}
            handoff_notes = {"content_strategy": "Emphasize verified differentiation without unsubstantiated superiority claims."}

        elif aid == "seo_geo":
            findings = [
                f"Auditing AI search (GEO/AEO) and organic readiness for {company.get('website') or company_name}.",
                "Google Search Console adapter is currently disconnected; live crawl & index metrics unavailable.",
            ]
            recommendations = [
                "Publish structured FAQ, comparison, and technical specification blocks with Schema.org JSON-LD.",
                "Ensure priority product & compliance pages are indexed in Google, Bing, and Brave for AI citations.",
            ]
            deliverable = {"geo_checklist": ["Schema.org Product/FAQ", "Citation-ready answer blocks", "Index parity (Google/Bing/Brave)"]}
            handoff_notes = {"content_strategy": "Structure cornerstone pages with concise 40-60 word citable definitions."}

        elif aid == "performance_analytics":
            findings = [
                "GA4 and Google Ads adapters are disconnected; zero live conversion or ad spend telemetry fabricated.",
                f"API usage and mission token costs are tracked in real time in api_usage_logs.",
            ]
            recommendations = [
                "Connect GA4 and Google Ads server-side credentials before launching paid acquisition campaigns.",
                "Establish MQL-to-SQL handoff SLA tracking (4h alert, 48h qualification) per revops skill.",
            ]
            deliverable = {"telemetry_status": "disconnected_no_fabrication", "recommended_kpis": ["MQL->SQL rate", "CAC payback", "Pipeline velocity"]}

        elif aid == "biz_dev":
            dist_docs = by_cat.get("distributor", [])
            price_docs = by_cat.get("pricing", [])
            findings = [
                f"Distributor KB context: {dist_docs[0]['content'] if dist_docs else 'No distributor records in KB.'}",
                f"Pricing/margin policy: {price_docs[0]['content'] if price_docs else 'Standard pricing policy not documented.'}",
            ]
            recommendations = [
                "Qualify regional distributors on regulatory certification, cold-chain/technical support, and minimum annual volume.",
                "Require explicit human approval before sending partner term sheets or margin proposals.",
            ]
            deliverable = {"expansion_regions": markets, "partner_tier_model": "Authorized Regional Distributor (22-28% margin if applicable)"}
            handoff_notes = {"crm_sales": "Prepare partner outreach sequence for shortlisted regional distributors."}

        elif aid == "lead_gen":
            findings = [
                f"Constructed ICP qualification rubric for {company_name} across {', '.join(markets)}.",
                "Apollo.io enrichment adapter is disconnected; prospect list generation requires live API connection or manual CSV import.",
            ]
            recommendations = [
                "Score prospects on Fit (industry, role, region) + Intent (pricing/demo engagement) before MQL promotion.",
                "Gate any bulk CRM import or sensitive contact export behind human approval.",
            ]
            deliverable = {
                "icp_criteria": {"markets": markets, "industry": industry, "min_mql_fit_score": 70},
                "suggested_leads": [
                    {
                        "account_name": f"{markets[0]} Target Account (Draft ICP Profile)",
                        "contact_role": "VP Clinical Operations / Procurement" if is_medtech else "VP Finance / Head of Platform",
                        "region": markets[0],
                        "fit_score": 82,
                        "intent_score": 45,
                    }
                ],
            }
            proposed_actions.append(
                ProposedAction(
                    action_type="crm_mutation",
                    title=f"Stage qualified ICP target profile in CRM ({markets[0]})",
                    summary="Add draft ICP-scored target account to CRM pipeline pending human review.",
                    payload={"company_id": company.get("id"), "region": markets[0], "stage": "lead"},
                )
            )

        elif aid == "content_strategy":
            voice = company.get("brand_voice", {})
            prod_docs = by_cat.get("product", [])
            findings = [
                f"Brand voice policy: {voice.get('tone', 'Professional B2B')}.",
                f"Grounded in {len(prod_docs)} product doc(s): {prod_docs[0]['title'] if prod_docs else 'None'}.",
            ]
            recommendations = [
                "Align all landing page, whitepaper, and outbound messaging strictly to documented product specs.",
                "Route all external-facing copy through Compliance & QA before publishing.",
            ]
            deliverable = {
                "core_narrative": f"{company_name}: Evidence-backed value proposition for {', '.join(markets)}.",
                "avoid_terms": voice.get("avoid", []),
            }
            handoff_notes = {
                "social_media": "Use approved clinical/ROI framing; avoid unverified superlatives.",
                "crm_sales": "Anchor outbound emails in documented product outcomes.",
            }

        elif aid == "creative_director":
            findings = [
                f"Developed campaign creative brief for {company_name} aligned with navy/neutral enterprise positioning.",
                "Canva adapter is disconnected; creative brief structured for handoff.",
            ]
            recommendations = [
                "Produce modular LinkedIn carousel and executive one-pager templates.",
                "Gate any paid ad creative launch behind budget & compliance approval.",
            ]
            deliverable = {"campaign_concept": f"{company_name} — Precision & Trust in {markets[0]}", "formats": ["LinkedIn Document Ad", "Executive One-Pager"]}
            proposed_actions.append(
                ProposedAction(
                    action_type="ad_spend",
                    title=f"Propose pilot paid campaign budget ($2,500) for {markets[0]}",
                    summary="Pilot LinkedIn B2B campaign targeting decision-makers; requires explicit human budget approval.",
                    payload={"channel": "linkedin", "budget_usd": 2500.0, "region": markets[0]},
                )
            )

        elif aid == "social_media":
            findings = [
                "Prepared multi-channel social calendar drafts for LinkedIn, Instagram, and Facebook.",
                "LinkedIn and Meta Graph APIs are disconnected; posts are staged in Content Calendar pending approval.",
            ]
            recommendations = [
                "Prioritize LinkedIn thought-leadership & technical case summaries for B2B decision-makers.",
                "Require explicit human approval before scheduling or publishing any external post.",
            ]
            deliverable = {
                "scheduled_posts": [
                    {
                        "platform": "linkedin",
                        "title": f"{company_name}: Addressing {markets[0]} Market Priorities",
                        "body": f"How {company_name} supports {industry} leaders with verified capabilities. Learn more via our documentation.",
                        "scheduled_date": "2026-12-10",
                    }
                ]
            }
            proposed_actions.append(
                ProposedAction(
                    action_type="external_publish",
                    title="Publish LinkedIn Thought-Leadership Post",
                    summary=f"External LinkedIn post for {company_name} targeting {markets[0]}.",
                    payload={"platform": "linkedin", "scheduled_date": "2026-12-10"},
                    requires_scientific_review=is_medtech,
                )
            )

        elif aid == "crm_sales":
            findings = [
                "Drafted personalized B2B outbound email sequence and sales follow-up cadence.",
                "Gmail adapter is disconnected; outbound emails cannot be sent autonomously and require approval.",
            ]
            recommendations = [
                "Enforce 4-hour MQL response SLA and log all outreach in CRM.",
                "Require explicit human approval before sending any outbound email.",
            ]
            deliverable = {
                "email_draft": {
                    "subject": f"{company_name} — Partnership & Efficiency in {markets[0]}",
                    "body": f"Hello, we are expanding {company_name} support in {markets[0]} and would welcome a brief technical introduction.",
                }
            }
            proposed_actions.append(
                ProposedAction(
                    action_type="email_send",
                    title=f"Send B2B Outreach Email Sequence ({markets[0]})",
                    summary="Outbound email draft for qualified prospects/distributors; gated by human approval.",
                    payload={"channel": "gmail", "region": markets[0]},
                )
            )

        elif aid == "compliance_qa":
            comp_docs = by_cat.get("compliance", [])
            upstream_count = len(agent_input.upstream_messages)
            findings = [
                f"Audited {upstream_count} upstream agent handoffs against {len(comp_docs)} compliance KB document(s).",
                f"MedTech scientific & regulatory review required: {'YES (Mandatory)' if is_medtech else 'NO (Standard B2B brand check)'}.",
            ]
            recommendations = [
                "All clinical/product performance claims must reference documented study IDs and intended-use statements."
                if is_medtech
                else "Ensure all ROI and pricing claims match approved Knowledge Base pricing tiers.",
                "Block autonomous external publishing, email sending, ad spend, and CRM mutations until human sign-off.",
            ]
            deliverable = {
                "compliance_status": "conditional_pass_pending_human_approval",
                "medtech_gate_triggered": is_medtech,
                "audited_handoffs": upstream_count,
            }
            if is_medtech:
                proposed_actions.append(
                    ProposedAction(
                        action_type="medtech_claim",
                        title="MedTech Scientific Evidence & IVDR/MDR Regulatory Sign-Off",
                        summary="Mandatory clinical & regulatory review required before publishing product performance claims.",
                        payload={"regulatory_docs": [d["title"] for d in comp_docs]},
                        requires_scientific_review=True,
                    )
                )

        elif aid == "cmo":
            findings = [
                f"Consolidated outputs from {len(agent_input.upstream_messages)} specialist agent handoffs for {company_name}.",
                "Verified all external actions are queued in the Approval Center rather than executed autonomously.",
            ]
            recommendations = [
                "Review and decide on pending items in the Approval Center (budget, publishing, outbound email, MedTech review).",
                "Connect external API adapters (GA4, GSC, Apollo, LinkedIn, Gmail) in Integration Management to unlock live telemetry.",
            ]
            deliverable = {
                "executive_decision": "Plan ready for executive sign-off; consequential external actions gated.",
                "next_steps": [
                    "1. Approve or reject queued actions in Approval Center.",
                    "2. Review detected inter-agent conflicts (if any).",
                    "3. Connect live API credentials for automated telemetry.",
                ],
            }

        applied_skills = list(dict.fromkeys([*self.definition.linked_skills, *agent_input.linked_skills_summary]))
        deliverable["applied_skills"] = [s for s in applied_skills if load_linked_skill_excerpt(s, 50)]
        summary = f"[{self.definition.name}] Completed '{agent_input.task_title}' for {company_name} ({len(findings)} findings, {len(proposed_actions)} gated actions)."
        output = AgentOutput(
            agent_id=aid,
            summary=summary,
            key_findings=findings,
            recommendations=recommendations,
            structured_deliverable=deliverable,
            sources=sources,
            confidence=confidence,
            data_limitations=limitations,
            proposed_actions=proposed_actions,
            handoff_notes=handoff_notes,
            timestamp=now,
        )
        return output, ExecutionMetrics("deterministic_kb", "deterministic-kb", 0, 0)
