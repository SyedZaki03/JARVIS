from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central Application Configuration Settings.
    
    Parses environment variables from system env or .env configuration file.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # General
    JARVIS_ENV: str = Field(default="development", description="Environment mode")
    APP_NAME: str = "JARVIS"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = True

    # Server
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # LLM Provider Configuration (Ollama)
    LLM_PROVIDER: str = Field(default="ollama", description="Active LLM provider identifier")
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434", description="Ollama API base URL")
    OLLAMA_MODEL: str = Field(default="llama3.2", description="Default model name for Ollama")
    OLLAMA_CODING_MODEL: str = Field(default="qwen2.5-coder:latest", description="Local model for coding requests")
    OLLAMA_GENERAL_MODEL: str = Field(default="mistral:latest", description="Local model for general responses")

    # Database Configuration (MongoDB)
    MONGODB_URI: Optional[str] = Field(default="", description="MongoDB connection URI string")
    MONGODB_URL: Optional[str] = Field(default="", description="MongoDB connection URL string")
    MONGODB_DATABASE: str = "jarvis_db"

    # Security & Permission Settings
    DEFAULT_PERMISSION_MODE: str = Field(default="strict", description="Permission policy mode")
    ALLOW_DANGEROUS_ACTIONS: bool = Field(default=False, description="Allow dangerous action execution")


settings = Settings()
