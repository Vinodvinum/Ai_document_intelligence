from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Document Intelligence Engine"
    log_level: str = "INFO"

    llm_provider: Literal["auto", "openai", "deepseek", "ollama", "mock"] = "auto"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    deepseek_api_key: str | None = None
    deepseek_model: str = "deepseek-chat"
    deepseek_base_url: str = "https://api.deepseek.com"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    ollama_enabled: bool = False

    extraction_temperature: float = 0.0
    max_retries: int = Field(default=2, ge=0, le=8)
    chunk_size: int = Field(default=3500, ge=500)
    chunk_overlap: int = Field(default=250, ge=0)
    max_llm_chars: int = Field(default=18000, ge=1000)

    ocr_enabled: bool = True
    min_pdf_text_chars: int = Field(default=80, ge=0)
    max_pages_ocr: int = Field(default=10, ge=1, le=200)

    upload_max_mb: int = Field(default=50, ge=1, le=500)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
