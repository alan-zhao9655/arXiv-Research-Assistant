"""
Orchestrator - Coordinates multi-agent search workflow.
"""

import time
from dataclasses import dataclass, field
from typing import Generator, Optional

from agents import (
    QueryAnalyzer, QueryAnalysis, AnalyzerResponse, AnalysisStatus, analyze_query,
    SearchStrategist, SearchPlan,
    RelevanceRanker, RankingResult,
    ResponseSynthesizer
)
from agents.research_chat import ResearchChatAgent
from utils.pinecone_client import get_pinecone_client


@dataclass
class SearchResult:
    """Complete search result."""
    query: str
    response: str
    papers: list[dict]
    analysis: QueryAnalysis
    search_plan: SearchPlan
    ranking: RankingResult
    duration_ms: float = 0.0
    
    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "response": self.response,
            "papers": [
                {
                    "id": p.id,
                    "title": p.title,
                    "authors": p.authors,
                    "abstract": p.abstract[:500] + "..." if len(p.abstract) > 500 else p.abstract,
                    "published": p.published,
                    "arxiv_url": p.arxiv_url,
                    "pdf_url": p.pdf_url,
                    "categories": p.categories,
                    "relevance_score": p.relevance_score,
                    "reasoning": p.reasoning
                }
                for p in self.ranking.ranked_papers
            ],
            "metadata": {
                "intent": self.analysis.intent,
                "topics": self.analysis.topics,
                "papers_retrieved": len(self.papers),
                "papers_ranked": len(self.ranking.ranked_papers),
                "duration_ms": self.duration_ms
            }
        }


