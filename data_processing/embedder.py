import json
import os
from sentence_transformers import SentenceTransformer
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def load_chunks(chunk_file):
    if not os.path.exists(chunk_file):
        raise FileNotFoundError(f"Chunk file not found: {chunk_file}")
    with open(chunk_file, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    logger.info(f"Loaded {len(chunks)} chunks from {chunk_file}")
    return chunks

def embed_chunks(chunks, model_name="all-MiniLM-L6-v2"):
    model = SentenceTransformer(model_name)
    embeddings = []
    for idx, chunk in enumerate(chunks, 1):
        content = chunk["content"]
        vec = model.encode(content)
        embeddings.append(vec.tolist())
        if idx % 50 == 0:
            logger.info(f"Embedded {idx} chunks")
    logger.info(f"Embedded all {len(chunks)} chunks")
    return embeddings

def save_embeddings(chunks, embeddings, output_file):
    out = [
        {
            "chunk_id": chunk["chunk_id"],
            "embedding": emb,
            "metadata": {k: v for k, v in chunk.items() if k not in ("content", "chunk_id")}
        }
        for chunk, emb in zip(chunks, embeddings)
    ]
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved embeddings to {output_file}")

def main():
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Input file: recipe_chunks.json should be in data_processing module
    # Try multiple possible locations
    possible_paths = [
        os.path.join(script_dir, "recipe_chunks.json"),  # Preferred: in data_processing module
        os.path.join(os.path.dirname(script_dir), "data_processing", "recipe_chunks.json"),  # Alternative
        "recipe_chunks.json"  # Fallback: current directory
    ]
    
    chunk_file = None
    for path in possible_paths:
        if os.path.exists(path):
            chunk_file = path
            break
    
    # If still not found, use the preferred location (will show error later)
    if chunk_file is None:
        chunk_file = os.path.join(script_dir, "recipe_chunks.json")
    
    # Output file: save in data_processing module
    embedding_file = os.path.join(script_dir, "chunk_embeddings.json")
    model_name = "all-MiniLM-L6-v2"           # You can use other SentenceTransformer models

    try:
        logger.info(f"Embedding chunks in {chunk_file} using model {model_name}...")
        chunks = load_chunks(chunk_file)
        embeddings = embed_chunks(chunks, model_name)
        save_embeddings(chunks, embeddings, embedding_file)
        logger.info("Embedding process complete.")
    except FileNotFoundError as e:
        logger.error(f"Error: {e}")
        print(f"\n Error: Could not find {chunk_file}")
        print(f"   Please ensure recipe_chunks.json is in the data_processing directory")
        print(f"   Run the chunker script first to generate recipe_chunks.json")
    except Exception as e:
        logger.error(f"Error during embedding: {e}")
        print(f"\n Error: {e}")
        raise

if __name__ == "__main__":
    main()
