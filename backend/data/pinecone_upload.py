"""
Pinecone Upload - Upload embeddings to Pinecone.
"""

import json
import os
from tqdm import tqdm
from pinecone import Pinecone, ServerlessSpec
from openai import OpenAI
import dotenv
dotenv.load_dotenv()


def upload_to_pinecone(
    input_path: str = "papers_with_embeddings.json",
    index_name: str = "arxiv-papers",
    batch_size: int = 100
) -> dict:
    """Upload papers to Pinecone."""
    
    pc = Pinecone(api_key=os.environ.get("PINECONE_API_KEY"))
    
    # Load papers
    with open(input_path) as f:
        papers = json.load(f)
    
    papers = [p for p in papers if "embedding" in p]
    print(f"Papers with embeddings: {len(papers)}")
    
    if not papers:
        return {"uploaded": 0}
    
    # Get dimension from first paper
    dimension = len(papers[0]["embedding"])
    print(f"Embedding dimension: {dimension}")
    
    # Create index if needed
    existing = [idx.name for idx in pc.list_indexes()]
    if index_name not in existing:
        print(f"Creating index '{index_name}'...")
        pc.create_index(
            name=index_name,
            dimension=dimension,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )
    
    index = pc.Index(index_name)
    
    # Upload
    uploaded = 0
    for i in tqdm(range(0, len(papers), batch_size), desc="Uploading"):
        batch = papers[i:i + batch_size]
        vectors = [
            {
                "id": p["id"],
                "values": p["embedding"],
                "metadata": {
                    "title": p["title"][:500],
                    "abstract": p["abstract"][:1000],
                    "authors": p["authors"][:10],
                    "categories": p["categories"],
                    "published": p["published"],
                    "arxiv_url": p["arxiv_url"],
                    "pdf_url": p["pdf_url"]
                }
            }
            for p in batch
        ]
        index.upsert(vectors=vectors)
        uploaded += len(vectors)
    
    print(f"✓ Uploaded {uploaded} papers")
    return {"uploaded": uploaded}


def test_search(query: str = "transformer attention mechanisms", top_k: int = 5):
    """Test search on the index."""
    
    openai = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
    pc = Pinecone(api_key=os.environ.get("PINECONE_API_KEY"))
    
    # Embed query
    response = openai.embeddings.create(model="text-embedding-3-small", input=query)
    query_vec = response.data[0].embedding
    
    # Search
    index = pc.Index("arxiv-papers")
    results = index.query(vector=query_vec, top_k=top_k, include_metadata=True)
    
    print(f"\nQuery: '{query}'")
    print(f"Top {top_k} results:\n")
    
    for i, m in enumerate(results.matches, 1):
        print(f"{i}. [{m.score:.3f}] {m.metadata['title'][:70]}...")
    
    return results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="papers_with_embeddings.json")
    parser.add_argument("--index", default="arxiv-papers")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    
    upload_to_pinecone(args.input, args.index)
    
    if args.test:
        test_search()
