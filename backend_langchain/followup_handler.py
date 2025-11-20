"""
Follow-up Question Handler for LangChain Backend
=================================================

Detects and handles follow-up questions by extracting context from chat history.
Uses LLM to reformulate follow-up queries with conversation context (standard RAG pattern).
"""

import re
import logging
from typing import List, Dict, Optional
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class FollowUpHandler:
    """
    Handles follow-up questions by extracting recipe context from chat history.
    Uses LLM to reformulate queries with conversation context (standard RAG pattern).
    """
    
    def __init__(self, llm=None):
        """
        Initialize follow-up handler.
        
        Args:
            llm: Optional LLM instance for query reformulation (if None, uses rule-based)
        """
        self.llm = llm
        self.use_llm_reformulation = llm is not None
    
    # Patterns that indicate a simple follow-up question (concise answer needed)
    FOLLOWUP_INDICATORS = [
        r'^do (i|we|you) (need|have to)',  # "do I need", "do we have to"
        r'^what (is|are|the|ingredients?|spices?|items?|temperature|temp|time)',  # "what is", "what are", "what is the total time"
        r'^how (long|much|many|minutes|hours)',  # "how many", "how long", "how much"
        r'^can i (substitute|replace|use|add)',  # "can I substitute"
        r'^is (it|this|that|there|the)',  # "is it", "is there", "is the"
        r'^does (it|this|that|the)',  # "does it", "does the"
        r'^should i',  # "should I"
        r'^when (to|do|should|can)',  # "when to add", "when do I", "when should"
        r'^(needed|required)',  # "onions needed?"
        r'^(total time|prep time|cook time|cooking time|time)',  # Time-related
        r'^(temperature|temp)',  # Temperature questions
        r'^(serving|servings)',  # Serving size
        r'^what.*time',  # "what is the time", "what time"
        # Explanation questions (Priority 1 fix)
        r'^what does',  # "what does X mean?"
        r'^what is (a|an|the)',  # "what is a pressure cooker?"
        r'^explain',  # "explain X"
        r'^define',  # "define X"
        # Technique/advice questions (Priority 1 fix)
        r'^how do i (prevent|avoid|ensure|keep|stop|fix)',  # "how do I prevent mushy rice?"
        r'^how to (prevent|avoid|ensure|keep|stop|fix)',  # "how to prevent mushy rice?"
        r'^how can i (prevent|avoid|ensure|keep|stop|fix)',  # "how can I prevent mushy rice?"
        # Pairing/side dish questions (New fix)
        r'^what (can|should|do) (i|you|we) (pair|serve)',  # "what can I pair with", "what should I serve"
        r'^(pair|serve) (it|this|that) with',  # "serve it with", "pair this with"
    ]
    
    # Patterns that indicate a full recipe request or recipe discovery (not a simple follow-up)
    FULL_RECIPE_INDICATORS = [
        # More specific patterns to avoid false positives with technique questions (Priority 1 fix)
        r'^how (to|do you|do i) (make|prepare|cook|create|bake|roast|fry|grill)',  # "how to make", "how do you prepare" (NOT "how to prevent")
        r'^(show|give|provide|tell).*recipe',  # "show me recipe", "give me recipe"
        r'^recipe (for|of)',  # "recipe for"
        r'^make.*recipe',  # "make recipe"
        r'^what (recipes?|can i cook|can i make)',  # "what recipes use...", "what can I cook"
        r'^recipes? (with|using|that use|for)',  # "recipes with chicken", "recipes using spinach"
        r'^(show|give|find).*(recipes?|options|suggestions)',  # "show me chicken recipes", "give me vegan options"
        r'^what can i (cook|make|prepare)',  # "what can I cook for dinner"
    ]
    
    # Patterns to extract recipe names from text
    RECIPE_PATTERNS = [
        r'(?:Recipe name|Recipe Name|Recipe):\s*([^\n]+?)(?:\n|$)',  # "Recipe Name: ..." or "Recipe: ..." (case insensitive)
        r'(?:Recipe name|Recipe Name|Recipe):\s*([A-Z][^\n]+?)(?:\n|$)',  # "Recipe Name: ..." or "Recipe: ..."
        r'(?:prepare|make|cook)\s+([A-Z][^.!?\n]+?)(?:\?|\.)',  # "How to prepare X?"
        r'"([A-Z][^"]+)"',  # "X" in quotes
        r'\*\*([A-Z][^*]+)\*\*',  # **X** in bold
        r'^([A-Z][A-Z\s]+(?:Chicken|Chili|Salad|Pasta|Carnitas|Rice)[A-Z\s]*)',  # All caps recipe names at start
        r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',  # Title case recipe names (e.g., "Instant Pot Crispy Chicken Carnitas")
    ]
    
    def is_followup_question(self, query: str) -> bool:
        """
        Detect if a query is a simple follow-up question (not a full recipe request).
        
        Args:
            query: User query
            
        Returns:
            True if it's a simple follow-up question
        """
        query_lower = query.lower().strip()
        
        # First check if it's a full recipe request - if so, it's NOT a simple follow-up
        for pattern in self.FULL_RECIPE_INDICATORS:
            if re.search(pattern, query_lower):
                logger.info(f"Detected full recipe request (not follow-up): {query}")
                return False
        
        # Check for simple follow-up indicators (relaxed word limit)
        # Questions up to 15 words can be follow-ups if they match patterns
        if len(query.split()) <= 15:
            # Check for follow-up indicators
            for pattern in self.FOLLOWUP_INDICATORS:
                if re.search(pattern, query_lower):
                    logger.info(f"Detected simple follow-up question: {query}")
                    return True
        
        return False
    
    def extract_recipe_from_history(
        self,
        chat_history: Optional[List[Dict[str, str]]]
    ) -> Optional[str]:
        """
        Extract recipe name from chat history.
        
        Args:
            chat_history: List of previous messages
            
        Returns:
            Recipe name if found, None otherwise
        """
        if not chat_history:
            return None
        
        # Look through recent messages (most recent first)
        for msg in reversed(chat_history[-5:]):  # Check last 5 messages
            content = msg.get("content", "")
            
            # PRIORITY 1: Check sources first (most reliable)
            if msg.get("sources"):
                sources = msg.get("sources", [])
                if sources and len(sources) > 0:
                    recipe_title = sources[0].get("recipe_title", "")
                    if recipe_title:
                        logger.info(f"Extracted recipe from sources: {recipe_title}")
                        return recipe_title
            
            # PRIORITY 2: Look for "Recipe Name:" or "Recipe name:" at the start (case insensitive)
            recipe_name_match = re.search(r'Recipe\s+[Nn]ame:\s*([^\n]+)', content, re.IGNORECASE)
            if recipe_name_match:
                recipe_name = recipe_name_match.group(1).strip()
                # Clean up common suffixes and extra text
                recipe_name = re.sub(r'\s+(recipe|preparation|instructions?|\.)$', '', recipe_name, flags=re.IGNORECASE)
                recipe_name = recipe_name.strip('.,;:')
                if len(recipe_name) > 5:  # Valid recipe name
                    logger.info(f"Extracted recipe from 'Recipe Name:' field: {recipe_name}")
                    return recipe_name
            
            # PRIORITY 3: Look for recipe name in first few lines (before ingredients/instructions)
            # Recipe names usually appear early in the response
            lines = content.split('\n')[:10]  # Check first 10 lines
            for line in lines:
                line = line.strip()
                # Look for "Recipe name:" or "Recipe Name:" pattern
                match = re.search(r'Recipe\s+[Nn]ame:\s*(.+)', line, re.IGNORECASE)
                if match:
                    recipe_name = match.group(1).strip()
                    recipe_name = re.sub(r'\s+(recipe|preparation|instructions?|\.)$', '', recipe_name, flags=re.IGNORECASE)
                    recipe_name = recipe_name.strip('.,;:')
                    if len(recipe_name) > 5:
                        logger.info(f"Extracted recipe from line: {recipe_name}")
                        return recipe_name
                
                # Look for title case recipe names at start of line
                if re.match(r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+){2,}', line):
                    # Check if it looks like a recipe name (not an instruction)
                    if not line.lower().startswith(('complete', 'full', 'step', 'ingredient', 'prep', 'cook', 'total', 'serving')):
                        if len(line) > 10 and len(line) < 100:  # Reasonable recipe name length
                            logger.info(f"Extracted recipe from title case: {line}")
                            return line
            
            # PRIORITY 4: Try other patterns (only first 500 chars to avoid instructions)
            content_start = content[:500]
            for pattern in self.RECIPE_PATTERNS:
                matches = re.findall(pattern, content_start, re.MULTILINE | re.IGNORECASE)
                if matches:
                    recipe_name = matches[0].strip()
                    # Clean up common suffixes
                    recipe_name = re.sub(r'\s+(recipe|preparation|instructions?)$', '', recipe_name, flags=re.IGNORECASE)
                    recipe_name = recipe_name.strip('.,;:')
                    # Validate it looks like a recipe name (not an instruction)
                    if (len(recipe_name) > 5 and 
                        not recipe_name.lower().startswith(('place', 'cook', 'top', 'cover', 'transfer', 'stir', 'serve', 'complete', 'full', 'step'))):
                        logger.info(f"Extracted recipe from pattern: {recipe_name}")
                        return recipe_name
        
        return None
    
    def enhance_followup_query(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]]
    ) -> str:
        """
        Enhance a follow-up query using LLM-based reformulation (standard RAG pattern).
        
        Steps:
        1. Uses LLM to reformulate question with conversation context
        2. Returns reformulated query for embedding and search
        
        Args:
            query: Original user query
            chat_history: Previous messages
            
        Returns:
            Reformulated query with full context
        """
        # Check if it's a follow-up
        if not self.is_followup_question(query):
            logger.info("Not a follow-up question, returning original query")
            return query
        
        # Use LLM-based reformulation if available (standard RAG pattern)
        if self.use_llm_reformulation and self.llm:
            return self._reformulate_with_llm(query, chat_history)
        
        # Fallback to rule-based enhancement
        return self._enhance_with_rules(query, chat_history)
    
    def _reformulate_with_llm(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]]
    ) -> str:
        """
        Reformulate follow-up query using LLM with conversation context.
        
        This follows the standard RAG pattern:
        - Uses LLM to understand conversation context
        - Reformulates query to be more specific and searchable
        - Example: "Make it spicy" → "How to make the chicken curry recipe spicy?"
        
        Args:
            query: Original user query
            chat_history: Previous conversation messages
            
        Returns:
            Reformulated query
        """
        try:
            # Build conversation context for LLM
            conversation_context = self._build_conversation_context(chat_history)
            
            # Create reformulation prompt
            reformulation_prompt = ChatPromptTemplate.from_messages([
                "system", """You are a query reformulation assistant. Your task is to reformulate follow-up questions 
to be more specific and searchable by incorporating context from the conversation history.

Rules:
- If the follow-up question is vague (e.g., "Make it spicy", "Add more"), reformulate it to include the recipe name
- Make the reformulated query clear and specific
- Preserve the intent of the original question
- Return ONLY the reformulated query, nothing else

Examples:
- "Make it spicy" + context: "chicken curry" → "How to make the chicken curry recipe spicy?"
- "What is prep time?" + context: "Red Lentil Curry" → "What is the prep time for Red Lentil Curry?"
- "Add more salt" + context: "Pasta" → "How to add more salt to the pasta recipe?"""
                ("human", """Conversation History:
{conversation_context}

Follow-up Question: {query}

Reformulate this follow-up question to be more specific and searchable by incorporating the recipe context from the conversation history. Return ONLY the reformulated query:""")
            ])
            
            # Format conversation context
            context_text = conversation_context if conversation_context else "No previous conversation."
            
            # Invoke LLM for reformulation
            chain = reformulation_prompt | self.llm
            result = chain.invoke({
                "conversation_context": context_text,
                "query": query
            })
            
            # Extract reformulated query
            reformulated_query = result.content.strip() if hasattr(result, 'content') else str(result).strip()
            
            # Clean up (remove quotes if LLM added them)
            reformulated_query = reformulated_query.strip('"').strip("'")
            
            logger.info(f"LLM reformulated query: '{query}' -> '{reformulated_query}'")
            return reformulated_query
            
        except Exception as e:
            logger.warning(f"LLM reformulation failed, falling back to rule-based: {e}")
            return self._enhance_with_rules(query, chat_history)
    
    def _build_conversation_context(self, chat_history: Optional[List[Dict[str, str]]]) -> str:
        """
        Build conversation context string from chat history.
        
        Args:
            chat_history: List of previous messages
            
        Returns:
            Formatted conversation context string
        """
        if not chat_history:
            return ""
        
        context_parts = []
        for msg in chat_history[-5:]:  # Last 5 messages
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user":
                context_parts.append(f"User: {content}")
            elif role == "assistant":
                # Truncate long responses
                content_preview = content[:200] + "..." if len(content) > 200 else content
                context_parts.append(f"Assistant: {content_preview}")
        
        return "\n".join(context_parts)
    
    def _enhance_with_rules(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]]
    ) -> str:
        """
        Fallback: Enhance query using rule-based approach (simple concatenation).
        
        Args:
            query: Original user query
            chat_history: Previous messages
            
        Returns:
            Enhanced query
        """
        # Extract recipe from history
        recipe_name = self.extract_recipe_from_history(chat_history)
        
        if recipe_name:
            # Enhance the query
            enhanced_query = f"{query} for {recipe_name}"
            logger.info(f"Rule-based enhanced query: '{query}' -> '{enhanced_query}'")
            return enhanced_query
        else:
            logger.warning("Could not extract recipe from history for follow-up question")
            return query
    
# Singleton instance
_followup_handler_instance: Optional[FollowUpHandler] = None

def get_followup_handler(llm=None) -> FollowUpHandler:
    """
    Get singleton follow-up handler with optional LLM for query reformulation.
    
    Args:
        llm: Optional LLM instance for LLM-based query reformulation (standard RAG pattern)
        
    Returns:
        FollowUpHandler instance
    """
    global _followup_handler_instance
    if _followup_handler_instance is None:
        _followup_handler_instance = FollowUpHandler(llm=llm)
    elif llm is not None and not _followup_handler_instance.use_llm_reformulation:
        # Update with LLM if provided and not already set
        _followup_handler_instance.llm = llm
        _followup_handler_instance.use_llm_reformulation = True
    return _followup_handler_instance

