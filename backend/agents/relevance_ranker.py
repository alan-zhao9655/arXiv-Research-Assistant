"""
Relevance Ranker Agent - Re-ranks retrieved papers.
"""

from dataclasses import dataclass
from utils.llm_client import get_llm_client
from agents.query_analyzer import QueryAnalysis


SYSTEM_PROMPT = """You are a relevance ranking agent for academic paper search.

Re-rank papers by:
1. Semantic relevance to query
2. Recency (prefer recent unless historical needed)
3. Diversity of approaches

Return JSON:
{
  "ranked_papers": [
    {"id": "arxiv_xxx", "rank": 1, "relevance_score": 0.95, "reasoning": "why"}
  ],
  "coverage_assessment": "how well results cover the query",
  "needs_more_retrieval": false
}

Return top 10-15 most relevant papers."""


@dataclass
class RankedPaper:
    id: str
    rank: int
    relevance_score: float
    reasoning: str
    title: str = ""
    abstract: str = ""
    authors: list = None
    published: str = ""
    arxiv_url: str = ""
    pdf_url: str = ""
    categories: list = None
    vector_score: float = 0.0


@dataclass
class RankingResult:
    ranked_papers: list[RankedPaper]
    excluded_count: int
    coverage_assessment: str
    needs_more_retrieval: bool


class RelevanceRanker:
    """Re-ranks papers based on relevance."""
    
    def __init__(self):
        self.llm = get_llm_client()
    
    def rank(
        self, 
        analysis: QueryAnalysis,
        papers: list[dict],
        max_results: int = 10
    ) -> RankingResult:
        """Rank papers by relevance."""
        
        papers_text = self._format_papers(papers[:30])
        
        prompt = f"""Re-rank for query: {analysis.raw_query}

Intent: {analysis.intent}
Topics: {', '.join(analysis.topics)}
Time preference: {analysis.time_preference}

Papers:
{papers_text}

Return top {max_results} most relevant."""

        result = self.llm.complete_json(SYSTEM_PROMPT, prompt, max_tokens=3000)
        
        if "error" in result:
            return self._fallback(papers, max_results)
        
        return self._build_result(result, papers)
    
    def _format_papers(self, papers: list[dict]) -> str:
        lines = []
        for i, p in enumerate(papers, 1):
            abstract = p.get("abstract", "")[:300]
            lines.append(f"""
[{i}] ID: {p.get('id')}
Title: {p.get('title', 'N/A')}
Categories: {p.get('categories', [])}
Published: {p.get('published', '')[:10]}
Score: {p.get('score', 0):.3f}
Abstract: {abstract}...""")
        return "\n".join(lines)
    
    def _build_result(self, result: dict, papers: list[dict]) -> RankingResult:
        paper_lookup = {p["id"]: p for p in papers}
        
        ranked = []
        for rp in result.get("ranked_papers", []):
            pid = rp.get("id", "")
            orig = paper_lookup.get(pid, {})
            
            ranked.append(RankedPaper(
                id=pid,
                rank=rp.get("rank", 0),
                relevance_score=rp.get("relevance_score", 0.0),
                reasoning=rp.get("reasoning", ""),
                title=orig.get("title", ""),
                abstract=orig.get("abstract", ""),
                authors=orig.get("authors", []),
                published=orig.get("published", ""),
                arxiv_url=orig.get("arxiv_url", ""),
                pdf_url=orig.get("pdf_url", ""),
                categories=orig.get("categories", []),
                vector_score=orig.get("score", 0.0)
            ))
        
        return RankingResult(
            ranked_papers=ranked,
            excluded_count=len(result.get("excluded_papers", [])),
            coverage_assessment=result.get("coverage_assessment", ""),
            needs_more_retrieval=result.get("needs_more_retrieval", False)
        )
    
    def _fallback(self, papers: list[dict], max_results: int) -> RankingResult:
        ranked = [
            RankedPaper(
                id=p.get("id", ""),
                rank=i,
                relevance_score=p.get("score", 0.0),
                reasoning="Vector similarity",
                title=p.get("title", ""),
                abstract=p.get("abstract", ""),
                authors=p.get("authors", []),
                published=p.get("published", ""),
                arxiv_url=p.get("arxiv_url", ""),
                pdf_url=p.get("pdf_url", ""),
                categories=p.get("categories", []),
                vector_score=p.get("score", 0.0)
            )
            for i, p in enumerate(papers[:max_results], 1)
        ]
        return RankingResult(ranked, 0, "Fallback ranking", False)


def rank_papers(analysis: QueryAnalysis, papers: list[dict], max_results: int = 10) -> RankingResult:
    return RelevanceRanker().rank(analysis, papers, max_results)
