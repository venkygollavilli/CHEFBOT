# ChefBot LangChain Backend

LangChain-based RAG pipeline implementation for ChefBot using Groq LLM.

## Features

- ✅ **LangChain RAG Pipeline**: Industry-standard RAG implementation
- ✅ **Groq LLM**: Fast and reliable LLM inference (70B models)
- ✅ **Milvus Vector Store**: Efficient semantic search
- ✅ **Conversation Memory**: Context-aware follow-up questions
- ✅ **FastAPI REST API**: Production-ready API endpoints

## Prerequisites

1. **Groq API Key**: Get your free API key from [Groq Console](https://console.groq.com/)
2. **Python 3.8+**: Required for LangChain
3. **Milvus Database**: Ensure `milvus_recipes.db` exists (from data processing)
4. **Recipe Chunks**: Ensure `recipe_chunks.json` exists

## Installation

1. **Install dependencies**:
   ```bash
   cd /home/nineleaps/Documents/chefbot
   source venv/bin/activate  # Activate virtual environment
   pip install -r backend_langchain/requirements.txt
   ```

2. **Set up environment variables**:
   Create or update `.env` file in project root:
   ```bash
   GROQ_API_KEY=your_groq_api_key_here
   ```

3. **Verify configuration**:
   ```bash
   python backend_langchain/config.py
   ```

## Running the Backend

### Start the API Server

```bash
cd /home/nineleaps/Documents/chefbot
source venv/bin/activate
python backend_langchain/api.py
```

The API will start on **http://localhost:8001** (different port from main backend).

### API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## API Endpoints

### 1. Health Check
```bash
GET /health
```

### 2. Query (RAG)
```bash
POST /query
Content-Type: application/json

{
  "query": "How to prepare a quick chicken dinner?",
  "max_results": 5,
  "include_sources": true,
  "chat_history": [
    {"role": "user", "content": "Show me chicken recipes"},
    {"role": "assistant", "content": "Here are some..."}
  ]
}
```

### 3. Search (Direct Vector Search)
```bash
POST /search
Content-Type: application/json

{
  "query": "chicken pasta",
  "top_k": 10,
  "chunk_type": "metadata"
}
```

### 4. Statistics
```bash
GET /stats
```

## Integration with Frontend

Update your Streamlit frontend to use the LangChain backend:

```python
# In frontend/api_client.py
BACKEND_URL = "http://localhost:8001"  # LangChain backend
```

Or run both backends simultaneously:
- Main backend: `http://localhost:8000`
- LangChain backend: `http://localhost:8001`

## Architecture

```
User Query
    ↓
FastAPI Endpoint (/query)
    ↓
ChefBotRAGChain
    ↓
MilvusRetriever → Vector Search → Relevant Documents
    ↓
Groq LLM → Generate Answer
    ↓
Formatted Response
```

## Key Components

1. **MilvusRetriever** (`milvus_retriever.py`):
   - Custom LangChain retriever for Milvus
   - Handles query embedding and vector search

2. **ChefBotRAGChain** (`rag_chain.py`):
   - Main RAG pipeline
   - Combines retrieval + generation
   - Manages conversation memory

3. **API** (`api.py`):
   - FastAPI endpoints
   - Request/response handling
   - Error handling

## Configuration

Edit `backend_langchain/config.py` or set environment variables:

- `GROQ_API_KEY`: Your Groq API key (required)
- `GROQ_MODEL`: Model name (default: `llama-3.1-70b-versatile`)
- `GROQ_MAX_TOKENS`: Max tokens for generation (default: 2000)
- `DEFAULT_TOP_K`: Number of documents to retrieve (default: 5)
- `MIN_SIMILARITY_SCORE`: Minimum similarity threshold (default: 0.5)

## Testing

### Test Retriever
```bash
python backend_langchain/milvus_retriever.py
```

### Test RAG Chain
```bash
python backend_langchain/rag_chain.py
```

### Test API
```bash
# Start server
python backend_langchain/api.py

# In another terminal, test endpoints
curl http://localhost:8001/health
```

## Advantages over Original Backend

1. **Faster**: Groq LLM is optimized for speed (70B models in <1s)
2. **More Reliable**: LangChain provides robust error handling
3. **Better Memory**: Built-in conversation memory management
4. **Industry Standard**: Uses LangChain's proven RAG patterns
5. **Easier to Extend**: LangChain's modular architecture

## Troubleshooting

### Error: "GROQ_API_KEY is required"
- Set `GROQ_API_KEY` in `.env` file or environment

### Error: "Milvus database not found"
- Run data processing pipeline to create `milvus_recipes.db`

### Error: "ModuleNotFoundError: No module named 'langchain'"
- Install requirements: `pip install -r backend_langchain/requirements.txt`

### Port Already in Use
- Change `API_PORT` in `config.py` or stop the existing server

## Next Steps


1. Test the API with sample queries
2. Integrate with frontend
3. Compare performance with original backend
4. Fine-tune prompts and retrieval settings

## License

Same as main ChefBot project.



