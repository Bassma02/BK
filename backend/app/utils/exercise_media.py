"""
Utility module for resolving exercise media URLs (GIFs/images).

Strategy:
1. Use ExerciseDB gifUrl if available
2. Fallback to default image based on target muscle group
3. Ensure mediaUrl is never null
"""
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)

# Base URL for default exercise images
# V1: Using a placeholder service. In production, host these on CDN/Firebase Storage
DEFAULT_MEDIA_BASE_URL = "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b"  # Placeholder
# TODO: Replace with actual hosted images or Firebase Storage URLs

# Mapping: target muscle group -> default image URL
# V1: Simple mapping. Can be extended with actual hosted images later
TARGET_TO_DEFAULT_IMAGE: Dict[str, str] = {
    # Core/Abs
    "abs": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop",
    "core": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop",
    "waist": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop",
    
    # Upper Body
    "chest": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "pectorals": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "shoulders": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "delts": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "biceps": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "triceps": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "lats": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "back": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    "forearms": "https://images.unsplash.com/photo-1517836357043-4b7e1e031b97?w=400&h=400&fit=crop",
    
    # Lower Body
    "legs": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop",
    "quads": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop",
    "hamstrings": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop",
    "glutes": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop",
    "calves": "https://images.unsplash.com/photo-1549060279-7e168fcee0c2?w=400&h=400&fit=crop",
    
    # Cardio/Full Body
    "cardio": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop",
    "full body": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop",
}

# Fallback for unknown targets
DEFAULT_FALLBACK_IMAGE = "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=400&h=400&fit=crop"


def resolve_exercise_media_url(
    exercise_data: Dict,
    gif_url: Optional[str] = None
) -> str:
    """
    Resolve the media URL for an exercise.
    
    Priority:
    1. Use gifUrl from ExerciseDB if available and valid
    2. Fallback to default image based on target muscle group
    3. Use generic fallback if target not found
    
    Args:
        exercise_data: Exercise dictionary with 'target', 'bodyPart', etc.
        gif_url: Optional gifUrl from source (can be passed directly)
    
    Returns:
        URL string (never null/empty)
    """
    # Priority 1: Use ExerciseDB gifUrl if available
    if gif_url and gif_url.strip() and gif_url.lower() != "null":
        # Validate URL format (basic check)
        if gif_url.startswith(("http://", "https://")):
            logger.debug(f"Using ExerciseDB gifUrl for exercise {exercise_data.get('id')}")
            return gif_url
    
    # Priority 2: Fallback to target-based default image
    target = exercise_data.get('target', '').lower().strip()
    if target and target in TARGET_TO_DEFAULT_IMAGE:
        logger.debug(f"Using target-based default image for {target} (exercise {exercise_data.get('id')})")
        return TARGET_TO_DEFAULT_IMAGE[target]
    
    # Priority 3: Try bodyPart as fallback
    body_part = exercise_data.get('bodyPart', '').lower().strip()
    if body_part and body_part in TARGET_TO_DEFAULT_IMAGE:
        logger.debug(f"Using bodyPart-based default image for {body_part} (exercise {exercise_data.get('id')})")
        return TARGET_TO_DEFAULT_IMAGE[body_part]
    
    # Priority 4: Generic fallback
    logger.debug(f"Using generic fallback image for exercise {exercise_data.get('id')}")
    return DEFAULT_FALLBACK_IMAGE


def enrich_exercise_with_media(exercise_data: Dict) -> Dict:
    """
    Enrich exercise data with mediaUrl field.
    
    This function adds a 'mediaUrl' field that is guaranteed to be non-null.
    
    Args:
        exercise_data: Exercise dictionary (from exercises.json)
    
    Returns:
        Exercise dictionary with added 'mediaUrl' field
    """
    # Extract gifUrl from source if available
    gif_url = None
    if isinstance(exercise_data.get('source'), dict):
        gif_url = exercise_data['source'].get('gifUrl')
    
    # Resolve media URL
    media_url = resolve_exercise_media_url(exercise_data, gif_url)
    
    # Add mediaUrl to exercise data (don't modify original)
    enriched = exercise_data.copy()
    enriched['mediaUrl'] = media_url
    
    return enriched

