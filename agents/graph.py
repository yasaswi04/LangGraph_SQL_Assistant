"""LangGraph orchestrator workflow with tool-calling agents."""

import os
from typing import TypedDict, Annotated, Sequence, Literal
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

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


class OrchestratorState(TypedDict):
    """State for the orchestrator agent."""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    user_query: str
    final_answer: str
    sql_query: str
    query_results: list
    error: str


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
- Include meaningful column aliases for clarity
- If a query fails, analyze the error and try again with a corrected query
- Provide both the SQL query and a natural language explanation of results

AVAILABLE TABLES:
- customers: Customer information with plan and segment relationships
- plans: Subscription plans with pricing and limits
- customer_segments: Customer segmentation for marketing
- addresses: Customer addresses
- devices: Customer phones and equipment
- add_ons: Additional services
- customer_addons: Customer add-on subscriptions
- promotions: Marketing promotions
- calls: Call records (CDR)
- messages: SMS/MMS records
- data_usage: Daily internet usage
- roaming_usage: International roaming records
- invoices: Monthly bills
- payments: Payment transactions
- billing_disputes: Disputed charges
- network_towers: Cell tower infrastructure
- service_outages: Network outage incidents
- support_tickets: Customer support requests

Always be helpful, accurate, and provide business context with your analysis."""


# ============================================
# Agent Nodes
# ============================================

def orchestrator_agent(state: OrchestratorState) -> dict:
    """
    Main orchestrator agent that routes and uses tools.
    """
    llm = get_llm()
    llm_with_tools = llm.bind_tools(ORCHESTRATOR_TOOLS)
    
    messages = state.get("messages", [])
    
    # Add system prompt if this is the start
    if not messages or not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=ORCHESTRATOR_SYSTEM_PROMPT)] + list(messages)
    
    # Get response from LLM
    response = llm_with_tools.invoke(messages)
    
    return {"messages": [response]}


def tool_executor(state: OrchestratorState) -> dict:
    """
    Execute tools called by the agent.
    """
    messages = state.get("messages", [])
    last_message = messages[-1]
    
    tool_results = []
    
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            
            # Find and execute the tool
            tool_map = {
                "validate_user_input": validate_user_input,
                "list_available_tables": list_available_tables,
                "get_table_metadata": get_table_metadata,
                "validate_sql_query": validate_sql_query,
                "execute_sql_query": execute_sql_query,
            }
            
            if tool_name in tool_map:
                try:
                    result = tool_map[tool_name].invoke(tool_args)
                    tool_results.append(
                        ToolMessage(
                            content=str(result),
                            tool_call_id=tool_call["id"]
                        )
                    )
                except Exception as e:
                    tool_results.append(
                        ToolMessage(
                            content=f"Error executing {tool_name}: {str(e)}",
                            tool_call_id=tool_call["id"]
                        )
                    )
            else:
                tool_results.append(
                    ToolMessage(
                        content=f"Unknown tool: {tool_name}",
                        tool_call_id=tool_call["id"]
                    )
                )
    
    return {"messages": tool_results}


def extract_final_answer(state: OrchestratorState) -> dict:
    """
    Extract the final answer and SQL from the conversation.
    """
    messages = state.get("messages", [])
    
    # Get the last AI message that doesn't have tool calls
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
            # Try to extract SQL and results from tool messages
            if "SELECT" in content.upper() and not sql_query:
                # This might be from validate_sql_query
                try:
                    import ast
                    result_dict = ast.literal_eval(content)
                    if isinstance(result_dict, dict) and "validated_sql" in result_dict:
                        sql_query = result_dict["validated_sql"]
                except:
                    pass
            if "results" in content.lower() and not query_results:
                try:
                    import ast
                    result_dict = ast.literal_eval(content)
                    if isinstance(result_dict, dict) and "results" in result_dict:
                        query_results = result_dict["results"]
                except:
                    pass
    
    return {
        "final_answer": final_answer,
        "sql_query": sql_query,
        "query_results": query_results
    }


# ============================================
# Routing Logic
# ============================================

def should_continue(state: OrchestratorState) -> Literal["tools", "extract", "end"]:
    """
    Determine if we should continue with tools or end.
    """
    messages = state.get("messages", [])
    
    if not messages:
        return "end"
    
    last_message = messages[-1]
    
    # If the last message has tool calls, execute them
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    # If it's an AI message without tool calls, we're done
    if isinstance(last_message, AIMessage):
        return "extract"
    
    return "end"


# ============================================
# Graph Construction
# ============================================

def create_sql_agent():
    """
    Create and compile the text-to-SQL orchestrator agent.
    
    Returns:
        Compiled LangGraph workflow
    """
    # Create the state graph
    workflow = StateGraph(OrchestratorState)
    
    # Add nodes
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("tools", tool_executor)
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
    
    # After tools, go back to orchestrator
    workflow.add_edge("tools", "orchestrator")
    
    # After extract, end
    workflow.add_edge("extract", END)
    
    # Compile the graph
    return workflow.compile()


def run_query(query: str) -> dict:
    """
    Run a natural language query through the orchestrator agent.
    
    Args:
        query: Natural language query string
        
    Returns:
        Dictionary with results and analysis
    """
    # Create the agent
    agent = create_sql_agent()
    
    # Create initial state with user message
    initial_state = {
        "messages": [HumanMessage(content=query)],
        "user_query": query,
        "final_answer": "",
        "sql_query": "",
        "query_results": [],
        "error": ""
    }
    
    try:
        # Run the agent
        final_state = agent.invoke(initial_state)
        
        # Extract results
        messages = final_state.get("messages", [])
        
        # Find the last AI message for analysis
        analysis = final_state.get("final_answer", "")
        if not analysis:
            for msg in reversed(messages):
                if isinstance(msg, AIMessage) and (not hasattr(msg, "tool_calls") or not msg.tool_calls):
                    analysis = msg.content
                    break
        
        # Find SQL and results from tool messages
        sql = ""
        results = []
        columns = []
        row_count = 0
        was_truncated = False
        
        for msg in messages:
            if isinstance(msg, ToolMessage):
                try:
                    import ast
                    content = msg.content
                    if content.startswith("{"):
                        result_dict = ast.literal_eval(content)
                        
                        # Check for execute_sql_query results
                        if isinstance(result_dict, dict):
                            if "results" in result_dict and result_dict.get("success"):
                                results = result_dict.get("results", [])
                                columns = result_dict.get("columns", [])
                                row_count = result_dict.get("row_count", 0)
                                was_truncated = result_dict.get("was_truncated", False)
                            
                            if "validated_sql" in result_dict:
                                sql = result_dict.get("validated_sql", "")
                except:
                    pass
        
        return {
            "query": query,
            "sql": sql,
            "results": results,
            "columns": columns,
            "row_count": row_count,
            "was_truncated": was_truncated,
            "analysis": analysis,
            "error": None,
            "status": "completed",
            "warnings": []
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
            "warnings": []
        }


# Visualization helper
def get_graph_visualization():
    """
    Get a visualization of the agent graph.
    
    Returns:
        Mermaid diagram string
    """
    return """
```mermaid
stateDiagram-v2
    [*] --> Orchestrator
    Orchestrator --> Tools: Has tool calls
    Orchestrator --> Extract: No tool calls
    Tools --> Orchestrator: Return results
    Extract --> [*]: Return final answer
    
    note right of Orchestrator
        Router agent with tools:
        - validate_user_input
        - list_available_tables
        - get_table_metadata
        - validate_sql_query
        - execute_sql_query
    end note
```
"""
