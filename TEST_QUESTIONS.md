# ChefBot Test Questions
## Based on Actual Recipe Data in Database

This document contains test questions generated from the actual recipes in `recipe_chunks.json` to verify the system is working correctly.

---

## Category 1: Recipe Discovery (Should Return Multiple Recipes)

### Test 1.1: Ingredient-Based Discovery
**Question:** "What recipes can I make with chicken and potatoes?"

**Expected Behavior:** List multiple recipes
**Expected Recipes:** 
- Chicken and Brussels Sprouts with Bacon and Potatoes
- Korean Spicy Chicken and Potato (Tak Toritang)
- Chicken Murphy
- Skillet Chicken Thighs with Carrots and Potatoes
- Smothered Chicken with Spinach, Potatoes, and Mushrooms

**Response Type:** ✅ Full recipe list with brief descriptions

---

### Test 1.2: Cuisine-Based Discovery
**Question:** "Show me Moroccan chicken recipes"

**Expected Behavior:** List Moroccan recipes
**Expected Recipes:**
- Moroccan Chicken Thigh Sheet Pan Dinner
- Moroccan Chicken Tagine with Caramelized Pears

**Response Type:** ✅ Full recipe list with brief descriptions

---

### Test 1.3: Ingredient Combination
**Question:** "What recipes use Brussels sprouts and bacon?"

**Expected Behavior:** List recipes with both ingredients
**Expected Recipes:**
- Chicken and Brussels Sprouts with Bacon and Potatoes
- Maple-Roasted Chicken Thighs (has Brussels sprouts, may have bacon)

**Response Type:** ✅ Full recipe list with brief descriptions

---

## Category 2: Full Recipe Requests (Should Return Complete Recipe)

### Test 2.1: Standard Recipe Request
**Question:** "How do I make Marry Me Chicken?"

**Expected Behavior:** Complete recipe with all details
**Expected Content:**
- Recipe name: Marry Me Chicken
- Ingredients: 14 ingredients (chicken, butter, garlic, oregano, thyme, etc.)
- Instructions: 11 steps
- Prep: 15 mins, Cook: 20 mins, Total: 35 mins, Servings: 6

**Response Type:** ✅ FULL RECIPE (500+ words)

---

### Test 2.2: Complex Recipe
**Question:** "How to prepare Chicken Murphy?"

**Expected Behavior:** Complete recipe with all details
**Expected Content:**
- Recipe name: Chicken Murphy
- Ingredients: 17 ingredients (sausage, chicken, mushrooms, peppers, potatoes, etc.)
- Instructions: 9 steps
- Prep: 20 mins, Cook: 30 mins, Total: 50 mins, Servings: 8

**Response Type:** ✅ FULL RECIPE (500+ words)

---

## Category 3: Timing Questions (Should Return CONCISE Answer)

### Test 3.1: Specific Timing - Browning
**Question:** "How long should I brown the chicken in One-Pot Crispy Chicken and Rice?"

**Expected Answer (CONCISE):**
"Place chicken skin-side down and cook undisturbed until golden crisp, about 5 minutes. Flip and cook for 3 minutes more."

**Response Type:** ❗ CONCISE (1-3 sentences, ~30-50 words)

---

### Test 3.2: Specific Timing - Sautéing
**Question:** "How long do I sauté the garlic in Marry Me Chicken?"

**Expected Answer (CONCISE):**
"Sauté the garlic with oregano and thyme until fragrant, about 30 seconds."

**Response Type:** ❗ CONCISE (1-2 sentences, ~20-30 words)

---

### Test 3.3: Specific Timing - Cooking Meat
**Question:** "How long should I cook the chicken in Marry Me Chicken?"

**Expected Answer (CONCISE):**
"Cook chicken until golden brown, 3 to 4 minutes per side, then bake for about 15 minutes until no longer pink in the center."

**Response Type:** ❗ CONCISE (1-2 sentences, ~30-40 words)

