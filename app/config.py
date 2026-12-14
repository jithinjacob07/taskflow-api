import os


class Settings:
    """App settings read from environment variables (12-factor style)."""

    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./taskflow.db")
        self.app_name = os.getenv("APP_NAME", "TaskFlow API")
        self.app_version = os.getenv("APP_VERSION", "dev")
        self.environment = os.getenv("ENVIRONMENT", "local")


settings = Settings()
