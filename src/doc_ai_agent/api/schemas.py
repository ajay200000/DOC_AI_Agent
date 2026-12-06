from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    mode: Literal["hybrid", "semantic"] = "hybrid"
    thread_id: str | None = Field(default=None, max_length=100)


class CitationResponse(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationResponse]
    rewritten_query: str
    thread_id: str
    retrieval_mode: Literal["hybrid", "semantic"]


class DocumentResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    size_bytes: int
    created_at: str
    chunk_count: int


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]


class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    size_bytes: int
    chunk_count: int
