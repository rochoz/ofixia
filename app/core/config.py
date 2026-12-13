

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "Bootcamp Python Backend API"
    project_description: str = "Base técnica inicial para el proyecto final."
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    rate_limit_login: str = "5/minute"
    rate_limit_registro: str = "3/hour"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
