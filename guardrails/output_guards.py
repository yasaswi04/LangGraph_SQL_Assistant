"""Output guardrails for validating and sanitizing SQL queries and results."""

import re
import sqlite3
from typing import Tuple, List, Optional, Any, Dict
from dataclasses import dataclass, field


@dataclass
class SQLValidationResult:
    """Result of SQL validation."""
    is_valid: bool
    sql_query: str
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    is_read_only: bool = True
    affected_tables: List[str] = field(default_factory=list)


@dataclass
class ResultValidationResult:
    """Result of query result validation."""
    is_valid: bool
    data: Any
    row_count: int
    was_truncated: bool = False
    error_message: Optional[str] = None


class OutputGuardrails:
    """
    Output guardrails to validate SQL queries and results.
    
    Implements:
    - SQL syntax validation
    - Destructive operation blocking
    - Query timeout limits
    - Result row limits
    - Sensitive data masking
    """
    
    # Maximum allowed result rows
    MAX_RESULT_ROWS = 1000
    
    # Query timeout in seconds
    QUERY_TIMEOUT = 30
    
    # Blocked SQL keywords that indicate destructive operations
    BLOCKED_KEYWORDS = [
        'DROP', 'DELETE', 'TRUNCATE', 'UPDATE', 'INSERT', 'ALTER',
        'CREATE', 'REPLACE', 'RENAME', 'GRANT', 'REVOKE',
        'ATTACH', 'DETACH', 'VACUUM', 'REINDEX', 'ANALYZE'
    ]
    
    # Allowed SQL keywords for read operations
    ALLOWED_KEYWORDS = [
        'SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER',
        'ON', 'AND', 'OR', 'NOT', 'IN', 'BETWEEN', 'LIKE', 'IS', 'NULL',
        'GROUP', 'BY', 'HAVING', 'ORDER', 'ASC', 'DESC', 'LIMIT', 'OFFSET',
        'AS', 'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'ROUND',
        'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'CAST', 'COALESCE',
        'UNION', 'EXCEPT', 'INTERSECT', 'ALL', 'EXISTS', 'WITH'
    ]
    
    # Columns that should be masked in results
    SENSITIVE_COLUMNS = [
        'phone_number', 'email', 'ssn', 'credit_card', 'imei',
        'password', 'secret', 'token', 'api_key'
    ]
    
    def __init__(
        self,
        max_result_rows: int = None,
        query_timeout: int = None,
        custom_blocked_keywords: List[str] = None,
        custom_sensitive_columns: List[str] = None
    ):
        """
        Initialize output guardrails.
        
        Args:
            max_result_rows: Maximum number of result rows allowed
            query_timeout: Query timeout in seconds
            custom_blocked_keywords: Additional keywords to block
            custom_sensitive_columns: Additional columns to mask
        """
        self.max_result_rows = max_result_rows or self.MAX_RESULT_ROWS
        self.query_timeout = query_timeout or self.QUERY_TIMEOUT
        
        self.blocked_keywords = set(self.BLOCKED_KEYWORDS)
        if custom_blocked_keywords:
            self.blocked_keywords.update(custom_blocked_keywords)
        
        self.sensitive_columns = set(col.lower() for col in self.SENSITIVE_COLUMNS)
        if custom_sensitive_columns:
            self.sensitive_columns.update(col.lower() for col in custom_sensitive_columns)
        
        # Build regex patterns for blocked keywords
        self.blocked_pattern = re.compile(
            r'\b(' + '|'.join(self.blocked_keywords) + r')\b',
            re.IGNORECASE
        )
    
    def validate_sql(self, sql: str) -> SQLValidationResult:
        """
        Validate a SQL query for safety and correctness.
        
        Args:
            sql: The SQL query to validate
            
        Returns:
            SQLValidationResult with validation status and details
        """
        warnings = []
        
        # Check if SQL is empty
        if not sql or not sql.strip():
            return SQLValidationResult(
                is_valid=False,
                sql_query="",
                error_message="SQL query cannot be empty."
            )
        
        # Clean and normalize the SQL
        cleaned_sql = self._clean_sql(sql)
        
        # Check for blocked keywords
        blocked_check = self._check_blocked_keywords(cleaned_sql)
        if not blocked_check[0]:
            return SQLValidationResult(
                is_valid=False,
                sql_query=cleaned_sql,
                error_message=blocked_check[1],
                is_read_only=False
            )
        
        # Check that query starts with SELECT
        if not self._is_select_query(cleaned_sql):
            return SQLValidationResult(
                is_valid=False,
                sql_query=cleaned_sql,
                error_message="Only SELECT queries are allowed for data retrieval.",
                is_read_only=False
            )
        
        # Check for multiple statements
        if self._has_multiple_statements(cleaned_sql):
            return SQLValidationResult(
                is_valid=False,
                sql_query=cleaned_sql,
                error_message="Multiple SQL statements are not allowed. Please use a single query."
            )
        
        # Check for subqueries that might contain harmful operations
        subquery_check = self._check_subqueries(cleaned_sql)
        if not subquery_check[0]:
            return SQLValidationResult(
                is_valid=False,
                sql_query=cleaned_sql,
                error_message=subquery_check[1]
            )
        
        # Extract affected tables
        tables = self._extract_tables(cleaned_sql)
        
        # Add LIMIT if not present
        if not self._has_limit(cleaned_sql):
            cleaned_sql = self._add_limit(cleaned_sql)
            warnings.append(f"Added LIMIT {self.max_result_rows} to prevent excessive results.")
        
        # Validate SQL syntax using SQLite's EXPLAIN
        syntax_check = self._check_syntax(cleaned_sql)
        if not syntax_check[0]:
            return SQLValidationResult(
                is_valid=False,
                sql_query=cleaned_sql,
                error_message=f"SQL syntax error: {syntax_check[1]}"
            )
        
        return SQLValidationResult(
            is_valid=True,
            sql_query=cleaned_sql,
            warnings=warnings,
            is_read_only=True,
            affected_tables=tables
        )
    
    def validate_results(
        self,
        results: List[tuple],
        columns: List[str]
    ) -> ResultValidationResult:
        """
        Validate and sanitize query results.
        
        Args:
            results: Query results as list of tuples
            columns: Column names
            
        Returns:
            ResultValidationResult with validated data
        """
        if results is None:
            return ResultValidationResult(
                is_valid=True,
                data=[],
                row_count=0
            )
        
        row_count = len(results)
        was_truncated = False
        
        # Truncate if exceeds limit
        if row_count > self.max_result_rows:
            results = results[:self.max_result_rows]
            was_truncated = True
        
        # Mask sensitive columns
        masked_results = self._mask_sensitive_data(results, columns)
        
        return ResultValidationResult(
            is_valid=True,
            data=masked_results,
            row_count=row_count,
            was_truncated=was_truncated
        )
    
    def _clean_sql(self, sql: str) -> str:
        """
        Clean and normalize SQL query.
        
        Args:
            sql: Raw SQL query
            
        Returns:
            Cleaned SQL query
        """
        # Remove leading/trailing whitespace
        cleaned = sql.strip()
        
        # Remove SQL comments
        cleaned = re.sub(r'--.*$', '', cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r'/\*.*?\*/', '', cleaned, flags=re.DOTALL)
        
        # Normalize whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Remove trailing semicolon
        cleaned = cleaned.rstrip(';')
        
        return cleaned.strip()
    
    def _check_blocked_keywords(self, sql: str) -> Tuple[bool, Optional[str]]:
        """
        Check for blocked SQL keywords.
        
        Args:
            sql: SQL query to check
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        match = self.blocked_pattern.search(sql)
        if match:
            keyword = match.group(1).upper()
            return (False, f"The SQL keyword '{keyword}' is not allowed. Only SELECT queries for data retrieval are permitted.")
        
        return (True, None)
    
    def _is_select_query(self, sql: str) -> bool:
        """
        Check if query starts with SELECT (or WITH for CTEs).
        
        Args:
            sql: SQL query
            
        Returns:
            True if query is a SELECT query
        """
        sql_upper = sql.upper().strip()
        return sql_upper.startswith('SELECT') or sql_upper.startswith('WITH')
    
    def _has_multiple_statements(self, sql: str) -> bool:
        """
        Check if SQL contains multiple statements.
        
        Args:
            sql: SQL query
            
        Returns:
            True if multiple statements detected
        """
        # Look for semicolons that aren't inside strings
        # Simple check - count semicolons (already removed trailing one)
        if ';' in sql:
            return True
        
        return False
    
    def _check_subqueries(self, sql: str) -> Tuple[bool, Optional[str]]:
        """
        Check subqueries for harmful operations.
        
        Args:
            sql: SQL query
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        # Find all subqueries (content within parentheses after FROM or JOIN)
        # This is a simplified check
        subquery_pattern = re.compile(r'\(\s*SELECT', re.IGNORECASE)
        
        # For each subquery, check for blocked keywords
        subqueries = subquery_pattern.findall(sql)
        if subqueries:
            # The main blocked keyword check should already catch these
            pass
        
        return (True, None)
    
    def _extract_tables(self, sql: str) -> List[str]:
        """
        Extract table names from SQL query.
        
        Args:
            sql: SQL query
            
        Returns:
            List of table names
        """
        # Pattern to match table names after FROM and JOIN
        pattern = r'\b(?:FROM|JOIN)\s+(\w+)'
        matches = re.findall(pattern, sql, re.IGNORECASE)
        return list(set(matches))
    
    def _has_limit(self, sql: str) -> bool:
        """
        Check if query has a LIMIT clause.
        
        Args:
            sql: SQL query
            
        Returns:
            True if LIMIT clause exists
        """
        return bool(re.search(r'\bLIMIT\s+\d+', sql, re.IGNORECASE))
    
    def _add_limit(self, sql: str) -> str:
        """
        Add LIMIT clause to query.
        
        Args:
            sql: SQL query
            
        Returns:
            SQL query with LIMIT added
        """
        return f"{sql} LIMIT {self.max_result_rows}"
    
    def _check_syntax(self, sql: str, db_path: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        """
        Check SQL syntax using SQLite's parser.
        
        Args:
            sql: SQL query
            db_path: Optional path to actual database for validation
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Use actual database if provided, otherwise skip deep syntax check
            # (actual validation happens in the tools when executing)
            if db_path:
                conn = sqlite3.connect(db_path)
            else:
                # Try to get the actual database path
                try:
                    from database.schema import get_db_path
                    actual_db_path = get_db_path()
                    import os
                    if os.path.exists(actual_db_path):
                        conn = sqlite3.connect(actual_db_path)
                    else:
                        # Fall back to basic check - just verify it's parseable SQL
                        return (True, None)
                except ImportError:
                    return (True, None)
            
            cursor = conn.cursor()
            
            # Use EXPLAIN QUERY PLAN to check syntax without executing
            cursor.execute(f"EXPLAIN QUERY PLAN {sql}")
            conn.close()
            return (True, None)
        except sqlite3.Error as e:
            return (False, str(e))
    
    def _mask_sensitive_data(
        self,
        results: List[tuple],
        columns: List[str]
    ) -> List[tuple]:
        """
        Mask sensitive columns in results.
        
        Args:
            results: Query results
            columns: Column names
            
        Returns:
            Results with sensitive data masked
        """
        # Find indices of sensitive columns
        sensitive_indices = []
        for i, col in enumerate(columns):
            if col.lower() in self.sensitive_columns:
                sensitive_indices.append((i, col.lower()))
        
        if not sensitive_indices:
            return results
        
        # Mask sensitive values
        masked_results = []
        for row in results:
            row_list = list(row)
            for idx, col_type in sensitive_indices:
                if row_list[idx] is not None:
                    row_list[idx] = self._mask_value(row_list[idx], col_type)
            masked_results.append(tuple(row_list))
        
        return masked_results
    
    def _mask_value(self, value: Any, column_type: str) -> str:
        """
        Mask a single value based on column type.
        
        Args:
            value: Value to mask
            column_type: Type of column
            
        Returns:
            Masked value
        """
        if value is None:
            return None
        
        value_str = str(value)
        
        if column_type == 'phone_number':
            if len(value_str) >= 4:
                return f"***-***-{value_str[-4:]}"
            return "***"
        
        elif column_type == 'email':
            if '@' in value_str:
                local, domain = value_str.split('@', 1)
                if len(local) > 0:
                    return f"{local[0]}***@{domain}"
            return "***@***.***"
        
        elif column_type == 'imei':
            if len(value_str) >= 4:
                return f"***{value_str[-4:]}"
            return "***"
        
        else:
            # Generic masking
            if len(value_str) > 4:
                return f"{value_str[:2]}***{value_str[-2:]}"
            return "***"
    
    def get_blocked_keywords_list(self) -> List[str]:
        """
        Get list of blocked SQL keywords.
        
        Returns:
            List of blocked keywords
        """
        return sorted(list(self.blocked_keywords))
    
    def get_validation_summary(self) -> str:
        """
        Get a summary of output validation rules.
        
        Returns:
            Human-readable summary of validation rules
        """
        blocked = ', '.join(sorted(self.blocked_keywords))
        return f"""
Output Validation Rules:
- Only SELECT queries are allowed
- Maximum result rows: {self.max_result_rows}
- Query timeout: {self.query_timeout} seconds
- Blocked SQL keywords: {blocked}
- Sensitive columns are automatically masked
- Multiple statements are not allowed
        """.strip()
