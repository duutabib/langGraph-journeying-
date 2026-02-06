from functools import lru_cache
from typing import Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from env variables.

    Env vars can be set directly or via .env file
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # =====================================
    # API Configurations 
    #======================================
    anthropic_api_key: str = Field(
        ...,
        description="Anthropic API key for Claude models"
    )

    model_name: str = Field(
        default="claude-sonnet-4-20250514",
        description="Model to use for agents",
    )

    max_tokens: int = Field(
        default=4096,
        ge=100, 
        le=200000,
        description="Maximum tokens per response",
    )

    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Model temperature for creativity"
    )

    # ================================================
    # Application Configuration
    # ================================================

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    max_iterations: int = Field(
        default=100, 
        ge=1,
        le=1000,
        description="Maximum graph iterations before termination"
    )

    checkpoint_backend:Literal["memory",
    "postgres", "sqlite"] = "memory"

    postgres_connection_string: str | None = Field(
        default=None,
        description="PostgreSQL connection string for persistent checkpoints"
    )

    #=================================================
    # Rate Limiting 
    #==================================================
    rate_limit_requests_per_minute: int = Field(
        default=50,
        ge=1,
        description="Maximum API requests per minute"
    )

    @field_validator("anthropic_api_key")
    @classmethod
    def validate_api_key(cls, v:str) -> str:
        if not v.startswith("sk-"):
            raise ValueError("Invalid Anthropic API key format")
        return v
    

@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Uses lru_cache to ensure settings are only
    loaded once.
    """
    return Settings()

# Dependency injection container
class Container:
    """ Simple dependency injection container."""
    _instances: dict[str, object] = {}

    @classmethod
    def register(cls, name:str, instance: object) -> None:
        cls._instances[name] = instance

    @classmethod
    def get(cls, name:str) -> object:
        if name not in cls._instances:
            raise KeyError(f"Dependency '{name}' not registered")
        return cls._instances[name]
    
    @classmethod
    def clear(cls) -> None:
        """ Clear all registered instances (useful
        for testing...)"""
        cls._instances.clear()
