from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Chat with PDF"
    app_env: str = "development"
    api_prefix: str = ""

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/chat_with_pdf"

    upload_dir: Path = Path("data/pdfs")

    groq_api_key: str = ""
    groq_model: str = "llama3-8b-8192"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    frontend_origin: str = "http://localhost:5173"

    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 5

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
