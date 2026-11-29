"""
app/config.py  –  ForestGuard AI backend configuration
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Auth
    SECRET_KEY: str = "forestguard-secret-key-change-in-production-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # MongoDB
    MONGO_URL: Optional[str] = None
    MONGO_DB: str = "forestguard"

    # Google Earth Engine
    GEE_PROJECT: Optional[str] = None
    GEE_SERVICE_ACCOUNT: Optional[str] = None
    GEE_KEY_FILE: Optional[str] = None

    # App
    DEBUG: bool = False
    CORS_ORIGINS: str = "*"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
