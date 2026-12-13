"""MCP research server, used by both the CrewAI and the n8n implementations.

Start:   python -m gtm_crew.mcp_server
URL:     http://<MCP_HOST>:<MCP_PORT>/mcp   (streamable HTTP, stateless, JSON responses)

Set MCP_HOST=0.0.0.0 to accept connections from another machine (e.g. n8n on a VM).
"""

import logging
import os

from mcp.server.fastmcp import FastMCP

from gtm_crew import research_core

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

mcp = FastMCP(
    "gtm-research",
    instructions="Research tools for market and competitor analysis: web search, page reading, and link checking.",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8000")),
    stateless_http=True,   # each request stands alone: easy to call with curl and from n8n
    json_response=True,    # plain JSON instead of an SSE stream
)


@mcp.tool()
def web_search(query: str, num_results: int = 8, news: bool = False) -> dict:
    """Search the web (Google via SerpAPI). Set news=True for recent news articles.
    Returns titles, URLs, snippets, and dates."""
    return research_core.serpapi_search(query, num_results, "google_news" if news else "google")


@mcp.tool()
def fetch_page(url: str) -> dict:
    """Read a web page (e.g. a competitor's pricing or product page) and return its
    title and readable text, with the retrieval timestamp."""
    return research_core.fetch_page(url)


@mcp.tool()
def check_links(urls: list[str]) -> dict:
    """Check that a list of source URLs is reachable. Returns the status of each URL
    and the list of broken links."""
    return research_core.check_links(urls)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
