"""Context-aware AI Implementation Chat for turning marketing & weak-market recommendations into step-by-step execution."""

from __future__ import annotations

import json
from typing import Any

from app.config import estimate_cost_usd, settings
from app.db.repository import Repository


def _build_context_block(
    company: dict[str, Any],
    kb_docs: list[dict[str, Any]],
    weak_markets: list[dict[str, Any]] | None,
    marketing_analysis: dict[str, Any] | None,
    country_discovery: dict[str, Any] | None,
    selected_topic: str | None,
    social_channels: list[dict[str, Any]] | None = None,
    device_playbook: list[dict[str, Any]] | None = None,
    social_detection: dict[str, Any] | None = None,
) -> str:
    sections: list[str] = []

    sections.append(
        "COMPANY PROFILE:\n"
        f"- Name: {company.get('name', 'ZEUS Bioscience')}\n"
        f"- Industry: {company.get('industry', 'MedTech / ART & IVF')}\n"
        f"- Website: {company.get('website', 'https://zeusbioscience.com/')}\n"
        f"- MedTech Governance (EU MDR/IVDR): {'ACTIVE' if company.get('is_medtech') else 'Standard B2B'}\n"
        f"- Primary Markets: {', '.join(company.get('primary_markets') or [])}"
    )

    if selected_topic and selected_topic != "General / All Recommendations":
        sections.append(f"USER SELECTED FOCUS RECOMMENDATION:\n{selected_topic}")

    if social_channels:
        sc_lines = [
            f"- {c.get('platform')} ({c.get('handle')}, {c.get('url')}): Stats={c.get('observed_stats')} | "
            f"What to Improve={c.get('what_to_improve')} | How to Improve={c.get('how_to_improve')} | "
            f"What to Share={c.get('what_to_share')}"
            for c in social_channels
        ]
        sections.append("SOCIAL MEDIA CHANNEL AUDIT & RECOMMENDATIONS:\n" + "\n".join(sc_lines))

    if social_detection and social_detection.get("accounts"):
        det_lines = [
            f"- {a.get('platform')} ({a.get('url')}): Website Link={a.get('linked_on_website')}, Live={a.get('live_status')}"
            for a in social_detection["accounts"]
        ]
        sections.append("LIVE WEBSITE SOCIAL DETECTION:\n" + "\n".join(det_lines))

    if device_playbook:
        dp_lines = [
            f"- {d.get('device')}: Video='{d.get('video_recommendation', {}).get('title')}' (Hook: {d.get('video_recommendation', {}).get('hook')}) | "
            f"Post='{d.get('post_recommendation', {}).get('title')}'"
            for d in device_playbook
        ]
        sections.append("ZEUS DEVICE VIDEO & POST PLAYBOOK:\n" + "\n".join(dp_lines))

    if weak_markets:
        wm_lines = [
            f"- {w.get('country')} ({w.get('tier')}, Revenue ${w.get('revenue_usd', 0):,.2f}): {w.get('strategy')}"
            for w in weak_markets[:12]
        ]
        sections.append("WEAK & PROSPECTIVE MARKETS (RECOVERY PLAYBOOK):\n" + "\n".join(wm_lines))

    if marketing_analysis:
        ma_parts: list[str] = []
        if marketing_analysis.get("ceo_summary"):
            ma_parts.append(f"CEO Summary: {marketing_analysis['ceo_summary']}")
        for act in (marketing_analysis.get("market_upgrade_actions") or [])[:6]:
            ma_parts.append(f"- Pillar [{act.get('pillar')}]: {act.get('what_to_do')}")
        for er in (marketing_analysis.get("employee_reports") or [])[:6]:
            ma_parts.append(
                f"- {er.get('employee')} ({er.get('role')}): Finding={er.get('finding')} | Recommendation={er.get('recommendation')}"
            )
        for ai in (marketing_analysis.get("action_items") or [])[:8]:
            ma_parts.append(f"- Action ({ai.get('owner')}): {ai.get('action')}")
        if ma_parts:
            sections.append("LATEST TEAM MARKETING ANALYSIS & RECOMMENDATIONS:\n" + "\n".join(ma_parts))

    if country_discovery:
        acc_names = [
            f"{a.get('account_name')} ({a.get('category')}, {a.get('city_region')})"
            for a in (country_discovery.get("discovered_accounts") or [])[:6]
        ]
        sections.append(
            f"LATEST COUNTRY DISCOVERY ({country_discovery.get('country')}):\n"
            f"- Regulatory Pathway: {country_discovery.get('regulatory_pathway')}\n"
            f"- Market Context: {country_discovery.get('market_context')}\n"
            f"- Discovered Accounts: {', '.join(acc_names) if acc_names else 'None'}"
        )

    if kb_docs:
        kb_lines = [f"- [{d.get('category')}] {d.get('title')}: {str(d.get('content', ''))[:300]}" for d in kb_docs[:6]]
        sections.append("COMPANY KNOWLEDGE BASE EXCERPTS:\n" + "\n".join(kb_lines))

    return "\n\n".join(sections)


