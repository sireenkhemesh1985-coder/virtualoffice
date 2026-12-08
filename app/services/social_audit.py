"""Social Media Audit & Content Strategy executed by MARKETING HQ Social Media Employees."""

from __future__ import annotations

import re
from typing import Any

import httpx

from app.agents.base import BaseAgent
from app.agents.employees import EMPLOYEE_TO_AGENT_BRAIN, seed_permanent_employees
from app.agents.schemas import AgentInput
from app.config import estimate_cost_usd, settings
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
        "handle": "@zeusbioscience",
        "url": "https://www.facebook.com/zeusbioscience",
        "observed_stats": "4 followers | 0 reviews | Custom @zeusbioscience URL | 5 recent posts/Reels",
        "what_to_improve": (
            "1) Very small follower base (4 followers, 0 reviews) — Page feed broadcasting alone gets ~1.65% reach; "
            "2) External links in post bodies suppress organic reach; "
            "3) Missing Facebook link on YouTube channel Links."
        ),
        "how_to_improve": (
            "Cross-post native Reels (without IG watermark) for unconnected discovery; "
            "move website/demo links to the FIRST COMMENT; invite partner clinics/distributors for first verified Page reviews; "
            "have Sireen & team engage in the first 30-60 minutes and link facebook.com/zeusbioscience on YouTube."
        ),
        "what_to_share": (
            "2x/week native Reels (MEFS 2026 booth walkthroughs, product demos) + "
            "1x/week trust-building post (distributor milestones, Ankara R&D team spotlight) with demo link in first comment."
        ),
    },
    {
        "platform": "LinkedIn",
        "handle": "ZEUS Bioscience (Company Page)",
        "url": "https://www.linkedin.com/company/zeusbioscience",
        "observed_stats": "Primary B2B IVF Clinic Director & MedTech Distributor channel (Employee Advocacy required)",
        "what_to_improve": (
            "1) Company pages alone get minimal organic feed reach without executive/employee advocacy; "
            "2) Missing weekly PDF Document Carousels (ESHRE AOA protocols, ISO 13485/CE dossiers, distributor ROI); "
            "3) External links placed inside post body reduce distribution."
        ),
        "how_to_improve": (
            "Pair Company Page credibility posts with CEO Sireen & team personal posts (Employee Advocacy); "
            "publish 1 native PDF Document Carousel/week + 1 short native demo video; "
            "place zeusbioscience.com links in the FIRST COMMENT; run the 'Comment PROTOCOL' B2B lead magnet loop."
        ),
        "what_to_share": (
            "2x/week: 1 technical PDF carousel (e.g., 1-Year Lyophilized Electroliquid vs 2-month liquid logistics, "
            "BioPSafe biopsy traceability) + 1 native 45s device workflow video with 'Comment PROTOCOL' CTA."
        ),
    },
]

