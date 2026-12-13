"""Unit tests for the research tools (SerpAPI search, page fetch, link check) with mocked HTTP."""

import json

import httpx
import pytest

from conftest import response
from gtm_crew import research_core
from gtm_crew.tools import SerpApiSearchTool

SERP_JSON = {"organic_results": [
    {"title": "Otter.ai Pricing", "link": "https://otter.ai/pricing", "snippet": "Pro $8.33/mo",
     "displayed_link": "otter.ai"},
    {"title": "Fireflies Pricing", "link": "https://fireflies.ai/pricing", "snippet": "Pro $10/mo",
     "source": "Fireflies", "date": "Dec 1, 2026"},
]}


# ---- SerpAPI search ------------------------------------------------------------------

def test_serpapi_search_parses_results_and_sends_query(monkeypatch):
    calls = []

    def fake_get(url, params=None, **kw):
        calls.append((url, params))
        return response(json=SERP_JSON, url=url)

    monkeypatch.setattr(httpx, "get", fake_get)
    out = research_core.serpapi_search("otter pricing", num_results=5)

    assert calls[0][0] == "https://serpapi.com/search.json"
    assert calls[0][1] == {"engine": "google", "q": "otter pricing", "num": 5, "api_key": "test-key"}
    assert [r["url"] for r in out["results"]] == ["https://otter.ai/pricing", "https://fireflies.ai/pricing"]
    assert out["results"][0]["source"] == "otter.ai"          # falls back to displayed_link
    assert out["retrieved_at"]                                 # timestamped


def test_serpapi_search_uses_cache_on_repeat(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: calls.append(url) or response(json=SERP_JSON, url=url))
    first = research_core.serpapi_search("otter pricing")
    second = research_core.serpapi_search("otter pricing")
    assert len(calls) == 1
    assert second["results"] == first["results"]


def test_serpapi_search_news_engine_reads_news_results(monkeypatch):
    news = {"news_results": [{"title": "Launch", "link": "https://news.example/a", "date": "1 day ago"}]}
    monkeypatch.setattr(httpx, "get", lambda url, params=None, **kw: response(json=news, url=url))
    out = research_core.serpapi_search("ai notetaker launch", engine="google_news")
    assert out["engine"] == "google_news"
    assert out["results"][0]["url"] == "https://news.example/a"


def test_serpapi_search_without_key_returns_clear_error(monkeypatch):
    monkeypatch.delenv("SERPAPI_API_KEY")
    monkeypatch.setattr(httpx, "get", lambda *a, **k: pytest.fail("must not call the API without a key"))
    out = research_core.serpapi_search("anything")
    assert "SERPAPI_API_KEY" in out["error"] and out["results"] == []


def test_serpapi_search_retries_rate_limit_then_succeeds(monkeypatch):
    replies = [response(429, json={}), response(503, json={}), response(json=SERP_JSON)]
    monkeypatch.setattr(httpx, "get", lambda url, **kw: replies.pop(0))
    out = research_core.serpapi_search("retry me")
    assert len(out["results"]) == 2 and replies == []


def test_serpapi_search_gives_up_after_four_attempts(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: calls.append(1) or response(429, json={}))
    with pytest.raises(httpx.HTTPStatusError):
        research_core.serpapi_search("always limited")
    assert len(calls) == 4


def test_serpapi_search_does_not_retry_auth_errors(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: calls.append(1) or response(401, json={}))
    with pytest.raises(httpx.HTTPStatusError):
        research_core.serpapi_search("bad key")
    assert len(calls) == 1


# ---- CrewAI SerpAPI tool ---------------------------------------------------------------

def test_serpapi_tool_clamps_results_and_hides_cache_field(monkeypatch):
    seen = {}

    def fake_search(query, num_results, engine):
        seen.update(query=query, num=num_results, engine=engine)
        return {"query": query, "results": [], "_cached_at_epoch": 1.0}

    monkeypatch.setattr("gtm_crew.tools.serpapi_tool.serpapi_search", fake_search)
    out = json.loads(SerpApiSearchTool()._run("q", num_results=50, news=True))
    assert seen == {"query": "q", "num": 10, "engine": "google_news"}
    assert "_cached_at_epoch" not in out


# ---- fetch_page ------------------------------------------------------------------------

PAGE = """<html><head><title> Otter Pricing </title><script>var x = 1;</script></head>
<body><nav>Home | Login</nav><h1>Plans</h1><p>Pro   costs $8.33 per month.</p>
<footer>Copyright</footer></body></html>"""


def test_fetch_page_extracts_title_and_readable_text(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda url, **kw: response(text=PAGE, url=url))
    out = research_core.fetch_page("https://otter.ai/pricing")
    assert out["ok"] and out["status"] == 200
    assert out["title"] == "Otter Pricing"
    assert out["text"] == "Plans Pro costs $8.33 per month."      # no script, nav or footer; whitespace collapsed
    assert out["retrieved_at"]


def test_fetch_page_truncates_long_pages(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda url, **kw: response(text="<p>" + "word " * 5000 + "</p>", url=url))
    out = research_core.fetch_page("https://example.com/long", max_chars=100)
    assert len(out["text"]) == 100 and out["truncated"] is True


def test_fetch_page_reports_404_without_raising(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda url, **kw: response(404, text="nope", url=url))
    out = research_core.fetch_page("https://example.com/missing")
    assert out == {**out, "ok": False, "status": 404}


def test_fetch_page_reports_network_error_without_raising(monkeypatch):
    def boom(url, **kw):
        raise httpx.ConnectError("DNS failure")
    monkeypatch.setattr(httpx, "get", boom)
    out = research_core.fetch_page("https://no-such-host.invalid/")
    assert out["ok"] is False and out["status"] is None and "ConnectError" in out["error"]


def test_fetch_page_caches_successful_pages_as_snapshots(monkeypatch):
    calls = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: calls.append(url) or response(text=PAGE, url=url))
    research_core.fetch_page("https://otter.ai/pricing")
    research_core.fetch_page("https://otter.ai/pricing")
    assert len(calls) == 1
    assert list((research_core.CACHE_DIR / "pages").glob("*.json"))   # snapshot on disk


# ---- check_links -------------------------------------------------------------------------

def test_check_links_classifies_and_deduplicates(monkeypatch):
    head_status = {"https://ok.example/": 200, "https://gone.example/": 404,
                   "https://nohead.example/": 405, "https://blocked.example/": 403}
    get_status = {"https://nohead.example/": 200, "https://blocked.example/": 403}

    def fake_head(url, **kw):
        if url == "https://down.example/":
            raise httpx.ConnectTimeout("timeout")
        return response(head_status[url], url=url, method="HEAD")

    monkeypatch.setattr(httpx, "head", fake_head)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: response(get_status[url], url=url))

    urls = ["https://ok.example/", "https://gone.example/", "https://ok.example/", "",
            "https://nohead.example/", "https://blocked.example/", "https://down.example/"]
    out = research_core.check_links(urls)

    assert out["checked"] == 5                                  # duplicate and empty URL dropped
    assert out["broken"] == ["https://gone.example/", "https://down.example/"]
    assert out["broken_count"] == 2
    status = {r["url"]: r["status"] for r in out["results"]}
    assert status["https://nohead.example/"] == 200            # HEAD rejected, GET fallback used
    assert status["https://blocked.example/"] == 403           # exists but blocks bots: counted as working
