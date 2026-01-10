"""
Response Synthesizer Agent - Generates final response with paper summaries.
"""

from dataclasses import dataclass
from utils.llm_client import get_llm_client
from agents.query_analyzer import QueryAnalysis
from agents.relevance_ranker import RankingResult


SYSTEM_PROMPT = """You are a research synthesis agent for academic paper search.

Synthesize search results into a helpful response:
1. Brief overview (2-3 sentences)
2. Group papers by theme if applicable
3. Summarize key contributions
4. Highlight connections between papers
5. Note research gaps if apparent

Format in markdown:
- Use ## headers for themes
- Include paper title with arxiv link
- Keep summaries concise (2-4 sentences per paper)

Citation format: **[Paper Title](arxiv_url)** by Authors (Year)"""


@dataclass
class SynthesisResult:
    response_markdown: str
    paper_count: int


class ResponseSynthesizer:
    """Synthesizes search results into coherent response."""
    
    def __init__(self):
        self.llm = get_llm_client()
    
    def synthesize(self, analysis: QueryAnalysis, ranking: RankingResult) -> SynthesisResult:
        """Synthesize ranked papers into response."""
        
        papers_text = self._format_papers(ranking.ranked_papers)
        
        prompt = f"""Synthesize for query: {analysis.raw_query}

Intent: {analysis.intent}
Topics: {', '.join(analysis.topics)}

Coverage: {ranking.coverage_assessment}

Top Papers:
{papers_text}

Create helpful, organized response."""

        response = self.llm.complete(SYSTEM_PROMPT, prompt, max_tokens=4000)
        
        return SynthesisResult(
            response_markdown=response,
            paper_count=len(ranking.ranked_papers)
        )
    
    def synthesize_stream(self, analysis: QueryAnalysis, ranking: RankingResult):
        """Stream synthesis response."""
        
        papers_text = self._format_papers(ranking.ranked_papers)
        
        prompt = f"""Synthesize for query: {analysis.raw_query}

Intent: {analysis.intent}
Topics: {', '.join(analysis.topics)}

Top Papers:
{papers_text}"""

        for chunk in self.llm.stream(SYSTEM_PROMPT, prompt, max_tokens=4000, temperature=0.4):
            yield chunk
    
    def _format_papers(self, papers: list) -> str:
        lines = []
        for p in papers:
            year = p.published[:4] if p.published else "?"
            authors = ", ".join(p.authors[:3]) if p.authors else "Unknown"
            if p.authors and len(p.authors) > 3:
                authors += " et al."
            
            lines.append(f"""
### [{p.rank}] {p.title}
- Authors: {authors}
- Year: {year}
- URL: {p.arxiv_url}
- Relevance: {p.relevance_score:.2f}
- Why: {p.reasoning}
- Abstract: {p.abstract[:500]}...""")
        
        return "\n".join(lines)


def synthesize_response(analysis: QueryAnalysis, ranking: RankingResult) -> SynthesisResult:
    return ResponseSynthesizer().synthesize(analysis, ranking)
