"""
FastAPI Backend for SQL Assistant
Provides REST API endpoints for the React frontend.
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

load_dotenv()

# Import from app module
from app import (
    query,
    create_conversation,
    get_conversation,
    list_conversations,
    delete_conversation,
    get_trace,
    get_conversation_traces,
    get_tool_stats,
    get_tables,
    get_table_metadata,
    get_all_metadata,
    execute_sql,
    health_check
)

# Create FastAPI app
app = FastAPI(
    title="SQL Assistant API",
    description="Natural language to SQL query assistant",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Request/Response Models ====================

class QueryRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    user_id: Optional[str] = None


class QueryResponse(BaseModel):
    query: str
    sql: str
    results: List[Dict[str, Any]]
    columns: List[str]
    row_count: int
    was_truncated: bool
    analysis: str
    error: Optional[str]
    status: str
    warnings: List[str]
    conversation_id: str
    message_id: Optional[str]


class ConversationCreate(BaseModel):
    user_id: Optional[str] = None


class SQLExecuteRequest(BaseModel):
    sql: str


# ==================== Endpoints ====================

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "SQL Assistant API", "version": "1.0.0"}


@app.get("/health")
async def get_health():
    """Health check endpoint."""
    return health_check()


# Conversations

@app.post("/conversations")
async def api_create_conversation(request: ConversationCreate = None):
    """Create a new conversation."""
    user_id = request.user_id if request else None
    return create_conversation(user_id)


@app.get("/conversations")
async def api_list_conversations(user_id: str = None, limit: int = 50):
    """List all conversations."""
    return list_conversations(user_id, limit)


@app.get("/conversations/{conversation_id}")
async def api_get_conversation(conversation_id: str):
    """Get a specific conversation."""
    conv = get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@app.delete("/conversations/{conversation_id}")
async def api_delete_conversation(conversation_id: str):
    """Delete a conversation."""
    success = delete_conversation(conversation_id)
    return {"success": success}


# Queries

@app.post("/query")
async def api_query(request: QueryRequest):
    """Process a natural language query."""
    result = query(
        user_query=request.query,
        conversation_id=request.conversation_id,
        user_id=request.user_id
    )
    return result


@app.post("/sql/execute")
async def api_execute_sql(request: SQLExecuteRequest):
    """Execute a raw SQL query."""
    return execute_sql(request.sql)


# Traces

@app.get("/traces/{trace_id}")
async def api_get_trace(trace_id: str):
    """Get trace details for debugging."""
    trace = get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace


@app.get("/conversations/{conversation_id}/traces")
async def api_get_conversation_traces(conversation_id: str):
    """Get all traces for a conversation."""
    return get_conversation_traces(conversation_id)


@app.get("/stats/tools")
async def api_get_tool_stats(conversation_id: str = None):
    """Get tool usage statistics."""
    return get_tool_stats(conversation_id)


# Metadata

@app.get("/tables")
async def api_get_tables():
    """Get list of available tables."""
    return {"tables": get_tables()}


@app.get("/tables/{table_name}")
async def api_get_table_metadata(table_name: str):
    """Get metadata for a specific table."""
    metadata = get_table_metadata(table_name)
    if not metadata:
        raise HTTPException(status_code=404, detail="Table not found")
    return metadata


@app.get("/metadata")
async def api_get_all_metadata():
    """Get metadata for all tables."""
    return get_all_metadata()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
