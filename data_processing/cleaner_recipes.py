"""
Recipe Data Cleaning Script

This script cleans the scraped recipe data by:
1. Removing unwanted text patterns (Dotdash Meredith, Food Studios, etc.)
2. Removing very short/empty instructions
3. Trimming whitespace
4. Validating data completeness

Input: scraper/data/scraped_recipes.json
Output: cleaned_recipes.json
"""

import json
import re
import os
from typing import List, Dict

def clean_text(text: str) -> str:
    """Remove extra whitespace and unwanted patterns from text."""
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    # Remove unwanted patterns
    unwanted_patterns = [
        r'Dotdash Meredith Food Studios',
        r'Dotdash Meredith',
        r'Food Studios',
        r'Advertisement',
        r'Subscribe to.*',
        r'Add to shopping list',
        r'Add all ingredients to shopping list',
        r'Add all ingredients to list',
        r'Print Recipe',
        r'Save Recipe',
        r'Rate this recipe',
    ]
    
    for pattern in unwanted_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    # Clean up any resulting extra whitespace
    text = ' '.join(text.split())
    
    return text.strip()


def clean_ingredients(ingredients: List[str]) -> List[str]:
    """Clean ingredient list."""
    cleaned = []
    
    for ing in ingredients:
        # Clean the text
        cleaned_ing = clean_text(ing)
        
        # Skip if too short or empty
        if len(cleaned_ing) < 3:
            continue
        
        # Skip if it's an unwanted phrase
        unwanted_phrases = [
            'add to list',
            'add all',
            'advertisement',
        ]
        
        if any(phrase in cleaned_ing.lower() for phrase in unwanted_phrases):
            continue
        
        cleaned.append(cleaned_ing)
    
    return cleaned


def clean_instructions(instructions: List[str]) -> List[str]:
    """Clean instruction list."""
    cleaned = []
    
    for inst in instructions:
        # Clean the text
        cleaned_inst = clean_text(inst)
        
        # Skip if too short (likely not a real instruction)
        if len(cleaned_inst) < 10:
            continue
        
        # Skip if it's just unwanted content
        if not cleaned_inst or cleaned_inst.lower() in ['', 'advertisement', 'subscribe']:
            continue
        
        cleaned.append(cleaned_inst)
    
    return cleaned


def clean_recipe(recipe: Dict) -> Dict:
    """Clean a single recipe."""
    cleaned = recipe.copy()
    
    # Clean text fields
    if cleaned.get('title'):
        cleaned['title'] = clean_text(cleaned['title'])
    
    if cleaned.get('description'):
        cleaned['description'] = clean_text(cleaned['description'])
    
    # Clean lists
    if cleaned.get('ingredients'):
        cleaned['ingredients'] = clean_ingredients(cleaned['ingredients'])
    
    if cleaned.get('instructions'):
        cleaned['instructions'] = clean_instructions(cleaned['instructions'])
    
    # Clean time fields (remove extra whitespace)
    for time_field in ['prep_time', 'cook_time', 'total_time']:
        if cleaned.get(time_field):
            cleaned[time_field] = ' '.join(cleaned[time_field].split())
    
    if cleaned.get('servings'):
        cleaned['servings'] = ' '.join(cleaned['servings'].split())
    
    return cleaned


def validate_recipe(recipe: Dict) -> bool:
    """Validate that recipe has required fields."""
    # Must have title
    if not recipe.get('title') or recipe.get('title') == 'Error' or recipe.get('title') == 'N/A':
        return False
    
    # Must have ingredients
    if not recipe.get('ingredients') or len(recipe.get('ingredients', [])) == 0:
        return False
    
    # Must have instructions
    if not recipe.get('instructions') or len(recipe.get('instructions', [])) == 0:
        return False
    
    return True