def ask_implementation_coach(
    repo: Repository,
    company_id: str,
    user_question: str,
    history: list[dict[str, str]] | None = None,
    weak_markets: list[dict[str, Any]] | None = None,
    marketing_analysis: dict[str, Any] | None = None,
    country_discovery: dict[str, Any] | None = None,
    selected_topic: str | None = None,
    social_channels: list[dict[str, Any]] | None = None,
    device_playbook: list[dict[str, Any]] | None = None,
    social_detection: dict[str, Any] | None = None,
    persona_name: str = "Chief Marketing & Operations Implementation Coach",
) -> dict[str, Any]:
    """Answer CEO Sireen's implementation questions with concrete, click-by-click, step-by-step guidance."""
    company = repo.get_company(company_id) or {"id": company_id, "name": "ZEUS Bioscience", "is_medtech": True}
    kb_docs = repo.list_kb_docs(company_id)
    context_block = _build_context_block(
        company=company,
        kb_docs=kb_docs,
        weak_markets=weak_markets,
        marketing_analysis=marketing_analysis,
        country_discovery=country_discovery,
        selected_topic=selected_topic,
        social_channels=social_channels,
        device_playbook=device_playbook,
        social_detection=social_detection,
    )

    system_instruction = (
        f"You are {persona_name} inside MARKETING HQ (Virtual AI Marketing Office) "
        "for CEO Sireen Khemesh. Your job is to clarify any recommendation shown on screen and explain EXACTLY how to "
        "implement it in clear, practical, click-by-click and step-by-step detail.\n"
        "Guidelines:\n"
        "1. Answer directly and clearly in the same language the user writes in (English, Turkish, or French).\n"
        "2. When the user asks 'how to do' a recommendation (e.g., rewriting a YouTube/Instagram bio, adding chapters, "
        "creating Story Highlights, claiming a Facebook vanity URL, running a LinkedIn carousel, or executing a weak-market plan), "
        "give EXACT step-by-step instructions (where to click, exact copy-paste text, examples, and checklist).\n"
        "3. Invite follow-up questions at the end so the conversation feels interactive and supportive.\n"
        "4. Respect EU MDR / IVDR MedTech compliance gates whenever clinical or product claims are involved—never fabricate clinical data."
    )

    history_lines: list[str] = []
    for msg in (history or [])[-8:]:
        role_label = "CEO Sireen" if msg.get("role") == "user" else "AI Implementation Coach"
        history_lines.append(f"{role_label}: {msg.get('content', '')}")
    history_block = "\n".join(history_lines) if history_lines else "(Start of conversation)"

    from app.agents.registry import load_linked_skill_excerpt

    skill_names = [
        "international-market-entry",
        "distributor-qualification",
        "positioning-angles",
        "cold-email",
        "email-sequences",
        "dubbing",
        "scientific-marketing-compliance",
    ]
    skill_excerpts = "\n".join(
        f"[{s}]: {load_linked_skill_excerpt(s, 280)}"
        for s in skill_names
        if load_linked_skill_excerpt(s, 40)
    )

    full_prompt = (
        f"{system_instruction}\n\n"
        f"=== ACTIVE INSTALLED SKILLS ===\n{skill_excerpts}\n\n"
        f"=== WORKSPACE & RECOMMENDATION CONTEXT ===\n{context_block}\n\n"
        f"=== CONVERSATION HISTORY ===\n{history_block}\n\n"
        f"=== CEO QUESTION ===\n{user_question}\n\n"
        "Provide a clear, actionable implementation response:"
    )

    if settings.llm_provider == "gemini":
        import time

        model_chain = list(
            dict.fromkeys(
                [settings.default_gemini_model, "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
            )
        )
        last_exc: Exception | None = None
        for model_name in model_chain:
            for attempt in range(2):
                try:
                    from google import genai
                    from google.genai import types

                    client = genai.Client(api_key=settings.gemini_api_key)
                    response = client.models.generate_content(
                        model=model_name,
                        contents=full_prompt,
                        config=types.GenerateContentConfig(temperature=0.35),
                    )
                    answer = (response.text or "").strip()
                    usage = getattr(response, "usage_metadata", None)
                    p_tok = getattr(usage, "prompt_token_count", 0) or 0
                    c_tok = getattr(usage, "candidates_token_count", 0) or 0
                    cost = estimate_cost_usd(model_name, p_tok, c_tok)
                    repo.log_api_usage(
                        agent_id="cmo",
                        provider="gemini",
                        model=model_name,
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        cost_usd=cost,
                        mission_id=None,
                    )
                    if answer:
                        return {
                            "answer": answer,
                            "provider": "gemini",
                            "model": model_name,
                            "cost_usd": cost,
                        }
                except Exception as exc:
                    last_exc = exc
                    err_s = str(exc)
                    if "429" in err_s or "RESOURCE_EXHAUSTED" in err_s or "404" in err_s or "NOT_FOUND" in err_s:
                        break  # Immediately fail over to next model in chain
                    if attempt == 0 and ("503" in err_s or "UNAVAILABLE" in err_s):
                        time.sleep(1.5)
                        continue
                    break

        is_quota = last_exc is not None and ("429" in str(last_exc) or "RESOURCE_EXHAUSTED" in str(last_exc))
        notice = (
            "ℹ️ **Gemini Free-Tier daily quota reached** — answering from your grounded ZEUS Bioscience Knowledge Base & Playbooks "
            "(upgrade your Gemini API billing tier or wait for daily quota reset for live LLM responses)."
            if is_quota
            else f"ℹ️ **Live Gemini temporarily unavailable** (`{type(last_exc).__name__}`) — answering from your grounded ZEUS Bioscience Playbooks."
        )
        return {
            "answer": (
                f"{notice}\n\n"
                f"### Actionable Implementation Plan ({focus_area})\n"
                f"1. **Regulatory & MDR Readiness (Days 1–5 — Charlotte):** Confirm CE MDR 2017/745 / IVDR technical file, ISO 13485:2016 certificate, and local import registration (ANPP, SFDA, UKCA, NAFDAC, or FDA CDRRHR) before outreach.\n"
                f"2. **Target List & Distributor Qualification (Days 3–10 — Emma & Adrian):** Score top IVF clinics and cold-chain MedTech distributors on Fit + Intent; prioritize hardware-to-consumable bundles (*Piezo Pulse ZPS 26*, *Mismatch Blocker*, *BioPSafe*, *Smart CryoTools*).\n"
                f"3. **Localized B2B Outreach & Content (Days 7–14 — Zeynep, Sercan & Isabella):** Prepare localized technical briefs, short 30–45s workflow demos, and distributor onboarding decks in the target market's language.\n"
                f"4. **Governance & CEO Sign-Off (Day 14 — Sireen):** Route all external emails, social posts, and ad spend through the **Approval Center** before launch."
            ),
            "provider": "fallback_kb",
            "model": settings.default_gemini_model,
            "cost_usd": 0.0,
        }

    if settings.llm_provider == "openai":
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.openai_api_key)
            resp = client.chat.completions.create(
                model=settings.default_openai_model,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": f"{context_block}\n\nConversation:\n{history_block}\n\nQuestion: {user_question}"},
                ],
                temperature=0.35,
            )
            answer = (resp.choices[0].message.content or "").strip()
            usage = resp.usage
            p_tok = usage.prompt_tokens if usage else 0
            c_tok = usage.completion_tokens if usage else 0
            cost = estimate_cost_usd(settings.default_openai_model, p_tok, c_tok)
            repo.log_api_usage(
                agent_id="cmo",
                provider="openai",
                model=settings.default_openai_model,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                cost_usd=cost,
                mission_id=None,
            )
            return {
                "answer": answer,
                "provider": "openai",
                "model": settings.default_openai_model,
                "cost_usd": cost,
            }
        except Exception as exc:
            return {
                "answer": f"⚠️ OpenAI request failed (`{type(exc).__name__}: {exc}`). Please retry.",
                "provider": "fallback",
                "model": settings.default_openai_model,
                "cost_usd": 0.0,
            }

    return {
        "answer": (
            "*(Running in deterministic_kb mode — configure GEMINI_API_KEY or OPENAI_API_KEY in `.env` for live AI coaching.)*\n\n"
            f"**Implementation Guide for:** `{selected_topic or user_question}`\n"
            "1. **Regulatory & Pricing Readiness:** Confirm EU MDR Class IIa / local import registration and prepayment/freight thresholds.\n"
            "2. **Target List & Qualification:** Shortlist IVF clinics and vetted regional distributors via Country Discovery.\n"
            "3. **Outreach & Approval:** Draft clinical/technical outreach pack and approve it in the **Approval Center** before sending.\n"
            "4. **30-Day Review:** Track replies, demo bookings, and distributor margin proposals in **CRM & Leads**."
        ),
        "provider": "deterministic_kb",
        "model": "deterministic-kb",
        "cost_usd": 0.0,
    }
