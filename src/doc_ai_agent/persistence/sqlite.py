from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Generator


@contextmanager
def connect(database_path: Path) -> Generator[sqlite3.Connection, None, None]:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: Path) -> None:
    with connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                content_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding TEXT NOT NULL,
                UNIQUE(document_id, position)
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5(
                chunk_id UNINDEXED,
                document_id UNINDEXED,
                content,
                tokenize='unicode61'
            );
            CREATE INDEX IF NOT EXISTS chunks_document_id ON chunks(document_id);
            """
        )


def create_document(
    database_path: Path,
    document: dict[str, Any],
    chunks: list[dict[str, Any]],
) -> None:
    with connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO documents (id, filename, content_type, size_bytes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                document["id"],
                document["filename"],
                document["content_type"],
                document["size_bytes"],
                datetime.now(UTC).isoformat(),
            ),
        )
        connection.executemany(
            """
            INSERT INTO chunks (id, document_id, position, content, embedding)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    chunk["id"],
                    document["id"],
                    chunk["position"],
                    chunk["content"],
                    json.dumps(chunk["embedding"]),
                )
                for chunk in chunks
            ],
        )
        connection.executemany(
            "INSERT INTO chunk_fts (chunk_id, document_id, content) VALUES (?, ?, ?)",
            [
                (chunk["id"], document["id"], chunk["content"])
                for chunk in chunks
            ],
        )


def list_documents(database_path: Path) -> list[dict[str, Any]]:
    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT d.id, d.filename, d.content_type, d.size_bytes, d.created_at,
                   COUNT(c.id) AS chunk_count
            FROM documents d LEFT JOIN chunks c ON c.document_id = d.id
            GROUP BY d.id ORDER BY d.created_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def delete_document(database_path: Path, document_id: str) -> bool:
    with connect(database_path) as connection:
        connection.execute("DELETE FROM chunk_fts WHERE document_id = ?", (document_id,))
        result = connection.execute(
            "DELETE FROM documents WHERE id = ?", (document_id,)
        )
    return result.rowcount > 0


def get_chunks(database_path: Path) -> list[dict[str, Any]]:
    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT c.id, c.document_id, c.position, c.content, c.embedding,
                   d.filename
            FROM chunks c JOIN documents d ON d.id = c.document_id
            """
        ).fetchall()
    return [
        {**dict(row), "embedding": json.loads(row["embedding"])}
        for row in rows
    ]


def search_lexical(
    database_path: Path, query: str, limit: int
) -> list[dict[str, Any]]:
    with connect(database_path) as connection:
        rows = connection.execute(
            """
            SELECT c.id, c.document_id, c.position, c.content, c.embedding,
                   d.filename, bm25(chunk_fts) AS rank
            FROM chunk_fts
            JOIN chunks c ON c.id = chunk_fts.chunk_id
            JOIN documents d ON d.id = c.document_id
            WHERE chunk_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (query, limit),
        ).fetchall()
    return [
        {**dict(row), "embedding": json.loads(row["embedding"])}
        for row in rows
    ]
