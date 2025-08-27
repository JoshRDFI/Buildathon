"""Configuration settings for Inbox Triage Assistant."""

from pydantic import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Demo Configuration
    DEMO_MODE: bool = True
    SYNTHETIC_EMAIL_COUNT: int = 200
    
    # Gmail Integration (COMMENTED OUT - Ready to enable for production)
    # GMAIL_CLIENT_ID: str = ""
    # GMAIL_CLIENT_SECRET: str = ""
    # GMAIL_SCOPES: List[str] = [
    #     "https://www.googleapis.com/auth/gmail.readonly",
    #     "https://www.googleapis.com/auth/gmail.modify"
    # ]
    
    # Clustering Configuration
    MIN_CLUSTERS: int = 3
    MAX_CLUSTERS: int = 8
    CLUSTER_SIMILARITY_THRESHOLD: float = 0.3
    
    # Application Settings
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()