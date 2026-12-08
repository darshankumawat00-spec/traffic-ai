
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    demo_mode: bool = True
    database_url: str = "sqlite:///./traffic_ai.db"
    secret_key: str = "dev-only-change-this-secret"
    access_token_minutes: int = 60
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173,https://traffics-ai.infinityfreeapp.com"
    max_upload_mb: int = 250
    upload_dir:str="./uploads"
    yolo_model_path: str = "./ml/models/yolo11n.pt"

    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]


settings = Settings()

