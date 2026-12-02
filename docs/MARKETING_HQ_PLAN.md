# MARKETING HQ — Implementation Plan, Architecture & Employee Definitions

## 1. Architecture Diagram

```text
+-----------------------------------------------------------------------------------+
|                  MARKETING HQ — 2.5D ISOMETRIC VIRTUAL OFFICE                     |
|  [CEO Office] [Conference Room] [Mission Control] [5 Department Pods] [Library]   |
|  (Zoom/Pan, Room Navigation, Clickable Workstations, Employee Drawer, List View)  |
+-----------------------------------------------------------------------------------+
                                          | REST / JSON (RBAC + Audit Middleware)
                                          v
+-----------------------------------------------------------------------------------+
|                      FASTAPI BACKEND & ORCHESTRATION ENGINE                       |
|  - 15 Permanent AI Employees (Hire/Rename/Configure/Deactivate/Model Switch)      |
|  - Direct Employee Chat + Natural Language Task Assignment (Pause/Cancel/Revise)  |
|  - Virtual Meeting Room Engine (Multi-Agent Conference Transcript & Action Items) |
|  - CMO + PM Wave-Based DAG Orchestrator & Conflict Detector                       |
+-----------------------------------------------------------------------------------+
                                          |
          +-------------------------------+-------------------------------+
          v                               v                               v
+-------------------+         +-----------------------+       +---------------------+
| SQLite / Postgres |         | Isolated Company KBs  |       | 11+ Integration     |
| Persistent State  |         | (ZEUS, MedNova,       |       | Adapters (Server-   |
| Tasks, Chats,     |         |  CloudLedger + RAG)   |       | Side Auth Only)     |
| Meetings, Audits  |         +-----------------------+       +---------------------+
+-------------------+
```

## 2. The 15 Permanent AI Employees & Skill Mapping

| # | Name | Role | Department | Assigned Skills |
|---|---|---|---|---|
| 1 | **Alex** | Chief Marketing Officer | Executive Management | `marketing-plan`, `marketing-council`, `multi-agent-orchestration`, `executive-reporting` |
| 2 | **Morgan** | Project Manager | Executive Management | `employee-task-delegation`, `revops` |
| 3 | **Daniel** | Market Intelligence Analyst | Intelligence & Growth | `customer-research`, `international-market-entry` |
| 4 | **Victoria** | Competitor Intelligence Analyst | Intelligence & Growth | `competitor-profiling`, `competitor-intelligence` |
| 5 | **Adrian** | Business Development Manager | Intelligence & Growth | `international-market-entry`, `distributor-qualification`, `sales-enablement` |
| 6 | **Emma** | Lead Generation Specialist | Intelligence & Growth | `prospecting`, `revops` |
| 7 | **Sophia** | Creative Director | Creative & Communications | `design-and-templates`, `marketing-council` |
| 8 | **Olivia** | Content Strategist | Creative & Communications | `content-strategy`, `content-calendar` |
| 9 | **Mia** | Copywriter | Creative & Communications | `copywriting`, `copy-editing`, `cold-email` |
| 10 | **Lucas** | Graphic Designer | Creative & Communications | `canva`, `figma-designer`, `landing-page-design` |
| 11 | **Isabella** | Social Media Manager | Digital Marketing | `social-strategy`, `linkedin-company-pages`, `linkedin-post-writer`, `instagram-growth`, `facebook-strategy` |
| 12 | **Noah** | SEO and GEO Specialist | Digital Marketing | `seo-audit`, `ai-seo` |
| 13 | **Ethan** | Paid Advertising Specialist | Digital Marketing | `marketing-plan`, `analytics-and-reporting` |
| 14 | **James** | Marketing Data Analyst | Operations & Quality | `analytics-and-reporting`, `executive-reporting` |
| 15 | **Charlotte** | Compliance and QA Specialist | Operations & Quality | `scientific-marketing-compliance`, `human-approval-management`, `copy-editing` |

## 3. Dependency List
- **Backend**: `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `tenacity`, `PyYAML`, `pandas`, `google-genai`, `openai`, `pytest` (all already installed in Python 3.13).
- **Frontend**: Vanilla ES6+ + SVG 2.5D Isometric Canvas + Lucide Icons (zero build-step lock-in, works natively without Node.js).
