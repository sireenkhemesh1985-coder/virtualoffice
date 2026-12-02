"""Social Media Audit & Content Strategy executed by MARKETING HQ Social Media Employees."""

from __future__ import annotations

import re
from typing import Any

import httpx

from app.agents.base import BaseAgent
from app.agents.employees import EMPLOYEE_TO_AGENT_BRAIN, seed_permanent_employees
from app.agents.schemas import AgentInput
from app.db.database import utc_now
from app.db.repository import Repository

ZEUS_SOCIAL_CHANNELS: list[dict[str, Any]] = [
    {
        "platform": "YouTube",
        "handle": "@ZeusBioscience",
        "url": "https://www.youtube.com/@ZeusBioscience",
        "observed_stats": "24 subscribers | 20 videos | 2,679 total views | 5 playlists",
        "what_to_improve": (
            "1) Dense bio lacks B2B hook & demo CTA in first 2 lines; "
            "2) Facebook page not linked in channel Links; "
            "3) Generic title 'Zeus Bioscience' (49:00, 43 views) & low views on 'Zeus Smart CryoTools' (12 views); "
            "4) Some Short titles ('The Final Answer to Failed IVF', 'Miracle IVF Success') risk EU MDR clinical-claim non-compliance."
        ),
        "how_to_improve": (
            "Rewrite channel bio with a 1-line value proposition for embryologists/distributors + demo link; "
            "add Facebook URL to channel links; retitle the 49-min video with chapters & keywords; "
            "cut 3-second-hook Shorts from Smart CryoTools; reframe Short titles around workflow precision & ESHRE/AOA evidence."
        ),
        "what_to_share": (
            "2x/month deep-dive lab demos (Mismatch Blocker, BioPSafe, Smart CryoTools) + "
            "1x/week 30-45s Shorts (embryologist tips, congress booth clips, Jordan/MEFS customer installations)."
        ),
    },
    {
        "platform": "Instagram",
        "handle": "@zeus.bioscience",
        "url": "https://www.instagram.com/zeus.bioscience/",
        "observed_stats": "70 followers | 8 following | 12 visible grid posts/Reels",
        "what_to_improve": (
            "1) Bio includes #ivf #biotechnology (wasted bio characters) and lacks a clear B2B CTA; "
            "2) No organized Story Highlights for products, congresses, or distributor inquiries; "
            "3) Heavy focus on event/booth recaps with few save-worthy educational carousels; "
            "4) Low non-follower discovery velocity."
        ),
        "how_to_improve": (
            "Replace bio hashtags with B2B positioning + 'Request Lab Demo / Distributor Kit 👇'; "
            "create 5 Story Highlights (Piezo AOA, Mismatch Blocker, Smart Cryo, Congresses, CE/MDR); "
            "use Trial Reels with 3-second hooks for embryologists; engineer carousels for saves & DM sends."
        ),
        "what_to_share": (
            "3x/week mix: 2 Reels (3s hook: 'How IVF labs eliminate sample mix-ups' / 'Piezo AOA workflow') + "
            "1 Carousel (ESHRE AOA checklist, vitrification workflow, or BioPSafe traceability guide)."
        ),
    },
    {
        "platform": "Facebook",
        "handle": "Zeus Bioscience (ID 61584302085998)",
        "url": "https://www.facebook.com/profile.php?id=61584302085998",
        "observed_stats": "4 followers | 0 reviews | Numeric profile URL | 4 recent posts",
        "what_to_improve": (
            "1) Numeric URL (profile.php?id=61584302085998) instead of custom @ZeusBioscience username; "
            "2) Very small follower base (4 followers) — Page feed broadcasting alone gets ~1.65% reach; "
            "3) External links in post bodies suppress reach."
        ),
        "how_to_improve": (
            "Claim vanity username facebook.com/ZeusBioscience; cross-post native Reels (without IG watermark) for unconnected discovery; "
            "move website/demo links to the FIRST COMMENT; have Sireen & team engage in the first 30-60 minutes; "
            "participate authentically in regional embryology & MedTech distributor Groups."
        ),
        "what_to_share": (
            "2x/week native Reels (MEFS 2026 booth walkthroughs, product demos) + "
            "1x/week trust-building post (distributor milestones, Ankara R&D team spotlight) with demo link in first comment."
        ),
    },
]

