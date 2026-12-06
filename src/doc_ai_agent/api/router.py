from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from doc_ai_agent.api.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentListResponse,
    DocumentUploadResponse,
)
from doc_ai_agent.documents.processing import InvalidDocument
from doc_ai_agent.persistence.sqlite import delete_document, list_documents
from doc_ai_agent.services.ingestion import (
    DocumentChunkLimitExceeded,
    ingest_document,
)
from doc_ai_agent.workflows.chat import run_workflow

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/documents", response_model=DocumentListResponse)
async def documents(request: Request) -> dict:
    return {
        "documents": list_documents(request.app.state.settings.database_path)
    }


@router.post(
    "/documents",
    status_code=201,
    response_model=DocumentUploadResponse,
)
async def upload_document(
    request: Request,
    file: Annotated[UploadFile, File()],
) -> dict:
    filename = (file.filename or "").replace("\\", "/").split("/")[-1].strip()
    if not filename:
        raise HTTPException(status_code=400, detail="A filename is required.")

    settings = request.app.state.settings
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="Configure OPENAI_API_KEY before uploading documents.",
        )

    payload = await file.read(settings.max_upload_bytes + 1)
    if len(payload) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File is larger than {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )

    try:
        return await ingest_document(
            filename,
            payload,
            settings,
            request.app.state.openai_client,
        )
    except InvalidDocument as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DocumentChunkLimitExceeded as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.delete("/documents/{document_id}", status_code=204)
async def remove_document(document_id: str, request: Request) -> None:
    if not delete_document(request.app.state.settings.database_path, document_id):
        raise HTTPException(status_code=404, detail="Document not found.")


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request: Request) -> dict:
    settings = request.app.state.settings
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="Configure OPENAI_API_KEY to ask questions.",
        )

    thread_id = body.thread_id or str(uuid4())
    try:
        result = await run_workflow(
            request.app.state.workflow,
            body.question,
            body.mode,
            thread_id,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        **result,
        "thread_id": thread_id,
        "retrieval_mode": body.mode,
    }
