# ZEUS BIOSCIENCE — AI SOCIAL MEDIA INTELLIGENCE & CREATIVE STUDIO
## Complete Architecture Plan, Integration Inventory, Dependency Report & Phased Roadmap

---

## 1. Existing Codebase Inspection & Non-Disruptive Integration Plan
- **Existing Application Stack:**
  - **Backend:** Python 3.13 + FastAPI (`app/main.py`, `app/api/routes.py`)
  - **Persistence:** SQLite (`app/db/database.py`, `app/db/repository.py`, `data/command_center.db`) with optional Supabase PostgreSQL sync (`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`).
  - **Multi-Agent Layer:** 15 Permanent AI Employees (`app/agents/employees.py`, `app/agents/base.py`, `app/agents/registry.py`) reading `.agents/skills/*/SKILL.md` excerpts + isolated company Knowledge Base (`comp_zeus`).
  - **Frontend / Cloud Deployment:** `streamlit_app.py` (deployed on `https://virtualoffice.streamlit.app/`) + FastAPI static 3D WebGL UI (`app/frontend/`).
- **Zero-Disruption Guarantee:**
  - All existing 11 navigation views (`Virtual Office`, `CEO Office`, `Global Markets`, `Social Media Expert`, `Meetings`, `Mission Control`, `Approval Center`, `CRM & Leads`, `Knowledge Base`, `Integrations`, `Analytics & Audit`), 3D WebGL Office, and 8 end-to-end tests remain 100% intact.
  - The new **ZEUS Social & Creative Studio** integrates cleanly via modular service files under `app/services/`, new `/api/studio/*` routes in `app/api/routes.py`, expanded `INTEGRATION_REGISTRY` in `app/integrations/adapters.py`, and a dedicated **`Social & Creative Studio`** workspace view in `streamlit_app.py` connected directly to the existing **CRM & Leads** and **CEO Approval Center**.

---

## 2. Dual-Objective System Architecture (Audience Growth vs. Sales Conversion)
Every tool, skill, MCP adapter, and AI workflow is split across two measurable business objectives—never optimizing for vanity likes or unsegmented follower counts:

| Layer | Objective A: Qualified Audience Growth (Embryologists, Lab Directors, Doctors, Distributors) | Objective B: B2B Sales Conversion (Device Inquiries, Demos, Brochure Downloads, Distributor Deals) |
|---|---|---|
| **Research & Intelligence** | Metricool MCP/API + Public Channel Auditor + Apify Competitor Signals + Trend Radar | Apollo.io B2B Enrichment + GA4 Traffic + UTM Attribution + CRM Lead Scoring (`fit_score` + `intent_score`) |
| **Strategy Engine** | Daily/Weekly/Monthly Educational & Authority Calendar (ESHRE/ISO 13485 lab safety, R&D engineering) | Country-specific B2B Offer & HCP-Gated Funnel Strategy (Algeria ANPP, KSA SFDA, EU MDR, UKCA) |
| **Agent Skills (`.agents/skills/`)** | `social`, `social-content`, `instagram-growth`, `facebook-strategy`, `linkedin-company-pages`, `ai-search`, `schema`, `reverse-engineer-marketing` | `ad-creative`, `ab-testing`, `cold-email`, `email-sequences`, `sales-enablement`, `distributor-qualification`, `international-market-entry`, `speed-to-lead` |
| **Creative & Video Studio** | `creative-strategist`, `marketing-design`, `brandkit`, `remotion-create`, `remotion-captions`, Multi-Slide Carousels (PNG/PDF), Multilingual 9:16/1:1/16:9 MP4 | `product-photography`, Print-Ready Product Brochures (HTML/PDF/PNG), Exhibition Posters, Gated HCP Demo Walkthroughs |
| **Governance & Compliance** | T.C. Sağlık Bakanlığı / TİTCK Madde 15 (Zero public consumer medical-device ads) + EU MDR 2017/745 | 9-Point Automated Scientific & Brand QC + Versioned CEO Approval Center (`PENDING` → `APPROVED`) |

---

## 3. MCP & API Integration Inventory (Honest Status, Env Vars & Fallbacks)

