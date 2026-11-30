from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    cors_origins: str = "http://localhost:4200,http://localhost:5173"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = "dev-secret-change-me"
    resend_api_key: str = ""
    resend_from_email: str = "JNVP Alumni <noreply@jnvpalairalumni.org>"

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def use_supabase(self) -> bool:
        return bool(
            self.supabase_url
            and self.supabase_service_role_key
            and "your-project" not in self.supabase_url
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
