from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://books:books@localhost:5432/books_catalog"
    log_level: str = "INFO"
    sql_echo: bool = False
    log_file: str = "logs/app.log"
    log_file_max_bytes: int = 5_000_000
    log_file_backup_count: int = 5


settings = Settings()
