from doc_ai_agent.persistence.sqlite import create_document, initialize_database
from doc_ai_agent.rag.retrieval import (
    MIN_RELEVANCE_SCORE,
    maximal_marginal_relevance,
    retrieve,
)


def _insert_document(database_path, document_id, filename, content, embedding):
    create_document(
        database_path,
        {
            "id": document_id,
            "filename": filename,
            "content_type": "text/plain",
            "size_bytes": len(content),
        },
        [
            {
                "id": f"chunk-{document_id}",
                "position": 0,
                "content": content,
                "embedding": embedding,
            }
        ],
    )


def test_hybrid_search_fuses_keyword_and_semantic_rankings(tmp_path) -> None:
    database_path = tmp_path / "test.db"
    initialize_database(database_path)
    _insert_document(
        database_path,
        "semantic",
        "semantic.txt",
        "A guide to meaning-based vector search.",
        [0.0, 1.0],
    )
    _insert_document(
        database_path,
        "keyword",
        "keyword.txt",
        "The RRF recipe combines rankings using reciprocal rank fusion.",
        [1.0, 0.0],
    )

    results = retrieve(database_path, "RRF ranking fusion", [0.8, 0.6], "hybrid", limit=2)

    assert len(results) == 2
    assert {result["document_id"] for result in results} == {"semantic", "keyword"}
    assert all(result["score"] > 0 for result in results)
    assert all(isinstance(result["embedding"], list) for result in results)


def test_semantic_search_does_not_depend_on_lexical_overlap(tmp_path) -> None:
    database_path = tmp_path / "test.db"
    initialize_database(database_path)
    _insert_document(
        database_path,
        "close",
        "close.txt",
        "A guide to meaning-based vector search.",
        [0.0, 1.0],
    )
    _insert_document(
        database_path,
        "far",
        "far.txt",
        "Completely unrelated vocabulary.",
        [1.0, 0.0],
    )

    results = retrieve(database_path, "unseen query", [0.0, 1.0], "semantic", limit=1)

    assert [result["document_id"] for result in results] == ["close"]


def test_mmr_prefers_a_distinct_relevant_chunk_over_a_duplicate() -> None:
    candidates = [
        {"id": "first", "embedding": [0.8, 0.6, 0.0]},
        {"id": "duplicate", "embedding": [0.75, 0.66, 0.0]},
        {"id": "distinct", "embedding": [0.7, -0.1, 0.707]},
    ]

    results = maximal_marginal_relevance(
        [1.0, 0.0, 0.0],
        candidates,
        limit=2,
        mode="semantic",
    )

    assert [result["id"] for result in results] == ["first", "distinct"]


def test_mmr_filters_candidates_below_the_similarity_threshold() -> None:
    candidates = [
        {"id": "below", "embedding": [0.59, 0.8074]},
        {"id": "at-threshold", "embedding": [0.6, 0.8]},
    ]

    results = maximal_marginal_relevance(
        [1.0, 0.0],
        candidates,
        limit=5,
        mode="semantic",
    )

    assert MIN_RELEVANCE_SCORE == 0.6
    assert [result["id"] for result in results] == ["at-threshold"]
    assert results[0]["score"] >= MIN_RELEVANCE_SCORE
