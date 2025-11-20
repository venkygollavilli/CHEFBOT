"""
LangChain RAG Chain with Groq LLM
===================================

Simplified RAG pipeline using LangChain's retrieval chain with Groq LLM.
"""

import logging
import re
from typing import List, Dict, Optional, Any
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains import create_retrieval_chain
from langchain_core.messages import HumanMessage, AIMessage

from backend_langchain.config import settings
from backend_langchain.milvus_retriever import get_retriever
from backend_langchain.followup_handler import get_followup_handler

logger = logging.getLogger(__name__)


class ChefBotRAGChain:
    """Simplified LangChain RAG chain for ChefBot."""
    
    def __init__(self):
        """Initialize RAG chain."""
        logger.info("Initializing ChefBot RAG Chain...")
        self.llm = self._init_groq_llm()
        self.retriever = get_retriever()
        self.recipe_context_cache: Dict[str, List] = {}
        self.cached_recipe_order: List[str] = []
        self.document_chain = self._build_document_chain()
        self.chain = self._build_rag_chain()
        logger.info("✓ RAG Chain initialized")
    
    def _init_groq_llm(self) -> ChatGroq:
        """Initialize Groq LLM."""
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is required. Set it in .env file or environment.")
        return ChatGroq(
            groq_api_key=settings.GROQ_API_KEY,
            model_name=settings.GROQ_MODEL,
            temperature=settings.GROQ_TEMPERATURE,
            max_tokens=settings.GROQ_MAX_TOKENS,
        )
    
    def _build_document_chain(self):
        """Build the document chain."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", settings.SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", """Answer the user's question using the recipe context below and conversation history.

{context}

Question: {input}