RECOMMENDED_CONTENT_QUEUE: list[dict[str, str]] = [
    {
        "platform": "YouTube Shorts + Instagram Reels + Facebook Reels",
        "title": "Zero-Error Witnessing: 3 Steps to Prevent Lab Mix-Ups (ZEUS Mismatch Blocker)",
        "hook": "One mislabeled dish can cost a clinic everything. Here is how digital witnessing verifies every step.",
        "compliance_note": "Focuses on traceability workflow & double-witnessing efficiency (EU MDR compliant; no outcome guarantee).",
    },
    {
        "platform": "Instagram Carousel (Save & Send Engine)",
        "title": "ESHRE AOA Protocol Checklist & Piezo Pulse Workflow",
        "hook": "5 lab checks before Assisted Oocyte Activation — save this for your embryology team.",
        "compliance_note": "Cites ESHRE Good Practice Recommendations; avoids 'miracle/final answer' phrasing.",
    },
    {
        "platform": "YouTube Long-Form + LinkedIn/FB",
        "title": "ZEUS Smart CryoTools: Ergonomic Vitrification Lab Walkthrough (With Chapters)",
        "hook": "Full 3-minute benchtop walkthrough for embryologists & regional MedTech distributors.",
        "compliance_note": "Demonstrates ergonomic handling & biosafety; distributor CTA placed in description/first comment.",
    },
]


