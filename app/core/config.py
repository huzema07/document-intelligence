from pydantic_settings import BaseSettings
from pathlib import Path
import os


class Settings(BaseSettings):
    # API Settings
    api_title: str = "Document Intelligence API"
    api_version: str = "1.0.0"
    debug: bool = True

    # File Storage
    upload_dir: Path = Path("uploads")
    vector_db_dir: Path = Path("vector_db")
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    allowed_extensions: list = ["pdf", "jpg", "jpeg", "png"]

    # AI Settings
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 512
    chunk_overlap: int = 50

    # Vector DB
    vector_db_path: str = "vector_db/faiss_index"
    vector_db_metadata_path: str = "vector_db/metadata.json"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

# Ensure directories exist
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.vector_db_dir.mkdir(parents=True, exist_ok=True)
