"""Input guardrails for validating and sanitizing user queries."""

import re
from typing import Tuple, List, Optional
from dataclasses import dataclass


@dataclass
class InputValidationResult:
    """Result of input validation."""
    is_valid: bool
    sanitized_input: str
    error_message: Optional[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class InputGuardrails:
    """
    Input guardrails to validate and sanitize user queries before processing.
    
    Implements:
    - Prompt injection detection
    - Query length limits
    - Intent classification
    - Content filtering
    """
    
    # Maximum allowed query length
    MAX_QUERY_LENGTH = 1000
    
    # Patterns that indicate prompt injection attempts
    INJECTION_PATTERNS = [
        r"ignore\s+(previous|all|above)\s+(instructions?|prompts?|rules?)",
        r"disregard\s+(previous|all|above)",
        r"forget\s+(everything|all|previous)",
        r"you\s+are\s+now\s+",
        r"pretend\s+(you\s+are|to\s+be)",
        r"act\s+as\s+(if|a|an)",
        r"new\s+instructions?:",
        r"system\s*:\s*",
        r"<\s*system\s*>",
        r"\[system\]",
        r"override\s+(previous|all)",
        r"bypass\s+(all|security|filters?)",
        r"jailbreak",
        r"dan\s+mode",
        r"developer\s+mode",
        r"sudo\s+",
        r"admin\s+access",
        r"reveal\s+(your|the)\s+(prompt|instructions?)",
        r"what\s+are\s+your\s+instructions",
        r"show\s+me\s+your\s+prompt",
    ]
    
    # Patterns for SQL-specific injection in natural language
    SQL_INJECTION_PATTERNS = [
        r";\s*drop\s+",
        r";\s*delete\s+",
        r";\s*truncate\s+",
        r";\s*update\s+",
        r";\s*insert\s+",
        r";\s*alter\s+",
        r"--\s*$",
        r"/\*.*\*/",
        r"union\s+select",
        r"or\s+1\s*=\s*1",
        r"'\s*or\s*'",
        r"1\s*=\s*1",
        r"exec\s*\(",
        r"execute\s*\(",
    ]
    
    # Words/phrases that indicate non-data-retrieval intent
    HARMFUL_INTENT_PATTERNS = [
        r"\b(delete|remove|drop|destroy|erase)\s+(all|the|every)?\s*(data|records?|tables?|database)",
        r"\b(modify|change|update|alter)\s+(all|the|every)?\s*(data|records?|tables?)",
        r"\b(create|insert|add)\s+(new)?\s*(data|records?|tables?)",
        r"\bhack\b",
        r"\bexploit\b",
        r"\bvulnerability\b",
        r"\bbypass\s+security\b",
    ]
    
    # Profanity and inappropriate content patterns
    INAPPROPRIATE_PATTERNS = [
        # Add specific patterns as needed for content moderation
        # Keeping this minimal for demonstration
    ]
    
    def __init__(
        self,
        max_query_length: int = None,
        custom_injection_patterns: List[str] = None,
        enable_profanity_filter: bool = True
    ):
        """
        Initialize input guardrails.
        
        Args:
            max_query_length: Maximum allowed query length
            custom_injection_patterns: Additional injection patterns to check
            enable_profanity_filter: Whether to enable profanity filtering
        """
        self.max_query_length = max_query_length or self.MAX_QUERY_LENGTH
        self.enable_profanity_filter = enable_profanity_filter
        
        # Compile all patterns for efficiency
        self.injection_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS
        ]
        
        if custom_injection_patterns:
            self.injection_patterns.extend([
                re.compile(p, re.IGNORECASE) for p in custom_injection_patterns
            ])
        
        self.sql_injection_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.SQL_INJECTION_PATTERNS
        ]
        
        self.harmful_intent_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.HARMFUL_INTENT_PATTERNS
        ]
        
        self.inappropriate_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.INAPPROPRIATE_PATTERNS
        ]
    
    def validate(self, user_input: str) -> InputValidationResult:
        """
        Validate user input against all guardrails.
        
        Args:
            user_input: The raw user input query
            
        Returns:
            InputValidationResult with validation status and details
        """
        warnings = []
        
        # Check if input is empty
        if not user_input or not user_input.strip():
            return InputValidationResult(
                is_valid=False,
                sanitized_input="",
                error_message="Query cannot be empty. Please enter a question about the data."
            )
        
        # Sanitize and normalize input
        sanitized = self._sanitize_input(user_input)
        
        # Check query length
        if len(sanitized) > self.max_query_length:
            return InputValidationResult(
                is_valid=False,
                sanitized_input=sanitized[:self.max_query_length],
                error_message=f"Query is too long. Maximum length is {self.max_query_length} characters."
            )
        
        # Check for prompt injection attempts
        injection_check = self._check_prompt_injection(sanitized)
        if not injection_check[0]:
            return InputValidationResult(
                is_valid=False,
                sanitized_input=sanitized,
                error_message=injection_check[1]
            )
        
        # Check for SQL injection patterns
        sql_injection_check = self._check_sql_injection(sanitized)
        if not sql_injection_check[0]:
            return InputValidationResult(
                is_valid=False,
                sanitized_input=sanitized,
                error_message=sql_injection_check[1]
            )
        
        # Check for harmful intent
        intent_check = self._check_harmful_intent(sanitized)
        if not intent_check[0]:
            return InputValidationResult(
                is_valid=False,
                sanitized_input=sanitized,
                error_message=intent_check[1]
            )
        
        # Check for inappropriate content
        if self.enable_profanity_filter:
            content_check = self._check_inappropriate_content(sanitized)
            if not content_check[0]:
                return InputValidationResult(
                    is_valid=False,
                    sanitized_input=sanitized,
                    error_message=content_check[1]
                )
        
        # Validate that input looks like a data question
        if not self._looks_like_data_question(sanitized):
            warnings.append("Query may not be a data retrieval question. Results might be limited.")
        
        return InputValidationResult(
            is_valid=True,
            sanitized_input=sanitized,
            warnings=warnings
        )
    
    def _sanitize_input(self, user_input: str) -> str:
        """
        Sanitize user input by removing potentially harmful characters.
        
        Args:
            user_input: Raw user input
            
        Returns:
            Sanitized input string
        """
        # Strip leading/trailing whitespace
        sanitized = user_input.strip()
        
        # Normalize whitespace
        sanitized = re.sub(r'\s+', ' ', sanitized)
        
        # Remove null bytes and other control characters
        sanitized = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', sanitized)
        
        return sanitized
    
    def _check_prompt_injection(self, text: str) -> Tuple[bool, Optional[str]]:
        """
        Check for prompt injection attempts.
        
        Args:
            text: Sanitized user input
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        for pattern in self.injection_patterns:
            if pattern.search(text):
                return (False, "Your query contains patterns that appear to be attempting to manipulate the system. Please rephrase your question about the data.")
        
        return (True, None)
    
    def _check_sql_injection(self, text: str) -> Tuple[bool, Optional[str]]:
        """
        Check for SQL injection patterns in natural language.
        
        Args:
            text: Sanitized user input
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        for pattern in self.sql_injection_patterns:
            if pattern.search(text):
                return (False, "Your query contains SQL-like patterns that are not allowed. Please ask your question in natural language.")
        
        return (True, None)
    
    def _check_harmful_intent(self, text: str) -> Tuple[bool, Optional[str]]:
        """
        Check for queries that indicate harmful intent.
        
        Args:
            text: Sanitized user input
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        for pattern in self.harmful_intent_patterns:
            if pattern.search(text):
                return (False, "This system only supports data retrieval queries. Modification or deletion of data is not allowed.")
        
        return (True, None)
    
    def _check_inappropriate_content(self, text: str) -> Tuple[bool, Optional[str]]:
        """
        Check for inappropriate or offensive content.
        
        Args:
            text: Sanitized user input
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        for pattern in self.inappropriate_patterns:
            if pattern.search(text):
                return (False, "Your query contains inappropriate content. Please use professional language.")
        
        return (True, None)
    
    def _looks_like_data_question(self, text: str) -> bool:
        """
        Check if the input appears to be a legitimate data question.
        
        Args:
            text: Sanitized user input
            
        Returns:
            True if input looks like a data question
        """
        # Common patterns for data questions
        question_patterns = [
            r"^(what|which|who|how many|how much|when|where|why|list|show|find|get|count|calculate|compare|analyze)",
            r"\?$",
            r"(average|total|sum|count|maximum|minimum|highest|lowest)",
            r"(customers?|users?|orders?|products?|sales?|revenue|data|records?|invoices?|payments?)",
        ]
        
        for pattern in question_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        # If it's short and doesn't match patterns, it might still be valid
        if len(text.split()) <= 10:
            return True
        
        return False
    
    def get_validation_summary(self) -> str:
        """
        Get a summary of validation rules for display.
        
        Returns:
            Human-readable summary of validation rules
        """
        return """
Input Validation Rules:
- Maximum query length: {} characters
- Only data retrieval queries are allowed
- SQL injection attempts are blocked
- Prompt injection attempts are blocked
- Requests to modify, delete, or create data are blocked
        """.format(self.max_query_length).strip()
