# ============================================================
# BUILD PRODUCT CATALOG FROM BEAUTY API DATASET
# ============================================================

import pandas as pd
import numpy as np
import os
import random
import re

print("=" * 60)
print(" BUILDING PRODUCT CATALOG FROM BEAUTY API")
print("=" * 60)

# --- Load Dataset ---
DATA_PATH = '/home/winni/Desktop/PROJECT FINAL/app/beautyproducts/beauty_data.csv'
df = pd.read_csv(DATA_PATH)
print(f"Loaded {len(df)} products")

# --- Show sample IDs ---
print(f"\n Sample product IDs: {df['id'].head(10).tolist()}")

# --- Check Images Folder ---
IMAGES_PATH = '/home/winni/Desktop/PROJECT FINAL/app/beautyproducts/images/'
image_files = set(os.listdir(IMAGES_PATH)) if os.path.exists(IMAGES_PATH) else set()
print(f"\n Found {len(image_files)} images in images/ folder")

# Create set of image IDs
image_ids = set()
for f in image_files:
    if f.endswith('.jpeg') or f.endswith('.jpg'):
        img_id = f.replace('.jpeg', '').replace('.jpg', '')
        if img_id.isdigit():
            image_ids.add(int(img_id))

print(f"   Found {len(image_ids)} unique image IDs")
if len(image_ids) > 0:
    print(f"   Sample image IDs: {sorted(list(image_ids))[:10]}")

# --- Filter for Skincare Products ---
print("\n Filtering for skincare products...")

skincare_keywords = [
    'skincare', 'face', 'moisturizer', 'cleanser', 'serum', 'toner',
    'sunscreen', 'mask', 'exfoliator', 'eye cream', 'retinol',
    'vitamin c', 'hyaluronic', 'niacinamide', 'acne', 'pigmentation',
    'cream', 'lotion', 'oil', 'balm', 'gel', 'wash', 'peel'
]

if 'category' in df.columns:
    skincare = df[df['category'].str.lower().str.contains('skincare', na=False)]
    print(f"   Filtered by category: {len(skincare)} products")
    
    if len(skincare) < 50:
        skincare = df[
            df['name'].str.lower().str.contains('|'.join(skincare_keywords), na=False)
        ]
        print(f"   Fallback filter by name: {len(skincare)} products")
else:
    skincare = df[
        df['name'].str.lower().str.contains('|'.join(skincare_keywords), na=False)
    ]
    print(f"   Filtered by product name: {len(skincare)} products")

if len(skincare) == 0:
    print("No skincare products found! Using all products.")
    skincare = df

# --- Parse Ingredients ---
print("\n Parsing ingredients...")

def parse_ingredients(row):
    if 'ingredients_simple' in row and pd.notna(row['ingredients_simple']):
        return str(row['ingredients_simple']).split('|')
    return []

skincare['ingredients_list'] = skincare.apply(parse_ingredients, axis=1)

# --- Assign Skin Type ---
print(" Assigning skin types...")

def infer_skin_type(ingredients):
    if not ingredients:
        return 'All'
    
    ingredients_lower = ' '.join([str(i).lower() for i in ingredients])
    
    # Expanded acne ingredients
    acne_ingredients = [
        'salicylic acid', 'benzoyl peroxide', 'sulfur', 'tea tree', 
        'retinol', 'adapalene', 'glycolic acid', 'lactic acid',
        'niacinamide', 'zinc', 'witch hazel', 'clay', 'kaolin',
        'charcoal', 'resorcinol', 'azelaic acid', 'mandelic acid',
        'centella', 'madecassoside', 'cica', 'pimple', 'breakout',
        'acne', 'blemish'
    ]
    if any(kw in ingredients_lower for kw in acne_ingredients):
        return 'Acne-prone'
    
    oil_control = ['salicylic acid', 'niacinamide', 'zinc', 'witch hazel', 'glycolic acid']
    if any(kw in ingredients_lower for kw in oil_control):
        return 'Oily'
    
    moisturizing = ['hyaluronic acid', 'glycerin', 'ceramides', 'squalane', 
                    'shea butter', 'coconut oil', 'jojoba oil']
    if any(kw in ingredients_lower for kw in moisturizing):
        return 'Dry'
    
    return 'All'

