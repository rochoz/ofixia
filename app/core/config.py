

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "Bootcamp Python Backend API"
    project_description: str = "Base técnica inicial para el proyecto final."
    database_url: str = "postgresql+psycopg://app:app@db:5432/app"
    secret_key: str = "change-me-in-env"
    algorithm: str = "HS256"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
