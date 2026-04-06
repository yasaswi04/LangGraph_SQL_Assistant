"""Tools for the LangGraph text-to-SQL orchestrator agent."""

import sqlite3
from typing import Dict, Any, List, Optional
from langchain_core.tools import tool

from database.schema import get_connection, get_db_path
from metadata.table_metadata import TABLE_METADATA, get_schema_for_prompt
from guardrails.input_guards import InputGuardrails
from guardrails.output_guards import OutputGuardrails


# Initialize guardrails
input_guardrails = InputGuardrails()
output_guardrails = OutputGuardrails()


@tool
def get_table_metadata(table_names: Optional[List[str]] = None) -> str:
    """
    Retrieve metadata for database tables including column definitions, 
    types, relationships, and sample values.
    
    Args:
        table_names: Optional list of specific table names to retrieve.
                    If None, returns metadata for all tables.
    
    Returns:
        Formatted string with table metadata for SQL generation context.
    """
    if table_names is None or len(table_names) == 0:
        # Return all tables
        tables_to_fetch = list(TABLE_METADATA.keys())
    else:
        # Filter to requested tables
        tables_to_fetch = [t for t in table_names if t in TABLE_METADATA]
    
    if not tables_to_fetch:
        return "No matching tables found. Available tables: " + ", ".join(TABLE_METADATA.keys())
    
    schema_parts = []
    
    for table_name in tables_to_fetch:
        meta = TABLE_METADATA[table_name]
        columns_desc = []
        
        for col_name, col_info in meta["columns"].items():
            col_type = col_info["type"]
            col_desc = col_info.get("description", "")
            pk_marker = " (PRIMARY KEY)" if col_info.get("is_pk") else ""
            fk_info = f" -> {col_info['fk']}" if col_info.get("fk") else ""
            sample = ""
            if col_info.get("sample_values"):
                sample = f" [e.g., {', '.join(str(v) for v in col_info['sample_values'][:3])}]"
            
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


@tool
def list_available_tables() -> str:
    """
    List all available tables in the database with brief descriptions.
    Use this to understand what data is available before generating SQL.
    
    Returns:
        List of table names with descriptions.
    """
    result = "Available tables in the telecom database:\n\n"
    
    for table_name in sorted(TABLE_METADATA.keys()):
        meta = TABLE_METADATA[table_name]
        result += f"- {table_name}: {meta['description'][:80]}...\n"
    
    return result


@tool
def validate_sql_query(sql_query: str) -> Dict[str, Any]:
    """
    Validate a SQL query for syntax correctness and safety.
    Checks for destructive operations, SQL injection patterns, and syntax errors.
    
    Args:
        sql_query: The SQL query to validate.
    
    Returns:
        Dictionary with 'is_valid', 'error_message', and 'validated_sql'.
    """
    result = output_guardrails.validate_sql(sql_query)
    
    # If basic validation passed, also check against real database
    if result.is_valid:
        try:
            conn = get_connection()
            cursor = conn.cursor()
            # Use EXPLAIN to check syntax without executing
            cursor.execute(f"EXPLAIN QUERY PLAN {result.sql_query}")
            conn.close()
        except sqlite3.Error as e:
            return {
                "is_valid": False,
                "error_message": f"SQL syntax error: {str(e)}",
                "validated_sql": result.sql_query,
                "warnings": result.warnings
            }
    
    return {
        "is_valid": result.is_valid,
        "error_message": result.error_message,
        "validated_sql": result.sql_query,
        "warnings": result.warnings
    }


@tool
def execute_sql_query(sql_query: str) -> Dict[str, Any]:
    """
    Execute a validated SQL query against the database and return results.
    Only SELECT queries are allowed for safety.
    
    Args:
        sql_query: The SQL query to execute (must be a SELECT statement).
    
    Returns:
        Dictionary with 'success', 'columns', 'results', 'row_count', and 'error'.
    """
    # First validate the query
    validation = output_guardrails.validate_sql(sql_query)
    
    if not validation.is_valid:
        return {
            "success": False,
            "error": validation.error_message,
            "columns": [],
            "results": [],
            "row_count": 0
        }
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Execute the validated query
        cursor.execute(validation.sql_query)
        
        # Get results
        results = cursor.fetchall()
        
        # Get column names
        column_names = [description[0] for description in cursor.description] if cursor.description else []
        
        conn.close()
        
        # Validate and sanitize results (mask sensitive data, truncate if needed)
        validated_results = output_guardrails.validate_results(results, column_names)
        
        # Convert results to list of dicts for better readability
        results_as_dicts = []
        for row in validated_results.data[:50]:  # Limit to 50 for display
            results_as_dicts.append(dict(zip(column_names, row)))
        
        return {
            "success": True,
            "columns": column_names,
            "results": results_as_dicts,
            "row_count": validated_results.row_count,
            "was_truncated": validated_results.was_truncated,
            "error": None
        }
        
    except sqlite3.Error as e:
        return {
            "success": False,
            "error": f"Query execution failed: {str(e)}",
            "columns": [],
            "results": [],
            "row_count": 0
        }


@tool  
def validate_user_input(user_query: str) -> Dict[str, Any]:
    """
    Validate user input for safety before processing.
    Checks for prompt injection, SQL injection patterns, and harmful intent.
    
    Args:
        user_query: The user's natural language query.
    
    Returns:
        Dictionary with 'is_valid', 'sanitized_query', 'error_message', and 'warnings'.
    """
    result = input_guardrails.validate(user_query)
    
    return {
        "is_valid": result.is_valid,
        "sanitized_query": result.sanitized_input,
        "error_message": result.error_message,
        "warnings": result.warnings
    }


# List of all tools for the orchestrator
ORCHESTRATOR_TOOLS = [
    validate_user_input,
    list_available_tables,
    get_table_metadata,
    validate_sql_query,
    execute_sql_query,
]

# Tools for the SQL generation sub-agent
SQL_GENERATION_TOOLS = [
    list_available_tables,
    get_table_metadata,
    validate_sql_query,
]
