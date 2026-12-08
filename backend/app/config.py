from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore", case_sensitive=False)

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = ""
    migration_database_url: str = ""
    expected_database_host: str = ""
    expected_database_name: str = ""
    jwt_secret_key: str = ""
    access_token_expire_minutes: int = 20
    cors_origins: str = "http://localhost:5173"
    allowed_hosts: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        return [value.strip() for value in self.cors_origins.split(",") if value.strip()]

    @property
    def allowed_host_list(self) -> list[str]:
        return [value.strip() for value in self.allowed_hosts.split(",") if value.strip()]

    def validate_runtime(self) -> None:
        if not self.database_url:
            raise RuntimeError("DATABASE_URL must be configured.")
        if len(self.jwt_secret_key) < 32:
            raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters.")
        if self.environment == "production":
            if not self.expected_database_host or not self.expected_database_name:
                raise RuntimeError("Set explicit expected database host and name.")
            url = make_url(self.database_url)
            if (
                url.host != self.expected_database_host
                or url.database != self.expected_database_name
            ):
                raise RuntimeError("Configured database does not match the deployment target.")
            if not self.allowed_host_list or "*" in self.allowed_host_list:
                raise RuntimeError("Set explicit ALLOWED_HOSTS values in production.")
            if not self.cors_origin_list:
                raise RuntimeError("Set explicit CORS_ORIGINS values in production.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
