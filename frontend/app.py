"""
ChefBot Streamlit Frontend
===========================

Beautiful, interactive frontend for ChefBot recipe chatbot.

Author: ChefBot Team
"""

import streamlit as st
from typing import List, Dict, Any
import time
import os

from api_client import ChefBotAPIClient
from components import (
    display_chat_message,
    display_health_status,
    display_health_status_compact,
    display_welcome_message,
    display_example_queries,
    display_error_message,
    display_stats_card,
    display_recipe_source
)

# Page configuration
st.set_page_config(
    page_title="ChefBot - AI Recipe Assistant",
    page_icon="👨‍🍳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    /* Main title styling */
    .main-title {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    
    /* Subtitle styling */
    .subtitle {
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
    }
    
    /* Chat message styling */
    .stChatMessage {
        padding: 1rem;
        border-radius: 0.5rem;
    }
    
    /* Button styling */
    .stButton button {
        width: 100%;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "api_client" not in st.session_state:
        st.session_state.api_client = None
    
    if "backend_url" not in st.session_state:
        # Read from environment variable (for Docker) or use default
        st.session_state.backend_url = os.getenv("BACKEND_URL", "http://localhost:8001")
    
    if "current_sources" not in st.session_state:
        st.session_state.current_sources = []
    
    # Health status cache (to avoid checking on every rerun)
    if "health_status" not in st.session_state:
        st.session_state.health_status = None
    if "health_check_time" not in st.session_state:
        st.session_state.health_check_time = 0


def setup_sidebar():
    """Setup sidebar with settings and information."""
    with st.sidebar:
        # Initialize API client if not exists (use default backend URL)
        if st.session_state.api_client is None:
            st.session_state.api_client = ChefBotAPIClient(st.session_state.backend_url)
        
        # Health check (automatic on startup + manual refresh)
        st.markdown("## 🏥 System Health")
        
        # Auto-check health on startup or if cache is old (>30 seconds)
        current_time = time.time()
        should_check = (
            st.session_state.health_status is None or
            (current_time - st.session_state.health_check_time) > 30 or
            st.session_state.api_client is None
        )
        
        if should_check and st.session_state.api_client:
            with st.spinner("Checking..."):
                health = st.session_state.api_client.health_check()
                st.session_state.health_status = health
                st.session_state.health_check_time = current_time
        
        # Display health status (from cache or new check)
        if st.session_state.health_status:
            display_health_status_compact(st.session_state.health_status)
        elif st.session_state.api_client is None:
            st.warning("⚠️ Backend not configured")
        else:
            st.info("🔄 Checking status...")
        
        # Manual refresh button
        if st.button("🔄 Refresh Status", use_container_width=True):
            with st.spinner("Checking..."):
                health = st.session_state.api_client.health_check()
                st.session_state.health_status = health
                st.session_state.health_check_time = time.time()
                display_health_status(st.session_state.health_status)
                st.rerun()
        
        st.divider()
        
        # Set default query settings (hidden from user)
        st.session_state.max_results = 5
        st.session_state.include_sources = False  # Sources disabled in main output
        
        # Display sources in sidebar if available
        if st.session_state.current_sources:
            st.markdown("## 📚 Recipe Sources")
            st.markdown(f"**{len(st.session_state.current_sources)}** relevant recipes found")
            st.divider()
            for i, source in enumerate(st.session_state.current_sources[:5], 1):  # Show top 5
                display_recipe_source(source, i)
            st.divider()
        
        # Statistics
        if st.button("📊 View Statistics", use_container_width=True):
            with st.spinner("Loading stats..."):
                stats = st.session_state.api_client.get_stats()
                
                if "error" not in stats:
                    st.markdown("### 📈 System Statistics")
                    
                    db_stats = stats.get("database", {})
                    st.metric("Total Recipes", db_stats.get("total_vectors", 0))
                    
                    models = stats.get("models", {})
                    st.markdown(f"**Embedding:** {models.get('embedding_model', 'N/A')}")
                    st.markdown(f"**LLM:** {models.get('llm_model', 'N/A')}")
        
        st.divider()
        
        # Clear chat
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.current_sources = []
            st.rerun()
        
        st.divider()
        
        # About
        st.markdown("### ℹ️ About ChefBot")
        st.markdown("""
        ChefBot is an AI-powered recipe assistant using:
        - 🤖 **RAG** (Retrieval-Augmented Generation)
        - 🔍 **Vector Search** (Milvus)
        - 🧠 **LLM** (Llama 3.1 8B Instant via Groq)
        
        Built with LangChain + FastAPI + Streamlit
        """)


def display_chat_history():
    """Display chat message history."""
    for message in st.session_state.messages:
        role = message["role"]
        content = message["content"]
        sources = message.get("sources", [])
        confidence = message.get("confidence")
        
        display_chat_message(role, content, sources, confidence)


def process_user_query(user_query: str):
    """
    Process user query and get response from backend.
    
    Args:
        user_query: User's question
    """
    # Add user message to chat
    st.session_state.messages.append({
        "role": "user",
        "content": user_query
    })
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(user_query)
    
    # Get response from backend
    with st.chat_message("assistant"):
        with st.spinner("🤔 Thinking..."):
            try:
                # Prepare chat history (exclude current message)
                # Include sources in chat history so backend can extract recipe names
                chat_history = []
                for msg in st.session_state.messages[:-1]:  # Exclude the user message we just added
                    chat_msg = {
                        "role": msg["role"],
                        "content": msg["content"]
                    }
                    # Include sources if available (for assistant messages)
                    if msg.get("sources"):
                        chat_msg["sources"] = msg["sources"]
                    chat_history.append(chat_msg)
                
                response = st.session_state.api_client.query(
                    query=user_query,
                    max_results=st.session_state.get("max_results", 5),
                    include_sources=True,  # Get sources for sidebar display
                    chat_history=chat_history if chat_history else None
                )
                
                # Check for errors
                if "error" in response and response.get("num_sources", 0) == 0:
                    display_error_message(response["error"])
                    return
                
                # Display answer
                answer = response.get("answer", "Sorry, I couldn't generate a response.")
                st.markdown(answer)
                
                # Get confidence and sources (but don't display them)
                confidence = response.get("confidence", 0.0)
                sources = response.get("sources", [])
                
                # Store sources internally but don't display
                st.session_state.current_sources = sources
                
                # Add assistant message to chat
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                    "confidence": confidence
                })
                
            except Exception as e:
                error_msg = f"Error communicating with backend: {str(e)}"
                st.error(error_msg)
                display_error_message(str(e))


def main():
    """Main application function."""
    # Initialize session state
    init_session_state()
    
    # Setup sidebar
    setup_sidebar()
    
    # Main content area
    st.markdown('<h1 class="main-title">👨‍🍳 ChefBot</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Your AI-Powered Recipe Assistant</p>', unsafe_allow_html=True)
    
    # Display welcome message if no chat history
    if not st.session_state.messages:
        display_welcome_message()
        
        # Display example queries
        example_query = display_example_queries()
        if example_query:
            process_user_query(example_query)
            st.rerun()
    else:
        # Display chat history
        display_chat_history()
    
    # Chat input
    user_input = st.chat_input("Ask me anything about recipes... 💬")
    
    if user_input:
        process_user_query(user_input)
        st.rerun()


if __name__ == "__main__":
    main()

