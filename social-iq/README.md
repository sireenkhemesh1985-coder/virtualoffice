# SOCIAL IQ — AI-Powered Social Media Intelligence & Growth Platform

Multi-tenant enterprise platform for evidence-based social media analytics, competitor intelligence, AI strategy, multilingual content creation, predictive modeling, and human-governed publishing.

## Documentation
- [PRD.md](./PRD.md) — Product Requirements Document
- [ARCHITECTURE.md](./ARCHITECTURE.md) — System Architecture, PostgreSQL Schema & RLS Policies
- [API_INTEGRATIONS.md](./API_INTEGRATIONS.md) — OAuth 2.0 & API Feasibility Matrix
- [ROADMAP.md](./ROADMAP.md) — Navigation, Design System & Phased Implementation Plan

## Environment Setup
1. Copy `.env.example` to `.env.local` (frontend) and `.env` (FastAPI analytics service).
2. Configure Supabase URL/Keys, PostgreSQL + `pgvector`, Gemini API key, and authorized OAuth 2.0 client credentials.
3. Run database migrations and start the Next.js frontend and FastAPI analytics backend.
