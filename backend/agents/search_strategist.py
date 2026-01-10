"""
Search Strategist Agent - Creates diverse search queries.
"""

from dataclasses import dataclass
from utils.llm_client import get_llm_client
from agents.query_analyzer import QueryAnalysis


SYSTEM_PROMPT = """You are a search strategist for academic paper retrieval.

Given query analysis, generate 2-4 diverse search strategies to find relevant papers.

Return JSON:
{
  "searches": [
    {"query": "main semantic search", "top_k": 15, "rationale": "why"},
    {"query": "alternative terms", "top_k": 10, "rationale": "why"},
    {"query": "related approach", "top_k": 10, "rationale": "why"}
  ],
  "strategy_notes": "brief explanation"
}

Guidelines:
- First query: main topic
- Include alternative terminology
- Keep queries concise (3-8 words)
- Total top_k: 25-40 papers"""


@dataclass
class SearchStrategy:
    query: str
    top_k: int
    rationale: str


@dataclass
class SearchPlan:
    searches: list[SearchStrategy]
    strategy_notes: str
    
    def to_query_list(self) -> list[dict]:
        return [{"query": s.query, "top_k": s.top_k} for s in self.searches]


class SearchStrategist:
    """Creates search strategies from query analysis."""
    
    def __init__(self):
        self.llm = get_llm_client()
    
    def create_strategy(self, analysis: QueryAnalysis) -> SearchPlan:
        """Create search plan from analysis."""
        
        prompt = f"""Create search strategies for:

Query: {analysis.raw_query}
Reformulated: {analysis.reformulated_query}
Topics: {', '.join(analysis.topics)}
Domains: {', '.join(analysis.domains)}
Intent: {analysis.intent}
Aspects: {', '.join(analysis.aspects)}"""

        result = self.llm.complete_json(SYSTEM_PROMPT, prompt)
        
        if "error" in result or not result.get("searches"):
            return self._fallback(analysis)
        
        searches = [
            SearchStrategy(
                query=s.get("query", ""),
                top_k=s.get("top_k", 10),
                rationale=s.get("rationale", "")
            )
            for s in result["searches"]
        ]
        
        return SearchPlan(
            searches=searches,
            strategy_notes=result.get("strategy_notes", "")
        )
    
    def _fallback(self, analysis: QueryAnalysis) -> SearchPlan:
        return SearchPlan(
            searches=[
                SearchStrategy(analysis.reformulated_query, 15, "Primary search"),
                SearchStrategy(" ".join(analysis.topics[:3]), 10, "Topic search")
            ],
            strategy_notes="Fallback strategy"
        )


def create_search_strategy(analysis: QueryAnalysis) -> SearchPlan:
    return SearchStrategist().create_strategy(analysis)
