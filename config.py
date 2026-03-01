"""
NEXUS — Supply Chain Intelligence Platform
Centralized configuration management with role-based Azure authentication.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration loaded from .env — no API keys stored."""

    # ── Flask ──
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "nexus-dev-secret")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    ENV = os.getenv("FLASK_ENV", "production")

    # ── Database ──
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///nexus.db")
    DB_PATH = BASE_DIR / "nexus.db"

    # ── Azure OpenAI ──
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")

    # ── Azure AI Search ──
    AZURE_SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "")
    AZURE_SEARCH_INDEX = os.getenv("AZURE_SEARCH_INDEX_NAME", "nexus-supply-chain")

    # ── Azure Maps ──
    AZURE_MAPS_CLIENT_ID = os.getenv("AZURE_MAPS_CLIENT_ID", "")
    AZURE_MAPS_SUBSCRIPTION_KEY = os.getenv("AZURE_MAPS_SUBSCRIPTION_KEY", "")

    # ── Azure Speech ──
    AZURE_SPEECH_REGION = os.getenv("AZURE_SPEECH_REGION", "eastus")

    # ── Azure GeoCatalogs ──
    AZURE_GEO_CATALOG_ENDPOINT = os.getenv("AZURE_GEO_CATALOG_ENDPOINT", "")

    # ── Azure Identity ──
    # Set this to the client-id of a user-assigned managed identity.
    # Leave empty to use system-assigned managed identity on the server.
    AZURE_MANAGED_IDENTITY_CLIENT_ID = os.getenv("AZURE_MANAGED_IDENTITY_CLIENT_ID", "")

    # ── Feature Flags ──
    ENABLE_AZURE_OPENAI = os.getenv("ENABLE_AZURE_OPENAI", "false").lower() == "true"
    ENABLE_AZURE_SEARCH = os.getenv("ENABLE_AZURE_SEARCH", "false").lower() == "true"
    ENABLE_AZURE_MAPS = os.getenv("ENABLE_AZURE_MAPS", "false").lower() == "true"
    ENABLE_AZURE_SPEECH = os.getenv("ENABLE_AZURE_SPEECH", "false").lower() == "true"
    USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "true").lower() == "true"


config = Config()

# ── Sanitize process environment ─────────────────────────────────
# python-dotenv loads ALL .env vars into os.environ.  The Azure SDK
# auto-reads AZURE_CLIENT_ID / AZURE_TENANT_ID and mis-interprets them.
# Strip them so the SDK credential chain stays clean.
for _var in ("AZURE_CLIENT_ID", "AZURE_TENANT_ID", "AZURE_CLIENT_SECRET"):
    os.environ.pop(_var, None)


# ── Centralized Azure credential helper ──────────────────────────
_credential = None


def get_azure_credential():
    """Return a shared credential for Azure service authentication.

    Priority:
    1. User-assigned ManagedIdentityCredential (if AZURE_MANAGED_IDENTITY_CLIENT_ID is set)
    2. System-assigned ManagedIdentityCredential (for Azure Container Apps / App Service)
    3. DefaultAzureCredential fallback (for local dev — AzureCLI, PowerShell, etc.)
    """
    global _credential
    if _credential is not None:
        return _credential

    from azure.identity import (
        ChainedTokenCredential,
        DefaultAzureCredential,
        ManagedIdentityCredential,
    )

    mi_client_id = config.AZURE_MANAGED_IDENTITY_CLIENT_ID

    # ── User-assigned managed identity ──
    if mi_client_id:
        print(f"[AzureAuth] Using user-assigned ManagedIdentityCredential "
              f"(client_id={mi_client_id[:8]}\u2026)")
        _credential = ManagedIdentityCredential(client_id=mi_client_id)
        return _credential

    # ── System-assigned MI first, then CLI/PowerShell for local dev ──
    system_mi = ManagedIdentityCredential()          # no client_id → system-assigned
    local_dev = DefaultAzureCredential(
        exclude_managed_identity_credential=True,     # already tried above
        exclude_environment_credential=True,          # no service-principal secrets
        exclude_workload_identity_credential=True,    # not using workload identity
        exclude_interactive_browser_credential=True,  # headless container
        exclude_visual_studio_code_credential=True,
        exclude_shared_token_cache_credential=True,
    )
    _credential = ChainedTokenCredential(system_mi, local_dev)
    print("[AzureAuth] Using ChainedTokenCredential "
          "(system-assigned MI → AzureCLI/PowerShell)")
    return _credential