ZEUS_DEVICE_SOCIAL_PLAYBOOK: list[dict[str, Any]] = [
    {
        "device": "ZEUS Pulse Stimulator (ZPS 26) + 1-Year Lyophilized Electroliquid",
        "audience": "Senior Embryologists, IVF Lab Directors, Regional MedTech Distributors (MENA, EU, APAC)",
        "video_recommendation": {
            "format": "YouTube Short / Instagram Reel / LinkedIn Native Video (35–45s) + 3-Min YouTube Lab Walkthrough",
            "title": "How Lyophilized Electroliquid Solves the 2-Month Shelf-Life Bottleneck in Piezo AOA",
            "hook": "Still throwing away expired AOA media every 60 days? Watch how 1-year lyophilized powder prepares in 30 seconds.",
            "shots": "0–3s: Cold-chain expiry pain visual | 3–18s: Reconstituting lyophilized Electroliquid + loading Electrodish 1x2 | 18–35s: ZPS 26 controlled pulse interface | 35–45s: CTA to zeusbioscience.com/support for EN/FR/TR manuals & MEA reports.",
            "compliance": (
                "T.C. Sağlık Bakanlığı / TİTCK Madde 15 + EU MDR Class IIa: "
                "DO NOT advertise professional-use devices directly to the public on open social media. "
                "Publish as non-promotional scientific/laboratory quality education (ESHRE AOA standards, MEA >=80% QC, shelf-life logistics) "
                "and host device specs behind an HCP-gated portal ('Sadece Sağlık Meslek Mensuplarına Yöneliktir'). "
                "NEVER use patient testimonials, 'miracle IVF', or 'final answer' claims."
            ),
        },
        "post_recommendation": {
            "format": "LinkedIn Scientific PDF Carousel (HCP-Only) + Gated Webinar Invite",
            "title": "ESHRE Good Practice & Laboratory QC Standards in Assisted Oocyte Activation (For Healthcare Professionals)",
            "copy_outline": "Slide 1: Clear HCP-Only disclaimer ('For Healthcare Professionals Only / Sadece Sağlık Meslek Mensuplarına Yöneliktir') | Slide 2: ESHRE AOA protocol criteria | Slide 3: Cold-chain & lyophilized media stability science | Slide 4: MEA >=80% & LAL endotoxin QC benchmarks | Slide 5: Register for our closed HCP embryologist webinar (no public consumer sales pitch).",
            "cta": "Direct HCPs to the verified Healthcare Professional portal on https://zeusbioscience.com/ (first comment).",
        },
    },
    {
        "device": "ZEUS Black-Box BioPSafe",
        "audience": "PGT-A / Embryo Biopsy Labs, Quality Managers, High-Volume IVF Clinics",
        "video_recommendation": {
            "format": "Instagram Reel / YouTube Short / LinkedIn Video (30–45s)",
            "title": "Beyond Dish Matching: Tracking Every Individual Embryo & PCR Tube in Real Time",
            "hook": "Standard witnessing stops at the dish. What happens when you biopsy 12 embryos into 12 PCR tubes?",
            "shots": "0–3s: Close-up of biopsy pipette & PCR tubes | 3–20s: Stereo-microscope real-time tracking + dual trackball control | 20–35s: Automatic audit-ready biopsy report printing | 35–45s: CTA for live BioPSafe demo.",
            "compliance": (
                "T.C. Sağlık Bakanlığı / TİTCK Madde 15 + EU MDR: Frame public social posts strictly as laboratory biosafety & "
                "ISO 13485 traceability awareness (no consumer product ads, no public price/campaign CTAs, no patient outcome promises). "
                "Keep device-specific demos inside HCP-gated portals or closed congress/webinar sessions."
            ),
        },
        "post_recommendation": {
            "format": "LinkedIn Scientific Thought-Leadership Post (HCP Audience) + Congress Education Slide",
            "title": "Embryology Lab Quality Standards: Why Chain-of-Custody Traceability Matters in PGT-A Biopsy",
            "copy_outline": "Focus on CAP/ISO 13485 laboratory safety standards and biopsy-to-PCR-tube auditability for embryologists (non-promotional, zero consumer solicitation). Include 'For Healthcare Professionals Only' disclaimer and invite lab directors to our closed HCP technical session.",
            "cta": "Invite verified HCPs to request scientific documentation via the HCP portal on https://zeusbioscience.com/.",
        },
    },
    {
        "device": "ZEUS Mismatch Blocker",
        "audience": "IVF Clinic Owners, Lab Directors, Accreditation Auditors (CAP / ISO / EU)",
        "video_recommendation": {
            "format": "YouTube Short / IG Reel / FB Reel (30s)",
            "title": "Zero-Error Witnessing: How Digital Verification Prevents Gamete Mix-Ups",
            "hook": "One mislabeled dish can destroy a clinic's reputation forever. Here is how digital witnessing locks every step.",
            "shots": "0–3s: Alert visual on mismatch warning | 3–18s: Step-by-step sample verification at the bench | 18–26s: Instant audit trail log | 26–30s: CTA to request a clinic witnessing audit.",
            "compliance": (
                "T.C. Sağlık Bakanlığı / TİTCK Madde 15 + ISO 13485: Present as non-promotional lab-safety education "
                "on electronic witnessing standards; do NOT run paid consumer ads or public sales promotions for professional-use medical devices."
            ),
        },
        "post_recommendation": {
            "format": "LinkedIn Educational Case-Study Post (HCP Audience) + Corporate Quality Highlight",
            "title": "Human Factors in the ART Laboratory: Manual Double-Witnessing vs. Automated Traceability Standards",
            "copy_outline": "Educational comparison of manual call-out fatigue vs. ISO-aligned digital traceability protocols for lab directors (no commercial hype, no patient guarantees, explicit 'For Healthcare Professionals Only' tag).",
            "cta": "Share scientific lab-safety checklist via the HCP-gated documentation portal in the first comment.",
        },
    },
    {
        "device": "ZEUS Smart Cryo-Tools",
        "audience": "Cryo-Bank Managers, High-Volume IVF Labs, Fertility Preservation Centers",
        "video_recommendation": {
            "format": "YouTube Walkthrough (2–3 min with Chapters) + 30s IG/YT Short",
            "title": "4x More Cryo Storage Without Buying Another Liquid Nitrogen Tank",
            "hook": "Running out of liquid nitrogen tank space? See how Smart Cryo-Tools multiply storage capacity up to 4x.",
            "shots": "0–3s: Crowded cryo tank problem | 3–18s: Smart Cryo-Tools ergonomic handling & cryo-resistant barcodes | 18–26s: Digital in-tank traceability lookup | 26–30s: CTA for Cryo-Tools spec sheet.",
            "compliance": "Ground in ergonomic cryo handling, cryo-resistant barcode durability, and up to 4x storage efficiency from official ZEUS product materials.",
        },
        "post_recommendation": {
            "format": "Instagram Saveable Infographic + LinkedIn Poll",
            "title": "How Much Liquid Nitrogen Tank Capacity Is Your Lab Losing to Legacy Canes?",
            "copy_outline": "Run a LinkedIn Poll ('What is your #1 cryo-bank headache? Tank space / Barcode readability / Sample retrieval speed / Audit logs') and follow up with a 4-slide Smart Cryo-Tools breakdown.",
            "cta": "Link Smart Cryo-Tools YouTube demo in the first comment.",
        },
    },
    {
        "device": "ZEUS Time-Lapse Systems",
        "audience": "IVF Medical Directors, Senior Embryologists, Premium Fertility Clinics",
        "video_recommendation": {
            "format": "YouTube Educational Clip + LinkedIn Native Video (45–60s)",
            "title": "Continuous Embryo Monitoring Without Disturbing Culture Stability",
            "hook": "Every time an incubator door opens, culture stability drops. Here is how integrated Time-Lapse protects your workflow.",
            "shots": "0–5s: Incubator door-opening disruption visual | 5–30s: Continuous morphokinetic monitoring interface | 30–45s: Team review & patient communication value | 45–60s: CTA for Time-Lapse technical brochure.",
            "compliance": "Position around uninterrupted culture environment and objective morphokinetic documentation; avoid unverified live-birth-rate promises.",
        },
        "post_recommendation": {
            "format": "LinkedIn Technical Carousel + YouTube Community Post",
            "title": "Building an Integrated Digital IVF Lab: Time-Lapse + Witnessing + Cryo Traceability",
            "copy_outline": "Show how ZEUS connects all 5 lab pillars (ZPS 26, BioPSafe, Mismatch Blocker, Smart Cryo-Tools, Time-Lapse) under one ISO 13485:2016 manufacturer with EN/FR/TR documentation.",
            "cta": "Invite distributors & lab directors to request the full 5-Product ZEUS Catalog via comment/DM.",
        },
    },
]

