from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "TicketVault API"
    DATABASE_URL: str = "postgresql+psycopg2://ticketvault:ticketvault123@postgres:5432/ticketvault"
    SECRET_KEY: str = "espe-ticketvault-jwt-secret-key-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    OTEL_SERVICE_NAME: str = "ticketvault-backend"
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://otel-collector:4318"
    OTEL_ENABLED: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
