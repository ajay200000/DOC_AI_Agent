from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    chat_model: str
    embedding_model: str
    api_host: str
    api_port: int
    database_path: Path
    max_upload_bytes: int
    max_document_chunks: int
    chunk_size: int
    chunk_overlap: int
    allowed_origins: tuple[str, ...]


def get_settings() -> Settings:
    load_dotenv()
    vite_host = os.getenv("VITE_HOST", "127.0.0.1")
    vite_port = os.getenv("VITE_PORT", "5173")
    origins = os.getenv(
        "CORS_ORIGINS", f"http://{vite_host}:{vite_port}"
    ).split(",")
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        chat_model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
        embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        api_host=os.getenv("API_HOST", "127.0.0.1"),
        api_port=int(os.getenv("API_PORT", "8000")),
        database_path=Path(os.getenv("DATABASE_PATH", "data/chatdocs.db")),
        max_upload_bytes=int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024))),
        max_document_chunks=int(os.getenv("MAX_DOCUMENT_CHUNKS", "1000")),
        chunk_size=int(os.getenv("CHUNK_SIZE", "900")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "140")),
        allowed_origins=tuple(origin.strip() for origin in origins if origin.strip()),
    )