HIGH_ATTENTION_VIDEO_SCENARIOS: list[dict[str, Any]] = [
    {
        "title": "Scenario 1: The 8:30 AM Monday Lab Rush (Highest DM-Share & Embryologist Retention)",
        "format": "9:16 Vertical (38s) — Instagram Reels, YouTube Shorts, Facebook Reels, LinkedIn Video",
        "compliance_tag": "For Healthcare Professionals Only | Sadece Sağlık Meslek Mensuplarına Yöneliktir",
        "hook_0_3s": "Macro shot of gloved hands holding culture dishes under laminar flow as a timer chimes. Text: '8:30 AM. 6 oocyte pickups. Who is double-witnessing dish #4?'",
        "story_flow": (
            "3–12s (Problem): Split-screen of interrupted manual colleague call-out vs. uninterrupted microscope focus. | "
            "12–26s (Science & Standard): ISO 13485 digital chain-of-custody verification locking dish-to-tube transitions into an immutable audit log. | "
            "26–38s (Authority Close): ZEUS Ankara R&D bench -> 'Read the ART Lab Traceability Whitepaper (HCP Portal Link in First Comment)'."
        ),
        "audio_and_dubbing": "Subtle heartbeat + clean lab chime; produce in English and dub French, Arabic & Turkish corporate versions via ElevenLabs.",
        "titck_mdr_compliance": "100% T.C. Sağlık Bakanlığı / TİTCK Madde 15 & EU MDR safe: non-promotional human-factors & lab-safety education, zero consumer sales pitch.",
    },
    {
        "title": "Scenario 2: The 60-Day Cold-Chain Trap (Highest International Distributor & Clinic ROI)",
        "format": "9:16 or 4:5 (42s) — LinkedIn Native Video & YouTube Shorts (EN / FR / AR)",
        "compliance_tag": "For Healthcare Professionals & Licensed MedTech Partners Only",
        "hook_0_3s": "Close-up of refrigerated medical shipping box with 'CUSTOMS HOLD — DAY 21' next to a ticking 60-day countdown. Text: 'Liquid ART reagents lose half their shelf life before reaching the bench.'",
        "story_flow": (
            "3–15s (Contrast): Side-by-side graphic comparing 60-day liquid cold-chain expiry waste vs. 12-month lyophilized stability. | "
            "15–30s (Lab Proof): Sterile 30-second reconstitution under hood + QC overlay (MEA >= 80% at 96h, LAL Endotoxin Tested). | "
            "30–42s (B2B Close): 20+ export markets map -> 'HCP & Distributor Technical Dossier in First Comment'."
        ),
        "audio_and_dubbing": "Crisp clock tick intro + calm clinical authority voiceover (ElevenLabs EN/FR/AR dubbing for Algeria, MENA & EU).",
        "titck_mdr_compliance": "Focuses strictly on biochemical stability, QC benchmarks, and B2B cold-chain logistics; routed to HCP-gated portal.",
    },
    {
        "title": "Scenario 3: Inside an Ankara IVF Biotech R&D Lab (100% TİTCK-Safe Corporate Prestige)",
        "format": "16:9 YouTube Hero (60s) + 9:16 IG/FB Reel Cutdown (30s)",
        "compliance_tag": "Corporate R&D & Quality Engineering | ZEUS Bioscience",
        "hook_0_3s": "Macro dolly shot across an oscilloscope waveform and precision micro-pulse circuit board. Text: 'In embryology, a microsecond isn't a detail. It's everything.'",
        "story_flow": (
            "3–18s (Craft): 3-cut cleanroom montage — pulse calibration, dual-trackball optical tracking test, and ISO 13485:2016 inspection. | "
            "18–30s (Global Footprint): International congress handshake (MEFS/ESHRE) -> 'ZEUS Bioscience · Trusted Across 20+ Countries'."
        ),
        "audio_and_dubbing": "Clean electronic pulse tone + cinematic engineering ambient bed (`sound-effects` + `voice-isolator`).",
        "titck_mdr_compliance": "Pure corporate R&D & ISO 13485 quality engineering storytelling — zero device sales inducement, 100% legal on Turkish public feeds.",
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
            "emp_layla",
            "Social Media Growth, Account Detection & Device Video Strategy",
            f"As Social Media Growth & Video Expert, diagnose ZEUS Bioscience's social channels ({channel_brief}) and prioritize highest-ROI account growth fixes and device video hooks for ZPS 26, BioPSafe, Mismatch Blocker, Smart Cryo-Tools & Time-Lapse.{focus_note}",
        ),
        (
            "emp_isabella",
            "Social Channel Audit (YouTube, Instagram, Facebook, LinkedIn)",
            f"Audit ZEUS Bioscience's channels ({channel_brief}). Identify what to improve, how to improve, and weekly posting cadence.{focus_note}",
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
        f"YouTube (@ZeusBioscience), Instagram (@zeus.bioscience), and Facebook (@zeusbioscience); "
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


async def detect_social_accounts_from_website(
    website_url: str = "https://zeusbioscience.com/",
) -> dict[str, Any]:
    """Scan the company website live to auto-detect linked social accounts, check reachability, and flag gaps."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ZEUS-VirtualOffice-SocialDetector/1.0)"}
    url_patterns: list[tuple[str, str]] = [
        ("YouTube", r"https?://(?:www\.)?(?:youtube\.com/(?:@[\w\.-]+|channel/[\w-]+|c/[\w-]+|user/[\w-]+)|youtu\.be/[\w-]+)"),
        ("Instagram", r"https?://(?:www\.)?instagram\.com/[\w\.-]+/?"),
        ("Facebook", r"https?://(?:www\.)?facebook\.com/(?:profile\.php\?id=\d+|[\w\.-]+/?)"),
        ("LinkedIn", r"https?://(?:www\.)?linkedin\.com/(?:company|in)/[\w%-]+/?"),
        ("X / Twitter", r"https?://(?:www\.)?(?:twitter\.com|x\.com)/[\w_]+/?"),
        ("TikTok", r"https?://(?:www\.)?tiktok\.com/@[\w\.-]+/?"),
    ]

    found_on_site: dict[str, list[str]] = {}
    scan_status = "unreachable"
    scan_note = ""

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
            resp = await client.get(website_url)
            scan_status = f"HTTP {resp.status_code}"
            html = resp.text or ""
            for platform, pat in url_patterns:
                matches = sorted(set(re.findall(pat, html, flags=re.IGNORECASE)))
                cleaned = [m.rstrip('"\'<>);,') for m in matches if "sharer" not in m.lower() and "intent/tweet" not in m.lower()]
                if cleaned:
                    found_on_site[platform] = cleaned
            scan_note = f"Scanned {website_url} ({len(html):,} chars); found {sum(len(v) for v in found_on_site.values())} social link(s)."
    except Exception as exc:
        scan_note = f"Website scan timeout/error ({type(exc).__name__}); using verified ZEUS channel registry."

    detected_rows: list[dict[str, Any]] = []
    known_by_platform = {c["platform"]: c for c in ZEUS_SOCIAL_CHANNELS}
    all_platforms = list(known_by_platform.keys()) + [p for p in found_on_site.keys() if p not in known_by_platform]

    async with httpx.AsyncClient(timeout=7.0, follow_redirects=True, headers=headers) as client:
        for plat in all_platforms:
            known = known_by_platform.get(plat)
            site_urls = found_on_site.get(plat, [])
            primary_url = site_urls[0] if site_urls else (known["url"] if known else "")
            linked_on_site = "Yes (Detected on website)" if site_urls else "No (Missing from website header/footer!)"

            live_status = "not_checked"
            if primary_url:
                try:
                    r = await client.get(primary_url)
                    live_status = f"HTTP {r.status_code}"
                except Exception as exc:
                    live_status = f"Timeout ({type(exc).__name__})"

            detected_rows.append(
                {
                    "platform": plat,
                    "handle": known["handle"] if known else primary_url.rstrip("/").split("/")[-1],
                    "url": primary_url,
                    "linked_on_website": linked_on_site,
                    "live_status": live_status,
                    "observed_stats": known["observed_stats"] if known else "Newly discovered from website",
                    "priority_fix": known["how_to_improve"] if known else "Audit bio, add B2B CTA, and align posting cadence.",
                }
            )

    missing_links = [r["platform"] for r in detected_rows if r["linked_on_website"].startswith("No")]
    return {
        "website_url": website_url,
        "scan_status": scan_status,
        "scan_note": scan_note,
        "checked_at": utc_now(),
        "accounts": detected_rows,
        "missing_from_website": missing_links,
    }


def generate_device_social_pack(
    repo: Repository,
    company_id: str,
    device_name: str,
    platform: str = "Instagram Reels + YouTube Shorts + LinkedIn",
    language: str = "English",
    goal: str = "IVF Clinic Demos & Regional Distributor Leads",
) -> dict[str, Any]:
    """Have Layla (Social Media Growth & Video Expert) generate a custom Video Script & Post Pack for a ZEUS device."""
    import time

    company = repo.get_company(company_id) or {"id": company_id, "name": "ZEUS Bioscience", "is_medtech": True}
    kb_docs = repo.list_kb_docs(company_id)
    kb_summary = "\n".join(f"- {d['title']}: {str(d['content'])[:320]}" for d in kb_docs[:8])

    device_entry = next((d for d in ZEUS_DEVICE_SOCIAL_PLAYBOOK if d["device"] == device_name), None)
    device_hint = (
        f"Audience: {device_entry['audience']}\n"
        f"Baseline Video Idea: {device_entry['video_recommendation']}\n"
        f"Baseline Post Idea: {device_entry['post_recommendation']}"
        if device_entry
        else ""
    )

    prompt = (
        "You are Layla, Social Media Growth & Video Expert on CEO Sireen Khemesh's MARKETING HQ team at ZEUS Bioscience.\n"
        f"Write a complete, ready-to-execute Social Media Video & Post Pack in {language} for:\n"
        f"- Device: {device_name}\n"
        f"- Target Platform(s): {platform}\n"
        f"- Campaign Goal: {goal}\n\n"
        f"=== VERIFIED ZEUS KNOWLEDGE BASE ===\n{kb_summary}\n\n"
        f"=== DEVICE CONTEXT ===\n{device_hint}\n\n"
        "Deliver the pack with these exact sections:\n"
        "1. **Account Growth Strategy Note** (how this post builds reach/saves/DMs on the selected platform)\n"
        "2. **Ready-to-Film Video Script (30–45 seconds)** — include: 3-Second Hook, Scene-by-Scene Visual + Voiceover table/steps, On-Screen Text, and Spoken CTA\n"
        "3. **Ready-to-Publish Post / Carousel Caption** — include full caption, slide-by-slide outline (if carousel), **First-Comment Link & CTA** (linking https://zeusbioscience.com/), and 5–8 targeted B2B hashtags\n"
        "4. **Turkish Ministry of Health (T.C. Sağlık Bakanlığı / TİTCK Madde 15) & EU MDR Compliance Check** — "
        "STRICTLY enforce TİTCK Medical Device Sales, Advertising and Promotion Regulation (Madde 15) and Sağlık Hizmetlerinde Tanıtım Yönetmeliği: "
        "NO direct-to-consumer advertising, NO public pricing/campaigns, NO patient testimonials or before/after outcome guarantees, NO physician product endorsements on public feeds. "
        "Frame public posts as non-promotional scientific/lab-safety education, corporate R&D/ISO 13485/congress updates, and include 'For Healthcare Professionals Only / Sadece Sağlık Meslek Mensuplarına Yöneliktir' with HCP-gated portal routing.\n"
    )

    if settings.llm_provider == "gemini":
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
                        contents=prompt,
                        config=types.GenerateContentConfig(temperature=0.45),
                    )
                    content = (response.text or "").strip()
                    usage = getattr(response, "usage_metadata", None)
                    p_tok = getattr(usage, "prompt_token_count", 0) or 0
                    c_tok = getattr(usage, "candidates_token_count", 0) or 0
                    cost = estimate_cost_usd(model_name, p_tok, c_tok)
                    repo.log_api_usage(
                        agent_id="emp_layla",
                        provider="gemini",
                        model=model_name,
                        prompt_tokens=p_tok,
                        completion_tokens=c_tok,
                        cost_usd=cost,
                        mission_id=None,
                    )
                    if content:
                        return {
                            "content": content,
                            "provider": "gemini",
                            "model": model_name,
                            "cost_usd": cost,
                        }
                except Exception as exc:
                    last_exc = exc
                    err_s = str(exc)
                    if "429" in err_s or "RESOURCE_EXHAUSTED" in err_s or "404" in err_s or "NOT_FOUND" in err_s:
                        break
                    if attempt == 0 and ("503" in err_s or "UNAVAILABLE" in err_s):
                        time.sleep(1.5)
                        continue
                    break
        return {
            "content": (
                "ℹ️ **Gemini Free-Tier daily quota reached** — generated from ZEUS Bioscience MDR-Compliant Content Templates.\n\n"
                f"### {device_name} — {platform} Content Pack ({language})\n"
                f"1. **3-Second Hook:** Precision IVF lab workflow with **{device_name}** — built for embryology safety and traceability.\n"
                f"2. **Caption:** Discover how **{device_name}** supports consistent laboratory workflows under CE & ISO 13485:2016 standards. "
                f"Message us or visit the link in the first comment to request a technical walkthrough or regional distributor kit.\n"
                f"3. **First-Comment CTA:** Request demo & technical dossier → https://zeusbioscience.com/\n"
                f"4. **EU MDR Check:** Zero unverified clinical outcome promises; workflow & biosafety specs only."
            ),
            "provider": "fallback_kb",
            "model": settings.default_gemini_model,
            "cost_usd": 0.0,
        }

    return {
        "content": (
            f"### {device_name} — {platform} Pack (Grounded Mode)\n\n"
            f"**Video Idea:** {device_entry['video_recommendation']['title'] if device_entry else device_name}\n"
            f"- **3s Hook:** {device_entry['video_recommendation']['hook'] if device_entry else 'See lab workflow precision.'}\n"
            f"- **Shots:** {device_entry['video_recommendation']['shots'] if device_entry else 'Problem -> Bench Demo -> CTA'}\n\n"
            f"**Post Idea:** {device_entry['post_recommendation']['title'] if device_entry else device_name}\n"
            f"- **Outline:** {device_entry['post_recommendation']['copy_outline'] if device_entry else 'Highlight ISO 13485 & workflow benefits.'}\n"
            f"- **CTA:** {device_entry['post_recommendation']['cta'] if device_entry else 'Link https://zeusbioscience.com/ in first comment.'}"
        ),
        "provider": "deterministic_kb",
        "model": "deterministic-kb",
        "cost_usd": 0.0,
    }
