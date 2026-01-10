"""
arXiv Data Extraction - Fetch papers from arXiv API.
"""

import arxiv
import json
from datetime import datetime, timedelta
from pathlib import Path
from tqdm import tqdm


def fetch_papers(
    categories: list[str] = ["cs.AI", "cs.LG", "cs.CV"],
    max_results: int = 5000,
    days_back: int = 730,
    output_path: str = "papers.json"
) -> list[dict]:
    """Fetch papers from arXiv."""
    
    query = " OR ".join([f"cat:{cat}" for cat in categories])
    start_date = datetime.now() - timedelta(days=days_back)
    
    print(f"Fetching up to {max_results} papers from {categories}")
    
    client = arxiv.Client(page_size=100, delay_seconds=3.0, num_retries=3)
    search = arxiv.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.SubmittedDate,
        sort_order=arxiv.SortOrder.Descending
    )
    
    papers = []
    
    try:
        for result in tqdm(client.results(search), total=max_results, desc="Fetching"):
            if result.published.replace(tzinfo=None) < start_date:
                continue
            
            papers.append({
                "id": f"arxiv_{result.entry_id.split('/')[-1].split('v')[0]}",
                "title": result.title.replace("\n", " ").strip(),
                "abstract": result.summary.replace("\n", " ").strip(),
                "authors": [a.name for a in result.authors],
                "categories": result.categories,
                "primary_category": result.primary_category,
                "published": result.published.isoformat(),
                "arxiv_url": result.entry_id,
                "pdf_url": result.pdf_url,
            })
            
    except Exception as e:
        print(f"Error: {e}")
    
    # Save
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(papers, f, indent=2)
    
    print(f"✓ Saved {len(papers)} papers to {output_path}")
    return papers


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-results", type=int, default=5000)
    parser.add_argument("--output", type=str, default="papers.json")
    args = parser.parse_args()
    
    fetch_papers(max_results=args.max_results, output_path=args.output)
