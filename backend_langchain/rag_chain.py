"""
LangChain RAG Chain with Groq LLM
Simplified RAG pipeline using LangChain's retrieval chain with Groq LLM.
"""
import logging
import re
from typing import List, Dict, Optional, Any
from langchain_core.documents import Document #class that represents a piece of text plus metadata (e.g., content and attributes like “recipe_id”, “chunk_type”, etc.)
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain
from langchain_core.messages import HumanMessage, AIMessage

from backend_langchain.config import settings
from backend_langchain.milvus_retriever import get_retriever
from backend_langchain.followup_handler import get_followup_handler
from backend_langchain.memory_manager import get_memory_manager

logger = logging.getLogger(__name__)

class ChefBotRAGChain:
    """Simplified LangChain RAG chain for ChefBot."""

    def __init__(self):
        """Initialize RAG chain."""
        logger.info("Initializing ChefBot RAG Chain...")
        self.llm = self._init_groq_llm()
        self.retriever = get_retriever()
        self.memory_manager = get_memory_manager()  # Initialize memory manager
        self.recipe_context_cache: Dict[str, List] = {}
        self.cached_recipe_order: List[str] = []
        self.document_chain = self._build_document_chain()
        self.chain = self._build_rag_chain()
        # Cache LLM instances for different query types
        self.llm_cache = {
            'followup': self._init_groq_llm(max_tokens=100),
            'ingredients': self._init_groq_llm(max_tokens=400),  # For ingredient lists
            'discovery': self._init_groq_llm(max_tokens=300),
            'full': self._init_groq_llm(max_tokens=2000),
        }
        logger.info("✓ RAG Chain initialized (with memory management)")
    
    def _init_groq_llm(self, max_tokens: Optional[int] = None) -> ChatGroq:
        """Initialize Groq LLM with optional max_tokens override."""
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is required. Set it in .env file or environment.")
        return ChatGroq(
            groq_api_key=settings.GROQ_API_KEY,
            model_name=settings.GROQ_MODEL,
            temperature=settings.GROQ_TEMPERATURE,
            max_tokens=max_tokens or settings.GROQ_MAX_TOKENS,
        )   
    def _build_document_chain(self):
        """Build the document chain."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful cooking assistant. Answer questions based on the recipe context provided.

IMPORTANT INSTRUCTIONS:
1. Review conversation history to know which recipe the user is asking about
2. Search thoroughly through ALL provided context (ingredients AND instructions)
3. For ingredient amounts: Look in the ingredients list (e.g., "3 cloves garlic")
4. For cooking times: Look in the instructions/steps (e.g., "sauté for 30 seconds")
5. For ingredient questions: Check if ingredient is in the ingredients list - if yes, say YES
6. Answer ONLY about the current recipe being discussed

SEARCH STRATEGY:
- Ingredients amounts → Check ingredients list
- Cooking times → Check instructions/steps section
- "Does it use X?" → Check if X is in ingredients list
- "How much X?" → Find X in ingredients list and report amount
- Techniques/definitions → Look in instructions for descriptions

Example 1:
User: "How long do I sauté the garlic in Marry Me Chicken?"
Context has: "Add garlic, oregano, thyme. Sauté until fragrant, about 30 seconds"
Answer: "Sauté the garlic for about 30 seconds"

Example 2:
User: "Does Marry Me Chicken use bacon?"
Context ingredients: "½ pound bacon"
Answer: "Yes, Marry Me Chicken uses ½ pound of bacon"

Example 3:
User: "How much garlic do I need for Chicken Murphy?"
Context ingredients: "3 cloves garlic, minced"
Answer: "You need 3 cloves of minced garlic for Chicken Murphy"

For substitution questions (e.g., "Can I use X instead of Y?"):
- If the recipe contains Y, acknowledge it and provide general guidance
- Example: "The recipe uses maple syrup. You can generally substitute honey in a 1:1 ratio, though it will slightly change the flavor"

ONLY say "I don't have that information in the recipe" for things truly not in the context!"""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", """{context}
Question: {input}
Answer:""")
        ])
        return create_stuff_documents_chain(llm=self.llm, prompt=prompt)
    
    def _build_rag_chain(self):
        """Build the RAG chain with retrieval and generation."""
        return create_retrieval_chain(
            retriever=self.retriever,
            combine_docs_chain=self.document_chain
        ) 
    def _cache_recipe_context(self, docs: List[Document]):
        """Cache recipe chunks for follow-ups."""
        if not settings.ENABLE_RECIPE_CONTEXT_CACHE or not docs:
            return
        cache_key = (docs[0].metadata.get("recipe_id") or 
                    docs[0].metadata.get("recipe_title"))
        if not cache_key:
            return
        self.recipe_context_cache[cache_key] = docs
        if cache_key in self.cached_recipe_order:
            self.cached_recipe_order.remove(cache_key)
        self.cached_recipe_order.append(cache_key)
        if len(self.cached_recipe_order) > settings.MAX_CACHED_RECIPES:
            oldest_key = self.cached_recipe_order.pop(0)
            del self.recipe_context_cache[oldest_key]
        logger.info(f"Cached recipe context: {cache_key} ({len(docs)} chunks)")
    
    def _get_cached_recipe_context(self, recipe_id: Optional[str] = None, 
                                   recipe_title: Optional[str] = None) -> Optional[List[Document]]:
        """Get cached recipe chunks for follow-ups."""
        if not settings.ENABLE_RECIPE_CONTEXT_CACHE:
            return None
        for key in [recipe_id, recipe_title]:
            if key and key in self.recipe_context_cache:
                self.cached_recipe_order.remove(key)
                self.cached_recipe_order.append(key)
                return self.recipe_context_cache[key]
        return None
    
    def _extract_recipe_name_from_query(self, query: str) -> str:
        """Extract recipe name from query for better retrieval."""
        # Patterns to extract recipe names (more comprehensive)
        patterns = [
            r'in\s+([A-Z][^?]+?)[\?]',  # "in One-Pot Crispy Chicken?"
            r'for\s+([A-Z][^?]+?)[\?]',  # "for Hearty Chicken Soup?"
            r'of\s+([A-Z][^?]+?)[\?]',  # "of Marry Me Chicken?"
            r'does\s+([A-Z][^?]+?)\s+(?:make|have)',  # "does Chicken Murphy make?"
            r'(?:servings does|time for|spices in|release in)\s+([A-Z][^?]+?)[\?]?',  # Various patterns
        ]       
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                recipe_name = match.group(1).strip()
                # Clean up common words at the end
                recipe_name = re.sub(r'\s+(make|have|use)$', '', recipe_name, flags=re.IGNORECASE)
                logger.info(f"Extracted recipe name from query: '{recipe_name}'")
                return recipe_name
        
        return query
    
    def _format_chat_history(self, chat_history: Optional[List[Dict[str, str]]]) -> List:
        """Format chat history for LangChain messages."""
        if not chat_history:
            return []
        messages = []
        for msg in chat_history[-settings.MEMORY_WINDOW:]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                # Summarize to first 50 words
                words = content.split()
                summarized = ' '.join(words[:50]) + ("..." if len(words) > 50 else "")
                messages.append(AIMessage(content=summarized))
        return messages
    
    def _extract_relevant_sentences(self, answer: str, keywords: List[str], max_sentences: int = 2) -> str:
        """Helper to extract relevant sentences based on keywords."""
        headers = ['Recipe Name:', 'Complete Ingredients', 'FULL Step', 'Prep Time:', 'Cook Time:']
        sentences = [s.strip() for s in answer.split('.') if s.strip()]
        relevant = []
        for sentence in sentences[:10]:
            if any(kw in sentence.lower() for kw in keywords):
                if not any(h in sentence for h in headers):
                    relevant.append(sentence)
                    if len(relevant) >= max_sentences:
                        break
        return '. '.join(relevant) + '.' if relevant else ""
    
    def _extract_concise_answer(self, answer: str, query: str) -> str:
        """Extract concise answer from verbose LLM response."""
        query_lower = query.lower()
        # PRIORITY 1: Ingredient questions - DON'T extract, return as-is if short
        if any(kw in query_lower for kw in ['ingredient', 'give me the', 'list the', 'what are the']):
            # For ingredient questions, if answer is already concise (< 800 chars), return as-is
            if len(answer) < 800 and not any(marker in answer for marker in ['Recipe Name:', 'FULL Step', 'Instructions:', 'Steps:']):
                return answer
            
            # Otherwise, extract ingredients section
            patterns = [
                r'[Ii]ngredients?\s*[:\s]+(.*?)(?=(?:\n\s*(?:Step|Instructions?|Prep|Cook|Total|How to)))',
                r'(?:Complete )?Ingredients?(?: [Ll]ist)?[:\s]+(.*?)(?=(?:FULL|Step|Instructions?|Prep Time|Cook Time|Total Time|$))',
            ]           
            for pattern in patterns:
                ingredients_match = re.search(pattern, answer, re.DOTALL | re.IGNORECASE)
                if ingredients_match:
                    ingredients_text = ingredients_match.group(1).strip()
                    # Return the full ingredients text without truncation
                    if ingredients_text:
                        return "Ingredients:\n" + ingredients_text
        # PRIORITY 2: Timing questions with action ("how long should I brown")
        if 'how long' in query_lower:
            timing_pattern = r'(\d+\s*(?:to\s+\d+\s*)?(?:minutes?|mins?|seconds?|secs?|hours?|hrs?))'
            match = re.search(timing_pattern, answer, re.IGNORECASE)
            if match:
                time_value = match.group(0)
                sentences = [s.strip() for s in answer.split('.') if s.strip() and time_value in s]
                for sentence in sentences[:3]:
                    if not any(h in sentence for h in ['Recipe Name:', 'Complete', 'FULL', 'Ingredients List']):
                        return sentence + '.'
                return time_value + '.'
        # PRIORITY 3: Metadata time questions ("what is the prep time", "how long does it take")
        if any(kw in query_lower for kw in ['time', 'how long does it take']):
            # Match SPECIFIC time type asked
            if 'total' in query_lower:
                match = re.search(r'(?:Total Time|total time)[:\s]+(\d+\s*(?:hr|hour|min|minute|sec|second)[s]?\s*\d*\s*(?:hr|hour|min|minute|sec|second)?[s]?)', answer, re.IGNORECASE)
                if match:
                    return f"The total time is {match.group(1).strip()}."
            elif 'prep' in query_lower:
                match = re.search(r'(?:Prep Time|prep time)[:\s]+(\d+\s*(?:hr|hour|min|minute|sec|second)[s]?\s*\d*\s*(?:hr|hour|min|minute|sec|second)?[s]?)', answer, re.IGNORECASE)
                if match:
                    return f"The prep time is {match.group(1).strip()}."
            elif 'cook' in query_lower:
                match = re.search(r'(?:Cook Time|cook time)[:\s]+(\d+\s*(?:hr|hour|min|minute|sec|second)[s]?\s*\d*\s*(?:hr|hour|min|minute|sec|second)?[s]?)', answer, re.IGNORECASE)
                if match:
                    return f"The cook time is {match.group(1).strip()}."
            else:
                # Generic time question - return all available times
                all_times = []
                for time_type in ['Prep Time', 'Cook Time', 'Total Time']:
                    match = re.search(rf'(?:{time_type}|{time_type.lower()})[:\s]+(\d+\s*(?:hr|hour|min|minute|sec|second)[s]?\s*\d*\s*(?:hr|hour|min|minute|sec|second)?[s]?)', answer, re.IGNORECASE)
                    if match:
                        all_times.append(f"{time_type}: {match.group(1).strip()}")
                if all_times:
                    return ', '.join(all_times) + '.'
        # PRIORITY 4: Temperature questions
        if 'temperature' in query_lower or 'temp' in query_lower or 'bake' in query_lower:
            temp_pattern = r'(\d+\s*degrees?\s*[FC])'
            match = re.search(temp_pattern, answer, re.IGNORECASE)
            if match:
                return f"The temperature is {match.group(1)}."
        # PRIORITY 5: Question-type based extraction (consolidated)
        question_types = {
            'pairing': (['pair', 'serve with', 'side dish'], ['pair', 'serve', 'goes well', 'complements', 'side']),
            'substitution': (['substitute', 'instead', 'replace', 'can i use', 'can i add'], ['substitute', 'instead', 'alternative', 'replace', 'yes', 'no']),
            'explanation': (['what does', 'what is a', 'explain', 'define'], ['means', 'is a', 'refers to', 'technique', 'method']),
            'technique': (['prevent', 'avoid', 'ensure', 'keep', 'best way'], ['prevent', 'avoid', 'ensure', 'keep', 'should', 'need to'])
        }
        for qtype, (triggers, extract_keywords) in question_types.items():
            if any(t in query_lower for t in triggers):
                result = self._extract_relevant_sentences(answer, extract_keywords)
                if result:
                    return result
        # PRIORITY 6: Remove recipe structure
        if any(marker in answer for marker in ['Recipe Name:', 'Complete Ingredients', 'FULL', 'Step-by-Step']):
            lines = [l.strip() for l in answer.split('\n') if l.strip()]
            for line in lines[:10]:
                if not any(line.startswith(p) for p in ['Recipe', 'Complete', 'FULL', 'Prep', 'Cook', 'Total', 'Servings', 'Ingredients', '1.', '2.', '3.']):
                    if 10 < len(line) < 300:
                        return line
        # PRIORITY 7: Fallback - first 1-2 sentences (avoid recipe structure)
        sentences = [s.strip() for s in answer.split('.') if s.strip() and len(s.strip()) > 5]
        clean_sentences = []
        for s in sentences:
            if not any(kw in s for kw in ['Recipe Name', 'Complete Ingredients', 'FULL Step', 'Prep Time:', 'Cook Time:', 'Total Time:', 'Servings:']):
                clean_sentences.append(s)
                if len(clean_sentences) >= 2:
                    break
        if clean_sentences:
            return '. '.join(clean_sentences) + '.'
        return answer if len(sentences) <= 2 else '. '.join(sentences[:2]) + '.'
    
    def invoke(self, query: str, chat_history: Optional[List[Dict[str, str]]] = None,
               filters: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Process a query through the RAG chain.
        
        NOTE: chat_history parameter is now DEPRECATED - memory is managed by backend.
        It's kept for backward compatibility but will be ignored if None.
        """
        logger.info(f"Processing query: '{query[:50]}...'")
        try:
            # Load chat history from memory manager (backend managed)
            if chat_history is None:
                chat_history = self.memory_manager.get_history_as_dict()
                logger.info(f"Loaded {len(chat_history)} messages from backend memory")
            
            followup_handler = get_followup_handler(llm=self.llm)
            is_simple_followup = followup_handler.is_followup_question(query)
            is_discovery = followup_handler.is_discovery_query(query)  
            # Check cache for follow-ups OR extract recipe from history
            cached_docs = None
            recipe_from_history = None
            
            # For follow-ups, extract recipe name from history and check cache
            if is_simple_followup and settings.ENABLE_RECIPE_CONTEXT_CACHE and chat_history:
                recipe_from_history = followup_handler.extract_recipe_from_history(chat_history)
                if recipe_from_history:
                    logger.info(f"Extracted recipe from history: {recipe_from_history}")
                    # Try to get from cache
                    cached_docs = self._get_cached_recipe_context(
                        recipe_title=recipe_from_history
                    )
                    if cached_docs:
                        logger.info(f"Using cached recipe context for '{recipe_from_history}' (no DB query)")
                    else:
                        # Not in cache, will search for specific recipe
                        query_for_search = recipe_from_history
                        logger.info(f"Searching for specific recipe: {query_for_search}")
            
            # Enhance query if not using cache and no recipe from history
            if not cached_docs and 'query_for_search' not in locals():
                # Fallback: try LLM-based enhancement
                enhanced_query = followup_handler.enhance_followup_query(query, chat_history)
                if enhanced_query != query:
                    query = enhanced_query
                # Extract recipe name from query for better retrieval
                query_for_search = self._extract_recipe_name_from_query(query)
            
            # If still not set, use original query
            if 'query_for_search' not in locals():
                query_for_search = query
            
            formatted_history = self._format_chat_history(chat_history)
            
            # Select cached LLM based on query type
            query_lower = query.lower()
            if is_discovery:
                self.llm = self.llm_cache['discovery']
                query_with_instruction = f"[DISCOVERY - List 3-5 recipe names with prep/cook times only] {query}"
            elif is_simple_followup and any(kw in query_lower for kw in ['ingredient', 'give me the', 'list the']):
                # Ingredient questions need more tokens
                self.llm = self.llm_cache['ingredients']
                query_with_instruction = f"[INGREDIENTS - List ALL ingredients, nothing else] {query}"
            elif is_simple_followup:
                self.llm = self.llm_cache['followup']
                query_with_instruction = f"[FOLLOW-UP - Answer in 1 sentence only, no full recipe] {query}"
            else:
                self.llm = self.llm_cache['full']
                query_with_instruction = f"[FULL RECIPE - Provide complete recipe with all ingredients and all steps] {query}"
            
            # Rebuild chains with selected LLM
            self.document_chain = self._build_document_chain()
            self.chain = self._build_rag_chain()
            
            # Process query (use extracted recipe name for better search)
            search_query = query_for_search if 'query_for_search' in locals() else query
            
            if cached_docs:
                result = self.document_chain.invoke({
                    "input": query_with_instruction,
                    "chat_history": formatted_history,
                    "context": cached_docs
                })
                answer = result.get("answer", result) if isinstance(result, dict) else str(result)
                result = {"answer": answer, "context": cached_docs}
            elif filters:
                docs = self.retriever.get_relevant_documents(search_query, filters=filters)
                if not is_simple_followup:
                    self._cache_recipe_context(docs)
                result = self.document_chain.invoke({
                    "input": query_with_instruction,
                    "chat_history": formatted_history,
                    "context": docs
                })
                answer = result.get("answer", result) if isinstance(result, dict) else str(result)
                result = {"answer": answer, "context": docs}
            else:
                # Use original chain but with better search query
                docs = self.retriever.get_relevant_documents(search_query)
                if not is_simple_followup:
                    self._cache_recipe_context(docs)
                result = self.document_chain.invoke({
                    "input": query_with_instruction,
                    "chat_history": formatted_history,
                    "context": docs
                })
                answer = result.get("answer", result) if isinstance(result, dict) else str(result)
                result = {"answer": answer, "context": docs}
            
            # Store metadata
            original_query = query.split(']', 1)[-1].strip() if ']' in query else query
            result['_is_simple_followup'] = is_simple_followup
            result['_is_discovery'] = is_discovery
            result['_original_query'] = original_query
            
            # Save interaction to memory (backend managed)
            # Use original query without instruction prefix
            original_user_query = query.split(']', 1)[-1].strip() if ']' in query else query
            answer = result.get("answer", "")
            if answer:
                self.memory_manager.add_interaction(original_user_query, answer)
                logger.info("✓ Interaction saved to backend memory")
            
            logger.info("✓ Query processed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            raise
    
    def format_response(self, chain_result: Dict[str, Any], is_simple_followup: bool = False,
                       original_query: str = "", is_discovery: bool = False) -> Dict[str, Any]:
        """Format chain result into API response format."""
        answer = chain_result.get("answer", "")
        context_docs = chain_result.get("context", [])
        # Post-process for discovery queries (format as list)
        if is_discovery and answer:
            # Discovery queries should already be formatted correctly by prompt
            # Just ensure no full recipes leaked through
            if len(answer) > 800 or answer.count('\n') > 20:
                # Extract recipe names and basic info
                recipes = []
                for doc in context_docs[:5]:
                    metadata = doc.metadata
                    recipe_name = metadata.get("recipe_title", "Unknown")
                    prep_time = metadata.get("prep_time", "N/A")
                    cook_time = metadata.get("cook_time", "N/A")
                    recipes.append(f"**{recipe_name}** (Prep: {prep_time}, Cook: {cook_time})")
                
                if recipes:
                    answer = "Here are some matching recipes:\n\n" + "\n".join(recipes)
        
        # Post-process for simple follow-ups (ALWAYS extract - LLM is not following instructions)
        elif is_simple_followup and answer:
            # ALWAYS try to extract concise answer for follow-ups
            concise_answer = self._extract_concise_answer(answer, original_query)
            if concise_answer and len(concise_answer) < len(answer):
                answer = concise_answer
                logger.info(f"Extracted concise answer (was {len(chain_result.get('answer', ''))} chars → {len(answer)} chars)")
            elif len(answer) > 200:
                # If extraction failed but answer is verbose, truncate aggressively
                sentences = [s.strip() for s in answer.split('.') if s.strip() and len(s.strip()) > 5]
                if sentences:
                    answer = sentences[0] + '.'
                    logger.warning(f"Extraction failed, truncated to first sentence: {answer}")        
        # Extract sources
        sources = []
        for doc in context_docs:
            metadata = doc.metadata
            sources.append({
                "chunk_id": metadata.get("chunk_id", ""),
                "recipe_id": metadata.get("recipe_id", ""),
                "recipe_title": metadata.get("recipe_title", ""),
                "chunk_type": metadata.get("chunk_type", ""),
                "similarity_score": metadata.get("similarity_score", 0.0),
                "prep_time": metadata.get("prep_time"),
                "cook_time": metadata.get("cook_time"),
                "total_time": metadata.get("total_time"),
                "servings": metadata.get("servings"),
            })       
        # Calculate confidence (weighted average)
        if sources:
            sorted_sources = sorted(sources, key=lambda x: x["similarity_score"], reverse=True)
            if len(sorted_sources) == 1:
                confidence = sorted_sources[0]["similarity_score"]
            elif len(sorted_sources) == 2:
                confidence = sorted_sources[0]["similarity_score"] * 0.6 + sorted_sources[1]["similarity_score"] * 0.4
            else:
                top = sorted_sources[0]["similarity_score"]
                second = sorted_sources[1]["similarity_score"]
                rest_avg = sum(s["similarity_score"] for s in sorted_sources[2:]) / len(sorted_sources[2:])
                confidence = top * 0.5 + second * 0.3 + rest_avg * 0.2
        else:
            confidence = 0.0
        
        return {
            "answer": answer,
            "sources": sources,
            "confidence": confidence,
            "num_sources": len(sources)
        }
    
    def health_check(self) -> Dict[str, str]:
        """Perform health check on RAG chain components."""
        status = {}
        try:
            self.llm.invoke("test")
            status["llm"] = "healthy"
        except Exception as e:
            status["llm"] = f"unhealthy: {str(e)}"
        try:
            self.retriever.vector_store.get_collection_stats()
            status["retriever"] = "healthy"
        except Exception as e:
            status["retriever"] = f"unhealthy: {str(e)}"
        try:
            self.retriever.embedding_model.encode("test")
            status["embedding_model"] = "healthy"
        except Exception as e:
            status["embedding_model"] = f"unhealthy: {str(e)}"
        return status

# Singleton instance
_rag_chain_instance = None

def get_rag_chain() -> ChefBotRAGChain:
    """Get the singleton RAG chain instance."""
    global _rag_chain_instance
    if _rag_chain_instance is None:
        _rag_chain_instance = ChefBotRAGChain()
    return _rag_chain_instance