RESPONSE RULES:
- SIMPLE FOLLOW-UPS ("Do I need X?", "How many Y?", "What temperature?"): Answer in 1-3 sentences ONLY. Don't repeat full recipe.
- EXPLANATION/TECHNIQUE/SUBSTITUTION ("What does X mean?", "How do I prevent Y?", "Can I use X instead of Y?"): Answer concisely in 1-3 sentences ONLY. Explain the concept, technique, or substitution. DO NOT provide full recipe. DO NOT include ingredients list or step-by-step instructions. Just answer the specific question asked.
- FULL RECIPES ("How to make...", "Recipe for..."): Provide complete recipe with name, ingredients (quantities), ALL steps, and times/servings.
- DISCOVERY ("What recipes use X?", "Show me Y recipes"): List matching recipes with brief descriptions.
- INGREDIENTS: Extract exact quantities, suggest substitutions, explain prep techniques.
- TIME/PLANNING: Provide prep/cook/total times and servings from recipe metadata.
- ADAPTATION: Help with scaling, dietary modifications, or cooking method variations.
- Use SAME recipe from previous conversation for follow-ups.
- If info not in context, say "I don't have that information in my recipe database".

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
    
    def _extract_concise_answer(self, answer: str, query: str) -> str:
        """Extract concise answer from verbose LLM response."""
        query_lower = query.lower()
        
        # Priority 0: Handle "How long should I" timing questions (very specific)
        if any(phrase in query_lower for phrase in ['how long should i', 'how long do i', 'how long to']):
            # Look for timing information in instructions
            timing_patterns = [
                r'(\d+\s*(?:to\s+\d+\s*)?(?:minutes?|mins?|seconds?|secs?|hours?|hrs?))',  # "5 minutes", "2 to 3 minutes"
                r'(about|approximately|roughly)\s+(\d+\s*(?:minutes?|mins?|seconds?|secs?))',  # "about 5 minutes"
                r'(until|for)\s+(\d+\s*(?:minutes?|mins?|seconds?|secs?|hours?|hrs?))',  # "for 5 minutes"
            ]
            for pattern in timing_patterns:
                match = re.search(pattern, answer, re.IGNORECASE)
                if match:
                    time_value = match.group(0).strip()
                    # Extract the sentence containing this timing
                    sentences = [s.strip() for s in answer.split('.') if s.strip()]
                    for sentence in sentences[:15]:  # Check first 15 sentences
                        if time_value in sentence and not any(header in sentence for header in 
                                ['Recipe Name:', 'Complete Ingredients', 'FULL Step', 'Prep Time:', 'Cook Time:']):
                            return sentence + '.'
                    # Fallback: just return the timing
                    return time_value + '.'
        
        # Priority 1: Handle pairing/side dish questions ("What can I pair with X?")
        if any(keyword in query_lower for keyword in ['pair', 'serve with', 'side dish', 'what to serve']):
            pairing_keywords = ['pair', 'serve', 'goes well', 'complements', 'side', 'alongside', 
                               'bread', 'salad', 'vegetables', 'rice', 'pasta', 'potatoes']
            sentences = [s.strip() for s in answer.split('.') if s.strip()]
            relevant_sentences = []
            for sentence in sentences[:10]:
                if any(keyword in sentence.lower() for keyword in pairing_keywords):
                    if not any(header in sentence for header in ['Recipe Name:', 'Complete Ingredients', 
                                                                 'FULL Step', 'Prep Time:', 'Cook Time:']):
                        relevant_sentences.append(sentence)
                        if len(relevant_sentences) >= 2:
                            break
            if relevant_sentences:
                return '. '.join(relevant_sentences) + '.'
        
        # Priority 2: Handle substitution questions ("Can I use X instead of Y?")
        if any(keyword in query_lower for keyword in ['substitute', 'instead', 'replace', 'can i use']):
            substitution_keywords = ['substitute', 'instead', 'alternative', 'can use', 'replace', 
                                    'swap', 'similar', 'comparable']
            sentences = [s.strip() for s in answer.split('.') if s.strip()]
            relevant_sentences = []
            for sentence in sentences[:10]:  # Check first 10 sentences
                if any(keyword in sentence.lower() for keyword in substitution_keywords):
                    # Skip recipe headers
                    if not any(header in sentence for header in ['Recipe Name:', 'Complete Ingredients', 
                                                                 'FULL Step', 'Prep Time:', 'Cook Time:']):
                        relevant_sentences.append(sentence)
                        if len(relevant_sentences) >= 2:
                            break
            if relevant_sentences:
                return '. '.join(relevant_sentences) + '.'
        
        # Priority 3: Handle explanation questions ("What does X mean?", "What is X?")
        if any(keyword in query_lower for keyword in ['what does', 'what is a', 'what is an', 
                                                      'what is the', 'explain', 'define']):
            explanation_keywords = ['means', 'is a', 'is an', 'refers to', 'technique', 'method', 
                                   'process', 'cooking', 'called']
            sentences = [s.strip() for s in answer.split('.') if s.strip()]
            relevant_sentences = []
            for sentence in sentences[:10]:
                if any(keyword in sentence.lower() for keyword in explanation_keywords):
                    if not any(header in sentence for header in ['Recipe Name:', 'Complete Ingredients', 
                                                                 'FULL Step', 'Prep Time:', 'Cook Time:']):
                        relevant_sentences.append(sentence)
                        if len(relevant_sentences) >= 2:
                            break
            if relevant_sentences:
                return '. '.join(relevant_sentences) + '.'
        
        # Priority 4: Handle technique/advice questions ("How do I prevent Y?")
        if any(keyword in query_lower for keyword in ['prevent', 'avoid', 'ensure', 'keep', 'stop', 'fix']):
            technique_keywords = ['prevent', 'avoid', 'ensure', 'keep', 'stop', 'to', 'by', 'should', 
                                 'need to', 'make sure', 'important', 'tip']
            sentences = [s.strip() for s in answer.split('.') if s.strip()]
            relevant_sentences = []
            for sentence in sentences[:10]:
                if any(keyword in sentence.lower() for keyword in technique_keywords):
                    if not any(header in sentence for header in ['Recipe Name:', 'Complete Ingredients', 
                                                                 'FULL Step', 'Prep Time:', 'Cook Time:']):
                        relevant_sentences.append(sentence)
                        if len(relevant_sentences) >= 2:
                            break
            if relevant_sentences:
                return '. '.join(relevant_sentences) + '.'
        
        # Priority 5: Extract time values (for "what is the prep time" style questions)
        if 'time' in query_lower:
            time_patterns = [
                (r'(?:Prep Time|prep time)[:\s]+(\d+\s*(?:minutes?|hours?|mins?|hrs?))', 'prep time'),
                (r'(?:Cook Time|cook time)[:\s]+(\d+\s*(?:minutes?|hours?|mins?|hrs?))', 'cook time'),
                (r'(?:Total Time|total time)[:\s]+(\d+\s*(?:minutes?|hours?|mins?|hrs?))', 'total time'),
                (r'(\d+\s*(?:minutes?|hours?|mins?|hrs?))', 'time'),
            ]
            for pattern, time_type in time_patterns:
                match = re.search(pattern, answer, re.IGNORECASE)
                if match:
                    time_value = match.group(1).strip()
                    return f"The {time_type} is {time_value}." if time_type != 'time' else f"{time_value}."
        
        # Priority 6: Remove recipe structure and get first meaningful sentence
        if 'Recipe Name:' in answer or 'Complete Ingredients' in answer:
            lines = answer.split('\n')
            for line in lines[:10]:
                line = line.strip()
                if line and not any(line.startswith(p) for p in 
                    ('Recipe Name:', 'Complete Ingredients', 'FULL Step', 'Prep Time:', 'Cook Time:', 'Total Time:', 'Servings:')):
                    if 10 < len(line) < 300:
                        return line
        
        # Priority 7: Extract first 1-2 sentences as fallback
        sentences = [s.strip() for s in answer.split('.') if s.strip() and len(s.strip()) > 5]
        if len(sentences) <= 2:
            return answer
        return '. '.join(sentences[:2]) + '.'
    
    def invoke(self, query: str, chat_history: Optional[List[Dict[str, str]]] = None,
               filters: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Process a query through the RAG chain."""
        logger.info(f"Processing query: '{query[:50]}...'")
        
        try:
            followup_handler = get_followup_handler(llm=self.llm)
            is_simple_followup = followup_handler.is_followup_question(query)
            
            # Check cache for follow-ups
            cached_docs = None
            if is_simple_followup and settings.ENABLE_RECIPE_CONTEXT_CACHE and chat_history:
                for msg in reversed(chat_history[-3:]):
                    if msg.get("role") == "assistant" and msg.get("sources"):
                        sources = msg.get("sources", [])
                        if sources:
                            cached_docs = self._get_cached_recipe_context(
                                sources[0].get("recipe_id"),
                                sources[0].get("recipe_title")
                            )
                            if cached_docs:
                                logger.info("Using cached recipe context (no DB query)")
                                break
            
            # Enhance query if not using cache
            if not cached_docs:
                enhanced_query = followup_handler.enhance_followup_query(query, chat_history)
                if enhanced_query != query:
                    query = enhanced_query
            
            formatted_history = self._format_chat_history(chat_history)
            query_with_instruction = (f"[SIMPLE FOLLOW-UP - Answer concisely in 1-3 sentences only] {query}" 
                                    if is_simple_followup else query)
            
            # Process query
            if cached_docs:
                result = self.document_chain.invoke({
                    "input": query_with_instruction,
                    "chat_history": formatted_history,
                    "context": cached_docs
                })
                answer = result.get("answer", result) if isinstance(result, dict) else str(result)
                result = {"answer": answer, "context": cached_docs}
            elif filters:
                docs = self.retriever.get_relevant_documents(query, filters=filters)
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
                result = self.chain.invoke({
                    "input": query_with_instruction,
                    "chat_history": formatted_history
                })
                if not is_simple_followup and result.get("context"):
                    self._cache_recipe_context(result.get("context", []))
            
            # Store metadata
            original_query = query.split(']', 1)[-1].strip() if ']' in query else query
            result['_is_simple_followup'] = is_simple_followup
            result['_original_query'] = original_query
            
            logger.info("✓ Query processed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            raise
    
    def format_response(self, chain_result: Dict[str, Any], is_simple_followup: bool = False,
                       original_query: str = "") -> Dict[str, Any]:
        """Format chain result into API response format."""
        answer = chain_result.get("answer", "")
        context_docs = chain_result.get("context", [])
        
        # Post-process for simple follow-ups (AGGRESSIVE - always try to extract for follow-ups)
        if is_simple_followup and answer:
            # Check if answer is verbose (more than 3 sentences or contains recipe structure)
            sentence_count = len([s for s in answer.split('.') if s.strip() and len(s.strip()) > 10])
            has_recipe_structure = any(marker in answer for marker in [
                'Recipe Name:', 'Complete Ingredients', 'FULL Step', 'Prep Time:', 'Cook Time:',
                'Total Time:', 'Servings:', 'Ingredients List', 'Step-by-Step'
            ])
            
            # Always extract if verbose (> 200 chars or > 3 sentences or has recipe structure)
            if len(answer) > 200 or sentence_count > 3 or has_recipe_structure:
                concise_answer = self._extract_concise_answer(answer, original_query)
                if concise_answer and len(concise_answer) < len(answer):
                    answer = concise_answer
                    logger.info(f"Extracted concise answer (was {len(chain_result.get('answer', ''))} chars): {answer[:100]}...")
        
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
