import httpx
import pytest

from app import config, llm

GOOD = {"candidates": [{"content": {"parts": [{"text": '{"translation": "hi"}'}]}}],
        "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2}}


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "dummy")
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "LLM_RETRY_BASE_DELAY", 0)


def answer_with(monkeypatch, *results):
    """Make the HTTP client return or raise these, one per call."""
    queue = list(results)

    async def post(self, url, **kwargs):
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return httpx.Response(200, json=item)

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    return queue


async def test_timeout_is_retried(monkeypatch):
    left = answer_with(monkeypatch, httpx.ReadTimeout("slow"), GOOD)
    parsed, _ = await llm.complete("prompt")
    assert parsed["translation"] == "hi" and left == []


async def test_lasting_network_failure_becomes_an_llm_error(monkeypatch):
    answer_with(monkeypatch, *[httpx.ConnectError("down")] * (config.LLM_MAX_RETRIES + 1))
    with pytest.raises(llm.LLMError, match="Could not reach"):
        await llm.complete("prompt")
