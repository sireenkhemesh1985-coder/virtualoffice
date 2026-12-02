# AI Marketing Command Center — System Architecture & Design

## 1. Environment & Technology Evaluation

- **Runtime Environment**: Windows host with Python 3.13.5, `git`, `google-genai`, `openai`, `pydantic`, `uvicorn`, `starlette`, `httpx`, `PyYAML`, `tenacity`, `fastapi`, and `sqlite3`. Node.js/npm is not installed on the host.
- **Backend Framework**: **FastAPI + Uvicorn** (Python 3.13, async-native, Pydantic v2 validation, OpenAPI schema generation).
- **Orchestration Engine**: **Custom DAG & Event-Driven Multi-Agent Orchestrator** (`app/orchestrator/`), modeled after Google ADK / Antigravity agent patterns:
  - Structured Pydantic input/output schemas per agent
  - Parallel `asyncio.gather` execution for independent research tasks
  - Dependency-aware sequential barriers for downstream synthesis and compliance review
  - Typed inter-agent message bus (`agent_messages`)
  - Automated conflict detection between agent recommendations (e.g., aggressive pricing/ad spend vs. compliance or margin constraints)
  - Mandatory human-in-the-loop approval gates (`approval_requests`) before external publishing, email sending, ad spend, CRM mutations, sensitive exports, or MedTech clinical claims
  - Dual execution modes:
    - `live_llm`: Uses `google-genai` (Gemini) or `openai` when server-side API keys are configured in `.env`
    - `deterministic_kb`: Grounded, transparent knowledge-base synthesis when no LLM API key is configured (never fabricates external API data or fake analytics)
- **Database**: **SQLite (`data/command_center.db`)** with a **PostgreSQL / Supabase-compatible DDL** (`docs/DATABASE_SCHEMA.sql`) and a `SupabaseAdapter` for cloud sync when `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are configured.
- **Frontend**: Enterprise Navy & Neutral Web Application (`app/frontend/`) served by FastAPI using semantic HTML, modular ES6 JavaScript, restrained navy/slate CSS, Lucide icons, and SVG charts. Zero API keys are exposed to the frontend.

## 2. Directory Structure

```text
├── .agents/skills/              # Installed Agent Skills (from coreyhaines31/marketingskills)
├── app/
│   ├── main.py                  # FastAPI entrypoint, RBAC middleware, static UI serving
│   ├── config.py                # Server-side env config, LLM provider & cost settings
│   ├── db/
│   │   ├── database.py          # SQLite connection manager, migrations, seed loader
│   │   └── repository.py        # Typed CRUD & query helpers for all entities
│   ├── agents/
│   │   ├── base.py              # BaseAgent, AgentContext, LLM/KB runner, retry policy
│   │   ├── registry.py          # Loads all 12 agents, configs, SKILL.md, and schemas
│   │   └── definitions/         # 12 specialized agents (SKILL.md + config.yaml + schemas)
│   ├── orchestrator/
│   │   ├── engine.py            # CMO DAG planner, parallel/sequential runner, conflict detector
│   │   └── protocols.py         # Inter-agent message bus & approval gate enforcement
│   ├── integrations/
│   │   ├── base.py              # IntegrationAdapter ABC & status enum
│   │   └── adapters.py          # 11 modular adapters (Apollo, LinkedIn, Meta, GA4, GSC, Ads, Gmail, Drive, Canva, Supabase, n8n)
│   ├── api/
│   │   └── routes.py            # REST API endpoints for missions, agents, KB, approvals, CRM, campaigns, integrations, audit
│   └── frontend/
│       ├── index.html
│       ├── css/styles.css
│       └── js/app.js
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.sql
│   └── DEPLOYMENT_AND_COSTS.md
└── tests/
    └── test_end_to_end.py
