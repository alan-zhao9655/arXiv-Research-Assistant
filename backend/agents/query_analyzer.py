"""
Query Analyzer Agent - Analyzes queries with multi-turn clarification.
"""

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from utils.llm_client import get_llm_client


class AnalysisStatus(Enum):
    NEEDS_CLARIFICATION = "needs_clarification"
    READY = "ready"
    CANCELLED = "cancelled"


@dataclass
class QueryAnalysis:
    """Structured query analysis result."""
    topics: list[str]
    domains: list[str]
    intent: str  # exploratory, specific, comparative, recent
    aspects: list[str]
    time_preference: str  # recent, any, historical
    reformulated_query: str
    raw_query: str
    confidence: float = 1.0
    
    def to_dict(self) -> dict:
        return {
            "topics": self.topics,
            "domains": self.domains,
            "intent": self.intent,
            "aspects": self.aspects,
            "time_preference": self.time_preference,
            "reformulated_query": self.reformulated_query,
            "raw_query": self.raw_query,
            "confidence": self.confidence
        }


@dataclass
class AnalyzerResponse:
    """Response from the analyzer."""
    status: AnalysisStatus
    message: Optional[str] = None
    analysis: Optional[QueryAnalysis] = None
    clarification_type: Optional[str] = None


@dataclass
class ConversationState:
    """Tracks multi-turn conversation."""
    original_query: str
    history: list[dict] = field(default_factory=list)
    clarifications_asked: int = 0
    max_clarifications: int = 3
    
    def add(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
    
    def format_history(self) -> str:
        return "\n".join(f"{h['role'].title()}: {h['content']}" for h in self.history)


SYSTEM_PROMPT = """You are a research query analyzer for an academic paper search system.

Analyze the user's query and decide:
1. If clear enough to search → proceed with analysis
2. If ambiguous/vague/greeting → ask ONE focused clarifying question

WHEN TO CLARIFY:
- Greetings like "hi", "hello", "hey" (ask what they want to research)
- Very short/vague queries ("transformers", "AI")
- Multiple interpretations possible
- Domain unclear and would affect results

WHEN TO PROCEED:
- Clear topic + context
- Standard research questions

IMPORTANT: When you proceed, the "reformulated_query" should capture the ACTUAL research intent, not greetings or filler words.

Return JSON:
{
  "decision": "proceed" | "clarify",
  "confidence": 0.0-1.0,
  
  // If clarify:
  "clarification_question": "Your question",
  "clarification_type": "topic|scope|intent|timeframe|domain",
  
  // If proceed:
  "analysis": {
    "topics": ["topic1", "topic2"],
    "domains": ["cs.LG", "cs.CV"],
    "intent": "exploratory|specific|comparative|recent",
    "aspects": ["methodology", "efficiency"],
    "time_preference": "recent|any|historical",
    "reformulated_query": "actual research query for semantic search"
  }
}

Be conversational when asking questions."""


FOLLOWUP_PROMPT = """Continue analyzing based on this conversation:

{history}

User just responded. Decide to proceed or ask another question (max 2-3 total).

IMPORTANT: When you decide to proceed, your analysis should be based on the USER'S ACTUAL RESEARCH INTENT from the conversation, NOT the initial greeting or vague messages.

Extract the real research topic from what the user described they want to research.

Return JSON with "decision": "proceed"|"clarify" and appropriate fields.
When proceeding, make sure "reformulated_query" captures the actual research topic."""


class QueryAnalyzer:
    """Multi-turn query analyzer."""
    
    def __init__(self):
        self.llm = get_llm_client()
        self.state: Optional[ConversationState] = None
    
    def start(self, query: str) -> AnalyzerResponse:
        """Start analyzing a query."""
        self.state = ConversationState(original_query=query)
        self.state.add("user", query)
        
        result = self.llm.complete_json(
            SYSTEM_PROMPT,
            f"Analyze this research query:\n\n{query}"
        )
        
        return self._process(result, query)
    
    def continue_conversation(self, message: str) -> AnalyzerResponse:
        """Continue with user's response."""
        if not self.state:
            raise ValueError("No active conversation")
        
        self.state.add("user", message)
        self.state.clarifications_asked += 1
        
        if self.state.clarifications_asked >= self.state.max_clarifications:
            return self._force_analysis()
        
        prompt = FOLLOWUP_PROMPT.format(history=self.state.format_history())
        result = self.llm.complete_json(prompt, f"User's response: {message}")
        
        # Pass the latest user message as context, not original query
        return self._process(result, message)
    
    def _process(self, result: dict, query: str) -> AnalyzerResponse:
        """Process LLM response."""
        if "error" in result:
            return self._default_response(query)
        
        decision = result.get("decision", "proceed")
        
        if decision == "clarify":
            question = result.get("clarification_question", "Could you tell me more?")
            self.state.add("assistant", question)
            return AnalyzerResponse(
                status=AnalysisStatus.NEEDS_CLARIFICATION,
                message=question,
                clarification_type=result.get("clarification_type")
            )
        
        # Use reformulated_query as the actual query
        analysis_data = result.get("analysis", {})
        reformulated = analysis_data.get("reformulated_query", query)
        
        # If we had a conversation, use reformulated query as raw_query
        if self.state and len(self.state.history) > 2:
            actual_query = reformulated
        else:
            actual_query = query
        
        analysis = self._build_analysis(analysis_data, actual_query)
        analysis.confidence = result.get("confidence", 0.8)
        
        return AnalyzerResponse(
            status=AnalysisStatus.READY,
            message=f"I'll search for {', '.join(analysis.topics[:3])}.",
            analysis=analysis
        )
    
    def _build_analysis(self, data: dict, query: str) -> QueryAnalysis:
        return QueryAnalysis(
            topics=data.get("topics", [query]),
            domains=data.get("domains", ["cs.LG", "cs.AI"]),
            intent=data.get("intent", "exploratory"),
            aspects=data.get("aspects", ["methodology"]),
            time_preference=data.get("time_preference", "any"),
            reformulated_query=data.get("reformulated_query", query),
            raw_query=query
        )
    
    def _default_response(self, query: str) -> AnalyzerResponse:
        return AnalyzerResponse(
            status=AnalysisStatus.READY,
            message="I'll search with your query.",
            analysis=self._build_analysis({}, query)
        )
    
    def _force_analysis(self) -> AnalyzerResponse:
        """Force analysis after max clarifications."""
        prompt = f"""Based on this conversation, extract the user's ACTUAL research intent.
Ignore greetings like "hi", "hello" - focus on what they actually want to research.

Conversation:
{self.state.format_history()}

Return JSON with the research analysis. The reformulated_query should capture what they actually want to find."""
        
        result = self.llm.complete_json(SYSTEM_PROMPT, prompt)
        
        # Use reformulated query as the actual query
        analysis_data = result.get("analysis", {})
        reformulated = analysis_data.get("reformulated_query", self.state.original_query)
        
        analysis = self._build_analysis(analysis_data, reformulated)
        return AnalyzerResponse(
            status=AnalysisStatus.READY,
            message="I'll search based on our conversation.",
            analysis=analysis
        )
    
    def reset(self):
        self.state = None
    
    @property
    def conversation_history(self) -> list[dict]:
        return self.state.history if self.state else []


def analyze_query(query: str) -> QueryAnalysis:
    """One-shot analysis (backward compatible)."""
    analyzer = QueryAnalyzer()
    response = analyzer.start(query)
    return response.analysis if response.analysis else analyzer._build_analysis({}, query)


# Interactive test
if __name__ == "__main__":
    print("Query Analyzer Test")
    print("="*50)
    
    analyzer = QueryAnalyzer()
    
    while True:
        query = input("\n🔍 Query: ").strip()
        if query.lower() == "quit":
            break
        
        response = analyzer.start(query)
        
        while response.status == AnalysisStatus.NEEDS_CLARIFICATION:
            print(f"\n🤖 {response.message}")
            reply = input("👤 Response: ").strip()
            if reply.lower() in ["quit", "skip"]:
                break
            response = analyzer.continue_conversation(reply)
        
        if response.status == AnalysisStatus.READY:
            print(f"\n✅ {response.message}")
            a = response.analysis
            print(f"   Topics: {a.topics}")
            print(f"   Intent: {a.intent}")
            print(f"   Confidence: {a.confidence:.0%}")
        
        analyzer.reset()