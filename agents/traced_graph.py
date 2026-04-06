"""LangGraph orchestrator with tracing and persistence support."""

import os
import time
from datetime import datetime
from typing import TypedDict, Annotated, Sequence, Literal, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END

from .tools import (
    ORCHESTRATOR_TOOLS,
    validate_user_input,
    list_available_tables,
    get_table_metadata,
    validate_sql_query,
    execute_sql_query,
)

load_dotenv()


# ============================================
# State Definition
# ============================================

def add_messages(left: list, right: list) -> list:
    """Append messages to the list."""
    return left + right


class TracedOrchestratorState(TypedDict):
    """State for the orchestrator agent with tracing."""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    user_query: str
    final_answer: str
    sql_query: str
    query_results: list
    error: str
    
    # Tracing fields
    conversation_id: str
    message_id: str
    trace_data: Dict[str, Any]


# ============================================
# Agent Configuration
# ============================================

def get_llm():
    """Get configured LLM instance."""
    model = os.getenv("OPENAI_MODEL", "gpt-4o")
    return ChatOpenAI(
        model=model,
        temperature=0,
        api_key=os.getenv("OPENAI_API_KEY")
    )


ORCHESTRATOR_SYSTEM_PROMPT = """You are an intelligent SQL assistant that helps users query a telecom database using natural language.

Your job is to:
1. Understand the user's question about telecom data
2. Use the available tools to generate, validate, and execute SQL queries
3. Analyze the results and provide clear, insightful answers

WORKFLOW:
1. First, use 'validate_user_input' to check if the query is safe
2. Use 'list_available_tables' to see what data is available
3. Use 'get_table_metadata' to get detailed schema for relevant tables
4. Generate a SQL query based on the schema
5. Use 'validate_sql_query' to ensure the SQL is valid and safe
6. Use 'execute_sql_query' to run the validated SQL
7. Analyze the results and provide a comprehensive answer

IMPORTANT RULES:
- Always validate the SQL before executing
- Only generate SELECT queries - no modifications allowed
- Use proper JOINs when combining tables
- If a query fails, analyze the error and try again with a corrected query
- Provide both the SQL query and a natural language explanation of results

CONVERSATION CONTEXT:
{context}

Always be helpful, accurate, and provide business context with your analysis."""


# ============================================
# Traced Agent Nodes
# ============================================

def traced_orchestrator_agent(state: TracedOrchestratorState) -> dict:
    """Main orchestrator agent with tracing."""
    llm = get_llm()
    llm_with_tools = llm.bind_tools(ORCHESTRATOR_TOOLS)
    
    messages = state.get("messages", [])
    trace_data = state.get("trace_data", {"nodes_visited": [], "tool_calls": [], "llm_calls": []})
    
    # Record node visit
    trace_data["nodes_visited"].append({
        "node": "orchestrator",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    # Build system prompt with context
    context = ""
    if len(messages) > 2:
        context = "Previous conversation context is available in the message history."
    
    system_prompt = ORCHESTRATOR_SYSTEM_PROMPT.format(context=context)
    
    # Add system prompt if needed
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=system_prompt)] + list(messages)
    
    # Track LLM call
    start_time = time.time()
    response = llm_with_tools.invoke(messages)
    duration = (time.time() - start_time) * 1000
    
    # Record LLM call
    trace_data["llm_calls"].append({
        "model": os.getenv("OPENAI_MODEL", "gpt-4o"),
        "duration_ms": duration,
        "timestamp": datetime.utcnow().isoformat(),
        "has_tool_calls": bool(hasattr(response, "tool_calls") and response.tool_calls)
    })
    
    return {
        "messages": [response],
        "trace_data": trace_data
    }


