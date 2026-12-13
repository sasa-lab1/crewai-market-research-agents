"""Shared fixtures for the unit tests. No test makes a real network, LLM or Google call."""

import httpx
import pytest
from tenacity import wait_none

from gtm_crew import research_core


@pytest.fixture(autouse=True)
def isolated_research(tmp_path, monkeypatch):
    """Empty cache per test, a dummy SerpAPI key, and retries without waiting."""
    monkeypatch.setattr(research_core, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setenv("SERPAPI_API_KEY", "test-key")
    monkeypatch.setattr(research_core._get.retry, "wait", wait_none())
    monkeypatch.setattr(research_core._get_page.retry, "wait", wait_none())
    research_core.reset_search_budget()


def response(status: int = 200, *, json=None, text: str | None = None, url: str = "https://example.com/",
             method: str = "GET") -> httpx.Response:
    """A real httpx.Response, so raise_for_status() behaves as in production."""
    kwargs = {"json": json} if json is not None else {"text": text or ""}
    return httpx.Response(status, request=httpx.Request(method, url), **kwargs)
