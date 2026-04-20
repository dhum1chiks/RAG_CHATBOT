"""
Configuration settings for Smart Farming Assistant
"""
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List
import os


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False
    )
    
    # Application settings
    app_name: str = "Smart Farming Assistant"
    debug: bool = False
    log_level: str = "INFO"
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database settings
    database_url: str = "sqlite:///./data/crm/farming_assistant.db"
    vector_db_path: str = "./data/vector_db"
    
    # Model settings
    llm_model_path: str = "./models/mistral-7b-instruct.gguf"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Document settings
    documents_path: str = "./data/documents"
    chunk_size: int = 512
    chunk_overlap: int = 50
    
    # API settings
    openweather_api_key: Optional[str] = None
    commodity_api_key: Optional[str] = None
    
    # Performance settings
    max_concurrent_sessions: int = 10
    llm_context_window: int = 4096
    vector_search_top_k: int = 3
    tool_timeout_seconds: int = 5
    
    # Security settings
    session_timeout_minutes: int = 60
    rate_limit_per_minute: int = 30
    encryption_key: Optional[str] = None
    
    # Cache settings
    redis_url: Optional[str] = None
    cache_ttl_minutes: int = 15
    
    # Logging settings
    log_file_path: str = "./logs/farming_assistant.log"
    log_max_size_mb: int = 100
    log_backup_count: int = 5
    
    # Monitoring settings
    metrics_enabled: bool = True
    health_check_interval: int = 30
        
    def create_directories(self) -> None:
        """Create necessary directories if they don't exist"""
        directories = [
            os.path.dirname(self.database_url.replace("sqlite:///", "")),
            self.vector_db_path,
            self.documents_path,
            os.path.dirname(self.llm_model_path),
            os.path.dirname(self.log_file_path),
        ]
        
        for directory in directories:
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)


# Global settings instance
settings = Settings()