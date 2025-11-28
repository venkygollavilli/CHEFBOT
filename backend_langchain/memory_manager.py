"""
Memory Manager for ChefBot Conversation History
================================================
Manages conversation memory using LangChain BufferMemory.
Stores conversation history in backend (temporary in-memory storage for demo).
"""

from langchain.memory import ConversationBufferWindowMemory
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class SimpleMemoryManager:
    """
    Simple memory manager using LangChain BufferMemory.
    Stores conversation history in memory (temporary for demo).
    """
    
    def __init__(self, memory_window: int = 10):
        """
        Initialize memory manager.
        
        Args:
            memory_window: Number of recent message pairs to keep (default: 10)
        """
        self.memory = ConversationBufferWindowMemory(
            k=memory_window,  # Keep last N conversation turns
            return_messages=True,  # Return as list of message objects
            memory_key="chat_history",
            input_key="input",
            output_key="answer"
        )
        logger.info(f"✓ Memory manager initialized (window size: {memory_window})")
    
    def add_interaction(self, user_input: str, assistant_output: str) -> None:
        """
        Save a user-assistant interaction to memory.
        
        Args:
            user_input: User's query
            assistant_output: Assistant's response
        """
        try:
            self.memory.save_context(
                {"input": user_input},
                {"answer": assistant_output}
            )
            logger.info("✓ Interaction saved to memory")
        except Exception as e:
            logger.error(f"Failed to save interaction to memory: {e}")
    
    def get_history(self) -> List[Any]:
        """
        Get conversation history from memory.
        
        Returns:
            List of message objects (HumanMessage, AIMessage)
        """
        try:
            memory_vars = self.memory.load_memory_variables({})
            return memory_vars.get("chat_history", [])
        except Exception as e:
            logger.error(f"Failed to load memory: {e}")
            return []
    
    def get_history_as_dict(self) -> List[Dict[str, str]]:
        """
        Get conversation history as list of dicts (for API responses).
        
        Returns:
            List of message dicts with 'role' and 'content'
        """
        try:
            messages = self.get_history()
            history = []
            
            for msg in messages:
                # LangChain message objects have type attribute
                msg_type = type(msg).__name__
                
                if "Human" in msg_type:
                    history.append({
                        "role": "user",
                        "content": msg.content
                    })
                elif "AI" in msg_type:
                    history.append({
                        "role": "assistant",
                        "content": msg.content
                    })
            
            return history
        except Exception as e:
            logger.error(f"Failed to format history: {e}")
            return []
    
    def clear(self) -> None:
        """Clear all conversation history from memory."""
        try:
            self.memory.clear()
            logger.info("✓ Memory cleared")
        except Exception as e:
            logger.error(f"Failed to clear memory: {e}")
    
    def get_formatted_history(self) -> str:
        """
        Get conversation history as formatted string (for prompts).
        
        Returns:
            Formatted conversation string
        """
        try:
            messages = self.get_history()
            
            if not messages:
                return ""
            
            formatted_parts = []
            for msg in messages:
                msg_type = type(msg).__name__
                
                if "Human" in msg_type:
                    formatted_parts.append(f"User: {msg.content}")
                elif "AI" in msg_type:
                    # Truncate long responses for context
                    content = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
                    formatted_parts.append(f"Assistant: {content}")
            
            return "\n".join(formatted_parts)
        except Exception as e:
            logger.error(f"Failed to format history: {e}")
            return ""


# ==================== SINGLETON INSTANCE ====================

_memory_manager_instance = None

def get_memory_manager() -> SimpleMemoryManager:
    """
    Get the singleton memory manager instance.
    
    Returns:
        SimpleMemoryManager: Singleton instance
    """
    global _memory_manager_instance
    
    if _memory_manager_instance is None:
        from backend_langchain.config import settings
        _memory_manager_instance = SimpleMemoryManager(
            memory_window=settings.MEMORY_WINDOW
        )
    
    return _memory_manager_instance


def reset_memory_manager() -> None:
    """Reset the memory manager instance (for testing)."""
    global _memory_manager_instance
    _memory_manager_instance = None


# ==================== TESTING ====================

if __name__ == "__main__":
    """Test memory manager"""
    print("\n=== TESTING MEMORY MANAGER ===\n")
    
    # Create manager
    manager = SimpleMemoryManager(memory_window=5)
    
    # Add some interactions
    manager.add_interaction(
        "What are some quick chicken recipes?",
        "Here are some quick chicken recipes: 1. Chicken Stir Fry (20 mins)..."
    )
    
    manager.add_interaction(
        "How do I make the stir fry?",
        "For Chicken Stir Fry: 1. Cut chicken into strips, 2. Heat oil..."
    )
    
    manager.add_interaction(
        "What ingredients do I need?",
        "Ingredients: chicken breast, soy sauce, vegetables, oil, garlic..."
    )
    
    # Get history
    print("History as dict:")
    for msg in manager.get_history_as_dict():
        print(f"  {msg['role']}: {msg['content'][:50]}...")
    
    print("\nFormatted history:")
    print(manager.get_formatted_history())
    
    # Clear
    print("\n✓ Clearing memory...")
    manager.clear()
    
    print(f"History after clear: {len(manager.get_history())} messages")
    print("\n=== TEST PASSED ===\n")

