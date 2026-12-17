"""Runtime settings loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


class ConfigError(Exception):
    """Raised when a required setting is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    vector_store_id: str | None
    zendesk_base_url: str
    locale: str
    max_articles: int
    output_dir: Path
    chunk_size_tokens: int
    chunk_overlap_tokens: int
    upload_workers: int
    github_token: str | None
    gist_id: str | None


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


def load_settings() -> Settings:
    # values already set in the environment (for example docker run -e) take precedence over .env.
    load_dotenv(override=False)

    # the task's sample command uses API_KEY, so accept it as a fallback.
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("API_KEY")
    if not api_key:
        raise ConfigError("OPENAI_API_KEY (or API_KEY) is not set")

    return Settings(
        openai_api_key=api_key,
        vector_store_id=os.getenv("VECTOR_STORE_ID") or None,
        zendesk_base_url=os.getenv("ZENDESK_BASE_URL", "https://support.optisigns.com").rstrip("/"),
        locale=os.getenv("ZENDESK_LOCALE", "en-us"),
        max_articles=_int_env("MAX_ARTICLES", 0),
        output_dir=Path(os.getenv("OUTPUT_DIR", "articles")),
        chunk_size_tokens=_int_env("CHUNK_SIZE_TOKENS", 800),
        chunk_overlap_tokens=_int_env("CHUNK_OVERLAP_TOKENS", 400),
        upload_workers=max(1, _int_env("UPLOAD_WORKERS", 8)),
        github_token=os.getenv("GITHUB_TOKEN") or None,
        gist_id=os.getenv("GIST_ID") or None,
    )
