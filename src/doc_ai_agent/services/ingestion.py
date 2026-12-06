from __future__ import annotations

from typing import Any

from doc_ai_agent.core.config import Settings
from doc_ai_agent.documents.processing import chunk_text, extract_text, new_id
from doc_ai_agent.persistence.sqlite import create_document
from doc_ai_agent.providers.openai import OpenAIClient


class DocumentChunkLimitExceeded(ValueError):
    """Raised when an upload produces more chunks than configured."""


async def ingest_document(
    filename: str,
    payload: bytes,
    settings: Settings,
    client: OpenAIClient,
) -> dict[str, Any]:
    text, content_type = extract_text(filename, payload)
    text_chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if len(text_chunks) > settings.max_document_chunks:
        raise DocumentChunkLimitExceeded(
            f"Document creates {len(text_chunks)} chunks; the limit is "
            f"{settings.max_document_chunks}."
        )

    embeddings = await client.embed([content for _, content in text_chunks])
    document_id = new_id()
    chunks = [
        {
            "id": new_id(),
            "position": position,
            "content": content,
            "embedding": embedding,
        }
        for (position, content), embedding in zip(
            text_chunks, embeddings, strict=True
        )
    ]
    create_document(
        settings.database_path,
        {
            "id": document_id,
            "filename": filename,
            "content_type": content_type,
            "size_bytes": len(payload),
        },
        chunks,
    )
    return {
        "id": document_id,
        "filename": filename,
        "size_bytes": len(payload),
        "chunk_count": len(chunks),
    }
