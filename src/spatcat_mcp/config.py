"""Server configuration loaded from environment variables or a .env file.

Every field can be overridden by an environment variable of the same name
(upper- or lower-case). Copy `.env.example` to `.env` for local development.
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """MCP server settings. Override any field via environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Transport ─────────────────────────────────────────────────────────────
    # "stdio"           — local subprocess (Claude Desktop / Claude Code / Zed)
    # "streamable-http" — remote HTTP server (containers, cloud deploys)
    #
    # NOTE: app.py also auto-selects HTTP when a platform injects DATABRICKS_APP_PORT
    # or PORT, so you usually do NOT need to set this on a cloud host.
    mcp_transport: str = "stdio"
    mcp_host: str = "0.0.0.0"
    mcp_port: int = 8000

    # Public USGS HTTPS defaults; operators can override via environment/.env.
    spatcat_catalog_url: str = "https://fort.usgs.gov/spatcat-api"
    spatcat_analysis_url: str = "https://fort.usgs.gov/spatcat-analysis"
    spatcat_catalog_token: SecretStr = SecretStr("")
    spatcat_analysis_token: SecretStr = SecretStr("")
    spatcat_timeout_seconds: float = Field(default=60, ge=1, le=300)
    # Shared by direct map-provider and NLDI requests; not Catalog/Analysis.
    spatcat_provider_tls_trust: Literal["default", "system"] = "default"

    # ── Dataset API keys ──────────────────────────────────────────────────────
    # Add a typed field for each API key your tools need, then read it from
    # `settings.<field>` in your tool. Document the matching env var in
    # `.env.example`. Example:
    #
    #   example_api_key: str = ""   # ← set EXAMPLE_API_KEY in the environment


settings = Settings()
