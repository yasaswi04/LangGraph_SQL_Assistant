"""Agent nodes for the LangGraph text-to-SQL workflow."""

import sqlite3
from typing import Dict, Any, List
import os
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from .state import AgentState
from guardrails.input_guards import InputGuardrails
from guardrails.output_guards import OutputGuardrails
from metadata.table_metadata import TABLE_METADATA, get_schema_for_prompt
from database.schema import get_connection, get_db_path

# Load environment variables
load_dotenv()


# Initialize components
input_guardrails = InputGuardrails()
output_guardrails = OutputGuardrails()


def get_llm():
    """Get configured LLM instance."""
    model = os.getenv("OPENAI_MODEL", "gpt-4o")
    return ChatOpenAI(
        model=model,
        temperature=0,
        api_key=os.getenv("OPENAI_API_KEY")
    )


def input_validation_node(state: AgentState) -> Dict[str, Any]:
    """
    Validate and sanitize user input.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields
    """
    user_query = state.get("user_query", "")
    
    # Validate input
    result = input_guardrails.validate(user_query)
    
    return {
        "sanitized_query": result.sanitized_input,
        "input_valid": result.is_valid,
        "input_error": result.error_message,
        "input_warnings": result.warnings or [],
        "status": "input_validated" if result.is_valid else "input_failed"
    }


def metadata_retrieval_node(state: AgentState) -> Dict[str, Any]:
    """
    Retrieve relevant table metadata based on the query.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields with metadata
    """
    query = state.get("sanitized_query", "").lower()
    
    # Keywords to table mapping for intelligent table selection
    keyword_table_mapping = {
        # Customer-related
        "customer": ["customers", "customer_segments", "addresses"],
        "subscriber": ["customers"],
        "user": ["customers"],
        "account": ["customers"],
        "churn": ["customers"],
        "segment": ["customer_segments", "customers"],
        "address": ["addresses", "customers"],
        "location": ["addresses", "network_towers"],
        
        # Plan-related
        "plan": ["plans", "customers"],
        "subscription": ["plans", "customers"],
        "price": ["plans", "invoices"],
        "pricing": ["plans"],
        
        # Device-related
        "device": ["devices", "customers"],
        "phone": ["devices", "customers"],
        "iphone": ["devices"],
        "samsung": ["devices"],
        "android": ["devices"],
        
        # Usage-related
        "call": ["calls", "customers"],
        "voice": ["calls"],
        "message": ["messages", "customers"],
        "sms": ["messages"],
        "mms": ["messages"],
        "data": ["data_usage", "customers", "plans"],
        "usage": ["data_usage", "calls", "messages"],
        "roaming": ["roaming_usage", "calls", "messages"],
        "international": ["roaming_usage"],
        
        # Billing-related
        "invoice": ["invoices", "customers"],
        "bill": ["invoices", "customers"],
        "payment": ["payments", "invoices", "customers"],
        "revenue": ["invoices", "payments"],
        "charge": ["invoices"],
        "dispute": ["billing_disputes", "invoices"],
        "overdue": ["invoices"],
        
        # Support-related
        "ticket": ["support_tickets", "customers"],
        "support": ["support_tickets"],
        "issue": ["support_tickets"],
        "complaint": ["support_tickets", "billing_disputes"],
        "satisfaction": ["support_tickets"],
        
        # Network-related
        "tower": ["network_towers", "service_outages"],
        "network": ["network_towers", "service_outages"],
        "outage": ["service_outages", "network_towers"],
        "coverage": ["network_towers"],
        
        # Add-ons and promotions
        "addon": ["add_ons", "customer_addons"],
        "add-on": ["add_ons", "customer_addons"],
        "promotion": ["promotions"],
        "discount": ["promotions", "invoices"],
        "offer": ["promotions"],
    }
    
    # Find relevant tables based on query keywords
    relevant_tables = set()
    
    for keyword, tables in keyword_table_mapping.items():
        if keyword in query:
            relevant_tables.update(tables)
    
    # If no specific tables found, include core tables
    if not relevant_tables:
        relevant_tables = {"customers", "plans", "invoices"}
    
    # Always include relationship tables if needed
    if "customers" in relevant_tables:
        relevant_tables.add("plans")  # For plan details
        relevant_tables.add("customer_segments")  # For segment info
    
    relevant_tables = list(relevant_tables)
    
    # Get metadata for relevant tables
    table_metadata = {
        table: TABLE_METADATA[table] 
        for table in relevant_tables 
        if table in TABLE_METADATA
    }
    
    # Generate schema context for LLM
    schema_context = _generate_schema_context(table_metadata)
    
    return {
        "relevant_tables": relevant_tables,
        "table_metadata": table_metadata,
        "schema_context": schema_context,
        "status": "metadata_retrieved"
    }


