"""
This scraper:
- Extracts recipe URLs from gallery pages (not category pages)
- Scrapes individual recipe details
- Saves to JSON format
- Includes comprehensive error handling and logging
"""

import requests# Makes HTTP requests to fetch web pages
from bs4 import BeautifulSoup # Parses HTML content, makes it easy to extract data,Converts HTML into a searchable structure
import time # For adding delays between requests
import json  # To save scraped data in JSON format, useful for structured data storage
from datetime import datetime
from typing import List, Dict# Makes code clearer (shows what types of data functions expect)
import logging
import os

# Get the directory where this script is located
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(SCRIPT_DIR, 'scraper.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Headers are metadata sent with each HTTP request. They tell the website who's making the request.
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", #Identifies the browser/client, Websites block requests without proper User-Agent
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8", #Tells server we accept HTML, XML, images, etc.
    "Accept-Language": "en-US,en;q=0.5",#Preferred language Requests English content
    "Accept-Encoding": "gzip, deflate, br",#Allows server to send compressed data (faster)
    "Connection": "keep-alive",#Reuse connection,Keep connection open for multiple requests
    "Upgrade-Insecure-Requests": "1"#Tell server we prefer secure connections
}


def get_recipe_urls_from_gallery(gallery_url: str, max_recipes: int = 25) -> List[str]:
    """
    Extract recipe URLs from an Allrecipes gallery page.
    Gallery pages list multiple recipes in one page - perfect for scraping!
    
    Args:
        gallery_url: URL of an Allrecipes gallery page (e.g., roundup articles)
        max_recipes: Maximum number of recipe URLs to extract
    
    Returns:
        List of recipe URLs found on the gallery page
    
    Example:
        urls = get_recipe_urls_from_gallery(
            'https://www.allrecipes.com/25-crowd-pleasing-appetizers-11844264',
            max_recipes=25
        )
    """
    logger.info(f"Extracting recipe URLs from gallery: {gallery_url}")
    
    try:
        response = requests.get(gallery_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        recipe_urls = []  #Create empty list to store recipe URLs
        
        # Find all links containing '/recipe/'
        all_links = soup.find_all('a', href=True) # Get all links with URLs
        for link in all_links:
            href = link.get('href', '') #Extract URL from link
            if '/recipe/' in href and 'allrecipes.com' in href:
                # Clean up URL (remove query parameters)
                clean_url = href.split('?')[0].split('#')[0]
                if clean_url not in recipe_urls:# Check if URL is already in our list (avoid duplicates)
                    recipe_urls.append(clean_url)#Add URL to list
                    if len(recipe_urls) >= max_recipes:
                        break
        
        logger.info(f"Found {len(recipe_urls)} recipe URLs from gallery page")
        return recipe_urls[:max_recipes]
        
    except requests.RequestException as e:
        logger.error(f"Error fetching gallery page: {e}")
        return []
    except Exception as e:
        logger.error(f"Error parsing gallery page: {e}")
        return []

#Scrape **detailed information** from a single recipe page.
def scrape_recipe(recipe_url: str) -> Dict:
    """
    Scrape detailed information from a single recipe page.
    
    Args:
        recipe_url: URL of the recipe page
    
    Returns:
        Dictionary containing recipe data with the following fields:
        - url, title, description
        - prep_time, cook_time, total_time, servings
        - ingredients (list with quantities)
        - instructions (list of steps)
        - scraped_at (timestamp)
    """
    logger.info(f"Scraping recipe: {recipe_url}")
    
    try:
        response = requests.get(recipe_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract title
        title = "N/A"
        title_selectors = [
            'h1.headline.heading-content', #Most common format on Allrecipes
            'h1[data-testid="recipe-title"]', #Alternative format (with data attribute)
            'h1.recipe-title', #Older format
            'h1' # Fallback - any h1 tag
        ]
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = title_elem.get_text(strip=True)
                break
        
        # Extract times (prep, cook, total)
        prep_time = ""
        cook_time = ""
        total_time = ""
        
        # Method 1: Look for text patterns like "Prep Time:\n15 mins"
        # The HTML structure shows labels and values are in separate text nodes
        all_text = soup.get_text('\n') # Use newline as separator
        lines = [line.strip() for line in all_text.split('\n') if line.strip()]
        
        for i, line in enumerate(lines):
            line_lower = line.lower()# Convert to lowercase for comparison
            
            # Look for "Prep Time:" and get the next line
            if line_lower == 'prep time:' and i + 1 < len(lines):
                prep_time = lines[i + 1]
            elif 'prep time:' in line_lower:
                # Handle "Prep Time: 15 mins" on same line
                prep_time = line.split(':', 1)[-1].strip()
            
            # Look for "Cook Time:" 
            if line_lower == 'cook time:' and i + 1 < len(lines):
                cook_time = lines[i + 1]
            elif 'cook time:' in line_lower and not cook_time:
                cook_time = line.split(':', 1)[-1].strip()
            
            # Look for "Total Time:"
            if line_lower == 'total time:' and i + 1 < len(lines):
                total_time = lines[i + 1]
            elif 'total time:' in line_lower and not total_time:
                total_time = line.split(':', 1)[-1].strip()
        
        # Method 2: Try specific selectors for recipe details (fallback)
        if not prep_time or not cook_time or not total_time:
            time_selectors = [
                    'div.mntl-recipe-details__item', #Allrecipes standard format
                    'div.recipe-meta-item',  #Alternative format
                    'div[class*="recipe-details"]', #Any div with "recipe-details" in class
                    'div[class*="time"]' #Any div with "time" in class
                ]
            for selector in time_selectors: #Try each selector
                meta_items = soup.select(selector) #Find all elements matching selector
                for item in meta_items:
                    full_text = item.get_text(' ', strip=True)#Extract text with space separator- `get_text(' ', strip=True)`: Join multiple text nodes with space
                    text_lower = full_text.lower()
                   # Extract time values
                    if not prep_time and 'prep time' in text_lower:
                        parts = full_text.split('Prep Time:', 1)# Try to extract just the time value
                        if len(parts) > 1:
                            prep_time = parts[1].strip()
                        else:
                            parts = full_text.split('prep time:', 1)
                            if len(parts) > 1:
                                prep_time = parts[1].strip()
                    
                    if not cook_time and 'cook time' in text_lower:
                        parts = full_text.split('Cook Time:', 1)
                        if len(parts) > 1:
                            cook_time = parts[1].strip()
                        else:
                            parts = full_text.split('cook time:', 1)
                            if len(parts) > 1:
                                cook_time = parts[1].strip()
                    
                    if not total_time and 'total time' in text_lower:
                        parts = full_text.split('Total Time:', 1)
                        if len(parts) > 1:
                            total_time = parts[1].strip()
                        else:
                            parts = full_text.split('total time:', 1)
                            if len(parts) > 1:
                                total_time = parts[1].strip()
        
        # Extract servings (using same pattern as times)
        servings = ""
        # Look for "Servings:" in the text
        for i, line in enumerate(lines):
            line_lower = line.lower()
            
            if line_lower == 'servings:' and i + 1 < len(lines):
                servings = lines[i + 1]
                break
            elif 'servings:' in line_lower:
                servings = line.split(':', 1)[-1].strip()
                if servings:
                    break
        
        # Fallback method for servings
        if not servings:
            servings_selectors = [
                'div.mntl-recipe-details__item',
                'span.recipe-meta-item-body',
                'div.recipe-meta-item'
            ]
            for selector in servings_selectors:
                items = soup.select(selector)
                for item in items:
                    text = item.get_text(strip=True).lower()
                    if 'servings' in text or 'yield' in text:
                        full_text = item.get_text(strip=True)
                        if ':' in full_text:
                            servings = full_text.split(':', 1)[-1].strip()
                        else:
                            servings = full_text
                        if servings:
                            break
                if servings:
                    break
        
        # Extract ingredients (with quantities and measurements)
        ingredients = []
        
        # Method 1: Get full ingredient list items (includes quantity + name)
        ingredient_selectors = [
            'li.mntl-structured-ingredients__list-item',  # Full ingredient item with quantity
            'li[class*="ingredient"]',  # Generic ingredient list items
            'ul.mntl-structured-ingredients__list li',  # Structured ingredient list
            'li.ingredients-item',  # Fallback to old selector
        ]
        
        for selector in ingredient_selectors:
            ingredient_elements = soup.select(selector)
            if ingredient_elements:
                for elem in ingredient_elements:
                    # Get the full text of the list item (includes quantity + measurement + name)
                    ingredient_text = elem.get_text(' ', strip=True)
                    # Clean up any extra whitespace
                    ingredient_text = ' '.join(ingredient_text.split())
                    if ingredient_text and ingredient_text not in ingredients:
                        # Filter out non-ingredient text like "Add all ingredients to list"
                        if len(ingredient_text) > 3 and not ingredient_text.lower().startswith('add'):
                            ingredients.append(ingredient_text)
                if ingredients:
                    break
        
        # Fallback: If no ingredients found, try getting just ingredient names
        if not ingredients:
            name_selectors = ['span.ingredients-item-name', 'span[data-ingredient-name="true"]']
            for selector in name_selectors:
                ingredient_elements = soup.select(selector)
                if ingredient_elements:
                    for elem in ingredient_elements:
                        ingredient_text = elem.get_text(strip=True)
                        if ingredient_text and ingredient_text not in ingredients:
                            ingredients.append(ingredient_text)
                    if ingredients:
                        break
        
        # Extract instructions
        instructions = []
        instruction_selectors = [
            'li.subcontainer.instructions-section-item div.section-body',
            'li.instructions-section-item p',
            'div.paragraph p',
            'ol.recipe-instructions li',
            'div.recipe-instructions p',
            'li[class*="instruction"] p',
            'div[class*="instruction"] p',
            'ol li p',
            'ul.instructions li',
            'div.instructions li'
        ]
        
        for selector in instruction_selectors:
            instruction_elements = soup.select(selector)
            if instruction_elements:
                for elem in instruction_elements:
                    instruction_text = elem.get_text(strip=True)
                    # Filter out very short or empty instructions
                    if instruction_text and len(instruction_text) > 10 and instruction_text not in instructions:
                        instructions.append(instruction_text)
                if instructions:
                    break
        
        # Fallback: try to find any ordered list that might contain instructions
        if not instructions:
            ol_elements = soup.find_all('ol')
            for ol in ol_elements:
                li_elements = ol.find_all('li')
                if len(li_elements) >= 2:  # Likely instructions if it has multiple items
                    for li in li_elements:
                        text = li.get_text(strip=True)
                        if text and len(text) > 10:
                            instructions.append(text)
                    if instructions:
                        break
        
        # Extract description if available
        description = ""
        desc_selectors = [
            'div.recipe-summary',
            'p.recipe-summary',
            'div[data-testid="recipe-summary"]'
        ]
        for selector in desc_selectors:
            desc_elem = soup.select_one(selector)
            if desc_elem:
                description = desc_elem.get_text(strip=True)
                break
        
        # Build recipe data dictionary
        recipe_data = {
            "url": recipe_url,
            "title": title,
            "description": description,
            "prep_time": prep_time,
            "cook_time": cook_time,
            "total_time": total_time,
            "servings": servings,
            "ingredients": ingredients,
            "instructions": instructions,
            "scraped_at": datetime.now().isoformat()
        }
        
        logger.info(f"Successfully scraped: {title}")
        return recipe_data
        
    except requests.RequestException as e:
        logger.error(f"Error fetching recipe page {recipe_url}: {e}")
        return {
            "url": recipe_url,
            "title": "Error",
            "description": "",
            "prep_time": "",
            "cook_time": "",
            "total_time": "",
            "servings": "",
            "ingredients": [],
            "instructions": [],
            "error": str(e),
            "scraped_at": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error parsing recipe page {recipe_url}: {e}")
        return {
            "url": recipe_url,
            "title": "Error",
            "description": "",
            "prep_time": "",
            "cook_time": "",
            "total_time": "",
            "servings": "",
            "ingredients": [],
            "instructions": [],
            "error": str(e),
            "scraped_at": datetime.now().isoformat()
        }


def save_recipes_to_json(recipes: List[Dict], filename: str = "scraped_optimised_recipes.json"):
    """
    Save scraped recipes to a JSON file.
    
    Args:
        recipes: List of recipe dictionaries
        filename: Output filename (default: scraped_recipes.json)
    """
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    filepath = os.path.join(script_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(recipes, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(recipes)} recipes to {filepath}")


if __name__ == "__main__":
    print("ALLRECIPES SCRAPER - OPTIMIZED VERSION")
    
    # Define gallery URLs to scrape
    gallery_options = {
        "1": {
            "name": "25 Fall Chicken Recipes",
            "url": "https://www.allrecipes.com/fall-chicken-recipes-11822862"
        },
        "2": {
            "name": "25 Chicken and Cream Cheese Recipes",
            "url": "https://www.allrecipes.com/chicken-and-cream-cheese-recipes-11698236"
        },
        "3": {
            "name": "Indian Instant Pot Recipes",
            "url": "https://www.allrecipes.com/gallery/indian-instant-pot-recipes/"
        },
        "4": {
            "name": "Instant Pot Chicken",
            "url": "https://www.allrecipes.com/gallery/instant-pot-chicken/"
        },
        "5": {
            "name": "Best Asian Recipes for the Instant Pot",
            "url": "https://www.allrecipes.com/gallery/best-asian-recipes-for-the-instant-pot/"
        },
        "6": {
            "name": "Instant Pot Comfort Food",
            "url": "https://www.allrecipes.com/gallery/instant-pot-comfort-food/"
        },
        "7": {
            "name": "Indian Main Dishes",
            "url": "https://www.allrecipes.com/recipes/17136/world-cuisine/asian/indian/main-dishes/"
        }
    }

    
    
    # Extract recipe URLs from BOTH galleries
    print("\nExtracting recipe URLs from gallery pages...")
    recipe_urls = []
    
    for key, gallery in gallery_options.items():
        print(f"\nGallery {key}: {gallery['name']}")
        print(f"  Source: {gallery['url']}")
        urls = get_recipe_urls_from_gallery(gallery['url'], max_recipes=25)
        recipe_urls.extend(urls)
        print(f"  Found: {len(urls)} recipes")
    
    print(f"\nTotal recipes from both galleries: {len(recipe_urls)}")
    
    # Remove duplicates while maintaining order
    seen = set()
    unique_urls = []
    for url in recipe_urls:
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)
    
    print(f"Found {len(unique_urls)} unique recipe URLs")
    print(f"Starting to scrape recipes...\n")
    
    # Scrape each recipe
    all_recipes = []
    scraped_urls = set()  # Track successfully scraped URLs to avoid duplicates
    
    for i, recipe_url in enumerate(unique_urls, start=1):
        logger.info(f"Scraping recipe {i}/{len(unique_urls)}: {recipe_url}")
        recipe_data = scrape_recipe(recipe_url)
        
        # Only add if this recipe was successfully scraped and not a duplicate
        if recipe_data.get('title') != 'Error' and recipe_url not in scraped_urls:
            all_recipes.append(recipe_data)
            scraped_urls.add(recipe_url)
        
        # Progress indicator
        if i % 5 == 0:
            print(f"Progress: {i}/{len(unique_urls)} URLs processed, {len(all_recipes)} successful...")
        
        # Be respectful - add delay between requests
        if i < len(unique_urls):
            time.sleep(1.0)
    
    # Save to JSON
    if all_recipes:
        save_recipes_to_json(all_recipes, "scraped_optimized_recipes.json")
        
        # Print summary
        print(f" SCRAPING COMPLETE!")
        print(f"Total recipes scraped successfully: {len(all_recipes)}")
        print(f"Saved to: scraped_recipes.json")
        
        # Count successful recipes
        successful = sum(1 for r in all_recipes 
                        if r.get('ingredients') 
                        and len(r.get('ingredients', [])) > 0 
                        and r.get('instructions') 
                        and len(r.get('instructions', [])) > 0)
        print(f"Recipes with complete data: {successful}/{len(all_recipes)}")
        
        if len(all_recipes) >= 40:
            print(f"\n SUCCESS: {len(all_recipes)} recipes scraped!")
        
        else:
            print(f"\n Warning: Only {len(all_recipes)} recipes scraped (target: 50)")
        
        print(f"\nSample recipe:")
        sample = all_recipes[0]
        print(f"  Title: {sample.get('title', 'N/A')}")
        print(f"  Prep Time: {sample.get('prep_time', 'N/A')}")
        print(f"  Cook Time: {sample.get('cook_time', 'N/A')}")
        print(f"  Total Time: {sample.get('total_time', 'N/A')}")
        print(f"  Ingredients: {len(sample.get('ingredients', []))} items")
        print(f"  Instructions: {len(sample.get('instructions', []))} steps")
        
    else:
        print("No recipes were scraped. Please check the logs for errors.")

