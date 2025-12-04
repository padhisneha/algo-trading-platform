"""
Configuration management using pydantic-settings
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Environment
    ENV: str = "development"
    DEBUG: bool = True
    
    # Firebase
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-key.json"
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_TITLE: str = "Algo Trading Platform"
    API_VERSION: str = "1.0.0"
    
    # Security
    ENCRYPTION_KEY: str
    
    # API Keys
    ANTHROPIC_API_KEY: Optional[str] = None
    ZERODHA_API_KEY: Optional[str] = None
    ZERODHA_API_SECRET: Optional[str] = None
    ANGEL_API_KEY: Optional[str] = None
    ANGEL_CLIENT_ID: Optional[str] = None
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # Data Storage
    DATA_DIR: str = "./data/market_data"
    LOGS_DIR: str = "./logs"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get settings instance"""
    return settings