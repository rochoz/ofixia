

import re
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_SECRET_KEY_LENGTH = 32
RATE_LIMIT_PATTERN = re.compile(r"^(?P<count>[1-9]\d*)/(second|minute|hour|day)$")


class Settings(BaseSettings):
    project_name: str = "Bootcamp Python Backend API"
    project_description: str = "Base técnica inicial para el proyecto final."
    database_url: str
    test_database_url: str | None = None
    secret_key: str
    algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=60, gt=0)
    rate_limit_login: str = "5/minute"
    rate_limit_registro: str = "3/hour"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < MIN_SECRET_KEY_LENGTH:
            raise ValueError(
                f"SECRET_KEY debe tener al menos {MIN_SECRET_KEY_LENGTH} caracteres."
            )
        return value

    @field_validator("rate_limit_login", "rate_limit_registro")
    @classmethod
    def validate_rate_limit_format(cls, value: str) -> str:
        cleaned = value.strip()
        if not RATE_LIMIT_PATTERN.fullmatch(cleaned):
            raise ValueError(
                "El límite de solicitudes debe tener el formato '<entero positivo>/<second|minute|hour|day>'."
            )
        return cleaned


settings = Settings()
