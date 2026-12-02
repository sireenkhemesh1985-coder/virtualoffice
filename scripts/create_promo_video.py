"""Generate a privacy-safe 24-second full-feature social media promo video (1280x720 MP4) for MARKETING HQ."""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import VideoClip

OUT_PATH = Path("assets/marketing_hq_social_promo.mp4")
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720
FPS = 24
DURATION = 28.0


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


F_XL = load_font(48, bold=True)
F_LG = load_font(30, bold=True)
F_MD = load_font(20, bold=False)
F_SM = load_font(15, bold=True)
F_XS = load_font(13, bold=False)


def ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def draw_centered(draw: ImageDraw.ImageDraw, y: int, text: str, font, fill, x_start: int = 0, width: int = W) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((x_start + (width - tw) // 2, y), text, font=font, fill=fill)


def draw_neon_tab(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, text: str, active: bool = False) -> None:
    bg = (29, 78, 216) if active else (22, 34, 56)
    border = (56, 189, 248) if active else (45, 65, 95)
    draw.rounded_rectangle([x, y + 3, x + w, y + h + 3], radius=8, fill=(5, 10, 20))
    draw.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=bg, outline=border, width=2 if active else 1)
    draw.text((x + 14, y + (h - 16) // 2 - 1), text, font=F_XS if len(text) > 16 else F_SM, fill=(248, 250, 252))


def draw_app_shell(draw: ImageDraw.ImageDraw, active_tab: str, caption: str) -> tuple[int, int, int, int]:
    """Draw privacy-safe MARKETING HQ app frame with 3D neon sidebar tabs."""
    # Sidebar
    draw.rectangle([0, 0, 240, H], fill=(11, 18, 32))
    draw.line([(240, 0), (240, H)], fill=(30, 41, 59), width=2)
    draw.text((22, 22), "MARKETING HQ", font=F_MD, fill=(248, 250, 252))
    draw.text((22, 48), "VIRTUAL AI AGENCY", font=F_XS, fill=(56, 189, 248))

    tabs = [
        "Virtual Office",
        "CEO Office",
        "AI Employees (15)",
        "Meetings",
        "Mission Control",
        "Approval Center",
        "Campaigns & Studio",
        "CRM & Leads",
        "Knowledge Base",
        "Integrations",
    ]
    for i, tname in enumerate(tabs):
        draw_neon_tab(draw, 16, 84 + i * 48, 208, 38, tname, active=(tname == active_tab))

    # Top bar
    draw.rectangle([242, 0, W, 62], fill=(15, 23, 42))
    draw.line([(242, 62), (W, 62)], fill=(30, 41, 59), width=2)
    draw.text((270, 18), active_tab, font=F_LG, fill=(248, 250, 252))
    draw.rounded_rectangle([W - 330, 14, W - 24, 48], radius=8, fill=(22, 34, 56), outline=(56, 189, 248), width=1)
    draw.text((W - 314, 23), caption, font=F_XS, fill=(125, 211, 252))

    return 264, 82, W - 24, H - 24


def draw_cursor(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    pts = [(x, y), (x, y + 20), (x + 6, y + 15), (x + 12, y + 24), (x + 15, y + 22), (x + 9, y + 13), (x + 16, y + 12)]
    draw.polygon(pts, fill=(248, 250, 252), outline=(15, 23, 42))


def make_frame(t: float) -> np.ndarray:
    img = Image.new("RGB", (W, H), (15, 23, 42))
    draw = ImageDraw.Draw(img)

    # Subtle grid
    for gx in range(0, W, 64):
        draw.line([(gx, 0), (gx, H)], fill=(20, 31, 52), width=1)
    for gy in range(0, H, 64):
        draw.line([(0, gy), (W, gy)], fill=(20, 31, 52), width=1)

    # SCENE 1 (0 - 3.5s): What MARKETING HQ Does
    if t < 3.5:
        p = ease_out(t / 0.9)
        y_off = int((1 - p) * 26)
        draw_neon_tab(draw, W // 2 - 140, 140 + y_off, 280, 40, "MARKETING HQ  |  3D AI", active=True)
        draw_centered(draw, 215 + y_off, "Your Complete AI Marketing Agency", F_XL, (248, 250, 252))
        draw_centered(draw, 282 + y_off, "Plan • Research • Create • Govern • Launch", F_LG, (56, 189, 248))
        draw_centered(draw, 345 + y_off, "15 Specialized AI Employees inside an Interactive 3D Workspace", F_MD, (148, 163, 184))
        pills = ["3D Office", "AI Meetings", "Approval Center", "Knowledge Base", "11+ Integrations"]
        for i, pl in enumerate(pills):
            if t > 0.4 + i * 0.2:
                draw_neon_tab(draw, 145 + i * 202, 430 + y_off, 186, 42, pl, active=(i == 0))

    # SCENE 2 (3.5 - 8.5s): True 3D Architectural Virtual Office + 15 AI Employees
    elif t < 8.5:
        lt = t - 3.5
        x1, y1, x2, y2 = draw_app_shell(draw, "Virtual Office", "Privacy-Safe Demo Mode")
        draw.rounded_rectangle([x1, y1, x2, y2], radius=12, fill=(11, 18, 32), outline=(56, 189, 248), width=2)

        # True 3D lookAt perspective projection matching office3d.js
        cx, cy = (x1 + x2) // 2 - (125 if lt > 2.4 else 0), (y1 + y2) // 2 + 25
        yaw = -0.38 + lt * 0.12
        cam_y, cam_z = 16.0, 24.0
        dist = math.hypot(cam_y, cam_z)
        cp_cos, cp_sin = cam_z / dist, cam_y / dist
        cy_cos, cy_sin = math.cos(yaw), math.sin(yaw)

        def proj(x: float, y: float, z: float) -> tuple[int, int, float]:
            rx = x * cy_cos - z * cy_sin
            rz = x * cy_sin + z * cy_cos
            dy = y - cam_y
            dz = rz - cam_z
            cy_cam = dy * cp_cos - dz * cp_sin
            depth = -(dy * cp_sin + dz * cp_cos)
            scale = 700.0 / max(6.0, depth)
            return int(cx + rx * scale), int(cy - cy_cam * scale), depth

        def draw_box3d(bx: float, by: float, bz: float, bw: float, bh: float, bd: float, top_c, side_c, out_c=None) -> None:
            hx, hz = bw / 2, bd / 2
            pts_b = [proj(bx - hx, by, bz - hz), proj(bx + hx, by, bz - hz), proj(bx + hx, by, bz + hz), proj(bx - hx, by, bz + hz)]
            pts_t = [proj(bx - hx, by + bh, bz - hz), proj(bx + hx, by + bh, bz - hz), proj(bx + hx, by + bh, bz + hz), proj(bx - hx, by + bh, bz + hz)]
            for i in range(4):
                ni = (i + 1) % 4
                draw.polygon([(pts_b[i][0], pts_b[i][1]), (pts_b[ni][0], pts_b[ni][1]), (pts_t[ni][0], pts_t[ni][1]), (pts_t[i][0], pts_t[i][1])], fill=side_c, outline=out_c)
            draw.polygon([(p[0], p[1]) for p in pts_t], fill=top_c, outline=out_c)

        # 3D Main Floor Slab & Grid
        draw_box3d(0, -0.35, 0, 24, 0.35, 19, (30, 41, 59), (15, 23, 42), (51, 65, 85))
        for gx in range(-12, 13, 3):
            p1, p2 = proj(gx, 0.02, -9.5), proj(gx, 0.02, 9.5)
            draw.line([(p1[0], p1[1]), (p2[0], p2[1])], fill=(45, 60, 88), width=1)
        for gz in range(-9, 10, 3):
            p1, p2 = proj(-12, 0.02, gz), proj(12, 0.02, gz)
            draw.line([(p1[0], p1[1]), (p2[0], p2[1])], fill=(45, 60, 88), width=1)

        # Colored 3D Department Floor Zones & Glass Partitions
        draw_box3d(-6.5, 0.03, -5.8, 9.5, 0.05, 5.4, (30, 58, 138), (23, 37, 84))   # Exec
        draw_box3d(0.5, 0.03, -5.8, 3.6, 0.05, 5.4, (51, 65, 85), (30, 41, 59))     # Conference
        draw_box3d(6.8, 0.03, -5.8, 8.2, 0.05, 5.4, (30, 64, 175), (23, 37, 84))    # Mission Control
        draw_box3d(-6.2, 0.03, 1.5, 10.5, 0.05, 6.4, (17, 94, 89), (19, 78, 74))    # Intel & Growth
        draw_box3d(6.2, 0.03, 1.5, 10.5, 0.05, 6.4, (91, 33, 182), (76, 29, 149))   # Creative
        draw_box3d(-6.2, 0.03, 6.8, 10.5, 0.05, 3.8, (30, 58, 138), (23, 37, 84))   # Ops & QA
        draw_box3d(6.2, 0.03, 6.8, 10.5, 0.05, 3.8, (157, 23, 77), (131, 24, 67))   # Digital Mktg

        # 3D Back Perimeter Wall & Conference Screen
        draw_box3d(0, 0, -9.2, 24, 2.2, 0.25, (71, 85, 105), (51, 65, 85), (100, 116, 139))
        draw_box3d(0.5, 1.0, -8.9, 2.6, 1.1, 0.1, (56, 189, 248), (29, 78, 216), (125, 211, 252))
        draw_box3d(0.5, 0.05, -5.8, 2.4, 0.72, 1.6, (226, 232, 240), (148, 163, 184), (248, 250, 252))

        roles_3d = [
            ("CMO", -8.2, -5.8, (29, 78, 216)), ("Project Mgr", -4.5, -5.8, (2, 132, 199)),
            ("Market Intel", -9.0, 0.2, (13, 148, 136)), ("Competitor", -4.8, 0.2, (13, 148, 136)),
            ("Biz Dev", -9.0, 3.2, (3, 105, 161)), ("Lead Gen", -4.8, 3.2, (37, 99, 235)),
            ("Creative Dir", 4.6, 0.2, (124, 58, 237)), ("Content", 8.8, 0.2, (109, 40, 217)),
            ("Copywriter", 4.6, 3.2, (139, 92, 246)), ("Designer", 8.8, 3.2, (147, 51, 234)),
            ("Data Analyst", -8.2, 6.8, (79, 70, 229)), ("Compliance QA", -4.2, 6.8, (185, 28, 28)),
            ("Social Media", 3.6, 6.8, (219, 39, 119)), ("SEO & GEO", 7.0, 6.8, (5, 150, 105)),
            ("Paid Ads", 10.2, 6.8, (217, 119, 6)),
        ]
        # Depth-sort 3D desks + sculpted corporate characters back-to-front
        female_roles = {"CMO", "Competitor", "Lead Gen", "Creative Dir", "Content", "Copywriter", "Social Media", "Compliance QA"}
        hair_cols = [(30, 41, 59), (146, 64, 14), (217, 119, 6), (69, 26, 3), (51, 65, 85), (180, 83, 9)]
        tie_cols = [(252, 165, 165), (147, 197, 253), (134, 239, 172), (253, 224, 71), (196, 181, 253)]
        sorted_roles = sorted(enumerate(roles_3d), key=lambda item: proj(item[1][1], 0, item[1][2])[2], reverse=True)
        for orig_i, (rname, rx, rz, col) in sorted_roles:
            # 3D Oak Desk + Glowing Monitor
            draw_box3d(rx, 0.65, rz, 1.9, 0.1, 0.95, (214, 176, 136), (176, 137, 104), (140, 98, 57))
            draw_box3d(rx, 0.78, rz - 0.2, 1.0, 0.5, 0.08, (56, 189, 248), (30, 58, 138), (125, 211, 252))
            # 3D Sculpted Corporate Suit + White Collar + Tie + Arms
            dark_suit = (max(0, col[0] - 28), max(0, col[1] - 28), max(0, col[2] - 28))
            draw_box3d(rx, 0.05, rz + 0.65, 0.68, 0.85, 0.44, col, dark_suit, (248, 250, 252))
            draw_box3d(rx, 0.88, rz + 0.65, 0.36, 0.10, 0.30, (248, 250, 252), (226, 232, 240))
            tie_c = tie_cols[orig_i % len(tie_cols)]
            tx, ty, _ = proj(rx, 0.62, rz + 0.88)
            draw.polygon([(tx - 3, ty - 7), (tx + 3, ty - 7), (tx, ty + 8)], fill=tie_c)
            # Head, Ears, Eyes & Sculpted Hair
            hx, hy, _ = proj(rx, 1.24, rz + 0.65)
            hcol = hair_cols[orig_i % len(hair_cols)]
            if rname in female_roles:
                draw.ellipse([hx - 11, hy - 10, hx + 11, hy + 13], fill=hcol)
            draw.ellipse([hx - 12, hy - 3, hx - 7, hy + 3], fill=(253, 224, 198))
            draw.ellipse([hx + 7, hy - 3, hx + 12, hy + 3], fill=(253, 224, 198))
            draw.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=(253, 224, 198), outline=(30, 41, 59))
            draw.chord([hx - 10, hy - 12, hx + 10, hy + 2], start=180, end=360, fill=hcol)
            draw.ellipse([hx - 4, hy - 2, hx - 2, hy + 1], fill=(15, 23, 42))
            draw.ellipse([hx + 2, hy - 2, hx + 4, hy + 1], fill=(15, 23, 42))
            # Floating 3D Nameplate Pill (full text, no truncation)
            lx, ly, _ = proj(rx, 1.72, rz + 0.65)
            pw = max(78, len(rname) * 7 + 26)
            draw.rounded_rectangle([lx - pw // 2, ly - 18, lx + pw // 2, ly], radius=9, fill=(15, 23, 42), outline=(56, 189, 248), width=1)
            draw.ellipse([lx - pw // 2 + 6, ly - 12, lx - pw // 2 + 13, ly - 5], fill=(34, 197, 94))
            draw.text((lx - pw // 2 + 17, ly - 16), rname, font=F_XS, fill=(248, 250, 252))

        # Slide-over Employee Drawer appearing at lt > 2.2s
        if lt > 2.2:
            dp = ease_out((lt - 2.2) / 0.6)
            dx = int(x2 - 330 * dp)
            if dx < x2 - 60:
                draw.rounded_rectangle([dx, y1 + 10, x2 - 10, y2 - 10], radius=10, fill=(15, 23, 42), outline=(56, 189, 248), width=2)
            if dp > 0.65:
                draw.text((dx + 18, y1 + 26), "Market Intel Analyst", font=F_SM, fill=(248, 250, 252))
                draw_neon_tab(draw, dx + 18, y1 + 60, 130, 30, "Direct Chat", active=True)
                draw_neon_tab(draw, dx + 158, y1 + 60, 130, 30, "Assign Task", active=False)
                draw.rounded_rectangle([dx + 18, y1 + 110, x2 - 28, y1 + 185], radius=8, fill=(29, 78, 216))
                draw.text((dx + 28, y1 + 124), "Analyze target region demand", font=F_XS, fill=(255, 255, 255))
                draw.text((dx + 28, y1 + 144), "& regulatory entry path.", font=F_XS, fill=(255, 255, 255))
                draw.rounded_rectangle([dx + 18, y1 + 200, x2 - 28, y1 + 310], radius=8, fill=(22, 34, 56), outline=(51, 65, 85), width=1)
                draw.text((dx + 28, y1 + 214), "Report ready with citations,", font=F_XS, fill=(125, 211, 252))
                draw.text((dx + 28, y1 + 236), "confidence score & limitations.", font=F_XS, fill=(125, 211, 252))
        draw_cursor(draw, cx - 200 + int(lt * 70), cy - 10)

    # SCENE 3 (8.5 - 12.5s): Virtual Conference Room (Meetings)
    elif t < 12.5:
        lt = t - 8.5
        x1, y1, x2, y2 = draw_app_shell(draw, "Meetings", "AI Conference Room")
        draw.rounded_rectangle([x1, y1, x2, y1 + 125], radius=10, fill=(22, 34, 56), outline=(51, 65, 85), width=1)
        draw.text((x1 + 20, y1 + 18), "Virtual Conference Room — Strategic Planning", font=F_MD, fill=(248, 250, 252))
        draw.text((x1 + 20, y1 + 50), "Participants: CMO  •  Market Intel  •  Creative Dir  •  Compliance QA", font=F_XS, fill=(148, 163, 184))
        draw_neon_tab(draw, x1 + 20, y1 + 78, 230, 34, "Session Completed", active=True)

        msgs = [
            ("Market Intel", "Identified high-growth underserved regions and channel gaps.", (13, 148, 136)),
            ("Creative Dir", "Prepared modular campaign brief & brand-consistent visuals.", (124, 58, 237)),
            ("Compliance QA", "Verified citations & gated external publishing for CEO sign-off.", (185, 28, 28)),
            ("CMO", "Consolidated 90-day roadmap & queued 4 items in Approval Center.", (29, 78, 216)),
        ]
        for i, (who, txt, col) in enumerate(msgs):
            if lt > i * 0.65:
                my = y1 + 145 + i * 108
                draw.rounded_rectangle([x1, my, x2, my + 90], radius=10, fill=(15, 23, 42), outline=(56, 189, 248) if i == 3 else (51, 65, 85), width=2 if i == 3 else 1)
                draw.rounded_rectangle([x1 + 16, my + 16, x1 + 146, my + 42], radius=6, fill=col)
                draw_centered(draw, my + 21, who, F_XS, (255, 255, 255), x1 + 16, 130)
                draw.text((x1 + 165, my + 22), txt, font=F_MD, fill=(248, 250, 252))

    # SCENE 4 (12.5 - 16.5s): Approval Center & AI Discussion
    elif t < 16.5:
        lt = t - 12.5
        x1, y1, x2, y2 = draw_app_shell(draw, "Approval Center", "Human-in-the-Loop Gate")
        draw.rounded_rectangle([x1, y1, x2, y2 - 20], radius=12, fill=(15, 23, 42), outline=(56, 189, 248), width=2)
        draw.text((x1 + 24, y1 + 22), "Proposed Action: Pilot B2B Campaign & External Post", font=F_LG, fill=(248, 250, 252))
        draw_neon_tab(draw, x1 + 24, y1 + 68, 210, 32, "REGULATORY REVIEW", active=False)
        draw_neon_tab(draw, x1 + 248, y1 + 68, 140, 32, "PENDING", active=True)

        # CEO & AI Discussion
        draw.rounded_rectangle([x1 + 24, y1 + 120, x2 - 24, y1 + 370], radius=10, fill=(22, 34, 56), outline=(51, 65, 85), width=1)
        draw.text((x1 + 42, y1 + 135), "CEO & AI Discussion Thread", font=F_SM, fill=(56, 189, 248))
        draw.rounded_rectangle([x1 + 42, y1 + 170, x2 - 180, y1 + 225], radius=8, fill=(29, 78, 216))
        draw.text((x1 + 58, y1 + 188), "CEO: Provide lower-budget alternatives before launch.", font=F_MD, fill=(255, 255, 255))
        if lt > 0.9:
            draw.rounded_rectangle([x1 + 120, y1 + 242, x2 - 42, y1 + 345], radius=8, fill=(15, 23, 42), outline=(56, 189, 248), width=1)
            draw.text((x1 + 138, y1 + 258), "AI Specialist: 3 tiers ready — Lean Organic ($0-$500/mo),", font=F_MD, fill=(125, 211, 252))
            draw.text((x1 + 138, y1 + 292), "Micro-Pilot ($1,000/mo), or Standard Pilot ($2,500/mo).", font=F_MD, fill=(125, 211, 252))

        approved = lt > 2.5
        draw_neon_tab(draw, x1 + 24, y1 + 400, 200, 44, "Approved & Applied" if approved else "Approve & Apply", active=approved)
        draw_neon_tab(draw, x1 + 240, y1 + 400, 120, 44, "Reject", active=False)
        draw_cursor(draw, x1 + 110, y1 + 420)

    # SCENE 5 (16.5 - 20.5s): Global Marketing, Finding New Customers & Solving Weak Markets
    elif t < 20.5:
        lt = t - 16.5
        x1, y1, x2, y2 = draw_app_shell(draw, "CEO Office", "Global Growth & Recovery")
        # Left: 3D Global Marketing Globe
        draw.rounded_rectangle([x1, y1, x1 + 430, y2 - 20], radius=12, fill=(11, 18, 32), outline=(56, 189, 248), width=2)
        draw.text((x1 + 20, y1 + 18), "Global Marketing Intelligence", font=F_MD, fill=(248, 250, 252))
        gcx, gcy, r = x1 + 215, y1 + 275, 135
        draw.ellipse([gcx - r, gcy - r, gcx + r, gcy + r], outline=(56, 189, 248), width=2, fill=(15, 23, 42))
        phase = lt * 1.1
        for offset in (-0.6, -0.2, 0.2, 0.6):
            rx = max(6, int(abs(math.cos(phase + offset)) * r))
            draw.ellipse([gcx - rx, gcy - r, gcx + rx, gcy + r], outline=(30, 64, 175), width=2)
        for lat in (-60, 0, 60):
            ry = int(math.sqrt(max(0, r * r - lat * lat)))
            draw.line([(gcx - ry, gcy + lat), (gcx + ry, gcy + lat)], fill=(30, 64, 175), width=2)
        # Market tier markers (privacy-safe)
        markers = [(-45, -35, (59, 130, 246), "Stronghold"), (35, -20, (20, 184, 166), "Growth"), (-15, 45, (239, 68, 68), "Weak Market"), (55, 40, (168, 85, 247), "New Market")]
        for mx, my, mcol, mtxt in markers:
            draw.ellipse([gcx + mx - 8, gcy + my - 8, gcx + mx + 8, gcy + my + 8], fill=mcol, outline=(255, 255, 255), width=2)
            draw.text((gcx + mx + 12, gcy + my - 7), mtxt, font=F_XS, fill=(226, 232, 240))

        # Right Top: Finding New Customers
        rx1 = x1 + 450
        draw.rounded_rectangle([rx1, y1, x2, y1 + 275], radius=12, fill=(22, 34, 56), outline=(56, 189, 248) if lt > 0.4 else (51, 65, 85), width=2)
        draw.text((rx1 + 20, y1 + 18), "Finding New Customers (Lead Gen & Expansion)", font=F_MD, fill=(56, 189, 248))
        cust_pts = [
            "AI ICP Prospect Discovery & Decision-Maker Mapping",
            "Fit + Intent Lead Scoring & MQL-to-SQL Routing",
            "Regional Distributor Qualification & Outreach Drafts",
        ]
        for ci, cp in enumerate(cust_pts):
            draw.rounded_rectangle([rx1 + 20, y1 + 65 + ci * 64, x2 - 20, y1 + 115 + ci * 64], radius=8, fill=(15, 23, 42), outline=(51, 65, 85), width=1)
            draw.text((rx1 + 34, y1 + 80 + ci * 64), cp, font=F_XS, fill=(248, 250, 252))

        # Right Bottom: Solving Weak Markets
        ry1 = y1 + 295
        draw.rounded_rectangle([rx1, ry1, x2, y2 - 20], radius=12, fill=(22, 34, 56), outline=(239, 68, 68) if lt > 1.1 else (51, 65, 85), width=2)
        draw.text((rx1 + 20, ry1 + 18), "Solving Weak Markets (Recovery Playbook)", font=F_MD, fill=(252, 165, 165))
        weak_pts = [
            "Diagnose Low-Penetration & Stalled Regions",
            "Consumable-to-Hardware Upsell & Bundle Offers",
            "Localized Compliance + Targeted B2B ABM Pilots",
        ]
        for wi, wp in enumerate(weak_pts):
            draw.rounded_rectangle([rx1 + 20, ry1 + 65 + wi * 64, x2 - 20, ry1 + 115 + wi * 64], radius=8, fill=(15, 23, 42), outline=(51, 65, 85), width=1)
            draw.text((rx1 + 34, ry1 + 80 + wi * 64), wp, font=F_XS, fill=(248, 250, 252))

    # SCENE 6 (20.5 - 24.5s): Knowledge Base & 11+ Official Integrations
    elif t < 24.5:
        lt = t - 20.5
        x1, y1, x2, y2 = draw_app_shell(draw, "Knowledge Base", "Isolated & Connected")
        col_w = (x2 - x1 - 36) // 3
        cards = [
            ("Isolated Knowledge Base", ["Product Documentation", "Pricing & Margin Policy", "Brand Voice Rules", "Regulatory Compliance", "Zero Cross-Company Leak"]),
            ("11+ Official Integrations", ["LinkedIn Marketing API", "Meta Graph & Canva", "GA4 & Search Console", "Google Ads & Apollo.io", "Gmail, Drive, Supabase, n8n"]),
            ("Enterprise Governance", ["Role-Based Access Control", "Scientific & MDR Gates", "API Cost & Token Monitor", "Immutable Audit Logs", "CEO Final Authority"]),
        ]
        for ci, (ctitle, bullets) in enumerate(cards):
            cx1 = x1 + ci * (col_w + 18)
            draw.rounded_rectangle([cx1, y1, cx1 + col_w, y2 - 20], radius=12, fill=(22, 34, 56), outline=(56, 189, 248) if lt > ci * 0.6 else (51, 65, 85), width=2)
            draw.text((cx1 + 18, y1 + 22), ctitle, font=F_MD, fill=(56, 189, 248))
            for bi, b in enumerate(bullets):
                by = y1 + 80 + bi * 74
                draw.rounded_rectangle([cx1 + 16, by, cx1 + col_w - 16, by + 54], radius=8, fill=(15, 23, 42), outline=(51, 65, 85), width=1)
                draw.text((cx1 + 28, by + 16), b, font=F_XS, fill=(248, 250, 252))

    # SCENE 7 (24.5 - 28.0s): Final CTA
    else:
        lt = t - 24.5
        gcx, gcy, r = W // 2, 230, 105
        draw.ellipse([gcx - r, gcy - r, gcx + r, gcy + r], outline=(56, 189, 248), width=3, fill=(15, 23, 42))
        phase = lt * 1.5
        for offset in (-0.6, -0.2, 0.2, 0.6):
            rx = max(6, int(abs(math.cos(phase + offset)) * r))
            draw.ellipse([gcx - rx, gcy - r, gcx + rx, gcy + r], outline=(30, 64, 175), width=2)
        draw_centered(draw, 365, "MARKETING HQ", F_XL, (248, 250, 252))
        draw_centered(draw, 432, "3D Virtual AI Marketing Office", F_LG, (56, 189, 248))
        draw_centered(draw, 485, "15 AI Employees • Virtual Meetings • Approval Center • Full Governance", F_MD, (148, 163, 184))
        draw_neon_tab(draw, W // 2 - 180, 540, 360, 46, "Enterprise Control • Privacy First", active=True)
        draw_centered(draw, 615, "Conceived & Directed by Sireen Khemesh", F_MD, (226, 232, 240))

    return np.array(img)


if __name__ == "__main__":
    clip = VideoClip(make_frame, duration=DURATION)
    clip.write_videofile(str(OUT_PATH), fps=FPS, codec="libx264", audio=False, logger=None)
    print(f"Created {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")
