"""
Research Chat Agent - Continues conversation with paper context.
"""

from utils.llm_client import get_llm_client


SYSTEM_PROMPT = """You are a helpful research assistant. The user has searched for academic papers and received results.

Here are the papers that were found:

{papers_context}

Your role:
1. Answer questions about these specific papers
2. Compare papers, explain methodologies, highlight key contributions
3. Help the user understand the research landscape
4. Suggest which papers might be most relevant for their needs
5. Explain technical concepts mentioned in the papers

Be conversational and helpful. Reference papers by their title or number [1], [2], etc.
If the user asks about something not in these papers, you can still help but note that it's outside the search results.

If the user wants to search for different papers, tell them to click "New Search"."""


class ResearchChatAgent:
    """Handles follow-up conversation after papers are found."""
    
    def __init__(self, papers: list[dict]):
        self.llm = get_llm_client()
        self.papers = papers
        self.conversation_history = []
        self._system_prompt = self._build_system_prompt()
    
    def _build_system_prompt(self) -> str:
        """Build system prompt with paper context."""
        papers_text = []
        for i, p in enumerate(self.papers, 1):
            authors = ", ".join(p.get("authors", [])[:3])
            if len(p.get("authors", [])) > 3:
                authors += " et al."
            
            papers_text.append(f"""
[{i}] {p.get('title', 'Unknown')}
Authors: {authors}
Year: {p.get('published', '')[:4]}
Categories: {', '.join(p.get('categories', []))}
Abstract: {p.get('abstract', 'No abstract')}
Relevance: {p.get('reasoning', 'N/A')}
arXiv: {p.get('arxiv_url', '')}
""")
        
        return SYSTEM_PROMPT.format(papers_context="\n".join(papers_text))
    
    def chat(self, user_message: str) -> str:
        """Send a message and get a response."""
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # Build messages for API call
        messages = self._build_messages()
        
        response = self.llm.complete(
            self._system_prompt,
            self._format_conversation(),
            max_tokens=2048
        )
        
        self.conversation_history.append({
            "role": "assistant", 
            "content": response
        })
        
        return response
    
    def _format_conversation(self) -> str:
        """Format conversation history for the LLM."""
        if len(self.conversation_history) == 1:
            return self.conversation_history[0]["content"]
        
        # Include recent history for context
        recent = self.conversation_history[-10:]  # Last 10 messages
        formatted = []
        for msg in recent[:-1]:  # All except last (which is current)
            role = "User" if msg["role"] == "user" else "Assistant"
            formatted.append(f"{role}: {msg['content']}")
        
        formatted.append(f"User: {self.conversation_history[-1]['content']}")
        return "\n\n".join(formatted)
    
    def _build_messages(self) -> list[dict]:
        """Build message list for API."""
        return self.conversation_history.copy()
    
    def get_history(self) -> list[dict]:
        """Get conversation history."""
        return self.conversation_history.copy()
    
    def update_papers(self, papers: list[dict]):
        """Update papers context (after refinement)."""
        self.papers = papers
        self._system_prompt = self._build_system_prompt()