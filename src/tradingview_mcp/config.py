"""Konfigurasi server TradingView MCP.

Semua nilai dapat diubah lewat environment variable berawalan ``TVMCP_``
atau lewat file ``.env``.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Pengaturan aplikasi."""

    model_config = SettingsConfigDict(
        env_prefix="TVMCP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    server_name: str = Field(default="tradingview-mcp", description="Nama server MCP.")
    log_level: str = Field(default="INFO", description="Level logging.")

    default_screener: str = Field(default="america", description="Screener default.")
    default_exchange: str = Field(default="NASDAQ", description="Exchange default.")
    default_interval: str = Field(default="1d", description="Interval default.")

    request_timeout: float = Field(default=15.0, gt=0, description="Timeout request (detik).")
    max_symbols: int = Field(default=25, ge=1, le=100, description="Maks simbol per request.")
    screener_limit: int = Field(default=50, ge=1, le=500, description="Maks baris hasil screener.")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Ambil instance Settings (di-cache)."""
    return Settings()
