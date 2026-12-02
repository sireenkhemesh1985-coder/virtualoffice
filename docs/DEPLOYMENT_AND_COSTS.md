# Deployment, API Requirements & Operating Costs

## 1. API Requirements (Server-Side Only)
All credentials are read strictly from server-side environment variables (`.env`) and are **never** exposed to the frontend.
- **LLM Execution (Optional)**: `GEMINI_API_KEY` (uses `gemini-2.5-flash` by default) or `OPENAI_API_KEY` (`gpt-4o-mini`). Without an LLM key, the orchestrator runs in `deterministic_kb` mode grounded strictly in the company Knowledge Base.
- **External Integrations**: See `app/integrations/adapters.py` for the required env vars per adapter (Apollo, LinkedIn, Meta Graph, GA4, GSC, Google Ads, Gmail, Google Drive, Canva, Supabase, n8n).

## 2. Operating Cost Estimates
- `deterministic_kb` mode: **$0.00 / mission**.
- `gemini-2.5-flash` (`$0.15 / 1M` input tokens, `$0.60 / 1M` output tokens): ~25k–40k total tokens across 12 agents ≈ **$0.01 – $0.02 per full mission**.
- `gpt-4o-mini` (`$0.15 / 1M` input, `$0.60 / 1M` output): ≈ **$0.01 – $0.02 per full mission**.
- All token counts and estimated USD costs are persisted per task in `api_usage_logs`.

## 3. Production Deployment
- Run behind HTTPS reverse proxy (Nginx / Caddy / Cloud Run) with `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- For multi-instance cloud persistence, apply `docs/DATABASE_SCHEMA.sql` to Supabase PostgreSQL and configure `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`.