def _generate_schema_context(table_metadata: Dict[str, Any]) -> str:
    """Generate schema context string for LLM prompt."""
    schema_parts = []
    
    for table_name, meta in table_metadata.items():
        columns_desc = []
        for col_name, col_info in meta["columns"].items():
            col_type = col_info["type"]
            col_desc = col_info.get("description", "")
            pk_marker = " (PRIMARY KEY)" if col_info.get("is_pk") else ""
            fk_info = f" -> {col_info['fk']}" if col_info.get("fk") else ""
            sample = f" [e.g., {', '.join(str(v) for v in col_info['sample_values'][:3])}]" if col_info.get("sample_values") else ""
            
            columns_desc.append(f"  - {col_name}: {col_type}{pk_marker}{fk_info} -- {col_desc}{sample}")
        
        relationships = []
        for rel in meta.get("relationships", []):
            relationships.append(f"  - {rel['type']} with {rel['table']} via {rel['key']}")
        
        rel_section = "\nRelationships:\n" + "\n".join(relationships) if relationships else ""
        
        table_schema = f"""
TABLE: {table_name}
Description: {meta['description']}
Columns:
{chr(10).join(columns_desc)}{rel_section}
"""
        schema_parts.append(table_schema)
    
    return "\n".join(schema_parts)


def sql_generation_node(state: AgentState) -> Dict[str, Any]:
    """
    Generate SQL query from natural language using LLM.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields with generated SQL
    """
    llm = get_llm()
    
    sanitized_query = state.get("sanitized_query", "")
    schema_context = state.get("schema_context", "")
    retry_count = state.get("sql_retry_count", 0)
    previous_error = state.get("sql_error", "")
    
    # Build the prompt
    system_prompt = f"""You are a SQL expert that converts natural language questions into SQLite queries.

DATABASE SCHEMA:
{schema_context}

RULES:
1. Generate ONLY the SQL query, no explanations or markdown formatting
2. Use only SELECT statements - no INSERT, UPDATE, DELETE, or other modifications
3. Always use proper JOIN syntax when combining tables
4. Use table aliases for readability (e.g., c for customers, p for plans)
5. Include appropriate WHERE clauses to filter data
6. Use aggregate functions (COUNT, SUM, AVG, etc.) when appropriate
7. Always consider NULL values in your conditions
8. Use LIMIT if the query might return many rows
9. For date comparisons, use SQLite date functions
10. Return only relevant columns, not SELECT *

IMPORTANT: Output ONLY the SQL query, nothing else."""

    user_prompt = f"Convert this question to SQL: {sanitized_query}"
    
    # Add error context if retrying
    if retry_count > 0 and previous_error:
        user_prompt += f"\n\nPrevious attempt failed with error: {previous_error}\nPlease fix the SQL query."
    
    try:
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = llm.invoke(messages)
        generated_sql = response.content.strip()
        
        # Clean up the SQL (remove markdown code blocks if present)
        if generated_sql.startswith("```"):
            lines = generated_sql.split("\n")
            # Remove first and last lines if they're code fence markers
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            generated_sql = "\n".join(lines).strip()
        
        return {
            "generated_sql": generated_sql,
            "status": "sql_generated"
        }
        
    except Exception as e:
        return {
            "generated_sql": "",
            "error": f"Failed to generate SQL: {str(e)}",
            "status": "sql_generation_failed"
        }


def sql_validation_node(state: AgentState) -> Dict[str, Any]:
    """
    Validate the generated SQL query.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields with validation result
    """
    generated_sql = state.get("generated_sql", "")
    
    # Validate SQL
    result = output_guardrails.validate_sql(generated_sql)
    
    return {
        "generated_sql": result.sql_query,  # May be modified (e.g., LIMIT added)
        "sql_valid": result.is_valid,
        "sql_error": result.error_message,
        "sql_warnings": result.warnings,
        "status": "sql_validated" if result.is_valid else "sql_validation_failed"
    }


