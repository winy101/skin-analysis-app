# ============================================================
# SERVICES: PRODUCT RECOMMENDATIONS
# ============================================================

import os
import pandas as pd
from database import load_products_from_db

def get_recommendations(skin_type, condition, limit=5):
    """Get product recommendations based on skin type and condition."""
    products_df = load_products_from_db()
    
    if products_df is None or len(products_df) == 0:
        return []
    
    recommended = products_df.copy()
    
    skin_type_map = {
        'oily-skin': 'Oily',
        'dry-skin': 'Dry',
        'healthy': 'All',
        'acne-prone-skin': 'Acne-prone',
        'Unknown': 'All'
    }
    skin_type_clean = skin_type_map.get(skin_type, skin_type)
    
    print(f"🔍 Filtering products for: skin_type={skin_type_clean}, condition={condition}")
    
    if skin_type_clean and skin_type_clean not in ['Healthy', 'Unknown']:
        mask = recommended['skin_type'].str.contains(skin_type_clean, case=False, na=False)
        mask = mask | recommended['skin_type'].str.contains('All', case=False, na=False)
        recommended = recommended[mask]
        print(f"   After skin type: {len(recommended)}")
    
    if condition and condition not in ['General', 'Unknown']:
        keywords = {
            'wrinkles': ['wrinkle', 'anti-aging', 'retinol'],
            'redness': ['redness', 'soothing', 'calming'],
            'pores': ['pore', 'cleansing', 'purifying'],
            'pigmentation': ['pigmentation', 'brightening', 'vitamin c'],
            'acne': ['acne', 'breakout', 'pimple'],
            'dark spots': ['dark spot', 'brightening', 'hyperpigmentation']
        }.get(condition.lower(), [condition.lower()])
        
        matched = []
        for idx, row in recommended.iterrows():
            cond_treated = str(row['condition_treated']).lower()
            if any(kw in cond_treated for kw in keywords) or 'general' in cond_treated:
                matched.append(idx)
        if matched:
            recommended = recommended.loc[matched]
            print(f"   After condition: {len(recommended)}")
    
    if len(recommended) == 0:
        recommended = products_df.head(5)
    
    if 'rating' in recommended.columns:
        recommended = recommended.sort_values('rating', ascending=False)
    
    result = recommended.head(limit).to_dict('records')
    
    print(f"\n📦 RECOMMENDATIONS ({len(result)}):")
    for i, p in enumerate(result):
        print(f"   {i+1}. {p.get('name')} -> {p.get('image_name', 'NO IMAGE')}")
    
    return result