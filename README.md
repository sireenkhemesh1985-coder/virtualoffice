# AI Marketing Command Center

Enterprise Multi-Agent AI Marketing & Business Development Platform.

## Features
- **12 Specialized Agents** (`cmo`, `market_intel`, `competitor_intel`, `biz_dev`, `lead_gen`, `content_strategy`, `social_media`, `seo_geo`, `creative_director`, `crm_sales`, `performance_analytics`, `compliance_qa`) with dedicated `SKILL.md` files, linked `.agents/skills/` methodologies, structured Pydantic I/O, and KPIs.
- **Wave-Based DAG Orchestration**: Parallel Wave 1 research, dependent Waves 2–3 strategy/execution, Wave 4 Compliance & QA gate, Wave 5 CMO conflict detection & executive synthesis.
- **Isolated Multi-Company Knowledge Bases**: Pre-seeded with a MedTech workspace (`MedNova Diagnostics`) and a B2B SaaS workspace (`CloudLedger Ops`).
- **Governance & Human-in-the-Loop**: Mandatory approval queue for external publishing, outbound email, ad spend, CRM mutations, data exports, and MedTech clinical/regulatory claims, backed by RBAC and immutable audit logs.
- **11 Modular External Integration Adapters**: Honest `connected` / `disconnected` / `unavailable` / `demo_sandbox` status reporting with zero fabricated telemetry.

## Quick Start

```powershell
# 1. Install dependencies (if not already installed)
pip install fastapi uvicorn pydantic python-dotenv tenacity PyYAML google-genai openai pytest

# 2. (Optional) Configure server-side API keys in .env
Copy-Item .env.example .env

# 3. Run the end-to-end test suite
pytest -v

# 4. Start the server
uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000` in your browser.
