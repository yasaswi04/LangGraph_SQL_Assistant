"""MongoDB-based conversation and session storage."""

import os
from datetime import datetime
from typing import Dict, Any, List, Optional, Iterator, Tuple
from dotenv import load_dotenv

load_dotenv()

# Try to import MongoDB - make it optional
try:
    from pymongo import MongoClient
    from pymongo.collection import Collection
    MONGO_AVAILABLE = True
except ImportError:
    MONGO_AVAILABLE = False
    MongoClient = None
    Collection = None

from .models import Conversation, Message, AgentTrace, ToolCall


class MongoConversationStore:
    """
    MongoDB-based storage for conversations, messages, and agent traces.
    
    Collections:
        - conversations: Stores conversation metadata and messages
        - traces: Stores agent execution traces for debugging
    """
    
    def __init__(
        self,
        connection_string: str = None,
        database_name: str = "sql_assistant",
        conversations_collection: str = "conversations",
        traces_collection: str = "traces"
    ):
        """
        Initialize MongoDB connection.
        
        Args:
            connection_string: MongoDB connection string (defaults to env var MONGODB_URI)
            database_name: Name of the database
            conversations_collection: Name of conversations collection
            traces_collection: Name of traces collection
        """
        if not MONGO_AVAILABLE:
            raise ImportError("pymongo is not installed. Run: pip install pymongo")
        
        self.connection_string = connection_string or os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        self.database_name = database_name
        
        # Connect to MongoDB
        self.client = MongoClient(self.connection_string)
        self.db = self.client[database_name]
        
        # Collections
        self.conversations: Collection = self.db[conversations_collection]
        self.traces: Collection = self.db[traces_collection]
        
        # Create indexes
        self._create_indexes()
    
    def _create_indexes(self):
        """Create necessary indexes for efficient queries."""
        # Conversations indexes
        self.conversations.create_index("conversation_id", unique=True)
        self.conversations.create_index("user_id")
        self.conversations.create_index("created_at")
        self.conversations.create_index("updated_at")
        
        # Traces indexes
        self.traces.create_index("trace_id", unique=True)
        self.traces.create_index("conversation_id")
        self.traces.create_index("message_id")
        self.traces.create_index("start_time")
    
    # ==================== Conversation Operations ====================
    
    def create_conversation(self, user_id: str = None, session_id: str = None) -> Conversation:
        """Create a new conversation."""
        conv = Conversation(user_id=user_id, session_id=session_id)
        self.conversations.insert_one(conv.to_dict())
        return conv
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        doc = self.conversations.find_one({"conversation_id": conversation_id})
        if doc:
            return Conversation.from_dict(doc)
        return None
    
    def save_conversation(self, conversation: Conversation) -> None:
        """Save/update a conversation."""
        conversation.updated_at = datetime.utcnow()
        self.conversations.update_one(
            {"conversation_id": conversation.conversation_id},
            {"$set": conversation.to_dict()},
            upsert=True
        )
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and its traces."""
        result = self.conversations.delete_one({"conversation_id": conversation_id})
        self.traces.delete_many({"conversation_id": conversation_id})
        return result.deleted_count > 0
    
    def list_conversations(
        self,
        user_id: str = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Conversation]:
        """List conversations, optionally filtered by user."""
        query = {}
        if user_id:
            query["user_id"] = user_id
        
        cursor = self.conversations.find(query) \
            .sort("updated_at", -1) \
            .skip(offset) \
            .limit(limit)
        
        return [Conversation.from_dict(doc) for doc in cursor]
    
    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        sql_query: str = None,
        query_results: List[Dict] = None,
        row_count: int = 0,
        trace_id: str = None
    ) -> Message:
        """Add a message to a conversation."""
        message = Message(
            role=role,
            content=content,
            sql_query=sql_query,
            query_results=query_results,
            row_count=row_count,
            trace_id=trace_id
        )
        
        self.conversations.update_one(
            {"conversation_id": conversation_id},
            {
                "$push": {"messages": message.to_dict()},
                "$set": {"updated_at": datetime.utcnow().isoformat()}
            }
        )
        
        return message
    
    # ==================== Trace Operations ====================
    
    def save_trace(self, trace: AgentTrace) -> None:
        """Save an agent execution trace."""
        self.traces.update_one(
            {"trace_id": trace.trace_id},
            {"$set": trace.to_dict()},
            upsert=True
        )
    
    def get_trace(self, trace_id: str) -> Optional[AgentTrace]:
        """Get a trace by ID."""
        doc = self.traces.find_one({"trace_id": trace_id})
        if doc:
            return self._trace_from_dict(doc)
        return None
    
    def get_traces_for_conversation(self, conversation_id: str) -> List[AgentTrace]:
        """Get all traces for a conversation."""
        cursor = self.traces.find({"conversation_id": conversation_id}).sort("start_time", 1)
        return [self._trace_from_dict(doc) for doc in cursor]
    
    def get_trace_for_message(self, message_id: str) -> Optional[AgentTrace]:
        """Get the trace for a specific message."""
        doc = self.traces.find_one({"message_id": message_id})
        if doc:
            return self._trace_from_dict(doc)
        return None
    
    def _trace_from_dict(self, doc: Dict) -> AgentTrace:
        """Convert MongoDB document to AgentTrace."""
        trace = AgentTrace(
            trace_id=doc.get("trace_id"),
            conversation_id=doc.get("conversation_id", ""),
            message_id=doc.get("message_id", ""),
            nodes_visited=doc.get("nodes_visited", []),
            total_tokens=doc.get("total_tokens", 0),
            prompt_tokens=doc.get("prompt_tokens", 0),
            completion_tokens=doc.get("completion_tokens", 0),
            errors=doc.get("errors", [])
        )
        trace.llm_calls = doc.get("llm_calls", [])
        
        # Reconstruct tool calls
        for tc in doc.get("tool_calls", []):
            trace.tool_calls.append(ToolCall(
                tool_name=tc.get("tool_name"),
                tool_args=tc.get("tool_args", {}),
                tool_result=tc.get("tool_result"),
                duration_ms=tc.get("duration_ms"),
                error=tc.get("error")
            ))
        
        if doc.get("start_time"):
            trace.start_time = datetime.fromisoformat(doc["start_time"])
        if doc.get("end_time"):
            trace.end_time = datetime.fromisoformat(doc["end_time"])
        trace.total_duration_ms = doc.get("total_duration_ms")
        
        return trace
    
    # ==================== Analytics ====================
    
    def get_tool_usage_stats(self, conversation_id: str = None) -> Dict[str, int]:
        """Get statistics on tool usage."""
        match_stage = {}
        if conversation_id:
            match_stage = {"$match": {"conversation_id": conversation_id}}
        
        pipeline = [
            match_stage,
            {"$unwind": "$tool_calls"},
            {"$group": {"_id": "$tool_calls.tool_name", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ] if match_stage else [
            {"$unwind": "$tool_calls"},
            {"$group": {"_id": "$tool_calls.tool_name", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        
        result = self.traces.aggregate(pipeline)
        return {doc["_id"]: doc["count"] for doc in result}
    
    def close(self):
        """Close the MongoDB connection."""
        if self.client:
            self.client.close()


class MongoCheckpointer:
    """
    LangGraph-compatible checkpointer using MongoDB.
    
    This allows LangGraph to persist state across invocations.
    """
    
    def __init__(
        self,
        connection_string: str = None,
        database_name: str = "sql_assistant",
        collection_name: str = "checkpoints"
    ):
        if not MONGO_AVAILABLE:
            raise ImportError("pymongo is not installed. Run: pip install pymongo")
        
        self.connection_string = connection_string or os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        self.client = MongoClient(self.connection_string)
        self.db = self.client[database_name]
        self.checkpoints: Collection = self.db[collection_name]
        
        # Create indexes
        self.checkpoints.create_index([("thread_id", 1), ("checkpoint_id", 1)], unique=True)
        self.checkpoints.create_index("thread_id")
        self.checkpoints.create_index("created_at")
    
    def put(
        self,
        config: Dict[str, Any],
        checkpoint: Dict[str, Any],
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Save a checkpoint."""
        thread_id = config.get("configurable", {}).get("thread_id", "default")
        checkpoint_id = config.get("configurable", {}).get("checkpoint_id", str(datetime.utcnow().timestamp()))
        
        doc = {
            "thread_id": thread_id,
            "checkpoint_id": checkpoint_id,
            "checkpoint": checkpoint,
            "metadata": metadata or {},
            "created_at": datetime.utcnow()
        }
        
        self.checkpoints.update_one(
            {"thread_id": thread_id, "checkpoint_id": checkpoint_id},
            {"$set": doc},
            upsert=True
        )
        
        return {"configurable": {"thread_id": thread_id, "checkpoint_id": checkpoint_id}}
    
    def get(self, config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get the latest checkpoint for a thread."""
        thread_id = config.get("configurable", {}).get("thread_id", "default")
        
        doc = self.checkpoints.find_one(
            {"thread_id": thread_id},
            sort=[("created_at", -1)]
        )
        
        if doc:
            return doc.get("checkpoint")
        return None
    
    def list(
        self,
        config: Dict[str, Any],
        limit: int = None,
        before: str = None
    ) -> Iterator[Tuple[Dict[str, Any], Dict[str, Any]]]:
        """List checkpoints for a thread."""
        thread_id = config.get("configurable", {}).get("thread_id", "default")
        
        query = {"thread_id": thread_id}
        if before:
            query["checkpoint_id"] = {"$lt": before}
        
        cursor = self.checkpoints.find(query).sort("created_at", -1)
        if limit:
            cursor = cursor.limit(limit)
        
        for doc in cursor:
            yield (
                doc.get("checkpoint", {}),
                {"configurable": {"thread_id": thread_id, "checkpoint_id": doc.get("checkpoint_id")}}
            )
    
    def delete(self, thread_id: str) -> None:
        """Delete all checkpoints for a thread."""
        self.checkpoints.delete_many({"thread_id": thread_id})
    
    def close(self):
        """Close the MongoDB connection."""
        if self.client:
            self.client.close()


# Fallback in-memory store if MongoDB is not available
class InMemoryConversationStore:
    """Fallback in-memory store when MongoDB is not available."""
    
    def __init__(self):
        self.conversations: Dict[str, Conversation] = {}
        self.traces: Dict[str, AgentTrace] = {}
    
    def create_conversation(self, user_id: str = None, session_id: str = None) -> Conversation:
        conv = Conversation(user_id=user_id, session_id=session_id)
        self.conversations[conv.conversation_id] = conv
        return conv
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        return self.conversations.get(conversation_id)
    
    def save_conversation(self, conversation: Conversation) -> None:
        conversation.updated_at = datetime.utcnow()
        self.conversations[conversation.conversation_id] = conversation
    
    def delete_conversation(self, conversation_id: str) -> bool:
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            return True
        return False
    
    def list_conversations(self, user_id: str = None, limit: int = 50, offset: int = 0) -> List[Conversation]:
        convs = list(self.conversations.values())
        if user_id:
            convs = [c for c in convs if c.user_id == user_id]
        convs.sort(key=lambda x: x.updated_at, reverse=True)
        return convs[offset:offset + limit]
    
    def add_message(self, conversation_id: str, role: str, content: str, 
                    sql_query: str = None, query_results: List[Dict] = None,
                    row_count: int = 0, trace_id: str = None) -> Message:
        message = Message(role=role, content=content, sql_query=sql_query,
                         query_results=query_results, row_count=row_count, trace_id=trace_id)
        if conversation_id in self.conversations:
            self.conversations[conversation_id].add_message(message)
        return message
    
    def save_trace(self, trace: AgentTrace) -> None:
        self.traces[trace.trace_id] = trace
    
    def get_trace(self, trace_id: str) -> Optional[AgentTrace]:
        return self.traces.get(trace_id)
    
    def get_traces_for_conversation(self, conversation_id: str) -> List[AgentTrace]:
        return [t for t in self.traces.values() if t.conversation_id == conversation_id]
    
    def close(self):
        pass


def get_conversation_store(use_mongo: bool = True) -> MongoConversationStore:
    """
    Get the appropriate conversation store.
    
    Args:
        use_mongo: Whether to use MongoDB (falls back to in-memory if unavailable)
    
    Returns:
        Conversation store instance
    """
    if use_mongo and MONGO_AVAILABLE:
        try:
            return MongoConversationStore()
        except Exception as e:
            print(f"Failed to connect to MongoDB: {e}. Using in-memory store.")
            return InMemoryConversationStore()
    return InMemoryConversationStore()
