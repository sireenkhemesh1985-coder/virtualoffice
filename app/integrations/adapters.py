"""Modular external integration adapters with honest status reporting and zero fabricated telemetry."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

from app.db.database import utc_now

IntegrationStatus = Literal["connected", "disconnected", "unavailable", "demo_sandbox"]


@dataclass
class IntegrationSpec:
    id: str
    name: str
    category: str
    auth_type: str
    env_vars: tuple[str, ...]
    official_docs: str
    mcp_supported: bool = False
    is_demo_sandbox: bool = False

    def evaluate_status(self) -> dict[str, object]:
        present = [v for v in self.env_vars if os.getenv(v)]
        if self.is_demo_sandbox:
            status: IntegrationStatus = "demo_sandbox"
            details = "Sandbox adapter active; no external mutations performed."
        elif len(present) == len(self.env_vars) and self.env_vars:
            status = "connected"
            details = f"Server-side credentials configured ({len(present)}/{len(self.env_vars)} env vars)."
        elif present:
            status = "unavailable"
            missing = [v for v in self.env_vars if v not in present]
            details = f"Partial credentials; missing: {', '.join(missing)}."
        else:
            status = "disconnected"
            details = f"Not configured. Required server env: {', '.join(self.env_vars)}."

        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "auth_type": self.auth_type,
            "status": status,
            "mcp_supported": self.mcp_supported,
            "official_docs": self.official_docs,
            "details": details,
            "last_checked_at": utc_now(),
        }


INTEGRATION_REGISTRY: list[IntegrationSpec] = [
    IntegrationSpec(
        id="apollo",
        name="Apollo.io",
        category="Lead Generation & Enrichment",
        auth_type="API Key (Server-Side)",
        env_vars=("APOLLO_API_KEY",),
        official_docs="https://apolloio.github.io/apollo-api-docs/",
    ),
    IntegrationSpec(
        id="linkedin",
        name="LinkedIn Marketing & Pages API",
        category="Social & Paid B2B",
        auth_type="OAuth 2.0",
        env_vars=("LINKEDIN_ACCESS_TOKEN", "LINKEDIN_ORG_ID"),
        official_docs="https://learn.microsoft.com/en-us/linkedin/marketing/",
    ),
    IntegrationSpec(
        id="meta_graph",
        name="Meta Graph API (Instagram & Facebook)",
        category="Social & Paid Media",
        auth_type="OAuth 2.0 / System User Token",
        env_vars=("META_ACCESS_TOKEN", "META_PAGE_ID"),
        official_docs="https://developers.facebook.com/docs/graph-api/",
    ),
    IntegrationSpec(
        id="ga4",
        name="Google Analytics 4",
        category="Analytics & Attribution",
        auth_type="Service Account / OAuth 2.0",
        env_vars=("GA4_PROPERTY_ID", "GOOGLE_APPLICATION_CREDENTIALS"),
        official_docs="https://developers.google.com/analytics/devguides/reporting/data/v1",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="gsc",
        name="Google Search Console",
        category="SEO & Search Visibility",
        auth_type="Service Account / OAuth 2.0",
        env_vars=("GSC_SITE_URL", "GOOGLE_APPLICATION_CREDENTIALS"),
        official_docs="https://developers.google.com/webmaster-tools",
    ),
    IntegrationSpec(
        id="google_ads",
        name="Google Ads API",
        category="Paid Search & Attribution",
        auth_type="OAuth 2.0 + Developer Token",
        env_vars=("GOOGLE_ADS_DEVELOPER_TOKEN", "GOOGLE_ADS_CUSTOMER_ID"),
        official_docs="https://developers.google.com/google-ads/api/docs/start",
    ),
    IntegrationSpec(
        id="gmail",
        name="Gmail API",
        category="Outbound & Sales Comms",
        auth_type="OAuth 2.0 (Approval-Gated)",
        env_vars=("GMAIL_CLIENT_ID", "GMAIL_REFRESH_TOKEN"),
        official_docs="https://developers.google.com/gmail/api",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="google_drive",
        name="Google Drive API",
        category="Knowledge & Asset Storage",
        auth_type="Service Account / OAuth 2.0",
        env_vars=("GOOGLE_DRIVE_FOLDER_ID", "GOOGLE_APPLICATION_CREDENTIALS"),
        official_docs="https://developers.google.com/drive/api",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="canva",
        name="Canva Connect API",
        category="Creative & Design",
        auth_type="OAuth 2.0 / MCP",
        env_vars=("CANVA_CLIENT_ID", "CANVA_ACCESS_TOKEN"),
        official_docs="https://www.canva.dev/docs/connect/",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="supabase",
        name="Supabase (PostgreSQL + Auth)",
        category="Database & Cloud Persistence",
        auth_type="Service Role Key (Server-Side)",
        env_vars=("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"),
        official_docs="https://supabase.com/docs",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="n8n",
        name="n8n Workflow Automation",
        category="Automation & Webhooks",
        auth_type="API Key / Webhook Secret",
        env_vars=("N8N_BASE_URL", "N8N_API_KEY"),
        official_docs="https://docs.n8n.io/api/",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="metricool",
        name="Metricool MCP & Social Analytics API",
        category="Social Media Intelligence",
        auth_type="API Token + Blog/User ID (MCP)",
        env_vars=("METRICOOL_API_TOKEN", "METRICOOL_USER_ID", "METRICOOL_BLOG_ID"),
        official_docs="https://help.metricool.com/how-to-connect-metricools-mcp-eqp9h",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="gemini_media",
        name="Google Gemini API (Text, Imagen / Nano Banana & Veo)",
        category="AI Strategy, Image & Video Generation",
        auth_type="API Key (Server-Side)",
        env_vars=("GEMINI_API_KEY",),
        official_docs="https://ai.google.dev/",
        mcp_supported=True,
    ),
    IntegrationSpec(
        id="youtube_analytics",
        name="YouTube Data & Analytics API",
        category="Video Retention & Channel Analytics",
        auth_type="OAuth 2.0 / API Key",
        env_vars=("YOUTUBE_API_KEY",),
        official_docs="https://developers.google.com/youtube/analytics",
    ),
    IntegrationSpec(
        id="elevenlabs",
        name="ElevenLabs Voice AI & Dubbing API",
        category="Multilingual Voiceover & Audio",
        auth_type="API Key (Server-Side)",
        env_vars=("ELEVENLABS_API_KEY",),
        official_docs="https://elevenlabs.io/docs/",
    ),
    IntegrationSpec(
        id="apify",
        name="Apify Competitor & Industry Research",
        category="Authorized Public Web & Competitor Signals",
        auth_type="API Token (Server-Side)",
        env_vars=("APIFY_API_TOKEN",),
        official_docs="https://docs.apify.com/",
        mcp_supported=True,
    ),
]


def get_all_integration_statuses() -> list[dict[str, object]]:
    """Evaluate and return honest runtime status for all 16 external adapters."""
    return [spec.evaluate_status() for spec in INTEGRATION_REGISTRY]
