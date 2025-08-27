"""Configuration settings for Employee Engagement Pulse."""

from pydantic import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # MongoDB Local Connection
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGO_DB: str = "pulse"
    
    # OpenAI API
    OPENAI_API_KEY: str
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDINGS_MODEL: str = "text-embedding-3-small"
    
    # Slack Integration (COMMENTED OUT - Ready to enable for production)
    # SLACK_BOT_TOKEN: Optional[str] = None
    # SLACK_APP_TOKEN: Optional[str] = None
    # SLACK_SIGNING_SECRET: Optional[str] = None
    # ALLOWED_CHANNELS: Optional[str] = None
    
    # Demo Configuration
    DEMO_MODE: bool = True
    SYNTHETIC_DATA_COUNT: int = 40
    
    # Application Settings
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Global settings instance
settings = Settings()