"""
config.py — Centralized configuration management.

WHY: Instead of reading os.environ["GROQ_API_KEY"] in 10 different files,
we define all settings ONCE here. If a key name changes, we fix it in
one place. Pydantic validates types at startup — catches missing keys
immediately rather than failing silently at runtime.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # --- LLM ---
    groq_api_key: str = Field(..., env="GROQ_API_KEY")
    groq_model_name: str = Field(
        default="llama-3.1-8b-instant",
        env="GROQ_MODEL_NAME"
    )

    # --- Embeddings ---
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        env="EMBEDDING_MODEL"
    )

    # --- ChromaDB ---
    chroma_persist_dir: str = Field(
        default="./chroma_store",
        env="CHROMA_PERSIST_DIR"
    )
    chroma_collection_name: str = Field(
        default="codesensei_collection",
        env="CHROMA_COLLECTION_NAME"
    )

    # --- API Server ---
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    debug: bool = Field(default=True, env="DEBUG")

    class Config:
        env_file = ".env"          # Load from .env file
        env_file_encoding = "utf-8"
        extra = "ignore"           # Ignore unknown env vars


# Single instance — import this everywhere
settings = Settings()