"""
Pinecone Client - Vector search with OpenAI embeddings.
"""

import os
from openai import OpenAI
from pinecone import Pinecone
import dotenv
dotenv.load_dotenv()


class PineconeClient:
    """Pinecone vector search with OpenAI embeddings."""
    
    def __init__(
        self,
        index_name: str = "arxiv-papers",
        namespace: str = "default",
        embedding_model: str = "text-embedding-3-small"
    ):
        # OpenAI for embeddings
        openai_key = os.environ.get("OPENAI_API_KEY")
        if not openai_key:
            raise ValueError("OPENAI_API_KEY not set")
        self.openai = OpenAI(api_key=openai_key)
        self.embedding_model = embedding_model
        
        # Pinecone for vector search
        pinecone_key = os.environ.get("PINECONE_API_KEY")
        if not pinecone_key:
            raise ValueError("PINECONE_API_KEY not set")
        self.pc = Pinecone(api_key=pinecone_key)
        self.index = self.pc.Index(index_name)
        self.namespace = namespace
    
    def embed(self, text: str) -> list[float]:
        """Generate embedding for text."""
        response = self.openai.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def search(self, query: str, top_k: int = 10) -> list[dict]:
        """Search for similar papers."""
        query_embedding = self.embed(query)
        
        results = self.index.query(
            vector=query_embedding,
            namespace=self.namespace,
            top_k=top_k,
            include_metadata=True
        )
        
        return [
            {"id": m.id, "score": m.score, **m.metadata}
            for m in results.matches
        ]
    
    def multi_search(self, queries: list[dict], deduplicate: bool = True) -> list[dict]:
        """Execute multiple searches and combine results."""
        all_papers = []
        seen_ids = set()
        
        for i, q in enumerate(queries):
            results = self.search(q.get("query", ""), q.get("top_k", 10))
            
            for paper in results:
                if deduplicate and paper["id"] in seen_ids:
                    continue
                paper["source_query"] = q.get("query", "")
                paper["query_index"] = i
                all_papers.append(paper)
                seen_ids.add(paper["id"])
        
        return all_papers
    
    def get_stats(self) -> dict:
        """Get index statistics."""
        return self.index.describe_index_stats()


# Singleton
_client = None

def get_pinecone_client() -> PineconeClient:
    global _client
    if _client is None:
        _client = PineconeClient()
    return _client
