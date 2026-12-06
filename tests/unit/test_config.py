from doc_ai_agent.core.config import get_settings


def test_settings_read_model_host_port_and_cors_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "text-embedding-test")
    monkeypatch.setenv("API_HOST", "127.0.0.2")
    monkeypatch.setenv("API_PORT", "8100")
    monkeypatch.setenv("VITE_HOST", "127.0.0.3")
    monkeypatch.setenv("VITE_PORT", "5180")
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    settings = get_settings()

    assert settings.embedding_model == "text-embedding-test"
    assert settings.api_host == "127.0.0.2"
    assert settings.api_port == 8100
    assert settings.allowed_origins == ("http://127.0.0.3:5180",)
