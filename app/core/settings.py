"""Centralised, environment-driven application settings.

All configuration is read once at import time via :func:`get_settings` (cached),
so the rest of the codebase never touches ``os.environ`` directly. This keeps the
system configurable per environment and easy to test (override the cache).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed application settings loaded from environment / ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application ---
    app_name: str = "DDR AI Builder"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # --- Server ---
    host: str = "0.0.0.0"
    port: int = 8000

    # --- LLM provider (LangChain) ---
    # Switchable backend: "openai" | "anthropic" (Claude).
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o"
    # Generic key (used as a fallback for the selected provider).
    llm_api_key: str = ""
    # Provider-specific keys; take precedence over ``llm_api_key`` when set.
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    llm_base_url: str | None = None
    llm_temperature: float = 0.0
    llm_max_retries: int = 3
    llm_timeout_seconds: int = 120
    # Reasoning effort for OpenAI reasoning models (e.g. gpt-5.x): one of
    # "minimal" | "low" | "medium" | "high". Lower is faster/cheaper. Leave
    # blank to let the provider use its default (only sent for OpenAI).
    llm_reasoning_effort: str = ""
    # Max number of concurrent LLM calls for the scatter-gather reasoner. The
    # per-area observations are independent, so they are fanned out and awaited
    # together; this bounds the fan-out to stay within provider rate limits.
    llm_max_concurrency: int = 8
    # Default model per provider, used when ``llm_model`` is left at its default.
    openai_default_model: str = "gpt-4o"
    anthropic_default_model: str = "claude-sonnet-4-20250514"

    @field_validator("llm_base_url", mode="before")
    @classmethod
    def _normalise_llm_base_url(cls, value: str | None) -> str | None:
        """Treat blank or comment-only base URL values as unset.

        This prevents copied ``.env`` inline comments such as
        ``LLM_BASE_URL= # optional`` from becoming the actual endpoint.
        """
        if value is None:
            return None
        cleaned = str(value).strip()
        if not cleaned or cleaned.startswith("#"):
            return None
        return cleaned

    def resolved_api_key(self) -> str:
        """Return the API key for the configured provider."""
        provider = self.llm_provider.lower()
        if provider == "anthropic":
            return self.anthropic_api_key or self.llm_api_key
        return self.openai_api_key or self.llm_api_key

    def resolved_model(self) -> str:
        """Return the model name for the configured provider."""
        provider = self.llm_provider.lower()
        if self.llm_model and self.llm_model != "gpt-4o":
            return self.llm_model
        if provider == "anthropic":
            return self.anthropic_default_model
        return self.openai_default_model

    # --- OCR ---
    tesseract_cmd: str | None = None
    ocr_enabled: bool = True
    ocr_min_text_chars: int = 40

    # --- Storage ---
    data_dir: Path = Field(default=Path("data"))

    # ------------------------------------------------------------------ #
    # Derived data sub-directories
    # ------------------------------------------------------------------ #
    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def extracted_text_dir(self) -> Path:
        return self.data_dir / "extracted_text"

    @property
    def extracted_images_dir(self) -> Path:
        return self.data_dir / "extracted_images"

    @property
    def inspection_images_dir(self) -> Path:
        return self.extracted_images_dir / "inspection"

    @property
    def thermal_images_dir(self) -> Path:
        return self.extracted_images_dir / "thermal"

    @property
    def intermediate_json_dir(self) -> Path:
        return self.data_dir / "intermediate_json"

    @property
    def generated_reports_dir(self) -> Path:
        return self.data_dir / "generated_reports"

    def ensure_directories(self) -> None:
        """Create all data sub-directories if they do not yet exist."""
        for directory in (
            self.uploads_dir,
            self.extracted_text_dir,
            self.inspection_images_dir,
            self.thermal_images_dir,
            self.intermediate_json_dir,
            self.generated_reports_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()
