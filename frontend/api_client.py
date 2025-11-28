"""
API Client for ChefBot Frontend
================================
Handles communication with ChefBot backend API.
Why separate client from UI? 
Because it improves modularity. The UI never directly calls requests — it only talks to a structured client. Makes testing easier and avoids duplicated networking code.
Author: ChefBot Team
"""
import requests
from typing import Dict, List, Optional, Any
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChefBotAPIClient:
    """
    Client for interacting with ChefBot backend API.
    """   
    def __init__(self, api_url: str = "http://localhost:8001"):
        """
        Initialize API client.  
        Args:
            api_url: Base URL of ChefBot API (default: LangChain backend on port 8001)
        """
        self.api_url = api_url.rstrip('/')
        self.timeout = 30  # Groq is fast, reduced timeout
        
    def health_check(self) -> Dict[str, Any]:
        """
        Check backend health status
        Returns:
            Health status dict or error info
        """
        try:
            response = requests.get(
                f"{self.api_url}/health",
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }  
    def query(
        self,
        query: str,
        max_results: int = 5,
        filters: Optional[Dict[str, str]] = None,
        include_sources: bool = True
    ) -> Dict[str, Any]:
        """
        Send query to ChefBot backend.
        
        NOTE: Conversation history is now managed by the backend.
        No need to send chat_history parameter.
        
        Args:
            query: User question
            max_results: Maximum number of recipes to return
            filters: Optional filters
            include_sources: Include source recipes in response
        Returns:
            Query response dict with answer and sources
        """
        try:
            payload = {
                "query": query,
                "max_results": max_results,
                "include_sources": include_sources
            }           
            if filters:
                payload["filters"] = filters
            response = requests.post(
                f"{self.api_url}/query",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Query failed: {e}")
            return {
                "answer": f" Error connecting to ChefBot backend: {str(e)}",
                "sources": [],
                "confidence": 0.0,
                "query": query,
                "num_sources": 0,
                "error": str(e)
            }
    
    def search(
        self,
        query: str,
        top_k: int = 10,
        chunk_type: Optional[str] = None,
        min_score: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Perform direct search without LLM.       
        Args:
            query: Search query
            top_k: Number of results
            chunk_type: Filter by chunk type
            min_score: Minimum similarity score
        Returns:
            Search results dict
        """
        try:
            payload = {
                "query": query,
                "top_k": top_k
            }           
            if chunk_type:
                payload["chunk_type"] = chunk_type
            if min_score:
                payload["min_score"] = min_score
            
            response = requests.post(
                f"{self.api_url}/search",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
            
        except requests.RequestException as e:
            logger.error(f"Search failed: {e}")
            return {
                "results": [],
                "query": query,
                "total_results": 0,
                "error": str(e)
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get system statistics.       
        Returns:
            Statistics dict
        """
        try:
            response = requests.get(
                f"{self.api_url}/stats",
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Stats request failed: {e}")
            return {
                "error": str(e)
            }
    
    def clear_memory(self) -> Dict[str, Any]:
        """
        Clear conversation memory in backend.
        
        Returns:
            Status dict
        """
        try:
            response = requests.delete(
                f"{self.api_url}/memory/clear",
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Clear memory request failed: {e}")
            return {
                "error": str(e)
            }
    
    def get_memory_history(self) -> Dict[str, Any]:
        """
        Get conversation history from backend memory.
        
        Returns:
            History dict with messages
        """
        try:
            response = requests.get(
                f"{self.api_url}/memory/history",
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Get memory history request failed: {e}")
            return {
                "history": [],
                "error": str(e)
            }

