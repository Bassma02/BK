"""
Utilities for computing and validating ratio-based features.
"""
import numpy as np
from typing import Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def compute_ratios(measurements: Dict) -> Tuple[Dict[str, float], Optional[str]]:
    """
    Compute ratio-based features with strict validation.
    
    Args:
        measurements: Dictionary with raw measurements:
            - ShoulderWidth (required)
            - Waist (required)
            - Hips (required)
            - LegLength (required)
            - TotalHeight (required)
            - Belly (optional)
            - Age (optional)
            - Gender (optional)
    
    Returns:
        Tuple of (ratios_dict, error_message)
        - If valid: (ratios_dict, None)
        - If invalid: ({}, error_message)
    """
    ratios = {}
    error = None
    
    # Required measurements
    shoulder = measurements.get('ShoulderWidth')
    waist = measurements.get('Waist')
    hips = measurements.get('Hips')
    leg_length = measurements.get('LegLength')
    total_height = measurements.get('TotalHeight')
    
    # Validate required measurements
    required = {
        'ShoulderWidth': shoulder,
        'Waist': waist,
        'Hips': hips,
        'LegLength': leg_length,
        'TotalHeight': total_height
    }
    
    missing = [k for k, v in required.items() if v is None]
    if missing:
        return {}, f"Missing required measurements: {missing}"
    
    invalid = [k for k, v in required.items() if v is not None and (v <= 0 or not np.isfinite(v))]
    if invalid:
        return {}, f"Invalid measurements (<=0 or inf/nan): {invalid}"
    
    # Compute ratios with div-by-zero protection
    try:
        # Shoulder to hip ratio
        if hips <= 0:
            return {}, "Hips must be > 0 for ratio computation"
        shoulder_to_hip = shoulder / hips
        if not np.isfinite(shoulder_to_hip):
            return {}, "shoulder_to_hip_ratio is NaN or Inf"
        ratios['shoulder_to_hip_ratio'] = float(shoulder_to_hip)
        
        # Waist to hip ratio
        waist_to_hip = waist / hips
        if not np.isfinite(waist_to_hip):
            return {}, "waist_to_hip_ratio is NaN or Inf"
        ratios['waist_to_hip_ratio'] = float(waist_to_hip)
        
        # Leg to height ratio
        if total_height <= 0:
            return {}, "TotalHeight must be > 0 for ratio computation"
        leg_to_height = leg_length / total_height
        if not np.isfinite(leg_to_height):
            return {}, "leg_to_height_ratio is NaN or Inf"
        ratios['leg_to_height_ratio'] = float(leg_to_height)
        
        # Optional: Belly to waist ratio
        belly = measurements.get('Belly')
        if belly is not None and belly > 0 and waist > 0:
            belly_to_waist = belly / waist
            if np.isfinite(belly_to_waist):
                ratios['belly_to_waist_ratio'] = float(belly_to_waist)
        
        # Optional: Age (no ratio, just pass through)
        age = measurements.get('Age', measurements.get('age'))
        if age is not None and age > 0:
            ratios['age'] = float(age)
        
        # Optional: Gender (no ratio, just pass through)
        gender = measurements.get('Gender', measurements.get('gender'))
        if gender is not None:
            if isinstance(gender, str):
                ratios['gender'] = 1.0 if gender.upper() in ['M', 'MALE'] else 2.0
            else:
                ratios['gender'] = float(gender)
        
        return ratios, None
        
    except (ZeroDivisionError, ValueError, TypeError) as e:
        return {}, f"Error computing ratios: {str(e)}"


def compute_confidence_qualitative(confidence_numeric: float, probabilities: Dict[str, float]) -> str:
    """
    Map numeric confidence to qualitative level using margin logic.
    
    Logic:
    - high: p >= 0.75 AND margin (top1 - top2) >= 0.10
    - medium: p >= 0.55
    - low: otherwise
    
    Args:
        confidence_numeric: Max probability (0-1)
        probabilities: Full probability distribution
    
    Returns:
        "high", "medium", or "low"
    """
    if confidence_numeric >= 0.75:
        # Check margin between top1 and top2
        sorted_probs = sorted(probabilities.values(), reverse=True)
        if len(sorted_probs) >= 2:
            margin = sorted_probs[0] - sorted_probs[1]
            if margin >= 0.10:
                return "high"
        
        # If margin is small but confidence is high, still medium
        if confidence_numeric >= 0.75:
            return "medium"
    
    if confidence_numeric >= 0.55:
        return "medium"
    
    return "low"

