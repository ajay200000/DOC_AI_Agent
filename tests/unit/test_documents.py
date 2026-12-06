import pytest

from doc_ai_agent.documents.processing import (
    InvalidDocument,
    chunk_text,
    extract_text,
    lexical_query,
)


def test_chunk_text_keeps_overlap_and_reconstructs_order() -> None:
    text = "one two three four five six seven eight nine ten"
    chunks = chunk_text(text, size=20, overlap=5)

    assert len(chunks) > 1
    assert chunks[0][0] == 0
    assert chunks[0][1].endswith(chunks[1][1].split()[0])
    assert [position for position, _ in chunks] == list(range(len(chunks)))
    assert " ".join(chunk for _, chunk in chunks).replace("  ", " ")


def test_chunk_text_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="smaller than chunk size"):
        chunk_text("some text", size=10, overlap=10)


def test_extract_text_rejects_unsupported_and_invalid_utf8() -> None:
    with pytest.raises(InvalidDocument, match="Unsupported file type"):
        extract_text("slides.pptx", b"text")
    with pytest.raises(InvalidDocument, match="UTF-8"):
        extract_text("notes.txt", b"\xff")


def test_lexical_query_quotes_terms_for_fts() -> None:
    assert lexical_query('RAG "hybrid" search!') == '"RAG" OR "hybrid" OR "search"'
    assert lexical_query("🌱") == ""