def query_execution_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute the validated SQL query.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields with query results
    """
    sql = state.get("generated_sql", "")
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Execute the query
        cursor.execute(sql)
        
        # Get results
        results = cursor.fetchall()
        
        # Get column names
        column_names = [description[0] for description in cursor.description] if cursor.description else []
        
        conn.close()
        
        # Validate and sanitize results
        validated_results = output_guardrails.validate_results(results, column_names)
        
        return {
            "query_results": validated_results.data,
            "column_names": column_names,
            "row_count": validated_results.row_count,
            "was_truncated": validated_results.was_truncated,
            "execution_error": None,
            "status": "query_executed"
        }
        
    except sqlite3.Error as e:
        return {
            "query_results": [],
            "column_names": [],
            "row_count": 0,
            "was_truncated": False,
            "execution_error": str(e),
            "status": "execution_failed"
        }


def result_analysis_node(state: AgentState) -> Dict[str, Any]:
    """
    Analyze query results and generate insights.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields with analysis
    """
    llm = get_llm()
    
    query = state.get("sanitized_query", "")
    sql = state.get("generated_sql", "")
    results = state.get("query_results", [])
    columns = state.get("column_names", [])
    row_count = state.get("row_count", 0)
    was_truncated = state.get("was_truncated", False)
    
    # Format results for LLM
    if not results:
        results_str = "No data returned"
    else:
        # Show first 20 rows max for analysis
        sample_results = results[:20]
        results_str = f"Columns: {', '.join(columns)}\n\n"
        for row in sample_results:
            results_str += f"{row}\n"
        
        if len(results) > 20:
            results_str += f"\n... and {len(results) - 20} more rows"
    
    system_prompt = """You are a data analyst providing insights on query results.

Analyze the data and provide:
1. A brief summary of what the data shows
2. Key insights or patterns you notice
3. Any notable statistics (counts, averages, trends)
4. Potential business implications if relevant

Keep your analysis concise but informative. Use bullet points for clarity."""

    user_prompt = f"""Original Question: {query}

SQL Query Used:
{sql}

Results ({row_count} total rows{', truncated' if was_truncated else ''}):
{results_str}

Provide a clear analysis of these results."""

    try:
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = llm.invoke(messages)
        analysis = response.content.strip()
        
        return {
            "analysis": analysis,
            "status": "completed"
        }
        
    except Exception as e:
        # Provide basic analysis if LLM fails
        basic_analysis = f"Query returned {row_count} rows."
        if was_truncated:
            basic_analysis += f" Results were truncated to {len(results)} rows."
        
        return {
            "analysis": basic_analysis,
            "status": "completed"
        }


def error_handler_node(state: AgentState) -> Dict[str, Any]:
    """
    Handle errors and generate appropriate error messages.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state fields with error handling
    """
    status = state.get("status", "")
    
    if status == "input_failed":
        error = state.get("input_error", "Invalid input")
        return {
            "error": error,
            "analysis": f"Unable to process your query: {error}",
            "status": "error"
        }
    
    elif status == "sql_validation_failed":
        sql_error = state.get("sql_error", "SQL validation failed")
        retry_count = state.get("sql_retry_count", 0)
        
        if retry_count < 2:
            # Allow retry
            return {
                "sql_retry_count": retry_count + 1,
                "status": "retry_sql"
            }
        else:
            return {
                "error": f"Failed to generate valid SQL after multiple attempts: {sql_error}",
                "analysis": "I was unable to generate a valid SQL query for your question. Please try rephrasing your question.",
                "status": "error"
            }
    
    elif status == "execution_failed":
        exec_error = state.get("execution_error", "Query execution failed")
        retry_count = state.get("sql_retry_count", 0)
        
        if retry_count < 2:
            return {
                "sql_retry_count": retry_count + 1,
                "sql_error": exec_error,
                "status": "retry_sql"
            }
        else:
            return {
                "error": f"Query execution failed: {exec_error}",
                "analysis": "The generated SQL query could not be executed. Please try rephrasing your question.",
                "status": "error"
            }
    
    return {
        "error": "An unexpected error occurred",
        "status": "error"
    }


# Conditional edge functions
def should_continue_after_input(state: AgentState) -> str:
    """Determine next step after input validation."""
    if state.get("input_valid"):
        return "metadata"
    return "error"


def should_continue_after_sql_validation(state: AgentState) -> str:
    """Determine next step after SQL validation."""
    if state.get("sql_valid"):
        return "execute"
    return "error"


def should_retry_or_end(state: AgentState) -> str:
    """Determine whether to retry SQL generation or end."""
    status = state.get("status", "")
    if status == "retry_sql":
        return "generate"
    return "end"
