"""Server-side configuration, RBAC roles, and LLM cost policies."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SKILLS_DIR = BASE_DIR / ".agents" / "skills"
SCHEMA_PATH = BASE_DIR / "docs" / "DATABASE_SCHEMA.sql"

load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Application settings loaded strictly from server-side environment variables."""

    db_path: Path = DATA_DIR / "command_center.db"
    gemini_api_key: str = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    openai_api_key: str = os.getenv("OPENAI_API_KEY") or ""
    default_gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    default_openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    max_retries: int = int(os.getenv("AGENT_MAX_RETRIES", "2"))

    @property
    def llm_provider(self) -> str:
        if self.gemini_api_key:
            return "gemini"
        if self.openai_api_key:
            return "openai"
        return "none"

    @property
    def execution_mode(self) -> str:
        return "live_llm" if self.llm_provider != "none" else "deterministic_kb"


settings = Settings()

# Approximate USD per 1M tokens for transparent API cost monitoring
MODEL_COSTS_PER_1M_TOKENS: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.10, 0.40),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.5-pro": (1.25, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "deterministic-kb": (0.0, 0.0),
}

# Role-based access control permissions
RBAC_ROLES: dict[str, set[str]] = {
    "admin": {
        "missions:create",
        "missions:read",
        "kb:write",
        "kb:read",
        "approvals:decide",
        "approvals:read",
        "campaigns:write",
        "crm:write",
        "integrations:manage",
        "audit:read",
    },
    "marketing_director": {
        "missions:create",
        "missions:read",
        "kb:write",
        "kb:read",
        "approvals:decide",
        "approvals:read",
        "campaigns:write",
        "crm:write",
        "audit:read",
    },
    "analyst": {
        "missions:create",
        "missions:read",
        "kb:read",
        "approvals:read",
        "audit:read",
    },
    "viewer": {
        "missions:read",
        "kb:read",
        "approvals:read",
    },
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate API cost in USD from token counts."""
    in_rate, out_rate = MODEL_COSTS_PER_1M_TOKENS.get(model, (0.50, 1.50))
    return round((prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000, 6)