def traced_tool_executor(state: TracedOrchestratorState) -> dict:
    """Execute tools with tracing."""
    messages = state.get("messages", [])
    last_message = messages[-1]
    trace_data = state.get("trace_data", {"nodes_visited": [], "tool_calls": [], "llm_calls": []})
    
    # Record node visit
    trace_data["nodes_visited"].append({
        "node": "tool_executor",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    tool_results = []
    
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        tool_map = {
            "validate_user_input": validate_user_input,
            "list_available_tables": list_available_tables,
            "get_table_metadata": get_table_metadata,
            "validate_sql_query": validate_sql_query,
            "execute_sql_query": execute_sql_query,
        }
        
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            
            start_time = time.time()
            error = None
            result = None
            
            try:
                if tool_name in tool_map:
                    result = tool_map[tool_name].invoke(tool_args)
                else:
                    result = f"Unknown tool: {tool_name}"
                    error = "Unknown tool"
            except Exception as e:
                result = f"Error: {str(e)}"
                error = str(e)
            
            duration = (time.time() - start_time) * 1000
            
            # Record tool call
            trace_data["tool_calls"].append({
                "tool_name": tool_name,
                "tool_args": tool_args,
                "result_preview": str(result)[:500],
                "duration_ms": duration,
                "error": error,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            tool_results.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"]
                )
            )
    
    return {
        "messages": tool_results,
        "trace_data": trace_data
    }


def extract_final_answer(state: TracedOrchestratorState) -> dict:
    """Extract final answer with tracing."""
    messages = state.get("messages", [])
    trace_data = state.get("trace_data", {"nodes_visited": [], "tool_calls": [], "llm_calls": []})
    
    # Record node visit
    trace_data["nodes_visited"].append({
        "node": "extract_answer",
        "timestamp": datetime.utcnow().isoformat()
    })
    
    final_answer = ""
    sql_query = ""
    query_results = []
    
    for msg in reversed(messages):
        if isinstance(msg, AIMessage):
            if not hasattr(msg, "tool_calls") or not msg.tool_calls:
                final_answer = msg.content
                break
        elif isinstance(msg, ToolMessage):
            content = msg.content
            try:
                import ast
                result_dict = ast.literal_eval(content)
                if isinstance(result_dict, dict):
                    if "validated_sql" in result_dict and not sql_query:
                        sql_query = result_dict["validated_sql"]
                    if "results" in result_dict and result_dict.get("success"):
                        query_results = result_dict["results"]
            except:
                pass
    
    return {
        "final_answer": final_answer,
        "sql_query": sql_query,
        "query_results": query_results,
        "trace_data": trace_data
    }


# ============================================
# Routing Logic
# ============================================

def should_continue(state: TracedOrchestratorState) -> Literal["tools", "extract", "end"]:
    """Determine if we should continue with tools or end."""
    messages = state.get("messages", [])
    
    if not messages:
        return "end"
    
    last_message = messages[-1]
    
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    if isinstance(last_message, AIMessage):
        return "extract"
    
    return "end"


# ============================================
# Graph Construction
# ============================================

def create_traced_sql_agent():
    """Create the traced text-to-SQL orchestrator agent."""
    workflow = StateGraph(TracedOrchestratorState)
    
    # Add nodes
    workflow.add_node("orchestrator", traced_orchestrator_agent)
    workflow.add_node("tools", traced_tool_executor)
    workflow.add_node("extract", extract_final_answer)
    
    # Set entry point
    workflow.set_entry_point("orchestrator")
    
    # Add conditional edges
    workflow.add_conditional_edges(
        "orchestrator",
        should_continue,
        {
            "tools": "tools",
            "extract": "extract",
            "end": END
        }
    )
    
    workflow.add_edge("tools", "orchestrator")
    workflow.add_edge("extract", END)
    
    return workflow.compile()


def run_traced_query(
    query: str,
    conversation_id: str = None,
    context_messages: list = None
) -> dict:
    """
    Run a query with full tracing.
    
    Args:
        query: Natural language query
        conversation_id: ID of the conversation for context
        context_messages: Previous messages for context
        
    Returns:
        Dictionary with results, analysis, and trace data
    """
    import uuid
    
    agent = create_traced_sql_agent()
    
    # Build messages with context
    messages = []
    if context_messages:
        for msg in context_messages[-5:]:  # Last 5 messages for context
            if msg.get("role") == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))
    
    # Add current query
    messages.append(HumanMessage(content=query))
    
    message_id = str(uuid.uuid4())
    
    initial_state = {
        "messages": messages,
        "user_query": query,
        "final_answer": "",
        "sql_query": "",
        "query_results": [],
        "error": "",
        "conversation_id": conversation_id or "",
        "message_id": message_id,
        "trace_data": {
            "nodes_visited": [],
            "tool_calls": [],
            "llm_calls": [],
            "start_time": datetime.utcnow().isoformat()
        }
    }
    
    try:
        start_time = time.time()
        final_state = agent.invoke(initial_state)
        total_duration = (time.time() - start_time) * 1000
        
        # Complete trace data
        trace_data = final_state.get("trace_data", {})
        trace_data["end_time"] = datetime.utcnow().isoformat()
        trace_data["total_duration_ms"] = total_duration
        
        # Extract results
        messages = final_state.get("messages", [])
        analysis = final_state.get("final_answer", "")
        
        if not analysis:
            for msg in reversed(messages):
                if isinstance(msg, AIMessage) and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                    analysis = msg.content
                    break
        
        # Extract SQL and results
        sql = final_state.get("sql_query", "")
        results = final_state.get("query_results", [])
        columns = []
        row_count = 0
        
        for msg in messages:
            if isinstance(msg, ToolMessage):
                try:
                    import ast
                    content = msg.content
                    if content.startswith("{"):
                        result_dict = ast.literal_eval(content)
                        if isinstance(result_dict, dict):
                            if "results" in result_dict and result_dict.get("success"):
                                results = result_dict.get("results", [])
                                columns = result_dict.get("columns", [])
                                row_count = result_dict.get("row_count", 0)
                            if "validated_sql" in result_dict and not sql:
                                sql = result_dict.get("validated_sql", "")
                except:
                    pass
        
        return {
            "query": query,
            "sql": sql,
            "results": results,
            "columns": columns,
            "row_count": row_count,
            "was_truncated": row_count > len(results),
            "analysis": analysis,
            "error": None,
            "status": "completed",
            "warnings": [],
            "message_id": message_id,
            "trace": trace_data
        }
        
    except Exception as e:
        return {
            "query": query,
            "sql": "",
            "results": [],
            "columns": [],
            "row_count": 0,
            "was_truncated": False,
            "analysis": "",
            "error": str(e),
            "status": "error",
            "warnings": [],
            "message_id": message_id,
            "trace": initial_state.get("trace_data", {})
        }
