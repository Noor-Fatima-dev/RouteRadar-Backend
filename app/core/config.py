from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./dev.db"  # override with Postgres (Aiven/Neon) in .env
    JWT_SECRET: str = "dev-only-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = 720
    CORS_ORIGINS: str = "http://localhost:3000"  # comma separated
    LIVE_SECONDS: int = 30
    MAX_ACCURACY_M: float = 50
    APPROACH_RADIUS_M: float = 500
    HISTORY_RETENTION_DAYS: int = 3

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
