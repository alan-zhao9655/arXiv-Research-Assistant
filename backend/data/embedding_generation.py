"""
Embedding Generation - Generate embeddings using OpenAI API.
"""

import json
import os
from pathlib import Path
from tqdm import tqdm
from openai import OpenAI
import dotenv

dotenv.load_dotenv()

def generate_embeddings(
    input_path: str = "papers.json",
    output_path: str = "papers_with_embeddings.json",
    batch_size: int = 100
) -> list[dict]:
    """Generate embeddings for papers using OpenAI."""
    
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
    
    # Load papers
    with open(input_path) as f:
        papers = json.load(f)
    print(f"Loaded {len(papers)} papers")
    
    # Check for existing progress
    output_file = Path(output_path)
    if output_file.exists():
        with open(output_file) as f:
            existing = json.load(f)
        done_ids = {p["id"] for p in existing if "embedding" in p}
        print(f"Resuming: {len(done_ids)} already done")
    else:
        done_ids = set()
    
    # Filter papers needing embeddings
    todo = [p for p in papers if p["id"] not in done_ids]
    print(f"Papers to embed: {len(todo)}")
    
    if not todo:
        return papers
    
    # Generate embeddings
    embedded = []
    
    for i in tqdm(range(0, len(todo), batch_size), desc="Embedding"):
        batch = todo[i:i + batch_size]
        texts = [f"{p['title']}\n\n{p['abstract']}" for p in batch]
        
        try:
            response = client.embeddings.create(
                model="text-embedding-3-small",
                input=texts
            )
            
            for paper, data in zip(batch, response.data):
                paper["embedding"] = data.embedding
                embedded.append(paper)
            
            # Checkpoint
            if len(embedded) % 500 == 0:
                _save(papers, embedded, done_ids, output_path)
                
        except Exception as e:
            print(f"Error: {e}")
            _save(papers, embedded, done_ids, output_path)
            raise
    
    _save(papers, embedded, done_ids, output_path)
    print(f"✓ Done! Embedding dimension: {len(embedded[0]['embedding'])}")
    return papers


def _save(all_papers, new_embedded, done_ids, path):
    """Save checkpoint."""
    embedded_dict = {p["id"]: p for p in new_embedded}
    result = [embedded_dict.get(p["id"], p) for p in all_papers]
    with open(path, "w") as f:
        json.dump(result, f)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="papers.json")
    parser.add_argument("--output", default="papers_with_embeddings.json")
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    
    generate_embeddings(args.input, args.output, args.batch_size)
