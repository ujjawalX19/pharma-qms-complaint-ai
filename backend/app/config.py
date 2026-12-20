"""Application settings, loaded from environment / .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database -------------------------------------------------------
    database_url: str = (
        "postgresql+psycopg2://aivoa:aivoa@localhost:5433/aivoa_complaints"
    )

    # --- Groq LLM -------------------------------------------------------
    # Create a key at https://console.groq.com and put it in backend/.env
    groq_api_key: str = ""

    # The assignment names gemma2-9b-it, which Groq has decommissioned.
    # See README > Model selection. Override with GROQ_MODEL.
    groq_model: str = "openai/gpt-oss-120b"
    groq_temperature: float = 0.0

    # When no API key is present the agent falls back to a deterministic
    # rule-based extractor so the full workflow stays runnable offline.
    @property
    def llm_enabled(self) -> bool:
        return bool(self.groq_api_key.strip())

    # --- Uploads --------------------------------------------------------
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB, per the reference UI
    allowed_extensions: tuple[str, ...] = (".pdf", ".docx", ".txt", ".eml")

    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )


settings = Settings()