class Orchestrator:
    """
    Orchestrates multi-agent search workflow.
    
    Flow:
    1. start_conversation() → continue_conversation() → execute_search()
    2. After search: chat() for follow-up questions about papers
    3. refine_search() to search again with modifications
    """
    
    def __init__(self):
        self.query_analyzer = QueryAnalyzer()
        self.search_strategist = SearchStrategist()
        self.relevance_ranker = RelevanceRanker()
        self.response_synthesizer = ResponseSynthesizer()
        self._pinecone = None  # Lazy load
        
        self._pending_analysis: Optional[QueryAnalysis] = None
        self._conversation_active: bool = False
        self._last_result: Optional[SearchResult] = None
        self._chat_agent: Optional[ResearchChatAgent] = None  # For follow-up chat
    
    @property
    def pinecone(self):
        """Lazy load Pinecone client."""
        if self._pinecone is None:
            self._pinecone = get_pinecone_client()
        return self._pinecone
    
    # =========================================================================
    # Conversational API
    # =========================================================================
    
    def start_conversation(self, query: str) -> AnalyzerResponse:
        """Start conversational search."""
        self._conversation_active = True
        self._pending_analysis = None
        
        response = self.query_analyzer.start(query)
        
        if response.status == AnalysisStatus.READY:
            self._pending_analysis = response.analysis
        
        return response
    
    def continue_conversation(self, message: str) -> AnalyzerResponse:
        """Continue conversation with user response."""
        if not self._conversation_active:
            raise ValueError("No active conversation")
        
        response = self.query_analyzer.continue_conversation(message)
        
        if response.status == AnalysisStatus.READY:
            self._pending_analysis = response.analysis
        
        return response
    
    def execute_search(self, max_results: int = 10) -> SearchResult:
        """Execute search after conversation completes."""
        if not self._pending_analysis:
            raise ValueError("No analysis ready")
        
        analysis = self._pending_analysis
        self._conversation_active = False
        self._pending_analysis = None
        
        result = self._run_pipeline(analysis, max_results)
        self._last_result = result
        
        # Create chat agent with paper context
        papers_for_chat = [
            {
                "title": p.title,
                "authors": p.authors,
                "abstract": p.abstract,
                "published": p.published,
                "categories": p.categories,
                "arxiv_url": p.arxiv_url,
                "reasoning": p.reasoning
            }
            for p in result.ranking.ranked_papers
        ]
        self._chat_agent = ResearchChatAgent(papers_for_chat)
        
        return result
    
    def chat(self, message: str) -> str:
        """Continue conversation about the found papers."""
        if not self._chat_agent:
            raise ValueError("No papers found yet. Please search first.")
        
        return self._chat_agent.chat(message)
    
    def has_papers(self) -> bool:
        """Check if papers have been found."""
        return self._chat_agent is not None
    
    def has_previous_search(self) -> bool:
        """Check if there's a previous search result."""
        return self._last_result is not None
    
    def get_last_result(self) -> Optional[SearchResult]:
        """Get the last search result."""
        return self._last_result
    
    def get_chat_history(self) -> list[dict]:
        """Get chat history after papers found."""
        if self._chat_agent:
            return self._chat_agent.get_history()
        return []
    
    def get_conversation_history(self) -> list[dict]:
        return self.query_analyzer.conversation_history
    
    def cancel_conversation(self):
        self._reset()
    
    def _reset(self, clear_history: bool = True):
        self._conversation_active = False
        self._pending_analysis = None
        self.query_analyzer.reset()
        if clear_history:
            self._last_result = None
            self._chat_agent = None
    
    # =========================================================================
    # Simple One-Shot API
    # =========================================================================
    
    def search(self, query: str, max_results: int = 10) -> SearchResult:
        """One-shot search without clarification."""
        response = self.query_analyzer.start(query)
        
        if response.status == AnalysisStatus.READY:
            analysis = response.analysis
        else:
            analysis = analyze_query(query)
        
        self.query_analyzer.reset()
        return self._run_pipeline(analysis, max_results)
    
    # =========================================================================
    # Pipeline Execution
    # =========================================================================
    
    def _run_pipeline(self, analysis: QueryAnalysis, max_results: int) -> SearchResult:
        """Run the search pipeline."""
        start = time.time()
        
        # Create search strategy
        search_plan = self.search_strategist.create_strategy(analysis)
        
        # Retrieve papers
        papers = self.pinecone.multi_search(search_plan.to_query_list())
        
        # Rank results
        ranking = self.relevance_ranker.rank(analysis, papers, max_results)
        
        # Synthesize response
        synthesis = self.response_synthesizer.synthesize(analysis, ranking)
        
        return SearchResult(
            query=analysis.raw_query,
            response=synthesis.response_markdown,
            papers=papers,
            analysis=analysis,
            search_plan=search_plan,
            ranking=ranking,
            duration_ms=(time.time() - start) * 1000
        )
    
    def search_stream(self, query: str, max_results: int = 10) -> Generator[dict, None, None]:
        """Stream search with status updates."""
        yield {"type": "status", "data": "Analyzing query..."}
        
        response = self.query_analyzer.start(query)
        analysis = response.analysis if response.status == AnalysisStatus.READY else analyze_query(query)
        self.query_analyzer.reset()
        
        yield {"type": "status", "data": f"Topics: {', '.join(analysis.topics[:3])}"}
        
        yield {"type": "status", "data": "Creating search strategy..."}
        search_plan = self.search_strategist.create_strategy(analysis)
        
        yield {"type": "status", "data": f"Searching ({len(search_plan.searches)} queries)..."}
        papers = self.pinecone.multi_search(search_plan.to_query_list())
        
        yield {"type": "status", "data": f"Ranking {len(papers)} papers..."}
        ranking = self.relevance_ranker.rank(analysis, papers, max_results)
        
        yield {"type": "status", "data": "Generating response..."}
        for chunk in self.response_synthesizer.synthesize_stream(analysis, ranking):
            yield {"type": "chunk", "data": chunk}
        
        yield {
            "type": "done",
            "data": {
                "papers": [
                    {"id": p.id, "title": p.title, "authors": p.authors, 
                     "arxiv_url": p.arxiv_url, "relevance_score": p.relevance_score}
                    for p in ranking.ranked_papers
                ]
            }
        }


def search(query: str, max_results: int = 10) -> SearchResult:
    return Orchestrator().search(query, max_results)


if __name__ == "__main__":
    result = search("efficient attention mechanisms in transformers", max_results=5)
    print(f"Found {len(result.ranking.ranked_papers)} papers in {result.duration_ms:.0f}ms")
    print(result.response[:500])