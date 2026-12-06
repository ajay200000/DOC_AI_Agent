# Atlas — Chat with your docs

Atlas is a document Q&A workspace: upload PDFs or text-based files, ask a question in plain language, and get an answer with source excerpts. It combines query rewriting, semantic or hybrid retrieval, reciprocal-rank fusion, and a checkpointed LangGraph workflow.

## 1. Quick setup

### Run the complete app with Docker

Requirements: Docker Desktop / Docker Engine with Compose and an OpenAI API key.

```powershell
Copy-Item .env.example .env
# Open .env and set OPENAI_API_KEY to your own key.
docker compose up --build
```

Open `http://WEB_HOST:WEB_PORT` from your `.env` (defaults: `http://127.0.0.1:8080`). Uploaded documents and LangGraph conversation checkpoints persist in the `atlas-data` Docker volume. Stop the app with `Ctrl+C`; run `docker compose down` to remove containers (the named data volume is retained).

### Run locally

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js 20+, and an OpenAI API key. Use the root `.env` created above, or copy `.env.example` to `.env` and set your key.

```powershell
uv sync --extra dev
uv run doc-ai-agent
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://VITE_HOST:VITE_PORT` (defaults: [http://127.0.0.1:5173](http://127.0.0.1:5173)); its development proxy forwards `/api` requests to the configured API host and port. Both the backend and Vite load the root `.env`. Configure model names, `API_HOST`/`API_PORT`, `VITE_HOST`/`VITE_PORT`, `WEB_HOST`/`WEB_PORT`, `CORS_ORIGINS`, `DATABASE_PATH`, and the chunk/upload limits there. The default database is `data/chatdocs.db`.

For Docker, Compose sets the container's `API_HOST` from `API_CONTAINER_HOST` (default `0.0.0.0`) so Nginx can reach it. `WEB_HOST` controls which host interface publishes the web port; leave it at `127.0.0.1` unless you intend to expose the app to your network. Restart the backend or Vite after changing `.env` values.

The backend API and interactive schema are at `http://API_HOST:API_PORT/docs` (defaults: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)). Supported uploads are PDF, UTF-8 TXT, Markdown, and CSV, up to 10 MB per file by default. Scanned PDFs require OCR before upload. OpenAI API access is needed to index a document and generate answers.

### Run tests and build the frontend

```powershell
uv run pytest
cd frontend
npm ci
npm run build
```

## 2. Architecture overview

For a visual, code-aligned walkthrough of the system boundaries, ingestion path, LangGraph nodes, retrieval/MMR ranking, and Compose deployment, open the standalone [architecture diagram](./docs/architecture.html).

```text
Browser (React + TypeScript)
         │ same-origin /api
         ▼
Nginx ───┴──► FastAPI
                 ├── Upload → text/PDF extraction → overlapping chunks
                 │            → OpenAI embeddings → SQLite + FTS5
                 └── Chat → LangGraph query rewrite → retrieval → grounded answer
                             ├── semantic cosine similarity + SQLite FTS5
                             ├── reciprocal-rank fusion (hybrid mode)
                             └── 0.60 relevance gate + MMR diversity reranking
                                      │
                                      ▼
                         citations + saved thread state
```

The repository is organized around application boundaries rather than a single large module:

```text
src/doc_ai_agent/
├── api/             HTTP routes and request/response schemas
├── core/            Settings and logging
├── documents/       File extraction and chunking
├── persistence/     SQLite schema and repository operations
├── providers/       OpenAI HTTP client
├── rag/             Semantic search, lexical search, and RRF
├── services/        Document-ingestion use case
├── workflows/       LangGraph query-rewrite/retrieve/answer graph
└── main.py          Application composition and lifecycle
frontend/src/
├── components/      Sidebar, composer, conversation, and document drawer
├── lib/             Typed API client
├── App.tsx          Page state and component composition
└── types.ts         Shared frontend contracts
tests/
├── unit/            Document-processing and retrieval tests
└── integration/     API lifecycle and LangGraph workflow tests
```

`main.py` is the composition root: it injects settings, persistence, the OpenAI client, and the checkpointed workflow into the FastAPI app. SQLite stores chunk vectors as JSON, uses FTS5 for keyword retrieval, and is also the LangGraph SQLite checkpoint store. There is no separate vector database in this development-scale implementation.

## 3. Productionizing and scaling

The Compose stack is a convenient single-host demonstration, not a production deployment. SQLite, local Docker volumes, a single API process, and synchronous CPU-side vector ranking are intentional MVP trade-offs. A credible cloud deployment would:

1. **Run containers behind managed ingress.** On AWS, publish the API and web images to ECR and run them on ECS Fargate behind an Application Load Balancer, with TLS, health checks, private subnets, autoscaling, and separate staging/production accounts. The same images can run on GKE/Cloud Run or AKS/Container Apps. The web tier can alternatively use an object store/CDN; Cloudflare Pages is a fit for the static frontend, while the Python API needs a Python-capable container runtime.
2. **Move state to managed services.** Store originals in S3 (or GCS/Azure Blob/R2), metadata and conversation checkpoints in managed PostgreSQL, and vectors in `pgvector` or a managed vector index. Use OpenSearch for larger-scale hybrid retrieval. Add tenant IDs to every document, chunk, and conversation query before supporting multiple customers.
3. **Make indexing asynchronous.** Upload to object storage, enqueue an idempotent indexing job (SQS + workers on AWS), and expose queued/ready/failed status. Batch embeddings, retry transient provider failures with backoff, deduplicate by content hash, and provide deletion jobs that remove all derived content.
4. **Scale and protect the API.** Add request and token budgets, per-user rate limits, file scanning, authentication/authorization, encryption and key rotation, signed upload URLs, retention controls, and provider timeouts. Avoid sending sensitive document contents to an external model unless the customer has explicitly approved that data flow.
5. **Observe quality and operations.** Export structured request metrics and traces to OpenTelemetry; monitor indexing failures, retrieval latency, token use/cost, answer latency, and error rates. Keep content and API keys out of logs. Add a versioned offline evaluation set for recall@k, citation correctness, groundedness, and answer quality, then gate prompt/model/index changes on it.
6. **Plan for migration and recovery.** Version chunking and embedding metadata, support reindexing after model changes, test backup/restore and disaster recovery, and define SLOs and data-deletion guarantees. Pin and scan dependencies and container images; deploy with CI checks and a rollback path.

## 4. RAG / LLM approach and decisions

| Concern | Choice in this app | Reason / limitation |
|---|---|---|
| Chat model | OpenAI `gpt-4o-mini`, configurable with `OPENAI_CHAT_MODEL` | Fast, relatively low-cost baseline for query rewriting and grounded answers; provider is behind a small HTTP client. |
| Embeddings | OpenAI `text-embedding-3-small`, configurable with `OPENAI_EMBEDDING_MODEL` | Good cost/quality baseline for English document search; replacing it requires re-embedding the collection. |
| Vector storage | Embeddings stored in SQLite as JSON and ranked with cosine similarity | No extra service for a small demo. Ranking scans all chunks in the application process, so this is not intended for large corpora. |
| Keyword search | SQLite FTS5 with Unicode tokenization and BM25 | Efficient lexical signal for exact names, acronyms, and terms semantic search can miss. |
| Hybrid fusion | Reciprocal-rank fusion with `k = 60` over semantic and lexical rankings | Combines rank positions without comparing scores from unrelated ranking systems. The API lets users select **Hybrid** or **Semantic** search. |
| Diversity and score threshold | Maximal marginal relevance (MMR), `lambda = 0.7`, with a minimum query-to-chunk cosine similarity of `0.60` | Filters weak matches, then trades off relevance against similarity to already-selected chunks to reduce repetitive context. In hybrid mode, MMR relevance blends cosine similarity with normalized RRF rank; the 0.60 gate is still applied to cosine similarity. |
| Orchestration and memory | LangGraph state graph with query rewrite → retrieve → answer; `AsyncSqliteSaver` persists thread messages/checkpoints in the same SQLite database | Explicit workflow and per-thread continuity without an additional service. A production multi-replica deployment should move checkpoints to a shared managed store. |
| Chunking | Character windows of 900 characters with 140 characters of overlap by default | Simple and predictable for mixed PDF/text input; preserves some boundary context. Character counts are not token counts, and layout/table-aware chunking is future work. |
| Context and citations | Up to five retrieved chunks are included in the answer prompt. Each result is returned with its filename and excerpt; the system prompt requests inline `[n]` citations. | Cited excerpts let users inspect evidence. Current citations are chunk excerpts, not page-number citations; PDF page provenance is a planned improvement. |
| Prompt safety | Retrieved excerpts are explicitly treated as untrusted data; the model is told to answer only from supplied sources and to say when evidence is missing. | Reduces instruction-in-document and unsupported-answer risks, but prompt instructions are not a security boundary or a guarantee of correctness. |
| Quality and observability | Focused tests cover chunking, input validation, and ranking; request logs include route/status/latency without question text; responses expose citations and processing time. | This is a useful baseline, not a complete evaluation suite. No user feedback loop or production tracing/metrics backend is included yet. |

The rewrite node uses recent thread messages to make follow-up questions searchable as standalone queries. Semantic retrieval embeds that rewritten query; hybrid retrieval additionally asks FTS5 for lexical candidates and fuses both candidate rankings. The final prompt receives only retrieved excerpts rather than the entire library. The original question is retained for answer generation. Embedding requests are batched, and a document is capped at 1,000 chunks by default (`MAX_DOCUMENT_CHUNKS`).

## 5. Key technical decisions

- **A small modular Python package instead of one large API file:** extraction, persistence, retrieval, model I/O, and graph orchestration can be read and tested independently.
- **SQLite FTS5 plus transparent cosine scoring instead of a hosted vector service:** this keeps first-run setup small and makes the hybrid behavior inspectable. It intentionally prioritizes clarity over corpus-scale throughput.
- **LangGraph with SQLite checkpoints:** workflow steps and conversation state are explicit and survive an API restart when the database volume survives. The current design is single-instance oriented.
- **One API contract for both local and container workflows:** the frontend calls relative `/api/v1` routes; Vite and Nginx provide the development and Docker proxies.
- **Text-first PDF support:** PDF text extraction and UTF-8 files keep indexing understandable. OCR, Office formats, table reconstruction, and image understanding are not silently implied.
- **Error responses instead of fake answers:** missing API configuration, unsupported/empty files, oversized files, and provider errors are reported explicitly to the caller.

## 6. Engineering standards followed (and not yet followed)

**Followed:** typed Python request/state structures and strict TypeScript; separated modules; parameterized SQL; transactional document/chunk inserts; validated file extension, size, and text decoding; bounded question length; persisted state; focused tests; container health check; non-root API user; environment-based secrets; and explicit error responses.

**Not yet production-complete:** no authentication or tenant isolation, no OCR or malware scanning, no retry/queue for indexing, no embedding cache/content deduplication, no distributed rate limiting, no CI workflow, no structured OpenTelemetry exporter, and no automated RAG benchmark. Do not expose this instance to untrusted users or upload confidential documents without adding the relevant controls.

## 7. AI-assisted development process

An AI coding assistant in VS Code was used to help implement the initial backend, frontend, Docker configuration, tests, and this technical documentation. The implementation was checked against the repository and exercised with focused tests/builds rather than treating generated code as automatically correct. For a repeatable team workflow, keep changes small, ask the assistant to cite the code paths it is changing, review the diff, run the focused tests and type/build checks, and have a human verify security-sensitive and product decisions. Never paste API keys or private customer documents into prompts, and do not accept generated claims about test results, compliance, or production readiness without evidence.

## 8. What I would do differently with more time

I would first add a small, reviewed question/answer dataset and measure retrieval recall and citation support before tuning chunk size, overlap, prompts, or models. Then I would preserve PDF page numbers, support OCR and layout-aware parsing, add an async indexing queue and progress states, and use a shared database/vector index before adding replicas. I would also add authentication, tenant-isolation tests, rate limits, dependency/image scanning, CI, trace correlation, and an evaluation report comparing semantic search with hybrid RRF.

## 9. Implementation reflections 

The most important trade-off in this code is keeping the retrieval stack inspectable: SQLite FTS5, cosine similarity, and RRF are easy to explain and test, while scanning every stored vector will stop being appropriate as the library grows. Another deliberate limit is returning source excerpts instead of pretending that relevance scores prove an answer is correct.
