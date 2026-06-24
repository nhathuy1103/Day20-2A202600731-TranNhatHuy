"""Search client abstraction for ResearcherAgent."""

import json
import urllib.parse
import urllib.request

from multi_agent_research_lab.core.config import Settings, get_settings
from multi_agent_research_lab.core.schemas import SourceDocument


class SearchClient:
    """Provider-agnostic search client with local mock and optional Tavily support."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def search(self, query: str, max_results: int = 5) -> list[SourceDocument]:
        """Search for documents relevant to a query."""

        if self.settings.tavily_api_key:
            try:
                return self._search_tavily(query, max_results)
            except Exception:
                return self._search_mock(query, max_results)
        return self._search_mock(query, max_results)

    def _search_tavily(self, query: str, max_results: int) -> list[SourceDocument]:
        payload = json.dumps(
            {
                "api_key": self.settings.tavily_api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            "https://api.tavily.com/search",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.settings.timeout_seconds) as response:
            data = json.loads(response.read().decode("utf-8"))
        results = data.get("results", [])
        return [
            SourceDocument(
                title=item.get("title") or "Untitled source",
                url=item.get("url"),
                snippet=item.get("content") or item.get("snippet") or "",
                metadata={"provider": "tavily", "score": item.get("score")},
            )
            for item in results[:max_results]
        ]

    def _search_mock(self, query: str, max_results: int) -> list[SourceDocument]:
        encoded = urllib.parse.quote_plus(query)
        corpus = [
            SourceDocument(
                title="Effective agent workflows",
                url=f"mock://effective-agent-workflows?q={encoded}",
                snippet=(
                    "Agent workflows work best when each role has a narrow responsibility, clear state, "
                    "and guardrails such as max iterations and validation."
                ),
                metadata={"provider": "mock", "rank": 1},
            ),
            SourceDocument(
                title="Multi-agent research pattern",
                url=f"mock://multi-agent-research?q={encoded}",
                snippet=(
                    "A common research pattern routes from supervisor to researcher, analyst, and writer, "
                    "then records trace events for review."
                ),
                metadata={"provider": "mock", "rank": 2},
            ),
            SourceDocument(
                title="Benchmarking LLM agents",
                url=f"mock://benchmarking-agents?q={encoded}",
                snippet=(
                    "Useful benchmarks compare quality, latency, cost, citation coverage, and failure rate "
                    "against a single-agent baseline."
                ),
                metadata={"provider": "mock", "rank": 3},
            ),
            SourceDocument(
                title="Production guardrails for agent systems",
                url=f"mock://agent-guardrails?q={encoded}",
                snippet=(
                    "Production systems should include retries, timeouts, explicit fallbacks, structured "
                    "outputs, and observable handoffs."
                ),
                metadata={"provider": "mock", "rank": 4},
            ),
        ]
        return corpus[:max_results]
