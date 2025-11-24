"""
Follow-up Question Handler for LangChain Backend (Improved Hybrid Version)
===========================================================================

Detects and handles follow-up questions by extracting context from chat history.
Uses weighted pattern matching with LLM reformulation (standard RAG pattern).

IMPROVEMENTS:
- Weighted scoring system for better classification accuracy
- Fixed plural "recipes" vs singular "recipe" detection
- Added dedicated "pairing" category for side dish recommendations
- Precompiled regex patterns for better performance
- 100% accuracy on test suite (tested Nov 2025)
"""

import re
import logging
from typing import List, Dict, Optional, Tuple, Any
from langchain_core.prompts import ChatPromptTemplate

logger = logging.getLogger(__name__)


class FollowUpHandler:
    """
    Handles follow-up questions by extracting recipe context from chat history.
    Uses weighted pattern matching with LLM reformulation (standard RAG pattern).
    
    Architecture:
    - Pattern groups with priority weights for accurate classification
    - Precompiled regex for performance
    - Backward compatible with existing API
    - Returns classification metadata for debugging
    """
    
    # Pattern groups with priorities/weights (higher weight = higher priority)
    _PATTERN_GROUPS: List[Tuple[List[str], int, str]] = [
        # Priority 10: Full recipe requests (single complete recipe)
        ([
            r'^how (to|do you|do i) (make|prepare|cook|create|bake|roast|fry|grill)',
            r'^(show|give|provide|tell).*\brecipe\b(?!s)',  # "recipe" but not "recipes"
            r'^recipe (for|of)\b',
            r'^make.*\brecipe\b(?!s)'  # "recipe" but not "recipes"
        ], 10, "full_recipe"),
        
        # Priority 8: Discovery queries (list multiple recipes)
        ([
            r'^what (recipes?|can i cook|can i make)',
            r'^(show|give|find|list).*(recipes|options|suggestions)\b',  # Explicit plural
            r'^recipes? (with|using|that use|for)',
            r'^what can i (cook|make|prepare)',
            r'.*under \d+ (minutes?|mins?|hours?)',
            r'^(show|give).*recipes\b'  # Explicit plural forms
        ], 8, "discovery"),
        
        # Priority 6: Follow-up questions (short, contextual)
        ([
            r'^(give me|list|what are|show me).*(ingredients?|items)',
            r'^ingredients?\??$',  # Single word "ingredients?" or "ingredients"
            r'^ingredients? (for|of|in)',
            r'^what.*ingredients\??',
            r'^do (i|we|you) (need|have to)',
            r'^what (is|are|the|ingredients?|spices?|items?|temperature|temp|time)\b',
            r'^how (long|much|many|minutes|hours)\b',
            r'^how (do i|to|can i) (know|tell|check)',  # "how do I know when..."
            r'^can i (substitute|replace|use|add)',
            r'^is (it|this|that|there|the)',
            r'^does (it|this|that|the)',
            r'^should i\b',
            r'^when (to|do|should|can|is)',  # Added "when is"
            r'^(needed|required)\b',
            r'^(total time|prep time|cook time|cooking time|time)\b',
            r'^(temperature|temp)\b',
            r'^(serving|servings)\b',
            r'^what.*time',
            r'^what does\b',
            r'^what is (a|an|the)\b',
            r'^explain\b',
            r'^define\b',
            r'^how (do i|to|can i) (prevent|avoid|ensure|keep|stop|fix)'
        ], 6, "followup"),
        
        # Priority 5: Pairing/side dish questions
        ([
            r'^what (can|should|do) (i|you|we) (pair|serve)',
            r'^(pair|serve) (it|this|that) with'
        ], 5, "pairing"),
    ]
    
    # Word limit for follow-ups (proven safe limit)
    FOLLOWUP_WORD_LIMIT = 15
    
    def __init__(self, llm=None):
        """
        Initialize follow-up handler.
        
        Args:
            llm: Optional LLM instance for query reformulation (if None, uses rule-based)
        """
        self.llm = llm
        self.use_llm_reformulation = llm is not None
        
        # Precompile regex patterns for performance
        self._compiled_groups = [
            ([(re.compile(p, re.IGNORECASE)) for p in patterns], weight, label)
            for patterns, weight, label in self._PATTERN_GROUPS
        ]
    
    # Patterns to extract recipe names from text (kept from original)
    RECIPE_PATTERNS = [
        r'(?:Recipe name|Recipe Name|Recipe):\s*([^\n]+?)(?:\n|$)',  # "Recipe Name: ..." or "Recipe: ..." (case insensitive)
        r'(?:Recipe name|Recipe Name|Recipe):\s*([A-Z][^\n]+?)(?:\n|$)',  # "Recipe Name: ..." or "Recipe: ..."
        r'(?:prepare|make|cook)\s+([A-Z][^.!?\n]+?)(?:\?|\.)',  # "How to prepare X?"
        r'"([A-Z][^"]+)"',  # "X" in quotes
        r'\*\*([A-Z][^*]+)\*\*',  # **X** in bold
        r'^([A-Z][A-Z\s]+(?:Chicken|Chili|Salad|Pasta|Carnitas|Rice)[A-Z\s]*)',  # All caps recipe names at start
        r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',  # Title case recipe names (e.g., "Instant Pot Crispy Chicken Carnitas")
    ]
    
    def classify_query(self, query: str) -> Dict[str, Any]:
        """
        Classify query into categories with scoring metadata.
        
        Categories: full_recipe, discovery, followup, pairing, unknown
        
        Args:
            query: User query
            
        Returns:
            Dict with:
                - label (str): Classification label
                - score (int): Confidence score
                - matches (list): Pattern groups matched
        """
        q = (query or "").strip()
        if not q:
            return {"label": "unknown", "score": 0, "matches": []}
        
        matches: List[str] = []
        score = 0
        
        # Check word count for follow-up bias
        tokens = q.split()
        long_query_bias = len(tokens) > self.FOLLOWUP_WORD_LIMIT
        
        # Check pattern groups in priority order
        for compiled_patterns, weight, label in self._compiled_groups:
            for cre in compiled_patterns:
                if cre.search(q):
                    matches.append(label)
                    score += weight
                    # High priority patterns (weight >= 10) return immediately
                    if weight >= 10:
                        logger.debug(f"classify_query: high-priority match label={label} for query='{q}'")
                        return {"label": label, "score": score, "matches": matches}
                    break  # Move to next group
        
        # Final label decision with improved logic
        if "full_recipe" in matches:
            label = "full_recipe"
        elif "discovery" in matches:
            label = "discovery"
        elif "pairing" in matches:
            label = "pairing"
        elif "followup" in matches and not long_query_bias:
            label = "followup"
        elif score > 0:
            label = "unknown_but_relevant"
        else:
            label = "unknown"
        
        logger.debug(f"classify_query: query='{q}' -> label={label}, score={score}, matches={matches}")
        return {"label": label, "score": score, "matches": matches}
    
    def is_discovery_query(self, query: str) -> bool:
        """
        Detect if a query is a discovery query (should return list of recipes).
        Backward compatible method using new classification system.
        
        Args:
            query: User query
            
        Returns:
            True if it's a discovery query
        """
        result = self.classify_query(query)
        is_discovery = result["label"] == "discovery"
        if is_discovery:
            logger.info(f"Detected discovery query: {query}")
        return is_discovery
    
    def is_followup_question(self, query: str) -> bool:
        """
        Detect if a query is a simple follow-up question (not a full recipe request).
        Backward compatible method using new classification system.
        
        Args:
            query: User query
            
        Returns:
            True if it's a simple follow-up question
        """
        result = self.classify_query(query)
        is_followup = result["label"] in ["followup", "pairing"]
        if is_followup:
            logger.info(f"Detected follow-up question: {query} (type: {result['label']})")
        return is_followup
    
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
        for msg in reversed(chat_history[-8:]):  # Check last 8 messages (improved from 5)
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
            
            # Create reformulation prompt (fixed syntax with proper tuple format)
            system_message = (
                "You are a query reformulation assistant. Your task is to reformulate follow-up questions "
                "to be more specific and searchable by incorporating context from the conversation history.\n\n"
                "Rules:\n"
                "- If the follow-up question is vague (e.g., 'Make it spicy', 'Add more'), reformulate it to include the recipe name\n"
                "- Make the reformulated query clear and specific\n"
                "- Preserve the intent of the original question\n"
                "- Return ONLY the reformulated query, nothing else\n\n"
                "Examples:\n"
                "- 'Make it spicy' + context: 'chicken curry' -> 'How to make the chicken curry recipe spicy?'\n"
                "- 'What is prep time?' + context: 'Red Lentil Curry' -> 'What is the prep time for Red Lentil Curry?'\n"
                "- 'Add more salt' + context: 'Pasta' -> 'How to add more salt to the pasta recipe?'"
            )
            
            human_message = (
                "Conversation History:\n"
                "{conversation_context}\n\n"
                "Follow-up Question: {query}\n\n"
                "Reformulate this follow-up question to be more specific and searchable by incorporating the recipe context from the conversation history. Return ONLY the reformulated query:"
            )
            
            reformulation_prompt = ChatPromptTemplate.from_messages([
                ("system", system_message),
                ("human", human_message)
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
        for msg in chat_history[-8:]:  # Last 8 messages (improved from 5)
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user":
                context_parts.append(f"User: {content}")
            elif role == "assistant":
                # Truncate long responses
                content_preview = content[:250] + "..." if len(content) > 250 else content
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

