# app/settings.py
from typing import List
from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    APP_NAME: str = "property-embedding-api"
    API_V1_STR: str = "/api"
    DB_URL: str = "sqlite+aiosqlite:///./property.db"

    # Embedding model settings
    EMBEDDING_BACKEND: str = "minhash"  # "minhash" | "sentence-transformers"
    SENTENCE_MODEL_NAME: str = "all-MiniLM-L6-v2"

    # CORS / Rasa
    ALLOW_ORIGINS: List[str] = ["*"]

    # Pydantic v2 settings configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",           # <-- this line is the key
        case_sensitive=False,   
    )

settings = Settings()
