"""Utility helper functions for the text-to-SQL application."""

import pandas as pd
import re
from typing import Any, List, Dict, Optional


def format_results(results: List[tuple], columns: List[str]) -> pd.DataFrame:
    """
    Format SQL query results into a pandas DataFrame.
    
    Args:
        results: List of tuples from SQL query
        columns: List of column names
        
    Returns:
        Formatted pandas DataFrame
    """
    if not results:
        return pd.DataFrame(columns=columns)
    
    return pd.DataFrame(results, columns=columns)


def mask_sensitive_data(df: pd.DataFrame, sensitive_columns: Optional[List[str]] = None) -> pd.DataFrame:
    """
    Mask sensitive data in specified columns.
    
    Args:
        df: Input DataFrame
        sensitive_columns: List of column names to mask
        
    Returns:
        DataFrame with masked sensitive data
    """
    if sensitive_columns is None:
        sensitive_columns = ["phone_number", "ssn", "credit_card", "email"]
    
    df_masked = df.copy()
    
    for col in sensitive_columns:
        if col in df_masked.columns:
            df_masked[col] = df_masked[col].apply(lambda x: mask_value(x, col))
    
    return df_masked


def mask_value(value: Any, column_type: str) -> str:
    """
    Mask a single value based on its type.
    
    Args:
        value: The value to mask
        column_type: Type of sensitive data
        
    Returns:
        Masked string
    """
    if value is None:
        return None
    
    value_str = str(value)
    
    if column_type == "phone_number":
        # Show last 4 digits: ***-***-1234
        if len(value_str) >= 4:
            return f"***-***-{value_str[-4:]}"
        return "***"
    
    elif column_type == "email":
        # Show first char and domain: j***@example.com
        if "@" in value_str:
            local, domain = value_str.split("@", 1)
            if len(local) > 0:
                return f"{local[0]}***@{domain}"
        return "***@***.***"
    
    elif column_type == "ssn":
        # Show last 4 digits: ***-**-1234
        if len(value_str) >= 4:
            return f"***-**-{value_str[-4:]}"
        return "***"
    
    elif column_type == "credit_card":
        # Show last 4 digits: ****-****-****-1234
        if len(value_str) >= 4:
            return f"****-****-****-{value_str[-4:]}"
        return "****"
    
    return "***"


def extract_table_names(sql: str) -> List[str]:
    """
    Extract table names from a SQL query.
    
    Args:
        sql: SQL query string
        
    Returns:
        List of table names found in the query
    """
    # Pattern to match table names after FROM and JOIN clauses
    pattern = r'\b(?:FROM|JOIN)\s+(\w+)'
    matches = re.findall(pattern, sql, re.IGNORECASE)
    return list(set(matches))


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text to a maximum length with ellipsis.
    
    Args:
        text: Input text
        max_length: Maximum length
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def format_sql_for_display(sql: str) -> str:
    """
    Format SQL query for better display.
    
    Args:
        sql: Raw SQL query
        
    Returns:
        Formatted SQL query
    """
    # Basic formatting - add newlines after keywords
    keywords = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT JOIN', 'RIGHT JOIN', 
                'INNER JOIN', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'AND', 'OR']
    
    formatted = sql.strip()
    
    for keyword in keywords:
        # Add newline before keyword (except at start)
        formatted = re.sub(
            rf'(?<!^)\b({keyword})\b',
            rf'\n\1',
            formatted,
            flags=re.IGNORECASE
        )
    
    return formatted