---

### Test 3.4: Total Time Query
**Question:** "What is the total time for Hearty Chicken and Rice Soup?"

**Expected Answer (CONCISE):**
"The total time is 35 mins."

**Response Type:** ❗ CONCISE (1 sentence, ~10 words)

---

### Test 3.5: Prep Time Query
**Question:** "How much prep time does Chicken Murphy need?"

**Expected Answer (CONCISE):**
"The prep time is 20 mins."

**Response Type:** ❗ CONCISE (1 sentence, ~10 words)

---

## Category 4: Ingredient Questions (Should Return CONCISE Answer)

### Test 4.1: Quantity Question
**Question:** "How much garlic do I need for Chicken Murphy?"

**Expected Answer (CONCISE):**
"You need 3 cloves of garlic, minced."

**Response Type:** ❗ CONCISE (1 sentence, ~10 words)

---

### Test 4.2: Ingredient List Question
**Question:** "What vegetables are in Chicken Murphy?"

**Expected Answer (CONCISE):**
"Chicken Murphy contains mushrooms, onion, red bell pepper, green bell pepper, potatoes, and Peppadew peppers."

**Response Type:** ❗ CONCISE (1-2 sentences, ~20-30 words)

---

### Test 4.3: Specific Ingredient
**Question:** "Does Marry Me Chicken use bacon?"

**Expected Answer (CONCISE):**
"Yes, Marry Me Chicken uses 1/2 pound of bacon."

**Response Type:** ❗ CONCISE (1 sentence, ~10 words)

---

## Category 5: Substitution Questions (Should Return CONCISE Answer)

### Test 5.1: Oil Substitution
**Question:** "Can I use vegetable oil instead of olive oil in One-Pot Crispy Chicken and Rice?"

**Expected Answer (CONCISE):**
"Yes, you can substitute vegetable oil for olive oil in a 1:1 ratio. Both have similar smoke points and will work well for browning chicken."

**Response Type:** ❗ CONCISE (1-3 sentences, ~30-40 words)

---

### Test 5.2: Protein Substitution
**Question:** "Can I substitute chicken breasts for thighs in Maple-Roasted Chicken Thighs?"

**Expected Answer (CONCISE):**
"Yes, you can use chicken breasts instead of thighs. Adjust cooking time as breasts cook faster and may dry out if overcooked. Check for 165°F internal temperature."

**Response Type:** ❗ CONCISE (1-3 sentences, ~30-40 words)

---

### Test 5.3: Ingredient Substitution
**Question:** "Can I use honey instead of maple syrup in Maple-Roasted Chicken Thighs?"

**Expected Answer (CONCISE):**
"Yes, you can substitute honey for maple syrup in a 1:1 ratio. The flavor will be slightly different but equally delicious."

**Response Type:** ❗ CONCISE (1-3 sentences, ~25-35 words)

---

## Category 6: Technique/Explanation Questions (Should Return CONCISE Answer)

### Test 6.1: Cooking Technique
**Question:** "What does it mean to butterfly chicken in Marry Me Chicken?"

**Expected Answer (CONCISE):**
"Butterflying means slicing the chicken breast horizontally through the middle without cutting all the way through, then opening it like a book to create an even thickness."

**Response Type:** ❗ CONCISE (1-2 sentences, ~30-40 words)

---

### Test 6.2: Cooking Method
**Question:** "What is a tagine in Moroccan Chicken Tagine?"

**Expected Answer (CONCISE):**
"A tagine is a North African slow-cooking method using a cone-shaped earthenware pot that creates steam to tenderize meat and blend flavors."

**Response Type:** ❗ CONCISE (1-2 sentences, ~25-35 words)

---

### Test 6.3: Food Preparation
**Question:** "What does dredge mean in Chicken Murphy?"

**Expected Answer (CONCISE):**
"Dredging means coating the chicken pieces in flour by placing them in a shallow plate of flour and turning to coat all sides."

