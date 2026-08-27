# ============================================================
# SERVICES: SKINCARE ROUTINE & TIPS
# ============================================================

def get_skincare_routine(skin_type):
    """Get skincare routine based on skin type."""
    routines = {
        'oily': {
            'morning': ['Gentle Cleanser', 'Oil-Free Moisturizer', 'Sunscreen SPF 30+'],
            'evening': ['Gentle Cleanser', 'Salicylic Acid Serum', 'Light Moisturizer']
        },
        'dry': {
            'morning': ['Hydrating Cleanser', 'Rich Moisturizer', 'Sunscreen SPF 30+'],
            'evening': ['Hydrating Cleanser', 'Hyaluronic Acid Serum', 'Rich Night Cream']
        },
        'acne-prone': {
            'morning': ['Gentle Cleanser', 'Acne Treatment', 'Oil-Free Moisturizer', 'Sunscreen'],
            'evening': ['Gentle Cleanser', 'Retinol (2-3x/week)', 'Moisturizer']
        },
        'healthy': {
            'morning': ['Cleanser', 'Light Moisturizer', 'Sunscreen SPF 30+'],
            'evening': ['Cleanser', 'Night Cream']
        }
    }
    
    skin_key = skin_type.replace('-skin', '').lower() if skin_type else 'healthy'
    return routines.get(skin_key, routines['healthy'])

def get_skincare_tips(skin_type, condition):
    """Get skincare tips based on skin type and condition."""
    tips = []
    
    tips.append(" Always wear sunscreen during the day")
    tips.append(" Stay hydrated by drinking plenty of water")
    
    if 'oily' in skin_type.lower():
        tips.append(" Use a gentle cleanser twice daily")
        tips.append(" Avoid heavy, pore-clogging products")
    elif 'dry' in skin_type.lower():
        tips.append(" Apply moisturizer immediately after showering")
        tips.append(" Use a humidifier while sleeping")
    
    if condition:
        cond_lower = condition.lower()
        if 'acne' in cond_lower:
            tips.append(" Use non-comedogenic products")
            tips.append(" Wash face twice daily and after sweating")
        elif 'pigmentation' in cond_lower or 'dark spots' in cond_lower:
            tips.append(" Always wear sunscreen (UV rays worsen pigmentation)")
            tips.append(" Consider Vitamin C serum for brightening")
        elif 'wrinkles' in cond_lower:
            tips.append(" Use retinol at night")
            tips.append(" Sunscreen is the best anti-aging product")
        elif 'redness' in cond_lower:
            tips.append(" Use calming, fragrance-free products")
            tips.append(" Apply cool compresses to reduce redness")
    
    return tips

def get_weather_tips():
    """Get weather-based skincare tips."""
    return [
        " In humid weather, use lightweight gel moisturizers",
        " In hot weather, reapply sunscreen every 2 hours",
        " In dry weather, use rich moisturizers and hyaluronic acid"
    ]

def get_skin_grade(confidence):
    """Convert confidence to severity grade."""
    if confidence >= 80:
        return {'grade': 1, 'severity': 'Mild', 'color': 'green'}
    elif confidence >= 60:
        return {'grade': 2, 'severity': 'Moderate', 'color': 'yellow'}
    elif confidence >= 40:
        return {'grade': 3, 'severity': 'Significant', 'color': 'orange'}
    else:
        return {'grade': 4, 'severity': 'Severe', 'color': 'red'}