from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint

from doc_ai_agent.api.router import router
from doc_ai_agent.core.config import Settings, get_settings
from doc_ai_agent.core.logging import configure_logging
from doc_ai_agent.persistence.sqlite import initialize_database
from doc_ai_agent.providers.openai import OpenAIClient
from doc_ai_agent.workflows.chat import build_workflow

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    configure_logging()
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        app.state.settings = app_settings
        initialize_database(app_settings.database_path)

        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

        async with AsyncSqliteSaver.from_conn_string(
            str(app_settings.database_path)
        ) as checkpointer:
            await checkpointer.setup()
            app.state.openai_client = OpenAIClient(
                app_settings.openai_api_key,
                app_settings.chat_model,
                app_settings.embedding_model,
            )
            app.state.workflow = build_workflow(
                app.state.openai_client,
                app_settings.database_path,
                checkpointer,
            )
            yield

    app = FastAPI(
        title="Atlas Docs API",
        description="Grounded document Q&A with hybrid retrieval and a LangGraph workflow.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router, prefix="/api/v1")

    @app.middleware("http")
    async def observe_requests(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Process-Time-Ms"] = str(round(duration_ms, 2))
        logger.info(
            "request method=%s path=%s status=%s duration_ms=%.2f",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    return app


app = create_app()


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "doc_ai_agent.main:app",
        host=settings.api_host,
        port=settings.api_port,
    )
