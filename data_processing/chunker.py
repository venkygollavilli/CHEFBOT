"""
Recipe Data Chunker

This module splits cleaned recipe data into smaller, focused chunks for RAG system.
Uses a hybrid chunking strategy:
- Chunk 1: Metadata + Ingredients (for "what" queries)
- Chunk 2: Instructions (for "how to" queries)

Input: cleaned_recipes.json
Output: recipe_chunks.json (2 chunks per recipe)
"""

import json
import logging
from typing import List, Dict
from pathlib import Path

# Set up logging
logging.basicConfig(
    level=logging.INFO,
     format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_metadata_chunk(recipe: Dict, recipe_id: str, chunk_index: int) -> Dict:
    """
    Create a metadata chunk containing recipe information and ingredients.
    
    This chunk is optimized for queries like:
    - "What ingredients do I need for chicken rice?"
    - "How long does it take to make chicken soup?"
    - "Show me recipes under 30 minutes"
    
    Args:
        recipe: Recipe dictionary with all fields
        recipe_id: Unique recipe identifier (e.g., "recipe_001")
        chunk_index: Global chunk index for tracking
    
    Returns:
        Dictionary with chunk metadata and text content
    """
    # Extract fields
    title = recipe.get('title', 'Unknown Recipe')
    prep_time = recipe.get('prep_time', 'N/A')
    cook_time = recipe.get('cook_time', 'N/A')
    total_time = recipe.get('total_time', 'N/A')
    servings = recipe.get('servings', 'N/A')
    ingredients = recipe.get('ingredients', [])
    description = recipe.get('description', '')
    
    # Create natural language text for embedding
    content_parts = [f"Recipe: {title}."]
    
    # Add description if available
    if description:
        content_parts.append(f"Description: {description}.")
    
    # Add timing information
    if prep_time and prep_time != 'N/A':
        content_parts.append(f"Prep time: {prep_time}.")
    if cook_time and cook_time != 'N/A':
        content_parts.append(f"Cook time: {cook_time}.")
    if total_time and total_time != 'N/A':
        content_parts.append(f"Total time: {total_time}.")
    if servings and servings != 'N/A':
        content_parts.append(f"Servings: {servings}.")
    
    # Add ingredients
    if ingredients:
        ingredients_text = ', '.join(ingredients)
        content_parts.append(f"Ingredients: {ingredients_text}.")
    
    content = ' '.join(content_parts)
    
    # Create chunk dictionary
    chunk = {
        "chunk_id": f"{recipe_id}_metadata",
        "chunk_index": chunk_index,
        "recipe_id": recipe_id,
        "recipe_title": title,
        "chunk_type": "metadata",
        "prep_time": prep_time,
        "cook_time": cook_time,
        "total_time": total_time,
        "servings": servings,
        "ingredients_count": len(ingredients),
        "content": content
    }
    
    return chunk


def create_instructions_chunk(recipe: Dict, recipe_id: str, chunk_index: int) -> Dict:
    """
    Create an instructions chunk containing cooking steps.
    
    This chunk is optimized for queries like:
    - "How do I make chicken rice?"
    - "What are the steps to cook chicken soup?"
    - "Walk me through making this recipe"
    
    Args:
        recipe: Recipe dictionary with all fields
        recipe_id: Unique recipe identifier (e.g., "recipe_001")
        chunk_index: Global chunk index for tracking
    
    Returns:
        Dictionary with chunk metadata and text content
    """
    # Extract fields
    title = recipe.get('title', 'Unknown Recipe')
    instructions = recipe.get('instructions', [])
    
    # Create natural language text for embedding
    if instructions:
        # Format instructions with step numbers
        formatted_steps = []
        for i, instruction in enumerate(instructions, 1):
            formatted_steps.append(f"{i}. {instruction}")
        
        instructions_text = ' '.join(formatted_steps)
        content = f"How to make {title}: {instructions_text}"
    else:
        content = f"Instructions for {title} are not available."
    
    # Create chunk dictionary
    chunk = {
        "chunk_id": f"{recipe_id}_instructions",
        "chunk_index": chunk_index,
        "recipe_id": recipe_id,
        "recipe_title": title,
        "chunk_type": "instructions",
        "instructions_count": len(instructions),
        "content": content
    }
    
    return chunk


def chunk_recipe(recipe: Dict, recipe_id: str, start_index: int) -> List[Dict]:
    """
    Split a single recipe into 2 chunks (metadata + instructions).
    
    Args:
        recipe: Recipe dictionary
        recipe_id: Unique recipe identifier
        start_index: Starting chunk index for this recipe
    
    Returns:
        List of 2 chunk dictionaries
    """
    chunks = []
    
    # Create metadata chunk
    metadata_chunk = create_metadata_chunk(recipe, recipe_id, start_index)
    chunks.append(metadata_chunk)
    
    # Create instructions chunk
    instructions_chunk = create_instructions_chunk(recipe, recipe_id, start_index + 1)
    chunks.append(instructions_chunk)
    
    return chunks


def chunk_all_recipes(recipes: List[Dict]) -> List[Dict]:
    """
    Chunk all recipes in the dataset.
    
    Args:
        recipes: List of recipe dictionaries
    
    Returns:
        List of all chunks (2 per recipe)
    """
    logger.info(f"Starting to chunk {len(recipes)} recipes...")
    
    all_chunks = []
    chunk_index = 0
    
    for i, recipe in enumerate(recipes, 1):
        # Generate recipe ID
        recipe_id = f"recipe_{i:03d}"
        
        # Chunk this recipe
        recipe_chunks = chunk_recipe(recipe, recipe_id, chunk_index)
        all_chunks.extend(recipe_chunks)
        
        # Update chunk index
        chunk_index += len(recipe_chunks)
        
        # Progress logging
        if i % 10 == 0:
            logger.info(f"Chunked {i}/{len(recipes)} recipes ({len(all_chunks)} chunks created)")
    
    logger.info(f" Chunking complete! Created {len(all_chunks)} chunks from {len(recipes)} recipes")
    
    return all_chunks


def validate_chunks(chunks: List[Dict]) -> Dict:
    """
    Validate chunk quality and return statistics.
    
    Args:
        chunks: List of chunk dictionaries
    
    Returns:
        Dictionary with validation statistics
    """
    stats = {
        "total_chunks": len(chunks),
        "metadata_chunks": 0,
        "instructions_chunks": 0,
        "empty_content": 0,
        "short_content": 0,
        "avg_content_length": 0,
        "unique_recipes": set()
    }
    
    total_length = 0
    
    for chunk in chunks:
        # Count by type
        if chunk["chunk_type"] == "metadata":
            stats["metadata_chunks"] += 1
        elif chunk["chunk_type"] == "instructions":
            stats["instructions_chunks"] += 1
        
        # Track unique recipes
        stats["unique_recipes"].add(chunk["recipe_id"])
        
        # Check content quality
        content = chunk.get("content", "")
        content_length = len(content)
        total_length += content_length
        
        if not content:
            stats["empty_content"] += 1
        elif content_length < 50:
            stats["short_content"] += 1
    
    # Calculate average
    if chunks:
        stats["avg_content_length"] = total_length // len(chunks)
    
    # Convert set to count
    stats["unique_recipes"] = len(stats["unique_recipes"])
    
    return stats


def save_chunks(chunks: List[Dict], output_path: str):
    """
    Save chunks to JSON file.
    
    Args:
        chunks: List of chunk dictionaries
        output_path: Path to output JSON file
    """
    logger.info(f"Saving {len(chunks)} chunks to {output_path}...")
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(chunks, f, indent=2, ensure_ascii=False)
    
    logger.info(f" Chunks saved successfully!")


def load_recipes(input_path: str) -> List[Dict]:
    """
    Load recipes from JSON file.
    
    Args:
        input_path: Path to input JSON file
    
    Returns:
        List of recipe dictionaries
    """
    logger.info(f"Loading recipes from {input_path}...")
    
    with open(input_path, 'r', encoding='utf-8') as f:
        recipes = json.load(f)
    
    logger.info(f" Loaded {len(recipes)} recipes")
    return recipes


def main():
    """
    Main chunking pipeline.
    """
    print("RECIPE DATA CHUNKING")
    
    # Configuration
    # Get the directory where this script is located
    import os
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Input file: cleaned_recipes.json should be in data_processing module
    input_file = os.path.join(script_dir, "cleaned_recipes.json")
    
    # If not found, try alternative locations
    if not os.path.exists(input_file):
        possible_paths = [
            os.path.join(script_dir, "cleaned_optimized_recipes.json"),
            os.path.join(os.path.dirname(script_dir), "data_processing", "cleaned_recipes.json"),
            "cleaned_recipes.json"
        ]
        for path in possible_paths:
            if os.path.exists(path):
                input_file = path
                break
    
    # Output file: save in data_processing module
    output_file = os.path.join(script_dir, "recipe_chunks.json")
    
    try:
        # Step 1: Load cleaned recipes
        print(f"\n Step 1: Loading cleaned recipes...")
        recipes = load_recipes(input_file)
        print(f"    Loaded {len(recipes)} recipes")
        
        # Step 2: Chunk all recipes
        print(f"\n Step 2: Chunking recipes...")
        chunks = chunk_all_recipes(recipes)
        print(f"    Created {len(chunks)} chunks")
        
        # Step 3: Validate chunks
        print(f"\n✓ Step 3: Validating chunks...")
        stats = validate_chunks(chunks)
        print(f"    Validation complete")
        
        # Step 4: Save chunks
        print(f"\n Step 4: Saving chunks...")
        save_chunks(chunks, output_file)
        print(f"    Saved to {output_file}")
        
        # Print statistics
        print("CHUNKING STATISTICS")

        print(f"\n Summary:")
        print(f"   • Total recipes: {len(recipes)}")
        print(f"   • Total chunks: {stats['total_chunks']}")
        print(f"   • Chunks per recipe: {stats['total_chunks'] // len(recipes)}")
        print(f"\n Chunk Types:")
        print(f"   • Metadata chunks: {stats['metadata_chunks']}")
        print(f"   • Instructions chunks: {stats['instructions_chunks']}")
        print(f"\n Content Quality:")
        print(f"   • Average content length: {stats['avg_content_length']} characters")
        print(f"   • Empty content: {stats['empty_content']}")
        print(f"   • Short content (<50 chars): {stats['short_content']}")
        print(f"\n Quality Check:")
        print(f"   • Unique recipes: {stats['unique_recipes']}")
        print(f"   • Expected recipes: {len(recipes)}")
        
        if stats['unique_recipes'] == len(recipes):
            print(f"   • Status:  All recipes chunked successfully!")
        else:
            print(f"   • Status:  Recipe count mismatch!")
        
        # Show sample chunks
        print("SAMPLE CHUNKS")
        if len(chunks) >= 2:
            # Show first metadata chunk
            print(f"\n Sample Metadata Chunk:")
            sample_meta = chunks[0]
            print(f"   Recipe: {sample_meta['recipe_title']}")
            print(f"   Chunk ID: {sample_meta['chunk_id']}")
            print(f"   Type: {sample_meta['chunk_type']}")
            print(f"   Prep Time: {sample_meta.get('prep_time', 'N/A')}")
            print(f"   Ingredients: {sample_meta.get('ingredients_count', 0)} items")
            print(f"   Content (first 150 chars): {sample_meta['content'][:150]}...")
            
            # Show first instructions chunk
            print(f"\n Sample Instructions Chunk:")
            sample_inst = chunks[1]
            print(f"   Recipe: {sample_inst['recipe_title']}")
            print(f"   Chunk ID: {sample_inst['chunk_id']}")
            print(f"   Type: {sample_inst['chunk_type']}")
            print(f"   Steps: {sample_inst.get('instructions_count', 0)}")
            print(f"   Content (first 150 chars): {sample_inst['content'][:150]}...")
        
        print(" CHUNKING COMPLETE!")
        print(f"\n Output file: {output_file}")
        print(f" Total chunks: {len(chunks)}")
        print(f" Ready for embedding generation!")
        
    except FileNotFoundError as e:
        logger.error(f" Error: Input file not found - {e}")
        print(f"\n Error: Could not find {input_file}")
        print(f"   Please ensure cleaned_recipes.json is in the data_processing directory")
    except json.JSONDecodeError as e:
        logger.error(f" Error: Invalid JSON format - {e}")
        print(f"\n Error: Invalid JSON format in input file")
    except Exception as e:
        logger.error(f" Error during chunking: {e}")
        print(f"\n Error: {e}")
        raise

if __name__ == "__main__":
    main()