**Response Type:** ❗ CONCISE (1-2 sentences, ~25-30 words)

---

## Category 7: Temperature Questions (Should Return CONCISE Answer)

### Test 7.1: Oven Temperature
**Question:** "What temperature should I set my oven for Chicken and Brussels Sprouts?"

**Expected Answer (CONCISE):**
"Preheat the oven to 400 degrees F (200 degrees C)."

**Response Type:** ❗ CONCISE (1 sentence, ~10 words)

---

### Test 7.2: Internal Temperature
**Question:** "What internal temperature should the chicken reach in Marry Me Chicken?"

**Expected Answer (CONCISE):**
"The chicken should reach an internal temperature of 165 degrees F (74 degrees C)."

**Response Type:** ❗ CONCISE (1 sentence, ~15 words)

---

## Category 8: Serving Questions (Should Return CONCISE Answer)

### Test 8.1: Serving Size
**Question:** "How many servings does Chicken Murphy make?"

**Expected Answer (CONCISE):**
"Chicken Murphy makes 8 servings."

**Response Type:** ❗ CONCISE (1 sentence, ~8 words)

---

### Test 8.2: Pairing/Side Dish
**Question:** "What can I serve with Marry Me Chicken?"

**Expected Answer (CONCISE):**
"Marry Me Chicken is traditionally served over angel hair pasta, as specified in the recipe."

**Response Type:** ❗ CONCISE (1-2 sentences, ~15-20 words)

---

### Test 8.3: Pairing Question
**Question:** "What sides go well with Moroccan Chicken Tagine?"

**Expected Answer (CONCISE):**
"Moroccan Chicken Tagine pairs well with couscous, rice, or crusty bread to soak up the flavorful sauce."

**Response Type:** ❗ CONCISE (1-2 sentences, ~20-25 words)

---

## Category 9: Technique/Advice Questions (Should Return CONCISE Answer)

### Test 9.1: Prevention Question
**Question:** "How do I prevent the chicken from sticking in One-Pot Crispy Chicken?"

**Expected Answer (CONCISE):**
"Heat the oil properly before adding chicken, cook undisturbed until golden and easily released from the bottom (about 5 minutes), and avoid moving it too early."

**Response Type:** ❗ CONCISE (1-2 sentences, ~30-35 words)

---

### Test 9.2: Technique Advice
**Question:** "How do I keep Brussels sprouts from getting mushy?"

**Expected Answer (CONCISE):**
"Don't overcook Brussels sprouts. Roast at high heat (400-425°F) until tender and slightly caramelized, about 15-20 minutes."

**Response Type:** ❗ CONCISE (1-2 sentences, ~25-30 words)

---

### Test 9.3: Food Safety
**Question:** "How do I know when the chicken is done in Chicken Murphy?"

**Expected Answer (CONCISE):**
"The chicken is done when it's no longer pink in the center and reaches an internal temperature of 165°F (74°C)."

**Response Type:** ❗ CONCISE (1-2 sentences, ~25-30 words)

---

## Category 10: Follow-Up Questions (Should Return CONCISE Answer)

### Test 10.1: Follow-Up After Recipe
**First ask:** "How to make One-Pot Crispy Chicken and Rice?"
**Then ask:** "Do I need to cover the pot while baking?"

**Expected Answer (CONCISE):**
"No, bake uncovered for 45 to 55 minutes until the liquid is absorbed and chicken is cooked through."

**Response Type:** ❗ CONCISE (1-2 sentences, ~20-25 words)

---

### Test 10.2: Follow-Up About Ingredient
**First ask:** "How to make Marry Me Chicken?"
**Then ask:** "Can I skip the bacon?"

**Expected Answer (CONCISE):**
"Yes, you can skip the bacon, but it adds a smoky, savory flavor to the sauce. The dish will still be delicious without it."

