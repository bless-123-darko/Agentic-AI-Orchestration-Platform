from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field
from tavily import TavilyClient

from core.config import settings


class WebSearchInput(BaseModel):
    query: str = Field(description="Search query")


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Search the web using Tavily. Returns top 5 results with title, URL, and snippet."
    args_schema = WebSearchInput

    def _run(self, query: str) -> list[dict]:
        api_key = getattr(settings, "TAVILY_API_KEY", None) or ""
        if not api_key:
            return [{"error": "TAVILY_API_KEY not configured"}]
        client = TavilyClient(api_key=api_key)
        response = client.search(query, max_results=5)
        if isinstance(response, list):
            results = response
        elif hasattr(response, "results"):
            results = response.results
        elif isinstance(response, dict):
            results = response.get("results", [])
        else:
            results = []
        return [
            {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", r.get("snippet", ""))}
            for r in (results[:5] if isinstance(results, list) else [])
        ]