def clean_recipes_file(input_file: str, output_file: str):
    """Clean all recipes in the input file and save to output file."""
    print("="*70)
    print("RECIPE DATA CLEANING")
    print("="*70)
    
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Resolve input file path (relative to project root or script directory)
    if not os.path.isabs(input_file):
        # Try relative to script directory first, then project root
        if os.path.exists(os.path.join(script_dir, input_file)):
            input_file = os.path.join(script_dir, input_file)
        elif os.path.exists(os.path.join(script_dir, '..', input_file)):
            input_file = os.path.join(script_dir, '..', input_file)
            input_file = os.path.abspath(input_file)
    
    # Resolve output file path to script directory
    if not os.path.isabs(output_file):
        output_file = os.path.join(script_dir, output_file)
    
    # Load recipes
    print(f"\n Loading recipes from: {input_file}")
    with open(input_file, 'r', encoding='utf-8') as f:
        recipes = json.load(f)
    
    print(f"   Loaded: {len(recipes)} recipes")
    
    # Clean recipes
    print(f"\n Cleaning recipes...")
    cleaned_recipes = []
    removed_recipes = []
    
    for i, recipe in enumerate(recipes, 1):
        # Clean the recipe
        cleaned = clean_recipe(recipe)
        
        # Validate
        if validate_recipe(cleaned):
            cleaned_recipes.append(cleaned)
        else:
            removed_recipes.append({
                'title': recipe.get('title', 'N/A'),
                'reason': 'Missing required fields'
            })
        
        if i % 10 == 0:
            print(f"   Processed: {i}/{len(recipes)} recipes")
    print(f"    Cleaned: {len(cleaned_recipes)} recipes")
    print(f"    Removed: {len(removed_recipes)} recipes")
    
    # Show what was removed (if any)
    if removed_recipes:
        print(f"\n Removed recipes:")
        for r in removed_recipes:
            print(f"   - {r['title']}: {r['reason']}")
    
    # Calculate statistics
    print(f"\n CLEANING STATISTICS:")
    
    total_ingredients_before = sum(len(r.get('ingredients', [])) for r in recipes)
    total_ingredients_after = sum(len(r.get('ingredients', [])) for r in cleaned_recipes)
    
    total_instructions_before = sum(len(r.get('instructions', [])) for r in recipes)
    total_instructions_after = sum(len(r.get('instructions', [])) for r in cleaned_recipes)
    
    print(f"   Ingredients cleaned: {total_ingredients_before} → {total_ingredients_after}")
    print(f"   Instructions cleaned: {total_instructions_before} → {total_instructions_after}")
    print(f"   Items removed: {(total_ingredients_before - total_ingredients_after) + (total_instructions_before - total_instructions_after)}")
    
    # Save cleaned recipes
    print(f"\n Saving cleaned recipes to: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_recipes, f, indent=2, ensure_ascii=False)
    
    print(f"    Saved: {len(cleaned_recipes)} recipes")
    
    # Show sample
    print(f"\n SAMPLE CLEANED RECIPE:")
    sample = cleaned_recipes[0]
    print(f"   Title: {sample['title']}")
    print(f"   Ingredients: {len(sample['ingredients'])} items")
    print(f"   Instructions: {len(sample['instructions'])} steps")
    print(f"   First ingredient: {sample['ingredients'][0]}")
    print(f"   First instruction: {sample['instructions'][0][:80]}...")
    
    # Final summary
    print(f" CLEANING COMPLETE!")
    print(f"   Input: {len(recipes)} recipes")
    print(f"   Output: {len(cleaned_recipes)} cleaned recipes")
    print(f"   Ready for chunking: YES ")
    print(f"\n   Next step: Run chunking script on {output_file}")


if __name__ == "__main__":
    # Clean the recipes
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    
    # Input file: from scraper module
    input_file = os.path.join(project_root, "scraper", "scraped_optimized_recipes.json")
    
    # Output file: save in data_processing module
    output_file = os.path.join(script_dir, "cleaned_recipes.json")
    
    clean_recipes_file(input_file, output_file)

