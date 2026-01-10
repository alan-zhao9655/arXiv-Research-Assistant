"""
Data Pipeline Runner - Orchestrates extraction, embedding, and upload.
"""

import os
import sys
import argparse
from pathlib import Path
import dotenv

dotenv.load_dotenv()

sys.path.insert(0, str(Path(__file__).parent / "data"))


def main():
    parser = argparse.ArgumentParser(description="arXiv Data Pipeline")
    parser.add_argument("--stage", choices=["extract", "embed", "upload", "all"], default="all")
    parser.add_argument("--max-results", type=int, default=5000)
    parser.add_argument("--test", action="store_true", help="Run test query after upload")
    args = parser.parse_args()
    
    # Check API keys
    if args.stage in ["embed", "upload", "all"]:
        if not os.environ.get("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY not set")
            print("   export OPENAI_API_KEY='sk-...'")
            sys.exit(1)
    
    if args.stage in ["upload", "all"]:
        if not os.environ.get("PINECONE_API_KEY"):
            print("❌ PINECONE_API_KEY not set")
            print("   export PINECONE_API_KEY='...'")
            sys.exit(1)
    
    # Run stages
    if args.stage in ["extract", "all"]:
        print("\n" + "="*50)
        print("STAGE 1: Extract papers from arXiv")
        print("="*50)
        from data_extraction import fetch_papers
        fetch_papers(max_results=args.max_results)
    
    if args.stage in ["embed", "all"]:
        print("\n" + "="*50)
        print("STAGE 2: Generate embeddings")
        print("="*50)
        from embedding_generation import generate_embeddings
        generate_embeddings()
    
    if args.stage in ["upload", "all"]:
        print("\n" + "="*50)
        print("STAGE 3: Upload to Pinecone")
        print("="*50)
        from pinecone_upload import upload_to_pinecone, test_search
        upload_to_pinecone()
        
        if args.test:
            print("\n" + "-"*50)
            print("Testing search...")
            test_search()
    
    print("\n" + "="*50)
    print("✓ Pipeline complete!")
    print("="*50)


if __name__ == "__main__":
    main()
