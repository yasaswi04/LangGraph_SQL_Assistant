"""
Streamlit UI for Text-to-SQL Application
ChatGPT-style chat interface with persistent conversations.
"""

import streamlit as st
import pandas as pd
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
import sys
sys.path.insert(0, str(Path(__file__).parent))

# Import from app.py endpoints
from app import (
    query, 
    create_conversation, 
    get_conversation, 
    list_conversations,
    delete_conversation,
    get_trace,
    get_tables, 
    get_all_metadata, 
    health_check
)


# Page configuration
st.set_page_config(
    page_title="SQL Assistant",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 5rem;
        max-width: 900px;
    }
    
    .user-message {
        background-color: #343541;
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        color: #ececf1;
    }
    
    .assistant-message {
        background-color: #444654;
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        color: #ececf1;
    }
    
    .message-header {
        font-weight: 600;
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
    }
    
    .user-header { color: #10a37f; }
    .assistant-header { color: #8e8ea0; }
    
    [data-testid="stSidebar"] {
        background-color: #202123;
    }
    
    [data-testid="stSidebar"] .stButton button {
        background-color: transparent;
        border: 1px solid #4a4a4a;
        color: #ececf1;
        text-align: left;
        padding: 0.75rem 1rem;
        width: 100%;
        border-radius: 0.5rem;
        margin-bottom: 0.25rem;
    }
    
    [data-testid="stSidebar"] .stButton button:hover {
        background-color: #2a2b32;
        border-color: #6b6b6b;
    }
    
    .welcome-container {
        text-align: center;
        padding: 3rem;
        color: #ececf1;
    }
    
    .welcome-title {
        font-size: 2rem;
        font-weight: 600;
        margin-bottom: 1rem;
        color: #ececf1;
    }
    
    .welcome-subtitle {
        color: #8e8ea0;
        font-size: 1rem;
        margin-bottom: 2rem;
    }
    
    .trace-info {
        background-color: #1a1a2e;
        padding: 0.5rem 1rem;
        border-radius: 0.25rem;
        font-size: 0.75rem;
        color: #8e8ea0;
        margin-top: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "current_conversation_id" not in st.session_state:
        st.session_state.current_conversation_id = None
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "pending_query" not in st.session_state:
        st.session_state.pending_query = None
    
    if "show_trace" not in st.session_state:
        st.session_state.show_trace = None


def load_conversation(conversation_id: str):
    """Load a conversation from the store."""
    conv = get_conversation(conversation_id)
    if conv:
        st.session_state.current_conversation_id = conversation_id
        # Convert stored messages to display format
        st.session_state.messages = []
        for msg in conv.get("messages", []):
            st.session_state.messages.append({
                "role": msg["role"],
                "content": msg["content"],
                "sql": msg.get("sql_query"),
                "results": msg.get("query_results"),
                "row_count": msg.get("row_count", 0),
                "trace_id": msg.get("trace_id")
            })


def start_new_conversation():
    """Start a new conversation."""
    result = create_conversation()
    st.session_state.current_conversation_id = result["conversation_id"]
    st.session_state.messages = []


def display_sidebar():
    """Display the sidebar with conversation history."""
    with st.sidebar:
        st.markdown("### 💬 SQL Assistant")
        st.markdown("---")
        
        # New Chat button
        if st.button("+ New Chat", use_container_width=True, key="new_chat"):
            start_new_conversation()
            st.rerun()
        
        st.markdown("---")
        st.markdown("##### Conversations")
        
        # List saved conversations
        conversations = list_conversations(limit=20)
        
        for conv in conversations:
            conv_id = conv["conversation_id"]
            title = conv.get("title", "New Chat")[:30]
            is_current = conv_id == st.session_state.current_conversation_id
            
            col1, col2 = st.columns([5, 1])
            
            with col1:
                if st.button(
                    f"{'▸ ' if is_current else '  '}{title}", 
                    key=f"conv_{conv_id}",
                    use_container_width=True
                ):
                    load_conversation(conv_id)
                    st.rerun()
            
            with col2:
                if st.button("🗑️", key=f"del_{conv_id}"):
                    delete_conversation(conv_id)
                    if is_current:
                        start_new_conversation()
                    st.rerun()
        
        # Schema info
        st.markdown("---")
        st.markdown("##### Database Tables")
        
        tables = get_tables()
        metadata = get_all_metadata()
        
        for table in sorted(tables)[:10]:  # Limit to first 10
            meta = metadata.get(table, {})
            with st.expander(f"📋 {table}"):
                st.caption(meta.get("description", "")[:80])


def display_welcome():
    """Display welcome screen with example queries."""
    st.markdown("""
    <div class="welcome-container">
        <div class="welcome-title">SQL Assistant</div>
        <div class="welcome-subtitle">Ask questions about your telecom data in natural language</div>
    </div>
    """, unsafe_allow_html=True)
    
    examples = [
        "How many active customers do we have?",
        "What are the top 5 plans by subscribers?",
        "Show total revenue by month",
        "List high priority support tickets",
        "Which customers have the highest data usage?",
        "What is the average call duration?",
    ]
    
    cols = st.columns(2)
    for i, example in enumerate(examples):
        with cols[i % 2]:
            if st.button(example, key=f"example_{i}", use_container_width=True):
                return example
    
    return None


def display_message(message: dict, index: int):
    """Display a single chat message."""
    role = message["role"]
    content = message["content"]
    
    if role == "user":
        st.markdown(f"""
        <div class="user-message">
            <div class="message-header user-header">You</div>
            <div>{content}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        sql = message.get("sql", "")
        results = message.get("results", [])
        row_count = message.get("row_count", 0)
        trace_id = message.get("trace_id")
        
        st.markdown("""
        <div class="assistant-message">
            <div class="message-header assistant-header">SQL Assistant</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Display SQL
        if sql:
            st.markdown("**Generated SQL:**")
            st.code(sql, language="sql")
        
        # Display results
        if results:
            st.markdown(f"**Results** ({row_count} rows):")
            
            if isinstance(results[0], dict):
                df = pd.DataFrame(results)
            else:
                df = pd.DataFrame(results)
            
            st.dataframe(df.head(50), use_container_width=True, hide_index=True)
            
            if len(results) > 50:
                st.caption(f"Showing 50 of {len(results)} results")
        
        # Display analysis
        if content:
            st.markdown("**Analysis:**")
            st.markdown(content)
        
        # Trace info (collapsible)
        if trace_id:
            with st.expander("🔍 View Debug Trace"):
                trace = get_trace(trace_id)
                if trace:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Duration", f"{trace.get('total_duration_ms', 0):.0f}ms")
                    with col2:
                        st.metric("Tool Calls", len(trace.get("tool_calls", [])))
                    with col3:
                        st.metric("LLM Calls", len(trace.get("llm_calls", [])))
                    
                    st.markdown("**Tool Calls:**")
                    for tc in trace.get("tool_calls", []):
                        st.markdown(f"- `{tc['tool_name']}` ({tc.get('duration_ms', 0):.0f}ms)")
                    
                    st.markdown("**Nodes Visited:**")
                    st.text(" → ".join(trace.get("nodes_visited", [])))


def display_chat():
    """Display the chat messages."""
    for i, message in enumerate(st.session_state.messages):
        display_message(message, i)


def main():
    """Main Streamlit application."""
    
    # Initialize
    init_session_state()
    
    # Health check
    health = health_check()
    
    if not health.get("openai_key"):
        st.error("⚠️ Please set OPENAI_API_KEY in your .env file")
        st.stop()
    
    if not health.get("database"):
        st.info("Setting up database...")
        st.rerun()
    
    # Create conversation if none exists
    if not st.session_state.current_conversation_id:
        start_new_conversation()
    
    # Display sidebar
    display_sidebar()
    
    # Process pending query
    if st.session_state.pending_query:
        pending = st.session_state.pending_query
        st.session_state.pending_query = None
        
        # Add user message to display
        st.session_state.messages.append({
            "role": "user",
            "content": pending
        })
        
        with st.spinner("Thinking..."):
            try:
                result = query(
                    pending, 
                    conversation_id=st.session_state.current_conversation_id
                )
                
                # Add assistant message
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result.get("analysis", ""),
                    "sql": result.get("sql", ""),
                    "results": result.get("results", []),
                    "row_count": result.get("row_count", 0),
                    "trace_id": result.get("message_id")
                })
                
            except Exception as e:
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"Sorry, I encountered an error: {str(e)}"
                })
        
        st.rerun()
    
    # Main chat area
    if not st.session_state.messages:
        selected = display_welcome()
        if selected:
            st.session_state.pending_query = selected
            st.rerun()
    else:
        display_chat()
    
    # Input area
    user_input = st.chat_input("Ask a question about your telecom data...")
    
    if user_input:
        st.session_state.pending_query = user_input
        st.rerun()


if __name__ == "__main__":
    main()
