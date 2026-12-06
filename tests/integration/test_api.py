from dataclasses import replace

from fastapi.testclient import TestClient

from doc_ai_agent.main import create_app
from doc_ai_agent.core.config import get_settings


def test_health_and_openai_configuration_error(tmp_path) -> None:
    app = create_app(
        replace(get_settings(), openai_api_key="", database_path=tmp_path / "api.db")
    )

    with TestClient(app) as client:
        assert client.get("/api/v1/health").json() == {"status": "ok"}
        response = client.post(
            "/api/v1/documents",
            files={"file": ("notes.txt", b"Useful project notes.", "text/plain")},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == "Configure OPENAI_API_KEY before uploading documents."
