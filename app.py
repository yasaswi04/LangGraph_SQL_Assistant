"""
Agent Endpoints for Text-to-SQL Application
Contains all agent-related functions and API endpoints with persistence.
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from agents.traced_graph import run_traced_query, create_traced_sql_agent
from database.schema import get_db_path, create_database, get_connection
from database.seed_data import seed_database
from persistence.models import Conversation, Message, AgentTrace, ToolCall
from persistence.mongo_store import get_conversation_store, MONGO_AVAILABLE


class SQLAssistant:
    """
    SQL Assistant class with conversation persistence and tracing.
    """
    
    def __init__(self, use_mongo: bool = True):
        """
        Initialize the SQL Assistant.
        
        Args:
            use_mongo: Whether to use MongoDB for persistence
        """
        self.agent = None
        self.store = get_conversation_store(use_mongo)
        self._ensure_database()
    
    def _ensure_database(self) -> bool:
        """Ensure database exists and is seeded."""
        db_path = get_db_path()
        if not os.path.exists(db_path):
            seed_database(db_path, num_customers=1000)
            return True
        return False
    
    def _get_agent(self):
        """Get or create the agent instance."""
        if self.agent is None:
            self.agent = create_traced_sql_agent()
        return self.agent
    
    # ==================== Conversation Management ====================
    
    def create_conversation(self, user_id: str = None) -> Conversation:
        """Create a new conversation."""
        return self.store.create_conversation(user_id=user_id)
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        return self.store.get_conversation(conversation_id)
    
    def list_conversations(self, user_id: str = None, limit: int = 50) -> List[Conversation]:
        """List conversations for a user."""
        return self.store.list_conversations(user_id=user_id, limit=limit)
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation."""
        return self.store.delete_conversation(conversation_id)
    
    # ==================== Query Processing ====================
    
    def query(
        self,
        user_query: str,
        conversation_id: str = None,
        user_id: str = None
    ) -> Dict[str, Any]:
        """
        Process a natural language query with context and tracing.
        
        Args:
            user_query: Natural language question about the data
            conversation_id: ID of existing conversation (creates new if None)
            user_id: User ID for new conversations
            
        Returns:
            Dictionary containing results, analysis, and trace info
        """
        # Get or create conversation
        conversation = None
        if conversation_id:
            conversation = self.store.get_conversation(conversation_id)
        
        if not conversation:
            conversation = self.store.create_conversation(user_id=user_id)
        
        # Get context from previous messages
        context_messages = conversation.get_context_messages(limit=5) if conversation.messages else None
        
        try:
            # Run the traced query
            result = run_traced_query(
                query=user_query,
                conversation_id=conversation.conversation_id,
                context_messages=context_messages
            )
            
            # Save user message
            user_msg = Message(
                role="user",
                content=user_query
            )
            conversation.add_message(user_msg)
            
            # Save assistant message with trace reference
            assistant_msg = Message(
                role="assistant",
                content=result.get("analysis", ""),
                sql_query=result.get("sql", ""),
                query_results=result.get("results", []),
                row_count=result.get("row_count", 0),
                trace_id=result.get("message_id")
            )
            conversation.add_message(assistant_msg)
            
            # Save conversation
            self.store.save_conversation(conversation)
            
            # Save trace if available
            if result.get("trace"):
                trace = AgentTrace(
                    trace_id=result.get("message_id", ""),
                    conversation_id=conversation.conversation_id,
                    message_id=assistant_msg.message_id
                )
                trace.nodes_visited = [n["node"] for n in result["trace"].get("nodes_visited", [])]
                
                for tc in result["trace"].get("tool_calls", []):
                    trace.add_tool_call(ToolCall(
                        tool_name=tc.get("tool_name", ""),
                        tool_args=tc.get("tool_args", {}),
                        tool_result=tc.get("result_preview", ""),
                        duration_ms=tc.get("duration_ms")
                    ))
                
                trace.total_duration_ms = result["trace"].get("total_duration_ms")
                self.store.save_trace(trace)
            
            # Add conversation info to result
            result["conversation_id"] = conversation.conversation_id
            result["message_count"] = len(conversation.messages)
            
            return result
            
        except Exception as e:
            return {
                "query": user_query,
                "sql": "",
                "results": [],
                "columns": [],
                "row_count": 0,
                "was_truncated": False,
                "analysis": "",
                "error": str(e),
                "status": "error",
                "warnings": [],
                "conversation_id": conversation.conversation_id if conversation else None
            }
    
    # ==================== Debugging/Tracing ====================
    
    def get_trace(self, trace_id: str) -> Optional[Dict[str, Any]]:
        """Get trace details for debugging."""
        trace = self.store.get_trace(trace_id)
        if trace:
            return trace.to_dict()
        return None
    
    def get_conversation_traces(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Get all traces for a conversation."""
        traces = self.store.get_traces_for_conversation(conversation_id)
        return [t.to_dict() for t in traces]
    
    def get_tool_usage_stats(self, conversation_id: str = None) -> Dict[str, int]:
        """Get tool usage statistics."""
        return self.store.get_tool_usage_stats(conversation_id)
    
    # ==================== Metadata ====================
    
    def get_tables(self) -> List[str]:
        """Get list of available tables."""
        from metadata.table_metadata import TABLE_METADATA
        return list(TABLE_METADATA.keys())
    
    def get_table_metadata(self, table_name: str) -> Optional[Dict[str, Any]]:
        """Get metadata for a specific table."""
        from metadata.table_metadata import TABLE_METADATA
        return TABLE_METADATA.get(table_name)
    
    def get_all_metadata(self) -> Dict[str, Any]:
        """Get metadata for all tables."""
        from metadata.table_metadata import TABLE_METADATA
        return TABLE_METADATA
    
    # ==================== Utilities ====================
    
    def execute_raw_sql(self, sql: str) -> Dict[str, Any]:
        """Execute a raw SQL query (with validation)."""
        from guardrails.output_guards import OutputGuardrails
        
        guards = OutputGuardrails()
        validation = guards.validate_sql(sql)
        
        if not validation.is_valid:
            return {
                "success": False,
                "error": validation.error_message,
                "results": [],
                "columns": []
            }
        
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(validation.sql_query)
            results = cursor.fetchall()
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            conn.close()
            
            results_dicts = [dict(zip(columns, row)) for row in results]
            
            return {
                "success": True,
                "results": results_dicts,
                "columns": columns,
                "row_count": len(results),
                "error": None
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "results": [],
                "columns": []
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Check the health of the system."""
        status = {
            "database": False,
            "openai_key": False,
            "agent": False,
            "mongodb": False
        }
        
        # Check database
        try:
            db_path = get_db_path()
            status["database"] = os.path.exists(db_path)
        except:
            pass
        
        # Check OpenAI key
        status["openai_key"] = bool(os.getenv("OPENAI_API_KEY"))
        
        # Check agent
        try:
            self._get_agent()
            status["agent"] = True
        except:
            pass
        
        # Check MongoDB
        status["mongodb"] = MONGO_AVAILABLE
        if MONGO_AVAILABLE:
            try:
                # Test connection
                self.store.list_conversations(limit=1)
                status["mongodb_connected"] = True
            except:
                status["mongodb_connected"] = False
        
        status["healthy"] = status["database"] and status["openai_key"] and status["agent"]
        return status
    
    def close(self):
        """Clean up resources."""
        if self.store:
            self.store.close()


# Global instance
assistant = SQLAssistant(use_mongo=MONGO_AVAILABLE)


# ==================== Convenience Functions (Endpoints) ====================

def query(user_query: str, conversation_id: str = None, user_id: str = None) -> Dict[str, Any]:
    """Process a natural language query."""
    return assistant.query(user_query, conversation_id, user_id)


def create_conversation(user_id: str = None) -> Dict[str, Any]:
    """Create a new conversation."""
    conv = assistant.create_conversation(user_id)
    return {"conversation_id": conv.conversation_id, "title": conv.title}


def get_conversation(conversation_id: str) -> Optional[Dict[str, Any]]:
    """Get a conversation."""
    conv = assistant.get_conversation(conversation_id)
    if conv:
        return conv.to_dict()
    return None


def list_conversations(user_id: str = None, limit: int = 50) -> List[Dict[str, Any]]:
    """List conversations."""
    convs = assistant.list_conversations(user_id, limit)
    return [c.to_dict() for c in convs]


def delete_conversation(conversation_id: str) -> bool:
    """Delete a conversation."""
    return assistant.delete_conversation(conversation_id)


def get_trace(trace_id: str) -> Optional[Dict[str, Any]]:
    """Get trace details."""
    return assistant.get_trace(trace_id)


def get_conversation_traces(conversation_id: str) -> List[Dict[str, Any]]:
    """Get all traces for a conversation."""
    return assistant.get_conversation_traces(conversation_id)


def get_tool_stats(conversation_id: str = None) -> Dict[str, int]:
    """Get tool usage statistics."""
    return assistant.get_tool_usage_stats(conversation_id)


def get_tables() -> List[str]:
    """Get list of available tables."""
    return assistant.get_tables()


def get_table_metadata(table_name: str) -> Optional[Dict[str, Any]]:
    """Get metadata for a table."""
    return assistant.get_table_metadata(table_name)


def get_all_metadata() -> Dict[str, Any]:
    """Get all table metadata."""
    return assistant.get_all_metadata()


def execute_sql(sql: str) -> Dict[str, Any]:
    """Execute a validated SQL query."""
    return assistant.execute_raw_sql(sql)


def health_check() -> Dict[str, Any]:
    """Check system health."""
    return assistant.health_check()


# Backwards compatibility
def run_query(user_query: str) -> Dict[str, Any]:
    """Alias for query() - backwards compatibility."""
    return query(user_query)


if __name__ == "__main__":
    # Simple CLI for testing
    print("SQL Assistant - Command Line Interface")
    print("=" * 40)
    
    # Health check
    health = health_check()
    print(f"System Health: {'OK' if health['healthy'] else 'ISSUES DETECTED'}")
    print(f"  - Database: {'OK' if health['database'] else 'NOT FOUND'}")
    print(f"  - OpenAI Key: {'OK' if health['openai_key'] else 'MISSING'}")
    print(f"  - Agent: {'OK' if health['agent'] else 'ERROR'}")
    print(f"  - MongoDB: {'OK' if health.get('mongodb') else 'NOT AVAILABLE'}")
    print()
    
    if not health['healthy']:
        print("Please fix the issues above before continuing.")
        sys.exit(1)
    
    # Create a conversation
    conv = create_conversation()
    conv_id = conv["conversation_id"]
    print(f"Created conversation: {conv_id}")
    print()
    
    # Interactive mode
    print("Enter your questions (type 'exit' to quit, 'trace' to see last trace):")
    print()
    
    last_trace_id = None
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ['exit', 'quit', 'q']:
                break
            
            if user_input.lower() == 'trace' and last_trace_id:
                trace = get_trace(last_trace_id)
                if trace:
                    print(f"\n=== Trace Details ===")
                    print(f"Duration: {trace.get('total_duration_ms', 0):.2f}ms")
                    print(f"Nodes visited: {trace.get('nodes_visited', [])}")
                    print(f"Tool calls:")
                    for tc in trace.get("tool_calls", []):
                        print(f"  - {tc['tool_name']}: {tc.get('duration_ms', 0):.2f}ms")
                    print()
                continue
            
            if not user_input:
                continue
            
            result = query(user_input, conversation_id=conv_id)
            last_trace_id = result.get("message_id")
            
            if result.get("error"):
                print(f"\nError: {result['error']}\n")
            else:
                print(f"\nSQL: {result.get('sql', 'N/A')}")
                print(f"Rows: {result.get('row_count', 0)}")
                print(f"\nAnalysis: {result.get('analysis', 'N/A')}")
                print(f"\n[Trace ID: {last_trace_id}]\n")
                
        except KeyboardInterrupt:
            break
    
    print("\nGoodbye!")
    assistant.close()