def infer_condition(ingredients):
    if not ingredients:
        return 'General'
    
    ingredients_lower = ' '.join([str(i).lower() for i in ingredients])
    
    if 'salicylic acid' in ingredients_lower or 'benzoyl peroxide' in ingredients_lower:
        return 'Acne'
    elif 'vitamin c' in ingredients_lower or 'ascorbic acid' in ingredients_lower:
        return 'Pigmentation'
    elif 'retinol' in ingredients_lower or 'retinoid' in ingredients_lower:
        return 'Wrinkles'
    elif 'hyaluronic acid' in ingredients_lower or 'glycerin' in ingredients_lower:
        return 'Dryness'
    elif 'niacinamide' in ingredients_lower:
        return 'Redness'
    else:
        return 'General'

skincare['skin_type'] = skincare['ingredients_list'].apply(infer_skin_type)
skincare['condition_treated'] = skincare['ingredients_list'].apply(infer_condition)

print(f" Skin Type Distribution:")
print(skincare['skin_type'].value_counts())
print(f"\n Condition Distribution:")
print(skincare['condition_treated'].value_counts())

# --- Match Images ---
print("\n Matching products with images...")

def get_image_name(product_id):
    """Get image filename for this product."""
    if product_id in image_ids:
        return f"{product_id}.jpeg"
    return None

skincare['image_name'] = skincare['id'].apply(get_image_name)
skincare['has_image'] = skincare['image_name'].notna()

print(f"   Products with images: {skincare['has_image'].sum()}/{len(skincare)}")

# --- Assign Prices ---
print("\n Assigning Tanzanian prices...")

brand_prices = {
    'neutrogena': (15000, 35000),
    'nivea': (8000, 25000),
    'garnier': (10000, 30000),
    'himalaya': (5000, 18000),
    'the ordinary': (10000, 35000),
    'simple': (8000, 20000),
    'cerave': (20000, 45000),
    'cetaphil': (20000, 40000),
    'clearasil': (8000, 18000),
    'loreal': (15000, 35000),
    'ponds': (10000, 25000),
}

def assign_price(row):
    brand = str(row.get('brand', '')).lower()
    for key in brand_prices:
        if key in brand:
            min_p, max_p = brand_prices[key]
            price = random.randint(min_p, max_p)
            return round(price / 1000) * 1000
    price = random.randint(10000, 30000)
    return round(price / 1000) * 1000

skincare['price_tzs'] = skincare.apply(assign_price, axis=1)

# --- Create Final Product Catalog ---
print("\n Creating final product catalog...")

# Only keep products with images
if skincare['has_image'].sum() > 10:
    skincare = skincare[skincare['has_image']]
    print(f"   Using only products with images: {len(skincare)}")
else:
    print(f"    Only {skincare['has_image'].sum()} products have images. Using all products.")

final_columns = ['id', 'brand', 'name', 'category', 'skin_type', 'condition_treated', 'price_tzs', 'image_name']
final_df = skincare[final_columns].copy()

final_df = final_df.rename(columns={
    'id': 'product_id',
    'price_tzs': 'price'
})

# Add rating
final_df['rating'] = [round(random.uniform(3.5, 4.8), 1) for _ in range(len(final_df))]

# Remove duplicates
final_df = final_df.drop_duplicates(subset=['name', 'brand'])

# Limit to 500 products (good balance of speed and variety)
if len(final_df) > 500:
    sampled_df = pd.DataFrame()
    for skin_type in final_df['skin_type'].unique():
        subset = final_df[final_df['skin_type'] == skin_type]
        n_samples = min(150, len(subset))
        if len(subset) > 0:
            sampled_df = pd.concat([sampled_df, subset.sample(n_samples, random_state=42)])
    final_df = sampled_df

print(f" Selected {len(final_df)} products for catalog")

# --- Save ---
os.makedirs('app', exist_ok=True)
final_df.to_csv('app/products.csv', index=False)
print(f" Saved to app/products.csv")

# --- Summary ---
print("\n" + "=" * 60)
print(" PRODUCT CATALOG SUMMARY")
print("=" * 60)

print(f"\n Total Products: {len(final_df)}")
print(f"\n By Skin Type:")
print(final_df['skin_type'].value_counts())
print(f"\n By Condition:")
print(final_df['condition_treated'].value_counts())
print(f"\n Top 10 Brands:")
print(final_df['brand'].value_counts().head(10))
print(f"\n Price Range: {final_df['price'].min():,} - {final_df['price'].max():,} TZS")
print(f" Average Price: {final_df['price'].mean():,.0f} TZS")

print("\n Sample Products with images:")
print(final_df[final_df['image_name'].notna()][['name', 'brand', 'skin_type', 'image_name']].head(10))

print("\n" + "=" * 60)
print("PRODUCT CATALOG READY WITH IMAGES!")
print("=" * 60)