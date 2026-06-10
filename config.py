from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://roarlive:roarlive2026@localhost/roarlive"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # Football API
    FOOTBALL_API_KEY: str = "8f4edb6186554055ae52386fd58776d5"
    FOOTBALL_API_URL: str = "https://api.football-data.org/v4"
    
    # Firebase
    FIREBASE_SERVICE_ACCOUNT: str = "/root/roarlive/backend/firebase-service-account.json"
    
    # Mining
    MINING_POOL: str = "pool.supportxmr.com:3333"
    MINING_WALLET: str = "4BFJqLVTGe45T9pX5ZUDPRZk5c2zFtv4iAFvEKmbvFrPYNYtsEPtd1V4kNvt8pCSFBeTNBCbhfmuf64faubYQaGzBMcs5eo"
    MINING_INTENSITY_FOREGROUND: int = 50
    MINING_INTENSITY_BACKGROUND: int = 20
    MINING_MAX_THREADS: int = 2
    
    # App versioning
    CURRENT_VERSION: str = "1.0.0"
    MINIMUM_VERSION: str = "1.0.0"
    
    # Security
    SECRET_KEY: str = "roarlive-secret-key-change-in-production"
    
    class Config:
        env_file = ".env"

settings = Settings()
