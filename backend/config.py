"""
Backend configuration — loads from .env via pydantic-settings.
The API key is NEVER exposed to the frontend.
"""
from pydantic_settings import BaseSettings
from pydantic import field_validator
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    # NVIDIA API
    nvidia_api_key: str
    nemotron_model: str = "nvidia/nemotron-3-super-120b-a12b"
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"

    # Database
    database_url: str = "sqlite:///./data/nemotron.db"

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:5173"

    # File limits
    max_upload_size_mb: int = 50
    max_project_size_mb: int = 100

    # RAG
    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k_chunks: int = 5
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Security
    secret_key: str = "nemotron-ai-studio-secret"
    allowed_origins: str = "http://localhost:5173,http://localhost:3000"

    # Logging
    log_level: str = "INFO"

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def max_project_bytes(self) -> int:
        return self.max_project_size_mb * 1024 * 1024

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
