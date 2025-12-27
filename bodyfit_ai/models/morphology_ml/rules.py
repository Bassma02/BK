"""
Rule-based morphology labeling (weak supervision / bootstrapping).

This module generates morphology labels (A/V/H/X/O) from body measurements
using simple, interpretable rules. These labels are used to train the ML model.

The ML model learns a robust approximation of these rules to generalize
better to noisy real-world inputs from MediaPipe.
"""
from typing import Dict, Tuple
import numpy as np


def assign_morphology(row: Dict, features: Dict) -> Tuple[str, str]:
    """
    Assigns morphology label based on rule-based thresholds.
    
    Args:
        row: Dictionary with raw measurements (for reference)
        features: Dictionary with computed ratio features:
            - shoulder_to_hip_ratio
            - waist_to_hip_ratio
            - leg_to_height_ratio
            - belly_to_waist_ratio (optional)
    
    Returns:
        Tuple of (morphology_label, confidence_level)
        - morphology_label: 'V', 'A', 'H', 'X', 'O', or 'UNK'
        - confidence_level: 'low', 'medium', or 'high'
    """
    s_ratio = features.get('shoulder_to_hip_ratio', 0)
    w_ratio = features.get('waist_to_hip_ratio', 0)
    belly_ratio = features.get('belly_to_waist_ratio', None)
    
    # Protection against invalid ratios
    if s_ratio <= 0 or w_ratio <= 0:
        return 'UNK', 'low'
    
    # ============================================
    # RULE 1: V Shape (Triangle Inverted)
    # ============================================
    # Characteristics: Wide shoulders, narrow hips
    # Threshold: shoulder/hip >= 1.08 AND waist/hip >= 0.85
    if s_ratio >= 1.08 and w_ratio >= 0.85:
        # High confidence if well above thresholds
        if s_ratio >= 1.15 and w_ratio >= 0.90:
            return 'V', 'high'
        elif s_ratio >= 1.12:
            return 'V', 'medium'
        else:
            return 'V', 'low'
    
    # ============================================
    # RULE 2: A Shape (Triangle / Pear)
    # ============================================
    # Characteristics: Wide hips, narrow shoulders
    # Threshold: shoulder/hip <= 0.92 AND waist/hip >= 0.85
    if s_ratio <= 0.92 and w_ratio >= 0.85:
        # High confidence if well below threshold
        if s_ratio <= 0.85 and w_ratio >= 0.90:
            return 'A', 'high'
        elif s_ratio <= 0.88:
            return 'A', 'medium'
        else:
            return 'A', 'low'
    
    # ============================================
    # RULE 3: X Shape (Hourglass)
    # ============================================
    # Characteristics: Balanced shoulders/hips, marked waist
    # Threshold: 0.95 <= shoulder/hip <= 1.05 AND waist/hip <= 0.80
    if 0.95 <= s_ratio <= 1.05 and w_ratio <= 0.80:
        # High confidence if very balanced and very marked waist
        if 0.97 <= s_ratio <= 1.03 and w_ratio <= 0.75:
            return 'X', 'high'
        elif 0.96 <= s_ratio <= 1.04 and w_ratio <= 0.78:
            return 'X', 'medium'
        else:
            return 'X', 'low'
    
    # ============================================
    # RULE 4: H Shape (Rectangle)
    # ============================================
    # Characteristics: Balanced shoulders/hips, less marked waist
    # Threshold: 0.95 <= shoulder/hip <= 1.05 AND 0.80 < waist/hip < 0.90
    if 0.95 <= s_ratio <= 1.05 and 0.80 < w_ratio < 0.90:
        # High confidence if very balanced
        if 0.97 <= s_ratio <= 1.03 and 0.82 < w_ratio < 0.88:
            return 'H', 'high'
        elif 0.96 <= s_ratio <= 1.04:
            return 'H', 'medium'
        else:
            return 'H', 'low'
    
    # ============================================
    # RULE 5: O Shape (Oval / Apple)
    # ============================================
    # Characteristics: High waist/hip ratio (less defined waist)
    # Threshold: waist/hip >= 0.90
    # OR high belly/waist ratio if available
    if w_ratio >= 0.90:
        # High confidence if very high waist/hip
        if w_ratio >= 0.95:
            return 'O', 'high'
        elif w_ratio >= 0.92:
            return 'O', 'medium'
        else:
            return 'O', 'low'
    
    # Also check belly ratio if available
    if belly_ratio is not None and belly_ratio > 1.1:
        return 'O', 'medium'
    
    # ============================================
    # AMBIGUOUS CASES → UNK
    # ============================================
    # If no rule matches clearly, mark as unknown
    return 'UNK', 'low'


def compute_rule_confidence(morphology: str, features: Dict) -> str:
    """
    Computes confidence level based on distance to rule thresholds.
    
    This is a helper function that can be used to refine confidence
    after initial assignment.
    """
    s_ratio = features.get('shoulder_to_hip_ratio', 0)
    w_ratio = features.get('waist_to_hip_ratio', 0)
    
    if morphology == 'V':
        # Distance from threshold 1.08
        dist_s = abs(s_ratio - 1.08)
        if dist_s < 0.03:
            return 'low'
        elif dist_s < 0.07:
            return 'medium'
        else:
            return 'high'
    
    elif morphology == 'A':
        # Distance from threshold 0.92
        dist_s = abs(s_ratio - 0.92)
        if dist_s < 0.03:
            return 'low'
        elif dist_s < 0.07:
            return 'medium'
        else:
            return 'high'
    
    elif morphology == 'X':
        # Distance from center (1.0) and threshold (0.80)
        dist_s = min(abs(s_ratio - 0.95), abs(s_ratio - 1.05))
        dist_w = abs(w_ratio - 0.80)
        if dist_s < 0.02 and dist_w < 0.05:
            return 'high'
        elif dist_s < 0.04 and dist_w < 0.08:
            return 'medium'
        else:
            return 'low'
    
    elif morphology == 'H':
        # Similar to X but different waist threshold
        dist_s = min(abs(s_ratio - 0.95), abs(s_ratio - 1.05))
        dist_w = min(abs(w_ratio - 0.80), abs(w_ratio - 0.90))
        if dist_s < 0.02 and dist_w < 0.03:
            return 'high'
        elif dist_s < 0.04 and dist_w < 0.05:
            return 'medium'
        else:
            return 'low'
    
    elif morphology == 'O':
        # Distance from threshold 0.90
        dist_w = abs(w_ratio - 0.90)
        if dist_w < 0.02:
            return 'low'
        elif dist_w < 0.05:
            return 'medium'
        else:
            return 'high'
    
    return 'low'


