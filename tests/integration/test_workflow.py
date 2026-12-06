import pytest
from langgraph.checkpoint.memory import MemorySaver

from doc_ai_agent.persistence.sqlite import create_document, initialize_database
from doc_ai_agent.workflows.chat import build_workflow, run_workflow


class StubOpenAIClient:
    def __init__(self) -> None:
        self.rewrite_inputs: list[str] = []
        self.answer_inputs: list[str] = []

    async def complete(self, messages, **_options: int) -> str:
        assert _options.get("max_tokens") in (120, 900)
        if messages[0]["content"].startswith("Rewrite"):
            self.rewrite_inputs.append(messages[1]["content"])
            return "project delivery date"
        self.answer_inputs.append(messages[1]["content"])
        return "The delivery date is June 15. [1]"

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


@pytest.mark.asyncio
async def test_langgraph_rewrites_retrieves_cites_and_remembers_thread(tmp_path) -> None:
    database_path = tmp_path / "workflow.db"
    initialize_database(database_path)
    create_document(
        database_path,
        {
            "id": "handbook",
            "filename": "handbook.txt",
            "content_type": "text/plain",
            "size_bytes": 35,
        },
        [
            {
                "id": "handbook-chunk",
                "position": 0,
                "content": "Project delivery date is June 15.",
                "embedding": [1.0, 0.0],
            }
        ],
    )
    client = StubOpenAIClient()
    workflow = build_workflow(client, database_path, MemorySaver())

    first = await run_workflow(workflow, "When is delivery?", "hybrid", "demo-thread")
    second = await run_workflow(workflow, "What about the delivery date?", "semantic", "demo-thread")

    assert first["answer"].endswith("[1]")
    assert first["citations"][0]["filename"] == "handbook.txt"
    assert second["rewritten_query"] == "project delivery date"
    assert "When is delivery?" in client.rewrite_inputs[1]
    assert "June 15" in client.answer_inputs[0]
