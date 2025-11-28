🤖 ChefBot — AI-Powered Recipe Assistant

Conversational RAG system for real cooking knowledge

🚀 Overview

ChefBot is an intelligent recipe assistant that uses RAG (Retrieval-Augmented Generation) to provide accurate cooking instructions, ingredient breakdowns, substitutions, timing estimates, and follow-up clarifications. Unlike generic LLM chatbots, ChefBot answers strictly using real scraped recipes — preventing hallucinations.

✨ Key Features
🧠 Smart Conversational AI

Understands follow-up questions like:
“How much garlic?”
“How long should I cook it?”
“Can I bake instead?”

Maintains context across the conversation

Disambiguates unclear references

Rewrites follow-up queries intelligently

🔍 Semantic Recipe Retrieval

Recipes are embedded using sentence transformers

Stored in Milvus Lite

Cosine similarity search

Fast results under 50ms

📦 Your Own Private Recipe Knowledge Base

ChefBot builds a reliable cooking dataset:

Scrapes verified recipes

Cleans and normalizes data

Splits into 2 semantic chunks:

metadata (title, ingredients, timing)

instructions

Embeds chunks

Stores vectors locally

🏗️ System Architecture
User → Streamlit UI → FastAPI backend → RAG Service → Milvus + LLM

Components

✔ Scraper — collects recipes from AllRecipes
✔ Cleaner — removes noise & invalid entries
✔ Chunker — splits into metadata + instructions
✔ Embedder — creates 384-dim embeddings
✔ Vector Store — Milvus Lite database
✔ RAG — retrieval + generation pipeline
✔ Frontend — Chat UI for interaction

🛠️ Full Setup Workflow
1) Build the dataset
cd data_processing
python cleaner_recipes.py
python chunker.py
python embedder.py
python vector_store.py

2) Start backend
python backend_langchain/api.py

3) Start frontend
cd frontend
streamlit run app.py


Then open:
👉 http://localhost:8501

🧩 Example Interaction
User: Show me an easy chicken recipe under 30 minutes  
Bot: Suggests “Garlic Lemon Chicken — 20 mins total”

User: What ingredients do I need?  
Bot: Lists exact ingredients  

User: How much butter?  
Bot: 2 tablespoons  

User: Can I substitute it with olive oil?  
Bot: Yes, here’s how the flavor changes…  

User: What can I serve with it?  
Bot: Suggests sides like salad, rice, potatoes


ChefBot understands the context — it knows “it” refers to the last discussed recipe.

📁 Project Structure
chefbot/
├── scraper/
├── data_processing/
├── backend_langchain/
└── frontend/

🧠 Technical Deep Dive
Follow-up Query Handling

ChefBot uses contextual classification to detect references like:

“How much?”

“What about salt?”

“Do I need butter?”

“How long?”

It automatically binds them to the currently active recipe.

Semantic Retrieval

Embeddings generated with MiniLM-L6-v2

Stored in Milvus Lite

Queries ranked based on cosine similarity

Response Grounding

LLM is prohibited from inventing facts.
It answers strictly from retrieved recipe context.

🔧 Troubleshooting

If API port is in use:

lsof -i :8001
kill -9 <PID>


If database not created:

python vector_store.py


If model not found:

pip install sentence-transformers

👨‍🍳 Why ChefBot is Better Than Normal GPT Cooking Chatbots

✔ Uses real recipes — not fabricated ones
✔ Provides exact measurements
✔ Can continue multi-step conversations
✔ Doesn’t “forget context”
✔ Works offline after embedding
✔ Fast retrieval
✔ Professional answer formatting

🙌 Acknowledgments

AllRecipes — Recipe dataset source

Milvus — vector database

Groq — LLM inference API

LangChain — RAG framework