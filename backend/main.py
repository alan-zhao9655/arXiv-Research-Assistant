"""
FastAPI Server for arXiv Research Assistant.
"""

import os
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

from orchestrator import Orchestrator
from agents import AnalysisStatus


# =============================================================================
# Models
# =============================================================================

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)
    max_results: int = Field(default=10, ge=1, le=20)


class ConversationStartRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


class ConversationContinueRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)


class ConversationExecuteRequest(BaseModel):
    max_results: int = Field(default=10, ge=1, le=20)


# =============================================================================
# App Setup
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    required = ["OPENAI_API_KEY", "PINECONE_API_KEY"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        print(f"⚠️  Missing: {missing}")
    else:
        print("✓ API keys configured")
    yield
    print("Shutting down...")


app = FastAPI(
    title="arXiv Research Assistant",
    description="Multi-agent RAG system for academic paper search",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Session storage (in production use Redis)
_sessions: dict[str, Orchestrator] = {}


def get_orchestrator(session_id: str = "default") -> Orchestrator:
    if session_id not in _sessions:
        _sessions[session_id] = Orchestrator()
    return _sessions[session_id]


def clear_session(session_id: str = "default"):
    if session_id in _sessions:
        _sessions[session_id].cancel_conversation()
        del _sessions[session_id]


# =============================================================================
# Endpoints
# =============================================================================

@app.get("/api/health")
async def health():
    """Health check."""
    return {"status": "healthy"}


@app.post("/api/search")
async def search(request: SearchRequest):
    """One-shot search (no clarification)."""
    try:
        orchestrator = Orchestrator()
        result = orchestrator.search(request.query, request.max_results)
        return result.to_dict()
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/search/stream")
async def search_stream(query: str, max_results: int = 10):
    """Stream search results."""
    if len(query) < 3:
        raise HTTPException(400, "Query too short")
    
    async def generate():
        try:
            orchestrator = Orchestrator()
            for event in orchestrator.search_stream(query, max_results):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/api/conversation/start")
async def conversation_start(request: ConversationStartRequest, session_id: str = "default"):
    """Start conversational search."""
    try:
        clear_session(session_id)
        print(f"[DEBUG] Starting conversation with query: {request.query}")
        
        orchestrator = get_orchestrator(session_id)
        print("[DEBUG] Orchestrator created")
        
        response = orchestrator.start_conversation(request.query)
        print(f"[DEBUG] Response status: {response.status}")
        
        result = {
            "status": response.status.value,
            "message": response.message,
            "clarification_type": response.clarification_type,
            "conversation_history": orchestrator.get_conversation_history()
        }
        
        if response.status == AnalysisStatus.READY:
            result["analysis"] = response.analysis.to_dict()
        
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(500, str(e))


@app.post("/api/conversation/continue")
async def conversation_continue(request: ConversationContinueRequest, session_id: str = "default"):
    """Continue conversation."""
    try:
        orchestrator = get_orchestrator(session_id)
        
        if not orchestrator._conversation_active:
            raise HTTPException(400, "No active conversation")
        
        response = orchestrator.continue_conversation(request.message)
        
        result = {
            "status": response.status.value,
            "message": response.message,
            "clarification_type": response.clarification_type,
            "conversation_history": orchestrator.get_conversation_history()
        }
        
        if response.status == AnalysisStatus.READY:
            result["analysis"] = response.analysis.to_dict()
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/api/conversation/execute")
async def conversation_execute(request: ConversationExecuteRequest, session_id: str = "default"):
    """Execute search after conversation."""
    try:
        orchestrator = get_orchestrator(session_id)
        
        if not orchestrator._pending_analysis:
            raise HTTPException(400, "No analysis ready")
        
        result = orchestrator.execute_search(request.max_results)
        # Don't clear session - we need it for follow-up chat!
        
        return result.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.delete("/api/conversation")
async def conversation_cancel(session_id: str = "default"):
    """Cancel conversation and start fresh."""
    clear_session(session_id)
    return {"status": "cancelled"}


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


@app.post("/api/chat")
async def chat(request: ChatRequest, session_id: str = "default"):
    """Continue conversation about found papers."""
    try:
        orchestrator = get_orchestrator(session_id)
        
        if not orchestrator.has_papers():
            raise HTTPException(400, "No papers found yet. Please search first.")
        
        response = orchestrator.chat(request.message)
        return {
            "response": response,
            "chat_history": orchestrator.get_chat_history()
        }
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(500, str(e))


class RefineRequest(BaseModel):
    refinement: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=10, ge=1, le=20)


if __name__ == "__main__":
    import uvicorn
    print("Starting server at http://localhost:8000")
    print("API docs at http://localhost:8000/docs")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)