| Integration | Role | Auth / Server Env Vars | MCP Ready | Fallback / Honest Data Rule |
|---|---|---|---|---|
| **Metricool API / MCP** | Cross-platform post analytics, best times, follower growth, competitors | `METRICOOL_API_TOKEN`, `METRICOOL_USER_ID`, `METRICOOL_BLOG_ID` | Yes | Live REST pull when configured; otherwise reports `disconnected` + uses verified public channel baseline without fabricating private impressions/watch-time |
| **Canva Connect / MCP** | Editable carousels, brochures, exhibition posters, Brand Kit | `CANVA_CLIENT_ID`, `CANVA_ACCESS_TOKEN` (+ Marketplace `canva` plugin) | Yes | Local Pillow/HTML print-ready PNG & PDF brochure/carousel generator using ZEUS Brand Kit |
| **Gemini API (Imagen / Veo / LLM)** | Strategy, multilingual copy, visual prompts, Veo scene specs | `GEMINI_API_KEY` | Yes | Multi-model Gemini failover (`2.5-flash` → `2.5-flash-lite` → `2.0-flash`) + deterministic ZEUS KB synthesis |
| **ElevenLabs API** | Multilingual professional voiceovers (EN, TR, AR, FR) & audio isolation | `ELEVENLABS_API_KEY` | No (SDK/REST) | Live MP3 TTS synthesis merged into MP4 when key is present; clean silent MP4 + downloadable `.srt` & narration script when unset |
| **YouTube Data & Analytics API** | Video views, retention, watch time | `YOUTUBE_API_KEY` (public) / `YOUTUBE_OAUTH_TOKEN` (Analytics) | No | Public channel stats observed; private retention flagged `Requires YouTube Analytics OAuth` |
| **LinkedIn Marketing API** | Company page B2B demographics & post metrics | `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_ORG_ID` | No | Manual CSV/Metricool sync or `disconnected` status |
| **Meta Graph API** | Instagram & Facebook Reels/Carousel reach, saves, shares | `META_ACCESS_TOKEN`, `META_PAGE_ID` | No | Public profile baseline only until OAuth token configured |
| **Apify API** | Authorized public competitor & congress trend monitoring | `APIFY_API_TOKEN` | Yes | Public web/OSM directory check; private competitor metrics never fabricated |
| **Apollo.io API** | IVF clinic & MedTech distributor B2B lead enrichment | `APOLLO_API_KEY` | No | OpenStreetMap live directory + verified LinkedIn/Google contact search URLs |
| **Supabase** | Cloud PostgreSQL, Auth, RLS & media storage | `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (+ Marketplace `supabase` plugin) | Yes | Local relational SQLite (`data/command_center.db`) with identical schema isolation |
| **Google Analytics 4** | UTM website traffic & demo/brochure conversion tracking | `GA4_PROPERTY_ID`, `GOOGLE_APPLICATION_CREDENTIALS` | Yes | Built-in server-side UTM & CRM conversion ledger (`studio_conversions` → `leads`) |

---

## 4. Dependency & Toolchain Report (Inspected on Host)

| Tool / Package | Host Status | Usage in ZEUS Social & Creative Studio |
|---|---|---|
| **Python** | `3.13.5` (Installed) | FastAPI backend, Strategy Engine, 9-Point Scientific QC, Pillow & MoviePy renderers |
| **Node.js LTS** | `v26.14.0` (Installed) | `npx skills`, Remotion TSX project & timeline export (`remotion/`) |
| **Git** | `2.56.0.windows.4` (Installed) | Version control & Streamlit Cloud continuous deployment |
| **FFmpeg / MoviePy** | `moviepy 2.1.2` + bundled `imageio-ffmpeg` binary (Installed; system `ffmpeg` PATH alias not required) | Composes downloadable **9:16, 1:1, and 16:9 H.264 MP4** videos + audio tracks on both Windows and Streamlit Cloud |
| **Pillow (PIL)** | Installed | Renders Brand-Kit-compliant multi-slide Carousel PNGs, print-ready PDFs, and Brochure visuals |
| ** Agent Skills** | `80` existing + `18` selectively vetted non-duplicate skills (`98` total in `.agents/skills/`) | Powers 17 specialized AI roles across Strategy, Copy, Design, Remotion Video, Audio & Compliance |

---

## 5. Vetted Skill Audit Summary (Zero Duplicates / License & Script Check)
- **Installed from `remotion-dev/skills`:** `remotion-best-practices`, `remotion-create`, `remotion-captions`, `remotion-interactivity`, `remotion-markup`, `remotion-render` (clean markdown guidance for editable Remotion compositions & captions).
- **Installed from `coreyhaines31/marketingskills` (MIT):** `video`, `social`, `ad-creative`, `ab-testing`, `reverse-engineer-marketing`, `schema` (skipped 14 skills already present in `.agents/skills/` to prevent conflicts).
- **Installed from `sanky369/vibe-building-skills`:** `creative-strategist`, `product-photography`, `brand-asset` (prompt-spec & Nano Banana visual style-block methodology).
- **Installed from `vanducng/skills`:** `marketing-design` (poster, banner, corporate visual layout rules).
- **Installed from `Leonxlnx/imagegen-skills`:** `brandkit` (brand guidelines board & visual identity consistency).
- **Installed from `google/skills`:** `retrieving-developer-knowledge` (official Gemini/Google API reference synthesis).

---

## 6. Phased Implementation Roadmap (Aşama 1 → Aşama 5)
1. **Aşama 1 — Marketing Intelligence & Isolated 6-Product KB:** Metricool + 15-adapter registry, isolated versioned KB for all 6 ZEUS devices (*Piezo Pulse Stimulator, Electro-Fusion Device, Mismatch Blocker, BioPSafe Black-Box, Smart Cryo-Tools, Automatic Embryo Freezing Device*), and weighted Daily/Weekly/Monthly Strategy Engine.
2. **Aşama 2 — Brand Kit, 9-Point Scientific QC & Graphic/Brochure Studio:** Centralized ZEUS Brand Kit, automated 9-point Scientific/MDR/TİTCK Quality Reviewer, LinkedIn/IG multi-slide Carousel PNG+PDF generator, and print-ready Product Brochure / Exhibition Poster PDF+PNG generator.
3. **Aşama 3 — 8-Step AI Video Production Studio:** Brief → Screenplay → Scene-by-Scene Storyboard & Visual Prompts → Brand Assets → Optional ElevenLabs Voiceover + `.srt` Subtitles → Editable Remotion `Composition.tsx` Timeline + Real Downloadable `9:16`, `1:1`, `16:9` MP4 Composer → Scientific QC → Versioned CEO Approval Gate.
4. **Aşama 4 — Advanced 3D / Visual Automation Readiness:** Reusable Remotion product templates & structured ComfyUI / Blender / Veo scene prompt manifests preserving exact ZEUS device geometry.
5. **Aşama 5 — Sales Conversion & CRM Attribution Loop:** UTM builder, brochure/demo/distributor inquiry attribution ledger linked directly to `CRM & Leads`, and predicted-vs-actual KPI comparison.