```

## 3. Agent Organization & Communication Protocols

### The 12 Specialized Agents

| ID | Agent | Primary Responsibility | Linked Skills | Approval Gates |
|---|---|---|---|---|
| `cmo` | Chief Marketing Officer | Objective decomposition, DAG planning, conflict resolution, executive synthesis | `marketing-plan`, `marketing-council` | Strategic budget allocation |
| `market_intel` | Market Intelligence Agent | Country, industry, demand & TAM/SAM/SOM analysis with sources & confidence | `customer-research` | None (read-only research) |
| `competitor_intel` | Competitor Intelligence Agent | Competitor monitoring, pricing, positioning & benchmarking (observed vs inferred) | `competitor-profiling` | None (read-only research) |
| `biz_dev` | Business Development Agent | International expansion, distributor identification & market entry strategy | `marketing-plan`, `sales-enablement` | Partner outreach / contracts |
| `lead_gen` | Lead Generation Agent | ICP prospect discovery, qualification & MQL/SQL scoring | `prospecting`, `revops` | Sensitive data export |
| `content_strategy` | Content Strategy Agent | Brand messaging, positioning, copywriting & editorial planning | `content-strategy`, `copywriting`, `copy-editing` | External content publishing |
| `social_media` | Social Media Agent | LinkedIn, Instagram & Facebook campaigns & calendar scheduling | `public-relations`, `content-strategy` | Social post publishing |
| `seo_geo` | SEO and GEO Agent | Technical SEO, AI search (GEO/AEO) citation readiness & schema strategy | `seo-audit`, `ai-seo` | Site/CMS changes |
| `creative_director` | Creative Director Agent | Visual identity, campaign concepts, Canva/creative briefs | `copywriting`, `marketing-council` | Ad creative launch |
| `crm_sales` | CRM and Sales Agent | Pipeline management, follow-ups, cold email & sales enablement | `cold-email`, `sales-enablement`, `revops` | Email sending, CRM mutations |
| `performance_analytics` | Performance Analytics Agent | KPI monitoring, attribution, ROI & cost tracking (never fabricates metrics) | `revops`, `marketing-plan` | Data export |
| `compliance_qa` | Compliance & QA Agent | Fact-checking, regulatory/MedTech clinical claim review, brand consistency | `copy-editing`, `competitor-profiling` | Blocks/gates non-compliant actions |

### Communication Protocol

1. **Objective Intake**: User submits a `Mission` tied to a specific `company_id` (isolated workspace).
2. **KB Retrieval**: Orchestrator loads the company's isolated knowledge base (overview, products, pricing, competitors, distributors, compliance/regulatory rules, historical data).
3. **CMO Decomposition**: `cmo` creates a task DAG with `wave` numbers:
   - **Wave 1 (Parallel)**: Independent research (`market_intel`, `competitor_intel`, `seo_geo`, `performance_analytics`).
   - **Wave 2 (Parallel/Dependent)**: Strategy & planning (`biz_dev`, `lead_gen`, `content_strategy`, `creative_director`) consuming Wave 1 outputs via the message bus.
   - **Wave 3 (Dependent)**: Channel execution drafts (`social_media`, `crm_sales`) consuming Wave 2 messaging & briefs.
   - **Wave 4 (Gate)**: `compliance_qa` audits all claims, sources, timestamps, confidence levels, and MedTech/regulatory rules.
   - **Wave 5 (Synthesis)**: `cmo` detects conflicting recommendations, consolidates the Executive Report, and queues consequential external actions in `approval_requests`.
4. **Human Approval Gate**: External actions remain in `pending_approval` until an authorized `admin` or `approver` explicitly approves or rejects them in the Approval Center, generating an immutable `audit_logs` entry.

## 4. Phased Implementation Plan

1. **Phase 1 — Foundation & Persistence**: Database schema, SQLite repository, multi-company KB isolation, RBAC & audit logging.
2. **Phase 2 — Agent Registry & Orchestration Engine**: 12 agent definitions (`SKILL.md`, `config.yaml`, Pydantic schemas), DAG planner, parallel/sequential execution, message bus, conflict detection, compliance/MedTech gate.
3. **Phase 3 — Integration Adapters & API**: 11 modular external adapters with honest status reporting, FastAPI REST endpoints, API usage/cost tracking.
4. **Phase 4 — Enterprise UI**: Navy & neutral dashboard covering all 10 required views with live Mission Control and Approval Center.
5. **Phase 5 — End-to-End Verification & Docs**: Automated pytest suite testing mission execution, KB retrieval, conflict detection, approval workflow, and API endpoints, plus deployment & cost documentation.
