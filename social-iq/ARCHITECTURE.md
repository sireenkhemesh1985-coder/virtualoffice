# SOCIAL IQ — System Architecture & Database Design

## 1. High-Level Stack
- **Frontend**: Next.js (App Router, TypeScript), React, Tailwind CSS, `shadcn/ui`, Apache ECharts / Recharts, Vercel-ready.
- **Auth & Multi-Tenancy**: Supabase Auth (JWT) + PostgreSQL Row-Level Security (RLS) keyed by `workspace_id`.
- **Analytics & AI Backend**: Python / FastAPI service for time-series forecasting, anomaly detection, MCDA scoring, `pgvector` RAG retrieval, and modular LLM provider (`Gemini API` + fallback).
- **Background Jobs**: Queue/worker (e.g., Celery/Redis or Supabase pg_cron + FastAPI worker) for scheduled OAuth token refresh, metric sync, and daily trend/competitor checks.
- **Secrets & Tokens**: Server-side encrypted OAuth 2.0 tokens (AES-GCM / KMS); never exposed to client bundles.

## 2. Core PostgreSQL Schema & RLS Overview
All tenant tables include `workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE` and an RLS policy:
```sql
CREATE POLICY workspace_isolation ON <table_name>
  USING (
    workspace_id IN (
      SELECT workspace_id FROM workspace_members WHERE user_id = auth.uid()
    )
  );
```
Key tables:
- `workspaces` (`id`, `name`, `mode` [corporate|personal|agency|b2b|b2c|medtech], `is_regulated`, `brand_voice_json`, `created_at`)
- `workspace_members` (`workspace_id`, `user_id`, `role` [owner|admin|director|analyst|viewer])
- `social_accounts` (`id`, `workspace_id`, `platform`, `handle`, `oauth_status`, `encrypted_tokens`, `last_synced_at`)
- `social_metrics_daily` (`id`, `workspace_id`, `account_id`, `metric_date`, `followers`, `reach`, `impressions`, `engagements`, `is_estimated`, `source`)
- `posts` & `post_metrics` (`id`, `workspace_id`, `account_id`, `format`, `language`, `status`, `published_at`, `clicks`, `leads_attributed`)
- `competitors` & `competitor_snapshots` (`id`, `workspace_id`, `name`, `url`, `public_stats_json`, `swot_json`, `captured_at`)
- `kb_documents` (`id`, `workspace_id`, `title`, `content`, `embedding vector(768)`, `source_type`)
- `ai_agents`, `agent_tasks`, `agent_messages` (11 specialized agents per workspace)
- `content_calendar_items` (`id`, `workspace_id`, `platform`, `scheduled_for`, `status` [draft|pending_approval|approved|scheduled|published])
- `forecasts` (`id`, `workspace_id`, `scenario` [conservative|realistic|optimistic], `horizon_days`, `ci_low`, `ci_high`, `assumptions_json`)
- `mcda_evaluations` (`id`, `workspace_id`, `opportunity_title`, `weights_json`, `scores_json`, `total_score`)
- `leads` (`id`, `workspace_id`, `company_name`, `country`, `fit_score`, `intent_score`, `crm_sync_status`)
- `approval_requests` & `audit_logs` (mandatory human-in-the-loop gate + immutable log)
