# arXiv Research Assistant

A multi-agent RAG (Retrieval-Augmented Generation) system for academic paper search and research assistance. This conversational AI helps researchers discover relevant papers through natural language queries, provides intelligent summaries, and enables follow-up discussions about the retrieved papers.

## Project Overview

This project implements a sophisticated research assistant that combines:
- **Conversational query understanding** with multi-turn clarification
- **Semantic search** over academic papers using vector embeddings
- **Multi-agent orchestration** for query analysis, search strategy, ranking, and synthesis
- **Continuous chat** for follow-up questions about retrieved papers

## Assumptions & Scope

| Assumption | Rationale |
|------------|-----------|
| **AI/ML papers only** | Demo focuses on `cs.AI`, `cs.LG`, `cs.CV` categories to keep the vector database manageable and search fast |
| **~5,000 papers indexed** | Limited dataset for demonstration; production could scale to millions |
| **GPT-5-mini for LLM** | Chosen for cost-efficiency and fast response times while maintaining quality |
| **OpenAI text-embedding-3-small** | 1536-dimensional embeddings balance quality and cost |
| **Pinecone Serverless** | Free tier sufficient for demo; auto-scales for production |
| **Last 2 years of papers** | Focus on recent research; configurable in data pipeline |

## System Architecture
![System Architecture Diagram](screenshots/system_architecture.png)

## Conversation Flow
![Conversation Flow Diagram](screenshots/conversation_flow.png)

## Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **Frontend** | React 18 | UI framework |
| | Vite | Build tool & dev server |
| | Tailwind CSS | Styling |
| | Lucide React | Icons |
| | React Markdown | Render LLM responses |
| **Backend** | Python 3.11+ | Runtime |
| | FastAPI | REST API framework |
| | Pydantic | Data validation |
| | Uvicorn | ASGI server |
| **AI/ML** | OpenAI GPT-5-mini | LLM for agents |
| | OpenAI text-embedding-3-small | Vector embeddings |
| **Database** | Pinecone (Serverless) | Vector storage & search |
| **Data Source** | arXiv API | Academic papers |

## Project Structure

```
arXiv-Research-Assistant/
├── backend/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── query_analyzer.py      # Multi-turn query understanding
│   │   ├── search_strategist.py   # Generates diverse search queries
│   │   ├── relevance_ranker.py    # Re-ranks retrieved papers
│   │   ├── response_synthesizer.py # Creates summaries
│   │   └── research_chat.py       # Follow-up conversation handler
│   ├── data/
│   │   ├── __init__.py
│   │   ├── data_extraction.py     # Fetch papers from arXiv
│   │   ├── embedding_generation.py # Generate OpenAI embeddings
│   │   └── pinecone_upload.py     # Upload to vector DB
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── llm_client.py          # OpenAI API wrapper
│   │   └── pinecone_client.py     # Pinecone client
│   ├── main.py                    # FastAPI application
│   ├── orchestrator.py            # Agent coordination
│   ├── run_pipeline.py            # Data pipeline runner
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.js          # API client
│   │   ├── components/
│   │   │   ├── Landing.jsx        # Landing page
│   │   │   ├── Chat.jsx           # Main chat interface
│   │   │   ├── ChatMessage.jsx    # Message bubbles
│   │   │   └── PaperCard.jsx      # Paper display cards
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── .env
├── .gitignore
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- Node.js 18 or higher
- OpenAI API key
- Pinecone API key (free tier available)

### 1. Clone the Repository

```bash
git clone https://github.com/alan-zhao9655/arXiv-Research-Assistant.git
cd arXiv-Research-Assistant
```

### 2. Backend Setup

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp ../.env
# Edit .env and add your API keys:
# OPENAI_API_KEY=sk-your-key-here
# PINECONE_API_KEY=your-pinecone-key-here
```

### 3. Run Data Pipeline (First Time Only)

```bash
# Make sure you're in backend/ with venv activated
cd backend

# Run full pipeline: extract → embed → upload
python run_pipeline.py --stage all --max-results 1000 --test

# Or run individual stages:
python run_pipeline.py --stage extract --max-results 5000
python run_pipeline.py --stage embed
python run_pipeline.py --stage upload --test
```

### 4. Start Backend Server

```bash
cd backend
source venv/bin/activate  # If not already activated
python main.py

# Server runs at http://localhost:8000
# API docs at http://localhost:8000/docs
```

### 5. Frontend Setup

```bash
# Open new terminal, navigate to frontend
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Frontend runs at http://localhost:5173
```

### 6. Access the Application

Open your browser and go to: **http://localhost:5173**

## Screenshots

### Landing Page
<!-- Add screenshot here -->
![Landing Page](screenshots/landing_page.png)
*Landing page with hero section and feature highlights*

### Search Conversation
<!-- Add screenshot here -->
![Search Conversation](screenshots/conversation.png)
*Multi-turn conversation with query clarification*

### Results with Paper Cards
<!-- Add screenshot here -->
![Results](screenshots/results.png)
*Search results with paper cards and AI-generated summary*

### Follow-up Chat
<!-- Add screenshot here -->
![Follow-up Chat](screenshots/followup.png)
*Continuous conversation about retrieved papers*

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/search` | One-shot search (no clarification) |
| `POST` | `/api/conversation/start` | Start conversational search |
| `POST` | `/api/conversation/continue` | Continue with clarification response |
| `POST` | `/api/conversation/execute` | Execute search after analysis ready |
| `POST` | `/api/chat` | Follow-up questions about papers |
| `DELETE` | `/api/conversation` | Cancel and start new search |

## Acknowledgments

- [arXiv](https://arxiv.org/) for providing open access to research papers
- [OpenAI](https://openai.com/) for GPT and embedding models
- [Pinecone](https://pinecone.io/) for vector database infrastructure
