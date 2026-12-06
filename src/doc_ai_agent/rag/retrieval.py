from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Literal

from doc_ai_agent.documents.processing import lexical_query
from doc_ai_agent.persistence.sqlite import get_chunks, search_lexical

RetrievalMode = Literal["hybrid", "semantic"]
MIN_RELEVANCE_SCORE = 0.6
MMR_LAMBDA = 0.7
HYBRID_VECTOR_WEIGHT = 0.7


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    denominator = math.sqrt(sum(value * value for value in left)) * math.sqrt(
        sum(value * value for value in right)
    )
    if denominator == 0:
        return 0.0
    return sum(a * b for a, b in zip(left, right, strict=True)) / denominator


def maximal_marginal_relevance(
    query_embedding: list[float],
    candidates: list[dict[str, Any]],
    limit: int,
    *,
    mode: RetrievalMode,
    score_threshold: float = MIN_RELEVANCE_SCORE,
    lambda_mult: float = MMR_LAMBDA,
) -> list[dict[str, Any]]:
    if limit <= 0 or not candidates:
        return []

    max_rrf_score = max(
        (float(candidate.get("rrf_score", 0.0)) for candidate in candidates),
        default=0.0,
    )
    remaining: list[dict[str, Any]] = []
    for candidate in candidates:
        similarity = cosine_similarity(query_embedding, candidate["embedding"])
        if similarity < score_threshold:
            continue
        rrf_score = float(candidate.get("rrf_score", 0.0))
        normalized_rrf = rrf_score / max_rrf_score if max_rrf_score else 0.0
        relevance = (
            HYBRID_VECTOR_WEIGHT * similarity
            + (1 - HYBRID_VECTOR_WEIGHT) * normalized_rrf
            if mode == "hybrid"
            else similarity
        )
        remaining.append(
            {
                **candidate,
                "score": similarity,
                "_mmr_relevance": relevance,
            }
        )

    selected: list[dict[str, Any]] = []
    while remaining and len(selected) < limit:
        best_index = 0
        best_score = float("-inf")
        for index, candidate in enumerate(remaining):
            redundancy = max(
                (
                    cosine_similarity(candidate["embedding"], chosen["embedding"])
                    for chosen in selected
                ),
                default=0.0,
            )
            mmr_score = (
                lambda_mult * candidate["_mmr_relevance"]
                - (1 - lambda_mult) * redundancy
            )
            if mmr_score > best_score:
                best_index = index
                best_score = mmr_score

        chosen = remaining.pop(best_index)
        chosen["mmr_score"] = best_score
        chosen.pop("_mmr_relevance")
        selected.append(chosen)

    return selected


def retrieve(
    database_path: Path,
    query: str,
    query_embedding: list[float],
    mode: RetrievalMode,
    limit: int = 5,
) -> list[dict[str, Any]]:
    chunks = get_chunks(database_path)
    if not chunks:
        return []

    candidate_limit = max(limit * 4, limit)
    semantic = sorted(
        chunks,
        key=lambda chunk: cosine_similarity(query_embedding, chunk["embedding"]),
        reverse=True,
    )[:candidate_limit]

    if mode == "semantic":
        return maximal_marginal_relevance(
            query_embedding,
            semantic,
            limit,
            mode=mode,
        )

    query_terms = lexical_query(query)
    lexical = (
        search_lexical(database_path, query_terms, candidate_limit)
        if query_terms
        else []
    )
    rankings: dict[str, float] = {}
    candidates: dict[str, dict[str, Any]] = {}
    for ranking in (semantic, lexical):
        for position, chunk in enumerate(ranking, start=1):
            chunk_id = chunk["id"]
            candidates[chunk_id] = chunk
            rankings[chunk_id] = rankings.get(chunk_id, 0.0) + 1.0 / (60 + position)

    fused_candidates = [
        {**candidates[chunk_id], "rrf_score": score}
        for chunk_id, score in rankings.items()
    ]
    return maximal_marginal_relevance(
        query_embedding,
        fused_candidates,
        limit,
        mode=mode,
    )