async def check_social_channels_live() -> list[dict[str, Any]]:
    """Fetch live public HTTP reachability and page titles for the 3 ZEUS Bioscience social channels."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ZEUS-VirtualOffice-SocialMonitor/1.0)"}
    snapshots: list[dict[str, Any]] = []
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers) as client:
            for ch in ZEUS_SOCIAL_CHANNELS:
                status = "unreachable"
                page_title = ""
                note = "Network/HTTP check unavailable"
                try:
                    resp = await client.get(ch["url"])
                    status = f"HTTP {resp.status_code}"
                    m = re.search(r"<title[^>]*>(.*?)</title>", resp.text, re.IGNORECASE | re.DOTALL)
                    if m:
                        page_title = re.sub(r"\s+", " ", m.group(1)).strip()[:120]
                    if "login" in str(resp.url).lower():
                        note = "Public header only (deeper insights require native login)"
                    elif resp.status_code == 200:
                        note = "Live public profile reachable"
                    else:
                        note = f"Returned {resp.status_code}"
                except Exception as exc:
                    note = f"Check skipped/timeout ({type(exc).__name__})"
                snapshots.append({
                    "platform": ch["platform"],
                    "handle": ch["handle"],
                    "url": ch["url"],
                    "live_status": status,
                    "page_title": page_title or ch["handle"],
                    "access_note": note,
                    "checked_at": utc_now(),
                })
    except Exception:
        return []
    return snapshots


def get_daily_social_checks(repo: Repository, company_id: str) -> list[dict[str, Any]]:
    """Return all recorded daily social media checks & employee feedback for a workspace."""
    return [
        m
        for m in repo.list_meetings(company_id)
        if m.get("meeting_type") in ("Social Media Daily Check", "Social Media Audit")
    ]


async def run_social_media_audit(
    repo: Repository,
    company_id: str,
    custom_focus: str = "",
    check_mode: str = "daily",
    allow_live_web: bool = True,
) -> dict[str, Any]:
    """Dispatch the Social Media team (Isabella, Sophia, Noah, Olivia, Charlotte, Sireen) to audit ZEUS channels."""
    company = repo.get_company(company_id)
    if not company:
        raise ValueError(f"Company '{company_id}' not found")
    seed_permanent_employees(repo)
    kb_docs = repo.list_kb_docs(company_id)
    live_snapshots = await check_social_channels_live() if allow_live_web else []
    today_str = utc_now()[:10]

    channel_brief = "; ".join(
        f"{c['platform']} ({c['handle']}: {c['observed_stats']})" for c in ZEUS_SOCIAL_CHANNELS
    )
    focus_note = f" Focus: {custom_focus.strip()}" if custom_focus.strip() else ""

    steps = [
        (
            "emp_isabella",
            "Social Channel Audit (YouTube, Instagram, Facebook)",
            f"Audit ZEUS Bioscience's 3 channels ({channel_brief}). Identify what to improve, how to improve, and weekly posting cadence.{focus_note}",
        ),
        (
            "emp_sophia",
            "Creative & Visual Identity Audit",
            "Review YouTube thumbnails, Instagram grid/Story Highlights, and Reels 3-second visual hooks for ZEUS IVF lab devices.",
        ),
        (
            "emp_noah",
            "Social SEO & Cross-Channel Linking",
            "Audit YouTube titles/descriptions, Instagram bio keywords, and Facebook vanity URL (@ZeusBioscience) + first-comment link routing.",
        ),
        (
            "emp_olivia",
            "Weekly B2B Content & Share Plan",
            "Create concrete post ideas (Reels, Shorts, Carousels) for Piezo Pulse Stimulator, Mismatch Blocker, BioPSafe, and Smart CryoTools.",
        ),
        (
            "emp_charlotte",
            "EU MDR / IVDR Social Compliance Review",
            "Review YouTube Short titles ('The Final Answer to Failed IVF', 'Miracle IVF Success') and ensure all new social copy complies with EU MDR 2017/745.",
        ),
    ]

    work_log: list[dict[str, Any]] = []
    transcript: list[dict[str, Any]] = []
    decisions: list[str] = []
    action_items: list[dict[str, Any]] = []

    for eid, task_title, obj in steps:
        emp = repo.get_employee(eid)
        if not emp:
            continue
        repo.update_employee_status(eid, "Working")
        runner = BaseAgent(EMPLOYEE_TO_AGENT_BRAIN.get(eid, "social_media"))
        prior = [{"from_employee": w["name"], "role": w["role"], "summary": w["output_summary"]} for w in work_log[-2:]]
        out, metrics = await runner.run(
            AgentInput(
                mission_id="social_media_audit",
                company_id=company_id,
                objective=obj,
                task_title=task_title,
                company_profile=company,
                knowledge_docs=kb_docs,
                upstream_messages=prior,
                linked_skills_summary=emp.get("skills_json", []),
            )
        )
        repo.log_api_usage(
            agent_id=eid,
            provider=metrics.provider,
            model=metrics.model,
            prompt_tokens=metrics.prompt_tokens,
            completion_tokens=metrics.completion_tokens,
            cost_usd=metrics.cost_usd,
        )
        key_pt = out.key_findings[0] if out.key_findings else out.summary
        rec = out.recommendations[0] if out.recommendations else out.summary
        work_log.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "task": task_title,
            "output_summary": f"{key_pt} | Action: {rec}",
            "confidence": out.confidence,
        })
        transcript.append({
            "employee_id": eid,
            "name": emp["name"],
            "role": emp["role"],
            "statement": f"{key_pt} — Action: {rec}",
            "confidence": out.confidence,
            "timestamp": utc_now(),
        })
        decisions.append(f"[{emp['name']}] {rec}")
        action_items.append({"owner": emp["name"], "employee_id": eid, "action": rec})
        repo.update_employee_status(eid, "Available")

    # Queue ready-to-publish social post pack in Approval Center (human sign-off required)
    approval = repo.create_approval_request(
        company_id=company_id,
        agent_id="emp_isabella",
        action_type="external_publish",
        title="[Isabella & Charlotte] Social Media Content Pack (YouTube / IG / FB) — 3 MDR-Compliant Posts",
        summary=(
            "Queued 3 MDR-compliant social posts/Reels scripts (Mismatch Blocker, ESHRE AOA Carousel, Smart CryoTools Walkthrough) "
            "plus YouTube/IG/FB profile optimization checklist. Pending CEO Sireen approval."
        ),
        payload={
            "channels": [c["url"] for c in ZEUS_SOCIAL_CHANNELS],
            "posts": RECOMMENDED_CONTENT_QUEUE,
        },
        requires_scientific_review=bool(company.get("is_medtech")),
    )

    exec_summary = (
        f"[{today_str}] Daily Social Check completed by Head Manager Sireen & 5 Social/Compliance employees for "
        f"YouTube (@ZeusBioscience), Instagram (@zeus.bioscience), and Facebook (ID 61584302085998); "
        f"3 compliant posts queued in Approval Center."
    )
    meeting = repo.create_meeting(
        company_id=company_id,
        title=f"Daily Social Media Check & Feedback ({today_str})",
        meeting_type="Social Media Daily Check" if check_mode == "daily" else "Social Media Audit",
        agenda=f"Daily check of {channel_brief}",
        participants=[w["employee_id"] for w in work_log] + ["emp_alex"],
        transcript=transcript,
        executive_summary=exec_summary,
        decisions=decisions,
        action_items=action_items,
    )
    repo.log_audit(
        "Sireen",
        "head_manager",
        "social_media_daily_check",
        "social_channels",
        company_id,
        company_id=company_id,
        details={"date": today_str, "approval_id": approval["id"], "meeting_id": meeting["id"], "channels": 3},
    )

    return {
        "checked_date": today_str,
        "live_snapshots": live_snapshots,
        "channels": ZEUS_SOCIAL_CHANNELS,
        "recommended_posts": RECOMMENDED_CONTENT_QUEUE,
        "employee_work_log": work_log,
        "approval_request": approval,
        "meeting_id": meeting["id"],
        "executive_summary": exec_summary,
    }


async def auto_run_daily_social_check_if_due(
    repo: Repository,
    company_id: str,
    allow_live_web: bool = True,
) -> dict[str, Any] | None:
    """Automatically run today's daily social check if none has been logged yet today."""
    today_str = utc_now()[:10]
    existing = get_daily_social_checks(repo, company_id)
    if existing and str(existing[0].get("created_at", ""))[:10] == today_str:
        return None
    return await run_social_media_audit(
        repo,
        company_id,
        custom_focus="Automated daily check & feedback",
        check_mode="daily",
        allow_live_web=allow_live_web,
    )
