"""SerpAPI search as a native CrewAI tool."""

import json

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from gtm_crew.research_core import serpapi_search


class SerpApiSearchInput(BaseModel):
    query: str = Field(..., description="The search query, e.g. 'Otter.ai pricing plans 2026'")
    num_results: int = Field(8, description="How many results to return (1-10)")
    news: bool = Field(False, description="True to search recent news instead of the web")


class SerpApiSearchTool(BaseTool):
    name: str = "serpapi_search"
    description: str = (
        "Search Google through SerpAPI. Returns result titles, URLs, snippets and dates. "
        "Use specific queries; open promising results with fetch_page to read the source."
    )
    args_schema: type[BaseModel] = SerpApiSearchInput

    def _run(self, query: str, num_results: int = 8, news: bool = False) -> str:
        result = serpapi_search(query, max(1, min(num_results, 10)), "google_news" if news else "google")
        result.pop("_cached_at_epoch", None)
        return json.dumps(result, ensure_ascii=False)
