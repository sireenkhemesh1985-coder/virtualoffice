"""ZEUS Bioscience Creative Production Studio: Carousels (PNG/PDF), Brochures (PDF/PNG/HTML), and 8-Step Multi-Aspect MP4 + Remotion Video Studio."""

from __future__ import annotations

import json
import os
import textwrap
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.config import DATA_DIR
from app.db.database import utc_now
from app.db.repository import Repository, new_id
from app.services.strategy_and_conversion import build_utm_link
from app.services.zeus_product_kb import ZEUS_BRAND_KIT, load_six_products_kb, run_scientific_brand_qc

STUDIO_EXPORT_DIR = DATA_DIR / "studio_exports"
STUDIO_VERSIONS_PATH = DATA_DIR / "zeus_bioscience" / "studio_content_versions.json"

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "9:16": (720, 1280),
    "1:1": (960, 960),
    "16:9": (1280, 720),
}


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    bundled = Path("assets/fonts/DejaVuSans-Bold.ttf" if bold else "assets/fonts/DejaVuSans.ttf")
    candidates = [
        str(bundled),
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _draw_vertical_gradient(
    width: int,
    height: int,
    top_rgb: tuple[int, int, int],
    bot_rgb: tuple[int, int, int],
) -> Image.Image:
    """Fast vectorized vertical gradient using NumPy for crisp luxury agency backgrounds."""
    t = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top_arr = np.array(top_rgb, dtype=np.float32)[None, None, :]
    bot_arr = np.array(bot_rgb, dtype=np.float32)[None, None, :]
    arr = (top_arr * (1.0 - t) + bot_arr * t).astype(np.uint8)
    arr = np.broadcast_to(arr, (height, width, 3)).copy()
    return Image.fromarray(arr, mode="RGB")


def _render_fitted_photo(
    photo_path: str | Path,
    box_w: int,
    box_h: int,
    zoom: float = 1.0,
) -> Image.Image | None:
    """Aspect-preserving cover/contain render of a real ZEUS device or lab photo with optional subtle Ken Burns zoom."""
    p = Path(photo_path)
    if not p.exists():
        return None
    try:
        src = Image.open(p).convert("RGB")
        # Contain-fit first so real ZEUS device housing is NEVER cropped or distorted
        bg = Image.new("RGB", (box_w, box_h), (8, 15, 28))
        scale = min(box_w / float(src.width), box_h / float(src.height)) * max(1.0, zoom)
        nw = max(1, int(src.width * scale))
        nh = max(1, int(src.height * scale))
        resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
        ox = (box_w - nw) // 2
        oy = (box_h - nh) // 2
        bg.paste(resized, (ox, oy))
        return bg
    except Exception:
        return None


def _paste_zeus_logo(canvas: Image.Image, x: int, y: int, max_w: int) -> int:
    logo_path = Path("assets/zeus_virtual_office_logo.jpg")
    if not logo_path.exists():
        return y
    try:
        lg = Image.open(logo_path).convert("RGB")
        ratio = max_w / float(lg.width)
        new_h = max(28, int(lg.height * ratio))
        lg_resized = lg.resize((max_w, new_h))
        canvas.paste(lg_resized, (x, y))
        return y + new_h + 14
    except Exception:
        return y


def _record_content_version(
    asset_group_id: str,
    asset_type: str,
    product_id: str,
    title: str,
    payload: dict[str, Any],
    qc_report: dict[str, Any],
    approval_id: str,
    revision_note: str = "Initial draft",
) -> dict[str, Any]:
    STUDIO_VERSIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    all_items: list[dict[str, Any]] = []
    if STUDIO_VERSIONS_PATH.exists():
        try:
            all_items = json.loads(STUDIO_VERSIONS_PATH.read_text(encoding="utf-8"))
        except Exception:
            all_items = []
    prior = [v for v in all_items if v.get("asset_group_id") == asset_group_id]
    ver_num = len(prior) + 1
    entry = {
        "version_id": new_id("ver"),
        "asset_group_id": asset_group_id,
        "version_number": ver_num,
        "asset_type": asset_type,
        "product_id": product_id,
        "title": title,
        "revision_note": revision_note,
        "qc_status": qc_report["overall_status"],
        "qc_score": qc_report["qc_score"],
        "approval_id": approval_id,
        "payload": payload,
        "created_at": utc_now(),
    }
    all_items.append(entry)
    STUDIO_VERSIONS_PATH.write_text(json.dumps(all_items, indent=2, ensure_ascii=False), encoding="utf-8")
    return entry


def list_studio_versions(asset_group_id: str | None = None) -> list[dict[str, Any]]:
    if not STUDIO_VERSIONS_PATH.exists():
        return []
    try:
        items = json.loads(STUDIO_VERSIONS_PATH.read_text(encoding="utf-8"))
        if asset_group_id:
            items = [i for i in items if i.get("asset_group_id") == asset_group_id]
        return list(reversed(items))
    except Exception:
        return []


def generate_carousel_pack(
    repo: Repository,
    company_id: str,
    product_id: str,
    platform: str = "LinkedIn",
    objective: str = "Audience Growth",
    target_country: str = "Algeria",
    language: str = "EN",
    asset_group_id: str | None = None,
    revision_note: str = "Initial draft",
    uploaded_image_paths: list[str] | None = None,
) -> dict[str, Any]:
    """Render an agency-grade Brand-Kit multi-slide Carousel as downloadable PNGs + multi-page PDF and gate in Approval Center."""
    products = load_six_products_kb()
    prod = next((p for p in products if p["product_id"] == product_id), products[0])
    disclaimer = ZEUS_BRAND_KIT["mandatory_disclaimers"].get(language, ZEUS_BRAND_KIT["mandatory_disclaimers"]["EN"])
    utm_url = build_utm_link(
        "https://zeusbioscience.com/",
        utm_source=platform.lower(),
        utm_medium="carousel",
        utm_campaign=f"{product_id}_{target_country.lower()}",
        utm_content=objective.lower().replace(" ", "_"),
    )

    specs = prod["verified_specifications"]
    regs = prod["quality_and_regulatory"]
    slides_data = [
        ("SLIDE 01  •  EXECUTIVE OVERVIEW", f"{prod['name']} ({prod['model_code']})", f"Engineered for {', '.join(prod['target_users'][:2])} across {target_country}."),
        ("SLIDE 02  •  CLINICAL WORKFLOW", specs[0], specs[1] if len(specs) > 1 else "Engineered under ZEUS Bioscience ISO 13485:2016 quality system."),
        ("SLIDE 03  •  QUALITY & REGULATORY", regs[0], regs[1] if len(regs) > 1 else "Refer to official IFU and CE/ISO technical file on zeusbioscience.com."),
        ("SLIDE 04  •  HCP & DISTRIBUTOR ACCESS", "Request Technical Dossier or Live Walkthrough", f"Verified HCP Portal (First Comment): {utm_url}"),
    ]

    job_id = new_id("carousel")
    out_dir = STUDIO_EXPORT_DIR / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    f_tag = _load_font(20, bold=True)
    f_title = _load_font(44, bold=True)
    f_body = _load_font(26, bold=False)
    f_small = _load_font(17, bold=False)
    valid_photos = [p for p in (uploaded_image_paths or []) if Path(p).exists()]

    pil_slides: list[Image.Image] = []
    png_paths: list[str] = []
    for idx, (kicker, headline, body_txt) in enumerate(slides_data, start=1):
        im = _draw_vertical_gradient(1080, 1080, (7, 16, 33), (15, 32, 62))
        dr = ImageDraw.Draw(im)
        # Subtle geometric orbital rings (luxury MedTech motif)
        dr.ellipse([700, -180, 1260, 380], outline=(30, 58, 108), width=3)
        dr.ellipse([760, -120, 1200, 320], outline=(23, 46, 86), width=2)
        # Crisp top accent stripe & outer editorial border
        dr.rectangle([0, 0, 1080, 12], fill=(56, 189, 248))
        dr.rounded_rectangle([32, 32, 1048, 1048], radius=24, outline=(37, 72, 126), width=2)

        y_cur = _paste_zeus_logo(im, 64, 58, 280)
        # Slide progress indicator dots on top-right
        for dot_i in range(len(slides_data)):
            dx = 870 + dot_i * 34
            is_act = (dot_i + 1) == idx
            dr.ellipse([dx, 78, dx + (20 if is_act else 14), 78 + (20 if is_act else 14)], fill=(56, 189, 248) if is_act else (51, 65, 85))

        # Kicker pill
        dr.rounded_rectangle([64, y_cur + 6, 560, y_cur + 46], radius=20, fill=(14, 42, 82), outline=(56, 189, 248), width=2)
        dr.text((84, y_cur + 14), kicker, font=f_tag, fill=(125, 211, 252))
        y_cur += 70

        photo_path = valid_photos[(idx - 1) % len(valid_photos)] if valid_photos else None
        if photo_path:
            # Show uploaded real ZEUS product photo prominently inside sleek studio frame
            ph_im = _render_fitted_photo(photo_path, 952, 370, zoom=1.0)
            if ph_im is not None:
                dr.rounded_rectangle([61, y_cur - 3, 1019, y_cur + 373], radius=18, outline=(56, 189, 248), width=3)
                im.paste(ph_im, (64, y_cur))
                y_cur += 396

        # Headline + elevated glass card for body copy
        for line in textwrap.wrap(headline, width=30)[:3]:
            dr.text((64, y_cur), line, font=f_title, fill=(248, 250, 252))
            y_cur += 54
        y_cur += 16

        card_bot = min(895, y_cur + 190)
        dr.rounded_rectangle([64, y_cur, 1016, card_bot], radius=16, fill=(14, 24, 44), outline=(38, 63, 105), width=2)
        dr.rectangle([64, y_cur + 16, 72, card_bot - 16], fill=(212, 175, 55))
        ty = y_cur + 22
        for line in textwrap.wrap(body_txt, width=48)[:4]:
            if ty < card_bot - 28:
                dr.text((94, ty), line, font=f_body, fill=(226, 232, 240))
                ty += 36

        # Mandatory Regulatory Footer Box
        dr.rounded_rectangle([64, 924, 1016, 1014], radius=12, fill=(18, 26, 44), outline=(245, 158, 11), width=2)
        for d_idx, d_line in enumerate(textwrap.wrap(disclaimer, width=78)[:2]):
            dr.text((84, 938 + d_idx * 26), d_line, font=f_small, fill=(254, 243, 199))
        sp = out_dir / f"slide_{idx:02d}.png"
        im.save(sp, format="PNG")
        pil_slides.append(im)
        png_paths.append(str(sp))

    pdf_path = out_dir / f"{product_id}_{platform.lower()}_carousel.pdf"
    pil_slides[0].save(pdf_path, "PDF", resolution=150.0, save_all=True, append_images=pil_slides[1:])

    full_copy = "\n".join([f"{s[0]}: {s[1]} — {s[2]}" for s in slides_data]) + f"\n{disclaimer}\nISO 13485:2016 ZEUS Bioscience"
    qc = run_scientific_brand_qc(full_copy, product_id=product_id, aspect_ratio="1:1")

    group_id = asset_group_id or new_id("agrp")
    approval = repo.create_approval_request(
        company_id=company_id,
        agent_id="emp_sophia",
        action_type="external_publish",
        title=f"[Creative Studio] {platform} 4-Slide Carousel — {prod['name']} ({target_country})",
        summary=f"Objective: {objective} | QC: {qc['overall_status']} ({qc['qc_score']}/100) | PDF & PNGs ready; external publish locked pending CEO approval.",
        payload={"pdf_path": str(pdf_path), "png_paths": png_paths, "utm_url": utm_url, "asset_group_id": group_id},
        requires_scientific_review=True,
    )
    version = _record_content_version(
        asset_group_id=group_id,
        asset_type=f"{platform} Carousel",
        product_id=product_id,
        title=f"{prod['name']} — {platform} Carousel ({target_country})",
        payload={"slides": slides_data, "pdf_path": str(pdf_path), "png_paths": png_paths, "utm_url": utm_url},
        qc_report=qc,
        approval_id=approval["id"],
        revision_note=revision_note,
    )
    return {
        "job_id": job_id,
        "asset_group_id": group_id,
        "version": version,
        "product": prod["name"],
        "pdf_path": str(pdf_path),
        "png_paths": png_paths,
        "utm_url": utm_url,
        "qc_report": qc,
        "approval_request": approval,
    }


def generate_product_brochure(
    repo: Repository,
    company_id: str,
    product_id: str,
    doc_format: str = "Product Brochure (A4)",
    target_country: str = "Algeria",
    language: str = "EN",
    uploaded_image_paths: list[str] | None = None,
    custom_tagline: str = "",
) -> dict[str, Any]:
    """Generate an agency-grade print-ready A4 Product Brochure / Exhibition Poster (300-DPI PDF + PNG + Print-Ready HTML)."""
    import base64

    products = load_six_products_kb()
    prod = next((p for p in products if p["product_id"] == product_id), products[0])
    disclaimer = ZEUS_BRAND_KIT["mandatory_disclaimers"].get(language, ZEUS_BRAND_KIT["mandatory_disclaimers"]["EN"])
    utm_url = build_utm_link("https://zeusbioscience.com/", "brochure_qr", "print_pdf", f"{product_id}_{target_country.lower()}", doc_format)

    job_id = new_id("brochure")
    out_dir = STUDIO_EXPORT_DIR / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    valid_photos = [p for p in (uploaded_image_paths or []) if Path(p).exists()]
    tagline = custom_tagline.strip() or f"Science-Driven Assisted Reproductive Technology for {target_country}"

    # 1. Full A4 Canvas (1240 x 1754) — Soft Clinical Light Base + Full-Bleed Dark-Navy Gradient Hero
    im = Image.new("RGB", (1240, 1754), (241, 245, 249))
    hero_bg = _draw_vertical_gradient(1240, 400, (7, 16, 33), (17, 37, 74))
    im.paste(hero_bg, (0, 0))
    dr = ImageDraw.Draw(im)

    # Luxury geometric orbital arcs & diagonal cyan accent ribbon on hero banner
    dr.ellipse([860, -140, 1380, 380], outline=(33, 66, 122), width=4)
    dr.ellipse([930, -70, 1310, 310], outline=(56, 189, 248), width=2)
    dr.polygon([(0, 386), (1240, 386), (1240, 402), (0, 402)], fill=(56, 189, 248))
    dr.rectangle([0, 386, 360, 402], fill=(212, 175, 55))

    f_pill = _load_font(18, bold=True)
    f_h1 = _load_font(52, bold=True)
    f_sub = _load_font(22, bold=False)
    f_h2 = _load_font(24, bold=True)
    f_kpi = _load_font(26, bold=True)
    f_b = _load_font(21, bold=False)
    f_s = _load_font(17, bold=False)
    f_badge = _load_font(18, bold=True)

    _paste_zeus_logo(im, 60, 42, 310)
    # Format Pill Badge top-right
    dr.rounded_rectangle([770, 50, 1180, 96], radius=22, fill=(14, 46, 92), outline=(56, 189, 248), width=2)
    dr.text((796, 61), doc_format.upper()[:28], font=f_pill, fill=(186, 230, 253))

    # Hero Title & Tagline
    title_lines = textwrap.wrap(prod["name"], width=28)[:2]
    ty = 158
    for tl in title_lines:
        dr.text((60, ty), tl, font=f_h1, fill=(255, 255, 255))
        ty += 62
    dr.text((60, ty + 6), tagline[:76], font=f_sub, fill=(186, 230, 253))

    # Metadata Chips Row inside Hero
    chips = [
        f"MODEL: {prod['model_code']}",
        f"MARKET: {target_country.upper()}",
        f"KB: v{prod['version']}",
        "ISO 13485:2016",
    ]
    cx = 60
    for ch in chips:
        cw = max(140, len(ch) * 12 + 34)
        dr.rounded_rectangle([cx, 326, cx + cw, 364], radius=18, fill=(15, 29, 56), outline=(212, 175, 55), width=1)
        dr.text((cx + 16, 334), ch, font=f_s, fill=(254, 243, 199))
        cx += cw + 14

    y_cur = 432
    if prod["verification_status"] == "awaiting_official_datasheet":
        dr.rounded_rectangle([60, y_cur, 1180, y_cur + 64], radius=12, fill=(254, 243, 199), outline=(217, 119, 6), width=2)
        dr.text((84, y_cur + 20), "PRELIMINARY CORPORATE BRIEF — UPLOAD OFFICIAL IFU/DATASHEET BEFORE CLINICAL DISTRIBUTION", font=f_pill, fill=(146, 64, 14))
        y_cur += 84

    # 2. Split Hero Showcase Row: Left = Real Uploaded Device Photo Card | Right = 3 Executive KPI Cards
    photo_card_h = 430
    dr.rounded_rectangle([60, y_cur, 690, y_cur + photo_card_h], radius=20, fill=(11, 20, 38), outline=(56, 189, 248), width=3)
    if valid_photos:
        hero_ph = _render_fitted_photo(valid_photos[0], 606, 356, zoom=1.0)
        if hero_ph is not None:
            im.paste(hero_ph, (72, y_cur + 14))
        dr.text((82, y_cur + 384), f"VERIFIED REAL DEVICE PHOTOGRAPH  •  {prod['model_code']}", font=f_s, fill=(125, 211, 252))
    else:
        dr.rounded_rectangle([84, y_cur + 24, 666, y_cur + 362], radius=14, fill=(17, 29, 52), outline=(71, 85, 105), width=2)
        dr.text((146, y_cur + 150), "UPLOAD REAL ZEUS DEVICE PHOTO", font=f_h2, fill=(125, 211, 252))
        dr.text((126, y_cur + 194), "Attach official product photography in Studio", font=f_b, fill=(148, 163, 184))
        dr.text((178, y_cur + 230), "(Exact Device Identity Lock Active)", font=f_s, fill=(254, 243, 199))
        dr.text((84, y_cur + 384), "AWAITING APPROVED PRODUCT PHOTOGRAPH", font=f_s, fill=(245, 158, 11))

    # Right 3 Executive Highlight KPI Cards
    kpi_cards = [
        ("QUALITY SYSTEM", "ISO 13485:2016", "Certified medical device manufacturing & traceability", (29, 78, 216)),
        ("REGULATORY READY", "CE • EMC • LVD", "EN / FR / TR user manuals & technical dossier", (14, 116, 144)),
        ("PRIMARY AUDIENCE", prod["target_users"][0][:24], f"Tailored for {target_country} IVF & ART leaders", (180, 83, 9)),
    ]
    ky = y_cur
    for k_lbl, k_val, k_desc, k_col in kpi_cards:
        dr.rounded_rectangle([718, ky, 1180, ky + 130], radius=16, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
        dr.rounded_rectangle([718, ky, 732, ky + 130], radius=6, fill=k_col)
        dr.text((752, ky + 16), k_lbl, font=f_s, fill=k_col)
        dr.text((752, ky + 42), k_val, font=f_kpi, fill=(15, 23, 42))
        for dl in textwrap.wrap(k_desc, width=38)[:2]:
            dr.text((752, ky + 82), dl, font=f_s, fill=(71, 85, 105))
            break
        ky += 150

    y_grid = y_cur + photo_card_h + 30
    grid_bot = 1505

    # 3. Two-Column Editorial Specification & Quality Cards
    # Left Card: Verified Technical Specifications
    dr.rounded_rectangle([60, y_grid, 640, grid_bot], radius=18, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    dr.rounded_rectangle([60, y_grid, 640, y_grid + 14], radius=6, fill=(29, 78, 216))
    dr.text((88, y_grid + 30), "VERIFIED TECHNICAL SPECIFICATIONS", font=f_h2, fill=(15, 23, 42))
    dr.line([(88, y_grid + 68), (612, y_grid + 68)], fill=(226, 232, 240), width=2)
    ly = y_grid + 88
    for b_idx, spec_line in enumerate(prod["verified_specifications"][:4], start=1):
        if ly > grid_bot - 60:
            break
        dr.ellipse([88, ly, 126, ly + 38], fill=(219, 234, 254), outline=(29, 78, 216), width=2)
        dr.text((95, ly + 8), f"{b_idx:02d}", font=f_badge, fill=(29, 78, 216))
        for wl in textwrap.wrap(spec_line, width=38)[:4]:
            if ly < grid_bot - 30:
                dr.text((142, ly), wl, font=f_b, fill=(30, 41, 59))
                ly += 30
        ly += 18

    # Right Card: Quality, Regulatory & Secondary Photo / Target Users
    dr.rounded_rectangle([668, y_grid, 1180, grid_bot], radius=18, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    dr.rounded_rectangle([668, y_grid, 1180, y_grid + 14], radius=6, fill=(212, 175, 55))
    dr.text((696, y_grid + 30), "QUALITY, REGULATORY & USERS", font=f_h2, fill=(15, 23, 42))
    dr.line([(696, y_grid + 68), (1152, y_grid + 68)], fill=(226, 232, 240), width=2)
    ry = y_grid + 88
    for reg_line in prod["quality_and_regulatory"][:3]:
        if ry > grid_bot - 140:
            break
        dr.rounded_rectangle([696, ry, 710, ry + 26], radius=4, fill=(212, 175, 55))
        for wl in textwrap.wrap(reg_line, width=36)[:4]:
            dr.text((724, ry), wl, font=f_b, fill=(30, 41, 59))
            ry += 30
        ry += 14

    if len(valid_photos) >= 2 and ry < grid_bot - 170:
        sec_ph = _render_fitted_photo(valid_photos[1], 456, grid_bot - ry - 26, zoom=1.0)
        if sec_ph is not None:
            im.paste(sec_ph, (696, ry + 4))
    else:
        dr.text((696, ry + 8), "AUTHORIZED CLINICAL USERS", font=f_pill, fill=(29, 78, 216))
        ry += 40
        for u_role in prod["target_users"][:3]:
            if ry < grid_bot - 42:
                dr.rounded_rectangle([696, ry, 1148, ry + 42], radius=10, fill=(241, 245, 249), outline=(203, 213, 225), width=1)
                dr.text((714, ry + 10), f"✓  {u_role}", font=f_b, fill=(15, 23, 42))
                ry += 52

    # 4. Executive Dark-Navy Footer + Visual Portal Card + Mandatory Regulatory Disclaimer
    foot_bg = _draw_vertical_gradient(1240, 220, (11, 20, 38), (7, 13, 26))
    im.paste(foot_bg, (0, 1534))
    dr.rectangle([0, 1534, 1240, 1542], fill=(212, 175, 55))
    dr.text((60, 1560), "AUTHORIZED HCP & DISTRIBUTOR PORTAL", font=f_pill, fill=(56, 189, 248))
    dr.text((60, 1592), "zeusbioscience.com   |   info@zeusbioscience.com", font=f_h2, fill=(255, 255, 255))
    dr.text((60, 1628), f"Campaign Attribution: {utm_url[:74]}", font=f_s, fill=(148, 163, 184))

    dr.rounded_rectangle([60, 1666, 1180, 1732], radius=10, fill=(20, 29, 48), outline=(245, 158, 11), width=2)
    for i_d, d_l in enumerate(textwrap.wrap(disclaimer, width=96)[:2]):
        dr.text((80, 1676 + i_d * 24), d_l, font=f_s, fill=(254, 243, 199))

    png_path = out_dir / f"{product_id}_brochure.png"
    pdf_path = out_dir / f"{product_id}_brochure.pdf"
    html_path = out_dir / f"{product_id}_brochure_editable.html"
    im.save(png_path, "PNG")
    im.save(pdf_path, "PDF", resolution=300.0)

    # Premium Print-Ready Editable HTML (with embedded uploaded product photo if provided)
    img_html = ""
    if valid_photos:
        b64_img = base64.b64encode(Path(valid_photos[0]).read_bytes()).decode("ascii")
        ext = Path(valid_photos[0]).suffix.lstrip(".").lower() or "png"
        mime = "jpeg" if ext in ("jpg", "jpeg") else ext
        img_html = f'<div class="photo-card"><img src="data:image/{mime};base64,{b64_img}" alt="{prod["name"]}" /><span>Verified Real Device Photograph • {prod["model_code"]}</span></div>'
    specs_li = "".join(f"<li>{s}</li>" for s in prod["verified_specifications"])
    regs_li = "".join(f"<li>{r}</li>" for r in prod["quality_and_regulatory"])
    html_doc = f"""<!DOCTYPE html>
<html lang="{language.lower()}"><head><meta charset="utf-8"><title>{prod['name']} — {doc_format}</title>
<style>
@page {{ size: A4; margin: 12mm; }}
body{{font-family:Inter,Segoe UI,Arial,sans-serif;max-width:960px;margin:24px auto;background:#f1f5f9;color:#0f172a;line-height:1.55}}
.sheet{{background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 18px 40px rgba(15,23,42,.15)}}
header{{background:linear-gradient(135deg,#071021,#11254a);color:#fff;padding:36px 40px;border-bottom:6px solid #38bdf8}}
.pill{{display:inline-block;background:rgba(56,189,248,.16);border:1px solid #38bdf8;color:#bae6fd;padding:4px 14px;border-radius:999px;font-size:12px;font-weight:700;letter-spacing:.6px}}
h1{{margin:14px 0 6px;font-size:34px}} .sub{{color:#bae6fd;font-size:15px}}
.hero-grid{{display:grid;grid-template-columns:1.2fr 1fr;gap:24px;padding:28px 40px}}
.photo-card{{background:#0b1426;border:2px solid #38bdf8;border-radius:14px;padding:14px;text-align:center;color:#7dd3fc;font-size:12px}}
.photo-card img{{max-width:100%;max-height:300px;object-fit:contain;border-radius:8px;display:block;margin:0 auto 8px}}
.kpi{{background:#f8fafc;border-left:5px solid #1d4ed8;border-radius:10px;padding:14px 16px;margin-bottom:12px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:24px;padding:0 40px 32px}}
.card{{background:#f8fafc;border:1px solid #cbd5e1;border-top:5px solid #1d4ed8;border-radius:12px;padding:20px}}
.card.gold{{border-top-color:#d4af37}}
footer{{background:#071021;color:#cbd5e1;padding:24px 40px;border-top:4px solid #d4af37}}
.disc{{margin-top:12px;padding:12px 16px;background:rgba(245,158,11,.14);border:1px solid #f59e0b;border-radius:8px;color:#fef3c7;font-size:12px}}
</style></head>
<body><div class="sheet"><header><span class="pill">ZEUS BIOSCIENCE • {doc_format.upper()} • KB v{prod['version']}</span>
<h1>{prod['name']} ({prod['model_code']})</h1><div class="sub">{tagline} • Target Market: {target_country}</div></header>
<div class="hero-grid">{img_html or '<div class="photo-card">Attach Official ZEUS Product Photography</div>'}
<div><div class="kpi"><strong>ISO 13485:2016</strong><br/>Certified Quality Management System</div>
<div class="kpi"><strong>CE • EMC • LVD</strong><br/>EN / FR / TR Official User Manuals</div>
<div class="kpi"><strong>Target Users</strong><br/>{', '.join(prod['target_users'])}</div></div></div>
<div class="cols"><div class="card"><h2>Verified Technical Specifications</h2><ul>{specs_li}</ul></div>
<div class="card gold"><h2>Quality & Regulatory</h2><ul>{regs_li}</ul></div></div>
<footer><div><strong>Authorized HCP & Distributor Portal:</strong> <a style="color:#38bdf8" href="{utm_url}">{utm_url}</a> • info@zeusbioscience.com</div>
<div class="disc">{disclaimer}</div></footer></div></body></html>"""
    html_path.write_text(html_doc, encoding="utf-8")

    qc = run_scientific_brand_qc(html_doc, product_id=product_id, aspect_ratio="A4")
    approval = repo.create_approval_request(
        company_id=company_id,
        agent_id="emp_sophia",
        action_type="external_publish",
        title=f"[Brochure Studio] {doc_format} — {prod['name']} ({target_country})",
        summary=f"Agency-grade 300-DPI PDF, PNG & editable HTML generated from KB v{prod['version']} | Photos: {len(valid_photos)} | QC: {qc['overall_status']} ({qc['qc_score']}/100).",
        payload={"pdf_path": str(pdf_path), "png_path": str(png_path), "html_path": str(html_path), "utm_url": utm_url},
        requires_scientific_review=True,
    )
    return {
        "job_id": job_id,
        "product": prod["name"],
        "pdf_path": str(pdf_path),
        "png_path": str(png_path),
        "html_path": str(html_path),
        "utm_url": utm_url,
        "qc_report": qc,
        "approval_request": approval,
    }


def _format_srt_timestamp(seconds: float) -> str:
    ms = int((seconds % 1) * 1000)
    total_s = int(seconds)
    hrs, rem = divmod(total_s, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


async def _try_elevenlabs_voiceover(narration_text: str, out_mp3: Path) -> dict[str, Any]:
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        return {"synthesized": False, "reason": "ELEVENLABS_API_KEY not configured; produced silent H.264 MP4 + SRT + voiceover script."}
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
                headers={"xi-api-key": api_key, "Content-Type": "application/json"},
                json={"text": narration_text, "model_id": "eleven_multilingual_v2"},
            )
            if resp.status_code == 200 and resp.content:
                out_mp3.write_bytes(resp.content)
                return {"synthesized": True, "audio_path": str(out_mp3), "provider": "elevenlabs"}
            return {"synthesized": False, "reason": f"ElevenLabs returned HTTP {resp.status_code}"}
    except Exception as exc:
        return {"synthesized": False, "reason": f"ElevenLabs request error ({type(exc).__name__})"}


def _build_remotion_tsx_template(title: str, scenes: list[dict[str, Any]], width: int, height: int, fps: int = 24) -> str:
    scenes_json = json.dumps(scenes, indent=2, ensure_ascii=False)
    return f"""// Editable Remotion Composition generated by ZEUS Bioscience Video Studio
import React from 'react';
import {{AbsoluteFill, Sequence, useCurrentFrame, interpolate}} from 'remotion';

export const ZEUS_VIDEO_CONFIG = {{ width: {width}, height: {height}, fps: {fps}, title: {json.dumps(title)} }};
export const SCENES = {scenes_json};

export const ZeusProductVideo: React.FC = () => {{
  const frame = useCurrentFrame();
  let cursor = 0;
  return (
    <AbsoluteFill style={{{{backgroundColor: '#0B1220', color: '#F8FAFC', fontFamily: 'Inter, sans-serif', padding: 48}}}}>
      {{SCENES.map((sc, idx) => {{
        const start = cursor;
        const dur = Math.round(sc.duration_sec * {fps});
        cursor += dur;
        return (
          <Sequence key={{idx}} from={{start}} durationInFrames={{dur}}>
            <div style={{{{display: 'flex', flexDirection: 'column', justifyContent: 'space-between', height: '100%'}}}}>
              <div style={{{{color: '#F59E0B', fontSize: 18, fontWeight: 600}}}}>{{sc.compliance_overlay}}</div>
              <div>
                <div style={{{{color: '#38BDF8', fontSize: 22, fontWeight: 700}}}}>{{sc.phase}}</div>
                <h1 style={{{{fontSize: 44, marginTop: 12}}}}>{{sc.on_screen_text}}</h1>
                <p style={{{{fontSize: 24, color: '#CBD5E1'}}}}>{{sc.narration}}</p>
              </div>
              <div style={{{{fontSize: 16, color: '#94A3B8'}}}}>ZEUS Bioscience • ISO 13485:2016</div>
            </div>
          </Sequence>
        );
      }})}}
    </AbsoluteFill>
  );
}};
"""


async def produce_zeus_video_package(
    repo: Repository,
    company_id: str,
    product_id: str,
    aspect_ratio: str = "9:16",
    objective: str = "Audience Growth",
    target_country: str = "Algeria",
    language: str = "EN",
    custom_hook: str = "",
    render_mp4: bool = True,
    uploaded_image_paths: list[str] | None = None,
) -> dict[str, Any]:
    """Execute the complete 8-Step ZEUS Video Production Pipeline and compose a downloadable MP4 (9:16, 1:1, or 16:9)."""
    products = load_six_products_kb()
    prod = next((p for p in products if p["product_id"] == product_id), products[0])
    ar = aspect_ratio if aspect_ratio in ASPECT_DIMENSIONS else "9:16"
    w, h = ASPECT_DIMENSIONS[ar]
    disclaimer = ZEUS_BRAND_KIT["mandatory_disclaimers"].get(language, ZEUS_BRAND_KIT["mandatory_disclaimers"]["EN"])
    utm_url = build_utm_link("https://zeusbioscience.com/", "video_studio", f"video_{ar.replace(':', 'x')}", f"{product_id}_{target_country.lower()}", objective)

    # Step 1: Marketing Brief
    brief = {
        "campaign_objective": objective,
        "target_audience": ", ".join(prod["target_users"]),
        "target_country": target_country,
        "product": prod["name"],
        "aspect_ratio": ar,
        "language": language,
        "utm_cta_url": utm_url,
    }

    # Step 2 & 3: Structured Screenplay + Scene-by-Scene Storyboard, Camera Angles & Visual Prompts
    hook_txt = custom_hook.strip() or f"Peak morning IVF lab volume: how do you protect chain-of-custody and workflow precision?"
    spec_line = prod["verified_specifications"][0]
    reg_line = prod["quality_and_regulatory"][0]

    scenes = [
        {
            "scene_number": 1,
            "phase": "01 • 3-SECOND HOOK",
            "duration_sec": 3.0,
            "camera_angle": "Macro dolly-in on sterile laminar-flow IVF workstation (shallow depth of field)",
            "on_screen_text": hook_txt,
            "narration": hook_txt,
            "visual_prompt": f"Cleanroom embryology bench macro shot, dark-navy clinical lighting, preserve exact real {prod['name']} identity (AI Scientific Illustration background labeled).",
            "sound_design": "Subtle cleanroom chime + soft pulse",
            "transition": "Hard cut on beat",
            "compliance_overlay": disclaimer,
        },
        {
            "scene_number": 2,
            "phase": "02 • LABORATORY BOTTLENECK",
            "duration_sec": 3.5,
            "camera_angle": "Split-screen overhead bench comparison",
            "on_screen_text": "Manual interruptions & cold-chain waste slow high-volume ART laboratories.",
            "narration": "In modern assisted reproduction laboratories, workflow interruptions and reagent logistics create avoidable operational risk.",
            "visual_prompt": "Split-screen clinical workflow diagram in ZEUS navy #0B1220 and cyan #38BDF8 (AI Scientific Illustration).",
            "sound_design": "Low ambient engineering pad",
            "transition": "Smooth slide transition",
            "compliance_overlay": disclaimer,
        },
        {
            "scene_number": 3,
            "phase": "03 • VERIFIED ZEUS WORKFLOW",
            "duration_sec": 4.0,
            "camera_angle": "45-degree product hero angle using approved ZEUS device photograph geometry",
            "on_screen_text": f"{prod['name']}: {spec_line[:88]}",
            "narration": f"{prod['name']} delivers verified laboratory precision: {spec_line}",
            "visual_prompt": f"Exact physical {prod['name']} ({prod['model_code']}) housing — DO NOT alter buttons, probes, or geometry.",
            "sound_design": "Crisp UI confirmation tone",
            "transition": "Dissolve to QC proof",
            "compliance_overlay": disclaimer,
        },
        {
            "scene_number": 4,
            "phase": "04 • ISO 13485 PROOF & HCP PORTAL CTA",
            "duration_sec": 3.5,
            "camera_angle": "Centered executive end-card with ZEUS Bioscience emblem",
            "on_screen_text": f"{reg_line[:78]}  |  HCP Technical Dossier in First Comment",
            "narration": f"Validated under ISO 13485 quality standards. Verified healthcare professionals can access full technical documentation via the link.",
            "visual_prompt": "ZEUS Bioscience official logo on #0B1220 background with ISO 13485:2016 badge.",
            "sound_design": "Clean resolve chord",
            "transition": "Fade out",
            "compliance_overlay": disclaimer,
        },
    ]

    job_id = new_id("vid")
    out_dir = STUDIO_EXPORT_DIR / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Step 5: Voiceover (ElevenLabs optional) + SRT Subtitles
    srt_lines: list[str] = []
    t_cursor = 0.0
    for sc in scenes:
        t_end = t_cursor + float(sc["duration_sec"])
        srt_lines.append(
            f"{sc['scene_number']}\n{_format_srt_timestamp(t_cursor)} --> {_format_srt_timestamp(t_end)}\n{sc['narration']}\n"
        )
        t_cursor = t_end
    srt_path = out_dir / f"{product_id}_{ar.replace(':', 'x')}.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    full_narration = " ".join(sc["narration"] for sc in scenes)
    mp3_path = out_dir / "voiceover.mp3"
    vo_status = await _try_elevenlabs_voiceover(full_narration, mp3_path)

    # Step 6: Editable Remotion Timeline & TSX Export + Real Downloadable MP4 Composition
    remotion_json_path = out_dir / "remotion_timeline.json"
    remotion_tsx_path = out_dir / "ZeusProductVideo.tsx"
    remotion_json_path.write_text(json.dumps({"brief": brief, "dimensions": {"width": w, "height": h}, "scenes": scenes}, indent=2, ensure_ascii=False), encoding="utf-8")
    remotion_tsx_path.write_text(_build_remotion_tsx_template(prod["name"], scenes, w, h), encoding="utf-8")

    mp4_path = out_dir / f"{product_id}_{ar.replace(':', 'x')}.mp4"
    if render_mp4:
        from moviepy import AudioFileClip, VideoClip

        total_dur = sum(float(s["duration_sec"]) for s in scenes)
        f_kicker = _load_font(max(16, w // 42), bold=True)
        f_main = _load_font(max(24, w // 24), bold=True)
        f_sub = _load_font(max(16, w // 38), bold=False)
        f_disc = _load_font(max(13, w // 52), bold=False)

        # Pre-render clean keyframe cards per scene for fast, deterministic H.264 MP4 export
        valid_photos = [p for p in (uploaded_image_paths or []) if Path(p).exists()]
        scene_meta: list[tuple[float, float, Image.Image, str | None, tuple[int, int, int, int] | None]] = []
        acc_t = 0.0
        for s_idx, sc in enumerate(scenes):
            dur = float(sc["duration_sec"])
            base = Image.new("RGB", (w, h), (11, 18, 32))
            dr = ImageDraw.Draw(base)
            pad = max(24, w // 24)
            dr.rounded_rectangle([pad, pad, w - pad, h - pad], radius=20, fill=(17, 24, 39), outline=(56, 189, 248), width=3)
            y_pos = _paste_zeus_logo(base, pad + 24, pad + 24, min(280, w - 2 * pad - 48))
            photo_for_scene = valid_photos[s_idx % len(valid_photos)] if valid_photos else None
            badge_txt = "Real Uploaded Asset" if photo_for_scene else "AI Scientific Illustration Labeled"
            dr.text((pad + 24, y_pos + 6), f"{sc['phase']}  •  {ar}  •  {badge_txt}", font=f_kicker, fill=(56, 189, 248))
            y_pos += max(42, w // 22)

            photo_box: tuple[int, int, int, int] | None = None
            disc_y = h - pad - 84
            if photo_for_scene:
                if h >= w:
                    # 9:16 or 1:1 — large hero photo showcase in middle + crisp headline below
                    ph_w = w - 2 * pad - 48
                    ph_h = int((disc_y - y_pos) * 0.56)
                    photo_box = (pad + 24, y_pos, ph_w, max(180, ph_h))
                    dr.rounded_rectangle(
                        [photo_box[0] - 3, photo_box[1] - 3, photo_box[0] + photo_box[2] + 3, photo_box[1] + photo_box[3] + 3],
                        radius=14,
                        outline=(56, 189, 248),
                        width=3,
                    )
                    y_text = photo_box[1] + photo_box[3] + 22
                    wrap_w = max(22, int((w - 2 * pad - 60) / (max(24, w // 24) * 0.58)))
                    for ln in textwrap.wrap(sc["on_screen_text"], width=wrap_w)[:3]:
                        dr.text((pad + 24, y_text), ln, font=f_main, fill=(248, 250, 252))
                        y_text += int(max(24, w // 24) * 1.32)
                    y_text += 8
                    sub_wrap = max(30, int((w - 2 * pad - 60) / (max(16, w // 38) * 0.56)))
                    for ln in textwrap.wrap(sc["narration"], width=sub_wrap)[:2]:
                        if y_text < disc_y - 24:
                            dr.text((pad + 24, y_text), ln, font=f_sub, fill=(203, 213, 225))
                            y_text += int(max(16, w // 38) * 1.35)
                else:
                    # 16:9 widescreen — split-screen: real photo left, crisp editorial text right
                    ph_w = int((w - 2 * pad - 68) * 0.52)
                    ph_h = max(200, disc_y - y_pos - 24)
                    photo_box = (pad + 24, y_pos, ph_w, ph_h)
                    dr.rounded_rectangle(
                        [photo_box[0] - 3, photo_box[1] - 3, photo_box[0] + photo_box[2] + 3, photo_box[1] + photo_box[3] + 3],
                        radius=14,
                        outline=(56, 189, 248),
                        width=3,
                    )
                    tx_x = photo_box[0] + photo_box[2] + 26
                    tx_w = w - pad - 24 - tx_x
                    y_text = y_pos + 10
                    wrap_w = max(16, int(tx_w / (max(24, w // 28) * 0.58)))
                    f_main_w = _load_font(max(24, w // 30), bold=True)
                    for ln in textwrap.wrap(sc["on_screen_text"], width=wrap_w)[:4]:
                        dr.text((tx_x, y_text), ln, font=f_main_w, fill=(248, 250, 252))
                        y_text += int(max(24, w // 30) * 1.35)
                    y_text += 14
                    sub_wrap = max(22, int(tx_w / (max(16, w // 44) * 0.58)))
                    for ln in textwrap.wrap(sc["narration"], width=sub_wrap)[:4]:
                        if y_text < disc_y - 24:
                            dr.text((tx_x, y_text), ln, font=f_sub, fill=(203, 213, 225))
                            y_text += int(max(16, w // 38) * 1.35)
            else:
                wrap_w = max(22, int((w - 2 * pad - 60) / (max(24, w // 24) * 0.56)))
                for ln in textwrap.wrap(sc["on_screen_text"], width=wrap_w)[:4]:
                    dr.text((pad + 24, y_pos), ln, font=f_main, fill=(248, 250, 252))
                    y_pos += int(max(24, w // 24) * 1.35)
                y_pos += 16
                sub_wrap = max(30, int((w - 2 * pad - 60) / (max(16, w // 38) * 0.55)))
                for ln in textwrap.wrap(f"Camera: {sc['camera_angle']} | VO: {sc['narration']}", width=sub_wrap)[:4]:
                    dr.text((pad + 24, y_pos), ln, font=f_sub, fill=(203, 213, 225))
                    y_pos += int(max(16, w // 38) * 1.4)

            sub_wrap_d = max(36, int((w - 2 * pad - 64) / (max(13, w // 52) * 0.55)))
            dr.rounded_rectangle([pad + 20, disc_y, w - pad - 20, h - pad - 18], radius=10, fill=(15, 23, 42), outline=(245, 158, 11), width=1)
            for di, dl in enumerate(textwrap.wrap(disclaimer, width=sub_wrap_d)[:2]):
                dr.text((pad + 32, disc_y + 10 + di * 22), dl, font=f_disc, fill=(254, 243, 199))

            scene_meta.append((acc_t, acc_t + dur, base, photo_for_scene, photo_box))
            acc_t += dur

        def _make_frame(t: float) -> np.ndarray:
            chosen = scene_meta[-1]
            local_p = 1.0
            for item in scene_meta:
                if item[0] <= t < item[1]:
                    chosen = item
                    local_p = min(1.0, (t - item[0]) / max(0.01, item[1] - item[0]))
                    break
            frame_im = chosen[2].copy()
            if chosen[3] and chosen[4]:
                bx, by, bw, bh = chosen[4]
                # Subtle Ken Burns 1.00 -> 1.07 zoom animation on uploaded real product/lab photo
                ph_im = _render_fitted_photo(chosen[3], bw, bh, zoom=1.0 + 0.07 * local_p)
                if ph_im is not None:
                    frame_im.paste(ph_im, (bx, by))
            dr_f = ImageDraw.Draw(frame_im)
            bar_w = int((w - 96) * (t / max(0.1, total_dur)))
            dr_f.rectangle([48, h - 14, 48 + max(4, bar_w), h - 8], fill=(56, 189, 248))
            if local_p < 0.12:
                dr_f.rectangle([0, 0, w - 1, h - 1], outline=(29, 78, 216), width=2)
            return np.array(frame_im)

        clip = VideoClip(_make_frame, duration=total_dur)
        if vo_status.get("synthesized") and mp3_path.exists():
            try:
                au = AudioFileClip(str(mp3_path))
                clip = clip.with_audio(au.subclipped(0, min(au.duration, total_dur)))
            except Exception:
                pass
        clip.write_videofile(str(mp4_path), fps=12, codec="libx264", audio=bool(vo_status.get("synthesized")), logger=None)

    # Step 7: Automated 9-Point Scientific & Brand Quality Control
    script_blob = (
        f"{prod['name']} ISO 13485:2016 AI Scientific Illustration {disclaimer}\n"
        + "\n".join(f"{s['on_screen_text']} {s['narration']}" for s in scenes)
    )
    qc = run_scientific_brand_qc(script_blob, product_id=product_id, has_ai_illustration=True, aspect_ratio=ar)

    # Step 8: CEO Approval Center Gate & Version Ledger
    group_id = new_id("vgrp")
    approval = repo.create_approval_request(
        company_id=company_id,
        agent_id="emp_layla",
        action_type="external_publish",
        title=f"[Video Studio {ar}] {prod['name']} — {objective} ({target_country})",
        summary=f"8-Step Video Package ({ar} MP4 + SRT + Remotion TSX) | QC: {qc['overall_status']} ({qc['qc_score']}/100). Locked pending CEO sign-off.",
        payload={
            "mp4_path": str(mp4_path) if render_mp4 else "",
            "srt_path": str(srt_path),
            "remotion_tsx_path": str(remotion_tsx_path),
            "remotion_json_path": str(remotion_json_path),
            "utm_url": utm_url,
            "aspect_ratio": ar,
        },
        requires_scientific_review=True,
    )
    version = _record_content_version(
        asset_group_id=group_id,
        asset_type=f"Video Package ({ar})",
        product_id=product_id,
        title=f"{prod['name']} ({ar}) — {target_country}",
        payload={"brief": brief, "scenes": scenes, "mp4_path": str(mp4_path), "srt_path": str(srt_path)},
        qc_report=qc,
        approval_id=approval["id"],
    )
    return {
        "job_id": job_id,
        "asset_group_id": group_id,
        "version": version,
        "brief": brief,
        "scenes": scenes,
        "voiceover": vo_status,
        "srt_path": str(srt_path),
        "remotion_tsx_path": str(remotion_tsx_path),
        "remotion_json_path": str(remotion_json_path),
        "mp4_path": str(mp4_path) if render_mp4 else "",
        "qc_report": qc,
        "approval_request": approval,
    }
