# SOCIAL IQ — Phased Implementation Roadmap, Navigation & Design System

## Navigation Structure
- **Global Top Bar**: Workspace Switcher, Demo/Live Mode Badge, Command Palette (`Ctrl+K`), Global AI Assistant, Light/Dark Toggle.
- **Collapsible Sidebar**:
  1. Executive Dashboard
  2. Social Analytics
  3. Competitor Intelligence
  4. AI Growth Strategist
  5. AI Content Studio
  6. Personal Branding
  7. Trend Radar & Listening
  8. Audience Intelligence
  9. AI Marketing Department (11 Agents + Strategy Room)
  10. Content Calendar
  11. Predictive Analytics & MCDA
  12. B2B Lead Intelligence
  13. Approval Center & Audit Trail
  14. Workspace Settings & Integrations

## Design System
- **Palette**: Dark Navy `#0B1220`, Charcoal Cards `#111827`, Slate Borders `#1E293B`, Electric Blue `#2563EB` / `#38BDF8`, Violet Accent `#7C3AED`; optional high-contrast Light Mode (`#F8FAFC` / `#FFFFFF` / `#0F172A`).
- **Typography**: `Inter` (UI) + `JetBrains Mono` (metrics, timestamps, confidence intervals).

## Phased Delivery Plan
- **Phase 1 — Foundation & Multi-Tenant Security**: Next.js + Tailwind + `shadcn/ui`, Supabase Auth + PostgreSQL RLS schema, Workspace Switcher, Approval Center & Audit Logs, Demo vs. Live Mode transparency badges.
- **Phase 2 — Core Intelligence & AI Department**: FastAPI analytics service, `pgvector` KB retrieval, 11 AI Marketing Agents + Strategy Room, AI Content Studio (7 languages + quality rubric), Content Calendar.
- **Phase 3 — Authorized Platform Integrations**: OAuth 2.0 connectors for YouTube, Instagram/Facebook (Meta), LinkedIn, TikTok, X, and Apollo.io with token encryption and scheduled sync workers.
- **Phase 4 — Data Science & Decision Support**: Time-series forecasting (conservative/realistic/optimistic + prediction intervals), anomaly detection, MCDA weighted opportunity ranker, PDF/CSV executive exports.
- **Phase 5 — QA, Security & Deployment**: Unit/integration tests, RLS isolation tests, browser E2E tests, Vercel + FastAPI deployment.
