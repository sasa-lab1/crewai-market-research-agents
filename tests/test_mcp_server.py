"""Unit tests for the MCP server: tool registration and tool calls, with the research functions mocked.

(The same tools are tested over HTTP with curl in tests/mcp_curl_tests.sh.)
"""

import asyncio
import json

import pytest

from gtm_crew import research_core
from gtm_crew.mcp_server import mcp


def call(name: str, args: dict) -> dict:
    """Call an MCP tool in-process and return its JSON result."""
    result = asyncio.run(mcp.call_tool(name, args))
    if isinstance(result, tuple):          # (content blocks, structured output)
        result = result[1] if isinstance(result[1], dict) else result[0]
    if isinstance(result, dict):
        return result.get("result", result)
    return json.loads(result[0].text)


def test_server_exposes_exactly_the_three_research_tools():
    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    assert set(tools) == {"web_search", "fetch_page", "check_links"}
    assert set(tools["web_search"].inputSchema["properties"]) == {"query", "num_results", "news"}
    assert tools["check_links"].inputSchema["properties"]["urls"]["type"] == "array"


def test_web_search_maps_news_flag_to_news_engine(monkeypatch):
    seen = []
    monkeypatch.setattr(research_core, "serpapi_search",
                        lambda q, n, engine: seen.append((q, n, engine)) or {"query": q, "results": []})
    call("web_search", {"query": "otter", "num_results": 3})
    call("web_search", {"query": "otter", "news": True})
    assert seen == [("otter", 3, "google"), ("otter", 8, "google_news")]


def test_fetch_page_passes_result_through(monkeypatch):
    monkeypatch.setattr(research_core, "fetch_page",
                        lambda url: {"url": url, "ok": True, "status": 200, "title": "T", "text": "body"})
    out = call("fetch_page", {"url": "https://otter.ai/pricing"})
    assert out["ok"] is True and out["title"] == "T"


def test_check_links_passes_list_through(monkeypatch):
    monkeypatch.setattr(research_core, "check_links",
                        lambda urls: {"checked": len(urls), "broken": urls[1:], "results": []})
    out = call("check_links", {"urls": ["https://a.example/", "https://b.example/"]})
    assert out["checked"] == 2 and out["broken"] == ["https://b.example/"]


def test_unknown_tool_is_rejected():
    with pytest.raises(Exception):
        asyncio.run(mcp.call_tool("no_such_tool", {}))
