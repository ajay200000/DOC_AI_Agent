from dataclasses import replace

import pytest

from doc_ai_agent.core.config import get_settings
from doc_ai_agent.persistence.sqlite import get_chunks, initialize_database, list_documents
from doc_ai_agent.services.ingestion import ingest_document


class StubOpenAIClient:
    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


@pytest.mark.asyncio
async def test_ingestion_persists_document_chunks_and_embeddings(tmp_path) -> None:
    database_path = tmp_path / "ingestion.db"
    initialize_database(database_path)
    settings = replace(
        get_settings(),
        database_path=database_path,
        chunk_size=20,
        chunk_overlap=4,
    )

    result = await ingest_document(
        "guide.txt",
        b"Document ingestion should preserve the source text across chunks.",
        settings,
        StubOpenAIClient(),
    )

    documents = list_documents(database_path)
    chunks = get_chunks(database_path)
    assert result["filename"] == "guide.txt"
    assert documents[0]["id"] == result["id"]
    assert documents[0]["chunk_count"] == result["chunk_count"]
    assert len(chunks) == result["chunk_count"]
    assert all(chunk["embedding"] == [1.0, 0.0] for chunk in chunks)
