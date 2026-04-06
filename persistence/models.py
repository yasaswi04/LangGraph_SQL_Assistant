"""Data models for conversation persistence."""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Any, Optional
import uuid


@dataclass
class ToolCall:
    """Represents a tool call made by the agent."""
    tool_name: str
    tool_args: Dict[str, Any]
    tool_result: Any
    timestamp: datetime = field(default_factory=datetime.utcnow)
    duration_ms: Optional[float] = None
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "tool_args": self.tool_args,
            "tool_result": str(self.tool_result)[:5000],  # Truncate large results
            "timestamp": self.timestamp.isoformat(),
            "duration_ms": self.duration_ms,
            "error": self.error
        }


@dataclass
class AgentTrace:
    """Traces agent execution for debugging."""
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    conversation_id: str = ""
    message_id: str = ""
    
    # LLM calls
    llm_calls: List[Dict[str, Any]] = field(default_factory=list)
    
    # Tool calls
    tool_calls: List[ToolCall] = field(default_factory=list)
    
    # Nodes visited in the graph
    nodes_visited: List[str] = field(default_factory=list)
    
    # Timing
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    total_duration_ms: Optional[float] = None
    
    # Tokens used
    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    
    # Errors
    errors: List[str] = field(default_factory=list)
    
    def add_tool_call(self, tool_call: ToolCall):
        self.tool_calls.append(tool_call)
    
    def add_node(self, node_name: str):
        self.nodes_visited.append(node_name)
    
    def add_llm_call(self, model: str, messages: List[Dict], response: str, tokens: Dict[str, int] = None):
        self.llm_calls.append({
            "model": model,
            "messages": messages[-3:],  # Keep last 3 messages for context
            "response": response[:1000],  # Truncate long responses
            "tokens": tokens or {},
            "timestamp": datetime.utcnow().isoformat()
        })
        if tokens:
            self.prompt_tokens += tokens.get("prompt_tokens", 0)
            self.completion_tokens += tokens.get("completion_tokens", 0)
            self.total_tokens = self.prompt_tokens + self.completion_tokens
    
    def complete(self):
        self.end_time = datetime.utcnow()
        self.total_duration_ms = (self.end_time - self.start_time).total_seconds() * 1000
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "conversation_id": self.conversation_id,
            "message_id": self.message_id,
            "llm_calls": self.llm_calls,
            "tool_calls": [tc.to_dict() for tc in self.tool_calls],
            "nodes_visited": self.nodes_visited,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "total_duration_ms": self.total_duration_ms,
            "total_tokens": self.total_tokens,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "errors": self.errors
        }


@dataclass
class Message:
    """Represents a message in a conversation."""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    role: str = "user"  # "user" or "assistant"
    content: str = ""
    
    # SQL-specific fields
    sql_query: Optional[str] = None
    query_results: Optional[List[Dict]] = None
    row_count: int = 0
    
    # Trace reference
    trace_id: Optional[str] = None
    
    # Metadata
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "message_id": self.message_id,
            "role": self.role,
            "content": self.content,
            "sql_query": self.sql_query,
            "query_results": self.query_results[:50] if self.query_results else None,  # Limit stored results
            "row_count": self.row_count,
            "trace_id": self.trace_id,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        return cls(
            message_id=data.get("message_id", str(uuid.uuid4())),
            role=data.get("role", "user"),
            content=data.get("content", ""),
            sql_query=data.get("sql_query"),
            query_results=data.get("query_results"),
            row_count=data.get("row_count", 0),
            trace_id=data.get("trace_id"),
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.utcnow()
        )


@dataclass
class Conversation:
    """Represents a conversation session."""
    conversation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "New Chat"
    
    # Messages in this conversation
    messages: List[Message] = field(default_factory=list)
    
    # User/session info
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    # Summary of conversation (for context sharing)
    summary: Optional[str] = None
    
    # Tags/labels
    tags: List[str] = field(default_factory=list)
    
    def add_message(self, message: Message):
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
        
        # Update title from first user message
        if len(self.messages) == 1 and message.role == "user":
            self.title = message.content[:50] + "..." if len(message.content) > 50 else message.content
    
    def get_context_messages(self, limit: int = 10) -> List[Dict[str, str]]:
        """Get recent messages for context in agent calls."""
        recent = self.messages[-limit:]
        return [
            {"role": m.role, "content": m.content}
            for m in recent
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "title": self.title,
            "messages": [m.to_dict() for m in self.messages],
            "user_id": self.user_id,
            "session_id": self.session_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "summary": self.summary,
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Conversation":
        messages = [Message.from_dict(m) for m in data.get("messages", [])]
        return cls(
            conversation_id=data.get("conversation_id", str(uuid.uuid4())),
            title=data.get("title", "New Chat"),
            messages=messages,
            user_id=data.get("user_id"),
            session_id=data.get("session_id"),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.utcnow(),
            updated_at=datetime.fromisoformat(data["updated_at"]) if data.get("updated_at") else datetime.utcnow(),
            summary=data.get("summary"),
            tags=data.get("tags", [])
        )
