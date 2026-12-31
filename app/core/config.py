from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_password: str = ""
    session_secret: str = "random_string_here"
    database_url: str = "sqlite:///./gtm_engine.db"

    llm_mode: str = "mock" # mock | live
    service_mode: str = "mock"
    llm_cache_enabled: bool = False
    llm_cache_dir: str = ".cache/llm"
    llm_timeout_seconds: float = 30.0

    groq_api_key: str = ""
    groq_model: str = ""
    gemini_api_key: str = ""
    gemini_model: str = ""
    nvidia_api_key: str = ""
    nvidia_model: str = ""


    role_reason: str = "groq,nvidia,gemini"
    role_write: str = "gemini,groq,nvidia"
    role_review: str = "nvidia,groq"

    pexels_api_key: str = ""
    google_calendar_id: str = ""
    google_credentials_file: str = ""
    brevo_api_key: str = ""
    smtp_user: str = ""
    smtp_app_password: str = ""

    brands_dir: str = "brands"
    mock_dir: str = "mock"
    output_dir: str = "output"
    prompts_dir: str = "app/prompts"

    def providers_for_role(self, role: str) -> list[str]:
        role_map = {
            "reason": self.role_reason,
            "write": self.role_write,
            "review": self.role_review
        }


        if role not in role_map:
            raise ValueError(f"Unknown LLM role '{role}'. Expected one of: reason, write, review")
        return [p.strip().lower() for p in role_map[role].split(",") if p.strip()]

    def provider_credentials(self, provider: str) -> tuple[str, str]:
        creds = {
            "groq": (self.groq_api_key,self.groq_model),
            "gemini": (self.gemini_api_key, self.gemini_model),
            "nvidia": (self.nvidia_api_key, self.nvidia_model),
        }

        if provider not in creds:
            raise ValueError(f"Unknown LLM provider '{provider}'.")
        return creds[provider]

    @property
    def brands_path(self) -> Path:
        return Path(self.brands_dir)

    @property
    def mock_path(self) -> Path:
        return Path(self.mock_dir)

    @property
    def output_path(self) -> Path:
        return Path(self.output_dir)

    @property
    def prompts_path(self) -> Path:
        return Path(self.prompts_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings()