**Response Type:** ❗ CONCISE (1-2 sentences, ~25-30 words)

---

### Test 10.3: Follow-Up About Timing
**First ask:** "How to make Chicken Murphy?"
**Then ask:** "How long do I cook the sausage?"

**Expected Answer (CONCISE):**
"Cook the sausage over medium heat until browned, 6 to 8 minutes."

**Response Type:** ❗ CONCISE (1 sentence, ~15 words)

---

## Summary of Expected Response Types

| Category | Response Type | Word Count | Example |
|----------|---------------|------------|---------|
| Recipe Discovery | Full list | 100-200 | Multiple recipe names with descriptions |
| Full Recipe Requests | Complete recipe | 500+ | All ingredients, all steps, times |
| Timing Questions | CONCISE | 10-50 | "About 5 minutes" or brief timing info |
| Ingredient Questions | CONCISE | 10-30 | Quantity and ingredient name |
| Substitution Questions | CONCISE | 25-40 | Yes/No + brief explanation |
| Technique/Explanation | CONCISE | 25-40 | Definition or explanation |
| Temperature Questions | CONCISE | 10-20 | Temperature value |
| Serving Questions | CONCISE | 8-25 | Number or brief description |
| Technique/Advice | CONCISE | 25-35 | How-to guidance |
| Follow-Up Questions | CONCISE | 15-30 | Direct answer from context |

---

## Testing Checklist

Use this checklist to verify the system:

- [ ] Recipe discovery returns multiple recipes (not full recipes)
- [ ] Full recipe requests return complete recipes (500+ words)
- [ ] Timing questions return concise answers (1-3 sentences)
- [ ] Ingredient questions return concise answers (1-2 sentences)
- [ ] Substitution questions return concise answers (1-3 sentences)
- [ ] Technique questions return concise explanations (1-2 sentences)
- [ ] Temperature questions return concise values (1 sentence)
- [ ] Serving questions return concise info (1-2 sentences)
- [ ] Follow-up questions use context from previous answer
- [ ] No full recipes in concise answer categories

---

## How to Test

1. **Start backend:**
   ```bash
   cd /home/nineleaps/Documents/chefbot_Langchain
   python backend_langchain/api.py
   ```

2. **Start frontend:**
   ```bash
   streamlit run frontend/app.py
   ```

3. **Navigate to:** http://localhost:8501

4. **Test systematically:**
   - Pick 2-3 questions from each category
   - Verify response type matches expected
   - Check word count (rough estimate)
   - Ensure concise answers don't include full recipes

5. **Record results:**
   - ✅ Working correctly
   - ❌ Returning full recipe when should be concise
   - ⚠️ Partially correct but needs improvement

---

## Critical Test Cases (Priority Testing)

If time is limited, test these 10 critical cases first:

1. ✅ **"What recipes can I make with chicken and potatoes?"** → Should list multiple recipes
2. ✅ **"How to make Chicken Murphy?"** → Should return full recipe
3. ❗ **"How long should I brown the chicken in One-Pot Crispy Chicken?"** → Should be concise
4. ❗ **"Can I use vegetable oil instead of olive oil?"** → Should be concise substitution answer
5. ❗ **"What does butterfly chicken mean?"** → Should be concise explanation
6. ❗ **"What temperature for Chicken and Brussels Sprouts?"** → Should be concise temperature
7. ❗ **"How many servings does Chicken Murphy make?"** → Should be concise number
8. ❗ **"What can I serve with Marry Me Chicken?"** → Should be concise pairing suggestion
9. ❗ **"How do I prevent chicken from sticking?"** → Should be concise technique advice
10. ❗ **Follow-up: Ask for full recipe, then "Do I need to cover the pot?"** → Should be concise yes/no

---

**Expected Success Rate: 100% after fixes**
- Recipe discovery: 100% (already working)
- Full recipes: 100% (already working)
- **Concise answers: 100% (fixed with latest changes)**

