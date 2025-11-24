"""
Streamlit UI Components
========================

Reusable UI components for ChefBot frontend.
Why create components instead of writing UI inline?
To maintain clean structure, improve readability, make UI reusable, and avoid code duplication.
Author: ChefBot Team
"""

import streamlit as st
from typing import List, Dict, Any
from datetime import datetime


def display_recipe_source(source: Dict[str, Any], index: int):
    """
    Display a single recipe source card.
    
    Args:
        source: Recipe source data
        index: Source index
    """
    with st.container():
        # Recipe title with score
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"### 📖 {source['recipe_title']}")
        
        with col2:
            score = source.get('similarity_score', 0.0)
            score_color = "green" if score >= 0.8 else "orange" if score >= 0.6 else "red"
            st.markdown(f"**Score:** :{score_color}[{score:.2f}]")
        
        # Metadata
        col1, col2, col3 = st.columns(3)
        
        with col1:
            prep_time = source.get('prep_time', 'N/A')
            st.markdown(f"⏱️ **Prep:** {prep_time}")
        
        with col2:
            cook_time = source.get('cook_time', 'N/A')
            st.markdown(f"🔥 **Cook:** {cook_time}")
        
        with col3:
            servings = source.get('servings', 'N/A')
            st.markdown(f"🍽️ **Servings:** {servings}")
        
        # Chunk type badge
        chunk_type = source.get('chunk_type', 'unknown')
        badge_color = "blue" if chunk_type == "metadata" else "violet"
        st.markdown(f"**Type:** :{badge_color}[{chunk_type}]")
        
        st.divider()


def display_sources_sidebar(sources: List[Dict[str, Any]]):
    """
    Display recipe sources in sidebar.
    
    Args:
        sources: List of recipe sources
    """
    st.sidebar.markdown("### 📚 Recipe Sources")
    st.sidebar.markdown(f"Found **{len(sources)}** relevant recipes")
    st.sidebar.divider()
    
    if sources:
        for i, source in enumerate(sources, 1):
            with st.sidebar.expander(f"{i}. {source['recipe_title']}", expanded=False):
                score = source.get('similarity_score', 0.0)
                st.markdown(f"**Match Score:** {score:.3f}")
                
                prep_time = source.get('prep_time')
                cook_time = source.get('cook_time')
                servings = source.get('servings')
                
                if prep_time:
                    st.markdown(f"⏱️ Prep: {prep_time}")
                if cook_time:
                    st.markdown(f"🔥 Cook: {cook_time}")
                if servings:
                    st.markdown(f"🍽️ Servings: {servings}")
    else:
        st.sidebar.info("No sources available")


def display_confidence_meter(confidence: float):
    """
    Display confidence score with visual meter.
    
    Args:
        confidence: Confidence score (0.0-1.0)
    """
    # Determine color based on confidence
    if confidence >= 0.8:
        color = "green"
        label = "High Confidence"
    elif confidence >= 0.6:
        color = "orange"
        label = "Medium Confidence"
    else:
        color = "red"
        label = "Low Confidence"
    
    # Display progress bar
    st.progress(confidence)
    
    # Display label
    st.markdown(f"**Confidence:** :{color}[{label}] ({confidence:.2%})")


def display_chat_message(role: str, content: str, sources: List[Dict] = None, confidence: float = None):
    """
    Display a chat message with optional sources and confidence.
    
    Ensures proper Markdown rendering for LLM outputs including:
    - Headings (# Recipe Title, ## Ingredients, ### Instructions)
    - Bold text (**text**)
    - Lists (- item, * item, 1. item)
    - Code blocks (```code```)
    - Line breaks and formatting
    
    Args:
        role: Message role ('user' or 'assistant')
        content: Message content (Markdown formatted)
        sources: Optional list of sources
        confidence: Optional confidence score
    """
    with st.chat_message(role):
        # Render Markdown content
        # Streamlit's st.markdown() supports Markdown by default, including:
        # - Headings (#, ##, ###)
        # - Bold (**text**), Italic (*text*)
        # - Lists (-, *, 1.)
        # - Code blocks (```)
        # - Line breaks
        st.markdown(content, unsafe_allow_html=False)
        
        # Sources and confidence are hidden for professional appearance
        # They are still stored internally for backend processing but not displayed


def display_stats_card(title: str, value: Any, icon: str = "📊"):
    """
    Display a statistics card.
    
    Args:
        title: Card title
        value: Value to display
        icon: Icon emoji
    """
    st.markdown(f"""
    <div style="
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f0f2f6;
        margin-bottom: 1rem;
    ">
        <h3 style="margin: 0; color: #262730;">
            {icon} {title}
        </h3>
        <p style="font-size: 2rem; margin: 0.5rem 0; color: #262730; font-weight: bold;">
            {value}
        </p>
    </div>
    """, unsafe_allow_html=True)


