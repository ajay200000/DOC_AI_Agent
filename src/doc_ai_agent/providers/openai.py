from __future__ import annotations

import httpx


class OpenAIClient:
    def __init__(self, api_key: str, chat_model: str, embedding_model: str) -> None:
        self.api_key = api_key
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self.base_url = "https://api.openai.com/v1"

    async def _post(self, path: str, payload: dict[str, object]) -> dict[str, object]:
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/{path}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"OpenAI request failed with status {exc.response.status_code}."
            ) from exc
        result = response.json()
        if not isinstance(result, dict):
            raise RuntimeError("OpenAI returned an unexpected response.")
        return result

    async def embed(self, texts: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        for start in range(0, len(texts), 64):
            batch = texts[start : start + 64]
            result = await self._post(
                "embeddings",
                {"model": self.embedding_model, "input": batch},
            )
            data = result.get("data")
            if not isinstance(data, list):
                raise RuntimeError("OpenAI returned no embedding data.")
            for row in data:
                if not isinstance(row, dict) or not isinstance(row.get("embedding"), list):
                    raise RuntimeError("OpenAI returned an invalid embedding.")
                embeddings.append([float(value) for value in row["embedding"]])
        if len(embeddings) != len(texts):
            raise RuntimeError("OpenAI returned an incomplete embedding batch.")
        return embeddings

    async def complete(
        self, messages: list[dict[str, str]], max_tokens: int = 900
    ) -> str:
        result = await self._post(
            "chat/completions",
            {
                "model": self.chat_model,
                "temperature": 0.1,
                "max_tokens": max_tokens,
                "messages": messages,
            },
        )
        choices = result.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise RuntimeError("OpenAI returned no chat completion.")
        message = choices[0].get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise RuntimeError("OpenAI returned an invalid chat completion.")
        return message["content"].strip()
