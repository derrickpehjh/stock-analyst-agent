from __future__ import annotations
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = Field("", description="OpenAI API key (optional for MCP server)")
    openai_model: str = Field("gpt-4o-mini", description="OpenAI model")
    max_tool_rounds: int = Field(4, description="Max tool-calling turns per request")
    disabled_tools: List[str] = Field(default_factory=list, description="Tools to disable")
    log_level: str = Field("info", description="Log level for structlog")
    port: int = Field(8000, description="Server port")
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[arg-type]