def display_health_status_compact(health: Dict[str, Any]):
    """
    Display compact health status for sidebar (always visible).
    
    Args:
        health: Health status dict
    """
    status = health.get('status', 'unknown')
    
    # Determine color and icon
    if status == 'healthy':
        color = "🟢"
        status_text = "Healthy"
        bg_color = "#d4edda"
        text_color = "#155724"
    elif status == 'degraded':
        color = "🟡"
        status_text = "Degraded"
        bg_color = "#fff3cd"
        text_color = "#856404"
    else:
        color = "🔴"
        status_text = "Unhealthy"
        bg_color = "#f8d7da"
        text_color = "#721c24"
    
    # Display compact status with colored background
    st.markdown(
        f"""
        <div style="
            background-color: {bg_color};
            color: {text_color};
            padding: 0.5rem;
            border-radius: 0.5rem;
            text-align: center;
            margin-bottom: 0.5rem;
            font-weight: bold;
        ">
            {color} {status_text}
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # Component statuses (compact)
    milvus = health.get('milvus', 'unknown')
    llm = health.get('llm', 'unknown')
    embedding = health.get('embedding_model', 'unknown')
    
    milvus_icon = "✅" if milvus == 'healthy' else "❌"
    llm_icon = "✅" if llm == 'healthy' else "❌"
    embedding_icon = "✅" if embedding == 'healthy' else "❌"
    
    st.markdown(f"{milvus_icon} Vector DB | {llm_icon} LLM | {embedding_icon} Embeddings")


def display_health_status(health: Dict[str, Any]):
    """
    Display detailed system health status (expanded view).
    
    Args:
        health: Health status dict
    """
    status = health.get('status', 'unknown')
    
    # Determine color
    if status == 'healthy':
        color = "🟢"
        status_text = "Healthy"
    elif status == 'degraded':
        color = "🟡"
        status_text = "Degraded"
    else:
        color = "🔴"
        status_text = "Unhealthy"
    
    st.markdown(f"### {color} System Status: {status_text}")
    
    # Component statuses
    col1, col2, col3 = st.columns(3)
    
    with col1:
        milvus = health.get('milvus', 'unknown')
        icon = "✅" if milvus == 'healthy' else "❌"
        st.markdown(f"{icon} **Vector DB:** {milvus}")
    
    with col2:
        llm = health.get('llm', 'unknown')
        icon = "✅" if llm == 'healthy' else "❌"
        st.markdown(f"{icon} **LLM:** {llm}")
    
    with col3:
        embedding = health.get('embedding_model', 'unknown')
        icon = "✅" if embedding == 'healthy' else "❌"
        st.markdown(f"{icon} **Embeddings:** {embedding}")


def display_welcome_message():
    """Display welcome message with instructions."""
    st.markdown("""
    ### 👋 Welcome to ChefBot!
    
    I'm your AI-powered cooking assistant. I can help you:
    
    - 🔍 **Find recipes** based on ingredients or dish names
    - ⏱️ **Quick meals** - recipes under 30 minutes
    - 🍽️ **Serving sizes** - recipes for any number of people
    - 📝 **Cooking tips** - instructions and techniques
    - 🥘 **Dietary needs** - vegetarian, vegan, etc.
    
    **Try asking:**
    - "What's a quick chicken dinner under 30 minutes?"
    - "Show me a pasta recipe for 4 people"
    - "How do I make crispy chicken?"
    - "What ingredients do I need for chicken stir-fry?"
    
    Just type your question below! 👇
    """)


def display_example_queries():
    """Display example query buttons."""
    st.markdown("### 💡 Example Questions")
    
    col1, col2 = st.columns(2)
    
    examples = [
        "Quick chicken dinner under 30 minutes",
        "Easy pasta recipes",
        "Healthy vegetarian meals",
        "One-pot dinner ideas",
        "Chicken recipes for 4 people",
        "Recipes with rice",
    ]
    
    for i, example in enumerate(examples):
        col = col1 if i % 2 == 0 else col2
        with col:
            if st.button(f"💬 {example}", key=f"example_{i}", use_container_width=True):
                return example
    
    return None


def display_loading_animation():
    """Display loading animation."""
    with st.spinner("🤔 ChefBot is thinking..."):
        pass


def display_error_message(error: str):
    """
    Display error message.
    
    Args:
        error: Error message
    """
    st.error(f"❌ **Error:** {error}")
    
    with st.expander("🔧 Troubleshooting Tips"):
        st.markdown("""
        **Backend not responding?**
        1. Make sure the backend is running: `python backend/api.py`
        2. Check if Ollama is running: `ollama serve`
        3. Verify the backend URL in the sidebar settings
        
        **Getting timeout errors?**
        - The LLM might be loading the model for the first time
        - Wait a moment and try again
        
        **No results found?**
        - Try different keywords
        - Make your query more general
        - Check the spelling
        """)

